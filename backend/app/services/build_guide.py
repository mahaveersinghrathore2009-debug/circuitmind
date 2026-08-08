"""Build mode — step-by-step wiring instructions from the circuit."""
from __future__ import annotations

from ..core.circuit import build_lib, component_pins, instance_by_id
from ..data.components import as_library


def _label(lib: dict, components: list[dict], ref: dict) -> tuple[str, str, str]:
    """Return (part label, pin name, display name)."""
    if ref["component"] == "board":
        return "Board", ref["pin"], ref["pin"]
    inst = instance_by_id(components, ref["component"])
    if not inst:
        return "?", ref["pin"], ref["pin"]
    comp = lib.get(inst.get("part", ""), {})
    name = inst.get("ref") or inst["id"].upper()
    pin = component_pins(comp).get(ref["pin"], {})
    pin_name = pin.get("name") or ref["pin"]
    return name, pin_name, f"{name} ({comp.get('name', '')})"


def generate_build_guide(board: str, components: list[dict], connections: list[dict],
                         custom_components: list[dict] | None = None) -> list[dict]:
    lib = build_lib(custom_components)
    steps: list[dict] = []

    # Order: power rails first, then ground, then signals (more beginner-friendly).
    def priority(conn: dict) -> int:
        parts = [conn.get("from", {}), conn.get("to", {})]
        for p in parts:
            if p.get("component") == "board":
                pid = p.get("pin", "")
                if pid.startswith(("5V", "3V3", "VIN", "VCC", "VSYS")):
                    return 0
                if pid == "GND" or "GND" in pid:
                    return 1
        return 2

    def to_ref(conn: dict):
        frm, to = conn.get("from", {}), conn.get("to", {})
        return (frm["component"] if frm.get("component") != "board" else to["component"],
                frm["pin"] if frm.get("component") != "board" else to["pin"])

    ordered = sorted(connections, key=priority)
    for i, conn in enumerate(ordered, start=1):
        frm, to = conn.get("from", {}), conn.get("to", {})
        fl, fp, fname = _label(lib, components, frm)
        tl, tp, tname = _label(lib, components, to)
        steps.append({
            "step": i,
            "text": f"Connect **{fname}** pin *{fp}* → **{tname}** pin *{tp}*.",
            "from_ref": fl, "from_pin": fp, "to_ref": tl, "to_pin": tp,
        })

    steps.append({
        "step": len(steps) + 1,
        "text": "Double-check polarity and power before plugging in USB. Add the board's USB cable last.",
        "from_ref": "", "from_pin": "", "to_ref": "", "to_pin": "",
    })
    return steps
