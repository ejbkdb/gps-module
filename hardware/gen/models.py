"""Simple VRML bodies for parts whose 3D model KiCad 10.0.8 does not ship.

Dimensions come from the manufacturer drawings (Ebyte E73 user manual v1.9,
u-blox SAM-M10Q data sheet, HRO TYPE-C-31-M-12, JST PH SMT side entry, XKB TS-1187A). They are envelopes for renders and
clearance checks, not detailed models. Coordinates are footprint mm (y down,
z up from the board). KiCad reads VRML in 0.1-inch units.
"""
from pathlib import Path

INCH10 = 2.54

COLORS = {
    "pcb": (0.10, 0.30, 0.15), "metal": (0.80, 0.80, 0.82), "dark": (0.12, 0.12, 0.12),
    "nylon": (0.93, 0.92, 0.86), "black": (0.05, 0.05, 0.05), "gold": (0.85, 0.65, 0.20),
}


def box(x0, x1, y0, y1, z0, z1, color):
    pts = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    pts = [(x / INCH10, -y / INCH10, z / INCH10) for x, y, z in pts]
    # VRML Y = -footprint y mirrors the box, so these windings are reversed
    # relative to the unmirrored order to keep normals pointing outward.
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    r, g, b = COLORS[color]
    return (f"Shape {{ appearance Appearance {{ material Material {{ ambientIntensity 0.3 diffuseColor {r} {g} {b} "
            f"specularColor 0.3 0.3 0.3 emissiveColor 0 0 0 transparency 0 shininess 0.4 }} }}\n"
            f" geometry IndexedFaceSet {{ solid TRUE\n"
            f"  coord Coordinate {{ point [ {', '.join('%.5f %.5f %.5f' % p for p in pts)} ] }}\n"
            f"  coordIndex [ {' '.join('%d, %d, %d, %d, -1,' % f for f in faces)} ] }} }}\n")


def jst_ph_2_smt():
    # S2B-PH-SM4-TB: housing 5.9 wide, mating face toward +Y (board edge).
    s = [box(-2.95, 2.95, -1.40, 4.60, 0.0, 4.50, "nylon"),
         box(-2.00, 2.00, 4.60, 4.65, 0.8, 3.8, "black")]              # opening
    for x in (-1.0, 1.0):
        s.append(box(x - 0.32, x + 0.32, -4.30, -1.40, 0.0, 0.30, "gold"))  # tails
    for sx in (-1, 1):
        s.append(box(sx * 2.95, sx * 4.05, 1.40, 4.40, 0.0, 2.6, "metal"))  # hold-downs
    return s


def ts1187a():
    s = [box(-2.55, 2.55, -2.55, 2.55, 0.0, 1.00, "dark"),
         box(-2.45, 2.45, -2.45, 2.45, 1.00, 1.10, "metal"),
         box(-1.25, 1.25, -1.25, 1.25, 1.10, 1.50, "black")]          # plunger
    for sx in (-1, 1):
        for y in (-1.875, 1.875):
            s.append(box(sx * 2.55, sx * 3.40, y - 0.35, y + 0.35, 0.0, 0.25, "metal"))
    return s


def e73():
    # E73-2G4M08S1C: 13 x 18 mm module, shield over the radio, ceramic antenna at +Y.
    return [box(-6.5, 6.5, -9.0, 9.0, 0, 0.8, "pcb"),
            box(-5.6, 5.6, -7.4, 5.0, 0.8, 2.2, "metal"),
            box(-2.6, 2.6, 6.4, 7.6, 0.8, 1.6, "nylon")]      # ceramic chip antenna


def sam_m10q():
    # SAM-M10Q: 15.5 x 15.5 x 6.3 mm; module PCB + shield, ceramic patch on top.
    return [box(-7.75, 7.75, -7.75, 7.75, 0, 1.0, "pcb"),
            box(-7.4, 7.4, -7.4, 7.4, 1.0, 2.0, "metal"),
            box(-6.25, 6.25, -6.25, 6.25, 2.0, 6.0, "nylon"),   # 12.5 mm patch ceramic
            box(-5.0, 5.0, -5.0, 5.0, 6.0, 6.3, "metal"),       # silvered patch element
            box(-0.5, 0.5, -0.5, 0.5, 6.3, 6.35, "dark")]


def usb_c_hro_31m12():
    # HRO TYPE-C-31-M-12: shell 8.94 x 7.35 x 3.2 mm, mating face toward +Y.
    return [box(-4.47, 4.47, -3.6, 3.75, 0.0, 3.2, "metal"),
            box(-4.0, 4.0, 3.75, 3.8, 0.45, 2.75, "black"),
            box(-3.4, 3.4, -4.6, -3.6, 0.0, 0.2, "gold")]       # SMD tails


MODELS = {
    "E73-2G4M08S1C": e73,
    "ublox_SAM-M10Q": sam_m10q,
    "USB_C_Receptacle_HRO_TYPE-C-31-M-12": usb_c_hro_31m12,
    "JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal": jst_ph_2_smt,
    "SW_Push_1P1T_XKB_TS-1187A": ts1187a,
}


def write_models(outdir: Path):
    outdir.mkdir(exist_ok=True)
    for name, fn in MODELS.items():
        (outdir / f"{name}.wrl").write_text("#VRML V2.0 utf8\n" + "".join(fn()))
    return list(MODELS)
