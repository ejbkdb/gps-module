#!/usr/bin/env python3
"""JLCPCB cost estimate for RC15 B05: one-sided Standard PCBA, one board per 71 x 71 mm panel.

JLC places the SAM-M10Q and E73 only with Standard PCBA (Economic lists them at qty 0),
and Standard needs >= 70 x 70 mm, so each board sits alone in a 71 x 71 mm frame and the
order is N panels = N boards (minimum 2).

Prices pulled 2026-12-21: PCB from the live cart.jlcpcb.com/quote calculator (no
upload), PCBA fees from jlcpcb.com/help/article/pcb-assembly-price (updated
2026-10-22), part prices and Basic/Extended class from JLC's component API
(cart.jlcpcb.com/shoppingCart/smtGood/getComponentDetail). Shipping and duty are
what the B04 cart showed for this shipment size (DHL, US). This is an estimate:
JLC only gives a binding PCBA quote after a Gerber/BOM/CPL upload.
Run:  python3 tools/cost/estimate.py [boards_assembled ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hardware" / "gen"))
import design as D  # noqa: E402

JOINTS = 242                                  # pads on JLC-placed parts, counted from hardware/RC15.kicad_pcb

PRICE = {  # LCSC C-number -> (USD each at the 1-piece break, JLC library class)
    "C356849": (7.7438, "ext"), "C5443880": (19.3293, "ext"), "C165948": (0.1860, "ext"),
    "C424093": (0.7586, "ext"), "C7519": (0.1614, "ext"), "C82942": (0.0538, "ext"), "C12624": (0.0118, "ext"),
    "C8598": (0.0235, "basic"), "C15127": (0.0788, "basic"), "C318884": (0.0196, "basic"),
    "C2286": (0.0076, "basic"), "C19666": (0.0139, "basic"), "C1525": (0.0022, "basic"),
    "C15195": (0.0036, "basic"), "C25741": (0.0009, "basic"), "C25744": (0.0009, "basic"),
    "C25905": (0.0008, "basic"), "C11702": (0.0010, "basic"), "C25117": (0.0010, "basic"),
}

ASSEMBLED = {r: p for r, p in D.PARTS.items() if p.get("lcsc") and p.get("jlc") is not False}
EXTENDED = sorted({p["lcsc"] for p in ASSEMBLED.values() if PRICE[p["lcsc"]][1] == "ext"})

# Bare PCB, 5 panels (JLC minimum), 4 layers, 1.0 mm, <= 102 mm tier, plus the $25
# engineering fee JLC charges when it classifies the upload as a customer panel.
PCB = {"lead-free HASL": 13.30 + 25.0, "ENIG (approx.)": 25.70 + 25.0}

UNIQUE = len({p["lcsc"] for p in ASSEMBLED.values()})
STD_FIXED = {  # one side: half of the two-sided setup and stencil quoted for B04
    "Setup (one side)": 25.56,
    "Stencil (one side)": 8.21,
    "Fixtures (2 for 1-29 pcs)": 16.42,
    "Handling fee (minimum)": 14.93,
    f"Feeder loading, $1.53 x {UNIQUE} unique parts": 1.53 * UNIQUE,
    "Confirm placement + packing": 0.95,
}
SHIPPING = 25.68                              # DHL, as quoted in the B04 cart
DUTY = 90.00 / 271.03                         # B04 cart: $90 customs on $271.03 of goods


def xray(boards):  # LGA / castellated modules trigger X-ray: $1.64 (1-10), $0.82 (11-50)
    return sum(1.64 if i < 10 else 0.82 for i in range(boards))


def parts_per_board():
    return sum(PRICE[p["lcsc"]][0] for p in ASSEMBLED.values())


def scenario(boards, pcb):
    parts = parts_per_board() * boards + 0.50   # + passive attrition (JLC buys a few spares)
    assy = (0.0016 * JOINTS + 0.48) * boards + xray(boards)   # placement + minimum assembly charge
    goods = pcb + sum(STD_FIXED.values()) + assy + parts
    duty = goods * DUTY
    return goods, duty, goods + SHIPPING + duty


if __name__ == "__main__":
    print(f"Parts per board: ${parts_per_board():.2f}  (SAM-M10Q + E73 = "
          f"{(PRICE['C5443880'][0] + PRICE['C356849'][0]) / parts_per_board():.0%}); "
          f"{len(ASSEMBLED)} parts placed by JLC, J1 hand-soldered")
    print(f"Standard PCBA fixed fees per order (one side): ${sum(STD_FIXED.values()):.2f}")
    for k, v in STD_FIXED.items():
        print(f"   {k:<40} ${v:6.2f}")
    print(f"Shipping ${SHIPPING:.2f}; duty {DUTY:.0%} of goods (both from the B04 cart)\n")
    print(f"{'boards':>6}  {'PCB':<16} {'goods':>8} {'duty':>7} {'landed':>8} {'per board':>10}")
    for boards in [int(a) for a in sys.argv[1:]] or [2, 3, 4, 5]:
        for name, pcb in PCB.items():
            goods, duty, landed = scenario(boards, pcb)
            print(f"{boards:>6}  {name:<16} ${goods:7.2f} ${duty:6.2f} ${landed:7.2f} ${landed / boards:9.2f}")
