# RC15: GPS speed logger for an RC car

A 22 × 28 mm logger built on a u-blox BMD-350 (nRF52832 + BLE) with a Flywoo GOKU GM10 Nano V3.1 GPS. It records ground speed at 10 Hz to flash and you download runs to a phone over Bluetooth.

**Revision B03.** The hardware is fully routed and passes ERC/DRC. The firmware builds. Nothing has been fabricated or powered yet; see "Status" below.

![B03](manufacturing/B03/RC15-B03-iso.png)

## Everything runs in one container

You need Docker and `make` on the host. Nothing else is installed there: no KiCad, Zephyr or toolchains.

```bash
make image
```

```bash
make hw
```

```bash
make fw
```

```bash
make test
```

| Command | What it does |
| --- | --- |
| `make image` | Builds `rc15-tools:b03` once: KiCad 10.0.8, Freerouting 2.6.0, KiKit 1.8.1, Zephyr 4.5.0 + SDK 1.0.1 (arm-zephyr-eabi gcc 14.3), pyOCD 0.46.1, OpenOCD 0.12, Node 20. Works offline after that |
| `make hw` | `design.py` → schematic → placed PCB → Freerouting autoroute → zone fill → ERC/DRC with parity → Gerbers, JLC BOM/CPL → 3 × 2 panel |
| `make hw-finish` | Checks and fab outputs only. Use this after you hand-edit the board in KiCad |
| `make fw` | Builds the logger firmware and the blinky bring-up test |
| `make flash`, `make rtt`, `make backup` | Program and debug over SWD with a Raspberry Pi Debug Probe |
| `make kicad` | Opens the project in the KiCad GUI (X11) |
| `make help` | Lists every target |

## Layout

| Path | Contents |
| --- | --- |
| `hardware/gen/design.py` | **Edit this:** parts, LCSC numbers, pin→net map, placement, board size |
| `hardware/gen/build.py` | The pipeline that produces everything under `hardware/`, `checks/` and `manufacturing/` |
| `hardware/RC15.kicad_*` | Generated KiCad 10 project with a self-contained footprint library (`RC15.pretty`) and 3D bodies (`RC15.3dshapes`, from `gen/models.py`) for the parts KiCad ships no model for |
| `manufacturing/B03/` | Schematic PDF, **assembly drawing PDF** (top view with refs, parts table, bottom view), 3D renders (top/bottom/iso/panel), Gerbers, `jlc-single/` and `jlc-panel/` (gerbers.zip + bom.csv + pos.csv) |
| `checks/B03/` | ERC/DRC reports and per-layer SVGs |
| `firmware/boards/rc15/` | Zephyr board definition (`rc15/nrf52832`) |
| `firmware/app/` | Logger: GPS (UBX NAV-PVT / NMEA RMC), flash run log, BLE NUS download, battery cut-off |
| `firmware/blinky/` | First power-up test |
| `software/` | Portable C parsers + tests, and the phone viewer / Web Bluetooth reader |
| `docs/B03-SPEC.md` | Electrical spec: connectors, power, pin map, flash layout, sourcing |
| `docs/BRINGUP.md` | Step by step: power, program, GPS, battery, record, download |
| `docs/REVIEW-B02.md` | Review of the previous package: what was kept and what was fixed |
| `reference/B02/` | The original B02 package, untouched |

## Two workflows: pick one per change

1. **Generator (default).** Edit `design.py`, then run `make hw`. This regenerates and re-routes the board from scratch, so any hand edits in KiCad are lost.
2. **Hand edits.** Open the board with `make kicad`, edit it, then run `make hw-finish`. From then on, stop running `make hw`, or port your changes back into `design.py`.

## Status

| Area | State |
| --- | --- |
| Schematic / PCB | Done. ERC 0, DRC 0 (courtyards on), 0 unconnected, parity OK |
| Fab files | Done. Single board and 3 × 2 panel |
| Firmware | Compiles with 0 warnings: 172 KiB flash, 42 KiB RAM. **Not yet run on hardware** |
| Host tests | Pass (C parsers, viewer logic) |
| Sourcing | **BMD-350 has only 2 in stock at JLC.** See `docs/B03-SPEC.md` |
| Physical | Not fabricated. BLE range, GPS current, battery life and JLC part rotations still need a real board |
