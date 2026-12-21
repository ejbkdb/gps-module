# RC15 • Flywoo speed logger | B02

**Open START-HERE.pdf first.** It has both board views, cable directions, the J-Link contact order and a pre-order checklist. For a first hands-on activity, open Software/Phone/index.html in a browser, switch units and save the simulated run.

B02 reconstructs the Flywoo concept for engineering review. The earlier archive was unavailable for direct comparison. Keep this revision together and avoid mixing in older manufacturing files. No order has been submitted. This package covers the electronics and software starting point only.

## What is built into the design

- U1 is a u-blox BMD-350-A-R containing the programmable Nordic nRF52832, embedded flash and Bluetooth Low Energy radio. The board is 15 × 15 mm.
- J3 accepts the cable from a separate Flywoo GOKU GM10 Nano V3.1 GPS with integrated patch antenna. It needs solder connections at both ends. Budget additional space for the 12 × 16 mm GPS, battery, cables and strain relief.
- J1 takes a pigtail for interchangeable protected Adafruit 1570 batteries. Disconnect the battery to turn off power. Charging uses the separate Adafruit 4410 at its default 100 mA setting. The controller has no USB port, charger or hard power switch.
- J2 exposes the SWD programming signals. Program through a probe. The phone is intended for run downloads.
- The proposed logger saves speed only. The firmware must handle data capture, flash writes and BLE before this can record a real run.

## File map

| Path | Use |
| --- | --- |
| START-HERE.pdf | Illustrated wiring, programming and review guide |
| Schematic.pdf | A3 electrical schematic with connected net labels |
| Hardware/RC15.kicad_pro | KiCad project with local footprint and symbol libraries. Keep the Hardware folder intact |
| Parts/RC15-BOM.csv | Master bill of materials, including GPS, removable items, cable, charger and shared tools |
| Manufacturing/REVIEW.md | Factory settings, placement checks, limits and pilot acceptance |
| Manufacturing/ | Placement map, single-board plot ZIP and top assembly CSV pair |
| Software/README.md | Arduino setup, firmware tasks, supported phone workflow and transfer specification |
| Software/Phone/index.html | Standalone demo, CSV viewer and prototype Web Bluetooth reader |
| Software/Blink/ | First-power Arduino sketch, uncompiled and untested on target |
| Software/rc15.c and rc15.h | Portable frame parsing, peak calculation and CSV functions |
| Checks/ | KiCad reports, pin and net maps, export consistency checks and host tests |
| Source/ | Parametric layout generator, design geometry, export and cross-check scripts |
| SHA256SUMS.txt | File integrity manifest relative to this directory |

## Working with the design

Open the KiCad project in KiCad 10. Use a copy before editing. Direct KiCad changes and generator changes are separate workflows. Running sh Source/export.sh from the package root replaces the CAD, generated libraries, tables, schematic PDF and manufacturing files with generator output. It needs Python 3, a POSIX shell, mktemp and kicad-cli 10. Run python3 Source/check.py afterward. The illustrated guide and documentation are static. Recheck them after any revision.

The supplied project passed the checks in Checks/ with the listed rule set. Several checks are ignored by KiCad defaults, including missing courtyards. No physical unit, antenna range, battery runtime, mobile browser, Arduino upload or end-to-end radio transfer was verified. Do a prototype review before paying for assembly.

## Primary references

- [Flywoo GM10 Nano V3.1 specifications and pad photos](https://flywoo.net/products/goku-gm10-nano-v3.1-gps)
- [BMD-350 data sheet, especially pins, Figure 4 and RF guidance](https://content.u-blox.com/sites/default/files/BMD-350_DataSheet_UBX-19033354.pdf)
- [Adafruit 1570 battery and charge limit](https://www.adafruit.com/product/1570) and [4410 USB-C charger settings](https://www.adafruit.com/product/4410)
- [JST-PH battery extension](https://www.adafruit.com/product/1131)
- [SEGGER debug pin numbering](https://kb.segger.com/9-pin_JTAG/SWD_connector)
- [SN74LVC1G17 input buffer](https://www.ti.com/product/SN74LVC1G17)
- Further part, protocol and assembly references appear alongside the relevant instructions.
