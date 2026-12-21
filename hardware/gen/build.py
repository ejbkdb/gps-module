#!/usr/bin/env python3
"""RC15 hardware build: design.py -> KiCad schematic + PCB -> autoroute -> checks -> fab.

Run inside the rc15-tools container (`make hw`). Stages can be run alone:
    python3 hardware/gen/build.py [lib|sch|pcb|route|finish|assembly|panel|all]
`pcb` places parts and pours planes but leaves routing to `route`, which
uses Freerouting. Once you start hand-editing the routed board in KiCad,
stop running `pcb`/`route` (they overwrite it) and run only `finish`.
"""
import json
import math
import re
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
HW = HERE.parent
sys.path.insert(0, str(HERE))
import design as D  # noqa: E402
import models  # noqa: E402

NAME = "RC15"
PRETTY = HW / f"{NAME}.pretty"
SCH = HW / f"{NAME}.kicad_sch"
PCB = HW / f"{NAME}.kicad_pcb"
PRO = HW / f"{NAME}.kicad_pro"
SYM = HW / f"{NAME}.kicad_sym"
SHAPES = HW / f"{NAME}.3dshapes"
OUT = HW.parent / "manufacturing" / D.REV
STOCK = Path(os.environ.get("KICAD10_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
ORG = (100.0, 100.0)  # board top-left corner on the KiCad page


def uid(s):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"rc15{D.REV}:{s}"))


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") if abs(v) > 1e-9 else "0"


def nets():
    out = set()
    for p in D.PARTS.values():
        out |= {n for _, n in p["pins"].values() if n}
    return sorted(out)


def fpname(ref):
    return D.PARTS[ref]["fp"][1]


# --------------------------------------------------------------------------
# Footprint library
# --------------------------------------------------------------------------
def bmd350_pads():
    """BMD-350 land pattern, datasheet UBX-19033354 Figure 4, top view, module
    frame: x along the 8.65 mm length (antenna end at -x), y across, y down."""
    pos = {}
    xs = [-3.875, -2.65, -1.425, -.575, .275, 1.125, 1.975, 2.825, 3.90]
    for j, x in enumerate(xs):
        pos[[1, 2, 3, 5, 7, 9, 11, 13, 15][j]] = (x, 2.775)
        pos[[39, 38, 37, 35, 33, 31, 29, 27, 26][j]] = (x, -2.775)
    for j, x in enumerate([-1, -.15, .70, 1.55, 2.4, 3.25]):
        pos[4 + 2 * j] = (x, 2.125)
        pos[[36, 34, 32, 30, 28, 25][j]] = (x, -2.125)
    for i in range(16, 25):
        pos[i] = (3.9 if i % 2 == 0 else 3.25, (20 - i) * .425)
    for i, x, y in [(40, -1, 1.275), (41, .7, 1.275), (42, 2.4, 1.275), (43, 2.4, 0),
                    (44, 2.4, -1.275), (45, .7, -1.275), (46, -1, -1.275), (47, -1, 0)]:
        pos[i] = (x, y)
    assert sorted(pos) == list(range(1, 48))
    return pos


def build_lib():
    PRETTY.mkdir(exist_ok=True)
    for old in PRETTY.glob("*.kicad_mod"):
        old.unlink()
    L, W = 8.65 / 2, 6.4 / 2
    t = [f'(footprint "BMD-350" (version 20241229) (generator "rc15-build")',
         '  (layer "F.Cu")',
         '  (descr "u-blox BMD-350 nRF52832 module, land pattern per UBX-19033354 R30 Fig. 4. Antenna end at -X.")',
         '  (property "Reference" "REF**" (at 0 -4.2 0) (layer "F.SilkS") (hide yes) (effects (font (size 0.6 0.6) (thickness 0.1))))',
         '  (property "Value" "BMD-350-A-R" (at 0 4.2 0) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))',
         '  (attr smd)',
         f'  (fp_rect (start {-L} {-W}) (end {L} {W}) (stroke (width 0.1) (type default)) (fill no) (layer "F.Fab"))',
         f'  (fp_rect (start {-L - .25} {-W - .25}) (end {L + .25} {W + .25}) (stroke (width 0.05) (type default)) (fill no) (layer "F.CrtYd"))',
         f'  (fp_line (start {-L + 3.125} {-W}) (end {-L + 3.125} {W}) (stroke (width 0.1) (type dash)) (layer "F.Fab"))',
         f'  (fp_text user "ANT" (at {-L + 1.5} 0 90) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))',
         '  (fp_text user "${REFERENCE}" (at 1.5 0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
         # silk: right-end bracket only (antenna end and pad rows stay clear) + pin-1 dot
         f'  (fp_line (start {L - 1.2} {-W - .15}) (end {L + .15} {-W - .15}) (stroke (width 0.12) (type default)) (layer "F.SilkS"))',
         f'  (fp_line (start {L + .15} {-W - .15}) (end {L + .15} {W + .15}) (stroke (width 0.12) (type default)) (layer "F.SilkS"))',
         f'  (fp_line (start {L + .15} {W + .15}) (end {L - 1.2} {W + .15}) (stroke (width 0.12) (type default)) (layer "F.SilkS"))',
         f'  (fp_circle (center {-L - .35} {W + .35}) (end {-L - .25} {W + .35}) (stroke (width 0.2) (type default)) (fill yes) (layer "F.SilkS"))']
    for n, (x, y) in sorted(bmd350_pads().items()):
        t.append(f'  (pad "{n}" smd rect (at {f(x)} {f(y)}) (size 0.4 0.4) (layers "F.Cu" "F.Paste" "F.Mask"))')
    t.append('  (model "${KIPRJMOD}/RC15.3dshapes/BMD-350.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    t.append(')')
    (PRETTY / "BMD-350.kicad_mod").write_text("\n".join(t) + "\n")
    made = models.write_models(SHAPES)
    for p in D.PARTS.values():
        lib, name = p["fp"]
        if lib != "RC15":
            text = (STOCK / f"{lib}.pretty" / f"{name}.kicad_mod").read_text()
            if name in made:  # KiCad references a STEP it does not ship: use ours
                text = re.sub(r'\(model "[^"]*"', f'(model "${{KIPRJMOD}}/{NAME}.3dshapes/{name}.wrl"', text, count=1)
            (PRETTY / f"{name}.kicad_mod").write_text(text)
    (HW / "fp-lib-table").write_text(
        f'(fp_lib_table (version 7)\n  (lib (name "{NAME}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.pretty")(options "")(descr "RC15 project footprints"))\n)\n')
    (HW / "sym-lib-table").write_text(
        f'(sym_lib_table (version 7)\n  (lib (name "{NAME}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.kicad_sym")(options "")(descr "RC15 project symbols"))\n)\n')
    print(f"lib: {len(list(PRETTY.glob('*.kicad_mod')))} footprints in {PRETTY.name}")


# --------------------------------------------------------------------------
# Schematic (one A3 sheet, box symbols, nets by local labels)
# --------------------------------------------------------------------------
GROUPS = [  # (title, x, y, refs stacked top to bottom)
    ("1  Radio + MCU", 30, 45, ["U1"]),
    ("", 30, 160, ["C6"]),
    ("2  Battery in + 3.3 V", 115, 45, ["J1", "Q1", "C1", "U3", "C2"]),
    ("3  Battery sense", 115, 205, ["R1", "R2", "C9"]),
    ("4  GPS power switch", 200, 45, ["Q2", "R9", "Q3", "R10", "FB1", "C4", "C5"]),
    ("5  GPS connector + UART", 285, 45, ["J3", "U2", "C3", "R6", "R4", "R3"]),
    ("6  Programming (SWD)", 285, 190, ["J2", "R7", "R8"]),
    ("7  Status + button", 200, 215, ["D1", "R5", "SW1"]),
    ("8  Test pads (bottom)", 365, 45, ["TP1", "TP2", "TP3", "TP4", "TP5", "TP6"]),
]
G = 2.54


def snap(v):
    return round(v / G) * G


def sym_geometry(ref):
    p = D.PARTS[ref]
    pads = list(p["pins"])
    if ref.startswith("TP"):
        left, right = [], pads
    elif len(pads) == 2 or ref == "U1" or len(pads) > 2:
        half = (len(pads) + 1) // 2
        left, right = pads[:half], pads[half:]
    w = 7 * G if ref == "U1" else 3 * G
    rows = max(len(left), len(right), 1)
    h = (rows - 1) * G / 2 + G
    pins = {}
    for i, pad in enumerate(left):
        pins[pad] = (-(w + G), (rows - 1) * G / 2 - i * G, 0)
    for i, pad in enumerate(right):
        pins[pad] = (w + G, (rows - 1) * G / 2 - i * G, 180)
    return w, h, pins


def pin_type(ref, pad, name):
    p = D.PARTS[ref]
    if pad in p.get("pintypes", {}):
        return p["pintypes"][pad]
    if ref == "U1":
        return "power_in" if name in ("GND", "VCC") else "bidirectional"
    if ref == "J1" and pad in ("1", "2"):
        return "power_out"   # the pack drives PACK and is the ground reference
    return "passive"


def build_sch():
    libsyms, body, insts = [], [], []

    def text(x, y, s, size=1.8):
        body.append(f'  (text "{s}" (exclude_from_sim no) (at {f(x)} {f(y)} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid "{uid("t" + s + str(x) + str(y))}"))')

    text(30, 22, f"RC15 / FLYWOO GPS SPEED LOGGER  |  {D.REV}  |  {D.BOARD_W:g} x {D.BOARD_H:g} mm  |  4-layer", 3)
    text(30, 30, "Generated from hardware/gen/design.py - edit there, then run `make hw`.", 1.6)
    for title, gx, gy, refs in GROUPS:
        if title:
            text(gx, gy - 6, title, 2.2)
        y = gy
        for ref in refs:
            p = D.PARTS[ref]
            w, h, pins = sym_geometry(ref)
            cx, cy = snap(gx + 25), snap(y + h + 6)
            lib_id = f"{NAME}:{ref}"
            s = [f'  (symbol "{lib_id}" (pin_names (offset 0.5)) (exclude_from_sim no) (in_bom {"no" if ref.startswith("TP") else "yes"}) (on_board yes)',
                 f'   (property "Reference" "{ref.rstrip("0123456789")}" (at 0 {f(h + 2.6)} 0) (effects (font (size 1.27 1.27))))',
                 f'   (property "Value" "{p["value"]}" (at 0 {f(-h - 2.6)} 0) (effects (font (size 1.27 1.27))))',
                 f'   (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
                 f'   (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
                 f'   (symbol "{ref}_0_1" (rectangle (start {f(-w)} {f(h)}) (end {f(w)} {f(-h)}) (stroke (width 0.254) (type default)) (fill (type background))))',
                 f'   (symbol "{ref}_1_1"']
            for pad, (px, py, ang) in pins.items():
                name, _ = p["pins"][pad]
                s.append(f'    (pin {pin_type(ref, pad, name)} line (at {f(px)} {f(py)} {ang}) (length {G}) (name "{name}" (effects (font (size 1.0 1.0)))) (number "{pad}" (effects (font (size 1.0 1.0)))))')
            s.append('   ))')
            libsyms.append("\n".join(s))
            fp = f"{NAME}:{fpname(ref)}"
            inst = [f'  (symbol (lib_id "{lib_id}") (at {f(cx)} {f(cy)} 0) (unit 1) (exclude_from_sim no) (in_bom {"no" if ref.startswith("TP") else "yes"}) (on_board yes) (dnp no) (uuid "{uid(ref)}")',
                    f'   (property "Reference" "{ref}" (at {f(cx)} {f(cy - h - 2.6)} 0) (effects (font (size 1.27 1.27))))',
                    f'   (property "Value" "{p["value"]}" (at {f(cx)} {f(cy + h + 2.6)} 0) (effects (font (size 1.27 1.27))))',
                    f'   (property "Footprint" "{fp}" (at {f(cx)} {f(cy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))',
                    f'   (property "Datasheet" "" (at {f(cx)} {f(cy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))']
            for k, key in enumerate(("mpn", "lcsc")):
                if p.get(key):
                    inst.append(f'   (property "{key.upper()}" "{p[key]}" (at {f(cx)} {f(cy)} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
            for pad in pins:
                inst.append(f'   (pin "{pad}" (uuid "{uid(ref + "pin" + pad)}"))')
            inst.append(f'   (instances (project "{NAME}" (path "/{uid("sch")}" (reference "{ref}") (unit 1))))')
            inst.append('  )')
            insts.append("\n".join(inst))
            for pad, (px, py, ang) in pins.items():
                _, net = p["pins"][pad]
                ex, ey = cx + px, cy - py
                if net:
                    dx = -G if ang == 0 else G
                    body.append(f'  (wire (pts (xy {f(ex)} {f(ey)}) (xy {f(ex + dx)} {f(ey)})) (stroke (width 0) (type default)) (uuid "{uid("w" + ref + pad)}"))')
                    body.append(f'  (label "{net}" (at {f(ex + dx)} {f(ey)} {180 if ang == 0 else 0}) (effects (font (size 1.1 1.1)) (justify {"right" if ang == 0 else "left"} bottom)) (uuid "{uid("l" + ref + pad)}"))')
                else:
                    body.append(f'  (no_connect (at {f(ex)} {f(ey)}) (uuid "{uid("nc" + ref + pad)}"))')
            y = cy + h + 8
    sch = [f'(kicad_sch (version 20231120) (generator "rc15-build") (generator_version "10.0")',
           f'  (uuid "{uid("sch")}")',
           '  (paper "A3")',
           f'  (title_block (title "RC15 Flywoo GPS speed logger") (rev "{D.REV}") (comment 1 "Generated by hardware/gen/build.py"))',
           '  (lib_symbols'] + libsyms + ['  )'] + body + insts + [
           '  (sheet_instances (path "/" (page "1")))', ')']
    SCH.write_text("\n".join(sch) + "\n")
    lib = ['(kicad_symbol_lib (version 20231120) (generator "rc15-build")']
    for s in libsyms:
        lib.append(s.replace(f'(symbol "{NAME}:', '(symbol "', 1))
    SYM.write_text("\n".join(lib) + "\n)\n")
    print(f"sch: {len(D.PARTS)} symbols, {len(nets())} nets")


# --------------------------------------------------------------------------
# Project file (design rules + net classes)
# --------------------------------------------------------------------------
def build_pro():
    classes = [{"name": n, "track_width": w, "clearance": c, "via_diameter": 0.45, "via_drill": 0.2,
                "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.15,
                "diff_pair_gap": 0.15, "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12,
                "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                "priority": 0 if n == "Power" else 2147483647}
               for n, (w, c) in D.NETCLASSES.items()]
    pro = {
        "meta": {"filename": f"{NAME}.kicad_pro", "version": 3},
        "board": {"design_settings": {
            "defaults": {"board_outline_line_width": 0.05, "copper_line_width": 0.2, "silk_line_width": 0.12,
                         "silk_text_size_h": 0.8, "silk_text_size_v": 0.8, "silk_text_thickness": 0.12},
            "rules": {"min_clearance": 0.1, "min_copper_edge_clearance": 0.25, "min_hole_clearance": 0.2,
                      "min_hole_to_hole": 0.25, "min_track_width": 0.1, "min_via_annular_width": 0.1,
                      "min_via_diameter": 0.4, "min_through_hole_diameter": 0.2, "min_silk_clearance": 0.0,
                      "min_text_height": 0.6, "min_text_thickness": 0.1, "min_microvia_diameter": 0.2,
                      "min_microvia_drill": 0.1, "solder_mask_to_copper_clearance": 0.0},
            "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "ignore",
                                "silk_edge_clearance": "ignore", "text_height": "warning",
                                "lib_footprint_mismatch": "ignore", "lib_footprint_issues": "ignore",
                                "footprint_filters_mismatch": "ignore", "footprint_symbol_mismatch": "warning"},
            "track_widths": [0.0, 0.15, 0.2, 0.3, 0.5], "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.45, "drill": 0.2}]}},
        "net_settings": {"classes": classes, "meta": {"version": 4},
                         "netclass_patterns": [{"netclass": "Power", "pattern": "/" + n} for n in sorted(D.POWER_NETS)]},
        "erc": {"rule_severities": {"lib_symbol_issues": "ignore", "lib_symbol_mismatch": "ignore",
                                    "footprint_link_issues": "ignore", "single_global_label": "ignore"}},
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "sheets": [[uid("sch"), "Root"]],
    }
    PRO.write_text(json.dumps(pro, indent=2) + "\n")


# --------------------------------------------------------------------------
# PCB: placement, nets, outline, planes, keep-outs (no tracks)
# --------------------------------------------------------------------------
def mm(x, y):
    import pcbnew
    return pcbnew.VECTOR2I(pcbnew.FromMM(ORG[0] + x), pcbnew.FromMM(ORG[1] + y))


def poly_zone(board, layer_or_set, pts, net=None, rule=False, priority=0, name=""):
    import pcbnew
    z = pcbnew.ZONE(board)
    if isinstance(layer_or_set, pcbnew.LSET):
        z.SetLayerSet(layer_or_set)
    else:
        z.SetLayer(layer_or_set)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        p = mm(x, y)
        ol.Append(p.x, p.y)
    if rule:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowFootprints(False)
        z.SetZoneName(name)
    else:
        z.SetNet(net)
        z.SetAssignedPriority(priority)
        z.SetLocalClearance(pcbnew.FromMM(0.2))
        z.SetMinThickness(pcbnew.FromMM(0.15))
        z.SetThermalReliefGap(pcbnew.FromMM(0.25))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
    return z


def build_pcb():
    import pcbnew
    for p in (PCB, HW / f"{NAME}.kicad_prl"):
        if p.exists():
            p.unlink()
    build_pro()
    board = pcbnew.NewBoard(str(PCB))
    board.SetCopperLayerCount(4)
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(pcbnew.FromMM(1.0))
    netinfo = {}

    def net(n):
        if n not in netinfo:
            netinfo[n] = pcbnew.NETINFO_ITEM(board, n)
            board.Add(netinfo[n])
        return netinfo[n]
    for ref, p in D.PARTS.items():
        fp = pcbnew.FootprintLoad(str(PRETTY), fpname(ref))
        assert fp, ref
        board.Add(fp)
        fp.SetFPID(pcbnew.LIB_ID(NAME, fpname(ref)))
        fp.SetReference(ref)
        fp.SetValue(p["value"])
        fp.SetPath(pcbnew.KIID_PATH(f"/{uid(ref)}"))
        x, y, rot = p["at"]
        fp.SetPosition(mm(x, y))
        fp.SetOrientationDegrees(rot)
        if p.get("side") == "B":
            try:
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
            except (AttributeError, TypeError):
                fp.Flip(fp.GetPosition(), False)
        if ref.startswith("TP"):
            fp.SetAttributes(pcbnew.FP_SMD | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num not in p["pins"] and num != "":
                raise SystemExit(f"{ref}: footprint pad {num} missing from design.py")
            if not num:
                continue
            pin, n = p["pins"][num]
            # Schematic local labels on the root sheet become "/NET"; unused
            # pins get KiCad's own "unconnected-(REF-PIN-PadN)" net name.
            pad.SetNet(net(f"/{n}" if n else f"unconnected-({ref}-{pin}-Pad{num})"))
        for key in ("mpn", "lcsc"):
            if p.get(key):
                fld = pcbnew.PCB_FIELD(fp, fp.GetNextFieldOrdinal() if hasattr(fp, "GetNextFieldOrdinal") else len(fp.GetFields()), key.upper())
                fld.SetText(p[key])
                fld.SetVisible(False)
                fld.SetLayer(pcbnew.F_Fab)
                fp.Add(fld)
    # Board outline with 0.5 mm corner radius
    W, H, r = D.BOARD_W, D.BOARD_H, 0.5
    edges = [((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r))]
    for a, b in edges:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.05))
        board.Add(s)
    for cx, cy, a0 in [(r, r, 180), (W - r, r, 270), (W - r, H - r, 0), (r, H - r, 90)]:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetCenter(mm(cx, cy))
        s.SetStart(mm(cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0))))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.05))
        board.Add(s)
    full = [(0, 0), (W, 0), (W, H), (0, H)]
    poly_zone(board, pcbnew.In1_Cu, full, net("/GND"))
    poly_zone(board, pcbnew.In2_Cu, full, net("/3V3"))
    cu = pcbnew.LSET()
    for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        cu.AddLayer(l)
    poly_zone(board, cu, D.ANTENNA_KEEPOUT, rule=True, name="ANTENNA")
    # Silkscreen labels
    def silk(x, y, s, size=0.8, layer=pcbnew.F_SilkS, mirror=False):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetPosition(mm(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
        t.SetTextThickness(pcbnew.FromMM(0.12))
        t.SetMirrored(mirror)
        board.Add(t)
    silk(10.9, 18.0, "+", 0.9)
    silk(14.1, 18.0, "-", 0.9)
    silk(18.9, 17.4, "GPS", 0.7)
    silk(3.1, 18.7, "SWD", 0.7)
    silk(10.0, 14.5, f"RC15 {D.REV}", 0.8, pcbnew.B_SilkS, True)
    for ref in ("TP1", "TP2", "TP3", "TP4", "TP5", "TP6"):
        x, y, _ = D.PARTS[ref]["at"]
        dy = 0 if x > 15 else (1.4 if ref == "TP5" else -1.4)
        label = f'{ref} {D.PARTS[ref]["value"].replace("RESET_N", "RST")}'
        silk(x - 3.2 if x > 15 else x, y + dy, label, 0.6, pcbnew.B_SilkS, True)
    board.Save(str(PCB))
    print(f"pcb: {len(D.PARTS)} footprints placed on {W:g} x {H:g} mm, 4 layers")


# --------------------------------------------------------------------------
# Autoroute with Freerouting via Specctra DSN/SES
# --------------------------------------------------------------------------
def build_route(passes=40):
    import pcbnew
    board = pcbnew.LoadBoard(str(PCB))
    dsn, ses = HW / f"{NAME}.dsn", HW / f"{NAME}.ses"
    assert pcbnew.ExportSpecctraDSN(board, str(dsn)), "DSN export failed"
    cmd = ["freerouting", "-de", str(dsn), "-do", str(ses), "-mp", str(passes), "-mt", "1"]
    print("route:", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=HW)
    board = pcbnew.LoadBoard(str(PCB))
    assert pcbnew.ImportSpecctraSES(board, str(ses)), "SES import failed"
    # Outer-layer ground pours are added only after routing so the router has
    # to give every GND pad a real via to the In1 plane.
    gnd = board.FindNet("/GND")
    full = [(0, 0), (D.BOARD_W, 0), (D.BOARD_W, D.BOARD_H), (0, D.BOARD_H)]
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        poly_zone(board, layer, full, gnd)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(PCB))
    print(f"route: {len(board.GetTracks())} track/via items")


# --------------------------------------------------------------------------
# Checks + fabrication outputs
# --------------------------------------------------------------------------
def cli(*a):
    print("$ kicad-cli", " ".join(a))
    return subprocess.run(["kicad-cli", *a], cwd=HW).returncode


def build_finish():
    import pcbnew
    board = pcbnew.LoadBoard(str(PCB))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(PCB))
    OUT.mkdir(parents=True, exist_ok=True)
    chk = HW.parent / "checks" / D.REV
    chk.mkdir(parents=True, exist_ok=True)
    erc = cli("sch", "erc", "--severity-error", "--severity-warning", "--exit-code-violations",
              "-o", str(chk / "ERC.txt"), SCH.name)
    drc = cli("pcb", "drc", "--schematic-parity", "--severity-error", "--severity-warning",
              "--exit-code-violations", "-o", str(chk / "DRC.txt"), PCB.name)
    cli("sch", "export", "pdf", "-o", str(OUT / f"{NAME}-{D.REV}-schematic.pdf"), SCH.name)
    gdir = OUT / "gerbers"
    shutil.rmtree(gdir, ignore_errors=True)
    gdir.mkdir()
    cli("pcb", "export", "gerbers", "--no-protel-ext", "-l",
        "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask", "-o", str(gdir) + "/", PCB.name)
    cli("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
        "--generate-map", "--map-format", "gerberx2", "-o", str(gdir) + "/", PCB.name)
    zp = OUT / f"{NAME}-{D.REV}-gerbers.zip"
    if zp.exists():
        zp.unlink()
    shutil.make_archive(str(zp)[:-4], "zip", gdir)
    for side in ("top", "bottom"):
        cli("pcb", "render", "--side", side, "--quality", "high", "-w", "1400", "-h", "1400",
            "--zoom", "1.05", "-o", str(OUT / f"{NAME}-{D.REV}-{side}.png"), PCB.name)
    cli("pcb", "render", "--perspective", "--rotate", "-40,0,20", "--quality", "high", "-w", "1600", "-h", "1150",
        "-o", str(OUT / f"{NAME}-{D.REV}-iso.png"), PCB.name)
    cli("pcb", "export", "svg", "--mode-multi", "--fit-page-to-board", "--exclude-drawing-sheet",
        "-l", "F.Cu,In1.Cu,In2.Cu,B.Cu,Edge.Cuts", "-o", str(chk / "layers") + "/", PCB.name)
    write_bom()
    kikit_fab(PCB, OUT / "jlc-single")
    build_assembly()
    print(f"finish: ERC exit {erc}, DRC exit {drc}. Outputs in {OUT.relative_to(HW.parent)}")
    return erc or drc


def build_assembly():
    """Assembly drawing PDF: p1 top view large (fab outlines, pads, readable refs),
    p2 parts table, p3 bottom view mirrored. Drawn on scratch copies of the board."""
    import pcbnew
    work = HW.parent / "build" / "assembly"
    work.mkdir(parents=True, exist_ok=True)
    key = lambda r: (r.rstrip("0123456789"), int("".join(c for c in r if c.isdigit())))

    def scratch():
        board = pcbnew.LoadBoard(str(PCB))
        for fp in board.GetFootprints():  # stock fab refs are 0.25 mm on 0402: enlarge
            cy = fp.GetCourtyard(pcbnew.B_CrtYd if fp.GetLayer() == pcbnew.B_Cu else pcbnew.F_CrtYd).BBox()
            size = max(0.4, min(1.2, 0.4 * pcbnew.ToMM(min(cy.GetWidth(), cy.GetHeight()))))
            for it in fp.GraphicalItems():
                if isinstance(it, pcbnew.PCB_TEXT) and it.GetText() == "${REFERENCE}" and fp.GetReference().startswith("TP"):
                    it.SetLayer(pcbnew.Dwgs_User)  # not plotted: the silk label already says "TPn NET"
                elif isinstance(it, pcbnew.PCB_TEXT) and it.GetText() == "${REFERENCE}":
                    it.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
                    it.SetTextThickness(pcbnew.FromMM(size * 0.16))
        return board

    def text(board, x, y, s, size, layer, mirror=False, bold=False):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetPosition(mm(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
        t.SetTextThickness(pcbnew.FromMM(size * (0.2 if bold else 0.12)))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)  # mirrored + left = reads left-to-right in the mirrored plot
        t.SetMirrored(mirror)
        board.Add(t)

    # page 1 + 3: board views with titles
    b1 = scratch()
    text(b1, 0, -2.4, f"RC15 {D.REV} - TOP (component side)", 0.9, pcbnew.Cmts_User, bold=True)
    text(b1, 0, -1.1, "Antenna keep-out top-left. Pin-1 / cathode marks on outlines.", 0.45, pcbnew.Cmts_User)
    text(b1, D.BOARD_W, -2.4, f"RC15 {D.REV} - BOTTOM (seen from below)", 0.9, pcbnew.B_Fab, mirror=True, bold=True)
    text(b1, D.BOARD_W, -1.1, "Bare test pads only - nothing assembled on this side.", 0.45, pcbnew.B_Fab, mirror=True)
    v1 = work / f"{NAME}-views.kicad_pcb"
    b1.Save(str(v1))
    # page 2: parts table beside a small board view
    b2 = scratch()
    top = sorted((r for r in D.PARTS if not r.startswith("TP")), key=key)
    x0 = D.BOARD_W + 3
    text(b2, 0, -2.4, f"RC15 {D.REV} - parts ({len(top)} placed, top side)", 0.9, pcbnew.Cmts_User, bold=True)
    for dx, head in [(0, "Ref"), (3.2, "Value"), (11.5, "MPN"), (27.5, "LCSC"), (33.2, "Function")]:
        text(b2, x0 + dx, 0.4, head, 0.65, pcbnew.Cmts_User, bold=True)
    for i, r in enumerate(top):
        p = D.PARTS[r]
        for dx, s in [(0, r), (3.2, p["value"]), (11.5, p["mpn"]), (27.5, p["lcsc"]), (33.2, p.get("role", "")[:48])]:
            text(b2, x0 + dx, 1.6 + i * 0.95, s, 0.55, pcbnew.Cmts_User)
    v2 = work / f"{NAME}-table.kicad_pcb"
    b2.Save(str(v2))
    common = ["--mode-single", "--sketch-pads-on-fab-layers", "--exclude-value", "--black-and-white",
              "--scale", "0"]
    pages = []
    for name, src, layers, extra in [("1-top", v1, "F.Fab,Edge.Cuts,Cmts.User", []),
                                     ("2-table", v2, "F.Fab,Edge.Cuts,Cmts.User", []),
                                     ("3-bottom", v1, "B.Fab,B.SilkS,Edge.Cuts", ["--mirror"])]:
        pdf = work / f"{name}.pdf"
        cli("pcb", "export", "pdf", *common, *extra, "-l", layers, "-o", str(pdf), str(src))
        pages.append(str(pdf))
    out = OUT / f"{NAME}-{D.REV}-assembly.pdf"
    subprocess.run(["pdfunite", *pages, str(out)], check=True)
    subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1", "-singlefile",
                    str(out), str(OUT / f"{NAME}-{D.REV}-assembly")], check=True)
    print(f"assembly: {out.relative_to(HW.parent)}")


def write_bom():
    import csv
    with open(HW.parent / "docs" / f"BOM-{D.REV}.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Refs", "Qty", "Value", "Manufacturer", "MPN", "LCSC", "Footprint", "Function"])
        groups = {}
        for ref, p in D.PARTS.items():
            if ref.startswith("TP"):
                continue
            groups.setdefault((p["value"], p["mfr"], p["mpn"], p["lcsc"], fpname(ref)), []).append((ref, p.get("role", "")))
        for (val, mfr, mpn, lcsc, fpn), items in groups.items():
            w.writerow([",".join(r for r, _ in items), len(items), val, mfr, mpn, lcsc, fpn, items[0][1]])
        w.writerow([])
        w.writerow(["Off-board", "Qty", "Item", "Manufacturer", "Part", "", "", "Notes / source"])
        for what, mfr, part, note, url in D.EXTERNAL:
            w.writerow([what, 1, what, mfr, part, "", "", f"{note} {url}".strip()])


TABS = [(0.0, 5.5, 180), (0.0, 24.0, 180), (None, 4.5, 0), (None, 23.0, 0)]  # x=None -> right edge


def kikit_fab(board, outdir):
    """JLCPCB gerbers + BOM + CPL via KiKit (applies its JLC rotation table)."""
    tps = ",".join(r for r in D.PARTS if r.startswith("TP"))
    subprocess.run(["kikit", "fab", "jlcpcb", "--no-drc", "--assembly", "--schematic", str(SCH),
                    "--field", "LCSC", "--ignore", tps, "--missingError", str(board), str(outdir)], check=True)


def panel_assembly(panel, outdir):
    """BOM + CPL for the panel, same conventions as KiKit's single-board files
    (mm, Y negated, rotation = KiCad orientation). KiKit's own assembly export
    crashes on panels under KiCad 10 (SWIG type error), hence this."""
    import csv
    import pcbnew
    b = pcbnew.LoadBoard(str(panel))
    rows, groups = [], {}
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        base = ref.split("_")[0]
        p = D.PARTS.get(base)
        if not p or not p.get("lcsc"):
            continue
        c = fp.GetPosition()
        rows.append([ref, f"{pcbnew.ToMM(c.x):.2f}", f"{-pcbnew.ToMM(c.y):.2f}",
                     "T" if fp.GetLayer() == pcbnew.F_Cu else "B", f"{fp.GetOrientationDegrees() % 360:.2f}"])
        groups.setdefault((p["value"], f"{NAME}:{fpname(base)}", p["lcsc"]), []).append(ref)
    with open(outdir / "pos.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(sorted(rows))
    with open(outdir / "bom.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
        for (val, fpn, lcsc), refs in groups.items():
            w.writerow([val, ",".join(sorted(refs)), fpn, lcsc])
    n = len({r[0].split("_")[1] for r in rows})
    assert len(rows) == n * sum(1 for p in D.PARTS.values() if p.get("lcsc")), "panel placement count mismatch"
    print(f"panel: {len(rows)} placements on {n} boards")


def build_panel():
    """3 x 2 JLC panel: 5 mm frame, mouse-bite tabs on the side edges only
    (none near the antenna or the connector mouths), 3 tooling holes, 3 fiducials."""
    import pcbnew
    work = HW.parent / "build" / "panel"
    work.mkdir(parents=True, exist_ok=True)
    board = pcbnew.LoadBoard(str(PCB))
    tablib = next(Path("/opt/kikit/lib").glob("python3*/site-packages/kikit/resources/kikit.pretty"))
    for i, (x, y, rot) in enumerate(TABS):
        fp = pcbnew.FootprintLoad(str(tablib), "Tab")
        board.Add(fp)
        fp.SetFPID(pcbnew.LIB_ID("kikit", "Tab"))
        fp.SetReference(f"KIKIT_TAB{i + 1}")
        fp.SetPosition(mm(0.0 if x == 0.0 else D.BOARD_W, y))  # KiKit wants it on the edge
        fp.SetOrientationDegrees(rot)
    src = work / f"{NAME}-tabs.kicad_pcb"
    board.Save(str(src))
    panel = work / f"{NAME}-{D.REV}-panel.kicad_pcb"
    subprocess.run(["kikit", "panelize",
                    "--layout", "grid; rows: 2; cols: 3; space: 2mm; renameref: {orig}_{n}",
                    "--tabs", "annotation",
                    "--cuts", "mousebites; drill: 0.5mm; spacing: 0.8mm; offset: 0mm",
                    "--framing", "frame; width: 5mm; space: 2mm",
                    "--tooling", "3hole; hoffset: 2.5mm; voffset: 2.5mm; size: 1.152mm",
                    "--fiducials", "3fid; hoffset: 6mm; voffset: 2.5mm; coppersize: 1mm; opening: 2mm",
                    "--text", f"simple; text: RC15 {D.REV} 3x2; anchor: mt; voffset: 2.5mm; hjustify: center; vjustify: center",
                    "--post", "millradius: 1mm",
                    str(src), str(panel)], check=True)
    subprocess.run(["kikit", "fab", "jlcpcb", "--no-drc", "--no-assembly", str(panel), str(OUT / "jlc-panel")], check=True)
    panel_assembly(panel, OUT / "jlc-panel")
    subprocess.run(["kicad-cli", "pcb", "render", "--side", "top", "-w", "1600", "-h", "1400",
                    "-o", str(OUT / f"{NAME}-{D.REV}-panel.png"), str(panel)], check=True)
    print(f"panel: {panel.relative_to(HW.parent)}")


STAGES = {"panel": build_panel, "assembly": build_assembly, "lib": build_lib, "sch": build_sch, "pro": build_pro, "pcb": build_pcb,
          "route": build_route, "finish": build_finish}

if __name__ == "__main__":
    os.chdir(HW)
    which = sys.argv[1:] or ["all"]
    if which == ["all"]:
        which = ["lib", "sch", "pcb", "route", "finish", "panel"]
    rc = 0
    for st in which:
        rc = STAGES[st]() or 0
    sys.exit(rc)
