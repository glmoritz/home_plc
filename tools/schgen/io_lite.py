"""IO-LITE board schematic: the simple teaching version of the I/O board.

Run: KICAD_SYMBOL_DIR=<KiCad 10 symbols> python3 io_lite.py
Design notes, limits and the 24 V / 12 V table: docs/io-lite.md
"""
import json
import os

from schgen import Library, Project, box_symbol, write_library

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
SHARED_LIB = os.path.join(ROOT, "lib", "home_plc.kicad_sym")

# Parts that change with the supply voltage: 24 V value (drawn) and 12 V value (field "Value_12V")
V_TVS = ("SMBJ30CA", "SMBJ15CA")
V_RIN = ("1k8 0.6W", "680R 0.6W")
V_ZIN = ("BZX55C5V1", "BZX55C2V4")

R0805 = "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder"
C0805 = "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"
C1206 = "Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder"
F1812 = "Fuse:Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder"
LED0805 = "LED_SMD:LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder"
SMA = "Diode_SMD:D_SMA_Handsoldering"
SMB = "Diode_SMD:D_SMB_Handsoldering"
SOD123 = "Diode_SMD:D_SOD-123"
R_AXIAL = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
R_AXIAL_1W = "Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P15.24mm_Horizontal"
D_AXIAL = "Diode_THT:D_DO-35_SOD27_P10.16mm_Horizontal"
CP8 = "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm"
SOIC14 = "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"
SOIC16 = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
DIP8 = "Package_DIP:DIP-8_W7.62mm_Socket"
SOIC16W = "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm"
TERMINAL = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-%d-5.08_1x%02d_P5.08mm_Horizontal"

POWER_NETS = ["+VIN_F", "+2L_F", "+5V_F", "GND_F", "+5V_ISO", "+3V3_C", "GND_C"]

lib = Library()
lib.add_from_file(SHARED_LIB, "home_plc", ["ISO7741DW", "URB2405YMD-6WR3"])
lib.add_custom("home_plc:ISO7742DW", box_symbol(
    "ISO7742DW", "U",
    [("1", "VCC1", "power_in"), ("3", "INA", "input"), ("4", "INB", "input"), ("5", "OUTC", "output"),
     ("6", "OUTD", "output"), ("7", "EN1", "input"), ("2", "GND1", "power_in"), ("8", "GND1", "power_in")],
    [("16", "VCC2", "power_in"), ("14", "OUTA", "output"), ("13", "OUTB", "output"), ("12", "INC", "input"),
     ("11", "IND", "input"), ("10", "EN2", "input"), ("15", "GND2", "power_in"), ("9", "GND2", "power_in")],
    footprint=SOIC16W,
    datasheet="https://www.ti.com/lit/ds/symlink/iso7742.pdf",
    description="Quad digital isolator, 2 forward / 2 reverse, default output high, SOIC-16W"))

prj = Project("io-lite", lib, POWER_NETS)


def two(sheet, lib_id, prefix, at, a, b, value, fp, r=0, **kw):
    """Two-pin part: a is pin 1, b is pin 2. A (24 V, 12 V) value pair also fills the Value_12V field."""
    if isinstance(value, tuple):
        value, kw["fields"] = value[0], {"Value_12V": value[1]}
    return sheet.part(lib_id, prefix, at, {"1": a, "2": b}, value=value, footprint=fp, r=r, **kw)


def R(sheet, at, value, a, b, **kw):
    return two(sheet, "Device:R", "R", at, a, b, value, R0805, **kw)


def C(sheet, at, value, a, b, fp=C0805, **kw):
    return two(sheet, "Device:C", "C", at, a, b, value, fp, **kw)


def CP(sheet, at, value, a, b):
    return two(sheet, "Device:C_Polarized", "C", at, a, b, value, CP8)


def tvs(sheet, at, net, gnd="GND_F", **kw):
    return two(sheet, "Device:D_TVS", "D", at, gnd, net, V_TVS, SMB, r=90, **kw)


def led(sheet, at, anode, value):
    return two(sheet, "Device:LED", "D", at, "GND_F", anode, value, LED0805, r=90)


# ------------------------------------------------------------------ power
s = prj.sheet("power.kicad_sch", "Power")
Y1, Y2, Y3 = 60.96, 132.08, 203.2

s.text("Supply input, 24 V or 12 V: resettable fuse, TVS, series diode against reversed polarity", (25.4, Y1 - 27.94))
s.part("Connector_Generic:Conn_01x03", "J", (40.64, Y1), {"1": "VIN_T", "2": "GND_F", "3": "FE"},
       value="L+, M, FE", footprint=TERMINAL % (3, 3))
two(s, "Device:Polyfuse", "F", (71.12, Y1), "VIN_T", "VIN_FUSED", "PTC 1.1A 33V", F1812)
tvs(s, (91.44, Y1), "VIN_FUSED")
two(s, "Device:D_Schottky", "D", (116.84, Y1), "+VIN_F", "VIN_FUSED", "SS36", SMA, r=270)
CP(s, (137.16, Y1), "100u 50V", "+VIN_F", "GND_F")
C(s, (157.48, Y1), "100n 100V", "+VIN_F", "GND_F")
C(s, (177.8, Y1), "4n7 1kV", "FE", "GND_F", C1206)
R(s, (198.12, Y1), "1M", "FE", "GND_F")
s.flag("+VIN_F", (228.6, Y1 - 5.08))
s.flag("GND_F", (228.6, Y1 + 5.08))

s.text("Field logic supply, 5 V. The 33R takes surges and part of the heat. A K7805-500R3 or R-78E5.0-0.5 switching "
       "module fits in place of the L7805.", (25.4, Y2 - 27.94))
two(s, "Device:R", "R", (40.64, Y2), "+VIN_F", "VREG_IN", "33R 1W", R_AXIAL_1W)
CP(s, (60.96, Y2), "100u 50V", "VREG_IN", "GND_F")
C(s, (81.28, Y2), "100n 100V", "VREG_IN", "GND_F")
s.flag("VREG_IN", (91.44, Y2 + 17.78))
s.part("Regulator_Linear:L7805", "U", (116.84, Y2), {"IN": "VREG_IN", "GND": "GND_F", "OUT": "+5V_F"},
       footprint="Package_TO_SOT_THT:TO-220-3_Horizontal_TabDown")
C(s, (147.32, Y2), "100n", "+5V_F", "GND_F")
C(s, (167.64, Y2), "10u 10V", "+5V_F", "GND_F", C1206)
R(s, (187.96, Y2), "2k2", "+5V_F", "LED_F_A")
led(s, (208.28, Y2), "LED_F_A", "green 5V")

s.text("CPU supply: isolated 5 V, 1.2 A, from 9-36 V in, so it needs no change between 24 V and 12 V. "
       "It also feeds the CPU side of the isolators.", (25.4, Y3 - 27.94))
s.part("home_plc:URB2405YMD-6WR3", "PS", (58.42, Y3),
       {"Vin": "+VIN_F", "GND": "GND_F", "+Vo": "+5V_ISO", "0V": "GND_C"},
       footprint="home_plc:DCDC_Mornsun_URB_YMD-6WR3_THT")
C(s, (99.06, Y3), "1u 100V", "+VIN_F", "GND_F", C1206)
C(s, (119.38, Y3), "10u 10V", "+5V_ISO", "GND_C", C1206)
C(s, (139.7, Y3), "1n Y1", "GND_F", "GND_C", "Capacitor_THT:C_Disc_D8.0mm_W5.0mm_P10.00mm")
s.part("Regulator_Linear:AMS1117-3.3", "U", (182.88, Y3), {"VI": "+5V_ISO", "GND": "GND_C", "VO": "+3V3_C"})
C(s, (213.36, Y3), "10u 10V", "+5V_ISO", "GND_C", C1206)
C(s, (233.68, Y3), "22u 10V", "+3V3_C", "GND_C", C1206)

# ---------------------------------------------------------------- barrier
s = prj.sheet("barrier.kicad_sch", "Stacking connector and isolators")
s.text("Stacking connector, same position numbers as on IO-24 so both CPU boards fit. Pins 9 and 10 (IO_A0/A1 there) "
       "are the fast outputs here;", (25.4, Y1 - 33.02))
s.text("pin 11 (IO_CS_N there) is the register latch; pins 12 and 18 (heartbeat, IO_A2 there) select ADC and DAC.", (25.4, Y1 - 27.94))
s.part("Connector_Generic:Conn_02x10_Odd_Even", "J", (50.8, Y1), {
    "1": "+5V_ISO", "2": "+5V_ISO", "3": "GND_C", "4": "GND_C", "5": "IO_SCK", "6": "GND_C",
    "7": "IO_MOSI", "8": "IO_MISO", "9": "IO_FQ1", "10": "IO_FQ2", "11": "IO_LATCH", "12": "IO_CS_ADC_N",
    "13": "IO_FAULT", "14": "GND_C", "15": "NC", "16": "NC", "17": "NC", "18": "IO_CS_DAC_N",
    "19": "IO_FAST1", "20": "IO_FAST2"},
    value="STACK 2x10", footprint="Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical")
s.text("Idle levels with no CPU fitted: latch and chip selects high, fast outputs off.",
       (25.4, Y2 - 27.94))
R(s, (40.64, Y2), "10k", "+3V3_C", "IO_LATCH")
R(s, (60.96, Y2), "10k", "+3V3_C", "IO_CS_ADC_N")
R(s, (81.28, Y2), "10k", "+3V3_C", "IO_CS_DAC_N")
R(s, (101.6, Y2), "10k", "IO_FQ1", "GND_C")
R(s, (121.92, Y2), "10k", "IO_FQ2", "GND_C")

s.text("Isolator 1: SPI for the 74HC registers", (147.32, Y1 - 27.94))
s.text("Isolator 2: fast I/O, straight through", (147.32, Y2 - 27.94))
s.text("CPU side left (3.3 V), field side right (5 V). Outputs default high if the other side has no power: "
       "digital inputs then read off and IO_FAULT goes high.", (147.32, Y3 + 27.94))
s.text("Isolator 3: analog chip selects, and IO_FAULT = field side has no power", (147.32, Y3 - 27.94))
common = {"VCC1": "+3V3_C", "EN1": "+3V3_C", "GND1": "GND_C", "VCC2": "+5V_F", "EN2": "+5V_F", "GND2": "GND_F"}
s.part("home_plc:ISO7741DW", "U", (177.8, Y1), dict(
    common, INA="IO_SCK", OUTA="F_SCK", INB="IO_MOSI", OUTB="F_MOSI", INC="IO_LATCH", OUTC="F_LATCH",
    IND="F_MISO", OUTD="IO_MISO"))
s.part("home_plc:ISO7742DW", "U", (177.8, Y2), dict(
    common, INA="IO_FQ1", OUTA="F_FQ1", INB="IO_FQ2", OUTB="F_FQ2",
    INC="DI1_N", OUTC="IO_FAST1", IND="DI2_N", OUTD="IO_FAST2"))
s.part("home_plc:ISO7741DW", "U", (177.8, Y3), dict(
    common, INA="IO_CS_ADC_N", OUTA="F_CS_ADC_N", INB="IO_CS_DAC_N", OUTB="F_CS_DAC_N", INC="GND_C", OUTC="NC",
    IND="GND_F", OUTD="IO_FAULT"))
for y in (Y1, Y2, Y3):
    C(s, (223.52, y), "100n", "+3V3_C", "GND_C")
    C(s, (243.84, y), "100n", "+5V_F", "GND_F")

# ---------------------------------------------------------- digital inputs
s = prj.sheet("digital_in.kicad_sch", "Digital inputs")
s.text("8 inputs for PNP (sourcing) sensors, common 1M isolated from the logic. 24 V: 1k8 + 5V1, about 8.7 mA. "
       "12 V: 680R + 2V4, about 9 mA (field Value_12V).", (25.4, 17.78))


def di_channel(n, x, y, fast):
    """Terminal -> TVS -> resistor -> zener -> LED -> optocoupler, drawn with real wires."""
    di, a, b, c, out = "DI%d" % n, "DI%d_A" % n, "DI%d_B" % n, "DI%d_C" % n, "DI%d_N" % n
    rail = y + 12.7
    both = ("1", "2")
    tvs(s, (x, y + 6.35), di, "DI_COM", wired=both)
    two(s, "Device:R", "R", (x + 12.7, y), di, a, V_RIN, R_AXIAL, r=90, wired=both, flat=3.302)
    two(s, "Device:D_Zener", "D", (x + 25.4, y), a, b, V_ZIN, D_AXIAL, wired=both, flat=3.302)
    two(s, "Diode:1N4148W", "D", (x + 33.02, y + 6.35), b, "DI_COM", "1N4148W", SOD123, r=270, wired=both)
    two(s, "Device:LED", "D", (x + 43.18, y), c, b, "green 2V", LED0805, r=180, wired=both, flat=(5.08, 3.302))
    s.port(di, (x, y), (-1, 0))
    s.port("DI_COM", (x, rail), (-1, 0))
    s.wire((x, y), (x + 8.89, y))
    s.wire((x, y), (x, y + 2.54))
    s.wire((x, y + 10.16), (x, rail))
    s.wire((x + 16.51, y), (x + 21.59, y), net=a)
    s.wire((x + 29.21, y), (x + 33.02, y), (x + 39.37, y), net=b)
    s.wire((x + 33.02, y), (x + 33.02, y + 2.54))
    s.wire((x + 33.02, y + 10.16), (x + 33.02, rail))
    s.wire((x + 46.99, y), (x + 49.53, y))
    s.wire((x + 49.53, y), (x + 55.88, y), net=c)
    s.wire((x + 55.88, y + 5.08), (x + 53.34, y + 5.08), (x + 53.34, rail), (x + 33.02, rail), (x, rail))
    oy = y + 2.54
    if fast:
        s.part("Isolator:6N137", "U", (x + 63.5, oy),
               {"1": "NC", "2": c, "3": "DI_COM", "4": "NC", "5": "GND_F", "6": out, "7": "+5V_F", "8": "+5V_F"},
               footprint=DIP8, wired=("2", "3", "6", "7"))
        s.wire((x + 71.12, y), (x + 73.66, y))
        s.port("+5V_F", (x + 73.66, y), (0, -1))
        s.wire((x + 71.12, oy), (x + 83.82, oy))
        s.wire((x + 83.82, oy), (x + 83.82, y))
        R(s, (x + 83.82, y - 3.81), "2k2", "+5V_F", out, wired=("2",))
        s.port(out, (x + 83.82, oy), (1, 0))
        C(s, (x + 111.76, y), "100n", "+5V_F", "GND_F")
    else:
        s.part("Isolator:PC817", "U", (x + 63.5, oy), {"1": c, "2": "DI_COM", "3": "GND_F", "4": out},
               footprint="Package_DIP:DIP-4_W7.62mm_Socket", wired=("1", "2", "3", "4"))
        s.wire((x + 71.12, y + 5.08), (x + 73.66, y + 5.08))
        s.port("GND_F", (x + 73.66, y + 5.08), (0, 1))
        s.wire((x + 71.12, y), (x + 83.82, y), (x + 96.52, y))
        s.wire((x + 83.82, y), (x + 83.82, y - 2.54))
        R(s, (x + 83.82, y - 6.35), "10k", "+5V_F", out, wired=("2",))
        s.wire((x + 96.52, y), (x + 96.52, y + 2.54))
        C(s, (x + 96.52, y + 6.35), "100n", out, "GND_F", wired=("1",))
        s.port(out, (x + 96.52, y), (1, 0))


for n in range(1, 9):
    di_channel(n, 45.72 if n % 2 else 246.38, 48.26 + 50.8 * ((n - 1) // 2), n <= 2)
s.text("DI1, DI2: fast (6N137). They reach the 74HC165 and, through isolator 2, the CPU pins IO_FAST1/2.", (25.4, 22.86))
s.text("DI3-DI8: normal (PC817), about 1 ms filter from 10k and 100n. DIx_N is low when the input is on.", (25.4, 27.94))
s.part("Connector_Generic:Conn_01x09", "J", (60.96, 251.46),
       dict({str(i): "DI%d" % i for i in range(1, 9)}, **{"9": "DI_COM"}),
       value="DI1-DI8, 1M", footprint=TERMINAL % (9, 9))

# --------------------------------------------------------------- registers
s = prj.sheet("registers.kicad_sch", "SPI registers and watchdog")
s.text("Inputs: 74HC165. Reads 0 = on, bit 0 = DI1. PL low loads, so the latch pin must be HIGH while clocking.",
       (25.4, Y1 - 33.02))
s.part("74xx:74HC165", "U", (66.04, Y1 + 5.08), dict(
    {"D%d" % (i - 1): "DI%d_N" % i for i in range(1, 9)},
    **{"~{PL}": "F_LATCH", "CP": "REG_SCK", "~{CE}": "GND_F", "DS": "+5V_F", "Q7": "REG_MISO", "~{Q7}": "NC",
       "VCC": "+5V_F", "GND": "GND_F"}), value="74HC165", footprint=SOIC16)
C(s, (106.68, Y1), "100n", "+5V_F", "GND_F")
R(s, (127, Y1), "4k7", "REG_MISO", "F_MISO")
s.text("4k7: the ADC overrides", (116.84, Y1 + 20.32))
s.text("Outputs: 74HC595. 1 = on, bit 0 = DO1. Outputs change on the rising edge of the latch.", (160.02, Y1 - 33.02))
s.part("74xx:74HC595", "U", (193.04, Y1), dict(
    {"Q" + "ABCDEFGH"[i - 1]: "DO_Q%d" % i for i in range(1, 9)},
    **{"SER": "F_MOSI", "SRCLK": "REG_SCK", "RCLK": "F_LATCH", "~{SRCLR}": "POR_N", "~{OE}": "OE_N", "QH'": "NC",
       "VCC": "+5V_F", "GND": "GND_F"}), value="74HC595", footprint=SOIC16)
C(s, (233.68, Y1), "100n", "+5V_F", "GND_F")

s.text("Watchdog: every falling edge of the latch restarts a 0.1 s pulse (0.45 x R x C). No scans for 0.1 s: "
       "OE_N goes high and all outputs turn off.", (25.4, Y2 - 30.48))
M = "74xx:74HC123"
u = s.part(M, "U", (76.2, Y2), {"A": "F_LATCH", "B": "+5V_F", "Clr": "POR_N", "Cext": "WD_C", "RCext": "WD_RC",
                                "Q": "WD_OK", "~{Q}": "OE_N"}, value="74HC123", footprint=SOIC16)
C(s, (111.76, Y2), "470n", "WD_C", "WD_RC")
R(s, (127, Y2), "470k", "+5V_F", "WD_RC")
R(s, (147.32, Y2), "2k2", "WD_OK", "WD_LED")
led(s, (162.56, Y2), "WD_LED", "green RUN")
s.part(M, "U", (203.2, Y2), {"A": "GND_F", "B": "GND_F", "Clr": "GND_F", "Cext": "NC", "RCext": "NC",
                             "Q": "NC", "~{Q}": "NC"}, value="74HC123", footprint=SOIC16, unit=2, ref=u)
s.part(M, "U", (243.84, Y2), {"VCC": "+5V_F", "GND": "GND_F"}, value="74HC123", footprint=SOIC16, unit=3, ref=u)
C(s, (264.16, Y2), "100n", "+5V_F", "GND_F")
s.text("Power-on reset, 10 ms: clears the 595 shift register and holds the watchdog off", (289.56, Y2 - 30.48))
R(s, (299.72, Y2), "100k", "+5V_F", "POR_N")
two(s, "Diode:1N4148W", "D", (320.04, Y2), "+5V_F", "POR_N", "1N4148W", SOD123, r=270)
C(s, (345.44, Y2), "100n", "POR_N", "GND_F")

s.text("74HC08 (AND). Left: fast outputs, on when IO_FQx is high and the watchdog is running. Right: the registers "
       "only see the clock while neither analog chip is selected.", (25.4, Y3 - 22.86))
G = "74xx:74LS08"  # KiCad has no 74HC08 symbol; the pinout is the same
g = dict(value="74HC08", footprint=SOIC14)
u = s.part(G, "U", (60.96, Y3), {"1": "F_FQ1", "2": "WD_OK", "3": "FQ_D1"}, **g)
s.part(G, "U", (111.76, Y3), {"4": "F_FQ2", "5": "WD_OK", "6": "FQ_D2"}, unit=2, ref=u, **g)
s.part(G, "U", (167.64, Y3), {"9": "F_CS_ADC_N", "10": "F_CS_DAC_N", "8": "REG_SEL"}, unit=3, ref=u, **g)
s.part(G, "U", (220.98, Y3), {"12": "REG_SEL", "13": "F_SCK", "11": "REG_SCK"}, unit=4, ref=u, **g)
s.part(G, "U", (264.16, Y3), {"VCC": "+5V_F", "GND": "GND_F"}, unit=5, ref=u, **g)
C(s, (284.48, Y3), "100n", "+5V_F", "GND_F")

# ----------------------------------------------------------------- outputs
s = prj.sheet("digital_out.kicad_sch", "Digital outputs")
s.text("10 high-side (sourcing) outputs: the load goes between the terminal and 0 V. 200 mA each with all on; no "
       "short-circuit protection, so the TBD62783A sit in sockets.", (25.4, 20.32))
s.text("Coils freewheel through the diodes to 0 V inside the TBD62783A, so PWM into a coil is fine. The TVS diodes "
       "take surges from the cable.", (25.4, 25.4))
for chip, y in ((0, Y1), (1, Y2)):
    drive = ["DO_Q%d" % (chip * 4 + k) for k in range(1, 5)] + ["FQ_D%d" % (chip + 1)]
    outs = ["DO%d" % (chip * 4 + k) for k in range(1, 5)] + ["FQ%d" % (chip + 1)]
    nets = {"GND": "GND_F", "VCC": "+2L_F"}
    for k in (6, 7, 8):
        nets["I%d" % k], nets["O%d" % k] = "GND_F", "NC"
    for k in range(5):
        nets["I%d" % (k + 1)], nets["O%d" % (k + 1)] = drive[k], outs[k]
        x = 134.62 + k * 53.34
        tvs(s, (x, y), outs[k])
        R(s, (x + 20.32, y), "2k2", drive[k], outs[k] + "_LED")
        led(s, (x + 33.02, y), outs[k] + "_LED", "yellow")
    s.part("Transistor_Array:TBD62783A", "U", (58.42, y), nets, value="TBD62783APG",
           footprint="Package_DIP:DIP-18_W7.62mm_Socket")
    C(s, (101.6, y), "100n 100V", "+2L_F", "GND_F")
s.part("Connector_Generic:Conn_01x12", "J", (58.42, Y3), dict(
    {str(i): "DO%d" % i for i in range(1, 9)}, **{"9": "FQ1", "10": "FQ2", "11": "2L_T", "12": "GND_F"}),
    value="DO1-DO8, FQ1, FQ2, 2L+, M", footprint=TERMINAL % (12, 12))
s.text("Load supply 2L+: separate terminal, so an emergency stop can cut the loads and leave the PLC running. "
       "Fuse, TVS, series diode against reversed polarity.", (111.76, Y3 - 27.94))
two(s, "Device:Fuse", "F", (121.92, Y3), "2L_T", "2L_FUSED", "T2.5A 5x20",
    "Fuse:Fuseholder_Clip-5x20mm_Littelfuse_111_Inline_P20.00x5.00mm_D1.05mm_Horizontal")
tvs(s, (142.24, Y3), "2L_FUSED")
two(s, "Device:D_Schottky", "D", (167.64, Y3), "+2L_F", "2L_FUSED", "SB560",
    "Diode_THT:D_DO-201AD_P15.24mm_Horizontal", r=270)
CP(s, (187.96, Y3), "100u 50V", "+2L_F", "GND_F")
s.flag("+2L_F", (208.28, Y3))

# ----------------------------------------------------------- analog inputs
s = prj.sheet("analog_in.kicad_sch", "Analog inputs")
s.text("4 inputs, not isolated from the field 0 V. Jumper open: 0-10 V, 400 counts per volt. Jumper fitted: 0/4-20 mA "
       "through 100R, 40 counts per mA.", (25.4, 20.32))
s.text("The 50 mA PTC protects the 100R shunt if 24 V is wired to a current input. 30k / 20k divides by 2.5; with "
       "100n it filters at about 130 Hz.", (25.4, 25.4))


def ai_channel(n, x, y):
    ai, a, i, out = "AI%d" % n, "AI%d_A" % n, "AI%d_I" % n, "AI%d_S" % n
    both = ("1", "2")
    tvs(s, (x, y + 6.35), ai, wired=("2",))
    two(s, "Device:Polyfuse", "F", (x + 17.78, y), ai, a, "PTC 50mA 60V", F1812, r=90, wired=both, flat=3.81)
    two(s, "Jumper:Jumper_2_Open", "JP", (x + 30.48, y + 10.16), i, a, "0-20 mA",
        "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", r=90, wired=both)
    two(s, "Device:R", "R", (x + 30.48, y + 21.59), i, "GND_F", "100R 1% 1W", R_AXIAL_1W, wired=("1",))
    R(s, (x + 63.5, y), "30k 1%", a, out, r=90, wired=both, flat=3.302)
    R(s, (x + 76.2, y + 6.35), "20k 1%", out, "GND_F", wired=("1",))
    C(s, (x + 91.44, y + 6.35), "100n", out, "GND_F", wired=("1",))
    s.part("Diode:BAT54S", "D", (x + 114.3, y + 11.43), {"A": "GND_F", "K": "+5V_F", "COM": out}, footprint="Package_TO_SOT_SMD:SOT-23")
    s.port(ai, (x, y), (-1, 0))
    s.port(out, (x + 96.52, y), (1, 0))
    s.wire((x, y), (x + 13.97, y))
    s.wire((x, y), (x, y + 2.54))
    s.wire((x + 21.59, y), (x + 30.48, y), net=a)
    s.wire((x + 30.48, y), (x + 59.69, y))
    s.wire((x + 30.48, y), (x + 30.48, y + 5.08))
    s.wire((x + 30.48, y + 17.78), (x + 30.48, y + 15.24))
    s.wire((x + 30.48, y + 17.78), (x + 33.02, y + 17.78))
    s.port(i, (x + 33.02, y + 17.78), (1, 0))
    s.wire((x + 67.31, y), (x + 76.2, y), (x + 91.44, y), (x + 96.52, y))
    s.wire((x + 76.2, y), (x + 76.2, y + 2.54))
    s.wire((x + 91.44, y), (x + 91.44, y + 2.54))


for n in range(1, 5):
    ai_channel(n, 45.72 if n % 2 else 246.38, 48.26 + 55.88 * ((n - 1) // 2))
YB, YC = 182.88, 238.76
s.part("Connector_Generic:Conn_01x06", "J", (53.34, YB),
       {"1": "AI1", "2": "AI2", "3": "AI3", "4": "AI4", "5": "GND_F", "6": "GND_F"},
       value="AI1-AI4, M, M", footprint=TERMINAL % (6, 6))
s.text("ADC: MCP3208, 12 bit. CH4 measures the supply, about 99 counts per volt.", (93.98, YB - 27.94))
s.part("Analog_ADC:MCP3208", "U", (129.54, YB), {
    "CH0": "AI1_S", "CH1": "AI2_S", "CH2": "AI3_S", "CH3": "AI4_S", "CH4": "VIN_MON", "CH5": "GND_F", "CH6": "GND_F",
    "CH7": "GND_F", "DGND": "GND_F", "AGND": "GND_F", "Vref": "VREF_4V1", "Vdd": "+5V_A", "CLK": "F_SCK",
    "Dout": "F_MISO", "Din": "F_MOSI", "~{CS}/SHDN": "F_CS_ADC_N"}, value="MCP3208-CI/SL", footprint=SOIC16)
R(s, (182.88, YB), "91k 1%", "+VIN_F", "VIN_MON")
R(s, (198.12, YB), "10k 1%", "VIN_MON", "GND_F")
C(s, (213.36, YB), "100n", "VIN_MON", "GND_F")
s.text("Analog 5 V and 4.096 V reference, shared with the DAC", (236.22, YB - 27.94))
R(s, (241.3, YB), "10R", "+5V_F", "+5V_A")
C(s, (256.54, YB), "10u 10V", "+5V_A", "GND_F", C1206)
C(s, (276.86, YB), "100n", "+5V_A", "GND_F")
s.flag("+5V_A", (297.18, YB - 10.16))
R(s, (320.04, YB), "680R", "+5V_A", "VREF_4V1")
s.part("Reference_Voltage:LM4040LP-4.1", "U", (337.82, YB), {"K": "VREF_4V1", "A": "GND_F"}, r=270)
C(s, (358.14, YB), "1u", "VREF_4V1", "GND_F")
s.flag("VREF_4V1", (373.38, YB - 10.16))

# ---------------------------------------------------------- analog outputs
s = prj.sheet("analog_out.kicad_sch", "Analog outputs")
s.text("2 outputs, 0-10 V, 400 counts per volt. The op amp runs from the board supply: with 12 V in, the output "
       "stops at about 7.5 V.", (25.4, Y1 - 33.02))
s.text("Watchdog: OE_N high turns the 2N7002 on, which pulls both outputs to 0 V.", (25.4, Y1 - 27.94))
s.part("Analog_DAC:MCP4922", "U", (68.58, Y1 + 5.08), {
    "Vdd": "+5V_A", "Vss": "GND_F", "~{CS}": "F_CS_DAC_N", "SCK": "F_SCK", "SDI": "F_MOSI", "~{LDAC}": "GND_F",
    "~{SHDN}": "+5V_A", "VA": "DAC_A", "VB": "DAC_B", "VrefA": "VREF_4V1", "VrefB": "VREF_4V1", "NC": "NC"},
    value="MCP4922-E/SL", footprint=SOIC14)
C(s, (106.68, Y1), "100n", "+5V_A", "GND_F")
O = "Amplifier_Operational:LM358"
o = dict(value="LM358", footprint=DIP8)
u = None
for n, y in ((1, Y2), (2, Y3)):
    dac, pos, neg, out, ao = "DAC_" + "AB"[n - 1], "AO%d_P" % n, "AO%d_N" % n, "AO%d_DRV" % n, "AO%d" % n
    R(s, (33.02, y), "100k", dac, "GND_F")
    R(s, (53.34, y), "10k", dac, pos)
    C(s, (73.66, y), "100n", pos, "GND_F")
    s.part("Transistor_FET:2N7002", "Q", (99.06, y), {"G": "OE_N", "D": pos, "S": "GND_F"})
    pins = {"3": pos, "2": neg, "1": out} if n == 1 else {"5": pos, "6": neg, "7": out}
    r = s.part(O, "U", (142.24, y), pins, unit=n, ref=u, **o)
    u = u or r
    R(s, (177.8, y), "100R", out, ao)
    R(s, (198.12, y), "15k 1%", ao, neg)
    R(s, (218.44, y), "10k 1%", neg, "GND_F")
    C(s, (238.76, y), "1n", out, neg)
    tvs(s, (259.08, y), ao)
s.part(O, "U", (147.32, Y1), {"V+": "VREG_IN", "V-": "GND_F"}, unit=3, ref=u, **o)
C(s, (167.64, Y1), "100n 100V", "VREG_IN", "GND_F")
s.part("Connector_Generic:Conn_01x03", "J", (220.98, Y1), {"1": "AO1", "2": "AO2", "3": "GND_F"},
       value="AO1, AO2, M", footprint=TERMINAL % (3, 3))

prj.write(os.path.join(ROOT, "io-lite"), "home_plc IO-LITE", "0.1")
write_library(SHARED_LIB, lib, ["home_plc:ISO7742DW"] + prj.power_syms)
json.dump({"%s.%s" % k: v for k, v in prj.intent.items()},
          open(os.path.join(HERE, "io_lite.intent.json"), "w"), indent=0, sort_keys=True)
print("sheets:", [x.file for x in prj.sheets],
      "parts:", sum(v for k, v in prj.refs.items() if not k.startswith("#")))
