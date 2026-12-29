"""Carrier circuit: the single source for the schematic, board, parts list and pin table.

Positions are in the panel datum of carrier.py (mm, seen from the rear, X toward the grip).
Run nothing here directly: make_schematic.py and make_board.py read it.
"""
from dataclasses import dataclass, field
import json
import carrier as C

# XIAO ESP32-S3 Plus, physical land number -> (GPIO name, net). Land numbers follow Seeed's Plus footprint.
XIAO_PINS = {
    1: ("D0/GPIO1", "LCD_DC"), 2: ("D1/GPIO2", "LCD_CS"), 3: ("D2/GPIO3", "BUTTONS"),
    4: ("D3/GPIO4", "PERIPH_RST"), 5: ("D4/GPIO5", "I2C_SDA"), 6: ("D5/GPIO6", "I2C_SCL"),
    7: ("D6/GPIO43", "USB_SENSE"), 8: ("D7/GPIO44", "CHG_STAT"), 9: ("D8/GPIO7", "SD_CLK_R"),
    10: ("D9/GPIO8", "SD_D0"), 11: ("D10/GPIO9", "SD_CMD"), 12: ("3V3", "3V3"), 13: ("GND", "GND"),
    14: ("VBUS", "VBUS"), 15: ("GPIO38", "I2S_DATA"), 16: ("GPIO39", "I2S_BCLK_R"),
    17: ("GPIO40", "I2S_WS"), 18: ("GPIO41", "BL_PWM"), 19: ("GPIO42", "PERIPH_EN"),
    20: ("GPIO10", "BAT_SENSE"), 21: ("GPIO11", "LCD_MOSI"), 22: ("GPIO12", "LCD_CLK_R"),
    23: ("GPIO13", "TOUCH_INT"), 24: ("MTDI pad", ""), 25: ("MTDO pad", ""), 26: ("EN pad", ""),
    27: ("GND pad", "GND"), 28: ("MTMS pad", ""), 29: ("MTCK pad", ""), 30: ("USB D- pad", ""),
    31: ("USB D+ pad", ""), 32: ("BAT+ pad", "VBAT"), 33: ("BAT- pad", "GND")}

LCD_FLEX = ["GND", "PERIPH_RST", "LCD_CLK", "LCD_DC", "LCD_CS", "LCD_MOSI", "", "GND", "3V3P", "3V3P",
            "LED_K1", "LED_K2", "LED_K3", "LED_K4", "", "", "", ""]
TOUCH_FLEX = ["GND", "PERIPH_RST", "TOUCH_INT", "I2C_SDA", "I2C_SCL", "3V3P"]
SD_PINS = [("3V", "3V3P"), ("GND", "GND"), ("CLK", "SD_CLK"), ("SO/D0", "SD_D0"), ("SI/CMD", "SD_CMD"),
           ("CS/D3", ""), ("D1", ""), ("DAT2", ""), ("DET", "")]
DAC_PINS = [("VIN", "VAUD"), ("GND", "GND"), ("SCL", "I2C_SCL"), ("SDA", "I2C_SDA"), ("DIN", "I2S_DATA"),
            ("WSEL", "I2S_WS"), ("BCK", "I2S_BCLK"), ("RST", "PERIPH_RST")]


@dataclass(frozen=True)
class Part:
    ref: str
    value: str
    footprint: str          # KiCad library:name, or "custom"
    x: float
    y: float
    rot: float
    pins: dict = field(hash=False)   # pad -> (pin name, net)
    mpn: str = ""
    lcsc: str = ""
    note: str = ""
    group: str = ""


def two(a, b):
    return {"1": ("1", a), "2": ("2", b)}


R = "Resistor_SMD:R_0603_1608Metric"
C6 = "Capacitor_SMD:C_0603_1608Metric"
C8 = "Capacitor_SMD:C_0805_2012Metric"
SOT = "Package_TO_SOT_SMD:SOT-23"
STOCK = {"22": ("0603WAF220JT5E", "C23345"), "3k": ("0603WAF3001T5E", "C4211"),
         "4k7": ("0603WAF4701T5E", "C23162"), "10k": ("0603WAF1002T5E", "C25804"),
         "22k": ("0603WAF2202T5E", "C31850"), "100k": ("0603WAF1003T5E", "C25803"),
         "150k": ("0603WAF1503T5E", "C22807"), "470k": ("0603WAF4703T5E", "C23178"),
         "100nF": ("CC0603KRX7R9BB104", "C14663"), "1uF": ("CL10A105KB8NNNC", "C15849"),
         "4.7uF": ("CL21A475KAQNNNE", "C1779"), "10uF": ("CL21A106KAYNNNE", "C15850")}


def small(ref, value, x, y, rot, a, b, note, group):
    fp = R if ref[0] == "R" else (C8 if value in ("4.7uF", "10uF") else C6)
    return Part(ref, value, fp, x, y, rot, two(a, b), *STOCK[value], note, group)


def fpc(tail, nets):
    pins = {str(i): (f"flex {tail.flex_pin(i)}", nets[tail.flex_pin(i)-1]) for i in range(1, tail.pins+1)}
    pins["MP"] = ("shell", "GND")
    return pins


def load_switch(vin, out):
    # QOD tied to OUT discharges the rail, so the modules restart cleanly.
    return {"1": ("IN", vin), "2": ("GND", "GND"), "3": ("ON", "PERIPH_EN"), "4": ("NC", ""),
            "5": ("QOD", out), "6": ("OUT", out)}


FFC = "Connector_FFC-FPC:Hirose_FH12-{0}S-0.5SH_1x{0:02d}-1MP_P0.50mm_Horizontal"
TPS = "Package_TO_SOT_SMD:SOT-363_SC-70-6"

PARTS = [
    Part("U1", "XIAO ESP32-S3 Plus", "custom", *C.XIAO, 0, {str(k): v for k, v in XIAO_PINS.items()},
         "Seeed 113991334 family, without headers", "", "Processor module", "module"),
    Part("U2", "Adafruit 4682 microSD", "custom", *C.SD, 0,
         {str(i+1): p for i, p in enumerate(SD_PINS)}, "Adafruit 4682", "", "microSD breakout", "module"),
    Part("J3", "Adafruit 6309 DAC wires", "custom", *C.DAC_PADS[0], 0,
         {str(i+1): p for i, p in enumerate(DAC_PINS)}, "Adafruit 6309", "", "Eight wires to the headphone DAC", "module"),
    Part("J1", "FH12-18S-0.5SH(55)", FFC.format(18), C.LCD.mouth-4.4, C.LCD.y, 90, fpc(C.LCD, LCD_FLEX),
         "FH12-18S-0.5SH(55)", "C506792", "Display ribbon, bottom contact", "connector"),
    Part("J2", "FH12-6S-0.5SH(55)", FFC.format(6), C.TOUCH.mouth-4.4, C.TOUCH.y, 90, fpc(C.TOUCH, TOUCH_FLEX),
         "FH12-6S-0.5SH(55)", "C202118", "Touch ribbon, bottom contact", "connector"),
    Part("J4", "S2B-PH-SM4-TB", "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
         *C.BATTERY_JACK, 90, {"1": ("BAT+", "BAT_RAW"), "2": ("BAT-", "GND"), "MP": ("shell", "GND")},
         "S2B-PH-SM4-TB(LF)(SN)", "C295747", "Battery plug, PH 2.0", "connector"),
    # Battery protection, charging and measurement
    Part("Q1", "AO3401A", SOT, 22.75, 83.4, 90, {"1": ("G", "Q1_GATE"), "2": ("S", "VBAT"), "3": ("D", "BAT_RAW")},
         "AO3401A", "C15127", "Blocks a reversed battery", "power"),
    small("R1", "10k", 22.75, 87.4, 0, "Q1_GATE", "GND", "Q1 gate", "power"),
    Part("U3", "MCP73831T-2ACI/OT", "Package_TO_SOT_SMD:SOT-23-5", 27.4, 73.6, 0,
         {"1": ("STAT", "STAT_5V"), "2": ("VSS", "GND"), "3": ("VBAT", "VBAT"), "4": ("VDD", "VBUS"), "5": ("PROG", "PROG")},
         "MCP73831T-2ACI/OT", "C424093", "Battery charger, 4.20 V", "power"),
    small("R2", "3k", 31.8, 72.5, 0, "PROG", "GND", "Charge current 1000 V / 3k = 333 mA", "power"),
    Part("D1", "1N5819WS", "Diode_SMD:D_SOD-323", 31.8, 74.4, 0, {"1": ("K", "STAT_5V"), "2": ("A", "CHG_STAT")},
         "1N5819WS", "C191023", "Keeps the charger's 5 V status away from the XIAO", "power"),
    small("C1", "4.7uF", 27.4, 76.9, 0, "VBUS", "GND", "Charger input", "power"),
    small("C2", "10uF", 31.6, 76.9, 0, "VBAT", "GND", "Charger output and battery rail", "power"),
    small("R4", "470k", 21.9, 73.4, 90, "VBAT", "BAT_SENSE", "Battery divider, top", "power"),
    small("R5", "470k", 23.5, 73.4, 90, "BAT_SENSE", "GND", "Battery divider, bottom", "power"),
    small("C7", "100nF", 21.9, 76.5, 90, "BAT_SENSE", "GND", "Holds the battery reading steady", "power"),
    small("R6", "100k", 38.0, 82.6, 0, "VBUS", "USB_SENSE", "USB detect, top", "power"),
    small("R7", "150k", 43.4, 79.0, 0, "USB_SENSE", "GND", "USB detect, bottom", "power"),
    # Switched rails
    Part("U4", "TPS22919DCKR", TPS, 36.6, 73.2, 0, load_switch("3V3", "3V3P"), "TPS22919DCKR", "C2149796",
         "Display, touch and card power", "power"),
    small("C3", "1uF", 36.6, 75.8, 0, "3V3", "GND", "U4 input", "power"),
    small("C4", "10uF", 40.2, 73.2, 90, "3V3P", "GND", "U4 output", "power"),
    Part("U5", "TPS22919DCKR", TPS, 43.8, 73.2, 0, load_switch("VBAT", "VAUD"), "TPS22919DCKR", "C2149796",
         "Audio power, straight from the battery rail", "power"),
    small("C5", "1uF", 43.8, 75.8, 0, "VBAT", "GND", "U5 input", "power"),
    small("C6", "10uF", 32.6, 51.6, 90, "VAUD", "GND", "Audio rail beside the DAC wires", "power"),
    small("R3", "100k", 40.2, 76.6, 0, "PERIPH_EN", "GND", "Rails stay off until firmware asks", "power"),
    small("C10", "10uF", 36.6, 79.0, 0, "3V3", "GND", "XIAO 3.3 V rail", "power"),
    # Display
    Part("Q2", "AO3400A", SOT, 48.6, 73.0, 0, {"1": ("G", "BL_PWM"), "2": ("S", "GND"), "3": ("D", "LED_SINK")},
         "AO3400A", "C20917", "Backlight dimming", "display"),
    small("R12", "100k", 48.6, 75.8, 0, "BL_PWM", "GND", "Backlight off at start-up", "display"),
    *[small(f"R{8+i}", "22", 53.9, 71.1+1.65*i, 0, f"LED_K{i+1}", "LED_SINK", "Backlight branch limit, 15 mA maximum", "display")
      for i in range(4)],
    small("C8", "100nF", 29.0, 54.9, 0, "3V3P", "GND", "Display supply", "display"),
    small("C9", "10uF", 33.2, 54.8, 0, "3V3P", "GND", "Display and backlight supply", "display"),
    small("C11", "100nF", 43.9, 81.6, 90, "3V3P", "GND", "Touch supply", "display"),
    small("R14", "4k7", 42.2, 81.6, 90, "3V3P", "I2C_SDA", "I2C pull-up", "display"),
    small("R15", "4k7", 40.5, 81.6, 90, "3V3P", "I2C_SCL", "I2C pull-up", "display"),
    # Edge damping at the source of each fast clock
    small("R16", "22", 21.9, 79.6, 90, "LCD_CLK_R", "LCD_CLK", "Display clock damping", "clock"),
    small("R17", "22", 23.5, 79.6, 90, "SD_CLK_R", "SD_CLK", "Card clock damping", "clock"),
    small("R13", "22", 23.5, 76.5, 90, "I2S_BCLK_R", "I2S_BCLK", "Audio clock damping", "clock"),
    # Side buttons on one analogue and wake-capable pin
    *[Part(ref, "EVQP7A01P", "Button_Switch_SMD:SW_SPST_EVQP7A", x, C.BUTTON_Y, 180,
           {"1": ("1", net), "2": ("2", "GND")}, "EVQP7A01P", "C79167", note, "button")
      for (ref, x), net, note in zip(C.BUTTON_X.items(), ("KEY_UP", "KEY_DOWN", "BUTTONS"),
                                     ("Volume up", "Volume down", "Play / pause, hold for power"))],
    small("R18", "10k", 42.25, 87.4, 90, "3V3", "BUTTONS", "Button pull-up, always powered", "button"),
    small("R19", "4k7", 38.0, 84.4, 0, "KEY_UP", "BUTTONS", "Volume up reads 1.05 V", "button"),
    small("R20", "22k", 42.0, 84.8, 0, "KEY_DOWN", "BUTTONS", "Volume down reads 2.27 V", "button"),
    small("C12", "100nF", 40.1, 79.0, 0, "BUTTONS", "GND", "Button debounce", "button"),
]
FIDUCIALS = [(22.7, 90.0), (62.5, 65.5), (34.9, 45.0)]
TEST_PADS = [(f"TP{i+1}", net, round(35+3.1*i, 2), 69.8)
             for i, net in enumerate(("VBUS", "3V3", "VBAT", "VAUD", "3V3P", "GND"))]
PARTS += [Part(ref, net, "TestPoint:TestPoint_Pad_D1.5mm", x, y, 0, {"1": (net, net)}, "", "", "Meter check", "test")
          for ref, net, x, y in TEST_PADS]

NETS = sorted({net for p in PARTS for _, net in p.pins.values() if net})
POWER = {"GND": .4, "VBUS": .5, "BAT_RAW": .8, "VBAT": .6, "3V3": .5, "3V3P": .4, "VAUD": .5, "LED_SINK": .3}


def custom_pads(ref):
    """number, x, y, w, h, shape, drill for the module footprints, in the panel datum."""
    if ref == "U1":
        for n, x, y, w, h, shape in json.loads((C.HERE/"pcb/xiao_lands.json").read_text()):
            if n == 34:
                continue  # Seeed's V1.0 board has no exposed copper opposite this land.
            px, py = C.XIAO[0]-x, C.XIAO[1]+y
            if n in (32, 33):
                yield str(n), px, py, 2.5, 1.4, "roundrect", .9  # Plated hole: solderable from behind.
            else:
                # Longer outer toes than Seeed's reflow lands, so an iron can reach each half-hole.
                toe = .4 if y > 0 else .2 if y < -8 else 0
                if n <= 23:
                    py, h = py+(toe/2 if y > 0 else -toe/2), round(h+toe, 3)
                yield str(n), px, py, w, h, shape, 0
    elif ref == "U2":
        for i in range(9):
            yield str(i+1), C.SD[0]-2.54*(i+1), C.SD[1]-2.54, 1.7, 1.7, "circle", 1.0
    elif ref == "J3":
        for i, (x, y) in enumerate(C.DAC_PADS):
            yield str(i+1), x, y, 1.5, 1.5, "circle", .8


if __name__ == "__main__":
    refs = [p.ref for p in PARTS]
    assert len(refs) == len(set(refs))
    use = {n: [f"{p.ref}.{k}" for p in PARTS for k, (_, m) in p.pins.items() if m == n] for n in NETS}
    assert all(len(v) > 1 for v in use.values()), {k: v for k, v in use.items() if len(v) < 2}
    gpios = [v for v in XIAO_PINS.values() if "GPIO" in v[0]]
    assert len(gpios) == 20 and len({n for _, n in gpios}) == 20
    print(len(PARTS), "parts,", len(NETS), "nets, every net has at least two ends")
    for n, v in use.items():
        print(f"  {n}: {' '.join(v)}")
