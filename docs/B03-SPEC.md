# RC15 B03 specification

Source of truth: `hardware/gen/design.py`. Everything below is generated from it or checked against it.

## Board

| Item | Value |
| --- | --- |
| Size | 22.0 × 28.0 mm, 0.5 mm corner radius, 1.0 mm FR-4 |
| Stack-up | 4 layers: F.Cu signals + GND pour, In1 GND plane, In2 3V3 plane, B.Cu signals + GND pour |
| Rules | 0.10 mm clearance (0.12 mm on Power nets), 0.15 mm signal and 0.30 mm power tracks, 0.45 / 0.20 mm vias, 0.25 mm copper to edge |
| Routing | Freerouting 2.6.0: 49 vias, 192 mm on F.Cu, 114 mm on B.Cu |
| Checks | ERC 0, DRC 0 with courtyard checks on, 0 unconnected, schematic/PCB parity OK (`checks/B03/`) |
| Antenna | BMD-350 at the top-left edge. Copper keep-out of 5.0 × 3.3 mm on all layers (datasheet §6.1 / Fig. 4) |
| Assembly | All 29 parts on the top side. Six test pads on the bottom are left bare |
| Panel | 3 × 2, 84 × 72 mm with a 5 mm frame. Mouse-bites on the side edges only, 3 tooling holes, 3 fiducials (`manufacturing/B03/jlc-panel/`) |

## Connectors

| Ref | Part | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Mates with |
| --- | --- | --- | --- | --- | --- | --- |
| J1 | JST S2B-PH-SM4-TB (bottom edge) | **+** PACK | **−** GND | | | Adafruit 1570 JST-PH lead, plugs straight in |
| J2 | JST SM03B-SRSS-TB (left edge) | SWCLK | GND | SWDIO | | Raspberry Pi Debug Probe "D" cable; RPi 3-pin debug standard |
| J3 | JST SM04B-SRSS-TB (right edge) | V_GPS (VBAT, switched) | GND | GPS TX → board | board → GPS RX | 4-pin JST-SH 1.0 mm lead soldered to the Flywoo pads |

Silkscreen marks `+` and `−` at J1. Check polarity with a meter the first time you use a pack. If a pack is wired backwards, Q1 blocks it, so nothing is damaged, but the board will not power up.

## Power

```
J1 PACK ─ Q1 AO3401A (reverse-polarity) ─ VBAT ─┬─ U3 ME6211 3.3 V ─ 3V3 ─ U1, U2
                                                ├─ R1/R2 ÷2 + C9 ─ AIN2 (VSENSE)
                                                └─ Q2 AO3401A ← Q3 2N7002 ← P0.00 (GPS_ON)
                                                     └─ FB1 600 Ω ─ V_GPS ─ J3.1
```

- **Input:** a protected 1S LiPo, 3.0–4.2 V. Never connect 5 V USB or the RC drive battery to J1.
- **Charging:** off-board. Unplug the pack and charge it on the Adafruit 4410 at 100 mA, with the 500 mA jumper open.
- **Off switch:** none. Unplug J1 to turn the board off.
- **GPS rail:** VBAT through Q2, which the MCU switches. The GPS is rated 3.3–5 V. Firmware stops the run and turns the GPS off when VBAT stays below 3.45 V for 15 s, and turns it back on above 3.70 V. Both thresholds are provisional; calibrate on the bench.
- **Back-powering:** with the GPS off, firmware suspends the UART so the MCU's TX pin floats, and R6 holds GPS_TX low.
- **Current, estimated:** nRF52832 advertising is under 1 mA, the LED about 1 mA, and the GPS is unknown. Flywoo publishes no figure; M10-class modules are typically 10–30 mA. On a 100 mAh pack, expect roughly 3–8 h. **Measure this.**

## MCU pin map (U1 BMD-350 / nRF52832)

| Pad | Port | Net | Use |
| --- | --- | --- | --- |
| 4 / 5 | SWCLK / SWDIO | via R7/R8 100 Ω to J2 | Programming, RTT log |
| 7 | P0.21 | RESET_N → TP4 | Pin reset (`gpio-as-nreset`) |
| 13 | P0.12 | BUTTON (SW1 to GND, internal pull-up) | Start/stop; hold 5 s to erase |
| 18 | P0.11 | MCU_RX ← R4 ← U2 ← GPS TX | UARTE0 RX, 115200 8N1 |
| 20 | P0.08 | MCU_TX → R3 → GPS RX | UARTE0 TX (GPS configuration) |
| 22 | P0.07 | LED → R5 1 k → D1 | Status LED, active high |
| 24 | P0.00 | GPS_ON → Q3 | High = GPS powered |
| 27 | P0.04 / AIN2 | VSENSE = VBAT / 2 | Battery voltage |
| 25 | VCC | 3V3 | Module has 4.7 µF inside; C6 100 nF at the pad |

The pins avoid P0.22–P0.31 (low drive only), the NFC pins P0.09/P0.10 and the crystal pins P0.00/P0.01. P0.00 is used as a GPIO because there is no 32 kHz crystal. The firmware uses the calibrated internal RC (`k32src = "rc"`).

## Flash layout (nRF52832, 512 KiB, no bootloader)

| Partition | Range | Use |
| --- | --- | --- |
| code | 0x00000–0x5FFFF (384 KiB) | Firmware; the logger uses 172 KiB |
| runlog | 0x60000–0x7DFFF (120 KiB) | 30 pages × 2040 samples = 61,200 slots ≈ 102 min at 10 Hz |
| storage | 0x7E000–0x7FFFF (8 KiB) | Reserved for settings and bonding |

## Parts and sourcing

Full list: `docs/BOM-B03.csv`. JLC files: `manufacturing/B03/jlc-single/` and `jlc-panel/`. JLC stock was checked on 2026-12-21:

| Part | LCSC | JLC class | Stock | Note |
| --- | --- | --- | --- | --- |
| BMD-350-A-R | C5597756 | Extended | **2** | **Sourcing blocker.** Use JLC global sourcing, consign parts, or change module |
| SN74LVC1G17QDBVRQ1 | C202202 | Extended | ~10 k | Automotive grade of the same TI die. Replaces C7836, which has 0 in stock |
| KT-0603G green LED | C12624 | Extended | ~355 k | Replaces Everlight C72043, which has 0. Check polarity in the preview |
| GZ1005D601CTF | C92621 | Extended | ~41 k | 600 Ω / 250 mA. B02's BLM15PE600 was only 60 Ω |
| JST S2B-PH-SM4-TB | C295747 | Extended | 1,000 | Low stock but fine for prototypes |
| JST SM04B / SM03B-SRSS-TB | C160404 / C160403 | Extended | 64 k / 31 k | |
| All R, C, AO3401A, 2N7002, TS-1187A | | Basic | Large | |

## Known limits and things only hardware can confirm

1. **Rotation in JLC's preview.** The CPL uses KiCad orientation with no offsets. Check every SOT-23, the JST parts, D1 and U1 (antenna up, pad 1 top-left) in the assembly preview before paying.
2. **BLE range.** The ground plane is 22 × 28 mm against the 38 × 48 mm reference, so expect some range loss. Test it in the car.
3. **GPS protocol.** Firmware sends UBX-CFG-VALSET (10 Hz NAV-PVT, NMEA off) and falls back to RMC. Confirm with `make rtt` (`ok=` and `bad=` counters in STATUS).
4. **No BLE pairing.** Anyone in range can read speed logs and start or stop a run. Erase is button-only.
5. **Battery thresholds and the ADC divider are uncalibrated.**
