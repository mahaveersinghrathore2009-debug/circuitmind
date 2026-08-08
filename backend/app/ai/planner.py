"""The AI Planner.

User idea → structured project specification → validation engine → project.

The AI only PROPOSES. Every proposed action (ADD_COMPONENT, CONNECT_PINS, …)
is validated by the deterministic engine before it is accepted, so a broken
LLM suggestion can never corrupt a project.
"""
from __future__ import annotations

import json
import logging

from ..boards import BOARDS
from ..core.validation import POWER_CAPS, GROUND_CAPS, validate_circuit
from ..data.components import TEMPLATES, as_library, template_match

log = logging.getLogger("circuitmind.planner")


def plan_project(idea: str, provider, custom_components: list[dict] | None = None) -> dict:
    """Turn a natural-language idea into a validated project plan."""
    offline = provider.name == "offline-engine"

    if offline:
        return _offline_plan(idea, custom_components)

    spec = _llm_plan(idea, provider, custom_components)
    if spec is None:
        log.warning("LLM produced invalid spec, falling back to templates")
        return _offline_plan(idea, custom_components)

    # Validate every proposed action before accepting it.
    report = validate_circuit(spec["board"], spec["components"], spec["connections"], custom_components)
    if report["valid"]:
        return {
            "board": spec["board"],
            "name": spec.get("name", "AI Project"),
            "explanation": spec.get("explanation", ""),
            "components": spec["components"],
            "connections": spec["connections"],
            "validation": report,
            "ai": provider.name,
        }
    # If the LLM's proposal fails validation, fall back to a known-good template.
    fallback = _offline_plan(idea, custom_components)
    fallback["ai"] = f"{provider.name}+fallback"
    return fallback


def _offline_plan(idea: str, custom_components: list[dict] | None = None) -> dict:
    matched = template_match(idea)
    if matched:
        tpl, _score = matched
        tpl = _fresh_template(tpl)
        report = validate_circuit(tpl["board"], tpl["components"], tpl["connections"], custom_components)
        return {
            "board": tpl["board"],
            "name": tpl["name"],
            "explanation": tpl["explanation"],
            "components": tpl["components"],
            "connections": tpl["connections"],
            "validation": report,
            "ai": "offline-engine",
        }
    return {
        "board": "arduino_uno",
        "name": "New Project",
        "explanation": (
            "I couldn't map your idea to a known project template yet. Try one of the "
            "suggested ideas, or start from a template and modify it."
        ),
        "components": [],
        "connections": [],
        "validation": validate_circuit("arduino_uno", [], [], custom_components),
        "ai": "offline-engine",
    }


def _fresh_template(tpl: dict) -> dict:
    """Deep-copy a template so instances never share mutable state."""
    return json.loads(json.dumps(tpl))


def _llm_plan(idea: str, provider, custom_components: list[dict] | None = None) -> dict | None:
    lib = as_library()
    allowed = [s for s in ("led", "resistor", "push_button", "buzzer", "servo", "dht11",
                           "dht22", "hcsr04", "pir", "soil_moisture", "oled_ssd1306",
                           "lcd_i2c", "relay_module", "dc_motor", "fan", "pump",
                           "motor_driver", "rc522", "neopixel", "bmp280", "seven_segment") if s in lib]
    parts_desc = "; ".join(
        f"{slug} (pins: {', '.join(p['id'] for p in lib[slug]['pins'])})" for slug in allowed
    )
    system = (
        "You are the planning engine of CircuitMind, a beginner electronics builder. "
        "Turn the user's idea into a STRICT JSON object with exactly this shape and "
        "no other text:\n"
        '{"board": "arduino_uno", "name": "...", "explanation": "...", '
        '"components": [{"id": "c1", "part": "led", "ref": "LED1"}], '
        '"connections": [{"id": "w1", "from": {"component": "c1", "pin": "anode"}, '
        '"to": {"component": "board", "pin": "D13"}}]}\n'
        "Rules:\n"
        f"- Available parts and their REAL pin names: {parts_desc}.\n"
        "- Use component ids c1, c2, ... and wire ids w1, w2, ...\n"
        "- Always include power (VCC → 5V or 3V3) and GND connections for sensors/modules.\n"
        "- LEDs need a resistor part in components.\n"
        "- Board pin ids: D13, D9, D7, D6, A0, A4, A5, 5V, 3V3, GND.\n"
        "- Only connect pins that exist on the part (see pin lists above)."
    )
    user = f"Project idea: {idea}\nReturn the JSON only."
    try:
        spec = provider.generate_json(system, user)
    except Exception as exc:  # provider down, bad model, etc.
        log.warning("LLM plan failed: %s", exc)
        return None
    if not (spec and isinstance(spec.get("components"), list) and isinstance(spec.get("connections"), list)):
        return None

    # The engine validates; if rejected, give the LLM one repair pass,
    # then complete the spec deterministically (power/ground rails).
    report = validate_circuit(spec["board"], spec["components"], spec["connections"], custom_components)
    if not report["valid"]:
        issues = "; ".join(f"{i['severity']}: {i['message']}" for i in report["issues"] if i["severity"] == "error")
        if issues:
            log.info("LLM proposal rejected (%s) — asking it to repair", report["summary"])
            try:
                repair = provider.generate_json(
                    system + f"\nYour previous proposal was REJECTED by the circuit validator. "
                             f"Fix these problems and return the corrected JSON only: {issues}",
                    user,
                )
                if repair and isinstance(repair.get("components"), list) and isinstance(repair.get("connections"), list):
                    spec = repair
            except Exception as exc:
                log.warning("LLM repair failed: %s", exc)

    _complete_spec(spec, custom_components)
    return spec


def _complete_spec(spec: dict, custom_components: list[dict] | None = None) -> None:
    """Deterministic post-processing: drop hallucinated wires and fill in
    the power/ground rails every powered component needs."""
    board_id = spec.get("board", "arduino_uno")
    components: list = spec.get("components", [])
    lib = as_library()
    for cc in custom_components or []:
        lib.setdefault(cc["slug"], cc)

    # 1) drop only wires that are invalid in themselves (hallucinated pins,
    #    power-to-signal, mismatched protocols) — missing power rails are
    #    repaired below, not cause for dropping a wire.
    WIRE_LEVEL = {"POWER_TO_SIGNAL", "GND_MISMATCH", "PROTOCOL_MISMATCH", "PIN_TYPE",
                  "UNKNOWN_PIN", "MISSING_ENDPOINT", "SELF_LOOP", "BAD_PIN", "BAD_CONN"}
    kept = []
    for conn in spec.get("connections", []):
        report = validate_circuit(board_id, components, [conn], custom_components)
        if not any(i["code"] in WIRE_LEVEL for i in report["issues"]):
            kept.append(conn)
    spec["connections"] = kept

    # 2) power + ground for every component that needs them
    rail = "3V3" if BOARDS.get(board_id, {}).get("voltage", 5.0) < 4.5 else "5V"
    conns = spec["connections"]
    existing = set()
    for c in conns:
        existing.add((c["from"]["component"], c["from"]["pin"]))
        existing.add((c["to"]["component"], c["to"]["pin"]))
    used_ids = {c.get("id") for c in conns}
    wid = 1
    while f"w{wid}" in used_ids:
        wid += 1
    for inst in components:
        part = lib.get(inst.get("part", ""))
        if not part:
            continue
        for pin in part.get("pins", []):
            caps = set(pin.get("caps", []))
            key = (inst["id"], pin["id"])
            if key in existing:
                continue
            if caps & POWER_CAPS:
                conns.append({"id": f"w{wid}", "from": {"component": inst["id"], "pin": pin["id"]},
                              "to": {"component": "board", "pin": rail}})
                wid += 1
                existing.add(key)
            elif caps & GROUND_CAPS:
                conns.append({"id": f"w{wid}", "from": {"component": inst["id"], "pin": pin["id"]},
                              "to": {"component": "board", "pin": "GND"}})
                wid += 1
                existing.add(key)

    # renumber all wires uniquely (the LLM sometimes duplicates ids)
    for i, conn in enumerate(spec["connections"], 1):
        conn["id"] = f"w{i}"


# Actions API — validated mutations the frontend (or AI) can apply.
def apply_action(circuit: dict, action: dict, custom_components: list[dict] | None = None) -> dict:
    """Apply one validated action to a circuit spec.

    action: {"op": "ADD_COMPONENT"|"REMOVE_COMPONENT"|"CONNECT_PINS"|"DISCONNECT",
             ...payload}
    Returns {"circuit": ..., "validation": ..., "error": None|str}
    """
    components = list(circuit.get("components", []))
    connections = list(circuit.get("connections", []))
    board = circuit.get("board", "arduino_uno")
    error = None

    op = action.get("op")
    if op == "ADD_COMPONENT":
        inst = {"id": action.get("id"), "part": action.get("part"), "ref": action.get("ref", ""),
                "canvas": {"id": action.get("id"), "x": action.get("x", 0), "y": action.get("y", 0)}}
        if any(c["id"] == inst["id"] for c in components):
            error = f"Component id '{inst['id']}' already exists."
        else:
            components.append(inst)
    elif op == "REMOVE_COMPONENT":
        cid = action.get("id")
        components = [c for c in components if c["id"] != cid]
        connections = [c for c in connections
                       if c.get("from", {}).get("component") != cid and c.get("to", {}).get("component") != cid]
    elif op == "CONNECT_PINS":
        conn = {"id": action.get("id", f"w{len(connections) + 1}"),
                "from": action.get("from"), "to": action.get("to")}
        connections.append(conn)
    elif op == "DISCONNECT":
        connections = [c for c in connections if c.get("id") != action.get("id")]
    else:
        error = f"Unknown action '{op}'."

    report = validate_circuit(board, components, connections, custom_components)
    if error:
        return {"circuit": {"board": board, "components": components, "connections": connections},
                "validation": report, "error": error}
    if report["valid"] or op == "REMOVE_COMPONENT":
        return {"circuit": {"board": board, "components": components, "connections": connections},
                "validation": report, "error": None}
    # Reject the action: roll back.
    return {"circuit": circuit, "validation": report, "error": "Action rejected: " + report["summary"]}
