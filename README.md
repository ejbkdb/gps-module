# RC15: GPS speed logger for an RC car

A single 41.4 × 20 mm board. A u-blox SAM-M10Q GPS (patch antenna on top) measures ground speed at 10 Hz. An nRF52840 module (Ebyte E73) logs it to flash and serves runs to a phone over Bluetooth. USB-C programs it by drag-and-drop and charges the removable 1S pack.

**Revision B04.** The hardware is fully routed and passes ERC/DRC, and both firmware images build. Nothing has been fabricated or powered yet; see "Status". B03 (BMD-350 + Flywoo GPS on a cable) is git tag `B03`.

![B04](manufacturing/B04/RC15-B04-iso.png)

## Everything runs in one container

You need Docker and `make` on the host. Nothing else is installed there.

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
| `make image` | Builds `rc15-tools:b03` once: KiCad 10.0.8, Freerouting 2.6.0, KiKit 1.8.1, Zephyr 4.5.0 + SDK 1.0.1, pyOCD 0.46.1, OpenOCD, Node. Works offline after that |
| `make hw` | `design.py` → schematic → placed two-sided PCB → autoroute → GND stitching → ERC/DRC with parity → Gerbers, JLC BOM/CPL, assembly PDF, renders, 3 × 2 panel |
| `make hw-finish` | Checks and fab outputs only, after you hand-edit the board in KiCad |
| `make fw` | Builds `zephyr.uf2` for the logger and the blinky test (`rc15/nrf52840`) |
| `make flash` / `make flash-blinky` | Hold SW1 while plugging in USB-C, then copy the UF2 to the `FTHR840BOOT` drive |
| `make console` | Firmware log over USB serial |
| `make bootloader` | **Once per board:** load the UF2 bootloader over SWD pads TP1–TP3 with a Raspberry Pi Debug Probe |
| `make kicad` | KiCad GUI (X11) |
| `make help` | Lists every target |

## Layout

| Path | Contents |
| --- | --- |
| `hardware/gen/design.py` | **Edit this:** parts, LCSC numbers, pin→net map, placement (both sides), keep-outs, panel tabs |
| `hardware/gen/build.py` | Pipeline: footprints (including generated E73 and SAM-M10Q), schematic, PCB, routing, checks, fab, panel, assembly drawing |
| `hardware/gen/models.py` | 3D bodies for parts KiCad ships no model for |
| `hardware/RC15.*` | Generated KiCad 10 project with a self-contained library (`RC15.pretty`, `RC15.3dshapes`) |
| `manufacturing/B04/` | Schematic PDF, assembly drawing PDF, renders, Gerbers, `jlc-single/` and `jlc-panel/` (gerbers.zip + bom.csv + pos.csv, both sides) |
| `checks/B04/` | ERC/DRC reports and layer SVGs |
| `firmware/boards/rc15/` | Zephyr board `rc15/nrf52840`: UF2 layout, USB console, pins |
| `firmware/app/` | Logger: SAM-M10Q setup + UBX NAV-PVT, flash run log, BLE NUS download, battery cut-off |
| `firmware/blinky/` | Bring-up test |
| `software/` | C parsers + tests, phone viewer / Web Bluetooth reader |
| `tools/bootloader/` | Adafruit nRF52 bootloader 0.11.0 (Feather nRF52840), checksummed |
| `docs/B04-SPEC.md` | What changed and why, power, pin map, flash map, sourcing, open items |
| `docs/BRINGUP.md` | Power, bootloader once, USB programming, charging, record, download |
| `docs/REVIEW-B02.md` | Review of the original package |
| `reference/B02/` | The original B02 package, untouched |

## Status

| Area | State |
| --- | --- |
| Schematic / PCB | Done. ERC 0, DRC 0 (courtyards on), 0 unconnected, parity OK |
| Fab files | Done: single board and 3 × 2 panel. **Two-sided assembly** |
| Firmware | Logger and blinky build with 0 warnings (196 KiB flash, 50 KiB RAM). **Not yet run on hardware** |
| Host tests | Pass |
| Sourcing | E73: 241 at JLC. SAM-M10Q: 117 at JLC (~$19.51, the most expensive part) |
| Physical | Not fabricated. GPS reception, BLE range, charging and JLC orientation still need a real board |
