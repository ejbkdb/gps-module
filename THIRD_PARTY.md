# Third-party material

Everything in this repository is licensed under [`LICENSE`](LICENSE) (MITNC-1.0), **except** the files below, which belong to their authors and keep their own licenses. MITNC-1.0 does not apply to them.

| Path | What | Copyright | License |
| --- | --- | --- | --- |
| `tools/bootloader/feather_nrf52840_express_bootloader-0.11.0_s140_6.1.1.hex` | Adafruit nRF52 bootloader 0.11.0 (Feather nRF52840 Express) | Adafruit Industries | MIT: [`tools/bootloader/LICENSE-Adafruit_nRF52_Bootloader`](tools/bootloader/LICENSE-Adafruit_nRF52_Bootloader) |
| (same file) | Nordic S140 SoftDevice 6.1.1, bundled in the hex above | Nordic Semiconductor ASA | Nordic 5-clause: [`tools/bootloader/LICENSE-Nordic-S140-6.1.1.txt`](tools/bootloader/LICENSE-Nordic-S140-6.1.1.txt) |
| `hardware/RC15.pretty/*.kicad_mod`, except `E73-2G4M08S1C.kicad_mod` | Footprints copied (some with edits) from the KiCad stock footprint library by `hardware/gen/build.py` | KiCad library contributors | CC-BY-SA 4.0 with the KiCad library exception: <https://www.kicad.org/libraries/license/> |

Upstream sources:

- Adafruit nRF52 bootloader: <https://github.com/adafruit/Adafruit_nRF52_Bootloader> (tag `0.11.0`)
- KiCad footprints: <https://gitlab.com/kicad/libraries/kicad-footprints>
