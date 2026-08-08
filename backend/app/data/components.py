"""Built-in component library — ~53 parts across every category.

This is the deterministic knowledge the validation engine, firmware generator,
BOM builder and AI explainer all read from. Custom components created by the
user are stored in the DB with the same shape (component_type="custom").
"""


def P(pid: str, caps: list[str], name="", direction="io", voltage=None):
    return {"id": pid, "name": name or pid, "caps": caps, "direction": direction, "voltage": voltage}


def part(
    slug, name, category, desc, pins, *, voltage_min=None, voltage_max=None,
    current_ma=None, interface="digital", needs_power=True, needs_driver=False,
    needs_resistor=False, sim=False, subcategory=None, datasheet=None,
    manufacturer="Generic",
):
    return {
        "slug": slug,
        "name": name,
        "category": category,
        "subcategory": subcategory,
        "description": desc,
        "pins": pins,
        "voltage_min": voltage_min,
        "voltage_max": voltage_max,
        "current_ma": current_ma,
        "interface": interface,
        "needs_power": needs_power,
        "needs_driver": needs_driver,
        "needs_resistor": needs_resistor,
        "sim_capable": sim,
        "datasheet_url": datasheet,
        "manufacturer": manufacturer,
    }


COMPONENTS: list[dict] = [
    # ── Boards ──────────────────────────────────────────────────────────
    part("arduino_uno", "Arduino Uno", "board", "The classic beginner board. 5V logic, 14 digital pins (6 PWM), 6 analog inputs, I2C on A4/A5.", [], needs_power=False, subcategory="Board"),
    part("arduino_nano", "Arduino Nano", "board", "Uno's smaller sibling. Same 5V logic and pin layout in a breadboard-friendly package.", [], needs_power=False, subcategory="Board"),
    part("arduino_mega", "Arduino Mega 2560", "board", "Big board with 54 digital pins and 16 analog inputs — room for large projects.", [], needs_power=False, subcategory="Board"),
    part("esp32_devkit", "ESP32 DevKit V1", "board", "Dual-core 3.3V board with Wi-Fi + Bluetooth. Many pins support PWM and analog input.", [], voltage_min=3.3, voltage_max=3.3, needs_power=False, subcategory="Board", interface="digital"),
    part("esp8266_nodemcu", "ESP8266 NodeMCU", "board", "Budget 3.3V Wi-Fi board. Great for IoT sensors.", [], voltage_min=3.3, voltage_max=3.3, needs_power=False, subcategory="Board"),
    part("rpi_pico", "Raspberry Pi Pico", "board", "3.3V microcontroller with 30 GPIO pins. Can run MicroPython or C/C++.", [], voltage_min=3.3, voltage_max=3.3, needs_power=False, subcategory="Board"),

    # ── Basic electronics / passive ─────────────────────────────────────
    part("led", "LED (5mm)", "passive", "Light-emitting diode. Anode to a pin through a resistor, cathode to GND.", [P("anode", ["digital_io", "pwm"], "Anode (+)"), P("cathode", ["ground"], "Cathode (−)")], voltage_min=1.8, voltage_max=2.2, current_ma=20, interface="digital", needs_power=False, needs_resistor=True, sim=True, subcategory="Basic"),
    part("rgb_led", "RGB LED", "passive", "One LED, three colors. Common cathode; each color pin needs its own resistor.", [P("r", ["digital_io", "pwm"], "Red"), P("g", ["digital_io", "pwm"], "Green"), P("b", ["digital_io", "pwm"], "Blue"), P("gnd", ["ground"], "Common cathode")], voltage_min=1.8, voltage_max=2.2, current_ma=60, needs_power=False, needs_resistor=True, sim=True, subcategory="Basic"),
    part("resistor", "Resistor", "passive", "Limits current. For an LED on 5V use ~220Ω, on 3.3V use ~100Ω.", [P("pin1", ["signal"], "Pin 1"), P("pin2", ["signal"], "Pin 2")], needs_power=False, sim=True, subcategory="Passive"),
    part("capacitor", "Capacitor", "passive", "Stores charge, smooths power rails. 100nF decoupling capacitors stabilize ICs.", [P("pin1", ["signal"], "Pin 1"), P("pin2", ["signal"], "Pin 2")], needs_power=False, subcategory="Passive"),
    part("diode", "Diode", "passive", "Lets current flow one way. Protects circuits from reverse polarity.", [P("anode", ["signal"], "Anode (+)", direction="in"), P("cathode", ["signal"], "Cathode (−)", direction="out")], voltage_min=0.6, voltage_max=0.7, needs_power=False, subcategory="Passive"),
    part("transistor_npn", "Transistor NPN (2N2222)", "passive", "Small-signal switch: a small base current switches a larger load current.", [P("base", ["digital_io"], "Base", direction="in"), P("collector", ["signal"], "Collector", direction="out"), P("emitter", ["ground"], "Emitter", direction="out")], voltage_min=0.7, voltage_max=40.0, current_ma=800, needs_power=False, subcategory="Transistor"),
    part("mosfet", "MOSFET (IRF540N)", "passive", "Voltage-controlled switch for bigger loads like motors and LED strips.", [P("gate", ["digital_io"], "Gate", direction="in"), P("drain", ["signal"], "Drain", direction="out"), P("source", ["ground"], "Source", direction="out")], voltage_min=2.0, voltage_max=100.0, current_ma=33000, needs_power=False, subcategory="Transistor"),
    part("push_button", "Push Button", "passive", "Momentary switch. Wire between a pin and GND and use INPUT_PULLUP.", [P("pin1", ["switch"], "Pin 1"), P("pin2", ["switch"], "Pin 2")], needs_power=False, sim=True, subcategory="Basic"),
    part("switch", "Toggle Switch", "passive", "Stays in its position: on or off.", [P("com", ["switch"], "Common"), P("out", ["switch"], "Output")], needs_power=False, subcategory="Basic"),
    part("potentiometer", "Potentiometer", "passive", "Variable resistor — reads rotation as an analog voltage on the wiper.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("wiper", ["analog"], "Wiper (analog)", direction="out")], needs_power=True, sim=True, subcategory="Basic"),
    part("buzzer", "Buzzer", "passive", "Passive buzzer: plays tones with tone() or PWM.", [P("plus", ["digital_io", "pwm"], "Signal (+)", direction="in"), P("minus", ["ground"], "GND (−)", direction="ground")], voltage_min=3.0, voltage_max=5.0, current_ma=30, needs_power=True, sim=True, subcategory="Basic"),

    # ── Sensors ─────────────────────────────────────────────────────────
    part("dht11", "DHT11 Temperature & Humidity", "sensor", "Low-cost humidity + temperature sensor. Data on a digital pin.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("data", ["digital_io"], "DATA", direction="out")], voltage_min=3.0, voltage_max=5.5, current_ma=1, interface="digital", sim=True),
    part("dht22", "DHT22 Temperature & Humidity", "sensor", "More accurate DHT sensor (±0.5°C). One-wire data on a digital pin.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("data", ["digital_io"], "DATA", direction="out")], voltage_min=3.0, voltage_max=5.5, current_ma=1.5, interface="digital", sim=True),
    part("hcsr04", "HC-SR04 Ultrasonic", "sensor", "Measures distance (2cm–4m) by timing an ultrasonic echo.", [P("vcc", ["power_5v"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("trig", ["digital_io"], "TRIG", direction="in"), P("echo", ["digital_io"], "ECHO", direction="out")], voltage_min=4.5, voltage_max=5.5, current_ma=15, interface="digital", sim=True),
    part("ldr", "LDR Light Sensor", "sensor", "Light-dependent resistor. Use in a voltage divider with a fixed resistor.", [P("pin1", ["signal"], "Pin 1"), P("pin2", ["signal"], "Pin 2")], needs_power=False, interface="analog", subcategory="Light"),
    part("pir", "PIR Motion Sensor", "sensor", "Detects movement (infrared). Digital HIGH while motion is present.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("out", ["digital_io"], "OUT", direction="out")], voltage_min=3.3, voltage_max=5.5, current_ma=3, interface="digital", sim=True),
    part("ir_obstacle", "IR Obstacle Sensor", "sensor", "Emits IR and detects reflection — digital LOW when something is near.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("out", ["digital_io"], "OUT", direction="out")], voltage_min=3.0, voltage_max=5.5, current_ma=10, interface="digital", sim=True),
    part("soil_moisture", "Soil Moisture Sensor", "sensor", "Two probes measure soil moisture; analog output rises when wet.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("ao", ["analog"], "AO (analog)", direction="out"), P("do", ["digital_io"], "DO (digital)", direction="out")], voltage_min=3.3, voltage_max=5.0, current_ma=35, interface="analog", sim=True),
    part("mpu6050", "MPU6050 Gyro + Accel", "sensor", "6-axis motion sensor on I2C.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("sda", ["i2c_sda"], "SDA", direction="io"), P("scl", ["i2c_scl"], "SCL", direction="io")], voltage_min=3.0, voltage_max=5.0, current_ma=3.9, interface="i2c", sim=True),
    part("ds18b20", "DS18B20 Temperature", "sensor", "Waterproof one-wire thermometer. Needs a 4.7kΩ pull-up on DATA.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("data", ["digital_io"], "DATA", direction="io")], voltage_min=3.0, voltage_max=5.5, current_ma=1.5, interface="digital"),
    part("bmp280", "BMP280 Pressure", "sensor", "Barometric pressure + temperature, I2C or SPI.", [P("vcc", ["power_3v3", "power_5v"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("sda", ["i2c_sda"], "SDA", direction="io"), P("scl", ["i2c_scl"], "SCL", direction="io")], voltage_min=1.8, voltage_max=3.6, current_ma=1.5, interface="i2c", sim=True),
    part("flame_sensor", "Flame Sensor", "sensor", "Detects infrared flame spectra; analog + digital outputs.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("do", ["digital_io"], "DO", direction="out"), P("ao", ["analog"], "AO", direction="out")], voltage_min=3.3, voltage_max=5.5, current_ma=15, interface="analog"),
    part("sound_sensor", "Sound Sensor", "sensor", "Detects loudness with a microphone; analog + digital outputs.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("do", ["digital_io"], "DO", direction="out"), P("ao", ["analog"], "AO", direction="out")], voltage_min=3.3, voltage_max=5.5, current_ma=4, interface="analog"),

    # ── Displays ────────────────────────────────────────────────────────
    part("lcd16x2", "LCD 16×2 (HD44780)", "display", "Classic character display, 6 digital pins in 4-bit mode.", [P("vcc", ["power_5v"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("rs", ["digital_io"], "RS", direction="in"), P("en", ["digital_io"], "EN", direction="in"), P("d4", ["digital_io"], "D4", direction="in"), P("d5", ["digital_io"], "D5", direction="in"), P("d6", ["digital_io"], "D6", direction="in"), P("d7", ["digital_io"], "D7", direction="in")], voltage_min=4.5, voltage_max=5.5, current_ma=2, interface="digital", sim=True),
    part("lcd_i2c", "LCD 16×2 I2C", "display", "Same LCD with an I2C backpack — only 2 signal wires.", [P("vcc", ["power_5v"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("sda", ["i2c_sda"], "SDA", direction="io"), P("scl", ["i2c_scl"], "SCL", direction="io")], voltage_min=4.5, voltage_max=5.5, current_ma=2, interface="i2c", sim=True),
    part("oled_ssd1306", "OLED 0.96\" SSD1306", "display", "Tiny I2C OLED display. Pin #1 SDA, #2 SCL on most modules.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("sda", ["i2c_sda"], "SDA", direction="io"), P("scl", ["i2c_scl"], "SCL", direction="io")], voltage_min=3.3, voltage_max=5.5, current_ma=20, interface="i2c", sim=True),
    part("seven_segment", "7-Segment Display", "display", "One digit of seven segments (+ decimal point). Drive with resistors.", [P("a", ["digital_io"], "a", direction="in"), P("b", ["digital_io"], "b", direction="in"), P("c", ["digital_io"], "c", direction="in"), P("d", ["digital_io"], "d", direction="in"), P("e", ["digital_io"], "e", direction="in"), P("f", ["digital_io"], "f", direction="in"), P("g", ["digital_io"], "g", direction="in"), P("dp", ["digital_io"], "dp", direction="in"), P("gnd", ["ground"], "Common cathode", direction="ground")], voltage_min=1.8, voltage_max=2.2, current_ma=140, needs_power=False, interface="digital", sim=True),
    part("neopixel", "NeoPixel WS2812B", "display", "Addressable RGB LED strip — one data line drives hundreds of LEDs.", [P("vcc", ["power_5v"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("din", ["digital_io", "pwm"], "DATA IN", direction="in")], voltage_min=3.5, voltage_max=5.5, current_ma=60, interface="digital", sim=True, subcategory="LED"),
    part("led_matrix", "LED Matrix MAX7219", "display", "8×8 dot matrix driven by a MAX7219 over SPI.", [P("vcc", ["power_5v"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("din", ["spi_mosi"], "DIN", direction="in"), P("cs", ["spi_ss"], "CS", direction="in"), P("clk", ["spi_sck"], "CLK", direction="in")], voltage_min=4.0, voltage_max=5.5, current_ma=80, interface="spi", sim=True),

    # ── Motors & actuators ──────────────────────────────────────────────
    part("servo", "Servo (SG90)", "actuator", "Positional motor, 0–180°. Signal must be on a PWM pin.", [P("vcc", ["power_5v"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("signal", ["pwm"], "SIGNAL", direction="in")], voltage_min=4.8, voltage_max=6.0, current_ma=500, interface="pwm", sim=True),
    part("dc_motor", "DC Motor", "actuator", "Spins while powered. Needs a driver (transistor/L298N) — never connect straight to a pin.", [P("in1", ["switch"], "Terminal 1", direction="in"), P("in2", ["switch"], "Terminal 2", direction="in")], voltage_min=3.0, voltage_max=12.0, current_ma=500, needs_power=True, needs_driver=True, sim=True),
    part("stepper", "Stepper Motor 28BYJ-48", "actuator", "Precise step-by-step rotation. Driven by a ULN2003 driver.", [P("in1", ["digital_io"], "IN1", direction="in"), P("in2", ["digital_io"], "IN2", direction="in"), P("in3", ["digital_io"], "IN3", direction="in"), P("in4", ["digital_io"], "IN4", direction="in")], voltage_min=5.0, voltage_max=5.0, current_ma=200, needs_driver=True, sim=True),
    part("relay_module", "Relay Module", "actuator", "Electromagnetic switch: a low-current pin controls a high-power load.", [P("vcc", ["power_5v"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("in", ["digital_io"], "IN", direction="in"), P("com", ["switch"], "COM", direction="io"), P("no", ["switch"], "NO (normally open)", direction="out"), P("nc", ["switch"], "NC (normally closed)", direction="out")], voltage_min=4.5, voltage_max=5.5, current_ma=70, interface="digital", sim=True),
    part("motor_driver", "L298N Motor Driver", "actuator", "Dual H-bridge driver: runs two DC motors or one stepper.", [P("vcc", ["power_vin"], "VIN", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("in1", ["digital_io"], "IN1", direction="in"), P("in2", ["digital_io"], "IN2", direction="in"), P("in3", ["digital_io"], "IN3", direction="in"), P("in4", ["digital_io"], "IN4", direction="in"), P("ena", ["pwm"], "ENA", direction="in"), P("enb", ["pwm"], "ENB", direction="in"), P("outa", ["signal"], "OUTA", direction="out"), P("outb", ["signal"], "OUTB", direction="out")], voltage_min=5.0, voltage_max=12.0, current_ma=2000, interface="digital", subcategory="Driver"),
    part("solenoid", "Solenoid Lock", "actuator", "Linear actuator for locks and mechanisms — needs a transistor or relay.", [P("plus", ["switch"], "+", direction="in"), P("minus", ["switch"], "−", direction="in")], voltage_min=3.0, voltage_max=12.0, current_ma=1000, needs_driver=True),
    part("fan", "DC Fan", "actuator", "Small cooling fan. Drive through a transistor/MOSFET or relay.", [P("plus", ["switch"], "+", direction="in"), P("minus", ["switch"], "−", direction="in")], voltage_min=3.0, voltage_max=12.0, current_ma=250, needs_driver=True, sim=True),
    part("pump", "Water Pump (DC)", "actuator", "Small submersible pump — runs through a relay/MOSFET, never a pin directly.", [P("plus", ["switch"], "+", direction="in"), P("minus", ["switch"], "−", direction="in")], voltage_min=3.0, voltage_max=6.0, current_ma=220, needs_driver=True),

    # ── Communication ───────────────────────────────────────────────────
    part("hc05", "HC-05 Bluetooth", "communication", "Bluetooth serial module. Cross-wire: module TX → board RX, RX → TX.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("txd", ["uart_tx"], "TXD", direction="out"), P("rxd", ["uart_rx"], "RXD", direction="in")], voltage_min=3.6, voltage_max=6.0, current_ma=40, interface="uart"),
    part("rc522", "RFID RC522", "communication", "13.56MHz RFID reader on SPI.", [P("vcc", ["power_3v3"], "3V3", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("sda", ["spi_ss"], "SDA (SS)", direction="in"), P("sck", ["spi_sck"], "SCK", direction="in"), P("mosi", ["spi_mosi"], "MOSI", direction="in"), P("miso", ["spi_miso"], "MISO", direction="out"), P("rst", ["digital_io"], "RST", direction="in")], voltage_min=3.0, voltage_max=3.6, current_ma=30, interface="spi"),
    part("ir_receiver", "IR Receiver TSOP382", "communication", "Decodes IR remote signals on a digital pin.", [P("vcc", ["power_5v", "power_3v3"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("out", ["digital_io"], "OUT", direction="out")], voltage_min=2.5, voltage_max=5.5, current_ma=5, interface="digital"),
    part("gps_module", "GPS Module (NEO-6M)", "communication", "Position + time over serial (9600 baud).", [P("vcc", ["power_3v3", "power_5v"], "VCC", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("tx", ["uart_tx"], "TX", direction="out"), P("rx", ["uart_rx"], "RX", direction="in")], voltage_min=3.0, voltage_max=5.0, current_ma=45, interface="uart"),
    part("nrf24l01", "NRF24L01 Radio", "communication", "2.4GHz wireless link over SPI.", [P("vcc", ["power_3v3"], "3V3", direction="power"), P("gnd", ["ground"], "GND", direction="ground"), P("ce", ["digital_io"], "CE", direction="in"), P("csn", ["spi_ss"], "CSN", direction="in"), P("sck", ["spi_sck"], "SCK", direction="in"), P("mosi", ["spi_mosi"], "MOSI", direction="in"), P("miso", ["spi_miso"], "MISO", direction="out")], voltage_min=1.9, voltage_max=3.6, current_ma=13, interface="spi"),

    # ── Power ───────────────────────────────────────────────────────────
    part("battery_9v", "9V Battery", "power", "Classic 9V battery. Connect through the board's VIN or a regulator.", [P("plus", ["power_vin"], "+", direction="power"), P("minus", ["ground"], "−", direction="ground")], voltage_min=8.4, voltage_max=9.6, current_ma=500, needs_power=False, subcategory="Battery"),
    part("battery_18650", "18650 Battery (3.7V)", "power", "Rechargeable Li-ion cell. 3.7V nominal — not enough for 5V boards without a boost.", [P("plus", ["power_vin"], "+", direction="power"), P("minus", ["ground"], "−", direction="ground")], voltage_min=3.0, voltage_max=4.2, current_ma=2000, needs_power=False, subcategory="Battery"),
    part("supply_5v", "5V Power Supply", "power", "Wall adapter or USB 5V supply.", [P("plus", ["power_5v"], "+", direction="power"), P("minus", ["ground"], "−", direction="ground")], voltage_min=5.0, voltage_max=5.0, current_ma=2000, needs_power=False, subcategory="Supply"),
    part("supply_3v3", "3.3V Power Supply", "power", "Regulated 3.3V supply for 3.3V-only modules.", [P("plus", ["power_3v3"], "+", direction="power"), P("minus", ["ground"], "−", direction="ground")], voltage_min=3.3, voltage_max=3.3, current_ma=1000, needs_power=False, subcategory="Supply"),
    part("buck_converter", "Buck Converter", "power", "Steps a higher voltage down (e.g. 12V → 5V) safely and efficiently.", [P("vin_plus", ["power_vin"], "IN+", direction="power"), P("vin_minus", ["ground"], "IN−", direction="ground"), P("vout_plus", ["power_5v", "power_3v3"], "OUT+", direction="power"), P("vout_minus", ["ground"], "OUT−", direction="ground")], voltage_min=4.0, voltage_max=40.0, current_ma=2000, needs_power=False, subcategory="Converter"),
    part("usb_power", "USB Power", "power", "The board's own USB port supplies 5V to the breadboard rail.", [P("plus", ["power_5v"], "+", direction="power"), P("minus", ["ground"], "−", direction="ground")], voltage_min=5.0, voltage_max=5.0, current_ma=500, needs_power=False, subcategory="Supply"),
]


def as_library() -> dict[str, dict]:
    """slug -> component dict, for the deterministic engine."""
    return {c["slug"]: c for c in COMPONENTS}


# ── Project templates used by the offline AI planner ────────────────────

def _conn(wid: str, comp: str, pin: str, target_pin: str):
    return {"id": wid, "from": {"component": comp, "pin": pin}, "to": {"component": "board", "pin": target_pin}}


def _conn_cc(wid: str, comp_a: str, pin_a: str, comp_b: str, pin_b: str):
    return {"id": wid, "from": {"component": comp_a, "pin": pin_a}, "to": {"component": comp_b, "pin": pin_b}}


def _pins(comp_id: str, part: str, extra=()):
    c = {"id": comp_id, "part": part, "ref": "", "canvas": {"id": comp_id, "x": 0, "y": 0}}
    if extra:
        c.update(extra)
    return c


TEMPLATES: dict[str, dict] = {
    "plant_watering": {
        "name": "Automatic Plant Watering",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "soil_moisture", {"ref": "SEN1"}),
            _pins("c2", "pump", {"ref": "M1"}),
            _pins("c3", "relay_module", {"ref": "K1"}),
            _pins("c4", "oled_ssd1306", {"ref": "DISP1"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "5V"), _conn("w2", "c1", "gnd", "GND"), _conn("w3", "c1", "ao", "A0"),
            _conn("w4", "c3", "vcc", "5V"), _conn("w5", "c3", "gnd", "GND"), _conn("w6", "c3", "in", "D9"),
            _conn("w7", "c3", "com", "5V"),
            _conn_cc("w8", "c2", "plus", "c3", "no"), _conn("w9", "c2", "minus", "GND"),
            _conn("w11", "c4", "vcc", "5V"), _conn("w12", "c4", "gnd", "GND"),
            _conn("w13", "c4", "sda", "A4"), _conn("w14", "c4", "scl", "A5"),
        ],
        "explanation": (
            "A soil moisture sensor reads how dry the soil is (analog). When it drops below a "
            "threshold, the board switches a relay, which turns the water pump on for a few seconds. "
            "The OLED shows the current moisture level and the last watering time."
        ),
    },
    "smart_dustbin": {
        "name": "Automatic Smart Dustbin",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "hcsr04", {"ref": "SEN1"}),
            _pins("c2", "servo", {"ref": "M1"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "5V"), _conn("w2", "c1", "gnd", "GND"),
            _conn("w3", "c1", "trig", "D7"), _conn("w4", "c1", "echo", "D6"),
            _conn("w5", "c2", "vcc", "5V"), _conn("w6", "c2", "gnd", "GND"),
            _conn("w7", "c2", "signal", "D9"),
        ],
        "explanation": (
            "An ultrasonic sensor measures the distance to the person approaching. When someone "
            "comes within ~30cm, the servo opens the lid for a few seconds, then closes it again."
        ),
    },
    "traffic_light": {
        "name": "Traffic Light",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "led", {"ref": "D1", "value": "red"}),
            _pins("c2", "led", {"ref": "D2", "value": "yellow"}),
            _pins("c3", "led", {"ref": "D3", "value": "green"}),
            _pins("c4", "resistor", {"ref": "R1", "value": "220Ω"}),
            _pins("c5", "resistor", {"ref": "R2", "value": "220Ω"}),
            _pins("c6", "resistor", {"ref": "R3", "value": "220Ω"}),
        ],
        "connections": [
            _conn("w1", "c1", "anode", "D10"), _conn("w2", "c1", "cathode", "GND"),
            _conn("w3", "c2", "anode", "D9"), _conn("w4", "c2", "cathode", "GND"),
            _conn("w5", "c3", "anode", "D8"), _conn("w6", "c3", "cathode", "GND"),
        ],
        "explanation": (
            "Three LEDs cycle through the classic traffic-light sequence: green for 5s, yellow for 2s, "
            "red for 5s. Each LED needs a 220Ω series resistor to limit current."
        ),
    },
    "thermometer": {
        "name": "Digital Thermometer",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "dht22", {"ref": "SEN1"}),
            _pins("c2", "lcd_i2c", {"ref": "DISP1"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "5V"), _conn("w2", "c1", "gnd", "GND"), _conn("w3", "c1", "data", "D2"),
            _conn("w4", "c2", "vcc", "5V"), _conn("w5", "c2", "gnd", "GND"),
            _conn("w6", "c2", "sda", "A4"), _conn("w7", "c2", "scl", "A5"),
        ],
        "explanation": (
            "The DHT22 measures temperature and humidity and prints both to an I2C LCD display, "
            "refreshed every 2 seconds."
        ),
    },
    "distance_meter": {
        "name": "Ultrasonic Distance Meter",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "hcsr04", {"ref": "SEN1"}),
            _pins("c2", "oled_ssd1306", {"ref": "DISP1"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "5V"), _conn("w2", "c1", "gnd", "GND"),
            _conn("w3", "c1", "trig", "D7"), _conn("w4", "c1", "echo", "D6"),
            _conn("w5", "c2", "vcc", "5V"), _conn("w6", "c2", "gnd", "GND"),
            _conn("w7", "c2", "sda", "A4"), _conn("w8", "c2", "scl", "A5"),
        ],
        "explanation": "Measures distance with HC-SR04 (pulseIn timing) and shows the centimeters on an OLED.",
    },
    "smart_fan": {
        "name": "Temperature-Controlled Smart Fan",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "dht11", {"ref": "SEN1"}),
            _pins("c2", "relay_module", {"ref": "K1"}),
            _pins("c3", "fan", {"ref": "M1"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "5V"), _conn("w2", "c1", "gnd", "GND"), _conn("w3", "c1", "data", "D2"),
            _conn("w4", "c2", "vcc", "5V"), _conn("w5", "c2", "gnd", "GND"), _conn("w6", "c2", "in", "D8"),
            _conn_cc("w7", "c3", "plus", "c2", "no"), _conn("w8", "c3", "minus", "GND"),
        ],
        "explanation": "When the DHT11 reads above 28°C the relay switches the fan on; below 26°C it switches off.",
    },
    "weather_station": {
        "name": "Weather Station",
        "board": "esp32_devkit",
        "components": [
            _pins("c1", "dht22", {"ref": "SEN1"}),
            _pins("c2", "bmp280", {"ref": "SEN2"}),
            _pins("c3", "oled_ssd1306", {"ref": "DISP1"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "3V3"), _conn("w2", "c1", "gnd", "GND"), _conn("w3", "c1", "data", "D4"),
            _conn("w4", "c2", "vcc", "3V3"), _conn("w5", "c2", "gnd", "GND"),
            _conn("w6", "c2", "sda", "D21"), _conn("w7", "c2", "scl", "D22"),
            _conn("w8", "c3", "vcc", "3V3"), _conn("w9", "c3", "gnd", "GND"),
            _conn("w10", "c3", "sda", "D21"), _conn("w11", "c3", "scl", "D22"),
        ],
        "explanation": "The ESP32 reads temperature, humidity and pressure and displays a full weather summary on the OLED.",
    },
    "smart_lighting": {
        "name": "Motion-Activated Smart Light",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "pir", {"ref": "SEN1"}),
            _pins("c2", "led", {"ref": "D1"}),
            _pins("c3", "resistor", {"ref": "R1", "value": "220Ω"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "5V"), _conn("w2", "c1", "gnd", "GND"), _conn("w3", "c1", "out", "D7"),
            _conn("w4", "c2", "anode", "D13"), _conn("w5", "c2", "cathode", "GND"),
        ],
        "explanation": "The PIR sensor turns the LED on whenever it detects motion, and off a few seconds after movement stops.",
    },
    "alarm_system": {
        "name": "Mini Alarm System",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "pir", {"ref": "SEN1"}),
            _pins("c2", "buzzer", {"ref": "BZ1"}),
            _pins("c3", "led", {"ref": "D1"}),
            _pins("c4", "resistor", {"ref": "R1", "value": "220Ω"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "5V"), _conn("w2", "c1", "gnd", "GND"), _conn("w3", "c1", "out", "D7"),
            _conn("w4", "c2", "plus", "D8"), _conn("w5", "c2", "minus", "GND"),
            _conn("w6", "c3", "anode", "D13"), _conn("w7", "c3", "cathode", "GND"),
        ],
        "explanation": "On motion, the buzzer sounds and the LED flashes — a simple intrusion alarm.",
    },
    "button_led": {
        "name": "Button Controlled LED",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "push_button", {"ref": "SW1"}),
            _pins("c2", "led", {"ref": "D1"}),
            _pins("c3", "resistor", {"ref": "R1", "value": "220Ω"}),
        ],
        "connections": [
            _conn("w1", "c1", "pin1", "D2"), _conn("w2", "c1", "pin2", "GND"),
            _conn("w3", "c2", "anode", "D13"), _conn("w4", "c2", "cathode", "GND"),
        ],
        "explanation": "The classic first circuit: pressing the button turns the LED on, releasing turns it off.",
    },
    "led_blink": {
        "name": "Blinking LED",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "led", {"ref": "D1"}),
            _pins("c2", "resistor", {"ref": "R1", "value": "220Ω"}),
        ],
        "connections": [
            _conn("w1", "c1", "anode", "D13"), _conn("w2", "c1", "cathode", "GND"),
        ],
        "explanation": "The simplest possible project: an LED blinking on and off every second.",
    },
    "rfid_lock": {
        "name": "RFID Door Lock",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "rc522", {"ref": "RFID1"}),
            _pins("c2", "servo", {"ref": "M1"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "3V3"), _conn("w2", "c1", "gnd", "GND"),
            _conn("w3", "c1", "sda", "D10"), _conn("w4", "c1", "sck", "D13"),
            _conn("w5", "c1", "mosi", "D11"), _conn("w6", "c1", "miso", "D12"),
            _conn("w7", "c1", "rst", "D9"),
            _conn("w8", "c2", "vcc", "5V"), _conn("w9", "c2", "gnd", "GND"), _conn("w10", "c2", "signal", "D5"),
        ],
        "explanation": "The RFID reader scans a card; when it matches the stored UID, the servo turns the lock 90°.",
    },
    "line_follower": {
        "name": "Line-Following Robot",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "ir_obstacle", {"ref": "S1"}),
            _pins("c2", "ir_obstacle", {"ref": "S2"}),
            _pins("c3", "motor_driver", {"ref": "DRV1"}),
            _pins("c4", "dc_motor", {"ref": "M1"}),
            _pins("c5", "dc_motor", {"ref": "M2"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "5V"), _conn("w2", "c1", "gnd", "GND"), _conn("w3", "c1", "out", "D2"),
            _conn("w4", "c2", "vcc", "5V"), _conn("w5", "c2", "gnd", "GND"), _conn("w6", "c2", "out", "D3"),
            _conn("w7", "c3", "vcc", "VIN"), _conn("w8", "c3", "gnd", "GND"),
            _conn("w9", "c3", "in1", "D4"), _conn("w10", "c3", "in2", "D5"),
            _conn("w11", "c3", "in3", "D6"), _conn("w12", "c3", "in4", "D7"),
            _conn_cc("w13", "c4", "in1", "c3", "outa"), _conn_cc("w14", "c5", "in1", "c3", "outb"),
        ],
        "explanation": (
            "Two IR sensors track the line. If only the left sensor sees it, the robot turns left; "
            "only the right, turns right; both, drives straight. The L298N driver powers both motors."
        ),
    },
    "iot_sensor": {
        "name": "IoT Temperature Sensor",
        "board": "esp32_devkit",
        "components": [
            _pins("c1", "dht22", {"ref": "SEN1"}),
            _pins("c2", "oled_ssd1306", {"ref": "DISP1"}),
        ],
        "connections": [
            _conn("w1", "c1", "vcc", "3V3"), _conn("w2", "c1", "gnd", "GND"), _conn("w3", "c1", "data", "D4"),
            _conn("w4", "c2", "vcc", "3V3"), _conn("w5", "c2", "gnd", "GND"),
            _conn("w6", "c2", "sda", "D21"), _conn("w7", "c2", "scl", "D22"),
        ],
        "explanation": "An ESP32 reads the DHT22 and shows values on an OLED — ready to connect to Wi-Fi and publish to the cloud later.",
    },
    "servo_door": {
        "name": "Servo Automatic Door",
        "board": "arduino_uno",
        "components": [
            _pins("c1", "push_button", {"ref": "SW1"}),
            _pins("c2", "servo", {"ref": "M1"}),
        ],
        "connections": [
            _conn("w1", "c1", "pin1", "D2"), _conn("w2", "c1", "pin2", "GND"),
            _conn("w3", "c2", "vcc", "5V"), _conn("w4", "c2", "gnd", "GND"), _conn("w5", "c2", "signal", "D9"),
        ],
        "explanation": "Pressing the button opens the servo-driven door (90°); pressing again closes it.",
    },
}


IDEA_KEYWORDS: dict[str, str] = {
    # idea phrase (lowercase) -> template slug
    "plant watering": "plant_watering", "watering": "plant_watering", "plant": "plant_watering",
    "soil": "plant_watering", "moisture": "plant_watering",
    "dustbin": "smart_dustbin", "bin": "smart_dustbin", "trash": "smart_dustbin",
    "garbage": "smart_dustbin", "lid": "smart_dustbin", "waste": "smart_dustbin",
    "traffic light": "traffic_light", "traffic": "traffic_light",
    "thermometer": "thermometer", "temperature": "thermometer", "humidity": "thermometer",
    "distance meter": "distance_meter", "distance": "distance_meter", "ultrasonic": "distance_meter",
    "smart fan": "smart_fan", "fan": "smart_fan", "cooling": "smart_fan", "heat": "smart_fan",
    "weather station": "weather_station", "weather": "weather_station", "pressure": "weather_station",
    "smart lighting": "smart_lighting", "smart light": "smart_lighting", "motion": "smart_lighting",
    "motion sensor": "smart_lighting", "automatic light": "smart_lighting", "lighting": "smart_lighting",
    "alarm": "alarm_system", "intrusion": "alarm_system", "security": "alarm_system", "burglar": "alarm_system",
    "button": "button_led", "push button": "button_led", "press": "button_led",
    "blink": "led_blink", "blinking": "led_blink", "flashing": "led_blink", "hello world": "led_blink",
    "rfid": "rfid_lock", "card": "rfid_lock", "tag": "rfid_lock", "access": "rfid_lock", "lock": "rfid_lock",
    "line following": "line_follower", "line follower": "line_follower", "line-following": "line_follower",
    "line": "line_follower", "robot": "line_follower", "car": "line_follower",
    "iot": "iot_sensor", "wifi": "iot_sensor", "cloud": "iot_sensor", "internet": "iot_sensor",
    "servo door": "servo_door", "automatic door": "servo_door", "servo": "servo_door", "door": "servo_door",
}


def template_match(idea: str) -> tuple[dict, float] | None:
    """Keyword match against templates; returns (template, score) or None."""
    idea_l = idea.lower()
    best, best_score = None, 0.0
    for phrase, slug in IDEA_KEYWORDS.items():
        if phrase in idea_l:
            score = len(phrase) + 1.0  # longer, more specific phrases win
            if score > best_score:
                tpl = TEMPLATES.get(slug)
                if tpl:
                    best, best_score = tpl, score
    return (best, best_score) if best else None
