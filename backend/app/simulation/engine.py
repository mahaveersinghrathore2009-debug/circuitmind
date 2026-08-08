"""CircuitMind Simulation Engine.

A deliberately small, deterministic simulator for the supported component set
(design decision: don't promise universal simulation). It runs a virtual
firmware loop over the same wiring the code generator uses, so what you
simulate matches what the generated Arduino code would do.

Inputs from the UI (button presses, potentiometer, PIR trigger) enter through
`inputs`; everything else is driven by the virtual clock `t` (seconds).
"""
from __future__ import annotations

import math

from ..core.circuit import build_lib


def _signal_map(board: str, components: list[dict], connections: list[dict], lib: dict) -> dict:
    """component id -> {pin id: board pin id}"""
    out: dict[str, dict] = {}
    for conn in connections:
        frm, to = conn.get("from", {}), conn.get("to", {})
        for ref, other in ((frm, to), (to, frm)):
            if other.get("component") == "board" and ref.get("component") != "board":
                out.setdefault(ref["component"], {})[ref["pin"]] = other["pin"]
    return out


def _pins_to(connections: list[dict], cid: str) -> list[tuple[str, str, str]]:
    """[(other_component, pin_of_cid, other_pin)] — component-to-component wires."""
    out = []
    for c in connections:
        frm, to = c.get("from", {}), c.get("to", {})
        if frm.get("component") == cid and to.get("component") != "board" and to.get("component") != cid:
            out.append((to["component"], frm["pin"], to["pin"]))
        if to.get("component") == cid and frm.get("component") != "board" and frm.get("component") != cid:
            out.append((frm["component"], to["pin"], frm["pin"]))
    return out


def _soil_state(t: float) -> tuple[int, bool]:
    """Analog reading (0=wet, 1023=dry) + dry flag for a soil moisture sensor."""
    value = int(700 - 200 * math.sin(t / 3))
    return value, value > 600


def simulate_tick(board_id: str, components: list[dict], connections: list[dict],
                  t: float, inputs: dict | None = None,
                  custom_components: list[dict] | None = None) -> dict:
    """One virtual instant. Returns per-component states + board pin states."""
    lib = build_lib(custom_components)
    inputs = inputs or {}
    sig = _signal_map(board_id, components, connections, lib)
    pins: dict[str, dict] = {}           # board pin id -> {value, mode}
    comp_states: list[dict] = []
    relay_on: dict[str, bool] = {}       # component id -> relay energized

    def set_pin(pin: str, value, mode: str = "out"):
        pins[pin] = {"value": value, "mode": mode}

    # Pass 1: sensor-driven control signals + relay states. Motors downstream
    # depend on relays, so evaluate relays before any driven load (component
    # order in the project is not guaranteed).
    # Soil readings are computed here (with the UI moisture override blended
    # back toward the natural curve, so a watered plant gradually dries out)
    # and shared with the pass-2 component evaluation.
    soil_reading: dict[str, int] = {}
    for inst in components:
        if inst.get("part") == "soil_moisture":
            natural, _ = _soil_state(t)
            inp = inputs.get(inst["id"], {})
            if "moisture" in inp:
                # blend the user-set moisture back toward the natural curve
                blended = 0.96 * float(inp["moisture"]) + 0.04 * natural
                soil_reading[inst["id"]] = max(0, min(1023, int(blended)))
            else:
                soil_reading[inst["id"]] = natural
        elif inst.get("part") == "relay_module":
            relay_on[inst["id"]] = (t % 4.0) < 2.0
    # Relays that actually drive a load (pump/fan/motor/solenoid wired through
    # their switch contacts) follow the soil state — the classic watering loop.
    # Bare relays, or relays in unrelated loops, keep their deterministic cycle.
    if soil_reading:
        soil_dry = any(v > 600 for v in soil_reading.values())
        part_of = {inst["id"]: inst.get("part") for inst in components}
        for cid in relay_on:
            # a relay drives a load when one of its switch contacts (com/no/nc)
            # is wired to a load terminal
            drives_load = any(
                own_pin in ("com", "no", "nc")
                and part_of.get(other) in ("pump", "fan", "dc_motor", "solenoid")
                for other, own_pin, _other_pin in _pins_to(connections, cid)
            )
            if drives_load:
                relay_on[cid] = soil_dry

    for inst in components:
        comp = lib.get(inst.get("part", ""))
        if not comp:
            continue
        cid, ref, slug = inst["id"], inst.get("ref") or inst["id"].upper(), inst["part"]
        p = sig.get(cid, {})
        inp = inputs.get(cid, {})
        state: dict = {"id": cid, "ref": ref, "part": slug, "name": comp["name"], "on": False}

        if slug == "relay_module":
            on = relay_on[cid]
            state["on"] = on
            state["text"] = "ON" if on else "OFF"
            if "in" in p:
                set_pin(p["in"], "HIGH" if on else "LOW", "out")
        elif slug == "led":
            pin = p.get("anode")
            on = (t % 1.0) < 0.5  # 1 Hz blink, like the generated toggle()
            state["on"] = on
            state["brightness"] = 255 if on else 8
            state["color"] = "#ff2d20"
            if pin:
                set_pin(pin, "HIGH" if on else "LOW", "out")
        elif slug == "rgb_led":
            phase = t * 2
            colors = [(255, 60, 60), (60, 255, 60), (60, 60, 255), (255, 255, 60)]
            c = colors[int(phase) % len(colors)]
            state["on"] = True
            state["color"] = "#%02x%02x%02x" % c
            for name, val in (("r", c[0]), ("g", c[1]), ("b", c[2])):
                if name in p:
                    set_pin(p[name], "PWM:%d" % val, "out")
        elif slug == "push_button":
            pressed = bool(inp.get("pressed", False))
            state["on"] = pressed
            state["pressed"] = pressed
            if "pin1" in p:
                # INPUT_PULLUP: pressed → LOW
                set_pin(p["pin1"], 0 if pressed else 1, "in")
        elif slug == "switch":
            on = bool(inp.get("on", False))
            state["on"] = on
            if "out" in p:
                set_pin(p["out"], "HIGH" if on else "LOW", "out")
        elif slug == "potentiometer":
            value = int(inp.get("value", 512))
            state["value"] = value
            if "wiper" in p:
                set_pin(p["wiper"], value, "in")
        elif slug == "buzzer":
            on = (t % 1.0) < 0.25
            state["on"] = on
            state["frequency"] = 440
            if "plus" in p:
                set_pin(p["plus"], "PWM:440" if on else "LOW", "out")
        elif slug == "servo":
            angle = round(90 + 80 * math.sin(2 * math.pi * t / 4), 1)
            state["on"] = True
            state["angle"] = angle
            if "signal" in p:
                set_pin(p["signal"], f"PWM:{(1500 + int(angle / 180 * 1000))}us", "out")
        elif slug in ("dht11", "dht22"):
            temp = round(24.0 + 2.0 * math.sin(t / 6), 1)
            hum = round(55.0 + 6.0 * math.sin(t / 3), 1)
            state["temp"] = temp
            state["humidity"] = hum
            state["text"] = f"{temp:.1f}C  {hum:.0f}%"
            if "data" in p:
                set_pin(p["data"], "HIGH", "in")  # one-wire activity
        elif slug == "hcsr04":
            natural = round(max(2.0, 30.0 + 22.0 * math.sin(t / 2)), 1)
            dist = round(max(2.0, min(400.0, float(inp.get("distance", natural)))), 1)
            state["distance"] = dist
            state["text"] = f"{dist:.1f} cm"
            if "echo" in p:
                set_pin(p["echo"], "HIGH", "in")
        elif slug == "pir":
            motion = bool(inp.get("motion", (t % 5.0) < 1.0))
            state["motion"] = motion
            state["on"] = motion
            if "out" in p:
                set_pin(p["out"], "HIGH" if motion else "LOW", "in")
        elif slug == "soil_moisture":
            value = soil_reading.get(cid, _soil_state(t)[0])
            dry = value > 600
            state["value"] = value
            state["text"] = "DRY" if dry else "WET"
            if "ao" in p:
                set_pin(p["ao"], value, "in")
            if "do" in p:
                set_pin(p["do"], "HIGH" if dry else "LOW", "in")
        elif slug == "ldr":
            value = int(inp.get("light", 512 + 400 * math.sin(t / 4)))
            value = max(0, min(1023, value))
            state["value"] = value
        elif slug == "oled_ssd1306":
            state["text"] = "CircuitMind\nTemp: --.-\nStatus: OK"
            state["on"] = True
        elif slug == "lcd_i2c":
            state["text"] = "CircuitMind AI"
            state["on"] = True
        elif slug == "lcd16x2":
            state["text"] = "CircuitMind AI"
            state["on"] = True
        elif slug == "neopixel":
            hue = (t * 60) % 360
            state["color"] = _hsv(hue, 1.0, 1.0)
            state["on"] = True
            if "din" in p:
                set_pin(p["din"], "PWM:800000", "out")
        elif slug in ("dc_motor", "fan", "pump", "solenoid"):
            # driven by a relay? else direct (validation flags it, sim still shows it)
            driven = False
            for other, own_pin, other_pin in _pins_to(connections, cid):
                if other in relay_on and relay_on[other] and other_pin in ("no", "com"):
                    driven = True
                    break
            on = driven
            state["on"] = on
            state["speed"] = 100 if on else 0
            state["text"] = "RUNNING" if on else "STOPPED"
        elif slug == "stepper":
            state["on"] = (t % 2.0) < 1.0
            state["step"] = int(t * 100) % 2048
        elif slug == "motor_driver":
            state["on"] = (t % 4.0) < 2.0
            if "ena" in p:
                set_pin(p["ena"], "PWM:255", "out")
        elif comp.get("interface") in ("digital", "analog") and p:
            # generic sensor/actuator: mirror first signal pin
            first = next((pid for pid in p if pid not in ("vcc", "gnd", "plus", "minus", "sda", "scl")), None)
            if first:
                state["value"] = int(512 + 300 * math.sin(t / 3))
                state["text"] = f"val {state['value']}"
                set_pin(p[first], state["value"], "in")

        comp_states.append(state)

    return {"t": round(t, 2), "components": comp_states, "pins": pins}


def _hsv(h: float, s: float, v: float) -> str:
    c = v * s
    x = c * (1 - abs((h / 60.0) % 2 - 1))
    m = v - c
    r, g, b = ((c, x, 0) if h < 120 else (x, c, 0) if h < 240 else (0, c, x) if h < 360 else (0, 0, 0))
    return "#%02x%02x%02x" % (int((r + m) * 255), int((g + m) * 255), int((b + m) * 255))
