"""Corbin Russwin ML2000 mortise lock body (latchbolt case, functions without a deadbolt).

Dimensions from template T30600-13 (12/23, MDI 1059160) sheet 1 (also in T30600-11):
  backset 2-3/4; front 8 x 1-1/4, front screws 7-1/4 apart; lock (front) centerline 1-1/2 above the lever;
  latchbolt centerline 7/32 below the lock centerline; cylinder 3-5/8 above the lever (1-5/16 hole);
  turnpiece 1-3/16 below the cylinder (5/8 hole); lever hole 7/8 with two 3/8 trim holes 3/4 above and below;
  mortise 4-1/2 deep (wood door), 5-5/8 high; strike 4-7/8 x 1-1/4, screws 4-1/8 apart, 1-1/8 lip (1-3/4 door);
  required holes per function (A outside cylinder, B cylinder thru, C turn inside, D turn thru / emergency outside).
Parts and part numbers: ML2000 Parts Manual 45556-11/26 (MDI 1048101), ML2051 Entrance or Office table p.26 and
exploded view p.27; armored front 681F31, strike 236L72018 and mounting packet 429F41 from the same table.
Function (ML2051, F04): catalog MDI 1006326 p.6 -- latchbolt by lever either side unless the outside lever is locked by
the toggle-action stop; latchbolt by key when the outside lever is locked; auxiliary latch deadlocks the latchbolt;
inside lever always free.

v02 (12/15): the working parts drive each other like the Sargent 8200 bodies (families/mortise_mech.py: truth table +
x-ray collision check). Person 12/15: the mortise internals are NOT exact; they are drawn "similarly for now" and will be
redone from the person's photos of real mortise locks (docs/MORTISE-LOCKS.md). Every internal size and contact point is
labeled "no document gives it".
Frame (as lock_8200): inches, outside door face Y=0, door to Y=1.75, lever spindle x=z=0; RH seen from outside:
lock edge -X (door edge at x=-2.75), hinges +X. LH is the mirror.
"""
import math
from mathutils import Matrix
import bpy
from obm_core import mat, finish_mat, prism, box, cylinder, revolve, bevel, boolean, tag
from families import lockbody_common as C
from families import mortise_mech
from families.closer_lib import join

MANUAL = "Corbin Russwin ML2000 Parts Manual 45556-11/26 (MDI 1048101), ML2051 table p.26, exploded view p.27"
TEMPLATE = "Corbin Russwin template T30600-13 12/23 (MDI 1059160) sheet 1"
CATALOG = "Corbin Russwin ML2000 catalog (MDI 1006326) p.6 (ML2051 function), p.3 (3/4 latch throw)"

# required holes from the template table: A outside cylinder, B cylinder thru, C turn inside only, D turn thru
HOLES = {
    "ML2002": "B", "ML2003": "A", "ML2010": "", "ML2020": "D", "ML2032": "B", "ML2042": "B", "ML2051": "A", "ML2052": "B",
    "ML2053": "AC", "ML2054": "AC", "ML2055": "A", "ML2056": "A", "ML2057": "A", "ML2058": "AC", "ML2059": "A", "ML2060": "D",
    "ML2072": "B", "ML2073": "A", "ML2080": "", "ML2090": "",
}
DEADBOLT = ["ML2011", "ML2012", "ML2013", "ML2017", "ML2022", "ML2024", "ML2029", "ML2030", "ML2048", "ML2049", "ML2062",
            "ML2065", "ML2067", "ML2068", "ML2069", "ML2075", "ML2082", "ML2087", "ML2092"]

# ML2051 parts table, MDI 1048101 p.26 (exploded view p.27): item, description, part number, qty, True or why it is not a separate solid
MANUAL_ITEMS = [
    ("1", "Case & Front SA, Standard", "820F268", 1, True), ("2", "Cap, Case Standard", "700F278", 1, True),
    ("4", "Hub (Cap Side), Lever", "820F068", 1, True), ("5", "Hub (Case Side), Lever", "820F078", 1, True),
    ("6", "Stop", "853F497", 1, True), ("9", "Latchbolt Sub-Assembly, Standard", "864F107", 1, True),
    ("12", "Lever, Deadlocking", "602F198", 1, True), ("13", "Spring, Deadlocking Spring", "700F907", 1, True),
    ("14", "Latch, Auxiliary", "403F677", 1, True), ("15", "Lever, Auxiliary", "678F548", 1, True),
    ("16", "Spring, Auxiliary Lever", "678F677", 1, True), ("17", "Lever, Hub Assembly", "820F008", 1, True),
    ("20", "Spring, Hub Lever", "820F048", 1, True), ("21", "Lever, Cylinder Latch Lever", "701F748", 1, True),
    ("23", "Ring, Retaining", "436F177", 1, True), ("25", "Toggle", "851F617", 1, True),
    ("26", "Spring, Toggle", "857F478", 1, True),
    ("28", "Spacer, Square", "466F229", 2, True), ("29", "Spring, Lever Return", "404F858", 2, True),
    ("30", "Bracket, Cylinder Set Screw", "402F738", 1, True), ("31", "Bracket, Align", "404F868", 1, True),
    ("34", "Screw, FHUM-PH-TITE #8-32 x 3/8", "684F188", 4, True), ("35", "Spacer, Hub (Lever)", "684F119", 1, True),
    ("36", "Spacer, Lever Return Spring", "684F129", 1, True), ("37", "Screw, Stop", "684F067", 1, True),
    ("44", "Spring, Cylinder Latch Lever", "700F957", 1, True),
]
M, T = MANUAL, TEMPLATE
XI = (-1.6, 0, 0)
RULES = [  # name test, item, description, p/n, explode, motion, internal, source (longer names first)
    ("Case Cap Screw", "34", "Screw, FHUM-PH-TITE #8-32 x 3/8", "684F188", (0, 3.4, 0), "", False, M),
    ("Case Cap", "2", "Cap, Case Standard", "700F278", (0, 3.0, 0), "", False, M),
    ("Cap Hub", "4", "Hub (Cap Side), Lever", "820F068", (0, 2.4, 0), "lever", True, M),
    ("Case Hub", "5", "Hub (Case Side), Lever", "820F078", (0, -1.0, 0), "lever", True, M),
    ("Hub Spacer", "35", "Spacer, Hub (Lever)", "684F119", (0, 1.9, 0), "", True, M),
    ("Stop Screw", "37", "Screw, Stop", "684F067", (-0.6, 1.6, 0.8), "", True, M),
    ("Stop", "6", "Stop (toggle-action stop)", "853F497", (-1.4, 0, 0.8), "", True, M),
    ("Latchbolt", "9", "Latchbolt Sub-Assembly, Standard", "864F107", XI, "latch", True, M),
    ("Latch Tail", "9", "Latchbolt Sub-Assembly, Standard", "864F107", XI, "latch", True, M),
    ("Deadlocking Spring", "13", "Spring, Deadlocking Spring", "700F907", (-0.6, 1.8, 0.5), "", True, M),
    ("Deadlocking Lever", "12", "Lever, Deadlocking", "602F198", (-0.6, 1.5, 0.5), "", True, M),
    ("Auxiliary Latch", "14", "Latch, Auxiliary", "403F677", XI, "", True, M),
    ("Auxiliary Lever Spring", "16", "Spring, Auxiliary Lever", "678F677", (-0.4, 1.5, 0.9), "", True, M),
    ("Auxiliary Lever", "15", "Lever, Auxiliary", "678F548", (-0.4, 1.3, 0.9), "", True, M),
    ("Hub Lever Spring", "20", "Spring, Hub Lever", "820F048", (-0.4, 1.5, 0), "", True, M),
    ("Hub Lever", "17", "Lever, Hub Assembly", "820F008", (0, 1.4, 0), "lever", True, M),
    ("Cylinder Latch Lever Spring", "44", "Spring, Cylinder Latch Lever", "700F957", (0.4, 2.2, 1.0), "", True, M),
    ("Cylinder Latch Lever", "21", "Lever, Cylinder Latch Lever", "701F748", (0, 1.8, 1.0), "", True, M),
    ("Retaining Ring", "23", "Ring, Retaining", "436F177", (0, 2.4, 1.0), "", True, M),
    ("Toggle Spring", "26", "Spring, Toggle", "857F478", (0.6, 1.6, 0.4), "", True, M),
    ("Toggle", "25", "Toggle", "851F617", (0.6, 1.2, 0.4), "", True, M),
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
    ("Cylinder Cam", "K1", "Mortise cylinder (separate item): cam", "", (0, -3.0, 0), "key", True, T),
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
# planes through the case (Y), all "no document gives it" (drawn like the 8200 bodies, person 12/15):
YB0, YB1 = YC - 0.406, YC - 0.346          # case back plate
P3 = (YC - 0.34, YC - 0.14)                # case hub lug, toggle, cylinder cam, cylinder latch lever pad
YA = P3[0] + 0.05                          # top of the cylinder cam arm layer (the pad starts 0.01 above it)
P2 = (YC - 0.12, YC + 0.06)                # hub lever, deadlocking lever, latch tail shoulder, cylinder latch lever arm
P1 = (YC + 0.08, YC + 0.30)                # latch tail bar and ear, cylinder latch lever down-bar
YK0, YK1 = YC + 0.32, YC + 0.406           # case cap
CLP = (-0.40, 3.00)                        # cylinder latch lever pivot
PADZ = 3.22                                # cylinder latch lever pad / arm underside
PADX1 = 0.80                               # pad right end (the key cam tip stays under the pad to full latch travel)
PADGAP = 0.012                             # pad face drawn 0.012 above the contact line: the solve (mortise_mech) lets the tooth reach 0.012 past it
DLP = (-2.30, 1.84)                        # deadlocking lever pivot

# ML2051 (F04), catalog MDI 1006326 p.6. The toggle-action stop is the locking input ("turn" 0..1 = stop pushed).
FUNCTIONS = {
    "ML2051": dict(label="Entrance or Office (F04)", trim_out=True, trim_in=True, turn=True, cyl_out=True, cyl_in=False,
                   lock_by_key=False, key_retracts=True,
                   does="latchbolt by lever either side unless the outside lever is locked by the toggle-action stop; "
                        "latchbolt by key when the outside lever is locked; auxiliary latch deadlocks the latchbolt; inside lever always free"),
}
TOGGLE_DROP = 0.45
MECH = {
    "Case Hub": ("hub_out", "rot", (0, 0), 1.0), "Outside Spindle": ("hub_out", "rot", (0, 0), 1.0),
    "Cap Hub": ("hub_in", "rot", (0, 0), 1.0), "Inside Spindle": ("hub_in", "rot", (0, 0), 1.0),
    "Hub Lever": ("hub_max", "rot", (0, 0), 1.0),
    "Latchbolt": ("retract", "slide", (0.75, 0, 0)), "Latch Tail": ("retract", "slide", (0.75, 0, 0)),
    "Toggle": ("lock", "slidef", lambda L: (0, 0, -TOGGLE_DROP * L)),
    "Stop": ("lock", "slide", (0.10, 0, 0)),
    "Cylinder Plug": ("key", "rot", (0, ZCYL), -1.0), "Cylinder Plug Keyway": ("key", "rot", (0, ZCYL), -1.0),
    "Cylinder Cam": ("key", "rot", (0, ZCYL), -1.0),
    "Cylinder Latch Lever": ("keylever", "rot", CLP, -1.0),
    "Auxiliary Latch": ("door", "slide", (-0.375, 0, 0)), "Auxiliary Lever": ("door", "slide", (-0.375, 0, 0)),
    "Deadlocking Lever": ("deadlock", "rotf", DLP, lambda v: -10.0 * (1 - v)),
}
MECH_GEOM = {
    "lever_max": 30.0, "turn_deg": 1.0, "key_lock": 30.0, "key_max": 110.0, "throw": 0.75,
    "hub_finger": (0.12, 1.85), "hub_lug_face": 0.25,                      # hub lever top corner, latch tail lug face x
    "stop_face": 0.30, "hub_stop_corners": [(0.25, 0.55), (0.25, 0.80)],   # toggle face x, case hub lug corners
    "cam_tip": 0.55, "cam_half_width": 0.06, "lever_pivot": CLP, "lever_pad": ((0.42, PADZ), (PADX1, PADZ)),
    "lever_nose": (-0.62, 1.45), "tail_ear_face": -0.60, "trip": 0.04, "cyl_z": ZCYL,
    "roles": {"Guard Lever": "Deadlocking Lever", "Guard Bolt": "Auxiliary Latch", "Locking Piece": "Toggle", "Control Hub": "Stop"},
    "lock_word": "toggle stop", "turn_label": "Toggle stop pushed (0-1)",
}
ALLOW = [("Cylinder Plug", "Cylinder Body"), ("Cylinder Plug", "Cylinder Collar"), ("Auxiliary Latch", "Strike"),
         ("Deadlocking Spring", "Deadlocking Lever"), ("Auxiliary Lever Spring", "Auxiliary Lever"),
         ("Hub Lever Spring", "Hub Lever"), ("Cylinder Latch Lever Spring", "Cylinder Latch Lever"),
         ("Retaining Ring", "Cylinder Latch Lever"), ("Toggle Spring", "Toggle"), ("Stop Screw", "Stop")]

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

    def ring(name, r0, r1, y0, y1, x, z, m, seg=48):
        return revolve([(r0, y0), (r1, y0), (r1, y1), (r0, y1)], name, m, seg, 'Y', (x, 0, z))

    def fuse(parts, name):   # one closed solid (watertight check): boolean union, not a mesh join
        base = parts[0]
        for o in parts[1:]:
            boolean(base, o, "UNION")
        base.name = base.data.name = name
        return base

    def cut(o, *boxes):
        for bx in boxes:
            boolean(o, box("cutter", *bx, zinc), "DIFFERENCE")
        return o

    # front windows: latchbolt, auxiliary latch, toggle-action stop (no document gives the window sizes)
    WIN = [(ZLATCH - 0.49, ZLATCH + 0.49, 0.33), (2.03, 2.37, 0.22), (2.48, 2.92, 0.17)]
    def front_cut(o, x0, x1):
        return cut(o, *[(x0 - 0.01, x1 + 0.01, YC - w, YC + w, z0, z1) for z0, z1, w in WIN])

    # front, case (hollow tray: back plate + walls), cap
    af = box("Armor Front", EDGE - 0.11, EDGE, YC - 0.625, YC + 0.625, ZL - 4, ZL + 4, fin); bevel(af, 0.03, 2)
    front_cut(af, EDGE - 0.11, EDGE)
    front_cut(box("Lock Front", EDGE, EDGE + 0.11, YC - 0.625, YC + 0.625, ZL - 4, ZL + 4, zinc), EDGE, EDGE + 0.11)
    X0, X1, Z0, Z1, W = EDGE + 0.11, EDGE + 4.125, ZL - 2.75, ZL + 2.75, 0.06
    back = box("Case", X0, X1, YB0, YB1, Z0, Z1, zinc)
    boolean(back, cylinder("cutter", 0.57, YB0 - 0.05, YB1 + 0.05, zinc, 64, 'Y', (0, 0, 0)), 'DIFFERENCE')
    boolean(back, cylinder("cutter", 0.18, YB0 - 0.05, YB1 + 0.05, zinc, 48, 'Y', (0, 0, ZCYL)), 'DIFFERENCE')
    walls = [box("w", X0, X1, YB1, YK0, Z0, Z0 + W, zinc), box("w", X0, X1, YB1, YK0, Z1 - W, Z1, zinc),
             box("w", X1 - W, X1, YB1, YK0, Z0 + W, Z1 - W, zinc)]
    edges = [Z0 + W] + [v for z0, z1, _ in WIN for v in (z0, z1)] + [Z1 - W]
    for z0, z1 in zip(edges[::2], edges[1::2]):
        walls.append(box("w", X0, X0 + W, YB1, YK0, z0, z1, zinc))
    case = fuse([back] + walls, "Case")
    cap = box("Case Cap", X0, X1, YK0, YK1, Z0, Z1, zinc)
    boolean(cap, cylinder("cutter", 0.57, YK0 - 0.05, YK1 + 0.05, zinc, 64, 'Y', (0, 0, 0)), 'DIFFERENCE')
    boolean(cap, cylinder("cutter", 0.64, YK0 - 0.05, YK1 + 0.05, zinc, 64, 'Y', (0, 0, ZCYL)), 'DIFFERENCE')
    for i, z in enumerate((ZL + 3.625, ZL - 3.625)):
        cylinder(f"Front Mount Screw {i}", 0.11, EDGE - 0.14, EDGE + 0.6, steel, 24, 'X', (0, YC, z))
    for i, z in enumerate((ZL + 2.9, ZL - 2.9)):
        cylinder(f"Armor Front Screw {i}", 0.08, EDGE - 0.13, EDGE + 0.1, steel, 24, 'X', (0, YC, z))
    for i, (x, z) in enumerate([(EDGE + 0.6, ZL + 2.3), (EDGE + 3.7, ZL + 2.3), (EDGE + 0.6, ZL - 2.3), (EDGE + 3.7, ZL - 2.3)]):
        _y(x, YK1, YK1 + 0.034, 0.13, z, f"Case Cap Screw {i}", steel, 24)

    # latchbolt (3/4 throw, beveled face toward the strike side); tail: bar (P1), ear the cylinder latch lever pushes,
    # lug the hub lever pushes, shoulder the deadlocking lever blocks
    lb = prism([(EDGE - 0.75, 0.0), (EDGE - 0.75 + 0.42, 0.62), (EDGE + 0.55, 0.62), (EDGE + 0.55, 0.0)], ZLATCH - 0.47, ZLATCH + 0.47, steel, "Latchbolt")
    lb.data.transform(Matrix.Translation((0, (YC - 0.31) * 0.0254, 0)))
    YT = P2[1] + 0.01
    join([box("t", EDGE + 0.55, 0.45, YT, P1[1], 1.161, 1.401, inner),
          box("t", -0.60, -0.45, P1[0], P1[1], 1.38, 1.75, inner),
          box("t", 0.25, 0.45, P2[0], P1[1], 1.30, 1.90, inner),
          box("t", -1.45, -1.30, P2[0], YT + 0.005, 1.161, 1.60, inner)], "Latch Tail")
    # auxiliary latch (held in by the strike, door closed) and its lever, deadlocking lever + tooth
    box("Auxiliary Latch", EDGE - 0.02, -1.75, YC - 0.2, YC + 0.2, 2.05, 2.35, steel)
    box("Auxiliary Lever", -1.75, -1.35, YC - 0.2, YC + 0.2, 2.10, 2.30, inner)
    box("Auxiliary Lever Spring", -1.33, -1.15, YC - 0.08, YC + 0.08, 2.12, 2.28, spring)
    join([box("d", DLP[0], -1.10, P2[0], P2[1], 1.78, 1.90, inner), box("d", -1.26, -1.10, P2[0], P2[1], 1.44, 1.80, inner)], "Deadlocking Lever")
    box("Deadlocking Spring", -2.20, -2.05, P2[0] + 0.03, P2[1] - 0.03, 1.90, 2.02, spring)
    # hubs, hub spacer, hub lever, lever spindles (shortened to end inside their hubs)
    join([_y(0, YB0, P3[1], 0.56, 0, "h", inner), box("h", 0.05, 0.25, P3[0], P3[1], 0.50, 0.80, inner)], "Case Hub")
    _y(0, P1[0], YK1, 0.56, 0, "Cap Hub", inner)
    ring("Hub Spacer", 0.30, 0.45, P3[1], P2[0], 0, 0, inner)
    join([ring("l", 0.30, 0.50, P2[0], P2[1], 0, 0, inner), box("l", -0.12, 0.12, P2[0], P2[1], 0.45, 1.85, inner)], "Hub Lever")
    box("Hub Lever Spring", -0.50, -0.30, P2[0] + 0.03, P2[1] - 0.03, 1.70, 2.00, spring)
    box("Outside Spindle", -0.15625, 0.15625, -2.4, YC - 0.16, -0.15625, 0.15625, steel)
    box("Inside Spindle", -0.15625, 0.15625, YC + 0.10, 1.75 + 2.4, -0.15625, 0.15625, steel)
    # toggle (locks the case hub lug) pushed by the toggle-action stop in the front; toggle spring above it
    box("Toggle", 0.30, 0.60, P3[0], P3[1], 0.95, 1.35, inner)
    box("Toggle Spring", 0.38, 0.52, P3[0] + 0.03, P3[1] - 0.03, 1.35, 1.75, spring)
    box("Stop", EDGE - 0.04, EDGE + 0.50, YC - 0.15, YC + 0.15, 2.50, 2.90, inner)
    cylinder("Stop Screw", 0.07, YC - 0.3, YC + 0.3, steel, 16, 'Y', (EDGE + 0.30, 0, 3.05))
    # cylinder latch lever: pad (P3) the key cam lifts, arm (P2), web, down-bar (P1) whose nose pushes the latch tail ear
    join([box("c", 0.42, PADX1, YA + 0.01, P2[0], PADZ + PADGAP, PADZ + 0.08, inner), box("c", -0.48, PADX1, P2[0], P2[1], PADZ, PADZ + 0.08, inner),
          box("c", -0.72, -0.32, P2[0], P1[1], 2.92, PADZ + 0.08, inner), box("c", -0.72, -0.62, P1[0], P1[1], 1.45, 2.92, inner)],
         "Cylinder Latch Lever")
    box("Cylinder Latch Lever Spring", -0.25, -0.05, P2[0] + 0.03, P2[1] - 0.03, PADZ + 0.10, PADZ + 0.28, spring)
    ring("Retaining Ring", 0.04, 0.10, P1[1], YK0, CLP[0], CLP[1], steel, 24)
    for i, z in enumerate((-0.55, -0.95)):
        box(f"Square Spacer {i}", 0.85, 1.15, YC - 0.15, YC + 0.15, z - 0.15, z + 0.15, inner)
        _y(0.6, YC - 0.25, YC + 0.25, 0.09, z, f"Return Spring {i}", spring, 16)
    _y(0.3, YC - 0.2, YC + 0.2, 0.06, -0.75, "Return Spring Spacer", inner, 16)
    box("Cylinder Set Screw Bracket", -2.55, -2.45, YC - 0.3, YC + 0.3, 3.30, 3.95, inner)
    box("Align Bracket", -2.55, -1.55, YC - 0.3, YC + 0.3, -1.15, -0.95, inner)

    def cyl_set(side):
        if side == "out":
            _y(0, -0.25, 0.0, 0.75, ZCYL, "Cylinder Collar", fin)
            _y(0, 0.0, YB0, 0.625, ZCYL, "Cylinder Body", fin)
            _y(0, -0.27, YB0, 0.25, ZCYL, "Cylinder Plug", fin)
            box("Cylinder Keyway", -0.03, 0.03, -0.29, -0.2, ZCYL - 0.18, ZCYL + 0.18, dark)
            # cam like the 8200 v04 cam: a thin arm in its own layer (YA) behind the pad, only the tooth at its tip reaches the pad's layer
            fuse([_y(0, YB0, YA, 0.15, ZCYL, "k", inner), box("k", -0.06, 0.06, P3[0], YA, ZCYL - 0.55, ZCYL, inner),
                  box("k", -0.06, 0.06, P3[0], P3[1], ZCYL - 0.55, ZCYL - 0.49, inner)], "Cylinder Cam")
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
    cut(st, (sx - 0.1, sx + 0.05, YC - 0.35, YC + 0.35, ZLATCH - 0.5, ZLATCH + 0.5))   # latchbolt opening
    for i, z in enumerate((ZL + 2.0625, ZL - 2.0625)):
        cylinder(f"Strike Screw {i}", 0.11, sx - 0.1, sx + 0.02, steel, 24, 'X', (0, YC, z))

    for o in bpy.context.scene.objects:   # keyway is part of the plug
        if o.name == "Cylinder Keyway":
            o.name = "Cylinder Plug Keyway"
    used, missing = C.tag_parts(RULES, pn)
    LH = str(job.get("hand", "RH")).startswith("L")
    F = FUNCTIONS.get(fn)
    mech = mortise_mech.build_mech(MECH, MECH_GEOM, {}, F, ALLOW) if F else None   # on the RH geometry, before any mirror
    if LH:
        for o in bpy.context.scene.objects:
            if o.type == "MESH":
                o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
        if mech:
            mortise_mech.mirror_x(mech)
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
        "source": f"{TEMPLATE}; parts: {MANUAL}; function and throw: {CATALOG}",
        "estimates": [
            "no document gives it: internal part shapes, sizes and contact points (hub lever finger on the latch tail lug, case hub lug against the toggle, "
            "deadlocking lever tooth on the latch tail shoulder, key cam on the cylinder latch lever pad, its nose on the latch tail ear). Parts and "
            "their order are from the parts manual table and exploded view (MDI 1048101 p.26-27), which give no sizes; drawn like the Sargent 8200 bodies "
            "so the parts drive each other. Person 12/15: NOT exact, to be redone from the person's photos of real mortise locks (docs/MORTISE-LOCKS.md)",
            "no document gives it: lever turn 30 deg, key 110 deg max to retract the latch, toggle-action stop travel 0.10",
            "no document gives it: case 4-1/8 deep x 5-1/2 high x 13/16 thick, chosen to fit the template mortise (4-1/2 x 5-5/8 x 1-1/16)",
            "no document gives it: latchbolt 15/16 high, auxiliary latch above it, front windows, proportioned from the template drawing",
            "not read yet: cylinder 1-1/4 dia with 1-1/2 collar, body ending at the case back. Read 12/15: ML2051 takes CR1000-118-A01, a 1-1/8 cylinder (catalog MDI 1006326 p.73; parts manual MDI 1048101 p.78), collar 253F97 for sectional trim on a 1-3/4 door (MDI 1048101 p.80); no document read gives the diameter or collar size, and the drawn cylinder is not 1-1/8 long yet. Turnpiece rose 1-3/8 (trim template)",
            "parts list is the ML2051 table; other functions add or drop small levers (stop lever, turnpiece hub) not drawn, and have no mechanism yet",
            "LH is a mirror of RH",
        ],
        "published": published,
        **({"function_label": F["label"], "function_does": F["does"],
            "motions": {k: {"type": "mech", "axis": [0, 1, 0], ("range_in" if k == "guard" else "range_deg"): v["range"]}
                        for k, v in mech["inputs"].items()},
            "mech": mech} if mech else {"motions": {
            "lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 30]},
            "latch": {"type": "translate", "axis": [lx, 0, 0], "range_in": [0, 0.75]},
            **({"turn": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, ZTURN], "range_deg": [0, 90]}} if ("C" in holes or "D" in holes) else {}),
            **({"key": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, ZCYL], "range_deg": [0, 100]}} if ("A" in holes or "B" in holes) else {}),
        }}),
        "parts_check": check,
    }
