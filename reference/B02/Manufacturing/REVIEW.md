# Manufacturing review • B02

**Hold for review.** These three matching files describe one controller. No panel, order or supplier approval is included.

| File | Role |
| --- | --- |
| RC15-B02-Gerbers-REVIEW.zip | Four copper layers, outline, both masks and legends, top paste and metric Excellon drill |
| JLC-Top-BOM.csv | 12 line items, 17 top-side placements |
| JLC-Top-CPL.csv | Top centers in mm from the lower left, positive X right and Y up |

Keep the full project archive private. Supply only the factory set after the review. Parts/RC15-BOM.csv is the shopping and bench list. Exclude GPS, pack, wire harness, charger, J-Link and the three pad groups from machine assembly.

## Proposed quote settings

- 15.00 × 15.00 mm single board, four-layer FR-4, nominal 1.0 mm thick, 1 oz outside and 0.5 oz inside subject to supplier stack. Green solder mask, white legend, ENIG and tented vias both sides.
- F.Cu signals and components, In1.Cu ground, In2.Cu 3.3 V, B.Cu signals and hand contacts. Inner files are positive copper pours. Confirm voids under the antenna on every layer. The 29 plated through vias use 0.20 mm finished drills. Minimum designed trace width is 0.12 mm and the configured minimum gap is 0.10 mm.
- [JLCPCB lists C5597756](https://jlcpcb.com/partdetail/UBLOX-BMD_350_AR/C5597756) for Standard assembly with X-ray inspection. The published [Standard size table](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) starts at 70 × 70 mm. Request factory panelization and confirmation of part sourcing before placing the order. If the portal rejects the small unit, ask for a supplier-engineered panel and a matching assembly preview.
- A 5 × 5 array would span 75 × 75 mm before gaps, tabs or rails. This illustrates size only. Confirm the actual quantity, fiducials, breakaway method, rail allowance, depot stock, X-ray cost and panel price. Avoid tabs close to U1, the antenna edge and wire pads. Use one consistent panelization method so placements are repeated exactly once.

## Check the preview

Use Placement.pdf, page 1 of START-HERE.pdf and Checks/Pin-map.csv. All physical coordinates in that table use the view from the top, including rear pads. The PDF rear view is mirrored left to right.

| Ref | Proposed rotation | Required result in top view |
| --- | --- | --- |
| U1 | 270° | Long axis vertical. Antenna at top edge. Pin 1 at X 1.025 / Y 14.400 mm |
| U2, U3, Q1 | 0° | Pin 1 lower left on all three |
| D1 | 0° | Cathode on left at X 5.75 / Y 3.45 mm |
| C1, C2, C4, C5, R2 | 270° | Vertical, nonpolar |
| Other passives | 0° | Horizontal |

The custom footprints already contain the oriented geometry. Raw KiCad position exports may give zero angles. Use the included CPL as the starting point. JLCPCB library zero angles may differ. Adjust rotations in the preview to achieve the required physical orientation. Confirm the BMD-350 pad array and stencil against the [manufacturer drawing on page 18](https://content.u-blox.com/sites/default/files/BMD-350_DataSheet_UBX-19033354.pdf). Inspect the 0.4 mm module lands, paste, unfilled via proximity and component-to-edge clearances under magnification. No automatic courtyard clearance guarantee is provided. Check the actual stock and manufacturer suffixes, especially U1, U3 and D1. Do not accept automatic pinout substitutions.

## Electrical limits and pilot acceptance

1. With both external cables disconnected, inspect the joints and verify resistance to ground. Check the module X-ray result. Follow page 3 of the guide for current-limited power and SWD.
2. Power path is J1 → Q1 → VBAT. U3 regulates the MCU and receive buffer. FB1 feeds GPS from VBAT. The GPS rail is unregulated. Check both rails during acquisition, logging and BLE transfers over the pack discharge range. Stop when the GPS approaches its 3.3 V minimum. The pack's protection cutoff is below the GPS minimum. There is no automatic board-level disconnect.
3. Measure peak load against the actual pack's discharge specification before using it. Record current at idle, during cold start and during a download. Measure runtime to GPS dropout with a bench supply first. The 3.5 V warning is a provisional margin to be verified.
4. Verify serial signal levels and valid fixes under open sky. Check zero speed at rest and compare at steady speed against an independent reference. Repeat when motor and steering are active. Reject spurious fixes and record gaps.
5. The reduced ground plane compromises antenna performance compared with the recommended layout. Test repeatable BLE transfer in the final mounting position. Keep the GPS and cell clear of U1. Confirm vibration resistance, strain relief and insulation.
6. After integrating firmware, test an interrupted write, a pack swap, a corrupt packet and recovery. Verify that exported rows and peak speed match the flash log. Keep dated results with the prototype revision.
