"""Corbin Russwin ML2000 mortise lock body (latchbolt case, functions without a deadbolt).

Dimensions from template T30600-11 (12-18), read 12/13:
  backset 2-3/4; front 8 x 1-1/4, front screws 7-1/4 apart; lock (front) centerline 1-1/2 above the lever;
  latchbolt centerline 7/32 below the lock centerline; cylinder 3-5/8 above the lever (1-5/16 hole);
  turnpiece 1-3/16 below the cylinder (5/8 hole); lever hole 7/8 with two 3/8 trim holes 3/4 above and below;
  mortise 4-1/2 deep (wood door), 5-5/8 high; strike 4-7/8 x 1-1/4, screws 4-1/8 apart, 1-1/8 lip (1-3/4 door);
  required holes per function (A outside cylinder, B cylinder thru, C turn inside, D turn thru / emergency outside).
Parts and part numbers from the ML2000 Mortise Lock Parts Manual, ML2051 parts table (p.25); armored front 681F31,
strike 236L72018 and mounting packet 429F41 from the same page.
Frame (as lock_8200): inches, outside door face Y=0, door to Y=1.75, lever spindle x=z=0; RH seen from outside:
lock edge -X (door edge at x=-2.75), hinges +X. LH is the mirror.
"""
import math
from mathutils import Matrix
import bpy
from obm_core import mat, finish_mat, prism, box, cylinder, bevel, tag
from families import lockbody_common as C

MANUAL = "Corbin Russwin ML2000 Mortise Lock Parts Manual, ML2051 parts table p.25"
TEMPLATE = "Corbin Russwin template T30600-11 (ML2000 Series Mortise Lock, 12-18)"

# required holes from the template table: A outside cylinder, B cylinder thru, C turn inside only, D turn thru
HOLES = {
    "ML2002": "B", "ML2003": "A", "ML2010": "", "ML2020": "D", "ML2032": "B", "ML2042": "B", "ML2051": "A", "ML2052": "B",
    "ML2053": "AC", "ML2054": "AC", "ML2055": "A", "ML2056": "A", "ML2057": "A", "ML2058": "AC", "ML2059": "A", "ML2060": "D",
    "ML2072": "B", "ML2073": "A", "ML2080": "", "ML2090": "",
}
DEADBOLT = ["ML2011", "ML2012", "ML2013", "ML2017", "ML2022", "ML2024", "ML2029", "ML2030", "ML2048", "ML2049", "ML2062",
            "ML2065", "ML2067", "ML2068", "ML2069", "ML2075", "ML2082", "ML2087", "ML2092"]

# ML2051 parts table (p.25): item, description, part number, qty, True or why it is not a separate solid
MANUAL_ITEMS = [
    ("1", "Case & Front SA, Standard", "820F268", 1, True), ("2", "Cap, Case, Standard", "700F278", 1, True),
    ("4", "Hub (Cap Side), Lever", "820F068", 1, True), ("5", "Hub (Case Side), Lever", "820F078", 1, True),
    ("6", "Stop", "684F055", 1, True), ("9", "Latchbolt Sub-Assembly, Standard", "688F177", 1, True),
    ("12", "Lever, Deadlocking", "602F198", 1, True), ("13", "Spring, Deadlocking", "700F907", 1, True),
    ("14", "Latch, Auxiliary", "403F677", 1, True), ("15", "Lever, Auxiliary", "678F548", 1, True),
    ("16", "Spring, Auxiliary Lever", "678F677", 1, True), ("17", "Lever, Hub Assembly", "820F008", 1, True),
    ("20", "Spring, Hub Lever", "820F048", 1, True), ("21", "Lever, Cylinder Latch Lever", "701F748", 1, True),
    ("23", "Ring, Retaining", "436F177", 1, True), ("25", "Toggle Sub-Assembly", "461F012", 1, True),
    ("26", "Spring, Toggle", "402F637", 1, "part of toggle sub-assembly 461F012"), ("27", "Toggle Spring Seat", "402F617", 1, "part of toggle sub-assembly 461F012"),
    ("28", "Spacer, Square", "466F229", 2, True), ("29", "Spring, Lever Return", "404F858", 2, True),
    ("30", "Bracket, Cylinder Set Screw", "402F738", 1, True), ("31", "Bracket, Align", "404F868", 1, True),
    ("34", "Screw, FHUM-PH-TITE #8-32 x 3/8", "684F188", 4, True), ("35", "Spacer, Hub (Lever)", "684F119", 2, True),
    ("36", "Spacer, Lever Return Spring", "684F129", 2, True), ("37", "Screw, Stop", "684F067", 1, True),
    ("44", "Spring, Cylinder Latch Lever", "700F957", 1, True),
]
M, T = MANUAL, TEMPLATE
XI = (-1.6, 0, 0)
RULES = [  # name test, item, description, p/n, explode, motion, internal, source (longer names first)
    ("Case Cap Screw", "34", "Screw, FHUM-PH-TITE #8-32 x 3/8", "684F188", (0, 3.4, 0), "", False, M),
    ("Case Cap", "2", "Cap, Case, Standard", "700F278", (0, 3.0, 0), "", False, M),
    ("Cap Hub", "4", "Hub (Cap Side), Lever", "820F068", (0, 2.0, 0), "lever", True, M),
    ("Case Hub", "5", "Hub (Case Side), Lever", "820F078", (0, -1.0, 0), "lever", True, M),
    ("Hub Spacer", "35", "Spacer, Hub (Lever)", "684F119", (0, 0.6, 0), "lever", True, M),
    ("Stop Screw", "37", "Screw, Stop", "684F067", (0, 1.6, 0.8), "", True, M),
    ("Stop", "6", "Stop", "684F055", (0, 1.3, 0.8), "", True, M),
    ("Latchbolt", "9", "Latchbolt Sub-Assembly, Standard", "688F177", XI, "latch", True, M),
    ("Latch Tail", "9", "Latchbolt Sub-Assembly, Standard", "688F177", XI, "latch", True, M),
    ("Deadlocking Spring", "13", "Spring, Deadlocking", "700F907", (-0.6, 1.4, 0.3), "", True, M),
    ("Deadlocking Lever", "12", "Lever, Deadlocking", "602F198", (-0.6, 1.2, 0.3), "", True, M),
    ("Auxiliary Latch", "14", "Latch, Auxiliary", "403F677", XI, "", True, M),
    ("Auxiliary Lever Spring", "16", "Spring, Auxiliary Lever", "678F677", (-0.4, 1.5, 0.6), "", True, M),
    ("Auxiliary Lever", "15", "Lever, Auxiliary", "678F548", (-0.4, 1.3, 0.6), "", True, M),
    ("Hub Lever Spring", "20", "Spring, Hub Lever", "820F048", (0.4, 1.5, -0.4), "", True, M),
    ("Hub Lever", "17", "Lever, Hub Assembly", "820F008", (0, 1.2, -0.3), "lever", True, M),
    ("Cylinder Latch Lever Spring", "44", "Spring, Cylinder Latch Lever", "700F957", (0.4, 1.5, 1.0), "", True, M),
    ("Cylinder Latch Lever", "21", "Lever, Cylinder Latch Lever", "701F748", (0, 1.3, 1.0), "", True, M),
    ("Retaining Ring", "23", "Ring, Retaining", "436F177", (0, 1.8, 1.0), "", True, M),
    ("Toggle", "25", "Toggle Sub-Assembly", "461F012", (0.6, 1.2, 0.6), "", True, M),
    ("Square Spacer", "28", "Spacer, Square", "466F229", (0.8, 1.0, -0.6), "", True, M),
    ("Return Spring Spacer", "36", "Spacer, Lever Return Spring", "684F129", (0.8, 1.6, -0.6), "", True, M),
    ("Return Spring", "29", "Spring, Lever Return", "404F858", (0.8, 1.3, -0.6), "", True, M),
    ("Cylinder Set Screw Bracket", "30", "Bracket, Cylinder Set Screw", "402F738", (-1.0, 0.8, 1.0), "", True, M),
    ("Align Bracket", "31", "Bracket, Align", "404F868", (0, 0.8, -1.0), "", True, M),
    (lambda n: n == "Case", "1", "Case & Front SA, Standard", "820F268", (0, 0, 0), "", False, M),
    ("Lock Front", "1", "Case & Front SA: front", "820F268", (-1.2, 0, 0), "", False, M),
    ("Armor Front Screw", "F3", "Armored front screw (mounting packet 429F41)", "429F41", (-2.8, 0, 0), "", False, M),
    ("Armor Front", "F2", "Armored front", "681F31", (-2.4, 0, 0), "", False, M),
    ("Front Mount Screw", "F1", "Front mounting screw #12-24 (mounting packet 429F41)", "429F41", (-2.0, 0, 0), "", False, T),
    ("Outside Spindle", "T1", "Lever spindle, outside (with lever trim)", "", (0, -3.5, 0), "lever", False, T),
    ("Inside Spindle", "T2", "Lever spindle, inside (with lever trim)", "", (0, 4.0, 0), "lever", False, T),
    ("Inside Cylinder", "K5", "Inside mortise cylinder (cylinder thru, separate item)", "", (0, 3.0, 0), "", False, T),
    ("Cylinder Plug", "K1", "Mortise cylinder (separate item): plug", "", (0, -3.0, 0), "key", False, T),
    ("Cylinder Body", "K1", "Mortise cylinder (separate item): body", "", (0, -3.0, 0), "", False, T),
    ("Cylinder Collar", "K2", "Cylinder collar", "", (0, -3.6, 0), "", False, T),
    ("Turn Rose", "K3", "Turnpiece rose (inside trim)", "", (0, 3.0, 0), "", False, T),
    ("Turn Paddle", "K4", "Turnpiece (inside trim)", "", (0, 3.6, 0), "turn", False, T),
    ("Turn Spindle", "K4", "Turnpiece spindle", "", (0, 3.6, 0), "turn", True, T),
    ("Emergency Rose", "K6", "Emergency key / indicator rose (outside)", "", (0, -3.0, 0), "", False, T),
    ("Strike Screw", "S2", "Strike screw #12-24", "", (-4.5, 0, 0), "", False, T),
    ("Strike Plate", "S1", "Strike 236L72018, 4-7/8 x 1-1/4, 1-1/8 lip", "236L72018", (-4.0, 0, 0), "", False, M),
]

EDGE, BS = -2.75, 2.75
ZL, ZLATCH, ZCYL, ZTURN = 1.5, 1.5 - 7 / 32, 3.625, 3.625 - 1.1875
YC = 0.875


def _y(o, y0, y1, r, z, name, m, seg=48):
    return cylinder(name, r, y0, y1, m, seg, 'Y', (o, 0, z))


def build(job):
    fn = str(job.get("function", "ML2051"))
    if fn not in HOLES:
        why = "has a deadbolt case (not drawn yet)" if fn in DEADBOLT else "is not in the template's hole table"
        raise ValueError(f"{fn} {why}. Built: latchbolt-case functions {', '.join(HOLES)}.")
    holes = HOLES[fn]
    pn = job.get("part_number", "")
    fin = finish_mat(job.get("finish", "US26D"))
    zinc = mat("Case Zinc", (0.46, 0.48, 0.50), 0.45, 1.0)
    steel = mat("Stainless", (0.70, 0.70, 0.69), 0.30, 1.0)
    inner = mat("Internal", (0.62, 0.57, 0.42), 0.40, 1.0)
    spring = mat("Spring", (0.16, 0.16, 0.17), 0.35, 1.0)
    dark = mat("Keyway", (0.005, 0.005, 0.005), 1.0, 0.0)

    # front, case, cap
    af = box("Armor Front", EDGE - 0.11, EDGE, YC - 0.625, YC + 0.625, ZL - 4, ZL + 4, fin); bevel(af, 0.03, 2)
    lf = box("Lock Front", EDGE, EDGE + 0.11, YC - 0.625, YC + 0.625, ZL - 4, ZL + 4, zinc)
    case = box("Case", EDGE + 0.11, EDGE + 4.125, YC - 0.40625, YC + 0.32, ZL - 2.75, ZL + 2.75, zinc)
    cap = box("Case Cap", EDGE + 0.11, EDGE + 4.125, YC + 0.32, YC + 0.40625, ZL - 2.75, ZL + 2.75, zinc)
    for i, z in enumerate((ZL + 3.625, ZL - 3.625)):
        cylinder(f"Front Mount Screw {i}", 0.11, EDGE - 0.14, EDGE + 0.6, steel, 24, 'X', (0, YC, z))
    for i, z in enumerate((ZL + 2.9, ZL - 2.9)):
        cylinder(f"Armor Front Screw {i}", 0.08, EDGE - 0.13, EDGE + 0.1, steel, 24, 'X', (0, YC, z))
    for i, (x, z) in enumerate([(EDGE + 0.6, ZL + 2.3), (EDGE + 3.7, ZL + 2.3), (EDGE + 0.6, ZL - 2.3), (EDGE + 3.7, ZL - 2.3)]):
        _y(x, YC + 0.40625, YC + 0.44, 0.13, z, f"Case Cap Screw {i}", steel, 24)

    # latchbolt (3/4 throw, beveled face toward the strike side) and auxiliary latch above it
    lb = prism([(EDGE - 0.75, 0.0), (EDGE - 0.75 + 0.42, 0.62), (EDGE + 0.9, 0.62), (EDGE + 0.9, 0.0)], ZLATCH - 0.47, ZLATCH + 0.47, steel, "Latchbolt")
    lb.data.transform(Matrix.Translation((0, (YC - 0.31) * 0.0254, 0)))
    box("Latch Tail", EDGE + 0.9, EDGE + 1.9, YC - 0.12, YC + 0.12, ZLATCH - 0.15, ZLATCH + 0.15, inner)
    box("Auxiliary Latch", EDGE - 0.375, EDGE + 0.8, YC - 0.2, YC + 0.2, ZL + 0.55, ZL + 0.85, steel)
    # hubs, lever spindles
    _y(0, YC - 0.40625, YC, 0.56, 0, "Case Hub", inner)
    _y(0, YC, YC + 0.32, 0.56, 0, "Cap Hub", inner)
    _y(0, YC - 0.05, YC + 0.05, 0.62, 0, "Hub Spacer", inner)
    box("Outside Spindle", -0.15625, 0.15625, -2.4, YC, -0.15625, 0.15625, steel)
    box("Inside Spindle", -0.15625, 0.15625, YC, 1.75 + 2.4, -0.15625, 0.15625, steel)
    # internal mechanism (shapes and places from the parts manual exploded view, sizes estimated)
    box("Hub Lever", -0.2, 1.1, YC - 0.05, YC + 0.05, 0.2, 0.55, inner)
    box("Hub Lever Spring", 0.9, 1.2, YC - 0.08, YC + 0.08, -0.6, 0.2, spring)
    box("Deadlocking Lever", EDGE + 1.9, EDGE + 2.4, YC - 0.05, YC + 0.05, ZLATCH - 0.1, ZL + 0.9, inner)
    box("Deadlocking Spring", EDGE + 2.4, EDGE + 2.55, YC - 0.08, YC + 0.08, ZL + 0.6, ZL + 1.0, spring)
    box("Auxiliary Lever", EDGE + 0.8, EDGE + 1.9, YC - 0.05, YC + 0.05, ZL + 0.85, ZL + 1.05, inner)
    box("Auxiliary Lever Spring", EDGE + 1.9, EDGE + 2.05, YC - 0.08, YC + 0.08, ZL + 1.05, ZL + 1.45, spring)
    box("Cylinder Latch Lever", -0.6, 0.6, YC - 0.05, YC + 0.05, ZCYL - 1.3, ZCYL - 0.85, inner)
    box("Cylinder Latch Lever Spring", 0.6, 0.75, YC - 0.08, YC + 0.08, ZCYL - 1.3, ZCYL - 0.9, spring)
    _y(0.0, YC + 0.06, YC + 0.12, 0.12, ZCYL - 1.05, "Retaining Ring", steel, 24)
    box("Toggle", 0.3, 0.9, YC - 0.08, YC + 0.08, ZL + 0.2, ZL + 0.9, inner)
    for i, z in enumerate((-0.9, -1.25)):
        box(f"Square Spacer {i}", 0.85, 1.15, YC - 0.15, YC + 0.15, z - 0.15, z + 0.15, inner)
        _y(0.6, YC - 0.25, YC + 0.25, 0.09, z, f"Return Spring {i}", spring, 16)
        _y(0.3, YC - 0.2, YC + 0.2, 0.06, z, f"Return Spring Spacer {i}", inner, 16)
    box("Stop", EDGE + 3.2, EDGE + 3.7, YC - 0.15, YC + 0.15, ZL + 1.4, ZL + 1.9, inner)
    cylinder("Stop Screw", 0.07, YC - 0.4, YC + 0.4, steel, 16, 'Y', (EDGE + 3.45, 0, ZL + 1.65))
    box("Cylinder Set Screw Bracket", EDGE + 0.15, EDGE + 0.45, YC - 0.3, YC + 0.3, ZCYL - 0.4, ZCYL + 0.4, inner)
    box("Align Bracket", EDGE + 0.15, EDGE + 1.2, YC - 0.3, YC + 0.3, ZL - 2.5, ZL - 2.3, inner)

    def cyl_set(side):
        if side == "out":
            _y(0, -0.25, 0.0, 0.75, ZCYL, "Cylinder Collar", fin)
            _y(0, 0.0, YC, 0.625, ZCYL, "Cylinder Body", fin)
            _y(0, -0.27, YC, 0.25, ZCYL, "Cylinder Plug", fin)
            box("Cylinder Keyway", -0.03, 0.03, -0.29, -0.2, ZCYL - 0.18, ZCYL + 0.18, dark)
        else:
            _y(0, 1.75, 2.0, 0.75, ZCYL, "Inside Cylinder Collar", fin)
            _y(0, YC, 1.75, 0.625, ZCYL, "Inside Cylinder Body", fin)
    if "A" in holes or "B" in holes:
        cyl_set("out")
    if "B" in holes:
        cyl_set("in")
    if "C" in holes or "D" in holes:
        _y(0, 1.75, 1.9, 0.6875, ZTURN, "Turn Rose", fin)
        _y(0, YC, 2.25, 0.12, ZTURN, "Turn Spindle", steel, 24)
        box("Turn Paddle", -0.6, 0.6, 1.95, 2.25, ZTURN - 0.17, ZTURN + 0.17, fin)
    if "D" in holes:
        _y(0, -0.15, 0.0, 0.6875, ZTURN, "Emergency Rose", fin)
    # strike in the frame rabbet (1/8 door clearance)
    sx = EDGE - 0.125
    st = box("Strike Plate", sx - 0.06, sx, YC - 0.625, YC + 0.625 + 1.125, ZL - 2.4375, ZL + 2.4375, steel)
    for i, z in enumerate((ZL + 2.0625, ZL - 2.0625)):
        cylinder(f"Strike Screw {i}", 0.11, sx - 0.1, sx + 0.02, steel, 24, 'X', (0, YC, z))

    for o in bpy.context.scene.objects:   # keyway is part of the plug
        if o.name == "Cylinder Keyway":
            o.name = "Cylinder Plug Keyway"
    used, missing = C.tag_parts(RULES, pn)
    if str(job.get("hand", "RH")).startswith("L"):
        for o in bpy.context.scene.objects:
            if o.type == "MESH":
                o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
    check = C.parts_check(MANUAL_ITEMS, used, missing)
    names = {o.name for o in bpy.context.scene.objects}
    pub = [
        ("Front height (T30600: 8)", 8.0, 0.02, {"kind": "size", "node": "Armor Front", "axis": "z"}),
        ("Front width (T30600: 1-1/4)", 1.25, 0.02, {"kind": "size", "node": "Armor Front", "axis": "y"}),
        ("Front screws apart (T30600: 7-1/4)", 7.25, 0.02, {"kind": "dist", "a": "Front Mount Screw 0", "b": "Front Mount Screw 1", "axis": "z"}),
        ("Lock centerline above lever (T30600: 1-1/2)", 1.5, 0.02, {"kind": "dist", "a": "Armor Front", "b": "Outside Spindle", "axis": "z"}),
        ("Cylinder above lever (T30600: 3-5/8)", 3.625, 0.02, {"kind": "dist", "a": "Cylinder Body", "b": "Outside Spindle", "axis": "z"}),
        ("Turnpiece above lever (T30600: 3-5/8 - 1-3/16)", 2.4375, 0.02, {"kind": "dist", "a": "Turn Rose", "b": "Outside Spindle", "axis": "z"}),
        ("Backset + latch throw (2-3/4 + 3/4)", 3.5, 0.02, {"kind": "reach_origin", "node": "Latchbolt", "axis": "x"}),
        ("Lock body fits mortise depth (T30600: 4-1/2)", 4.5, 0.0, {"kind": "extent", "node": "Case", "side": "max", "from": EDGE, "axis": "x", "cmp": "max"}),
        ("Lock body fits mortise height (T30600: 5-5/8)", 5.625, 0.0, {"kind": "size", "node": "Case", "axis": "z", "cmp": "max"}),
        ("Lock body fits mortise width (T30600 J: 1-1/16)", 1.0625, 0.0, {"kind": "span", "a": "Case", "b": "Case Cap", "axis": "y", "cmp": "max"}),
        ("Strike height (T30600: 4-7/8)", 4.875, 0.02, {"kind": "size", "node": "Strike Plate", "axis": "z"}),
        ("Strike screws apart (T30600: 4-1/8)", 4.125, 0.02, {"kind": "dist", "a": "Strike Screw 0", "b": "Strike Screw 1", "axis": "z"}),
    ]
    published = [dict(label=l, value=v, tol=t, measure=m) for l, v, t, m in pub if all(m[k] in names for k in ("node", "a", "b") if k in m)]
    lx = -1 if str(job.get("hand", "RH")).startswith("L") else 1
    return {
        "family": "lock_ml2000", "part_number": pn, "function": fn, "hand": job.get("hand", "RH"),
        "required_holes": holes or "lever only",
        "source": f"{TEMPLATE}; parts: {MANUAL}",
        "estimates": [
            "internal part shapes and places: from the parts manual exploded view, sizes estimated (the manual gives none)",
            "case 4-1/8 deep x 5-1/2 high x 13/16 thick: chosen to fit the template mortise (4-1/2 x 5-5/8 x 1-1/16)",
            "latchbolt 15/16 high, auxiliary latch above it: proportioned from the template drawing",
            "cylinder 1-1/4 dia with 1-1/2 collar; turnpiece rose 1-3/8: trim sizes are on separate templates",
            "parts list is the ML2051 table; other functions add or drop small levers (stop lever, turnpiece hub) not drawn",
            "LH is a mirror of RH",
        ],
        "published": published,
        "motions": {
            "lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 30]},
            "latch": {"type": "translate", "axis": [lx, 0, 0], "range_in": [0, 0.75]},
            **({"turn": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, ZTURN], "range_deg": [0, 90]}} if ("C" in holes or "D" in holes) else {}),
            **({"key": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, ZCYL], "range_deg": [0, 100]}} if ("A" in holes or "B" in holes) else {}),
        },
        "parts_check": check,
    }
