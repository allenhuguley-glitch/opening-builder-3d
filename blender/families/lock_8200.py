"""SARGENT 8200 mortise lock body, from the mortise-lockbody-creator skill (proven on 8205 Office/Entry, RH, 26D).

v03 script (12/15): the working parts drive each other; families/mortise_mech.py bakes the mechanism for the viewer and
checks the function's truth table and that no part passes through another (person's x-ray check, docs/MORTISE-LOCKS.md).

Runs the skill's script (lockbody_sargent_8205_v03.py) exactly as the skill says, then tags every part with its
item and part number from the 8200 Lockbody Parts Manual A4741 (07/2026), PDF page 4 / manual page 2
("8204, 8205, 8206, 8213, 8231, 8236, 8237, 8238"), and lists the template dimensions for the validators.
Lever trim is its own file (person's rule: inside/outside trim are separate files), so pair() is not called.

Frame (from the skill): inches, outside door face Y=0, door runs to Y=1.75, lever spindle at x=0, z=0.
RH seen from outside: lock edge -X, hinges +X. LH is the mirror.
"""
import math
import bpy
from mathutils import Matrix
from families import lockbody_common as C
from families import mortise_mech

MANUAL = "SARGENT 8200 Lockbody Parts Manual A4741 07/2026 (AADSS1014667), manual p.2"
TEMPLATE = "SARGENT template 7057 (8200 & 7800 door prep, rel. 09-May-19)"
STRIKE = "SARGENT ANSI curved lip strike template (AADSS1055593)"
CATALOG = "SARGENT 7800/8200 Series catalog (Functions & Descriptions, single cylinder without deadbolt)"

# Manual p.2 parts list: item, description, part number, qty, True or why it is not a modeled solid
MANUAL_ITEMS = [
    ("1", "Case Assembly (37 Multi-Function, Latchbolt)", "82-4174", 1, True),
    ("2", "Cap", "82-0024", 1, True),
    ("3", "Machine Screw (#8-32 x 7/16\")", "01-4402", 5, True),
    ("4", "Catch Screw", "01-9180", 1, True),
    ("5", "Toggle Spring", "82-0102", 1, True),
    ("6", "Guard Lever Spring", "82-0138", 1, True),
    ("7", "Cylinder Latch Lever (Classroom)", "82-0160", 1, True),
    ("8", "Spacer (Classroom)", "82-0171", 1, True),
    ("9", "Spring (Classroom)", "82-0161", 1, True),
    ("10", "Control Hub", "82-0168", 1, True),
    ("11", "Guard Bolt Assembly", "82-2029", 1, True),
    ("12", "Cap Hub", "82-0422", 1, True),
    ("13", "Case Hub", "82-0421", 1, True),
    ("14", "8200 Lock Body Label", "82-0640", 1, True),
    ("15", "Locking Piece Assembly", "82-3092", 1, True),
    ("16", "Latchbolt Assembly", "82-5263", 1, True),
    ("17", "Cylinder Retainer", "82-4172", 1, True),
    ("18", "Spacer (Hub)", "82-0120", 1, True),
    ("19", "Standard Grease", "01-0001", 1, "grease, not a solid part"),
    ("20", "Spring Cartridge Assembly", "82-2004", 1, True),
    ("21", "Guard Lever", "82-1665", 1, True),
    ("22", "Guardbolt Spring Assembly", "82-5434", 1, True),
]
M = MANUAL
NM = "not a separate item in A4741"
X_IN, X_OUT, Y_IN, Y_OUT = (-1.6, 0, 0), (2.0, 0, 0), (0, 2.2, 0), (0, -2.2, 0)
# name test, item, description, mfr p/n, explode (inches), motion, internal, source.  Longer names first.
RULES = [
    ("Cap Plate", "2", "Cap", "82-0024", (0, 3.0, 0), "", False, M),
    ("Cap Screw", "3", "Machine Screw #8-32 x 7/16", "01-4402", (0, 3.4, 0), "", False, M),
    ("Cap Hub", "12", "Cap Hub (inside lever)", "82-0422", (0, 2.0, 0), "lever", True, M),
    ("Case Hub", "13", "Case Hub (outside lever)", "82-0421", (0, -1.0, 0), "lever", True, M),
    ("Body Label", "14", "8200 Lock Body Label", "82-0640", (0, 3.0, 0), "", False, M),
    ("Catch Screw", "4", "Catch Screw", "01-9180", (0, 0, -1.5), "", True, M),
    ("Toggle Spring", "5", "Toggle Spring", "82-0102", (0, 1.2, -0.6), "", True, M),
    ("Guard Lever Spring", "6", "Guard Lever Spring", "82-0138", (0, 1.4, 0.4), "", True, M),
    ("Guard Lever", "21", "Guard Lever", "82-1665", (0, 1.0, 0.3), "", True, M),
    ("Cylinder Latch Lever", "7", "Cylinder Latch Lever (Classroom)", "82-0160", (0, 1.6, 0.6), "", True, M),
    ("Lever Spacer", "8", "Spacer (Classroom)", "82-0171", (0, 1.3, 0.6), "", True, M),
    ("Classroom Spring", "9", "Spring (Classroom)", "82-0161", (0, 1.45, 0.6), "", True, M),
    ("Control Hub", "10", "Control Hub", "82-0168", (0, 1.2, 0), "", True, M),
    ("Guard Bolt", "11", "Guard Bolt Assembly (auxiliary deadlatch)", "82-2029", X_IN, "", True, M),
    ("Guardbolt Spring", "22", "Guardbolt Spring Assembly", "82-5434", (-0.8, 0.8, 0), "", True, M),
    ("Guard Spring Stop", "22", "Guardbolt Spring Assembly", "82-5434", (-0.8, 0.8, 0), "", True, M),
    ("Locking Piece", "15", "Locking Piece Assembly", "82-3092", (0, 1.0, 0.2), "", True, M),
    ("Latchbolt", "16", "Latchbolt Assembly", "82-5263", X_IN, "latch", True, M),
    ("Latch Shaft", "16", "Latchbolt Assembly", "82-5263", X_IN, "latch", True, M),
    ("Latch Tail", "16", "Latchbolt Assembly", "82-5263", X_IN, "latch", True, M),
    ("Latch Spring", "16", "Latchbolt Assembly", "82-5263", X_IN, "latch", True, M),
    ("Cylinder Retainer", "17", "Cylinder Retainer", "82-4172", (-1.0, 0, 0.8), "", True, M),
    ("Hub Spacer", "18", "Spacer (Hub)", "82-0120", (0, 0.5, 0), "", True, M),
    ("Spring Cartridge Coil", "20", "Spring Cartridge Assembly", "82-2004", (0.8, 0.8, -0.4), "", True, M),
    ("Cartridge Pin", "20", "Spring Cartridge Assembly", "82-2004", (0.8, 0.8, -0.4), "", True, M),
    ("Cartridge Seat", "20", "Spring Cartridge Assembly", "82-2004", (0.8, 0.8, -0.4), "", True, M),
    (lambda n: n == "Case", "1", "Case Assembly (37 Multi-Function, Latchbolt)", "82-4174", (0, 0, 0), "", False, M),
    ("Lock Front", "1", "Case Assembly: lock front", "82-4174", (-1.2, 0, 0), "", False, M),
    ("Latch Seat", "1", "Case Assembly: latch spring seat (" + NM + ", shape estimated)", "82-4174", (0, 0.6, 0), "", True, M),
    ("Guard Pivot", "1", "Case Assembly: guard lever pivot pin (" + NM + ", estimated)", "82-4174", (0, 0.6, 0), "", True, M),
    ("Toggle Post", "1", "Case Assembly: toggle spring post (" + NM + ", estimated)", "82-4174", (0, 0.6, 0), "", True, M),
    ("Retainer Block", "1", "Case Assembly: cylinder retainer boss (" + NM + ", shape estimated)", "82-4174", (0, 0.6, 0), "", True, M),
    ("Locking Guide Pin", "1", "Case Assembly: locking piece guide pin (" + NM + ", estimated)", "82-4174", (0, 0.6, 0), "", True, M),
    # outside the lock body parts list
    ("Front Mount Screw", "F1", "Front mounting screw #12-24 x 3/4", "", (-2.0, 0, 0), "", False, TEMPLATE),
    ("Armor Front", "F2", "Armor front (" + NM + ")", "", (-2.4, 0, 0), "", False, "mortise-lockbody-creator skill"),
    ("Armor Screw", "F3", "Armor front screw (" + NM + ")", "", (-2.8, 0, 0), "", False, "mortise-lockbody-creator skill"),
    ("Outside Spindle", "T1", "Lever spindle, outside (with lever trim, " + NM + ")", "", (0, -3.5, 0), "lever", False, "mortise-lockbody-creator skill"),
    ("Inside Spindle", "T2", "Lever spindle, inside (with lever trim, " + NM + ")", "", (0, 4.0, 0), "lever", False, "mortise-lockbody-creator skill"),
    ("Cylinder Plug", "K1", "Mortise cylinder 1-1/8 (separate item): plug", "", (0, -3.0, 0), "key", False, TEMPLATE),
    ("Cylinder Cam", "K1", "Mortise cylinder 1-1/8 (separate item): cam", "", (0, -3.0, 0), "key", True, TEMPLATE),
    ("Cylinder Body", "K1", "Mortise cylinder 1-1/8 (separate item): body", "", (0, -3.0, 0), "", False, TEMPLATE),
    ("Cylinder Ring", "K2", "Cylinder collar", "", (0, -3.6, 0), "", False, TEMPLATE),
    ("Inside Cylinder Plug", "K5", "Inside mortise cylinder 1-1/8 (8238, -105 cam): plug", "", (0, 3.0, 0), "key", False, CATALOG),
    ("Inside Cylinder Cam", "K5", "Inside mortise cylinder 1-1/8 (8238, -105 cam): cam", "", (0, 3.0, 0), "key", True, CATALOG),
    ("Inside Cylinder Body", "K5", "Inside mortise cylinder 1-1/8 (8238): body", "", (0, 3.0, 0), "", False, CATALOG),
    ("Inside Cylinder Ring", "K6", "Inside cylinder collar", "", (0, 3.6, 0), "", False, CATALOG),
    ("Turn Rose", "K3", "Thumbturn rose 1-1/2 (inside trim)", "", (0, 3.0, 0), "", False, "template 7059B (skill)"),
    ("Turn Screw", "K3", "Thumbturn rose screw", "", (0, 3.3, 0), "", False, "template 7059B (skill)"),
    ("Turn Paddle", "K4", "Thumbturn (inside trim)", "", (0, 3.6, 0), "turn", False, "template 7059B (skill)"),
    ("Turn Spindle", "K4", "Thumbturn spindle", "", (0, 3.6, 0), "turn", True, "template 7059B (skill)"),
    ("Strike Plate", "S1", "ANSI curved lip strike 4-7/8 x 1-1/4", "", (-4.0, 0, 0), "", False, STRIKE),
    ("Strike Screw", "S2", "Strike screw #12-24 x 3/4", "", (-4.5, 0, 0), "", False, STRIKE),
]

# Functions whose lock body is the same 22-item case list (A4741 p.2). What differs is the trim and cylinders
# (catalog function descriptions): outside cylinder, inside cylinder, inside thumbturn, outside / inside lever trim.
FUNCTIONS = {
    "8204": dict(label="Storeroom or Closet (F07)", always_locked=True, cyl_out=True, cyl_in=False, turn=False, trim_out=True, trim_in=True,
                 does="key outside retracts latchbolt; outside trim locked at all times; inside trim always retracts"),
    "8205": dict(label="Office or Entry (F04)", lock_by_key=True, cyl_out=True, cyl_in=False, turn=True, trim_out=True, trim_in=True,
                 does="key outside retracts latchbolt and locks/unlocks outside trim; thumbturn inside locks/unlocks outside trim; inside trim always retracts"),
    "8206": dict(label="Storeroom or Service", cyl_out=True, cyl_in=False, turn=False, trim_out=False, trim_in=True,
                 does="no outside trim, cylinder only; key outside retracts latchbolt; inside trim always retracts"),
    "8213": dict(label="Exit Latch (F31)", cyl_out=False, cyl_in=False, turn=False, trim_out=False, trim_in=True,
                 does="no outside trim or cylinder; inside trim retracts latchbolt"),
    "8231": dict(label="Utility", always_locked=True, cyl_out=True, cyl_in=False, turn=False, trim_out=True, trim_in=False,
                 does="key outside retracts latchbolt; outside trim always locked; no inside trim or cylinder"),
    "8236": dict(label="Closet", lock_by_key=True, key_retracts=False, cyl_out=True, cyl_in=False, turn=False, trim_out=True, trim_in=False,
                 does="key locks and unlocks outside trim; no inside trim or cylinder"),
    "8237": dict(label="Classroom (F05)", lock_by_key=True, cyl_out=True, cyl_in=False, turn=False, trim_out=True, trim_in=True,
                 does="key outside retracts latchbolt and locks/unlocks outside trim; inside trim always retracts"),
    "8238": dict(label="Classroom Security Intruder Latchbolt (F32)", lock_by_key=True, cyl_out=True, cyl_in=True, turn=False, trim_out=True, trim_in=True,
                 does="key either side locks/unlocks outside trim and retracts latchbolt; inside trim always retracts (inside cylinder uses the special -105 cam)"),
}

PUBLISHED = [
    ("Armor front height (7057: 8.000)", 8.0, 0.02, {"kind": "size", "node": "Armor Front", "axis": "z"}),
    ("Front width (7057 dim A: 1.250)", 1.25, 0.02, {"kind": "size", "node": "Armor Front", "axis": "y"}),
    ("Front mounting screws apart (7057: 7-1/4)", 7.25, 0.02, {"kind": "dist", "a": "Front Mount Screw 0", "b": "Front Mount Screw 1", "axis": "z"}),
    ("Lock body centerline above lever (7057: 1.797)", 1.797, 0.02, {"kind": "dist", "a": "Armor Front", "b": "Outside Spindle", "axis": "z"}),
    ("Cylinder above lever (7057: 3-7/8)", 3.875, 0.02, {"kind": "dist", "a": "Cylinder Body", "b": "Outside Spindle", "axis": "z"}),
    ("Thumbturn above lever (7057: 2.469)", 2.469, 0.02, {"kind": "dist", "a": "Turn Rose", "b": "Outside Spindle", "axis": "z"}),
    ("Cylinder diameter (7057 hole 1-1/4, cylinder 1-1/8)", 1.125, 0.02, {"kind": "size", "node": "Cylinder Body", "axis": "x"}),
    ("Backset + latch throw (2-3/4 + 3/4)", 3.5, 0.02, {"kind": "reach_origin", "node": "Latchbolt", "axis": "x"}),
    ("Lock body fits mortise depth (7057 dim C: 4-1/8 max)", 4.125, 0.0, {"kind": "extent", "node": "Case", "side": "max", "from": -2.75, "axis": "x", "cmp": "max"}),
    ("Lock body fits mortise width (7057 dim B: 29/32 max)", 0.906, 0.0, {"kind": "span", "a": "Case", "b": "Cap Plate", "axis": "y", "cmp": "max"}),
    ("Lock body fits mortise height (7057 door cut: 6-1/2 max)", 6.5, 0.0, {"kind": "size", "node": "Case", "axis": "z", "cmp": "max"}),
    ("Strike centerline above lock front centerline (7057, strike: 3/8)", 0.375, 0.02, {"kind": "dist", "a": "Strike Plate", "b": "Armor Front", "axis": "z"}),
    ("Strike height (strike template: 4-7/8)", 4.875, 0.02, {"kind": "size", "node": "Strike Plate", "axis": "z"}),
    ("Strike screws apart (strike template: 4-1/8)", 4.125, 0.02, {"kind": "dist", "a": "Strike Screw 0", "b": "Strike Screw 1", "axis": "z"}),
    ("Strike lip from screw centers (strike template: 1-1/4)", 1.25, 0.02, {"kind": "extent", "node": "Strike Plate", "side": "max", "from": 0.875, "axis": "y"}),
]

ESTIMATES = [
    "internal part shapes have no published sizes: drawn from the parts manual exploded view (skill)",
    "case 4-3/32 deep x 5-31/32 high x 27/32 thick, latch 1\" high 11/32 below front center, guard bolt 1/2 projection: skill values (template A8399), fit checked against template 7057",
    "armor front screws 6-3/8 apart: skill value, not on template 7057",
    "guard bolt is shown held in by the strike (door closed), as the skill draws it",
    "no document gives it: how the internal parts touch (hub fingers on the latch tail lug, hub lug against the locking piece, control hub slot and locking piece pin, guard lever, cylinder latch lever pad and nose, spring seats). The parts manual draws the parts but gives no sizes or contact points; they are placed so the parts drive each other (docs/MORTISE-LOCKS.md)",
    "no document gives it: lever turn 30 deg, thumbturn 90 deg, key 30 deg to lock or unlock and 110 deg to retract the latch",
    "LH is a mirror of the skill's RH model",
]


def _apply_function(F, g):
    """Remove the trim-side parts the function does not have; add the inside cylinder for 8238."""
    drop = []
    if not F["cyl_out"]:
        drop += ["Cylinder Body", "Cylinder Ring", "Cylinder Plug", "Cylinder Cam"]
    if not F["turn"]:
        drop += ["Turn Rose", "Turn Screw", "Turn Paddle", "Turn Spindle"]
    if not F["trim_out"]:
        drop += ["Outside Spindle"]
    if not F["trim_in"]:
        drop += ["Inside Spindle"]
    if F["cyl_in"]:   # inside cylinder: the skill's outside cylinder mirrored through the door's mid-plane
        M = Matrix.Translation((0, 1.75 * 0.0254, 0)) @ Matrix.Scale(-1, 4, (0, 1, 0))
        for n in ("Cylinder Body", "Cylinder Ring", "Cylinder Plug", "Cylinder Cam"):
            src = bpy.data.objects[n]
            me = src.data.copy(); me.transform(src.matrix_world); me.transform(M); me.flip_normals()
            o = bpy.data.objects.new("Inside " + n, me); bpy.context.scene.collection.objects.link(o)
        # v02: a straight mirror put both cylinders in the same space (plugs overlapped 0.205"). Both cams have to work the one
        # cylinder latch lever (item 7), so the inside cylinder stops behind the outside cam's layer (y 1.225) and its cam is a
        # thin plate at y 1.20-1.225; the lever's pad is made thicker (to y 1.225) so either cam can push it.
        lo = 1.225
        for n in ("Inside Cylinder Body", "Inside Cylinder Plug"):
            g["boolean"](bpy.data.objects[n], g["box"]("clip", -1, 1, lo, 3.0, 2.5, 5.0, "26D"), "INTERSECT")
        bpy.data.objects.remove(bpy.data.objects["Inside Cylinder Cam"], do_unlink=True)
        g["prism"]("Inside Cylinder Cam", [(-0.09, 3.93), (0.09, 3.93), (0.07, 3.30), (-0.07, 3.30)], 1.20, lo, "Stainless")
        lev = bpy.data.objects["Cylinder Latch Lever"]
        g["boolean"](lev, g["prism"]("pad", [(0.40, 3.38), (0.88, 3.38), (0.88, 3.46), (0.46, 3.46)], 1.15, lo, "Internal"), "UNION")
        # when one key turns the lever, the other cam stays put: notch the lever arm where the idle outside cam tooth sits over
        # the lever's travel (lever frame = tooth turned back about the lever pivot, 0-40 deg)
        cx, cz = g["CP0"]; tooth = [(-0.08, 3.29), (0.08, 3.29), (0.08, 3.37), (-0.08, 3.37)]
        for a in range(0, 41, 2):
            t = math.radians(-a); c, s_ = math.cos(t), math.sin(t)
            pts = [(cx + (x - cx) * c - (z - cz) * s_, cz + (x - cx) * s_ + (z - cz) * c) for x, z in tooth]
            g["boolean"](lev, g["prism"]("notch", pts, 1.05, 1.20, "Internal"))
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH" and any(o.name.startswith(d) for d in drop):
            bpy.data.objects.remove(o, do_unlink=True)


def build(job):
    fn = str(job.get("function", "8205"))
    if fn not in FUNCTIONS:
        raise ValueError(f"{fn} is not built yet. Built: {', '.join(FUNCTIONS)} (same A4741 p.2 lock body). Others need their parts manual page.")
    F = FUNCTIONS[fn]
    pn = job.get("part_number", "")
    g, _root, _G = C.run_skill(C.SKILL_8205_V3)
    mounts = C.flatten("Sargent_8205_RH")
    _apply_function(F, g)
    if not F["turn"]:
        mounts.pop("Turn", None)
    if F["cyl_in"]:
        mounts["CylinderInside"] = [0.0, 1.75, 3.875]
    if not F["cyl_out"]:
        mounts.pop("Cylinder", None)
    repaired = C.repair()
    C.set_finish(job.get("finish", "US26D"))
    used, missing = C.tag_parts(RULES, pn)
    if str(job.get("hand", "RH")).startswith("L"):
        S = Matrix.Scale(-1, 4, (1, 0, 0))
        for o in bpy.context.scene.objects:
            if o.type == "MESH":
                o.matrix_world = S @ o.matrix_world @ S
                o.data.transform(S); o.data.flip_normals()
        mounts = {k: [-v[0], v[1], v[2]] for k, v in mounts.items()}
    MECH = dict(g["MECH"])
    if F.get("always_locked"):   # the locking piece stays down beside the case hub lug: pose it there and leave it fixed
        P1 = mortise_mech.solve(g["MECH_GEOM"], F)
        locked = {k: v for k, v in MECH.items() if v[0] == "lock"}
        mortise_mech.apply_pose(mortise_mech.bake(locked, P1, g["MECH_L0"]), {"lock": 1.0})
        MECH = {k: v for k, v in MECH.items() if v[0] != "lock"}
    allow = [("Toggle Spring", "Toggle Post"), ("Toggle Spring", "Locking Piece"), ("Latch Spring", "Latch Seat"), ("Guard Bolt", "Strike"), ("Guard Lever", "Guard Pivot"),
             ("Latch Spring", "Latchbolt"), ("Guardbolt Spring", "Guard Spring Stop"), ("Guardbolt Spring", "Guard Bolt Tail"),
             ("Spring Cartridge Coil", "Cartridge Seat"), ("Spring Cartridge Coil", "Cartridge Pin"),
             ("Guard Lever Spring", "Guard Lever"), ("Classroom Spring", "Lever Spacer"), ("Classroom Spring", "Cylinder Latch Lever")]
    mech = mortise_mech.build_mech(MECH, g["MECH_GEOM"], g["MECH_L0"], F, allow)
    if str(job.get("hand", "RH")).startswith("L"):
        mortise_mech.mirror_x(mech)
    check = C.parts_check(MANUAL_ITEMS, used, missing)
    names = {o.name for o in bpy.context.scene.objects}
    ref = "Outside Spindle" if "Outside Spindle" in names else "Inside Spindle"
    published = []
    for l, v, t, m in PUBLISHED:
        m = {k: (ref if val == "Outside Spindle" else val) for k, val in m.items()}
        if all(m[k] in names for k in ("node", "a", "b") if k in m):
            published.append(dict(label=l, value=v, tol=t, measure=m))
    est = list(ESTIMATES)
    if not (F["trim_out"] and F["trim_in"]):
        est.append("one-side trim: the Trim One Side Kit is chosen by the trim (82-3208 for CO, CR, LN, O, TO and TR roses; 82-3209 for CE, LE1 and TE escutcheons; 82-4611 for all trim except PT or FE), so it belongs with the trim and is not drawn on this body-only model (install instructions A7772-8, MDI 1055246 p.2)")
    if F["cyl_in"]:
        est.append("not read yet: two #41 (1-1/8) cylinders must fit the 1-3/4 door (A7772-8, MDI 1055246 p.2: #41 is standard for single and double cylinder functions); the model's cylinders are not both 1-1/8 deep. Inside cylinder drawn as the skill's outside cylinder mirrored and cut short at y 1.225 so it does not fill the outside cylinder's space; its -105 cam (catalog) is a thin plate at y 1.20-1.225 beside the outside cam, the cylinder latch lever pad is thickened to reach it, and the lever arm is notched where the idle outside cam tooth sits (cylinder length and cam shape not in A4741 p.2)")
    lx = -1 if str(job.get("hand", "RH")).startswith("L") else 1
    return {
        "family": "lock_8200", "part_number": pn, "function": fn, "function_label": F["label"], "function_does": F["does"], "hand": job.get("hand", "RH"),
        "trim": {"outside": F["trim_out"], "inside": F["trim_in"]},
        "source": f"mortise-lockbody-creator skill, script lockbody_sargent_8205_v03.py; parts: {MANUAL}; dimensions: {TEMPLATE}; {STRIKE}; function: {CATALOG}",
        "estimates": est,
        "published": published,
        # every motion runs through the mortise mechanism (mech): the viewer turns these inputs into part poses
        "motions": {k: {"type": "mech", "axis": [0, 1, 0], ("range_in" if k == "guard" else "range_deg"): v["range"]}
                    for k, v in mech["inputs"].items()},
        "mech": mech,
        "mounts": mounts,
        "repaired_meshes": repaired,
        "parts_check": check,
    }
