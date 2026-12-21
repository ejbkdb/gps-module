# RC15 B04 specification

Source of truth: `hardware/gen/design.py`. B03 (BMD-350 + Flywoo GPS on a cable) is kept as git tag `B03`; its files are in `docs/B03-SPEC.md`, `manufacturing/B03/` and `checks/B03/`.

## What changed from B03, and why

| B03 | B04 | Why |
| --- | --- | --- |
| Flywoo GM10 GPS on a cable (J3) | **u-blox SAM-M10Q soldered on the board**, patch antenna on top | The Flywoo is a finished drone GPS board, not a solderable module. The SAM-M10Q is the same M10 GPS with its own antenna as one SMD part, so there's no GPS cable or connector |
| BMD-350 (nRF52832, 2 in stock at JLC) | **Ebyte E73-2G4M08S1C** (nRF52840, 241 in stock) | Stock, plus native USB |
| SWD connector + debug probe for every flash | **USB-C, UF2 drag-and-drop** (Adafruit bootloader) | Easy programming. SWD is reduced to bare pads, used once to load the bootloader |
| External charger, unplug the pack | **On-board 100 mA charger from USB-C** + load sharing | Charge in place. The pack stays removable on J1 |
| All parts on top | **Power section and connectors on the bottom** | Smaller footprint than board + separate GPS |

## Board

| Item | Value |
| --- | --- |
| Size | 41.4 × 20.0 mm, 1.0 mm FR-4, 4 layers (F signals + GND pour, In1 GND, In2 3V3, B signals + GND pour) |
| Height | ~6.3 mm above the board (GPS patch), ~4.5 mm below (JST-PH) |
| Parts | 11 on top, 25 on the bottom, 6 bare test pads. JLC needs **two-sided assembly** |
| Routing | Freerouting: 54 vias, 281 mm on F.Cu, 421 mm on B.Cu, plus 15 GND stitching vias |
| Checks | ERC 0, DRC 0 (courtyard checks on), 0 unconnected, schematic/PCB parity OK (`checks/B04/`) |
| Panel | **2 × 2 in 99.5 × 99.5 mm**, JLC's ≤ 100 mm tier. 5 mm frame with rails, fiducials and tooling holes. The bottom row is rotated 180°, so every tab lands on copper-free board edge (`manufacturing/B04/jlc-panel/`, cost in `docs/COST-B04.md`) |

## Layout (top view)

```
 +-------------------+---------+----------------------+
 |                   | SW1     | E73 nRF52840         |
 |   SAM-M10Q GPS    | LEDs    | (shield)             |
 |   patch faces up  | Q2      |                      |
 |                   |  ( USB-C on bottom edge )      |
 |  (JST-PH under,   |  ( legs pass through )         |
 |   mouth on left)  |         |  ceramic antenna     |
 +-------------------+---------+----------------------+
 Bottom: charger, power path, LDO, ESD, test pads
```

- **GPS:** no top-layer copper under the GPS body, and the In1 ground plane is solid under it. u-blox wants a 40–50 mm ground plane; this board's is 41 × 20, the same order as the Flywoo board's. Mount it with the patch facing the sky.
- **E73:** the antenna end sits at the board edge with copper cleared on all layers. Keep the battery and metal away from that end.
- **Spacing:** the GPS and the BLE antenna are about 20 mm apart. The M10's out-of-band blocking (0 dBm at 1710–3300 MHz) covers 2.4 GHz BLE.

## Connectors (all on the bottom)

| Ref | Part | Pins | Notes |
| --- | --- | --- | --- |
| J2 | USB-C, HRO TYPE-C-31-M-12 (bottom edge) | VBUS, GND, CC1/CC2 to 5.1 k each, D+/D− | USB 2.0 device, sink only. Shell legs are through-hole, so it sits where nothing on top is in the way |
| J1 | JST S2B-PH-SM4-TB (left edge) | 1 = + (PACK), 2 = − | Adafruit 1570 plugs in directly. Q1 blocks a reversed pack |
| TP1–TP3 | Bare pads, 2.54 mm pitch | SWCLK, GND, SWDIO | Pi Debug Probe order. Used once, for the bootloader |
| TP4–TP6 | Bare pads | RST, 3V3, BAT | Recovery and measurement |

## Power

```
USB-C VBUS ─┬─ USBLC6 ESD
            ├─ MCP73831 charger (100 mA, 4.20 V) ─ BAT ─ Q1 (rev. polarity) ─ J1 pack
            ├─ D3 B5819W ──────────┐
            └─ R4 + D2 charge LED  │
BAT ── Q4 AO3401A (off with USB) ──┴─ VSYS ─ ME6211 3.3 V ─┬─ E73 (VDD = VDDH)
                                                           ├─ Q2 (slew-limited) ─ V_GPS ─ SAM-M10Q VCC + V_IO
                                                           └─ SAM-M10Q V_BCKP (hot starts)
```

- **Charging.** 100 mA (R8 = 10 k), suitable for the 100 mAh pack. The red LED is on while charging.
- **Load sharing.** With USB in, the board runs from USB through D3 and Q4 disconnects the pack from the load, so the charger can terminate. Without USB, Q4 connects the pack.
- **GPS power.** VCC and V_IO switch together through Q2. R7 and C5 give about a 100 µs gate ramp, which meets the u-blox V_IO ramp limit of 83 µs to 115 ms. The rail is off by default (R6) and the MCU turns it on. While it's off, firmware suspends the UART so no pin drives the unpowered GPS.
- **Current, estimated:**
  - SAM-M10Q: about 12 mA tracking at default settings; u-blox doesn't publish a 10 Hz figure.
  - nRF52840: about 1–3 mA with BLE and UART.
  - 100 mAh pack: roughly 5–7 h. **Measure this.**

## MCU pin map (E73-2G4M08S1C / nRF52840)

| E73 pad | Port | Net | Use |
| --- | --- | --- | --- |
| 2 | P1.10 | LED → R5 → D1 | Status LED. This is also the bootloader's LED2 |
| 38 | P1.02 | BUTTON (SW1 to GND) | App start/stop. **Held at reset or plug-in → UF2 bootloader** |
| 33 | P0.13 | MCU_RX ← GPS TXD | UARTE0 RX |
| 35 | P0.24 | MCU_TX → R3 → GPS RXD | UARTE0 TX |
| 32 | P0.20 | GPS_EN_N → R7 → Q2 gate | Low = GPS on |
| 15 | P0.05 / AIN3 | VSENSE = BAT / 2 | Battery voltage |
| 27 / 29 / 31 | VBUS / D− / D+ | USB | Native USB, CDC console + UF2 |
| 37 / 39 / 26 | SWDIO / SWDCLK / P0.18 | TP3 / TP1 / TP4 | Bootloader load, reset |
| 19 / 23 | VDD / VDDH | 3V3 | Normal-voltage mode; DCCH (25) open |

LED and button use the Adafruit Feather nRF52840 pins. That's why the released `feather_nrf52840_express` bootloader runs unmodified: UF2 drive `FTHR840BOOT`, family `0xADA52840`, app at 0x26000.

## Flash layout (1 MiB)

| Range | Use |
| --- | --- |
| 0x00000–0x25FFF | SoftDevice S140 6.1.1 (from the bootloader hex; Zephyr doesn't use it) |
| 0x26000–0xB5FFF (576 KiB) | Application. The logger uses 196 KiB |
| 0xB6000–0xEBFFF (216 KiB) | Run log: 54 pages × 2040 samples ≈ 3 h at 10 Hz |
| 0xEC000–0xF3FFF | Storage (settings, bonds) |
| 0xF4000–0xFFFFF | UF2 bootloader |

## GPS configuration (firmware, every power-up, RAM only)

The SAM-M10Q powers up at 9600 baud, NMEA, with four constellations enabled; that combination tops out at 4 Hz. The firmware sends UBX-CFG-VALSET to:
1. set UART1 to 115200;
2. enable GPS + Galileo and disable BeiDou, GLONASS and QZSS;
3. set CFG-RATE-MEAS to 100 ms;
4. enable UBX-NAV-PVT and turn NMEA off.

u-blox's "high-performance" mode, a permanent OTP write, is **not** used.

## Sourcing (JLC, checked 2026-12-21)

| Part | LCSC | JLC stock | Price | Note |
| --- | --- | --- | --- | --- |
| E73-2G4M08S1C | C356849 | 241 | ~$7.75 | Ships blank: load the bootloader once over SWD |
| SAM-M10Q-00B | C5443880 | 117 | ~$19.51 | Most expensive part |
| HRO TYPE-C-31-M-12 | C165948 | ~205 k | $0.19 | |
| MCP73831T-2ACI/OT | C424093 | ~16 k | $0.77 | TP4054 (C668215, $0.04) is a pin-compatible fallback |
| USBLC6-2SC6 | C7519 | ~38 k | $0.16 | |
| B5819W | C8598 | Basic | $0.02 | |
| R/C/AO3401A/TS-1187A/LEDs | | Basic or large stock | | 10 nF C15195 has low LCSC stock (3.8 k) |

## Needs hardware to confirm

1. **JLC preview, both sides.** Check rotation and polarity of SOT-23 parts, the LEDs, D3, USB-C and J1. The E73 should have its antenna at the bottom-right edge, and the SAM-M10Q pin 1 should be top-left.
2. **GPS reception** on a 41 × 20 mm ground plane in the car, and 10 Hz output once configured.
3. **BLE range** with the E73 at the board edge.
4. **Charge current, load sharing and LED behaviour.** Check that the pack never feeds VBUS.
5. **The E73's DC/DC regulator.** Firmware leaves the nRF52840 on its internal LDO because Ebyte doesn't document the inductor. Enabling DC/DC would save about 1 mA once confirmed.
