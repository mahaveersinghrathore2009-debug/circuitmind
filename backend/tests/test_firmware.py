"""Firmware generator + code↔circuit synchronization tests."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.firmware.arduino import generate_arduino, is_out_of_date  # noqa: E402


def conn(wid, comp, pin, target_comp, target_pin):
    return {"id": wid, "from": {"component": comp, "pin": pin},
            "to": {"component": target_comp, "pin": target_pin}}


def test_generates_led_code_with_pin_constant():
    comps = [{"id": "c1", "part": "led", "ref": "LED1"}, {"id": "c2", "part": "resistor", "ref": "R1"}]
    conns = [
        conn("w1", "c1", "anode", "board", "D13"),
        conn("w2", "c1", "cathode", "board", "GND"),
    ]
    result = generate_arduino("arduino_uno", comps, conns)
    assert "#define LED1_PIN 13" in result["code"]
    assert "pinMode(13, OUTPUT)" in result["code"]
    assert result["mapping"] == {"LED1": "D13"}


def test_code_circuit_sync_detects_change():
    comps = [{"id": "c1", "part": "led", "ref": "LED1"}, {"id": "c2", "part": "resistor", "ref": "R1"}]
    conns_d13 = [
        conn("w1", "c1", "anode", "board", "D13"),
        conn("w2", "c1", "cathode", "board", "GND"),
    ]
    first = generate_arduino("arduino_uno", comps, conns_d13)

    # User moves LED from D13 → D8; old code is now out of date.
    conns_d8 = [
        conn("w1", "c1", "anode", "board", "D8"),
        conn("w2", "c1", "cathode", "board", "GND"),
    ]
    assert is_out_of_date(first, "arduino_uno", comps, conns_d8) is True
    assert is_out_of_date(first, "arduino_uno", comps, conns_d13) is False

    regenerated = generate_arduino("arduino_uno", comps, conns_d8)
    assert "#define LED1_PIN 8" in regenerated["code"]


def test_dht_and_servo_include_libraries():
    comps = [
        {"id": "c1", "part": "dht22", "ref": "SEN1"},
        {"id": "c2", "part": "servo", "ref": "M1"},
    ]
    conns = [
        conn("w1", "c1", "vcc", "board", "5V"),
        conn("w2", "c1", "gnd", "board", "GND"),
        conn("w3", "c1", "data", "board", "D2"),
        conn("w4", "c2", "vcc", "board", "5V"),
        conn("w5", "c2", "gnd", "board", "GND"),
        conn("w6", "c2", "signal", "board", "D9"),
    ]
    result = generate_arduino("arduino_uno", comps, conns)
    assert "#include <DHT.h>" in result["code"]
    assert "#include <Servo.h>" in result["code"]
    assert "DHT sen1(2, DHT22)" in result["code"]
