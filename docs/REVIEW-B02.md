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
- **Parts are out of stock.** Two BOM parts are out of stock at JLC, and the BMD-350 module is down to 2.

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
5. **GPS rail is the raw cell, with no switch.** V_GPS = VBAT through a ferrite. The GPS is rated 3.3–5 V, but the pack's protection cuts out at 3.0 V, and nothing on the board can turn the GPS off. → B03 adds a Q2/Q3 high-side switch, and the firmware cuts the GPS at 3.45 V.
6. **R6 pulls the GPS TX line low.** This is correct. With the GPS unplugged or switched off, a pull-down cannot back-power it; the firmware ignores the resulting break condition. → Kept in B03.
7. **Footprints have no courtyards.** DRC passed partly because courtyard checks were disabled. → B03 uses stock KiCad library footprints with courtyards and runs DRC with courtyard checks on.
8. **No user input.** The firmware notes say "add explicit controls", but there is no button. → B03 adds one tactile switch.
9. **Not orderable as-is.** The board is 15 × 15 mm with no panel, fiducials or tooling holes. → B03 is panelised with KiKit in the container.
10. **The generator writes 2021-format KiCad files.** KiCad 10 opens them, but every save rewrites the whole file. → The B03 PCB is written natively by the KiCad 10 Python API. The schematic is generated in KiCad 8 format, which KiCad 10 opens and upgrades on save.
11. **The ferrite is 60 Ω, not 600 Ω.** BLM15PE600 is 60 Ω at 100 MHz, as B02's BOM itself says. → B03 uses a 600 Ω part (C92621).
12. **Two BOM parts are out of stock at JLC, and U1 nearly is.** SN74LVC1G17DBVR (C7836) and the Everlight LED (C72043) have 0. BMD-350 (C5597756) has **2**. → B03 swaps U2 and D1; U1 is still a sourcing risk (see `docs/B03-SPEC.md`).

### Firmware

1. **Only Blink, uncompiled.** It targets a legacy community Arduino core (sandeepmistry nRF5, unmaintained since about 2020).
2. **The GPS RX wire is told to stay disconnected.** Flywoo documents 115200 baud and 10 Hz but not the output protocol. Getting NAV-PVT therefore needs a UBX-CFG-VALSET sent over that wire. M10 I/O is 3.3 V, and R3 limits current. → B03 connects it and the firmware configures the GPS at power-up, falling back to RMC.
3. **There is only one UART.** The nRF52832 has a single UARTE, and the GPS uses it. → Debug output goes over SEGGER RTT through SWD, which works with pyOCD and the Pi probe.
4. **No flash log, BLE service or run handling.** → Zephyr app scaffold in `firmware/` with NUS and a board definition.
5. **Factory MAC address.** A full erase wipes the public BLE address in UICR CUSTOMER[0..1] (datasheet p. 17). → `make backup` saves flash + UICR before the first flash; `make restore-mac` writes the MAC back.

### Process

1. **Nothing is in git**, and the packaging relies on a SHA manifest. → Now a git repo, with B02 frozen under `reference/`.
2. **Tools are assumed on the host.** → Everything runs in one pinned container (`make shell`).
3. **J-Link EDU Mini is license-restricted.** It is for non-commercial education only. → Switched to the Raspberry Pi Debug Probe (CMSIS-DAP), which is open and works with pyOCD/OpenOCD.

## Not verifiable on a bench-less desk

These still need a physical prototype, whatever revision: BLE range in the car, GPS fix
quality next to the motor, battery runtime, vibration and strain relief, and factory part
orientation in the JLC preview.
