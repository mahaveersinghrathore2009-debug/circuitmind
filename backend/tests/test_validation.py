"""Validation engine tests — the heart of the product.

"Did the AI give a nice answer?" is not tested. "Is the circuit
electrically valid?" is.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.validation import validate_circuit  # noqa: E402


def conn(wid, comp, pin, target_comp, target_pin):
    return {"id": wid, "from": {"component": comp, "pin": pin},
            "to": {"component": target_comp, "pin": target_pin}}


def led_circuit(extra_conns=None, components=None):
    comps = components or [
        {"id": "c1", "part": "led", "ref": "D1"},
        {"id": "c2", "part": "resistor", "ref": "R1"},
    ]
    conns = [
        conn("w1", "c1", "anode", "board", "D13"),
        conn("w2", "c1", "cathode", "board", "GND"),
    ]
    if extra_conns:
        conns.extend(extra_conns)
    return validate_circuit("arduino_uno", comps, conns)


def test_led_blink_is_valid():
    report = led_circuit()
    assert report["valid"] is True, report["issues"]


def test_unknown_part_is_error():
    report = led_circuit(components=[{"id": "c1", "part": "flux_capacitor", "ref": "X1"}])
    assert any(i["code"] == "UNKNOWN_PART" for i in report["issues"])
    assert report["valid"] is False


def test_unknown_pin_is_error():
    report = led_circuit(components=[{"id": "c1", "part": "led", "ref": "D1"}])
    # 'cathode' typo'd as 'kathode'
    report = validate_circuit("arduino_uno", [{"id": "c1", "part": "led", "ref": "D1"}],
                              [conn("w1", "c1", "kathode", "board", "GND")])
    assert any(i["code"] == "UNKNOWN_PIN" for i in report["issues"])


def test_pin_conflict_on_board():
    comps = [
        {"id": "c1", "part": "led", "ref": "D1"},
        {"id": "c2", "part": "led", "ref": "D2"},
        {"id": "c3", "part": "resistor", "ref": "R1"},
        {"id": "c4", "part": "resistor", "ref": "R2"},
    ]
    conns = [
        conn("w1", "c1", "anode", "board", "D13"),
        conn("w2", "c1", "cathode", "board", "GND"),
        conn("w3", "c2", "anode", "board", "D13"),  # conflict!
        conn("w4", "c2", "cathode", "board", "GND"),
    ]
    report = validate_circuit("arduino_uno", comps, conns)
    assert any(i["code"] == "PIN_CONFLICT" for i in report["issues"])


def test_missing_ground_is_error():
    comps = [{"id": "c1", "part": "dht22", "ref": "SEN1"}]
    conns = [
        conn("w1", "c1", "vcc", "board", "5V"),
        conn("w2", "c1", "data", "board", "D2"),
        # no GND
    ]
    report = validate_circuit("arduino_uno", comps, conns)
    assert any(i["code"] == "MISSING_GND" for i in report["issues"])
    assert report["valid"] is False


def test_power_to_signal_rejected():
    report = validate_circuit(
        "arduino_uno",
        [{"id": "c1", "part": "led", "ref": "D1"}],
        [conn("w1", "c1", "anode", "board", "5V"), conn("w2", "c1", "cathode", "board", "GND")],
    )
    assert any(i["code"] == "POWER_TO_SIGNAL" for i in report["issues"])


def test_servo_requires_pwm_pin():
    comps = [{"id": "c1", "part": "servo", "ref": "M1"}]
    conns = [
        conn("w1", "c1", "vcc", "board", "5V"),
        conn("w2", "c1", "gnd", "board", "GND"),
        conn("w3", "c1", "signal", "board", "D2"),  # D2 is not PWM on Uno
    ]
    report = validate_circuit("arduino_uno", comps, conns)
    assert any(i["code"] == "PIN_TYPE" for i in report["issues"])


def test_motor_needs_driver():
    comps = [{"id": "c1", "part": "dc_motor", "ref": "M1"}]
    conns = [
        conn("w1", "c1", "in1", "board", "D5"),
        conn("w2", "c1", "in2", "board", "GND"),
    ]
    report = validate_circuit("arduino_uno", comps, conns)
    assert any(i["code"] == "NEEDS_DRIVER" for i in report["issues"])


def test_led_without_resistor_warns():
    report = led_circuit(components=[{"id": "c1", "part": "led", "ref": "D1"}])
    assert any(i["code"] == "LED_NO_RESISTOR" for i in report["issues"])


def test_i2c_sda_must_meet_sda():
    comps = [{"id": "c1", "part": "oled_ssd1306", "ref": "DISP1"}]
    conns = [
        conn("w1", "c1", "vcc", "board", "5V"),
        conn("w2", "c1", "gnd", "board", "GND"),
        conn("w3", "c1", "sda", "board", "A5"),  # wrong — A5 is SCL
        conn("w4", "c1", "scl", "board", "A4"),
    ]
    report = validate_circuit("arduino_uno", comps, conns)
    assert any(i["code"] == "PROTOCOL_MISMATCH" for i in report["issues"])


def test_unknown_board():
    report = validate_circuit("atari_2600", [], [])
    assert any(i["code"] == "UNKNOWN_BOARD" for i in report["issues"])


def test_uart_must_cross_wire():
    # HC-05 TXD must go to the board's RX (D0), not its TX (D1).
    comps = [{"id": "c1", "part": "hc05", "ref": "BT1"}]
    wrong = [
        conn("w1", "c1", "vcc", "board", "5V"),
        conn("w2", "c1", "gnd", "board", "GND"),
        conn("w3", "c1", "txd", "board", "D1"),  # TX → TX is wrong
        conn("w4", "c1", "rxd", "board", "D0"),
    ]
    report = validate_circuit("arduino_uno", comps, wrong)
    assert any(i["code"] == "PROTOCOL_MISMATCH" for i in report["issues"])

    right = [
        conn("w1", "c1", "vcc", "board", "5V"),
        conn("w2", "c1", "gnd", "board", "GND"),
        conn("w3", "c1", "txd", "board", "D0"),  # TX → RX, crossed
        conn("w4", "c1", "rxd", "board", "D1"),
    ]
    report = validate_circuit("arduino_uno", comps, right)
    assert report["valid"] is True, report["issues"]


def test_custom_component_validation():
    custom = [{"slug": "my_sensor", "name": "My Sensor", "category": "sensor",
               "pins": [{"id": "vcc", "caps": ["power_5v"]}, {"id": "gnd", "caps": ["ground"]},
                        {"id": "out", "caps": ["analog"]}],
               "interface": "analog", "needs_power": True}]
    comps = [{"id": "c1", "part": "my_sensor", "ref": "SEN1"}]
    conns = [
        conn("w1", "c1", "vcc", "board", "5V"),
        conn("w2", "c1", "gnd", "board", "GND"),
        conn("w3", "c1", "out", "board", "A0"),
    ]
    report = validate_circuit("arduino_uno", comps, conns, custom)
    assert report["valid"] is True, report["issues"]
