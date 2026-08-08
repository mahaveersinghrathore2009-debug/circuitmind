"""Simulation engine tests — deterministic behavior, inputs, pin states."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.simulation.engine import simulate_tick  # noqa: E402


def conn(wid, comp, pin, target_comp, target_pin):
    return {"id": wid, "from": {"component": comp, "pin": pin},
            "to": {"component": target_comp, "pin": target_pin}}


def test_led_blinks_on_d13():
    comps = [{"id": "c1", "part": "led", "ref": "LED1"}]
    conns = [conn("w1", "c1", "anode", "board", "D13"), conn("w2", "c1", "cathode", "board", "GND")]
    on = simulate_tick("arduino_uno", comps, conns, t=0.1)
    off = simulate_tick("arduino_uno", comps, conns, t=0.6)
    assert on["components"][0]["on"] is True
    assert on["pins"]["D13"]["value"] == "HIGH"
    assert off["components"][0]["on"] is False
    assert off["pins"]["D13"]["value"] == "LOW"


def test_button_input_reflects_on_pin():
    comps = [{"id": "c1", "part": "push_button", "ref": "SW1"}]
    conns = [conn("w1", "c1", "pin1", "board", "D2"), conn("w2", "c1", "pin2", "board", "GND")]
    idle = simulate_tick("arduino_uno", comps, conns, t=0.0)
    pressed = simulate_tick("arduino_uno", comps, conns, t=0.0, inputs={"c1": {"pressed": True}})
    assert idle["pins"]["D2"]["value"] == 1
    assert pressed["pins"]["D2"]["value"] == 0
    assert pressed["components"][0]["pressed"] is True


def test_servo_sweeps():
    comps = [{"id": "c1", "part": "servo", "ref": "M1"}]
    conns = [conn("w1", "c1", "vcc", "board", "5V"), conn("w2", "c1", "gnd", "board", "GND"),
             conn("w3", "c1", "signal", "board", "D9")]
    a = simulate_tick("arduino_uno", comps, conns, t=0.0)["components"][0]["angle"]
    b = simulate_tick("arduino_uno", comps, conns, t=1.0)["components"][0]["angle"]
    assert 0 <= a <= 180 and 0 <= b <= 180
    assert a != b


def test_pump_runs_when_relay_energized():
    comps = [
        {"id": "c1", "part": "relay_module", "ref": "K1"},
        {"id": "c2", "part": "pump", "ref": "M1"},
    ]
    conns = [
        conn("w1", "c1", "vcc", "board", "5V"), conn("w2", "c1", "gnd", "board", "GND"), conn("w3", "c1", "in", "board", "D9"),
        conn("w4", "c1", "com", "board", "5V"),
        conn("w5", "c2", "plus", "c1", "no"), conn("w6", "c2", "minus", "board", "GND"),
    ]
    on_tick = simulate_tick("arduino_uno", comps, conns, t=0.5)   # relay ON window
    off_tick = simulate_tick("arduino_uno", comps, conns, t=3.5)  # relay OFF window
    pump_on = next(c for c in on_tick["components"] if c["part"] == "pump")
    pump_off = next(c for c in off_tick["components"] if c["part"] == "pump")
    assert pump_on["on"] is True
    assert pump_off["on"] is False


def test_pump_before_relay_in_list_still_driven():
    # Plant-watering template lists the pump BEFORE the relay — the engine must
    # evaluate relays first regardless of component order.
    comps = [
        {"id": "c2", "part": "pump", "ref": "M1"},
        {"id": "c3", "part": "relay_module", "ref": "K1"},
    ]
    conns = [
        conn("w1", "c3", "vcc", "board", "5V"), conn("w2", "c3", "gnd", "board", "GND"), conn("w3", "c3", "in", "board", "D9"),
        conn("w4", "c3", "com", "board", "5V"),
        conn("w5", "c2", "plus", "c3", "no"), conn("w6", "c2", "minus", "board", "GND"),
    ]
    on_tick = simulate_tick("arduino_uno", comps, conns, t=0.5)
    pump = next(c for c in on_tick["components"] if c["part"] == "pump")
    relay = next(c for c in on_tick["components"] if c["part"] == "relay_module")
    assert relay["on"] is True
    assert pump["on"] is True


def test_relay_follows_soil_moisture():
    # With a soil sensor present, the relay tracks dry/wet so the watering
    # loop is coherent: dry soil → relay on → pump running.
    comps = [
        {"id": "c1", "part": "soil_moisture", "ref": "SEN1"},
        {"id": "c3", "part": "relay_module", "ref": "K1"},
        {"id": "c2", "part": "pump", "ref": "M1"},
    ]
    conns = [
        conn("w1", "c1", "vcc", "board", "5V"), conn("w2", "c1", "gnd", "board", "GND"), conn("w3", "c1", "ao", "board", "A0"),
        conn("w4", "c3", "vcc", "board", "5V"), conn("w5", "c3", "gnd", "board", "GND"), conn("w6", "c3", "in", "board", "D9"),
        conn("w7", "c3", "com", "board", "5V"),
        conn("w8", "c2", "plus", "c3", "no"), conn("w9", "c2", "minus", "board", "GND"),
    ]
    dry_tick = simulate_tick("arduino_uno", comps, conns, t=0.0)   # soil DRY (700 > 600)
    wet_tick = simulate_tick("arduino_uno", comps, conns, t=3.0)  # soil WET (≈532 < 600)
    relay = next(c for c in dry_tick["components"] if c["part"] == "relay_module")
    pump = next(c for c in dry_tick["components"] if c["part"] == "pump")
    assert relay["on"] is True
    assert pump["on"] is True
    wet_relay = next(c for c in wet_tick["components"] if c["part"] == "relay_module")
    wet_pump = next(c for c in wet_tick["components"] if c["part"] == "pump")
    assert wet_relay["on"] is False
    assert wet_pump["on"] is False


def test_bare_relay_keeps_cycle_without_soil_sensor():
    # No soil sensor in the circuit → the relay keeps its deterministic 4s cycle.
    comps = [{"id": "c1", "part": "relay_module", "ref": "K1"}]
    conns = [conn("w1", "c1", "vcc", "board", "5V"), conn("w2", "c1", "gnd", "board", "GND"),
             conn("w3", "c1", "in", "board", "D9")]
    on = next(c for c in simulate_tick("arduino_uno", comps, conns, t=0.5)["components"] if c["part"] == "relay_module")
    off = next(c for c in simulate_tick("arduino_uno", comps, conns, t=3.5)["components"] if c["part"] == "relay_module")
    assert on["on"] is True
    assert off["on"] is False


def test_unrelated_relay_not_driven_by_soil():
    # A relay NOT wired to a load keeps cycling even when a soil sensor exists.
    comps = [
        {"id": "c1", "part": "soil_moisture", "ref": "SEN1"},
        {"id": "c2", "part": "relay_module", "ref": "K1"},  # bare, drives nothing
    ]
    conns = [
        conn("w1", "c1", "vcc", "board", "5V"), conn("w2", "c1", "gnd", "board", "GND"), conn("w3", "c1", "ao", "board", "A0"),
        conn("w4", "c2", "vcc", "board", "5V"), conn("w5", "c2", "gnd", "board", "GND"), conn("w6", "c2", "in", "board", "D9"),
    ]
    # Soil is dry at t=0 — a load-driving relay would be ON. The bare relay cycles: off at t=3.5.
    relay = next(c for c in simulate_tick("arduino_uno", comps, conns, t=3.5)["components"] if c["part"] == "relay_module")
    assert relay["on"] is False


def test_pir_input_triggers_motion():
    comps = [{"id": "c1", "part": "pir", "ref": "S1"}]
    conns = [conn("w1", "c1", "vcc", "board", "5V"), conn("w2", "c1", "gnd", "board", "GND"),
             conn("w3", "c1", "out", "board", "D7")]
    idle = simulate_tick("arduino_uno", comps, conns, t=4.0)
    trig = simulate_tick("arduino_uno", comps, conns, t=4.0, inputs={"c1": {"motion": True}})
    assert idle["components"][0]["motion"] is False
    assert trig["components"][0]["motion"] is True
    assert trig["pins"]["D7"]["value"] == "HIGH"


def test_dht_reports_values():
    comps = [{"id": "c1", "part": "dht22", "ref": "SEN1"}]
    conns = [conn("w1", "c1", "vcc", "board", "5V"), conn("w2", "c1", "gnd", "board", "GND"),
             conn("w3", "c1", "data", "board", "D2")]
    st = simulate_tick("arduino_uno", comps, conns, t=3.0)["components"][0]
    assert -10 <= st["temp"] <= 60
    assert 0 <= st["humidity"] <= 100


def test_hcsr04_distance_override():
    comps = [{"id": "c1", "part": "hcsr04", "ref": "S1"}]
    conns = [conn("w1", "c1", "vcc", "board", "5V"), conn("w2", "c1", "gnd", "board", "GND"),
             conn("w3", "c1", "trig", "board", "D7"), conn("w4", "c1", "echo", "board", "D6")]
    st = simulate_tick("arduino_uno", comps, conns, t=0.0, inputs={"c1": {"distance": 12}})["components"][0]
    assert st["distance"] == 12.0


def test_ldr_light_override():
    comps = [{"id": "c1", "part": "ldr", "ref": "L1"}]
    conns = [conn("w1", "c1", "pin1", "board", "5V"), conn("w2", "c1", "pin2", "board", "A0")]
    st = simulate_tick("arduino_uno", comps, conns, t=0.0, inputs={"c1": {"light": 1000}})["components"][0]
    assert st["value"] == 1000


def test_soil_moisture_override_warms_plant_loop():
    # Watering the soil (low reading) must de-energize the load-driving relay
    # even when the natural curve says DRY.
    comps = [
        {"id": "c1", "part": "soil_moisture", "ref": "SEN1"},
        {"id": "c3", "part": "relay_module", "ref": "K1"},
        {"id": "c2", "part": "pump", "ref": "M1"},
    ]
    conns = [
        conn("w1", "c1", "vcc", "board", "5V"), conn("w2", "c1", "gnd", "board", "GND"), conn("w3", "c1", "ao", "board", "A0"),
        conn("w4", "c3", "vcc", "board", "5V"), conn("w5", "c3", "gnd", "board", "GND"), conn("w6", "c3", "in", "board", "D9"),
        conn("w7", "c3", "com", "board", "5V"),
        conn("w8", "c2", "plus", "c3", "no"), conn("w9", "c2", "minus", "board", "GND"),
    ]
    dry_tick = simulate_tick("arduino_uno", comps, conns, t=0.0)  # natural curve: DRY (700)
    pump_dry = next(c for c in dry_tick["components"] if c["part"] == "pump")
    assert pump_dry["on"] is True
    # water it: moisture=150 → relay must release, pump stops
    watered = simulate_tick("arduino_uno", comps, conns, t=0.0, inputs={"c1": {"moisture": 150}})
    pump_wet = next(c for c in watered["components"] if c["part"] == "pump")
    relay_wet = next(c for c in watered["components"] if c["part"] == "relay_module")
    assert relay_wet["on"] is False
    assert pump_wet["on"] is False
    # the override blends back toward the natural curve over time
    later = simulate_tick("arduino_uno", comps, conns, t=15.0, inputs={"c1": {"moisture": 150}})
    soil_later = next(c for c in later["components"] if c["part"] == "soil_moisture")
    assert soil_later["value"] > 150  # drying out again
