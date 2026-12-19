"""SARGENT 10X Line cylindrical lock, from the cylindrical-lockbody-creator skill (proven on 10XG05, RH, 26D, LL).

Runs the skill's script (lockbody_sargent_10x_v02.py) as the skill says, then tags every part with its item and
part number from the 10X Line Cylindrical Lever Lock Parts Manual A8287 (02/26) and lists the template A8294 and
catalog dimensions for the validators.
kind "body": lock body alone (the skill removes the levers and roses). kind "set": the full lock set with
L levers and L roses (the 10X trim is part of the 10X lock and is built by the same skill script).

Frame (from the skill): inches, outside door face Y=0, door runs to Y=1.75, spindle along Y at x=0, z=0.
RH seen from outside: lock edge -X, levers point +X. LH is the mirror.
"""
import bpy
from mathutils import Matrix
from families import lockbody_common as C

MANUAL = "SARGENT 10X Line Parts Manual A8287 02/26 (AADSS1182311): exploded view p.3, lockbodies p.4, spring housings p.6, roses p.7, latches p.8, strikes p.9, cylinders p.10, spacer p.13, levers p.14"
TEMPLATE = "SARGENT template A8294 (10X Line bored lock, rel. 12/22)"
CATALOG = "SARGENT 10X Line catalog (AADSS1182289) p.5-6"
M = MANUAL
LOCKBODY_PN = {("std", "2"): "10-3588", ("fw", "2"): "10-3589", ("std", "2-1/4"): "10-3670", ("fw", "2-1/4"): "10-3671"}


def manual_items(kind, body_pn, strike=True):
    trim = True if kind == "set" else "trim, in the lock set file"
    frame = True if strike else "fastens to the frame: a separate file (frame hardware), not part of this lock model (person 12/19/2026)"
    return [
        ("1", "Lockbody with Mounting Plate (10XG05, includes finished button)", body_pn, 1, True),
        ("2", "Latch, deadlocking, 1-1/8 front, 2-3/4 backset, 1/2 throw", "10-3192", 1, True),
        ("3", "Spring Housing Assembly, Outside", "10-3858", 1, True),
        ("4", "Spring Housing Assembly, Inside", "10-3859", 1, True),
        ("5", "Rose, L", "10-1200", 2, trim),
        ("6", "Cylinder (fixed core, 6-pin; tailpiece pack 10-3629)", "C10X-1", 1, True),
        ("7", "Cylinder Spacer (fixed core)", "10-1278", 1, True),
        ("8", "Lever, L (push/turn button, fixed core cylinder)", "10-1127", 2, trim),
        ("9", "Strike, 4-7/8 ANSI curved lip", "808", 1, frame),
        ("10", "Strike Box", "77-1141", 1, "optional (WBS- option), not ordered"),
        ("11", "Latch & Strike Screws (screw pack)" if strike else "Latch Screws (screw pack; the 2 strike screws go with the strike on the frame)", "10-1224", 4 if strike else 2, True),
        ("12", "Throughbolt Screws (screw pack)", "10-1224", 2, True),
    ]


def rules(body_pn):
    B = "Lockbody with Mounting Plate"
    return [
        ("Lock Body", "1", B + ": body", body_pn, (0, 0, 0), "", True, M),
        ("Crush Ring", "1", B + ": crush ring", body_pn, (0, 0.6, 0), "", True, M),
        ("Body Cover", "1", B + ": body cover", body_pn, (0, 2.2, 0), "", True, M),
        ("Cover Screw", "1", B + ": cover screw", body_pn, (0, 2.5, 0), "", True, M),
        ("Mounting Plate", "1", B + ": mounting plate", body_pn, (0, -1.5, 0), "", False, M),
        ("Retractor Bar", "1", B + ": retractor", body_pn, (0, 1.0, 0), "latch", True, M),
        ("Retractor Spring", "1", B + ": retractor spring", body_pn, (0.8, 1.0, 0), "", True, M),
        ("Spring Seat", "1", B + ": spring seat", body_pn, (0.8, 1.0, 0), "", True, M),
        ("Locking Bar", "1", B + ": locking bar", body_pn, (0, 1.2, 0.6), "button", True, M),
        ("Push Turn Button", "1", B + ": push/turn button (finished)", body_pn, (0, 4.0, 0), "button", False, M),
        ("Turn Grip", "1", B + ": push/turn button (finished)", body_pn, (0, 4.0, 0), "button", False, M),
        ("Button Barrel", "1", B + ": button barrel", body_pn, (0, 3.5, 0), "button", True, M),
        ("Button Rod", "1", B + ": button rod", body_pn, (0, 3.0, 0), "button", True, M),
        ("Post", "1", B + ": through-bolt post", body_pn, (0, -1.2, 0), "", True, M),
        ("Latchbolt", "2", "Latch: latchbolt", "10-3192", (-2.0, 0, 0), "latch", True, M),
        ("Latch Tail", "2", "Latch: tail", "10-3192", (-2.0, 0, 0), "latch", True, M),
        ("Latch Spring", "2", "Latch: spring", "10-3192", (-2.0, 0, 0), "latch", True, M),
        ("Deadlock Plunger", "2", "Latch: deadlock plunger", "10-3192", (-2.0, 0, 0), "", True, M),
        ("Plunger Tail", "2", "Latch: plunger tail", "10-3192", (-2.0, 0, 0), "", True, M),
        ("Latch Tube", "2", "Latch: case tube", "10-3192", (-1.6, 0, 0), "", True, M),
        ("Latch Front", "2", "Latch: front 2-1/4 x 1-1/8", "10-3192", (-1.8, 0, 0), "", False, M),
        ("Latch Screw", "11", "Latch screw (screw pack)", "10-1224", (-2.6, 0, 0), "", False, M),
        ("Strike Screw", "11", "Strike screw #12 (screw pack)", "10-1224", (-4.6, 0, 0), "", False, M),
        ("Thru Bolt", "12", "Throughbolt screw (screw pack)", "10-1224", (0, 3.0, 0), "", False, M),
        ("Outside Sleeve", "3", "Spring Housing Assembly, Outside: sleeve", "10-3858", (0, -1.6, 0), "lever", True, M),
        ("Outside Cam", "3", "Spring Housing Assembly, Outside: cam", "10-3858", (0, -1.0, 0), "lever", True, M),
        ("Spring Housing Out", "3", "Spring Housing Assembly, Outside", "10-3858", (0, -2.0, 0), "", True, M),
        ("Return Spring Out", "3", "Spring Housing Assembly, Outside: return spring", "10-3858", (0, -2.0, 0), "", True, M),
        ("Inside Sleeve", "4", "Spring Housing Assembly, Inside: sleeve", "10-3859", (0, 1.6, 0), "lever", True, M),
        ("Inside Cam", "4", "Spring Housing Assembly, Inside: cam", "10-3859", (0, 1.0, 0), "lever", True, M),
        ("Spring Housing In", "4", "Spring Housing Assembly, Inside", "10-3859", (0, 2.0, 0), "", True, M),
        ("Return Spring In", "4", "Spring Housing Assembly, Inside: return spring", "10-3859", (0, 2.0, 0), "", True, M),
        ("Rose Outside", "5", "Rose, L 3-1/2", "10-1200", (0, -3.0, 0), "", False, M),
        ("Rose Inside", "5", "Rose, L 3-1/2", "10-1200", (0, 3.0, 0), "", False, M),
        ("Cylinder Spacer", "7", "Cylinder Spacer (size estimated)", "10-1278", (0, -2.6, 0), "lever", True, M),
        ("Cylinder Body", "6", "Cylinder C10X-1: body", "C10X-1", (0, -4.0, 0), "lever", False, M),
        ("Cylinder Plug", "6", "Cylinder C10X-1: plug", "C10X-1", (0, -4.0, 0), "key", False, M),
        ("Tailpiece", "6", "Cylinder tailpiece (pack 10-3629)", "10-3629", (0, -3.0, 0), "key", True, M),
        ("Lever Outside", "8", "Lever, L", "10-1127", (0, -5.0, 0), "lever", False, M),
        ("Lever Inside", "8", "Lever, L", "10-1127", (0, 5.0, 0), "lever", False, M),
        ("Strike Plate", "9", "Strike 808, 4-7/8 ANSI curved lip", "808", (-4.0, 0, 0), "", False, M),
    ]


def published(kind):
    P = [
        ("Latch front height (A8294, catalog p.5: 2-1/4)", 2.25, 0.02, {"kind": "size", "node": "Latch Front", "axis": "z"}),
        ("Latch front width (A8294, A8287 p.8: 1-1/8)", 1.125, 0.02, {"kind": "size", "node": "Latch Front", "axis": "y"}),
        ("Latch front screws apart (A8294: 1-5/8)", 1.625, 0.02, {"kind": "dist", "a": "Latch Screw 0", "b": "Latch Screw 1", "axis": "z"}),
        ("Backset + latch throw (A8287 p.8: 2-3/4 + 1/2)", 3.25, 0.02, {"kind": "reach_origin", "node": "Latchbolt", "axis": "x"}),
        ("Through-bolts apart (A8294: 2 x 1-3/8)", 2.75, 0.02, {"kind": "dist", "a": "Thru Bolt 1", "b": "Thru Bolt -1", "axis": "z"}),
        ("Lock body fits the 2-1/8 cross bore (A8294)", 2.125, 0.0, {"kind": "size", "node": "Lock Body", "axis": "x", "cmp": "max"}),
        ("Latch case fits the 1\" edge bore (A8294)", 1.0, 0.0, {"kind": "size", "node": "Latch Tube", "axis": "z", "cmp": "max"}),
        ("Strike height (A8287 p.9: 4-7/8)", 4.875, 0.02, {"kind": "size", "node": "Strike Plate", "axis": "z"}),
        ("Strike screws apart (A8287 p.9: 4-1/8)", 4.125, 0.02, {"kind": "dist", "a": "Strike Screw 0", "b": "Strike Screw 1", "axis": "z"}),
        ("Strike lip from screw centers (A8287 p.9: 1-1/4)", 1.25, 0.02, {"kind": "extent", "node": "Strike Plate", "side": "max", "from": 0.875, "axis": "y"}),
    ]
    if kind == "set":
        P += [
            ("Rose diameter (catalog p.6: 3-1/2)", 3.5, 0.02, {"kind": "size", "node": "Rose Outside", "axis": "x"}),
            ("Lever length from spindle (catalog p.6: 4-1/2)", 4.5, 0.03, {"kind": "reach_origin", "node": "Lever Outside L", "axis": "x"}),
            ("Lever from door face (catalog p.6: 2-15/16)", 2.9375, 0.03, {"kind": "reach_origin", "node": "Lever Outside L", "axis": "y"}),
        ]
    return [dict(label=l, value=v, tol=t, measure=m) for l, v, t, m in P]


ESTIMATES = [
    "internal shapes, lock body size and lever cross-section have no published sizes (skill)",
    "cylinder spacer 10-1278: the manual gives no size; drawn as a ring behind the cylinder",
    "deadlock plunger is shown held in by the strike (door closed), as the skill draws it",
    "L lever per catalog p.6 (4-1/2 long, 2-15/16 from the door), confirmed by the person 12/13; parts manual p.14 shows 5\" and 2-1/2\"",
    "LH is a mirror of the skill's RH model",
]


def build(job):
    fn = str(job.get("function", "10XG05")).replace("10G", "10XG")
    if fn != "10XG05":
        raise ValueError(f"Only 10XG05 is built so far (the skill's script is 10XG05-specific). {fn} needs its own versioned copy of the script.")
    kind = job.get("kind", "body")
    pn = job.get("part_number", "")
    body_pn = LOCKBODY_PN[("fw" if job.get("freewheel") else "std", "2-1/4" if float(job.get("door", 1.75)) > 2.0 else "2")]
    C.run_skill(C.SKILL_10X)
    mounts = C.flatten("Sargent_10XG05_RH")
    if kind != "set":
        for n in ("Lever Outside L", "Lever Inside L", "Rose Outside", "Rose Inside"):
            o = bpy.data.objects.get(n)
            if o:
                bpy.data.objects.remove(o, do_unlink=True)
    strike = job.get("strike", True) is not False
    if not strike:   # person 12/19/2026: the strike is fastened to the frame, not part of the lock model
        for o in list(bpy.context.scene.objects):
            if o.type == "MESH" and o.name.startswith("Strike"):
                bpy.data.objects.remove(o, do_unlink=True)
    repaired = C.repair()
    C.set_finish(job.get("finish", "US26D"))
    used, missing = C.tag_parts(rules(body_pn), pn)
    lh = str(job.get("hand", "RH")).startswith("L")
    if lh:
        for o in bpy.context.scene.objects:
            if o.type == "MESH":
                o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
                o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
        mounts = {k: [-v[0], v[1], v[2]] for k, v in mounts.items()}
    lx = -1 if lh else 1
    return {
        "family": "lock_10x", "part_number": pn, "function": fn, "kind": kind, "hand": job.get("hand", "RH"),
        "source": f"cylindrical-lockbody-creator skill, script lockbody_sargent_10x_v02.py; parts: {MANUAL}; dimensions: {TEMPLATE}; {CATALOG}",
        "estimates": ESTIMATES if strike else [e.replace("held in by the strike (door closed)", "held in, door closed (the strike itself is on the frame, not drawn)") for e in ESTIMATES]
                     + ["note: strike not drawn: the 808 strike and its 2 screws (A8287 p.9) fasten to the frame, so they are not part of this model (person 12/19/2026)"],
        "published": [p for p in published(kind) if strike or "Strike" not in str(p)],
        "motions": {
            "lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 40]},
            "latch": {"type": "translate", "axis": [lx, 0, 0], "range_in": [0, 0.5]},
            "key": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 90]},
            "button": {"type": "translate", "axis": [0, -1, 0], "range_in": [0, 0.2]},
        },
        "mounts": mounts,
        "repaired_meshes": repaired,
        "parts_check": C.parts_check(manual_items(kind, body_pn, strike), used, missing),
    }
