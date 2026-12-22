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
def e73_pads():
    """Ebyte E73-2G4M08S1C (nRF52840), user manual v1.9 section 3, converted to
    top view. Module 13 x 18 mm, origin at centre, antenna end at +Y.
    Edge (castellated) lands 0.8 x 1.5 mm reaching 0.5 mm past the module edge;
    inner pads 0.8 x 0.8 mm at 2.1 mm from the edge; pitch 1.27 mm."""
    pads = {}
    def put(n, mx, my, w, h):
        pads[n] = (round(mx - 6.5, 4), round(my - 9.0, 4), w, h)
    for k in range(1, 11):                                   # right edge, 1 at the bottom
        put(k, 12.75, 2.60 + (10 - k) * 1.27, 1.5, 0.8)
    put(26, 0.25, 2.60, 1.5, 0.8)                            # left edge
    for n in range(27, 44, 2):
        put(n, 0.25, 3.87 + (n - 27) / 2 * 1.27, 1.5, 0.8)
    for n in range(28, 43, 2):                               # left inner
        put(n, 2.1, 4.505 + (n - 28) / 2 * 1.27, 0.8, 0.8)
    for n in range(11, 26, 2):                               # top edge, 11 at the right
        put(n, 13 - (2.06 + (n - 11) / 2 * 1.27), 0.25, 0.8, 1.5)
    for n in range(12, 25, 2):                               # top inner
        put(n, 13 - (2.695 + (n - 12) / 2 * 1.27), 2.1, 0.8, 0.8)
    assert sorted(pads) == list(range(1, 44))
    return pads


def fp_text_head(name, descr, value):
    return [f'(footprint "{name}" (version 20241229) (generator "rc15-build")', '  (layer "F.Cu")',
            f'  (descr "{descr}")',
            '  (property "Reference" "REF**" (at 0 0 0) (layer "F.SilkS") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'  (property "Value" "{value}" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
            '  (attr smd)']


def rect(x0, y0, x1, y1, layer, w=0.1):
    return f'  (fp_rect (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) (stroke (width {w}) (type default)) (fill no) (layer "{layer}"))'


def build_e73():
    t = fp_text_head("E73-2G4M08S1C", "Ebyte E73-2G4M08S1C nRF52840 module, 13x18 mm, per user manual v1.9. Ceramic antenna at +Y: keep copper clear.", "E73-2G4M08S1C")
    t += [rect(-6.5, -9, 6.5, 9, "F.Fab"), rect(-7.25, -9.75, 7.25, 9.25, "F.CrtYd", 0.05),
          '  (fp_line (start -6.5 5.6) (end 6.5 5.6) (stroke (width 0.1) (type dash)) (layer "F.Fab"))',
          '  (fp_text user "ANT" (at 0 7.3 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
          '  (fp_text user "${REFERENCE}" (at 0 -1 0) (layer "F.Fab") (effects (font (size 1.2 1.2) (thickness 0.18))))',
          '  (fp_circle (center 6.0 6.2) (end 6.15 6.2) (stroke (width 0.25) (type default)) (fill yes) (layer "F.SilkS"))',
          '  (fp_line (start -6.65 9.15) (end 6.65 9.15) (stroke (width 0.12) (type default)) (layer "F.SilkS"))']
    for n, (x, y, w, h) in sorted(e73_pads().items()):
        t.append(f'  (pad "{n}" smd rect (at {f(x)} {f(y)}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask"))')
    t.append(f'  (model "${{KIPRJMOD}}/{NAME}.3dshapes/E73-2G4M08S1C.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    t.append(')')
    return "\n".join(t) + "\n"


def build_sam_m10q():
    """KiCad's ublox_SAM-M8Q land pattern is identical to the SAM-M10Q one
    (IM UBX-22020019 Fig. 23: 1.8 x 1.5 mm pads, 1.9 mm pitch, centres at 6.6 mm;
    datasheet: pin-to-pin compatible). Copied under the M10Q name."""
    text = (STOCK / "RF_GPS.pretty" / "ublox_SAM-M8Q.kicad_mod").read_text()
    text = text.replace('"ublox_SAM-M8Q"', '"ublox_SAM-M10Q"', 1)
    text = re.sub(r'\(model "[^"]*"', f'(model "${{KIPRJMOD}}/{NAME}.3dshapes/ublox_SAM-M10Q.wrl"', text, count=1)
    return text


CUSTOM_FP = {"E73-2G4M08S1C": build_e73, "ublox_SAM-M10Q": build_sam_m10q}


def build_lib():
    PRETTY.mkdir(exist_ok=True)
    for old in PRETTY.glob("*.kicad_mod"):
        old.unlink()
    for name, fn in CUSTOM_FP.items():
        if any(p["fp"] == ("RC15", name) for p in D.PARTS.values()):
            (PRETTY / f"{name}.kicad_mod").write_text(fn())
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
    ("1  MCU + BLE (nRF52840)", 30, 45, ["U1"]),
    ("", 30, 185, ["C3", "C4"]),
    ("2  GPS (SAM-M10Q) + power switch", 115, 45, ["U2", "Q2", "R6", "R7", "C5", "C6", "C7", "C8", "R3"]),
    ("3  USB-C", 200, 45, ["J2", "U5", "R9", "R10", "C10"]),
    ("4  Charger, battery, power path", 285, 45, ["U4", "R8", "C11", "D2", "R4", "Q1", "J1", "Q4", "R11", "D3"]),
    ("5  3.3 V, sense, UI, test pads", 365, 45, ["U3", "C1", "C2", "R1", "R2", "C9", "D1", "R5", "SW1",
                                                 "TP1", "TP2", "TP3", "TP4", "TP5", "TP6"]),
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
    w = 7 * G if len(pads) > 12 else 3 * G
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
    if ref.startswith("U") and len(p["pins"]) > 12:
        return "passive" if name == "GND" else "bidirectional"
    return "passive"


def build_sch():
    libsyms, body, insts = [], [], []

    def text(x, y, s, size=1.8):
        body.append(f'  (text "{s}" (exclude_from_sim no) (at {f(x)} {f(y)} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid "{uid("t" + s + str(x) + str(y))}"))')

    text(30, 22, f"RC15 / GPS SPEED LOGGER  |  {D.REV}  |  {D.BOARD_W:g} x {D.BOARD_H:g} mm  |  4-layer", 3)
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
           f'  (title_block (title "RC15 GPS speed logger") (rev "{D.REV}") (comment 1 "Generated by hardware/gen/build.py"))',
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
    classes = [{"name": n, "track_width": w, "clearance": c, "via_diameter": 0.50, "via_drill": 0.3,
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
            "rule_severities": {"silk_overlap": "warning", "silk_over_copper": "warning",
                                "silk_edge_clearance": "warning", "text_height": "warning",
                                "lib_footprint_mismatch": "ignore", "lib_footprint_issues": "ignore",
                                "footprint_filters_mismatch": "ignore", "footprint_symbol_mismatch": "warning"},
            "track_widths": [0.0, 0.15, 0.2, 0.3, 0.5], "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.50, "drill": 0.3}]}},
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


def draw_xmas_tree(board, cx, base_y, scale=1.0, side="B"):
    """Draw a simple filled silkscreen Christmas tree (trunk, 3 tiers, 5-point star)."""
    import pcbnew
    layer = pcbnew.B_SilkS if side == "B" else pcbnew.F_SilkS

    def add_poly(pts):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_POLY)
        s.SetLayer(layer)
        s.SetFilled(True)
        s.SetWidth(pcbnew.FromMM(0.08))
        ol = s.GetPolyShape()
        ol.NewOutline()
        for dx, dy in pts:
            p = mm(cx + dx * scale, base_y + dy * scale)
            ol.Append(p.x, p.y)
        board.Add(s)

    # Trunk
    add_poly([(-0.28, 0.0), (0.28, 0.0), (0.28, -0.68), (-0.28, -0.68)])
    # Three tiered boughs (single crisp silhouette)
    add_poly([
        (-1.45, -0.65), (1.45, -0.65), (0.62, -1.62),
        (1.15, -1.62), (0.45, -2.52), (0.82, -2.52),
        (0.0, -3.55),
        (-0.82, -2.52), (-0.45, -2.52), (-1.15, -1.62),
        (-0.62, -1.62),
    ])
    # 5-point star topper
    star = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rr = 0.46 if i % 2 == 0 else 0.20
        star.append((rr * math.cos(ang), -3.88 + rr * math.sin(ang)))
    add_poly(star)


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
        if p.get("side") == "B":  # mirror left-right about the part centre, as KiCad's F key does
            try:
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            except (AttributeError, TypeError):
                fp.Flip(fp.GetPosition(), True)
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
    for name, pts, which in D.KEEPOUTS:
        ls = pcbnew.LSET()
        layers = (pcbnew.F_Cu,) if which == "F" else (
            (pcbnew.F_Cu, pcbnew.B_Cu) if which == "FB" else (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu))
        for l in layers:
            ls.AddLayer(l)
        poly_zone(board, ls, pts, rule=True, name=name)

    def silk(x, y, s, size=0.8, layer=pcbnew.F_SilkS, mirror=False):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetPosition(mm(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
        t.SetTextThickness(pcbnew.FromMM(0.12))
        t.SetMirrored(mirror)
        board.Add(t)
    for x, y, text, size, side in D.SILK:
        silk(x, y, text, size, pcbnew.B_SilkS if side == "B" else pcbnew.F_SilkS, side == "B")
    if hasattr(D, "XMAS_TREE"):
        draw_xmas_tree(board, *D.XMAS_TREE)
    # Battery polarity next to the actual J1 pads (they move when the part is flipped).
    j1 = board.FindFootprintByReference("J1")
    if j1:
        side_l = pcbnew.B_SilkS if j1.GetLayer() == pcbnew.B_Cu else pcbnew.F_SilkS
        o = j1.GetPosition()
        for pad in j1.Pads():
            if pad.GetNumber() in ("1", "2"):
                c = pad.GetPosition()
                dx, dy = pcbnew.ToMM(c.x - o.x), pcbnew.ToMM(c.y - o.y)
                # step out along the pad's long (tail) axis so each sign sits beside its own pad
                ux, uy = (math.copysign(1, dx), 0) if abs(dx) > abs(dy) else (0, math.copysign(1, dy))
                silk(pcbnew.ToMM(c.x) - ORG[0] + 2.4 * ux, pcbnew.ToMM(c.y) - ORG[1] + 2.4 * uy,
                     "+" if pad.GetNumber() == "1" else "-", 0.9, side_l, side_l == pcbnew.B_SilkS)
    tps = [r for r in D.PARTS if r.startswith("TP")]
    for i, ref in enumerate(tps):
        x, y, _ = D.PARTS[ref]["at"]
        silk(x, y + (D.TP_LABEL_DY if i % 2 == 0 else -D.TP_LABEL_DY), D.PARTS[ref]["value"], 0.6, pcbnew.B_SilkS, True)
    board.Save(str(PCB))
    print(f"pcb: {len(D.PARTS)} footprints placed on {W:g} x {H:g} mm, 4 layers")


# --------------------------------------------------------------------------
# Autoroute with Freerouting via Specctra DSN/SES
# --------------------------------------------------------------------------
def stitch(board, pitch=2.5, drill=0.3, size=0.50, gap=0.25):
    """GND stitching vias on a grid wherever they clear every pad, track, via,
    keep-out and the board edge by `gap`. Ties the F/B pours to In1 and gives
    both antennas a well-connected ground."""
    import pcbnew
    gnd = board.FindNet("/GND")
    r = size / 2 + gap
    obst = []  # (kind, data)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            obst.append(("box", (pcbnew.ToMM(bb.GetLeft()) - ORG[0] - r, pcbnew.ToMM(bb.GetTop()) - ORG[1] - r,
                                 pcbnew.ToMM(bb.GetRight()) - ORG[0] + r, pcbnew.ToMM(bb.GetBottom()) - ORG[1] + r)))
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition()
            obst.append(("pt", (pcbnew.ToMM(c.x) - ORG[0], pcbnew.ToMM(c.y) - ORG[1], pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2 + r)))
        else:
            a, b = t.GetStart(), t.GetEnd()
            obst.append(("seg", (pcbnew.ToMM(a.x) - ORG[0], pcbnew.ToMM(a.y) - ORG[1], pcbnew.ToMM(b.x) - ORG[0],
                                 pcbnew.ToMM(b.y) - ORG[1], pcbnew.ToMM(t.GetWidth()) / 2 + r)))
    for _, pts, _ in D.KEEPOUTS:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        obst.append(("box", (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r)))

    def free(x, y):
        for kind, d in obst:
            if kind == "box" and d[0] <= x <= d[2] and d[1] <= y <= d[3]:
                return False
            if kind == "pt" and (x - d[0]) ** 2 + (y - d[1]) ** 2 < d[2] ** 2:
                return False
            if kind == "seg":
                x1, y1, x2, y2, rr = d
                dx, dy = x2 - x1, y2 - y1
                L2 = dx * dx + dy * dy
                u = 0 if L2 == 0 else max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / L2))
                if (x - x1 - u * dx) ** 2 + (y - y1 - u * dy) ** 2 < rr * rr:
                    return False
        return True
    n, y = 0, 1.0
    while y < D.BOARD_H - 0.9:
        x = 1.0
        while x < D.BOARD_W - 0.9:
            if free(x, y):
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(mm(x, y))
                v.SetDrill(pcbnew.FromMM(drill))
                v.SetWidth(pcbnew.FromMM(size))
                v.SetNet(gnd)
                board.Add(v)
                obst.append(("pt", (x, y, size / 2 + r)))
                n += 1
            x += pitch
        y += pitch
    print(f"stitch: {n} GND vias")


def build_route(passes=60):
    import pcbnew
    board = pcbnew.LoadBoard(str(PCB))
    dsn, ses = HW / f"{NAME}.dsn", HW / f"{NAME}.ses"
    assert pcbnew.ExportSpecctraDSN(board, str(dsn)), "DSN export failed"
    cmd = ["freerouting", "-de", str(dsn), "-do", str(ses), "-mp", str(passes), "-mt", "1"]
    print("route:", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=HW)
    board = pcbnew.LoadBoard(str(PCB))
    assert pcbnew.ImportSpecctraSES(board, str(ses)), "SES import failed"
    stitch(board)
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
            "--zoom", "0.9", "-o", str(OUT / f"{NAME}-{D.REV}-{side}.png"), PCB.name)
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
    text(b1, D.BOARD_W, -1.1, "Power section, USB-C, battery connector, SWD/test pads.", 0.45, pcbnew.B_Fab, mirror=True)
    v1 = work / f"{NAME}-views.kicad_pcb"
    b1.Save(str(v1))
    # page 2: parts table beside a small board view
    b2 = scratch()
    top = sorted((r for r in D.PARTS if not r.startswith("TP")), key=lambda r: (D.PARTS[r].get("side", "F") != "F", key(r)))
    x0 = D.BOARD_W + 3
    text(b2, 0, -2.4, f"RC15 {D.REV} - parts ({len(top)} placed; T = top, B = bottom)", 0.9, pcbnew.Cmts_User, bold=True)
    for dx, head in [(0, "Ref"), (2.6, "Side"), (4.4, "Value"), (12.4, "MPN"), (24.5, "LCSC"), (30.0, "Function")]:
        text(b2, x0 + dx, -0.6, head, 0.5, pcbnew.Cmts_User, bold=True)
    for i, r in enumerate(top):
        p = D.PARTS[r]
        for dx, s in [(0, r), (2.6, p.get("side", "F").replace("F", "T")), (4.4, p["value"]), (12.4, p["mpn"][:22]),
                      (24.5, p["lcsc"]), (30.0, p.get("role", "")[:52])]:
            text(b2, x0 + dx, 0.6 + i * 0.62, s, 0.45, pcbnew.Cmts_User)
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
        w.writerow(["Refs", "Qty", "Value", "Manufacturer", "MPN", "LCSC", "Footprint", "Assembly", "Function"])
        groups = {}
        for ref, p in D.PARTS.items():
            if ref.startswith("TP"):
                continue
            how = "hand, bottom" if p.get("jlc") is False else "JLC, " + ("bottom" if p.get("side") == "B" else "top")
            groups.setdefault((p["value"], p["mfr"], p["mpn"], p["lcsc"], fpname(ref), how), []).append((ref, p.get("role", "")))
        for (val, mfr, mpn, lcsc, fpn, how), items in groups.items():
            w.writerow([",".join(r for r, _ in items), len(items), val, mfr, mpn, lcsc, fpn, how, items[0][1]])
        w.writerow([])
        w.writerow(["Off-board", "Qty", "Item", "Manufacturer", "Part", "", "", "", "Notes / source"])
        for what, mfr, part, note, url in D.EXTERNAL:
            w.writerow([what, 1, what, mfr, part, "", "", "", f"{note} {url}".strip()])




# Where JLC's library footprint has its origin, in OUR footprint's local frame (mm).
# Fitted pad-by-pad against the EasyEDA/JLC footprints of the LCSC parts (2026-12-21):
#   C356849 E73: 43 pads, residual 0.26 mm (our castellation lands run 0.5 mm past the edge)
#   C165948 USB-C: 14 pads, 0.06 mm;  C3029440 XUNPU PH2.0 (J1): 4 pads, 0.025 mm
#   C5443880 SAM-M10Q: 20 pads, origin identical (not listed). Symmetric parts: origin = ours.
JLC_ORIGIN = {
    "E73-2G4M08S1C": (0.0, -1.939),
    "USB_C_Receptacle_HRO_TYPE-C-31-M-12": (-0.007, -1.571),
    "JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal": (0.0, 0.025),  # C3029440
}
_LIBFP = {}

# Extra CPL rotation so JLC's library footprint lands pin-for-pin on ours. Found by
# simulating JLC's own footprints (EasyEDA data) at every 90 deg step and requiring each
# JLC pin n to land on our pad n (2026-12-21). KiCad draws SOT-23-x with the pin rows
# vertical; JLC draws them horizontal. All other RC15 parts need 0.
JLC_ROT = {"SOT-23": 180, "SOT-23-5": 270, "SOT-23-6": 270}


def _to_board(fp, lx, ly):
    """Map a point from the library footprint frame (mm) to the board (internal units)
    the way KiCad places footprints: a flipped (bottom) footprint is mirrored in y first,
    then everything is rotated by the orientation (y down, CCW positive). Verified to
    0.0000 mm against every bottom-side pad of RC15 B04."""
    import math
    import pcbnew
    if fp.IsFlipped():
        ly = -ly
    t = math.radians(fp.GetOrientationDegrees())
    x = lx * math.cos(t) + ly * math.sin(t)
    y = -lx * math.sin(t) + ly * math.cos(t)
    o = fp.GetPosition()
    return pcbnew.VECTOR2I(o.x + pcbnew.FromMM(x), o.y + pcbnew.FromMM(y))


def jlc_centre(fp):
    """Board position of JLC's footprint origin for this placed footprint, i.e. the
    Mid X/Y the CPL must give. Refuses to guess: the transform is checked against
    every uniquely numbered pad and must reproduce them within 0.01 mm."""
    import pcbnew
    name = str(fp.GetFPID().GetLibItemName())
    if name not in JLC_ORIGIN:
        return fp.GetPosition()
    if name not in _LIBFP:
        _LIBFP[name] = pcbnew.FootprintLoad(str(PRETTY), name)
    nums = [p.GetNumber() for p in _LIBFP[name].Pads()]
    lib = {p.GetNumber(): p.GetPosition() for p in _LIBFP[name].Pads() if nums.count(p.GetNumber()) == 1}
    worst = 0.0
    for p in fp.Pads():
        if p.GetNumber() in lib:
            l = lib[p.GetNumber()]
            g = _to_board(fp, pcbnew.ToMM(l.x), pcbnew.ToMM(l.y))
            worst = max(worst, pcbnew.ToMM((g - p.GetPosition()).EuclideanNorm()))
    if worst > 0.01:
        raise SystemExit(f"{fp.GetReference()}: footprint transform check failed ({worst:.3f} mm)")
    return _to_board(fp, *JLC_ORIGIN[name])


def kikit_fab(board, outdir):
    """JLCPCB gerbers + BOM + CPL via KiKit (applies its JLC rotation table), then move
    each CPL centre from our footprint origin to JLC's footprint origin (see jlc_centre)."""
    import csv
    import pcbnew
    tps = ",".join(r for r in D.PARTS if r.startswith("TP"))
    # Parts marked jlc=False (connectors the user hand-solders) are dropped from BOM/CPL below.
    # Passing them to --ignore instead crashes KiKit 1.8 under KiCad 10 (SWIG plot-controller error).
    skip = {r for r, p in D.PARTS.items() if p.get("jlc") is False}
    subprocess.run(["kikit", "fab", "jlcpcb", "--no-drc", "--assembly", "--schematic", str(SCH),
                    "--field", "LCSC", "--ignore", tps, "--missingError", str(board), str(outdir)], check=True)
    b = pcbnew.LoadBoard(str(board))
    pos = Path(outdir) / "pos.csv"
    rows = [r for r in csv.reader(open(pos)) if r[0] not in skip]
    bom = Path(outdir) / "bom.csv"
    brows = []
    for i, r in enumerate(csv.reader(open(bom))):
        if i:
            refs = [d.strip() for d in r[1].split(",") if d.strip() not in skip]
            if not refs:
                continue
            r[1] = ",".join(refs)
        brows.append(r)
    with open(bom, "w", newline="") as fh:
        csv.writer(fh).writerows(brows)
    for r in rows[1:]:
        fp = b.FindFootprintByReference(r[0])
        o, c = fp.GetPosition(), jlc_centre(fp)
        r[1] = f"{float(r[1]) + pcbnew.ToMM(c.x - o.x):.2f}"
        r[2] = f"{float(r[2]) - pcbnew.ToMM(c.y - o.y):.2f}"
        r[4] = f"{(float(r[4]) + JLC_ROT.get(str(fp.GetFPID().GetLibItemName()), 0)) % 360:.2f}"
    with open(pos, "w", newline="") as fh:
        csv.writer(fh).writerows(rows)


def panel_assembly(panel, outdir):
    """BOM + CPL for the panel, same conventions as KiKit's single-board files
    (mm, Y negated, rotation = KiCad orientation). KiKit's own assembly export
    crashes on panels under KiCad 10 (SWIG type error), hence this."""
    import csv
    import pcbnew
    b = pcbnew.LoadBoard(str(panel))
    ao = b.GetDesignSettings().GetAuxOrigin()
    rows, groups = [], {}
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        base = ref.split("_")[0]
        p = D.PARTS.get(base)
        if not p or not p.get("lcsc") or p.get("jlc") is False:
            continue
        c = jlc_centre(fp)
        rot = fp.GetOrientationDegrees()
        if fp.GetLayer() == pcbnew.B_Cu:
            rot = 180 - rot  # match KiKit/JLCPCB MirrorBottom convention
        rot += JLC_ROT.get(str(fp.GetFPID().GetLibItemName()), 0)
        # KiKit plots the panel Gerbers relative to the panel's aux origin (its top-left
        # corner), so the CPL must use the same origin or JLC sees parts off the board.
        rows.append([ref, f"{pcbnew.ToMM(c.x - ao.x):.2f}", f"{-pcbnew.ToMM(c.y - ao.y):.2f}",
                     "T" if fp.GetLayer() == pcbnew.F_Cu else "B", f"{rot % 360:.2f}"])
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
    assert len(rows) == n * sum(1 for p in D.PARTS.values() if p.get("lcsc") and p.get("jlc") is not False), \
        "panel placement count mismatch"
    print(f"panel: {len(rows)} placements on {n} boards")


def build_panel():
    """Break-away panel (design.PANEL): frame, mouse-bite tabs from design.PANEL_TABS
    (none near the antennas or connector mouths), 3 tooling holes, 3 fiducials."""
    import pcbnew
    P = D.PANEL
    if not P:
        print("panel: design.PANEL is None, single board only")
        return 0
    work = HW.parent / "build" / "panel"
    work.mkdir(parents=True, exist_ok=True)
    board = pcbnew.LoadBoard(str(PCB))
    tablib = next(Path("/opt/kikit/lib").glob("python3*/site-packages/kikit/resources/kikit.pretty"))
    # KiKit builds the tab on the edge its arrow points AWAY from (verified on the B04
    # panel: an outward-pointing arrow on the top edge produced a tab on the bottom edge).
    # So the arrow must point into the board: top edge -> down, bottom -> up, etc.
    into_board = {"top": 270, "bottom": 90, "left": 0, "right": 180}
    for i, tab in enumerate(D.PANEL_TABS):
        x, y = tab[:2]
        edge = ("top" if y == 0 else "bottom" if y == D.BOARD_H else
                "left" if x == 0 else "right" if x == D.BOARD_W else None)
        if edge is None:
            raise SystemExit(f"PANEL_TABS {tab}: must lie on the board edge")
        fp = pcbnew.FootprintLoad(str(tablib), "Tab")
        board.Add(fp)
        fp.SetFPID(pcbnew.LIB_ID("kikit", "Tab"))
        fp.SetReference(f"KIKIT_TAB{i + 1}")
        fp.SetPosition(mm(x, y))  # KiKit wants the annotation exactly on the board edge
        fp.SetOrientationDegrees(into_board[edge])
        if len(tab) > 2:  # KiKit reads the tab width from this text on the annotation
            for g in fp.GraphicalItems():
                if isinstance(g, pcbnew.PCB_TEXT) and g.GetText().startswith("KIKIT: width"):
                    g.SetText(f"KIKIT: width: {tab[2]}mm")
    src = work / f"{NAME}-tabs.kicad_pcb"
    board.Save(str(src))
    panel = work / f"{NAME}-{D.REV}-panel.kicad_pcb"
    subprocess.run(["kikit", "panelize",
                    "--layout", f"grid; rows: {P['rows']}; cols: {P['cols']}; hspace: {P.get('hspace', P['space'])}mm; "
                               f"vspace: {P.get('vspace', P['space'])}mm; "
                               f"alternation: {P.get('alternation', 'none')}; renameref: {{orig}}_{{n}}",
                    "--tabs", "annotation",
                    "--cuts", "mousebites; drill: 0.5mm; spacing: 0.8mm; offset: 0mm",
                    "--framing", f"frame; width: {P['frame']}mm; space: {P['space']}mm; cuts: none; "
                                 f"mintotalwidth: {P['size'][0]}mm; maxtotalwidth: {P['size'][0]}mm; "
                                 f"mintotalheight: {P['size'][1]}mm; maxtotalheight: {P['size'][1]}mm",
                    "--tooling", "3hole; hoffset: 2.5mm; voffset: 2.5mm; size: 1.152mm",
                    "--fiducials", "3fid; hoffset: 6mm; voffset: 2.5mm; coppersize: 1mm; opening: 2mm",
                    "--text", f"simple; text: RC15 {D.REV} {P['cols']}x{P['rows']}; anchor: mt; voffset: 2.5mm; hjustify: center; vjustify: center",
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
