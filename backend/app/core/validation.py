"""The Circuit Validation Engine.

100% deterministic (no AI). The AI proposes a circuit; this engine decides
whether it is electrically sane. Checks:

Electrical  — pin conflicts, invalid connections, power↔signal, missing
              ground/power, voltage compatibility, direct-motor, LED w/o resistor.
Board       — pin availability, PWM/analog/I2C/SPI/UART pin matching.
Component   — required power/ground, operating range.
"""
from __future__ import annotations

from .circuit import build_lib, component_pins, endpoint_kind

POWER_CAPS = {"power_5v", "power_3v3", "power_vin"}
GROUND_CAPS = {"ground"}
SWITCH_CAPS = {"switch"}
PROTOCOL_CAPS = {"i2c_sda", "i2c_scl", "spi_ss", "spi_sck", "spi_mosi", "spi_miso", "uart_tx", "uart_rx"}
UART_CAPS = {"uart_tx", "uart_rx"}

PAIRED_DIRECTIONS = {  # signal caps that must connect to their exact partner
    "i2c_sda": "i2c_sda", "i2c_scl": "i2c_scl",
    "spi_ss": "spi_ss", "spi_sck": "spi_sck",
    "spi_mosi": "spi_mosi", "spi_miso": "spi_miso",
    "uart_tx": "uart_rx", "uart_rx": "uart_tx",  # cross-wire serial
}


def _issue(code, severity, message, fix="", where=""):
    return {"code": code, "severity": severity, "message": message, "fix": fix, "where": where}


def _pin_label(comp_name: str, pin: dict) -> str:
    return f"{comp_name} {pin.get('name') or pin['id']}"


def validate_circuit(
    board_id: str,
    components: list[dict],
    connections: list[dict],
    custom_components: list[dict] | None = None,
) -> dict:
    """Validate a structured circuit spec. Returns a ValidationReport dict."""
    issues: list[dict] = []
    lib = build_lib(custom_components)

    # ── Board ────────────────────────────────────────────────────────────
    board = _get_board(board_id)
    if board is None:
        issues.append(_issue("UNKNOWN_BOARD", "error", f"Unknown board '{board_id}'.", "Pick a supported board from the library."))
        return _report(issues)

    # ── Components exist ─────────────────────────────────────────────────
    refs: dict[str, int] = {}
    for inst in components:
        comp = lib.get(inst.get("part", ""))
        if comp is None:
            issues.append(_issue("UNKNOWN_PART", "error", f"'{inst.get('part')}' is not in the component library.", "Use a built-in part or create a custom component."))
            continue
        if not inst.get("id"):
            issues.append(_issue("MISSING_ID", "error", "A component has no id.", "Give every component an id."))
            continue
        ref = inst.get("ref") or inst["id"].upper()
        refs[ref] = refs.get(ref, 0) + 1
        if refs[ref] > 1:
            issues.append(_issue("DUP_REF", "warning", f"Designator '{ref}' is used more than once.", "Rename one instance (e.g. LED2).", ref))

    # ── Connections ──────────────────────────────────────────────────────
    seen_ids: set[str] = set()
    board_usage: dict[str, list[tuple[str, str]]] = {}  # board pin -> [(component id, pin id)]
    for conn in connections:
        cid = conn.get("id", "")
        if cid in seen_ids:
            issues.append(_issue("DUP_CONN", "error", f"Connection '{cid}' appears twice.", "Remove the duplicate."))
        seen_ids.add(cid)

        frm, to = conn.get("from", {}), conn.get("to", {})
        if not frm or not to:
            issues.append(_issue("BAD_CONN", "error", f"Connection '{cid}' is missing an endpoint.", "Delete and re-draw the wire."))
            continue

        f_kind, f_comp, f_pin = endpoint_kind(lib, board_id, components, frm)
        t_kind, t_comp, t_pin = endpoint_kind(lib, board_id, components, to)
        if f_kind == "missing" or t_kind == "missing":
            issues.append(_issue("MISSING_ENDPOINT", "error", f"Connection '{cid}' references a component that does not exist.", "Remove the wire or add the component.", cid))
            continue
        if f_pin is None or t_pin is None:
            missing = frm["pin"] if f_pin is None else to["pin"]
            issues.append(_issue("UNKNOWN_PIN", "error", f"Pin '{missing}' does not exist on {_owner_label(f_kind if f_pin is None else t_kind)}.", "Pick a pin from the pin list.", f"'{missing}'"))
            continue
        if frm == to:
            issues.append(_issue("SELF_LOOP", "error", "A wire connects a pin to itself.", "Delete the wire."))
            continue

        if frm["component"] == to["component"]:
            issues.append(_issue("SAME_PART", "warning", f"Wire connects two pins of the same component ({frm['component']}).", "Connect to the board or another part."))

        # Pin compatibility
        _check_pin_pair(frm, to, f_pin, t_pin, issues)

        # Board pin usage → conflict detection (signal pins only; rails are busses)
        for ref, pin, other_pin in ((frm, f_pin, t_pin), (to, t_pin, f_pin)):
            if ref["component"] == "board":
                caps = set(pin.get("caps", []))
                # A pin is only a shared bus when the *component* side uses a
                # protocol pin (I2C/SPI/UART). Two LEDs on D13 is still a conflict.
                is_protocol_use = bool(set(other_pin.get("caps", [])) & PROTOCOL_CAPS)
                if not (caps & POWER_CAPS or caps & GROUND_CAPS) and not is_protocol_use:
                    board_usage.setdefault(ref["pin"], []).append((ref["component"], ref["pin"]))
                    if len(board_usage[ref["pin"]]) > 1:
                        users = ", ".join(f"{c}/{p}" for c, p in board_usage[ref["pin"]])
                        issues.append(_issue("PIN_CONFLICT", "error", f"Board pin {ref['pin']} is used by multiple wires ({users}).", "Move one connection to a free pin.", ref["pin"]))

    # ── Per-component requirements ───────────────────────────────────────
    for inst in components:
        comp = lib.get(inst.get("part", ""))
        if comp is None or not inst.get("id"):
            continue
        cid, ref = inst["id"], inst.get("ref") or inst["id"].upper()
        pins = component_pins(comp)
        conns = _conns_for(connections, cid)

        if not conns:
            issues.append(_issue("UNCONNECTED", "warning", f"{ref} ({comp['name']}) has no wires.", "Connect its power, ground and signal pins."))
            continue

        # power & ground completeness
        for pid, pin in pins.items():
            caps = set(pin.get("caps", []))
            if caps & POWER_CAPS and not _pin_connected(conns, cid, pid):
                issues.append(_issue("MISSING_POWER", "error", f"{ref} needs its {_pin_label(comp['name'], pin)} connected to a power rail (5V or 3V3).", "Connect it to a board power pin."))
            if caps & GROUND_CAPS and not _pin_connected(conns, cid, pid):
                issues.append(_issue("MISSING_GND", "error", f"{ref} needs its {_pin_label(comp['name'], pin)} connected to GND.", "Connect it to a board GND pin."))

        # direct motor on a pin
        if comp.get("needs_driver") and _direct_to_board(conns, cid, board):
            issues.append(_issue("NEEDS_DRIVER", "error", f"{ref} ({comp['name']}) is a motor/actuator — connecting it straight to a pin can destroy the board.", "Drive it through a transistor, MOSFET, relay or motor driver."))

        # LED without resistor
        if comp.get("needs_resistor") and not _has_resistor(components, lib):
            issues.append(_issue("LED_NO_RESISTOR", "warning", f"{ref} is an LED — without a series resistor (220Ω) the current is not limited.", "Add a 220Ω resistor between the LED and the pin."))

        # voltage compatibility on power pins
        for conn in conns:
            _check_voltage(inst, comp, conn, issues, board)

    # ── I2C bus info ─────────────────────────────────────────────────────
    i2c_devs = [i for i in components if lib.get(i.get("part", ""), {}).get("interface") == "i2c"]
    if len(i2c_devs) > 1:
        names = ", ".join(i.get("ref") or i["id"].upper() for i in i2c_devs)
        issues.append(_issue("I2C_BUS", "info", f"{names} share the I2C bus — make sure their addresses don't collide.", "Different modules usually have different default addresses.", "I2C"))

    return _report(issues)


def _owner_label(kind: str) -> str:
    return "the board" if kind == "board" else "a component"


def _check_pin_pair(frm, to, f_pin, t_pin, issues):
    fc, tc = set(f_pin.get("caps", [])), set(t_pin.get("caps", []))
    f_name = f"{frm['component']}:{f_pin['id']}"
    t_name = f"{to['component']}:{t_pin['id']}"

    # Switch terminals (relay COM/NO/NC, buttons, switches) are contacts —
    # they may meet power, ground or signal.
    if (fc & SWITCH_CAPS) or (tc & SWITCH_CAPS):
        return

    f_pow, t_pow = bool(fc & POWER_CAPS), bool(tc & POWER_CAPS)
    f_gnd, t_gnd = bool(fc & GROUND_CAPS), bool(tc & GROUND_CAPS)

    if f_gnd or t_gnd:  # ground must meet ground
        if not (f_gnd and t_gnd):
            issues.append(_issue("GND_MISMATCH", "error", f"Ground wire mismatch: {f_name} ↔ {t_name}.", "Both ends of a ground wire must be ground pins."))
        return
    if f_pow or t_pow:  # power must meet power
        if not (f_pow and t_pow):
            issues.append(_issue("POWER_TO_SIGNAL", "error", f"Power wire connected to a signal pin: {f_name} ↔ {t_name}.", "Power pins only connect to power rails (5V / 3V3 / VIN)."))
        return

    # Protocol pins (I2C/SPI/UART) need their exact partner — but only when
    # the component itself is a protocol pin (board pins double as GPIO).
    if (fc & PROTOCOL_CAPS) and (tc & PROTOCOL_CAPS):
        partner = _partner_cap(fc, tc)
        if partner is None:
            issues.append(_issue("PROTOCOL_MISMATCH", "error", f"Protocol mismatch: {f_name} ↔ {t_name}.", "I2C SDA↔SDA, SPI MOSI↔MOSI, UART TX↔RX (crossed)."))
        return

    # Generic digital / analog / PWM family
    f_sig, t_sig = _signal_family(fc), _signal_family(tc)
    ok = bool(f_sig & t_sig) or ("analog" in f_sig and "analog" in t_sig) \
        or ("pwm" in t_sig and bool(f_sig & {"digital_io", "digital_out", "signal"})) \
        or ("pwm" in f_sig and bool(t_sig & {"digital_io", "digital_in", "signal"}))
    if not ok:
        issues.append(_issue("PIN_TYPE", "error", f"Pin type mismatch: {f_name} ↔ {t_name}.", "Check what each pin is for (digital vs analog vs PWM)."))


def _signal_family(caps: set) -> set:
    fam: set = set()
    if caps & {"digital_io", "digital_in", "digital_out", "signal"}:
        fam.add("digital")
    if "analog" in caps:
        fam.add("analog")
    if "pwm" in caps:
        fam.add("pwm")
    return fam


def _partner_cap(fc: set, tc: set) -> str | None:
    for a, b in PAIRED_DIRECTIONS.items():
        if a in fc and b in tc:
            return a
    # Board pins often list a protocol cap alongside GPIO (e.g. A4 = analog +
    # digital_io + i2c_sda). Sharing those is fine — but UART is strictly
    # directional: TX→TX must NOT pass, so never accept shared UART caps.
    shared = (fc & tc & PROTOCOL_CAPS) - {"uart_tx", "uart_rx"}
    return shared.pop() if shared else None


def _conns_for(connections: list[dict], cid: str) -> list[dict]:
    return [
        c for c in connections
        if c.get("from", {}).get("component") == cid or c.get("to", {}).get("component") == cid
    ]


def _pin_connected(conns: list[dict], cid: str, pin_id: str) -> bool:
    for c in conns:
        for side, other_side in (("from", "to"), ("to", "from")):
            ref = c.get(side, {})
            if (ref.get("component") == cid and ref.get("pin") == pin_id
                    and c.get(other_side, {}).get("component") != cid):
                return True
    return False


def _direct_to_board(conns: list[dict], cid: str, board: dict) -> bool:
    """True if a signal terminal connects straight to a board *signal* pin
    (power/ground rails are fine — e.g. a pump returning to GND)."""
    for c in conns:
        frm, to = c.get("from", {}), c.get("to", {})
        for ref, other in ((frm, to), (to, frm)):
            if ref.get("component") == cid and other.get("component") == "board":
                pin = _find_board_pin(board, other.get("pin", ""))
                caps = set(pin.get("caps", [])) if pin else set()
                if not (caps & POWER_CAPS or caps & GROUND_CAPS):
                    return True
    return False


def _has_resistor(components: list[dict], lib: dict) -> bool:
    for inst in components:
        comp = lib.get(inst.get("part", ""), {})
        if comp.get("name", "").startswith("Resistor"):
            return True
    return False


def _check_voltage(inst: dict, comp: dict, conn: dict, issues: list, board: dict):
    vmax, vmin = comp.get("voltage_max"), comp.get("voltage_min")
    if not vmax:
        return
    cid = inst["id"]
    for side, other_side in (("from", "to"), ("to", "from")):
        ref, other = conn.get(side, {}), conn.get(other_side, {})
        if ref.get("component") != cid or other.get("component") != "board":
            continue
        pin = _find_board_pin(board, other["pin"])
        if not pin or not pin.get("voltage"):
            continue
        if pin["voltage"] > vmax + 0.5:
            issues.append(_issue("OVER_VOLTAGE", "error", f"{comp['name']} runs at most at {vmax}V but is on a {pin['voltage']}V rail.", f"Connect {inst.get('ref') or cid} VCC to 3V3 or use a level shifter.", other["pin"]))
        elif vmin and pin["voltage"] < vmin - 0.5:
            issues.append(_issue("UNDER_VOLTAGE", "warning", f"{comp['name']} wants at least {vmin}V but is on a {pin['voltage']}V rail.", "Use a 5V rail for this component.", other["pin"]))


def _find_board_pin(board: dict, pin_id: str) -> dict | None:
    for row in board.get("rows", []):
        for pin in row.get("pins", []):
            if pin["id"] == pin_id:
                return pin
    return None


def _report(issues: list[dict]) -> dict:
    errors = sum(1 for i in issues if i["severity"] == "error")
    warnings = sum(1 for i in issues if i["severity"] == "warning")
    score = max(0, min(100, 100 - errors * 10 - warnings * 3))
    if errors:
        summary = f"{errors} error(s) — the circuit won't work as drawn."
    elif warnings:
        summary = f"Wiring looks OK, but {warnings} warning(s) to review."
    else:
        summary = "Circuit looks good. Nice work!"
    return {"valid": errors == 0, "score": score, "issues": issues, "summary": summary}


def _get_board(board_id: str):
    from ..boards import get_board
    return get_board(board_id)
