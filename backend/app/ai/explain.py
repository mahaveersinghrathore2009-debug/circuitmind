"""Explanations (Learning Mode).

Every answer distinguishes "known from component data" (deterministic) from
"AI-generated explanation" (LLM when available). Offline, the knowledge base
in the component library answers everything.
"""
from __future__ import annotations

from ..core.circuit import build_lib, component_pins, instance_by_id
from ..data.components import as_library

CATEGORY_MISTAKES = {
    "sensor": "Sensors often need their own power and ground — a floating sensor reads garbage. Check the data pin type (digital vs analog).",
    "display": "I2C displays need the right address and both SDA and SCL. On Arduino Uno those are A4/A5.",
    "actuator": "Motors, pumps and solenoids draw far more current than a pin can supply — always use a driver (transistor, MOSFET, relay, L298N).",
    "communication": "UART modules are cross-wired: module TX → board RX and module RX → board TX.",
    "power": "Never feed more than the board's rated voltage. Match the rail to the component's operating voltage.",
    "passive": "Without a current-limiting resistor, LEDs draw uncontrolled current and burn out.",
    "board": "Use the 3V3 rail for 3.3V modules — 5V can destroy them.",
    "custom": "Custom components follow the same rules: define pins carefully and keep voltage ratings honest.",
}


def explain_topic(topic: str, provider, circuit: dict | None = None, custom_components: list[dict] | None = None) -> dict:
    lib = build_lib(custom_components)
    topic_l = topic.strip().lower()

    # 1) Component slug → knowledge from the library.
    if topic_l in lib or any(slug == topic_l for slug in lib):
        comp = lib.get(topic_l) or next(c for c in lib.values() if c["slug"] == topic_l)
        return _explain_component(comp, provider)

    # 2) Free-form question → LLM if available, else generic learning content.
    if provider.name != "offline-engine":
        try:
            answer = provider.generate(
                "You are a patient electronics teacher for absolute beginners. "
                "Answer concisely with 'What it is', 'Why it's used', 'How it works'.",
                f"Question: {topic}",
                temperature=0.4, max_tokens=500,
            )
            return {"what": answer, "why": "", "how": "", "if_removed": "", "mistakes": "", "ai": provider.name}
        except Exception:
            pass  # fall through to the offline learning content

    return {
        "what": f"'{topic}' isn't a built-in component name, so here's the general idea:",
        "why": "In electronics, everything on the breadboard exists for one of three reasons: to sense something, to act on something, or to make the rest work safely.",
        "how": "Signals flow from the board's pins, through components, and back to ground. The board's code decides what to read and what to switch.",
        "if_removed": "The project usually stops working or behaves oddly — that's a great way to learn what each part does.",
        "mistakes": "Start simple: one sensor, one output. Build it, test it, then add the next piece.",
        "ai": "offline-engine",
    }


def _explain_component(comp: dict, provider) -> dict:
    pins = component_pins(comp)
    pin_lines = []
    for pid, pin in pins.items():
        name = pin.get("name") or pid
        caps = ", ".join(pin.get("caps", []))
        pin_lines.append(f"• **{name}** ({pid}) — a {caps} pin.")
    what = f"{comp['name']} — {comp['description']}"
    why = f"It is here because your project needs to {comp['category']} something: {_category_why(comp['category'])}"
    how = (
        f"It works at {_voltage(comp)}. Interface: {comp['interface']}. "
        f"{'It needs power and ground wired correctly.' if comp.get('needs_power') else 'It is passive — no power supply needed.'} "
        f"{'It must be driven through a transistor/relay — never straight from a pin.' if comp.get('needs_driver') else ''} "
        f"{'Add a series resistor to limit current.' if comp.get('needs_resistor') else ''}"
    )
    return {
        "what": what,
        "why": why,
        "how": how + ("\n\nPins:\n" + "\n".join(pin_lines) if pin_lines else ""),
        "if_removed": f"If you remove this {comp['category']}, the part of your project that depends on it will stop working. "
                      "Remove it to learn what it actually does.",
        "mistakes": CATEGORY_MISTAKES.get(comp.get("category", ""), "Double-check every connection before powering on."),
        "ai": provider.name,
    }


def _category_why(category: str) -> str:
    return {
        "sensor": "sense the physical world (light, temperature, distance, motion)",
        "display": "show the user information",
        "actuator": "move, spin, pump or switch something physically",
        "communication": "talk to other devices (Bluetooth, Wi-Fi, radio, RFID)",
        "power": "supply energy to the rest of the circuit",
        "passive": "shape the current and voltage safely (limit, filter, switch)",
        "board": "run your code and control every other part",
        "custom": "do whatever you designed it to do",
    }.get(category, "do its job in the circuit")


def _voltage(comp: dict) -> str:
    lo, hi = comp.get("voltage_min"), comp.get("voltage_max")
    if lo and hi:
        return f"{lo}–{hi}V"
    if hi:
        return f"up to {hi}V"
    return "the board's logic voltage"
