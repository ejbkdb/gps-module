# Review of the B02 package

Reviewed 2026-12-21 against the unmodified package in `reference/B02/`.
All files match `SHA256SUMS.txt`.

## Summary

B02 is a careful paper design. The netlist is correct, the module footprint matches the
datasheet and the checks it claims to have run are real. It is **not** a finished product:

- **No connectors.** J1, J2 and J3 are bare solder pads, so every cable is hand-soldered.
- **Only a Blink sketch.** It has never been compiled. GPS capture, flash logging and BLE do not exist.
- **The tool chain is not reproducible.** It assumes KiCad 10 and Arduino are installed on the host and uses a legacy Arduino core.
- **The board is unbuildable as ordered.** At 15 × 15 mm it is below JLCPCB's assembly minimum, so it needs a panel that does not exist.
- **GPS power is marginal by design.** The GPS runs straight off the cell and there is no undervoltage cut-off.

## What is good, and kept in B03

| Area | Finding |
| --- | --- |
| BMD-350 footprint | All 47 pads checked against datasheet Figure 4 (p. 18): 0.4 mm pads; outer rows at −3.875, −2.65, −1.425, then 0.85 mm pitch to 2.825 and 3.90. Inner row and right column at 0.425 mm steps. **Correct.** |
| Netlist | 15 nets, consistent between `Checks/Netlist.csv`, the schematic XML and the PCB. ERC 0, DRC 0, 0 unconnected. |
| Reverse-polarity FET | AO3401A with D = pack, S = VBAT, G = GND is the correct high-side P-FET orientation. |
| LDO | ME6211C33 (500 mA, ~100 mV dropout at 100 mA) is adequate for the nRF52832. |
| GPS RX input | SN74LVC1G17 Schmitt buffer with 5 V-tolerant input protects P0.12 if the GPS drives 5 V logic. |
| Battery sense | 100 k / 100 k divider on AIN2 is fine. It leaks 18 µA, which only matters while the pack is plugged in. |
| Antenna | Module at the board edge with a copper keep-out on all four layers, as datasheet §6.1 asks. |
| Host software | `rc15.c` parsers are correct: UBX checksum, NMEA checksum, knots→cm/s = ×463/9, gap-aware best-5. Host tests pass. |
| BLE protocol | Simple NUS line protocol with CRC-32 is well specified and matched by the web viewer. |
| Honesty | Every unverified claim is flagged as unverified. |

## Problems

### Hardware

1. **No real connectors (blocker for usability).** All three cable interfaces are solder pads. → B03 uses JST-PH 2-pin (battery), JST-SH 4-pin (GPS) and JST-SH 3-pin (SWD).
2. **SWD needs a custom pogo jig.** J2 is a 5-pad custom row on the back that no stock probe cable mates with. → B03 uses the Raspberry Pi 3-pin JST-SH debug connector, which plugs straight into the Debug Probe's supplied cable.
3. **No local decoupling at the module.** U1 VDD (pad 25) relies on C2 at the LDO about 5 mm away and on the In2 plane. → Add 100 nF + 4.7 µF at pad 25.
4. **Antenna keep-out is slightly narrow.** It is 4.85 mm wide against the datasheet's 5.0 mm. The total ground plane is 15 × 15 mm, about 12 % of the reference 38 × 48 mm, so range loss is expected. → Keep-out is 5.0 × 3.0 mm in B03 and the larger board gives more ground.
5. **GPS rail is the raw cell.** V_GPS = VBAT through a ferrite. Below roughly 3.3 V under load the GPS browns out and nothing on the board prevents it. Whether that matters depends on the GPS's actual input range; see `docs/B03-SPEC.md`.
6. **R6 pulls the GPS TX line low.** An idle UART line is high, so with the GPS unplugged the MCU sees a continuous break. That is harmless but noisy. → Pull-up to 3V3 in B03.
7. **Footprints have no courtyards.** DRC passed partly because courtyard checks were disabled. → B03 uses stock KiCad library footprints with courtyards and runs DRC with courtyard checks on.
8. **No user input.** The firmware notes say "add explicit controls", but there is no button. → B03 adds one tactile switch.
9. **Not orderable as-is.** The board is 15 × 15 mm with no panel, fiducials or tooling holes. → B03 is panelised with KiKit in the container.
10. **The generator writes 2021-format KiCad files.** KiCad 10 opens them, but every save rewrites the whole file. → B03 generates native files through the KiCad 10 Python API.

### Firmware

1. **Only Blink, uncompiled.** It targets a legacy community Arduino core (sandeepmistry nRF5, unmaintained since about 2020).
2. **The GPS RX wire is told to stay disconnected.** But the M10 boots in NMEA at 1 Hz, so firmware **must** send UBX-CFG-VALSET to get 10 Hz NAV-PVT, which needs that wire. → B03 connects it and the firmware configures the GPS at boot.
3. **There is only one UART.** The nRF52832 has a single UARTE, and the GPS uses it. → Debug output goes over SEGGER RTT through SWD, which works with pyOCD and the Pi probe.
4. **No flash log, BLE service or run handling.** → Zephyr app scaffold in `firmware/` with NUS and a board definition.
5. **Factory MAC address.** A full erase wipes the public BLE address in UICR CUSTOMER[0..1] (datasheet p. 17). → `tools/` includes a script that saves UICR before the first flash.

### Process

1. **Nothing is in git**, and the packaging relies on a SHA manifest. → Now a git repo, with B02 frozen under `reference/`.
2. **Tools are assumed on the host.** → Everything runs in one pinned container (`make shell`).
3. **J-Link EDU Mini is license-restricted.** It is for non-commercial education only. → Switched to the Raspberry Pi Debug Probe (CMSIS-DAP), which is open and works with pyOCD/OpenOCD.

## Not verifiable on a bench-less desk

These still need a physical prototype, whatever revision: BLE range in the car, GPS fix
quality next to the motor, battery runtime, vibration and strain relief, and factory part
orientation in the JLC preview.
