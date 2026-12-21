"""RC15 B03 design data: parts, pin-to-net map and placement.

Edit this file, then run `make hw` to regenerate schematic, PCB, routing,
checks and fabrication outputs. Board coordinates are millimetres from the
top-left board corner, y pointing down (KiCad convention), top view.
"""

REV = "B03"
BOARD_W, BOARD_H = 22.0, 28.0

# Footprints: (library, name). "RC15" is the project-local library in
# hardware/RC15.pretty; stock KiCad footprints are copied into it at build
# time so the project never depends on the installed library version.
FP_BMD350 = ("RC15", "BMD-350")
FP_R0402 = ("Resistor_SMD", "R_0402_1005Metric")
FP_C0402 = ("Capacitor_SMD", "C_0402_1005Metric")
FP_C0603 = ("Capacitor_SMD", "C_0603_1608Metric")
FP_L0402 = ("Inductor_SMD", "L_0402_1005Metric")
FP_LED0603 = ("LED_SMD", "LED_0603_1608Metric")
FP_SOT23 = ("Package_TO_SOT_SMD", "SOT-23")
FP_SOT235 = ("Package_TO_SOT_SMD", "SOT-23-5")
FP_PH2 = ("Connector_JST", "JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal")
FP_SH3 = ("Connector_JST", "JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal")
FP_SH4 = ("Connector_JST", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal")
FP_SW = ("Button_Switch_SMD", "SW_Push_1P1T_XKB_TS-1187A")
FP_TP = ("TestPoint", "TestPoint_Pad_D1.0mm")

# Net classes: name -> (track width, clearance) in mm. Nets not listed use Default.
NETCLASSES = {
    "Default": (0.15, 0.10),
    "Power": (0.30, 0.12),
}
POWER_NETS = {"PACK", "VBAT", "V_GPS_SW", "V_GPS", "3V3", "GND"}

# BMD-350 pads in board orientation (antenna at the top edge, pad 1 top-left).
_U1 = {
    4: ("SWCLK", "SWCLK"), 5: ("SWDIO", "SWDIO"), 7: ("P0.21/RESET", "RESET_N"),
    13: ("P0.12", "BUTTON"), 18: ("P0.11", "MCU_RX"), 20: ("P0.08", "MCU_TX"),
    22: ("P0.07", "LED"), 24: ("P0.00", "GPS_ON"), 25: ("VCC", "3V3"),
    27: ("P0.04/AIN2", "VSENSE"),
}
_U1_NAMES = ("GND GND GND SWCLK SWDIO P0.20 P0.21 P0.18 P0.16 P0.17 P0.15 P0.13 "
             "P0.12 P0.14 GND P0.09 P0.10 P0.11 P0.06 P0.08 P0.05 P0.07 P0.01 "
             "P0.00 VCC GND P0.04 P0.02 P0.30 P0.31 P0.29 P0.27 P0.25 P0.26 P0.23 "
             "P0.24 GND GND GND GND P0.22 P0.19 GND P0.03 P0.28 GND GND").split()
U1_PINS = {}
for _n, _name in enumerate(_U1_NAMES, 1):
    if _n in _U1:
        U1_PINS[str(_n)] = _U1[_n]
    else:
        U1_PINS[str(_n)] = (_name, "GND" if _name == "GND" else None)

# ref: dict(value, mpn, mfr, lcsc, fp, pins{pad: (pin name, net)}, at(x, y, rot), side,
#           role, pintypes{pad: KiCad electrical type})
# rot is KiCad footprint orientation in degrees (counter-clockwise on screen).
PARTS = {
    # --- MCU / radio -----------------------------------------------------
    "U1": dict(value="BMD-350-A-R", mpn="BMD-350-A-R", mfr="u-blox", lcsc="C5597756",
               fp=FP_BMD350, at=(3.85, 4.60, 270), pins=U1_PINS,
               role="nRF52832 + BLE module, antenna at top edge"),
    "C6": dict(value="100nF", mpn="CL05B104KO5NNNC", mfr="Samsung", lcsc="C1525", fp=FP_C0402,
               at=(10.70, 10.10, 0), pins={"1": ("1", "3V3"), "2": ("2", "GND")},
               role="U1 VCC local decoupling"),
    # --- Battery input and 3.3 V ------------------------------------------
    "J1": dict(value="BATT JST-PH", mpn="S2B-PH-SM4-TB(LF)(SN)", mfr="JST", lcsc="C295747",
               fp=FP_PH2, at=(12.50, 23.10, 0),
               pins={"1": ("+", "PACK"), "2": ("-", "GND"), "MP": ("MP", "GND")},
               role="Battery: mates directly with Adafruit 1570 JST-PH lead"),
    "Q1": dict(value="AO3401A", mpn="AO3401A", mfr="AOS", lcsc="C15127", fp=FP_SOT23,
               at=(10.20, 16.00, 0), pins={"1": ("G", "GND"), "2": ("S", "VBAT"), "3": ("D", "PACK")},
               role="Reverse-polarity protection (high-side P-FET)"),
    "C1": dict(value="4.7uF", mpn="CL10A475KO8NNNC", mfr="Samsung", lcsc="C19666", fp=FP_C0603,
               at=(13.60, 16.00, 90), pins={"1": ("1", "VBAT"), "2": ("2", "GND")},
               role="LDO input"),
    "U3": dict(value="ME6211C33M5G-N", mpn="ME6211C33M5G-N", mfr="Microne", lcsc="C82942",
               fp=FP_SOT235, at=(10.20, 12.40, 0),
               pins={"1": ("VIN", "VBAT"), "2": ("GND", "GND"), "3": ("EN", "VBAT"),
                     "4": ("NC", None), "5": ("VOUT", "3V3")},
               pintypes={"5": "power_out"}, role="3.3 V LDO, 500 mA"),
    "C2": dict(value="4.7uF", mpn="CL10A475KO8NNNC", mfr="Samsung", lcsc="C19666", fp=FP_C0603,
               at=(13.60, 12.40, 90), pins={"1": ("1", "3V3"), "2": ("2", "GND")},
               role="LDO output"),
    # --- Battery sense -----------------------------------------------------
    "R1": dict(value="100k", mpn="0402WGF1003TCE", mfr="UNI-ROYAL", lcsc="C25741", fp=FP_R0402,
               at=(8.60, 9.00, 0), pins={"1": ("1", "VBAT"), "2": ("2", "VSENSE")},
               role="Battery divider top"),
    "R2": dict(value="100k", mpn="0402WGF1003TCE", mfr="UNI-ROYAL", lcsc="C25741", fp=FP_R0402,
               at=(8.60, 10.10, 0), pins={"1": ("1", "VSENSE"), "2": ("2", "GND")},
               role="Battery divider bottom"),
    "C9": dict(value="100nF", mpn="CL05B104KO5NNNC", mfr="Samsung", lcsc="C1525", fp=FP_C0402,
               at=(10.70, 9.00, 0), pins={"1": ("1", "VSENSE"), "2": ("2", "GND")},
               role="SAADC sample cap for the 50 k source"),
    # --- GPS power switch ----------------------------------------------------
    "Q2": dict(value="AO3401A", mpn="AO3401A", mfr="AOS", lcsc="C15127", fp=FP_SOT23,
               at=(15.40, 2.00, 0), pins={"1": ("G", "GPS_EN_N"), "2": ("S", "VBAT"), "3": ("D", "V_GPS_SW")},
               role="GPS high-side power switch"),
    "R9": dict(value="100k", mpn="0402WGF1003TCE", mfr="UNI-ROYAL", lcsc="C25741", fp=FP_R0402,
               at=(15.40, 4.60, 0), pins={"1": ("1", "VBAT"), "2": ("2", "GPS_EN_N")},
               role="Q2 gate pull-up: GPS off by default"),
    "Q3": dict(value="2N7002", mpn="2N7002", mfr="CJ", lcsc="C8545", fp=FP_SOT23,
               at=(19.60, 2.00, 0), pins={"1": ("G", "GPS_ON"), "2": ("S", "GND"), "3": ("D", "GPS_EN_N")},
               role="Level shift: 3.3 V GPIO drives Q2 gate"),
    "R10": dict(value="100k", mpn="0402WGF1003TCE", mfr="UNI-ROYAL", lcsc="C25741", fp=FP_R0402,
                at=(19.60, 4.60, 0), pins={"1": ("1", "GPS_ON"), "2": ("2", "GND")},
                role="Keeps GPS off while the MCU is in reset"),
    "FB1": dict(value="600R@100MHz", mpn="GZ1005D601CTF", mfr="Sunlord", lcsc="C92621", fp=FP_L0402,
                at=(17.50, 4.60, 0), pins={"1": ("1", "V_GPS_SW"), "2": ("2", "V_GPS")},
                role="GPS supply filter"),
    "C4": dict(value="100nF", mpn="CL05B104KO5NNNC", mfr="Samsung", lcsc="C1525", fp=FP_C0402,
               at=(15.00, 6.60, 0), pins={"1": ("1", "V_GPS"), "2": ("2", "GND")},
               role="GPS supply bypass"),
    "C5": dict(value="4.7uF", mpn="CL10A475KO8NNNC", mfr="Samsung", lcsc="C19666", fp=FP_C0603,
               at=(17.80, 6.60, 0), pins={"1": ("1", "V_GPS"), "2": ("2", "GND")},
               role="GPS supply bulk"),
    # --- GPS connector and serial ----------------------------------------------
    "J3": dict(value="GPS JST-SH4", mpn="SM04B-SRSS-TB(LF)(SN)", mfr="JST", lcsc="C160404",
               fp=FP_SH4, at=(18.90, 12.50, 90),
               pins={"1": ("VCC", "V_GPS"), "2": ("GND", "GND"), "3": ("GPS_TX", "GPS_TX"),
                     "4": ("GPS_RX", "GPS_RX"), "MP": ("MP", "GND")},
               role="Flywoo GM10 Nano V3.1 cable (crimp SH 1.0 to GPS pads)"),
    "U2": dict(value="SN74LVC1G17", mpn="SN74LVC1G17QDBVRQ1", mfr="TI", lcsc="C202202", fp=FP_SOT235,
               at=(9.60, 2.00, 0),
               pins={"1": ("NC", None), "2": ("A", "GPS_TX"), "3": ("GND", "GND"),
                     "4": ("Y", "RX_BUF"), "5": ("VCC", "3V3")},
               pintypes={"2": "input", "3": "power_in", "4": "output", "5": "power_in"},
               role="Schmitt buffer, 5 V tolerant GPS TX input"),
    "C3": dict(value="100nF", mpn="CL05B104KO5NNNC", mfr="Samsung", lcsc="C1525", fp=FP_C0402,
               at=(8.70, 4.60, 0), pins={"1": ("1", "3V3"), "2": ("2", "GND")},
               role="U2 decoupling"),
    "R6": dict(value="100k", mpn="0402WGF1003TCE", mfr="UNI-ROYAL", lcsc="C25741", fp=FP_R0402,
               at=(12.60, 2.00, 90), pins={"1": ("1", "GPS_TX"), "2": ("2", "GND")},
               role="Defines GPS TX when unplugged/off (no back-powering)"),
    "R4": dict(value="470R", mpn="0402WGF4700TCE", mfr="UNI-ROYAL", lcsc="C25117", fp=FP_R0402,
               at=(8.70, 6.60, 0), pins={"1": ("1", "RX_BUF"), "2": ("2", "MCU_RX")},
               role="UART RX series"),
    "R3": dict(value="470R", mpn="0402WGF4700TCE", mfr="UNI-ROYAL", lcsc="C25117", fp=FP_R0402,
               at=(10.80, 6.60, 0), pins={"1": ("1", "MCU_TX"), "2": ("2", "GPS_RX")},
               role="UART TX series, limits current into an unpowered GPS"),
    # --- Programming -------------------------------------------------------------
    "J2": dict(value="SWD JST-SH3", mpn="SM03B-SRSS-TB(LF)(SN)", mfr="JST", lcsc="C160403",
               fp=FP_SH3, at=(3.10, 14.60, 270),
               pins={"1": ("SC", "SWCLK_J"), "2": ("GND", "GND"), "3": ("SD", "SWDIO_J"), "MP": ("MP", "GND")},
               role="Raspberry Pi 3-pin debug connector (SWD)"),
    "R7": dict(value="100R", mpn="0402WGF1000TCE", mfr="UNI-ROYAL", lcsc="C25076", fp=FP_R0402,
               at=(7.40, 12.00, 90), pins={"1": ("1", "SWCLK"), "2": ("2", "SWCLK_J")},
               role="SWCLK series per RPi debug connector spec"),
    "R8": dict(value="100R", mpn="0402WGF1000TCE", mfr="UNI-ROYAL", lcsc="C25076", fp=FP_R0402,
               at=(7.40, 14.00, 90), pins={"1": ("1", "SWDIO"), "2": ("2", "SWDIO_J")},
               role="SWDIO series per RPi debug connector spec"),
    # --- User I/O ----------------------------------------------------------------
    "D1": dict(value="Green", mpn="KT-0603G", mfr="KENTO", lcsc="C12624", fp=FP_LED0603,
               at=(2.00, 10.20, 0), pins={"1": ("K", "GND"), "2": ("A", "LED_A")},
               role="Status LED"),
    "R5": dict(value="1k", mpn="0402WGF1001TCE", mfr="UNI-ROYAL", lcsc="C11702", fp=FP_R0402,
               at=(4.60, 10.20, 0), pins={"1": ("1", "LED"), "2": ("2", "LED_A")},
               role="LED current limit (~1 mA)"),
    "SW1": dict(value="BUTTON", mpn="TS-1187A-B-A-B", mfr="XKB", lcsc="C318884", fp=FP_SW,
                at=(3.30, 23.40, 90), pins={"1": ("1", "BUTTON"), "2": ("2", "GND")},
                role="Start/stop and wake"),
    # --- Test pads (bottom, not assembled) -----------------------------------------
    "TP1": dict(value="VBAT", fp=FP_TP, at=(20.40, 18.60, 0), side="B", pins={"1": ("1", "VBAT")}),
    "TP2": dict(value="3V3", fp=FP_TP, at=(20.40, 21.00, 0), side="B", pins={"1": ("1", "3V3")}),
    "TP3": dict(value="GND", fp=FP_TP, at=(20.40, 23.40, 0), side="B", pins={"1": ("1", "GND")}),
    "TP4": dict(value="RESET_N", fp=FP_TP, at=(20.40, 25.80, 0), side="B", pins={"1": ("1", "RESET_N")}),
    "TP5": dict(value="V_GPS", fp=FP_TP, at=(12.00, 8.40, 0), side="B", pins={"1": ("1", "V_GPS")}),
    "TP6": dict(value="GPS_TX", fp=FP_TP, at=(15.00, 8.40, 0), side="B", pins={"1": ("1", "GPS_TX")}),
}

# Copper keep-out for the BMD-350 antenna, datasheet section 6.1 / Figure 4:
# 5.0 mm across the module between the pad rows, 3.125 mm in from the module
# end, extended out to the board edge. All layers.
ANTENNA_KEEPOUT = [(1.35, 0.0), (6.35, 0.0), (6.35, 3.30), (1.35, 3.30)]

# External items for the bench BOM (not on the PCB).
EXTERNAL = [
    ("GPS", "Flywoo", "GOKU GM10 Nano V3.1", "GPS receiver, 3.3-5 V, 115200 baud default, 10 Hz",
     "https://flywoo.net/products/goku-gm10-nano-v3.1-gps"),
    ("GPS cable", "Generic", "JST-SH 1.0 mm 4-pin pre-crimped lead, 100 mm",
     "Plug end to J3; solder the bare end to the GPS pads (VCC, GND, TX, RX)", ""),
    ("Battery", "Adafruit", "1570", "Protected 1S LiPo 100 mAh, JST-PH lead (plugs into J1)",
     "https://www.adafruit.com/product/1570"),
    ("Charger", "Adafruit", "4410", "Micro-Lipo USB-C charger, leave 500 mA jumper open (100 mA)",
     "https://www.adafruit.com/product/4410"),
    ("Debug probe", "Raspberry Pi", "Debug Probe (SC0889)", "CMSIS-DAP SWD probe; its JST-SH cable plugs into J2",
     "https://www.raspberrypi.com/products/debug-probe/"),
    ("Bench supply", "Generic", "Current-limited 0-5 V supply", "First power-up at 3.8 V / 100 mA into J1", ""),
]
