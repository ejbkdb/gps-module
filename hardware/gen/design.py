"""RC15 B04 design data: parts, pin-to-net map and placement.

B04 = one board: nRF52840 module (Ebyte E73-2G4M08S1C) + u-blox SAM-M10Q GPS
(patch antenna on top) + USB-C (programming and 100 mA charging) + JST-PH
battery. Connectors and the power section sit on the bottom side.

Edit this file, then run `make hw`. Coordinates are millimetres from the
top-left board corner, y down, seen from the TOP (bottom-side parts too).
"""

REV = "B04"
BOARD_W, BOARD_H = 41.4, 20.0

# Footprints: (library, name). "RC15" = generated in build.py. Stock KiCad
# footprints are copied into hardware/RC15.pretty at build time.
FP_E73 = ("RC15", "E73-2G4M08S1C")
FP_SAM = ("RC15", "ublox_SAM-M10Q")          # = KiCad SAM-M8Q land pattern, verified vs IM Fig. 23
FP_R0402 = ("Resistor_SMD", "R_0402_1005Metric")
FP_C0402 = ("Capacitor_SMD", "C_0402_1005Metric")
FP_C0603 = ("Capacitor_SMD", "C_0603_1608Metric")
FP_LED0603 = ("LED_SMD", "LED_0603_1608Metric")
FP_SOT23 = ("Package_TO_SOT_SMD", "SOT-23")
FP_SOT235 = ("Package_TO_SOT_SMD", "SOT-23-5")
FP_SOT236 = ("Package_TO_SOT_SMD", "SOT-23-6")
FP_SOD123 = ("Diode_SMD", "D_SOD-123")
FP_PH2 = ("Connector_JST", "JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal")
FP_USBC = ("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12")
FP_SW = ("Button_Switch_SMD", "SW_Push_1P1T_XKB_TS-1187A")
FP_TP = ("TestPoint", "TestPoint_Pad_D1.0mm")

NETCLASSES = {
    "Default": (0.15, 0.10),
    "Power": (0.30, 0.12),
}
POWER_NETS = {"VBUS", "VSYS", "BAT", "PACK", "3V3", "V_GPS", "GND"}

# --- E73-2G4M08S1C (nRF52840) pad -> (name, net) --------------------------
_E73_NAMES = {
    1: "P1.11", 2: "P1.10", 3: "P0.03", 4: "P0.28", 5: "GND", 6: "P1.13", 7: "P0.02", 8: "P0.29",
    9: "P0.31", 10: "P0.30", 11: "P0.00", 12: "P0.26", 13: "P0.01", 14: "P0.06", 15: "P0.05",
    16: "P0.08", 17: "P1.09", 18: "P0.04", 19: "VDD", 20: "P0.12", 21: "GND", 22: "P0.07",
    23: "VDDH", 24: "GND", 25: "DCCH", 26: "P0.18/RST", 27: "VBUS", 28: "P0.15", 29: "D-",
    30: "P0.17", 31: "D+", 32: "P0.20", 33: "P0.13", 34: "P0.22", 35: "P0.24", 36: "P1.00",
    37: "SWDIO", 38: "P1.02", 39: "SWDCLK", 40: "P1.04", 41: "P0.09", 42: "P1.06", 43: "P0.10",
}
_E73_NETS = {
    2: "LED",            # P1.10 = Adafruit Feather bootloader LED2 (active high)
    5: "GND", 21: "GND", 24: "GND",
    15: "VSENSE",        # P0.05 / AIN3
    32: "GPS_EN_N",      # P0.20, low = GPS on (escapes straight toward Q2)
    19: "3V3", 23: "3V3",  # normal-voltage mode: VDDH tied to VDD, DCCH open
    26: "RESET_N", 27: "VBUS", 29: "USB_DN", 31: "USB_DP",
    33: "MCU_RX",        # P0.13 <- GPS TXD
    35: "MCU_TX",        # P0.24 -> R3 -> GPS RXD
    37: "SWDIO", 39: "SWDCLK",
    38: "BUTTON",        # P1.02 = Feather bootloader DFU button (hold at reset -> UF2 drive)
}
E73_PINS = {str(n): (nm, _E73_NETS.get(n)) for n, nm in _E73_NAMES.items()}

# --- SAM-M10Q --------------------------------------------------------------
_SAM = {1: ("GND", "GND"), 2: ("V_IO", "V_GPS"), 3: ("V_BCKP", "3V3"), 4: ("GND", "GND"),
        5: ("GND", "GND"), 6: ("GND", "GND"), 7: ("TIMEPULSE", None), 8: ("SAFEBOOT_N", None),
        9: ("SDA", None), 10: ("GND", "GND"), 11: ("GND", "GND"), 12: ("SCL", None),
        13: ("TXD", "MCU_RX"), 14: ("RXD", "GPS_RXD"), 15: ("GND", "GND"), 16: ("GND", "GND"),
        17: ("VCC", "V_GPS"), 18: ("RESET_N", None), 19: ("EXTINT", None), 20: ("GND", "GND")}
SAM_PINS = {str(n): v for n, v in _SAM.items()}

# --- USB-C (HRO TYPE-C-31-M-12), USB 2.0 device, sink only ------------------
USBC_PINS = {
    "A1": ("GND", "GND"), "A12": ("GND", "GND"), "B1": ("GND", "GND"), "B12": ("GND", "GND"),
    "A4": ("VBUS", "VBUS"), "A9": ("VBUS", "VBUS"), "B4": ("VBUS", "VBUS"), "B9": ("VBUS", "VBUS"),
    "A5": ("CC1", "CC1"), "B5": ("CC2", "CC2"),
    "A6": ("D+", "USB_DP"), "B6": ("D+", "USB_DP"), "A7": ("D-", "USB_DN"), "B7": ("D-", "USB_DN"),
    "A8": ("SBU1", None), "B8": ("SBU2", None), "SH": ("SHIELD", "GND"),
}


def R(v, mpn, lcsc):
    return dict(value=v, mpn=mpn, mfr="UNI-ROYAL", lcsc=lcsc, fp=FP_R0402)


R100K = ("100k", "0402WGF1003TCE", "C25741")
R10K = ("10k", "0402WGF1002TCE", "C25744")
R5K1 = ("5.1k", "0402WGF5101TCE", "C25905")
R1K = ("1k", "0402WGF1001TCE", "C11702")
R470 = ("470R", "0402WGF4700TCE", "C25117")
C47U = dict(value="4.7uF", mpn="CL10A475KO8NNNC", mfr="Samsung", lcsc="C19666", fp=FP_C0603)
C100N = dict(value="100nF", mpn="CL05B104KO5NNNC", mfr="Samsung", lcsc="C1525", fp=FP_C0402)
C10N = dict(value="10nF", mpn="CL05B103KB5NNNC", mfr="Samsung", lcsc="C15195", fp=FP_C0402)


def two(a, b):
    return {"1": ("1", a), "2": ("2", b)}


# ref: dict(value, mpn, mfr, lcsc, fp, pins, at=(x, y, rot), side "F"/"B", role, pintypes)
PARTS = {
    # ===================== TOP =====================
    "U1": dict(value="E73-2G4M08S1C", mpn="E73-2G4M08S1C", mfr="Ebyte", lcsc="C356849", fp=FP_E73,
               at=(34.1, 10, 0), pins=E73_PINS,
               pintypes={"19": "power_in", "23": "power_in", "5": "power_in", "21": "power_in", "24": "power_in"},
               role="nRF52840 + BLE, USB; ceramic antenna at bottom edge"),
    "U2": dict(value="SAM-M10Q", mpn="SAM-M10Q-00B", mfr="u-blox", lcsc="C5443880", fp=FP_SAM,
               at=(8.5, 10, 0), pins=SAM_PINS,
               pintypes={"17": "power_in", "2": "power_in", "3": "power_in", "13": "output", "14": "input"},
               role="GNSS M10 with patch antenna (faces sky)"),
    "SW1": dict(value="BUTTON", mpn="TS-1187A-B-A-B", mfr="XKB", lcsc="C318884", fp=FP_SW,
                at=(21.5, 3.3, 0), pins=two("BUTTON", "GND"),
                role="Start/stop; hold while plugging USB = UF2 bootloader"),
    "D1": dict(value="Green", mpn="KT-0603G", mfr="KENTO", lcsc="C12624", fp=FP_LED0603,
               at=(18.105, 7.6, 0), pins={"1": ("K", "GND"), "2": ("A", "LED_A")}, role="Status LED"),
    "R5": dict(**R(*R1K), at=(20.61, 7.6, 0), pins=two("LED", "LED_A"), role="Status LED resistor"),
    "D2": dict(value="Red", mpn="KT-0603R", mfr="KENTO", lcsc="C2286", fp=FP_LED0603,
               at=(25.07, 7.6, 0), pins={"1": ("K", "CHG_N"), "2": ("A", "CHG_A")}, role="Charging LED"),
    "R4": dict(**R(*R1K), at=(22.565, 7.6, 0), pins=two("VBUS", "CHG_A"), role="Charge LED resistor"),
    "Q2": dict(value="AO3401A", mpn="AO3401A", mfr="AOS", lcsc="C15127", fp=FP_SOT23,
               at=(18.6, 10.2, 0), pins={"1": ("G", "GPS_GATE"), "2": ("S", "3V3"), "3": ("D", "V_GPS")},
               pintypes={"3": "power_out"}, role="GPS power switch (VCC + V_IO together)"),
    "R6": dict(**R(*R100K), at=(21.6, 10.2, 90), pins=two("3V3", "GPS_GATE"), role="GPS off by default"),
    "R7": dict(**R(*R10K), at=(23, 10.2, 90), pins=two("GPS_EN_N", "GPS_GATE"), role="Gate drive + slew R"),
    "C5": dict(**C10N, at=(24.4, 10.2, 90), pins=two("3V3", "GPS_GATE"), role="Slew C: V_IO ramp > 83 us"),
    # ===================== BOTTOM =====================
    "J2": dict(value="USB-C", mpn="TYPE-C-31-M-12", mfr="HRO", lcsc="C165948", fp=FP_USBC,
               at=(21.5, 17, 0), side="B", pins=USBC_PINS, role="USB 2.0 + 5 V in (programming, charging)"),
    "R9": dict(**R(*R5K1), at=(18, 9.6, 0), side="B", pins=two("CC1", "GND"), role="CC1 sink pull-down"),
    "R10": dict(**R(*R5K1), at=(25, 9.6, 0), side="B", pins=two("CC2", "GND"), role="CC2 sink pull-down"),
    "U5": dict(value="USBLC6-2SC6", mpn="USBLC6-2SC6", mfr="ST", lcsc="C7519", fp=FP_SOT236,
               at=(21.5, 8.6, 0), side="B",
               pins={"1": ("IO1", "USB_DP"), "2": ("GND", "GND"), "3": ("IO2", "USB_DN"),
                     "4": ("IO2", "USB_DN"), "5": ("VBUS", "VBUS"), "6": ("IO1", "USB_DP")},
               role="USB ESD"),
    "C10": dict(**C47U, at=(9.4, 5.9, 0), side="B", pins=two("VBUS", "GND"), role="VBUS / charger input"),
    "U4": dict(value="MCP73831", mpn="MCP73831T-2ACI/OT", mfr="Microchip", lcsc="C424093", fp=FP_SOT235,
               at=(13.2, 5, 0), side="B",
               pins={"1": ("STAT", "CHG_N"), "2": ("VSS", "GND"), "3": ("VBAT", "BAT"),
                     "4": ("VDD", "VBUS"), "5": ("PROG", "PROG")},
               role="1S Li-ion charger, 4.20 V"),
    "R8": dict(**R(*R10K), at=(13.2, 7.9, 0), side="B", pins=two("PROG", "GND"), role="Charge current 1000/10k = 100 mA"),
    "C11": dict(**C47U, at=(16.1, 5.9, 90), side="B", pins=two("BAT", "GND"), role="Charger output"),
    "Q1": dict(value="AO3401A", mpn="AO3401A", mfr="AOS", lcsc="C15127", fp=FP_SOT23,
               at=(13.2, 11, 0), side="B", pins={"1": ("G", "GND"), "2": ("S", "BAT"), "3": ("D", "PACK")},
               role="Battery reverse-polarity protection"),
    "J1": dict(value="BATT PH2.0", mpn="WAFER-PH2.0-2PWB", mfr="XUNPU", lcsc="C3029440", fp=FP_PH2,
               at=(5, 13.5, 90), side="B",
               pins={"1": ("+", "PACK"), "2": ("-", "GND"), "MP": ("MP", "GND")},
               pintypes={"1": "power_out", "2": "power_out"},
               role="Battery: Adafruit 1570 JST-PH lead (PH 2.0 clone; JST C295747 sold out)"),
    "Q4": dict(value="AO3401A", mpn="AO3401A", mfr="AOS", lcsc="C15127", fp=FP_SOT23,
               at=(13.2, 15, 0), side="B", pins={"1": ("G", "VBUS"), "2": ("S", "VSYS"), "3": ("D", "BAT")},
               role="Load sharing: battery -> VSYS only without USB"),
    "R11": dict(**R(*R100K), at=(7, 3, 0), side="B", pins=two("VBUS", "GND"), role="Q4 gate pull-down"),
    "D3": dict(value="B5819W", mpn="B5819W SL", mfr="CJ", lcsc="C8598", fp=FP_SOD123,
               at=(12.6, 18.6, 0), side="B", pins={"1": ("K", "VSYS"), "2": ("A", "VBUS")},
               role="Load sharing: USB -> VSYS"),
    "U3": dict(value="ME6211C33M5G-N", mpn="ME6211C33M5G-N", mfr="Microne", lcsc="C82942", fp=FP_SOT235,
               at=(30.1, 3, 0), side="B",
               pins={"1": ("VIN", "VSYS"), "2": ("GND", "GND"), "3": ("EN", "VSYS"), "4": ("NC", None), "5": ("VOUT", "3V3")},
               pintypes={"5": "power_out"}, role="3.3 V LDO 500 mA"),
    "C1": dict(**C47U, at=(30.1, 6, 0), side="B", pins=two("VSYS", "GND"), role="LDO input"),
    "C2": dict(**C47U, at=(34.1, 3, 90), side="B", pins=two("3V3", "GND"), role="LDO output"),
    "C3": dict(**C47U, at=(36.6, 3, 90), side="B", pins=two("3V3", "GND"), role="E73 VDD bulk"),
    "C4": dict(**C100N, at=(38.6, 3, 90), side="B", pins=two("3V3", "GND"), role="E73 VDD decoupling"),
    "R1": dict(**R(*R100K), at=(34.1, 7, 0), side="B", pins=two("BAT", "VSENSE"), role="Battery divider top"),
    "R2": dict(**R(*R100K), at=(34.1, 8.2, 0), side="B", pins=two("VSENSE", "GND"), role="Battery divider bottom"),
    "C9": dict(**C100N, at=(36.6, 7, 0), side="B", pins=two("VSENSE", "GND"), role="SAADC sample cap"),
    "C6": dict(**C47U, at=(10.4, 1.3, 0), side="B", pins=two("V_GPS", "GND"), role="GPS VCC bulk"),
    "C7": dict(**C100N, at=(13, 1.3, 0), side="B", pins=two("V_GPS", "GND"), role="GPS VCC decoupling"),
    "C8": dict(**C100N, at=(19.0, 4.2, 0), side="B", pins=two("3V3", "GND"), role="GPS V_BCKP"),
    "R3": dict(**R(*R470), at=(25, 4.2, 0), side="B", pins=two("MCU_TX", "GPS_RXD"), role="UART TX series"),
    # Test pads (bottom, bare). SWCLK / GND / SWDIO on 2.54 mm = Pi Debug Probe order.
    "TP1": dict(value="SWCLK", fp=FP_TP, at=(29.1, 11, 0), side="B", pins={"1": ("1", "SWDCLK")}),
    "TP2": dict(value="GND", fp=FP_TP, at=(31.64, 11, 0), side="B", pins={"1": ("1", "GND")}),
    "TP3": dict(value="SWDIO", fp=FP_TP, at=(34.18, 11, 0), side="B", pins={"1": ("1", "SWDIO")}),
    "TP4": dict(value="RST", fp=FP_TP, at=(36.72, 11, 0), side="B", pins={"1": ("1", "RESET_N")}),
    "TP5": dict(value="3V3", fp=FP_TP, at=(39.26, 11, 0), side="B", pins={"1": ("1", "3V3")}),
    "TP6": dict(value="BAT", fp=FP_TP, at=(39.26, 8, 0), side="B", pins={"1": ("1", "BAT")}),
}

# Rule areas: (name, polygon, layers) -- layers "all" or "F" (top copper only).
KEEPOUTS = [
    # E73 ceramic antenna: module bottom 3.4 mm + out to the board edge, all layers.
    ("E73_ANT", [(27.3, 15.6), (41.4, 15.6), (41.4, 20.0), (27.3, 20.0)], "all"),
    # No top-layer tracks or vias inside the SAM-M10Q pad ring (u-blox IM 4.3).
    ("GPS_BODY", [(3.0, 4.5), (14.0, 4.5), (14.0, 15.5), (3.0, 15.5)], "F"),
    # No top-layer tracks or vias under the E73 shield.
    ("E73_BODY", [(31.0, 4.4), (38.6, 4.4), (38.6, 15.0), (31.0, 15.0)], "F"),
    # Keep copper on ALL layers (incl. the inner planes) away from the panel mouse-bite tabs.
    ("TAB_TOP_L", [(1.6, 0.0), (6.4, 0.0), (6.4, 1.5), (1.6, 1.5)], "all"),
    ("TAB_TOP_R", [(14.0, 0.0), (18.0, 0.0), (18.0, 1.3), (14.0, 1.3)], "all"),
    ("TAB_BOT_L", [(1.6, 18.5), (6.4, 18.5), (6.4, 20.0), (1.6, 20.0)], "all"),
]

SILK = [  # (x, y, text, size, side)
    (21.5, 16.0, f"RC15 {REV}", 0.7, "F"),
    (5.0, 18.6, "BATT", 0.6, "B"),
    (32.4, 15.10, "made by", 0.65, "B"),
    (32.4, 16.55, "GRAHAM AND", 0.70, "B"),
    (32.4, 18.00, "GARRETT", 0.70, "B"),
]
XMAS_TREE = (38.9, 18.65, 1.0, "B")  # (cx, base_y, scale, side) on B.SilkS left of credit text
TP_LABEL_DY = 1.9   # labels clear of the 1.0 mm test pads

# Break-away panel: 1 x 2 boards so JLC's minimum of 2 assembled panels = 4 boards. Padded to
# 72 x 72 mm, above Standard PCBA's 70 x 70 minimum and inside the <= 100 x 100 mm PCB tier.
# Previous 2 x 2 layout (8 boards at the 2-panel minimum):
# 2 x 2 boards in JLC's <= 100 x 100 mm tier: 4 mm gaps (clears facing USB-C overhangs),
# 5 mm frame, padded to 99.5 x 99.5. The bottom row is rotated 180 deg so facing edges are
# antenna keep-out <-> the empty strip under J1: every tab lands on copper-free board edge.
PANEL = dict(rows=2, cols=1, space=2.0, hspace=2.0, vspace=5.0, frame=5.0, size=(72.0, 72.0), alternation="rows")

# KiKit tab annotations on the edge: away from USB-C/JST mouths, C6/C7, D3 and E73 pads.
# No side tabs (the right edge has E73 lands 0.3 mm from the edge, the left edge is the J1 mouth).
# Top-edge tabs go to the frame; bottom-edge tabs MUST be symmetric around x = BOARD_W / 2 (20.7 mm)
# so they meet the 180°-rotated row directly across the gap: 4.0 <-> 37.4 (both copper-free).
# (x, y) points on the board edge; build.py derives KiKit's orientation from the edge.
PANEL_TABS = [(4.0, 0.0), (16.0, 0.0), (4.0, 20.0), (37.4, 20.0)]

EXTERNAL = [
    ("Battery", "Adafruit", "1570", "Protected 1S LiPo 100 mAh, JST-PH lead (plugs into J1)",
     "https://www.adafruit.com/product/1570"),
    ("USB-C cable", "Generic", "USB-C to USB-A/C", "Programming (UF2 drag-and-drop) and charging", ""),
    ("SWD (one time)", "Raspberry Pi", "Debug Probe", "Only to load the UF2 bootloader into a blank E73 via TP1-TP3",
     "https://www.raspberrypi.com/products/debug-probe/"),
]
