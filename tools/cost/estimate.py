#!/usr/bin/env python3
"""JLCPCB cost estimate for RC15 B04 on the 2 x 2 break-away panel (99.5 x 99.5 mm).

Prices pulled 2026-12-21: PCB from the live cart.jlcpcb.com/quote calculator (no
upload), PCBA fees from jlcpcb.com/help/article/pcb-assembly-price (updated
2026-10-22), part prices from the LCSC API at the 10-piece break. This is an
estimate: JLC only gives a binding PCBA quote after a Gerber/BOM/CPL upload.
Run:  python3 tools/cost/estimate.py [panels_assembled ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hardware" / "gen"))
import design as D  # noqa: E402

BOARDS_PER_PANEL = D.PANEL["rows"] * D.PANEL["cols"]
SMD_JOINTS, THT_JOINTS = 162, 4          # counted from hardware/RC15.kicad_pcb

PRICE = {  # LCSC C-number -> USD each (10-pc break or nearest)
    "C356849": 7.5766, "C5443880": 19.0401, "C165948": 0.1888, "C424093": 0.6442, "C7519": 0.1630,
    "C8598": 0.0239, "C15127": 0.0795, "C82942": 0.0542, "C295747": 0.2044, "C318884": 0.0198,
    "C12624": 0.0120, "C2286": 0.0077, "C19666": 0.0140, "C1525": 0.0022, "C15195": 0.0036,
    "C25741": 0.0010, "C25744": 0.0010, "C25905": 0.0008, "C11702": 0.0010, "C25117": 0.0010,
}

# Bare PCB, 5 panels (JLC minimum), 4 layers, 1.0 mm, 99.5 x 99.5 mm.
PCB = {
    "single-PCB tier, lead-free HASL": 13.30,
    "single-PCB tier, ENIG": 25.70,
    "billed as panel, ENIG (+$25 eng.)": 49.40,
}

# Standard PCBA (required for two-sided), per order.
STD_FIXED = {
    "Setup, two sides": 51.12,
    "Stencil, two sides": 16.42,
    "Fixtures (2 for 1-29 pcs)": 16.42,
    "Handling fee (minimum)": 14.93,
    "Feeder loading, $1.53 x unique parts": 1.53 * len({p["lcsc"] for p in D.PARTS.values() if p.get("lcsc")}),
    "Hand soldering, per order (USB-C shell legs)": 3.58,
    "Confirm placement": 0.45,
    "Packing": 0.50,
}
PER_BOARD_ASSY = {
    "SMT placement $0.0016/joint": 0.0016 * SMD_JOINTS,
    "THT hand soldering $0.0164/joint": 0.0164 * THT_JOINTS,
    "Minimum assembly charge": 0.48,
}


def xray(boards):  # LGA/castellated modules trigger X-ray: $1.64 (1-10), $0.82 (11-50)
    return sum(1.64 if i < 10 else 0.82 for i in range(boards))


def parts_per_board():
    return sum(PRICE[p["lcsc"]] for p in D.PARTS.values() if p.get("lcsc"))


def scenario(panels):
    boards = panels * BOARDS_PER_PANEL
    parts = parts_per_board() * boards * 1.02          # ~2 % attrition on passives, rounded up
    fixed = sum(STD_FIXED.values())
    assy = sum(PER_BOARD_ASSY.values()) * boards + xray(boards)
    rows = []
    for name, pcb in PCB.items():
        total = pcb + fixed + assy + parts
        rows.append((name, pcb, total, total / boards))
    return boards, fixed, assy, parts, rows


if __name__ == "__main__":
    print(f"Parts per board: ${parts_per_board():.2f}  "
          f"(SAM-M10Q ${PRICE['C5443880']:.2f} + E73 ${PRICE['C356849']:.2f} = "
          f"{(PRICE['C5443880'] + PRICE['C356849']) / parts_per_board():.0%})")
    print(f"Standard PCBA fixed fees per order: ${sum(STD_FIXED.values()):.2f}")
    for k, v in STD_FIXED.items():
        print(f"   {k:<46} ${v:7.2f}")
    for panels in [int(a) for a in sys.argv[1:]] or [1, 2, 5]:
        boards, fixed, assy, parts, rows = scenario(panels)
        print(f"\n{panels} panel(s) assembled = {boards} boards  "
              f"(assembly/X-ray ${assy:.2f}, parts ${parts:.2f}; shipping not included)")
        for name, pcb, total, each in rows:
            print(f"   PCB {name:<36} ${pcb:6.2f}   total ${total:7.2f}   ${each:6.2f}/board")
