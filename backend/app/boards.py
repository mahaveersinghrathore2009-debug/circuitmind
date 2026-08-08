"""Board definitions with full pin maps.

Each pin carries:
  id          — the pin label the user sees (D13, A0, 5V, ...)
  caps        — capabilities: digital_io, digital_in, digital_out, analog,
                pwm, i2c_sda, i2c_scl, spi_ss/sck/mosi/miso, uart_tx/rx,
                power_5v, power_3v3, power_vin, ground
  number      — the number used in Arduino code (digitalWrite(x)), or "A0"
                for analog pins (used with analogRead)
  voltage     — nominal rail voltage for power pins / logic level

Layout rows are consumed by the frontend canvas to draw the board.
"""


def P(pid: str, caps: list[str], number=None, voltage=None, x=0.0, y=0.0):
    return {"id": pid, "caps": caps, "number": number, "voltage": voltage, "x": x, "y": y}


ARDUINO_DIGITAL = [
    P("D0", ["digital_io", "uart_rx"], number=0),
    P("D1", ["digital_io", "uart_tx"], number=1),
    P("D2", ["digital_io"], number=2),
    P("D3", ["digital_io", "pwm"], number=3),
    P("D4", ["digital_io"], number=4),
    P("D5", ["digital_io", "pwm"], number=5),
    P("D6", ["digital_io", "pwm"], number=6),
    P("D7", ["digital_io"], number=7),
    P("D8", ["digital_io"], number=8),
    P("D9", ["digital_io", "pwm"], number=9),
    P("D10", ["digital_io", "pwm", "spi_ss"], number=10),
    P("D11", ["digital_io", "pwm", "spi_mosi"], number=11),
    P("D12", ["digital_io", "spi_miso"], number=12),
    P("D13", ["digital_io", "spi_sck"], number=13),
]
ARDUINO_ANALOG = [
    P("A0", ["analog", "digital_io"], number="A0"),
    P("A1", ["analog", "digital_io"], number="A1"),
    P("A2", ["analog", "digital_io"], number="A2"),
    P("A3", ["analog", "digital_io"], number="A3"),
    P("A4", ["analog", "digital_io", "i2c_sda"], number="A4"),
    P("A5", ["analog", "digital_io", "i2c_scl"], number="A5"),
]
ARDUINO_POWER = [
    P("5V", ["power_5v"], voltage=5.0),
    P("3V3", ["power_3v3"], voltage=3.3),
    P("VIN", ["power_vin"], voltage=7.0),
    P("GND", ["ground"]),
    P("GND2", ["ground"]),
]

BOARDS: dict[str, dict] = {
    "arduino_uno": {
        "name": "Arduino Uno",
        "voltage": 5.0,
        "pwm_pins": ["D3", "D5", "D6", "D9", "D10", "D11"],
        "i2c": {"sda": "A4", "scl": "A5"},
        "spi": {"ss": "D10", "sck": "D13", "mosi": "D11", "miso": "D12"},
        "uart": {"tx": "D1", "rx": "D0"},
        "rows": [
            {"label": "Digital", "pins": ARDUINO_DIGITAL},
            {"label": "Analog", "pins": ARDUINO_ANALOG},
            {"label": "Power", "pins": ARDUINO_POWER},
        ],
    },
    "arduino_nano": {
        "name": "Arduino Nano",
        "voltage": 5.0,
        "pwm_pins": ["D3", "D5", "D6", "D9", "D10", "D11"],
        "i2c": {"sda": "A4", "scl": "A5"},
        "spi": {"ss": "D10", "sck": "D13", "mosi": "D11", "miso": "D12"},
        "uart": {"tx": "D1", "rx": "D0"},
        "rows": [
            {"label": "Digital", "pins": ARDUINO_DIGITAL},
            {"label": "Analog", "pins": ARDUINO_ANALOG},
            {"label": "Power", "pins": ARDUINO_POWER},
        ],
    },
    "arduino_mega": {
        "name": "Arduino Mega 2560",
        "voltage": 5.0,
        "pwm_pins": ["D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10", "D11", "D12", "D13"],
        "i2c": {"sda": "D20", "scl": "D21"},
        "spi": {"ss": "D53", "sck": "D52", "mosi": "D51", "miso": "D50"},
        "uart": {"tx": "D1", "rx": "D0"},
        "rows": [
            {
                "label": "Digital",
                "pins": [
                    P(f"D{i}", ["digital_io", "pwm"] if i in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13) else ["digital_io"], number=i)
                    for i in range(0, 14)
                ],
            },
            {
                "label": "Digital 22-53",
                "pins": [P(f"D{i}", ["digital_io"], number=i) for i in range(22, 54)],
            },
            {"label": "Analog", "pins": [P(f"A{i}", ["analog", "digital_io"], number=f"A{i}") for i in range(16)]},
            {"label": "Power", "pins": ARDUINO_POWER},
        ],
    },
    "esp32_devkit": {
        "name": "ESP32 DevKit V1",
        "voltage": 3.3,
        "pwm_pins": ["D2", "D4", "D5", "D12", "D13", "D14", "D15", "D16", "D17", "D18", "D19", "D21", "D22", "D23", "D25", "D26", "D27", "D32", "D33"],
        "i2c": {"sda": "D21", "scl": "D22"},
        "spi": {"ss": "D5", "sck": "D18", "mosi": "D23", "miso": "D19"},
        "uart": {"tx": "D1", "rx": "D3"},
        "rows": [
            {
                "label": "GPIO",
                "pins": [
                    P(f"D{i}", ["digital_io", "pwm", "analog"] if i in (32, 33, 34, 35, 36, 39) else (["digital_io", "pwm", "i2c_sda"] if i == 21 else (["digital_io", "pwm", "i2c_scl"] if i == 22 else (["digital_io", "pwm"] if i in (2, 4, 5, 12, 13, 14, 15, 16, 17, 18, 19, 23, 25, 26, 27) else ["digital_io"]))), number=i)
                    for i in (0, 2, 4, 5, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33, 34, 35, 36, 39)
                ],
            },
            {
                "label": "UART",
                "pins": [P("D1", ["digital_io", "uart_tx"], number=1), P("D3", ["digital_io", "uart_rx"], number=3)],
            },
            {
                "label": "Power",
                "pins": [P("5V", ["power_5v"], voltage=5.0), P("3V3", ["power_3v3"], voltage=3.3), P("VIN", ["power_vin"], voltage=7.0), P("GND", ["ground"]), P("GND2", ["ground"])],
            },
        ],
    },
    "esp8266_nodemcu": {
        "name": "ESP8266 NodeMCU",
        "voltage": 3.3,
        "pwm_pins": ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8"],
        "i2c": {"sda": "D2", "scl": "D1"},
        "spi": {"ss": "D8", "sck": "D5", "mosi": "D7", "miso": "D6"},
        "uart": {"tx": "D10", "rx": "D9"},
        "rows": [
            {
                "label": "GPIO",
                "pins": [
                    P(f"D{i}", ["digital_io", "pwm", "analog"] if i == 0 else ["digital_io", "pwm"], number={0: 16, 1: 5, 2: 4, 3: 0, 4: 2, 5: 14, 6: 12, 7: 13, 8: 15}[i])
                    for i in range(0, 9)
                ],
            },
            {"label": "Analog", "pins": [P("A0", ["analog"], number="A0")]},
            {
                "label": "Power",
                "pins": [P("VIN", ["power_vin"], voltage=5.0), P("3V3", ["power_3v3"], voltage=3.3), P("GND", ["ground"]), P("GND2", ["ground"])],
            },
        ],
    },
    "rpi_pico": {
        "name": "Raspberry Pi Pico",
        "voltage": 3.3,
        "pwm_pins": [f"GP{i}" for i in range(0, 30)],
        "i2c": {"sda": "GP0", "scl": "GP1"},
        "spi": {"ss": "GP5", "sck": "GP2", "mosi": "GP3", "miso": "GP4"},
        "uart": {"tx": "GP0", "rx": "GP1"},
        "rows": [
            {
                "label": "GPIO 0-15",
                "pins": [P(f"GP{i}", ["digital_io", "pwm"], number=i) for i in range(0, 16)],
            },
            {
                "label": "GPIO 16-29",
                "pins": [P(f"GP{i}", ["digital_io", "pwm"] if i < 28 else (["digital_io", "pwm", "analog"] if i == 28 else ["digital_io", "pwm", "analog"]), number=i) for i in range(16, 30)],
            },
            {
                "label": "Power",
                "pins": [P("VSYS", ["power_vin"], voltage=5.0), P("3V3", ["power_3v3"], voltage=3.3), P("AGND", ["ground"]), P("GND", ["ground"]), P("GND2", ["ground"])],
            },
        ],
    },
}


def get_board(board_id: str) -> dict | None:
    return BOARDS.get(board_id)


def all_pins(board_id: str) -> list[dict]:
    board = BOARDS.get(board_id)
    if not board:
        return []
    out = []
    for row in board["rows"]:
        out.extend(row["pins"])
    return out


def find_pin(board_id: str, pin_id: str) -> dict | None:
    for pin in all_pins(board_id):
        if pin["id"] == pin_id:
            return pin
    return None


def digital_number(board_id: str, pin_id: str) -> str:
    pin = find_pin(board_id, pin_id)
    return pin["number"] if pin and pin.get("number") is not None else pin_id
