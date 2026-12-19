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
    ("Cap Hex Stud", "1", "Case Assembly: hex stud on the cap face (drawn on catalog 90115 p.6)", "82-4174", (0, 3.0, 0), "", False, M),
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
    ("Cylinder head diameter (cylinder catalog 90106 p.7: 1-11/32; 1-1/8 is the #41 length under the head, 7057 hole 1-1/4)", 1.344, 0.01, {"kind": "size", "node": "Cylinder Body", "axis": "x"}),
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
    "no document gives it: cylinder collar 0.325 thick (spring collar), set so the #41 cylinder's cam lands at the case middle; the cylinder itself is to Sargent cylinder catalog 90106 (AADSS1004604) p.7: 1-1/8 under the head, body 1-5/32 dia, head 1-11/32 dia x 1/8",
    "internal part shapes have no published sizes: drawn from the parts manual exploded view (skill)",
    "case 4-3/32 deep x 5-31/32 high x 27/32 thick, latch 1\" high 11/32 below front center, guard bolt 1/2 projection: skill values (template A8399), fit checked against template 7057",
    "armor front screws 6-3/8 apart: skill value, not on template 7057",
    "guard bolt is shown held in by the strike (door closed), as the skill draws it",
    "no document gives it: how the internal parts touch (hub fingers on the latch tail lug, hub lug against the locking piece, control hub slot and locking piece pin, guard lever, cylinder latch lever pad and nose, spring seats). The parts manual draws the parts but gives no sizes or contact points; they are placed so the parts drive each other (docs/MORTISE-LOCKS.md)",
    "no document gives it: lever turn 30 deg, thumbturn 90 deg, key 30 deg to lock or unlock and 110 deg to retract the latch",
    "LH is a mirror of the skill's RH model",
]


# Cap openings drawn on SARGENT catalog 90115 (12/26) p.6, measured at the drawing's printed scale (job catalog_p6_holes)
P6_CAP = """    P6 = [box("p6", -2.005,-1.821, 1.1,1.4, 3.770,4.002, "Case Zinc"),          # square window by the top front screw
          box("p6", -1.050,-0.500, 1.1,1.4, 3.800,3.970, "Case Zinc"),          # keyhole slot off the cylinder hole
          cyl("p6","Y",(-1.050,3.885),0.085,1.1,1.4,"Case Zinc",24),
          cyl("p6","Y",(0.632,3.270),0.090,1.1,1.4,"Case Zinc",24),             # small round hole below the cylinder
          cyl("p6","Y",(-1.348,2.068),0.090,1.1,1.4,"Case Zinc",24),            # small round hole by the hex
          box("p6", -1.590,-1.410, 1.1,1.4, 1.650,1.930, "Case Zinc"),          # small window at the front centerline
          box("p6", -1.874,-1.695, 1.1,1.4, 1.265,1.647, "Case Zinc"),          # D window (flat side toward the hub)
          cyl("p6","Y",(-1.874,1.456),0.191,1.1,1.4,"Case Zinc",32),
          box("p6", -0.342,-0.175, 1.1,1.4, 0.955,1.249, "Case Zinc"),          # small slot above the spring
          cyl("p6","Y",(0.099,0.967),0.092,1.1,1.4,"Case Zinc",24),             # small round hole right of it
          box("p6", -2.053,-1.257, 1.1,1.4, 0.756,0.946, "Case Zinc"),          # spring window
          box("p6", -2.243,-1.710, 1.1,1.4, -0.095,0.095, "Case Zinc"),         # lower slot by the front
          box("p6", -1.565,-0.453, 1.1,1.4, -0.065,0.070, "Case Zinc"),         # long lower slot
          box("p6", -1.870,-1.646, 1.1,1.4, -0.421,-0.254, "Case Zinc"),        # small window by the bottom front screw
          box("p6", -2.132,-1.869, 1.1,1.4, ZB-0.1,-1.022, "Case Zinc"),        # arch notch in the bottom edge
          cyl("p6","Y",(-2.001,-1.022),0.132,1.1,1.4,"Case Zinc",32),
          box("p6", -1.273,-0.605, 1.1,1.4, ZT-0.10,ZT+0.1, "Case Zinc"),       # top edge notch
          box("p6", -1.273,-0.605, 1.1,1.4, ZB-0.1,ZB+0.10, "Case Zinc"),       # bottom edge notch
          box("p6", 1.161,1.257, 1.1,1.4, 2.140,2.840, "Case Zinc")]            # slot by the back edge
    cut(cap, *P6)
"""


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
        # v03: with the #41 cylinder to catalog 90106 p.7 (skill v04) the mirrored cylinder fits as is: the outside cam turns
        # at y 0.805-0.865, the inside cam at 0.885-0.945, and the cylinder latch lever's tab reaches both
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH" and any(o.name.startswith(d) for d in drop):
            bpy.data.objects.remove(o, do_unlink=True)


def build(job):
    fn = str(job.get("function", "8205"))
    if fn not in FUNCTIONS:
        raise ValueError(f"{fn} is not built yet. Built: {', '.join(FUNCTIONS)} (same A4741 p.2 lock body). Others need their parts manual page.")
    F = FUNCTIONS[fn]
    pn = job.get("part_number", "")
    patches = []
    if job.get("armor_hole", True) is False:
        # person 12/19/2026: no hole in the face plate between the latchbolt and the top screw. The skill cut the
        # cylinder clamp screw hole through both fronts; the clamp screw is tightened (install instructions step 5) before
        # the outside (armor) front goes on (step 13), so only the lock front underneath has the hole.
        patches.append(('cyl("o","X",(0.875,3.875),0.11,-3,-2,m,24))',
                        '*([] if name == "Armor Front" else [cyl("o","X",(0.875,3.875),0.11,-3,-2,m,24)]))'))
    if job.get("catalog_p6", False):
        # person 12/19/2026: match the lockbody drawing on SARGENT 7800/8200 catalog 90115 (12/26) p.6. Every dimensioned
        # value there already matched (front 8 x 1-1/4, case 5-31/32 x 4-3/32 x 27/32, backset 2-3/4, front CL 1-51/64,
        # cylinder 3-7/8, latch 11/32 and deadlatch 1-3/16 below the front CL, through-bolts 27/64 x 5/8, mount screws 7-1/4,
        # front screws 7/16 in, front 7/32). Changed to the drawing: the 4 corner case screws move to where p.6 draws
        # them (scaled, no dimension given; the 5th screw of parts manual item 3 stays), and the deadlatch face is 5/8 wide.
        patches.append(("SCREWS = [(-2.22,4.50),(1.02,4.50),(0.98,1.95),(-2.22,-0.88),(1.02,-0.88)]",
                        "SCREWS = [(-2.17,4.25),(0.80,4.39),(0.98,1.95),(-2.32,-0.34),(0.83,-0.66)]"))
        patches.append(('prism("Guard Bolt", [(-2.3,0.60),(-2.85,0.60),(-3.04,0.66),(-3.18,0.80),(-3.25,1.00),(-3.25,1.15),(-2.3,1.15)]',
                        'prism("Guard Bolt", [(-2.3,0.5625),(-2.85,0.5625),(-3.04,0.63),(-3.18,0.78),(-3.25,1.00),(-3.25,1.1875),(-2.3,1.1875)]'))
    if job.get("catalog_p6_holes", False):
        # person 12/19/2026 "Draw all of the holes and screws": every opening p.6 draws on the cap face, measured from the
        # drawing at its printed scale (no sizes given): (x, z) inches from the lever hub, lock edge -X
        patches.append(("    cut(cap, *holes(1.1,1.4))\n", "    cut(cap, *holes(1.1,1.4, cap=True))\n" + P6_CAP))
        patches.append(('cyl("h","Y",(0,2.469),0.31,y0,y1,"Case Zinc")', 'cyl("h","Y",(0,2.469),0.203 if cap else 0.31,y0,y1,"Case Zinc")'))   # control hub hole 0.406 across in the cap (p.6)
        patches.append(('    into(capg, cap, *[screw("Cap Screw %d"%i',
                        '    into(capg, cyl("Cap Hex Stud","Y",(-1.822,2.267),0.167,CASE_Y1,CASE_Y1+0.06,"Internal",6))   # hex drawn on p.6\n'
                        '    into(capg, cap, *[screw("Cap Screw %d"%i'))
    g, _root, _G = C.run_skill(C.SKILL_8205_V4, patches)
    mounts = C.flatten("Sargent_8205_RH")
    _apply_function(F, g)
    if job.get("strike", True) is False:   # person 12/19/2026: the strike is fastened to the frame, not part of the lock body model
        for o in list(bpy.context.scene.objects):
            if o.type == "MESH" and o.name.startswith("Strike"):
                bpy.data.objects.remove(o, do_unlink=True)
    if not F["turn"]:
        mounts.pop("Turn", None)
    if F["cyl_in"]:
        mounts["CylinderInside"] = [0.0, 1.75, 3.875]
    if not F["cyl_out"]:
        mounts.pop("Cylinder", None)
    repaired = C.repair()
    if job.get("catalog_p6_holes", False):   # flat plate with many openings: flat shading, or smooth normals streak across it
        cp = bpy.data.objects.get("Cap Plate")
        if cp:
            for poly in cp.data.polygons:
                poly.use_smooth = False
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
    if job.get("strike", True) is False:
        est = [e.replace("held in by the strike (door closed)", "held in, door closed (the strike itself is on the frame, not drawn)") for e in est]
    if job.get("catalog_p6", False):
        est.append("no document gives it: case screw positions scaled from the lockbody drawing, SARGENT 7800/8200 catalog 90115 (12/26) p.6 (drawn, not dimensioned); deadlatch face 5/8 wide per the same page")
    if job.get("catalog_p6_holes", False):
        est.append("no document gives it: every cap opening, the hex stud and the control hub hole are measured from the lockbody drawing at its printed scale, SARGENT 7800/8200 catalog 90115 (12/26) p.6 (drawn, not dimensioned; person 12/19/2026: draw all holes and screws)")
    if job.get("armor_hole", True) is False:
        est.append("note: the cylinder clamp screw hole is in the lock front only; the armor front covers it (SARGENT 7800/8200 install instructions: clamp screw step 5, outside front step 13; person 12/19/2026)")
    if job.get("strike", True) is False:
        est.append("note: strike not drawn: the ANSI curved lip strike and its 2 screws (strike template AADSS1055593) fasten to the frame, so they are not part of the lock body model (person 12/19/2026)")
    if not (F["trim_out"] and F["trim_in"]):
        est.append("one-side trim: the Trim One Side Kit is chosen by the trim (82-3208 for CO, CR, LN, O, TO and TR roses; 82-3209 for CE, LE1 and TE escutcheons; 82-4611 for all trim except PT or FE), so it belongs with the trim and is not drawn on this body-only model (install instructions A7772-8, MDI 1055246 p.2)")
    if F["cyl_in"]:
        est.append("no document gives it: the inside cylinder is the outside #41 cylinder mirrored through the door middle; its -105 cam (catalog) is drawn like the standard cam")
    lx = -1 if str(job.get("hand", "RH")).startswith("L") else 1
    return {
        "family": "lock_8200", "part_number": pn, "function": fn, "function_label": F["label"], "function_does": F["does"], "hand": job.get("hand", "RH"),
        "trim": {"outside": F["trim_out"], "inside": F["trim_in"]},
        "source": f"mortise-lockbody-creator skill, script lockbody_sargent_8205_v04.py; parts: {MANUAL}; dimensions: {TEMPLATE}; {STRIKE}; function: {CATALOG}",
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
