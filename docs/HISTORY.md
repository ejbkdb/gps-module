# Design history

| Rev | What | Where |
| --- | --- | --- |
| B02 | Supplied starting package, 15 × 15 mm. Built around a u-blox BMD-350 (nRF52832). All cables soldered to pads: battery, an external Flywoo GM10 GPS board, and a custom SWD row. Firmware was a Blink sketch only | Tag `B03` contains it under `reference/B02/`, with a review in `docs/REVIEW-B02.md` |
| B03 | Same architecture, generated pipeline. Adds JST connectors (battery, GPS, SWD), a GPS power switch, a button and a container toolchain | Tag `B03` |
| B04 | Rethought from first principles. SAM-M10Q GPS on the board (no GPS cable), E73 nRF52840 with USB-C UF2 programming and on-board charging, SWD reduced to pads, connectors on the bottom, 2 × 2 JLC panel | `main` (this tree) |

Why B04 changed the architecture is in `docs/B04-SPEC.md`, under "What changed from B03, and why".

```bash
git show B03:docs/REVIEW-B02.md
```
