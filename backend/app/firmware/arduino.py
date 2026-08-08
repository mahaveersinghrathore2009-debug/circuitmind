"""Arduino C++ firmware generator.

The circuit is the single source of truth: pin constants, setup() and loop()
are generated from the connections. A `sync_hash` derived from the wiring
lets the UI detect when the circuit changed after code was generated
(code ↔ circuit synchronization).
"""
from __future__ import annotations

import hashlib
import json

from ..boards import digital_number
from ..core.circuit import build_lib, component_pins, instance_by_id

LIB_DEPS = {
    "dht11": ["DHT.h"], "dht22": ["DHT.h"],
    "servo": ["Servo.h"],
    "oled_ssd1306": ["Adafruit_SSD1306.h", "Adafruit_GFX.h"],
    "lcd_i2c": ["LiquidCrystal_I2C.h"],
    "lcd16x2": ["LiquidCrystal.h"],
    "neopixel": ["Adafruit_NeoPixel.h"],
    "seven_segment": [], "hcsr04": [], "rc522": ["MFRC522.h"],
    "ds18b20": ["OneWire.h", "DallasTemperature.h"],
    "mpu6050": ["MPU6050.h", "Wire.h"],
    "nrf24l01": ["SPI.h", "RF24.h"],
    "hc05": ["SoftwareSerial.h"],
    "gps_module": ["SoftwareSerial.h", "TinyGPS++.h"],
    "ir_receiver": ["IRremote.h"],
    "led_matrix": ["LedControl.h"],
    "buzzer": [], "pir": [], "soil_moisture": [], "push_button": [],
    "led": [], "rgb_led": [], "relay_module": [], "bmp280": ["Adafruit_BMP280.h"],
}


def _signal_map(board: str, components: list[dict], connections: list[dict], lib: dict) -> dict:
    """component id -> {pin id: board pin id} for signal wires to the board."""
    out: dict[str, dict] = {}
    for conn in connections:
        frm, to = conn.get("from", {}), conn.get("to", {})
        for ref, other in ((frm, to), (to, frm)):
            if other.get("component") == "board" and ref.get("component") != "board":
                out.setdefault(ref["component"], {})[ref["pin"]] = other["pin"]
    return out


def generate_arduino(board: str, components: list[dict], connections: list[dict],
                     custom_components: list[dict] | None = None) -> dict:
    lib = build_lib(custom_components)
    sig = _signal_map(board, components, connections, lib)
    mapping: dict[str, str] = {}
    includes: set[str] = set()
    setup_lines: list[str] = []
    loop_lines: list[str] = []
    extra: list[str] = []
    decls: list[str] = []

    for inst in components:
        cid = inst.get("id")
        comp = lib.get(inst.get("part", ""))
        if not comp:
            continue
        ref = inst.get("ref") or cid.upper()
        pins = sig.get(cid, {})
        p = lambda pid: digital_number(board, pins.get(pid, "")) if pins.get(pid) else None  # noqa: E731
        slug = inst.get("part")

        for dep in LIB_DEPS.get(slug, []):
            includes.add(dep)

        # Wire.h for anything I2C
        if comp.get("interface") == "i2c":
            includes.add("Wire.h")

        if slug == "led":
            pin = p("anode")
            if pin:
                mapping[ref] = pins["anode"]
                setup_lines.append(f"  pinMode({pin}, OUTPUT);")
                loop_lines.append(f"  digitalWrite({pin}, !digitalRead({pin}));  // toggle {ref}")
        elif slug == "rgb_led":
            pins_r = [p("r"), p("g"), p("b")]
            for name, pin in (("R", pins_r[0]), ("G", pins_r[1]), ("B", pins_r[2])):
                if pin:
                    mapping[f"{ref}.{name}"] = pin
                    setup_lines.append(f"  pinMode({pin}, OUTPUT);")
            loop_lines.append("  // Drive RGB channels with analogWrite() for colors")
        elif slug == "push_button":
            pin = p("pin1")
            if pin:
                mapping[ref] = pins["pin1"]
                setup_lines.append(f"  pinMode({pin}, INPUT_PULLUP);")
                loop_lines.append(f"  if (digitalRead({pin}) == LOW) {{ /* {ref} pressed */ }}")
        elif slug == "buzzer":
            pin = p("plus")
            if pin:
                mapping[ref] = pins["plus"]
                setup_lines.append(f"  pinMode({pin}, OUTPUT);")
                loop_lines.append(f"  tone({pin}, 440, 200);  // {ref} beep")
        elif slug == "servo":
            pin = p("signal")
            if pin:
                mapping[ref] = pins["signal"]
                decls.append(f"Servo {ref.lower()};")
                setup_lines.append(f"  {ref.lower()}.attach({pin});")
                loop_lines.append(f"  {ref.lower()}.write(90);  // {ref} → 90°")
        elif slug in ("dht11", "dht22"):
            pin = p("data")
            if pin:
                mapping[ref] = pins["data"]
                decls.append(f"DHT {ref.lower()}({pin}, {slug.upper()});")
                setup_lines.append(f"  {ref.lower()}.begin();")
                loop_lines.append(f"  float t = {ref.lower()}.readTemperature();")
                loop_lines.append(f"  float h = {ref.lower()}.readHumidity();")
                loop_lines.append(f"  Serial.print(\"{ref}: \"); Serial.print(t); Serial.print(\"C \"); Serial.println(h);")
        elif slug == "hcsr04":
            trig, echo = p("trig"), p("echo")
            if trig and echo:
                mapping[ref] = pins["trig"]
                setup_lines.append(f"  pinMode({trig}, OUTPUT); pinMode({echo}, INPUT);")
                loop_lines.append(f"  digitalWrite({trig}, LOW); delayMicroseconds(2); digitalWrite({trig}, HIGH); delayMicroseconds(10); digitalWrite({trig}, LOW);")
                loop_lines.append(f"  long cm = pulseIn({echo}, HIGH) / 58.0;  // {ref}")
                loop_lines.append(f"  Serial.print(\"{ref}: \"); Serial.print(cm); Serial.println(\" cm\");")
        elif slug == "pir":
            pin = p("out")
            if pin:
                mapping[ref] = pins["out"]
                setup_lines.append(f"  pinMode({pin}, INPUT);")
                loop_lines.append(f"  bool motion = digitalRead({pin}) == HIGH;  // {ref}")
        elif slug == "soil_moisture":
            pin = p("ao")
            if pin:
                mapping[ref] = pins["ao"]
                setup_lines.append(f"  pinMode({pin}, INPUT);")
                loop_lines.append(f"  int moisture = analogRead({pin});  // {ref} 0=wet 1023=dry")
        elif slug == "relay_module":
            pin = p("in")
            if pin:
                mapping[ref] = pins["in"]
                setup_lines.append(f"  pinMode({pin}, OUTPUT);")
                loop_lines.append(f"  digitalWrite({pin}, HIGH);  // {ref} ON")
        elif slug == "oled_ssd1306":
            # assumed I2C (address 0x3C) on the board's SDA/SCL
            decls.append("Adafruit_SSD1306 display(128, 64, &Wire, -1);")
            setup_lines.append("  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);")
            setup_lines.append("  display.clearDisplay();")
            loop_lines.append("  display.setTextSize(1); display.setTextColor(SSD1306_WHITE);")
            loop_lines.append("  display.setCursor(0,0); display.println(\"CircuitMind!\");")
            loop_lines.append("  display.display();")
        elif slug == "lcd_i2c":
            decls.append("LiquidCrystal_I2C lcd(0x27, 16, 2);")
            setup_lines.append("  lcd.init(); lcd.backlight();")
            loop_lines.append("  lcd.setCursor(0,0); lcd.print(\"CircuitMind\");")
        elif slug == "neopixel":
            pin = p("din")
            if pin:
                mapping[ref] = pins["din"]
                decls.append(f"Adafruit_NeoPixel strip({comp.get('metadata', {}).get('leds', 8)}, {pin}, NEO_GRB + NEO_KHZ800);")
                setup_lines.append("  strip.begin(); strip.show();")
                loop_lines.append("  strip.fill(strip.Color(255, 0, 0)); strip.show();  // red")
        elif slug == "rc522":
            # SS + RST come from the actual wiring (default D10/D9 on Uno)
            ss = p("sda") or "10"
            rst = p("rst") or "9"
            decls.append(f"MFRC522 mfrc522({ss}, {rst});")
            setup_lines.append("  SPI.begin(); mfrc522.PCD_Init();")
            loop_lines.append("  if (mfrc522.PICC_IsNewCardPresent() && mfrc522.PICC_ReadCardSerial()) {")
            loop_lines.append("    Serial.println(\"Card detected\"); mfrc522.PICC_HaltA();")
            loop_lines.append("  }")
            includes.add("SPI.h")
        elif slug in ("dc_motor", "fan", "pump", "solenoid"):
            loop_lines.append(f"  // {ref}: driven externally (relay/transistor) — see build guide")
        elif comp.get("interface") in ("digital", "analog"):
            # generic: assume first signal pin is the data pin
            sig_pins = {pid: pins[pid] for pid in pins if pins[pid] and pid not in ("vcc", "gnd", "plus", "minus", "sda", "scl")}
            if sig_pins:
                pid, bpin = next(iter(sig_pins.items()))
                mapping[ref] = bpin
                num = digital_number(board, bpin)
                if "analog" in (component_pins(comp).get(pid) or {}).get("caps", []):
                    setup_lines.append(f"  pinMode({num}, INPUT);")
                    loop_lines.append(f"  int val_{ref.lower()} = analogRead({num});  // {ref}")
                else:
                    setup_lines.append(f"  pinMode({num}, INPUT);")
                    loop_lines.append(f"  int val_{ref.lower()} = digitalRead({num});  // {ref}")

    header = "// Generated by CircuitMind — do not hand-edit pin numbers here.\n"
    header += "// Change the circuit, then regenerate the code.\n\n"
    if includes:
        header += "".join(f"#include <{i}>\n" for i in sorted(includes)) + "\n"
    constants = "".join(f"#define {ref.upper().replace('.', '_')}_PIN {digital_number(board, pin)}\n" for ref, pin in mapping.items())
    if constants:
        constants += "\n"

    body = f"void setup() {{\n  Serial.begin(9600);\n" + "\n".join(setup_lines) + "\n}\n\n"
    body += f"void loop() {{\n" + "\n".join(loop_lines) + "\n  delay(200);\n}\n"
    code = header + constants + ("\n".join(decls) + "\n\n" if decls else "") + body

    sync_hash = _sync_hash(board, components, connections)

    return {
        "language": "arduino",
        "code": code,
        "mapping": mapping,
        "sync_hash": sync_hash,
    }


def _sync_hash(board: str, components: list[dict], connections: list[dict]) -> str:
    """Stable hash of the wiring — mirrors the frontend (compact JSON,
    sorted keys/arrays) so code↔circuit sync works across the wire."""
    payload = json.dumps(
        {
            "board": board,
            "components": sorted(c["id"] + ":" + c.get("part", "") for c in components),
            "connections": sorted(json.dumps(c, sort_keys=True, separators=(",", ":")) for c in connections),
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def is_out_of_date(saved_firmware: dict | None, board: str, components: list[dict], connections: list[dict]) -> bool:
    if not saved_firmware or not saved_firmware.get("sync_hash"):
        return False
    return saved_firmware["sync_hash"] != _sync_hash(board, components, connections)
