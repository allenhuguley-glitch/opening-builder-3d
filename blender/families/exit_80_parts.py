"""SARGENT 80 Series exit devices: every part from the parts manual and every fastener from the installation
instructions (person's corrections 12/14, items 4 and 5).

Sources
  Parts manual A8231:M 09/22 (MDI AADSS1014876): chassis 8300 p.3, MD-8400 p.4, NB-MD-8400 p.6, 8500 p.10,
  MD-8600 p.12, NB-MD-8600 p.14, 8700 chassis p.28, 8700 top case p.32, bottom case p.33, NB-8700 chassis
  p.37 and top case p.38, 8800 p.48, 900 Series mortise lock p.92, rails p.112-113.
  Installation instructions (MDI): 8800 A6770P (1055349, screw chart p.2 "all screws shown in actual size",
  hardware p.4-5), 8500 A6699N (1066698), 8300 (1055317), 8900 A6705F (1055332), 8700 A6701-14 (1055361),
  NB8700 (1055330), 8400 A6697L (1055344), 8600 (1055345), thru-bolt chart A6257-04 (1055352).
  Template 4415H (1055914): 8800 chassis holes #10-24 x4 on 1.530 x 6.690 centres, 1/4-20 x2 for trim
  thru-bolts, end bracket 1.125 x 2.438.

The manual gives part numbers, counts and exploded drawings but no sizes for inner parts, so their shapes are
proportioned from the drawings and fitted inside the skill's approved covers and cases (marked ESTIMATE in the
manifest). Screw sizes, head styles, lengths and counts come from the instructions.
Frame (exit_lib): x along the door (+ toward the lock edge), y < 0 out of the inside face, y > 0 into the door,
z = 0 push bar / latch centreline. Inches.
"""
import bpy
from mathutils import Vector, Matrix
import fasteners as F
from obm_core import box, mat, tag, IN
from families import exit_lib as X

MANUAL = "SARGENT 80 Series Parts Manual A8231:M 09/22"
INSTR = {"8800": "8800 instructions A6770P", "8500": "8500 instructions A6699N", "8300": "8300 instructions (MDI 1055317)",
         "8900": "8900 instructions A6705F", "8700": "8700 instructions A6701-14", "NB-8700": "NB8700 instructions (MDI 1055330)",
         "8400": "8400 instructions A6697L", "NB-8400": "8400 instructions A6697L", "8600": "8600 instructions (MDI 1055345)",
         "NB-8600": "8600 instructions (MDI 1055345)"}

_M = {}


def mats():
    try:
        ok = bool(_M) and all(m.name for m in _M.values())
    except ReferenceError:
        ok = False
    if not ok:
        _M.clear()
        M = X.mats()
        _M.update(M)
        _M["steel"] = mat("Steel (internal)", (0.50, 0.51, 0.53), 0.45, 1.0)
        _M["zinc"] = mat("Zinc plated steel", (0.74, 0.75, 0.77), 0.35, 1.0)
        _M["spring"] = mat("Spring steel", (0.30, 0.31, 0.33), 0.40, 1.0)
        _M["brass"] = mat("Brass (internal)", (0.78, 0.62, 0.32), 0.35, 1.0)
        _M["casting"] = mat("Zinc casting", (0.55, 0.56, 0.58), 0.50, 1.0)
    return _M


class Ctx:
    """Collects the new parts of one device and the parts-check rows."""

    def __init__(self, model, pn_job):
        self.model, self.pn = model, pn_job
        self.parts, self.rows, self.missing, self.est = [], [], [], []

    def add(self, o, item, desc, pn, src, explode=(0, -1.0, 0), moving="", internal=True, qty_key=None):
        tag(o, f"{desc} {pn}".strip(), item, explode, moving, self.pn)
        o["obm_mfr_pn"] = pn
        o["obm_source"] = src
        o["obm_keep_shading"] = True
        if internal:
            o["obm_internal"] = True
        self.parts.append(o)
        return o

    def row(self, item, pn, desc, qty, src, built):
        self.rows.append({"item": item, "part_number": pn, "description": desc, "qty": qty, "source": src, "modeled": built})


def bbox(name):
    o = bpy.data.objects.get(name)
    if not o:
        return None
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (Vector([min(p[i] for p in pts) / IN for i in range(3)]), Vector([max(p[i] for p in pts) / IN for i in range(3)]))


def blk(name, c, s, m):
    """box centred at c (inches) with size s"""
    return box(name, c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2, m)


def relabel(o, item, desc, pn, src):
    o["obm_item"] = item
    o["obm_component"] = f"{desc} {pn}".strip() + (" (detail)" if o.get("obm_component", "").endswith("(detail)") else "")
    o["obm_mfr_pn"] = pn
    o["obm_source"] = src


def relabel_all(parts, rules, src):
    for o in parts:
        for key, (item, desc, pn) in rules:
            if key in o.name:
                relabel(o, item, desc, pn, src)
                break


# ------------------------------------------------------------------ skill screw heads -> real screws
# (name word, head, size, length, direction, internal, label, part number, source)
HEADS = {
    "Cover Screw": ("OH", "#8", 0.3125, (-1, 0, 0), False, "Cover screw #8-32 x 5/16 PH OV HD", "68-3905", "screw chart p.2"),
    "End Cap Screw": ("OH", "#8", 0.3125, None, False, "End cap screw #8-32 x 5/16 PH OV HD", "68-3367", "screw chart p.2: end cap to mounting plate (2); mounting pack 68-3367 (end cap)"),
    "Case Screw": ("OH", "#8", 0.3125, (-1, 0, 0), False, "Case cover screw #8-32 x 5/16 PH OV HD", "68-3905", "manual p.32-33 item 2 screw pack (B)"),
    "Guide Screw": ("OH", "#10", 1.0, (0, 1, 0), False, "Rod guide screw #10-24 x 1 PH OV HD", "68-5991", "8700 instructions: #10-24 tapped holes (ESTIMATE length)"),
    "Inner Screw": ("FIL", "#10", 0.375, (-1, 0, 0), True, "Fillister head screw #10-24 x 3/8", "68-3676", "8600 instructions item EE/FF"),
    "Top Case Side Screw": ("OH", "#10", 0.375, (-1, 0, 0), False, "Top chassis screw #10-24 x 3/8 PH OV HD", "68-3676", "8400/8600 instructions DD/HH"),
    "Top Case Screw": ("OH", "#10", 0.375, (0, 1, 0), False, "Top chassis screw #10-24 x 3/8 PH OV HD", "68-3676", "8400/8600 instructions DD/HH"),
    "Bottom Plate Screw": ("FH", "1/4", 0.5, (0, 0, 1), False, "Bottom plate screw 1/4-20 x 1/2 PH FL HD", "68-3676", "8400/8600 instructions GG (MD-)"),
    "Front Screw": ("OH", "#12", 0.5, (-1, 0, 0), False, "Lock front screw #12-24 x 1/2 PH OV HD", "68-2520", "ESTIMATE size (screw pack 68-2520, p.3 not shown)"),
}


COVER_PACK_ITEM = {"8800": "C20", "8500": "2", "8300": "7", "8900": "7", "8700": "2", "8600": "2", "8400": "2"}


def _head_key(name, lock):
    if "Insert" in name or "SEMS" in name or "Screw" not in name:
        return None
    if "End Cap Screw" in name:
        return "End Cap Screw"
    if "Cover Screw" in name:
        return "Cover Screw"
    if "Guide Screw" in name:
        return "Guide Screw"
    if "Front Screw" in name:
        return "Front Screw"
    if "Inner Screw" in name:
        return "Inner Screw"
    if "Bottom Plate Screw" in name:
        return "Bottom Plate Screw"
    if "Case" in name and "Screw" in name:
        if lock == "svr":
            return "Case Screw"
        if lock == "cvr":
            return "Top Case Side Screw" if "Side" in name else "Top Case Screw"
        if lock == "mortise":
            return "_lockcase"
    return None


def replace_heads(ctx, parts, lock):
    """The skill draws screws as heads only. Swap each for a whole screw at the same place."""
    M = mats()
    out = []
    for o in list(parts):
        n = o.name
        if ("Slot" in n or "Socket" in n) and ("Screw" in n or "Plate" in n):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        key = _head_key(n, lock)
        if not key:
            out.append(o)
            continue
        lo, hi = bbox(n)
        c = (lo + hi) / 2
        ext = hi - lo
        thin = min(range(3), key=lambda i: ext[i])
        bpy.data.objects.remove(o, do_unlink=True)
        if key == "_lockcase":           # 900 lock case screws 01-1142 (#8-32 x 1/4), manual p.92 item 22
            s = F.screw(n, "PAN", "#8", 0.25, (c.x, lo.y + 0.03, c.z), (0, 1, 0), M["steel"])
            ctx.add(s, "L22", "Case screw #8-32 x 1/4", "01-1142", MANUAL + " p.92 item 22", (0, -1.5, 0))
            continue
        head, size, L, d, internal, label, pnum, src = HEADS[key]
        if d is None:                     # end cap screws sit on the top and bottom of the cap
            d = (0, 0, -1) if c.z > 0 else (0, 0, 1)
        at = Vector(c)
        if d[thin] != 0:
            at[thin] = hi[thin] if d[thin] < 0 else lo[thin]
        s = F.screw(n, head, size, L, tuple(at), d, M["ss"] if not internal else M["zinc"])
        item = COVER_PACK_ITEM.get(ctx.model.replace("NB-", ""), "S") if key in ("Cover Screw", "Case Screw") else ("M6" if key == "End Cap Screw" else "S")
        ctx.add(s, item, label, pnum, f"{INSTR.get(ctx.model, '')}; {src}", tuple(-2.0 * v for v in d), internal=internal)
    parts[:] = out
    return parts


# ------------------------------------------------------------------ door mounting per the instructions
def chassis_screws(ctx, holes, y_face, size="#10", L=0.75, head="FH", pn="68-2143", src="", item="M1"):
    M = mats()
    for k, (x, z) in enumerate(holes):
        s = F.screw(f"{ctx.model} Chassis Mounting Screw {k + 1}", head, size, L, (x, y_face, z), (0, 1, 0), M["zinc"])
        ctx.add(s, item, f"Chassis mounting screw {size}-24 x {_frac(L)} PH FL HD", pn, src, (0, -3.5, 0), internal=False)


def _frac(v):
    for n, s in ((0.25, "1/4"), (0.3125, "5/16"), (0.375, "3/8"), (0.5, "1/2"), (0.625, "5/8"), (0.75, "3/4"), (1.0, "1"), (1.25, "1-1/4")):
        if abs(v - n) < 1e-3:
            return s
    return f"{v:.3f}"


def rail_screws(ctx, x_chas):
    """(2) #8-32 x 3/8 PH truss head screws through the mounting rail into the chassis (all 80 instructions)."""
    M = mats()
    for k, z in enumerate((1.063, -1.063)):
        d = (0, 0, -1) if z > 0 else (0, 0, 1)
        s = F.screw(f"Rail Mounting Screw {k + 1}", "TRUSS", "#8", 0.375, (x_chas - 0.45, -0.9, z), d, M["ss"])
        ctx.add(s, "M2", "Rail mounting screw #8-32 x 3/8 PH truss HD", "68-3905", f"{INSTR.get(ctx.model, '')}; screw chart p.2 (2 pcs)",
                (0, 0, 2.0 * (1 if z > 0 else -1)), internal=False)


def end_bracket(ctx, n_screws=2):
    """Mounting plate under the end cap (template 4415H: 1.125 x 2.438) and its round head screws."""
    M = mats()
    cap = bbox("80 End Cap")
    if not cap:
        return
    lo, hi = cap
    x0 = lo.x + 0.02
    plate = box("End Cap Mounting Plate", x0, x0 + 1.125, -0.09, 0.0, -1.219, 1.219, M["zinc"])
    ctx.add(plate, "M3", "End cap mounting plate", "68-3367", "template 4415H end bracket 1.125 x 2.438; mounting pack 68-3367", (-2.5, 0.8, 0))
    zs = (0.75, -0.75) if n_screws == 2 else (0.85, 0.0, -0.85)
    for k, z in enumerate(zs):
        s = F.screw(f"End Cap Mounting Screw {k + 1}", "RH", "#10", 0.75, (x0 + 0.5625, -0.09, z), (0, 1, 0), M["zinc"])
        ctx.add(s, "M4", "Mounting plate screw #10-24 x 3/4 PH RD HD", "68-3367",
                f"{INSTR.get(ctx.model, '')}: mounting plate to door with ({n_screws}) round head screws", (-2.5, -1.5, 0))
    ctx.est.append("end cap mounting plate screw spacing (holes not dimensioned on the template)")


# ------------------------------------------------------------------ 649 rim strike pack (chassis page "not shown")
STRIKE_649 = "649 strike template 4004K (MDI AADSS1055896)"


def strike_649(ctx, fire=False, src=None, note=True):
    """649 rim strike for the 8800 (manual p.48 "Not shown: 649 Strike Pack"), sized from template 4004K:
    3.764 high, base 1.184 wide x 0.233 thick, 0.744 overall projection, outer slotted holes 3.000 c-c, inner round
    holes 1.565 c-c, hole centreline 0.485 from the plate edge, A = 2-1/4 from the chassis centreline (8800).
    A6770P p.3: panic device = (2) outer #10-24 x 3/4 PH OV HD with (2) star washers under the strike;
    fire (12-) adds (2) inner #10-24 x 3/4 PH RD HD, drilled and tapped after adjustment."""
    M = mats()
    fm = M["ss"]
    xs = X.BACKSET                       # screw centreline, A = 2-1/4 from chassis CL
    x0, x1 = xs - 0.485, xs - 0.485 + 1.184
    tw = 0.025                           # star washer thickness (ESTIMATE)
    yb = -tw                             # strike base bears on the star washers
    src = src or f"{MANUAL} p.48 not shown: strike pack 649; {STRIKE_649}; {INSTR['8800']} p.3"
    base = box("649 Strike Base", x0, x1, yb - 0.233, yb, -3.764 / 2, 3.764 / 2, fm)
    ctx.add(base, "not shown", "649 strike", "649", src, (2.5, -0.5, 0), internal=False)
    lip = box("649 Strike Catch", x1 - 0.25, x1, yb - 0.744, yb - 0.233, -0.65, 0.65, fm)
    ctx.add(lip, "not shown", "649 strike (catch)", "649", src, (2.5, -0.5, 0), internal=False)
    for k, z in enumerate((1.5, -1.5)):
        w = F.washer(f"649 Strike Star Washer {k + 1}", 0.40, 0.20, tw, (xs, 0.0, z), (0, -1, 0), M["zinc"])
        ctx.add(w, "not shown", "Star washer #10 (under strike)", "649", src, (2.5, -1.0, 0))
        s = F.screw(f"649 Strike Outer Screw {k + 1}", "OH", "#10", 0.75, (xs, yb - 0.233, z), (0, 1, 0), M["ss"])
        ctx.add(s, "not shown", "Strike screw #10-24 x 3/4 PH OV HD (outer)", "649", src, (2.5, -2.0, 0), internal=False)
    if fire:
        for k, z in enumerate((1.565 / 2, -1.565 / 2)):
            s = F.screw(f"649 Strike Inner Screw {k + 1}", "RH", "#10", 0.75, (xs, yb - 0.233, z), (0, 1, 0), M["ss"])
            ctx.add(s, "not shown", "Strike screw #10-24 x 3/4 PH RD HD (inner, fire 12-)", "649", src, (2.5, -2.0, 0), internal=False)
    if note:
        ctx.est.append("649 strike: catch shape proportioned from template 4004K views; strike placed with its mounting face in the door "
                       "face plane (frame and stop geometry come from the Assembly); the skill's latchbolt tip stops 3/16 short of the "
                       "door edge, so latch-to-strike engagement is not checked")


# ------------------------------------------------------------------ inner parts, proportioned from the manual drawings
def shell(ctx, name, x0, x1, z0, z1, y0, y1, item, desc, pn, src, wall=0.08):
    """stamped chassis: base plate on the door with two side walls"""
    M = mats()
    base = box(name, x0, x1, y1 - wall, y1, z0, z1, M["steel"])
    ctx.add(base, item, desc, pn, src, (0, 2.0, 0))
    for side, xs in (("L", x0), ("R", x1 - wall)):
        w = box(f"{name} Wall {side}", xs, xs + wall, y0, y1 - wall, z0 + 0.4, z1 - 0.4, M["steel"])
        ctx.add(w, item, desc + " (side wall)", pn, src, (0, 2.0, 0))
    return base


def P(ctx, kind, name, item, desc, pn, src, c, s=(0.1, 0.1, 0.1), d=(1, 0, 0), m="steel", moving="", ex=(0, -1.5, 0), internal=True, **kw):
    """one inner part. kind: blk, pin, hpin, spring, ring, roller, hub, tspring"""
    M = mats()
    mm = M[m]
    if kind == "blk":
        o = blk(name, c, s, mm)
    elif kind == "pin":
        o = F.pin(name, s[0], s[1], c, d, mm)
    elif kind == "hpin":
        o = F.pin(name, s[0], s[1], c, d, mm, hollow=True)
    elif kind == "roller":
        o = F.pin(name, s[0], s[1], c, d, mm, seg=28)
    elif kind == "hub":
        o = F.pin(name, s[0], s[1], c, d, mm, hollow=True, seg=32)
    elif kind == "spring":
        o = F.spring(name, s[0], s[1], s[2], c, d, M["spring"])
    elif kind == "tspring":
        o = F.torsion_spring(name, s[0], s[1], c, d, M["spring"])
    elif kind == "ring":
        o = F.retaining_ring(name, s[0], s[1], s[2], c, d, M["spring"])
    elif kind == "nut":
        o = F.hex_nut(name, kw.get("size", "#10"), c, d, mm)
    elif kind == "washer":
        o = F.washer(name, s[0], s[1], s[2], c, d, mm)
    elif kind == "screw":
        o = F.screw(name, kw["head"], kw["size"], kw["L"], c, d, mm)
    else:
        raise ValueError(kind)
    return ctx.add(o, item, desc, pn, src, ex, moving, internal)


def chassis_8500(ctx):
    """8500 narrow rim chassis assembly 68-6082 (manual p.10). Bar is centred on x = 0."""
    s = MANUAL + " p.10"
    shell(ctx, "8500 Chassis", -0.48, 0.48, -3.9, 3.9, -1.40, -0.06, "8", "8500 chassis", "68-1624", s)
    P(ctx, "blk", "Lift Arm", "3", "Lift arm", "68-1137", s, (-0.25, -1.15, -0.4), (0.18, 0.14, 4.0), ex=(-1.2, -2.2, 0))
    P(ctx, "spring", "Latchbolt Spring", "4", "Latchbolt spring", "98-0028", s, (-0.30, -0.70, 0.0), (0.22, 0.03, 0.6), (1, 0, 0), ex=(1.8, -0.8, 1.2))
    for k, z in enumerate((0.35, -0.35)):
        P(ctx, "hpin", f"Spirol Pin {k + 1}", "5", "Spirol pin", "01-4512", s, (0.15, -0.70, z), (0.094, 0.9), (0, 1, 0), ex=(0, -2.8, 0.8 * (1 if z > 0 else -1)))
        P(ctx, "pin", f"Groove Pin {k + 1}", "6", "Groove pin", "01-0008", s, (-0.30, -0.35, 2.8 * (1 if z > 0 else -1)), (0.094, 0.9), (0, 1, 0), ex=(0, -2.8, 1.5 * (1 if z > 0 else -1)))
    P(ctx, "blk", "Lift Lever RHRB", "9", "Lift lever (RHRB)", "68-1625", s, (0.15, -0.95, X.Z_CYL), (0.5, 0.12, 0.45), ex=(1.5, -2.5, 0.5))
    P(ctx, "blk", "Lift Lever LHRB", "10", "Lift lever (LHRB)", "68-1626", s, (0.15, -0.95, X.Z_LEVER), (0.5, 0.12, 0.45), ex=(1.5, -2.5, -0.5))
    for k, z in enumerate((X.Z_CYL, X.Z_LEVER)):
        P(ctx, "hub", f"Cylinder Hub {k + 1}", "11", "Cylinder hub", "94-0088", s, (0.0, -0.40, z), (0.55, 0.5), (0, 1, 0), ex=(0, 3.0, 0))
        P(ctx, "ring", f"Hub Retaining Ring {k + 1}", "12", "Retaining ring, Truarc 5100-43", "01-0005", s, (0.0, -0.16, z), (0.62, 0.43, 0.03), (0, 1, 0), m="spring", ex=(0, 3.6, 0))
        P(ctx, "pin", f"Lift Lever Pivot Pin {k + 1}", "13", "Lift lever pivot pin", "68-0479", s, (0.36, -0.75, z + 0.25), (0.094, 0.9), (1, 0, 0), ex=(2.4, -1.5, 0))
    ctx.missing += [("657", "Strike pack (not shown)"), ("13-0458", "Cylinder retainer pack (04/044 only)")]


def chassis_mortise(ctx, narrow):
    """8300 (and 8900, ASSUMPTION: the manual lists no separate 8900 chassis) chassis 68-2482 (p.3)."""
    s = MANUAL + " p.3"
    x0, x1 = (-0.48, 0.48) if narrow else (-1.15, 1.15)
    shell(ctx, f"{ctx.model} Chassis", x0, x1, -3.9, 3.9, -1.40, -0.06, "C1", "Chassis", "68-0486", s)
    P(ctx, "blk", "Lift Arm", "C2", "Lift arm", "68-0241", s, (x0 + 0.3, -1.15, -0.4), (0.18, 0.14, 4.2), ex=(-1.2, -2.2, 0))
    P(ctx, "pin", "Lift Arm Pivot Pin", "C3", "Pivot pin (lift arm)", "68-0239", s, (x0 + 0.3, -0.75, 1.5), (0.11, 1.2), (0, 1, 0), ex=(-1.2, -3.5, 1.2))
    P(ctx, "blk", "Lift Lever RHRB", "C4", "Lift lever RHRB 1-3/4\" door", "68-0490", s, (0.0, -0.95, X.MORT_CYL - 1.0), (0.9, 0.14, 0.5), ex=(1.5, -2.5, 0))
    P(ctx, "pin", "Lift Lever Pivot Pin", "C5", "Pivot pin (lift lever)", "68-0479", s, (0.35, -0.75, X.MORT_CYL - 1.0), (0.094, 1.0), (0, 1, 0), ex=(2.0, -3.4, 0))
    ctx.missing += [("C908 / 815", "Strike pack (not shown)")]


def lock_900(ctx):
    """900 Series mortise lock 904/910/940/944 (manual p.92), inside the skill's case (x along the door)."""
    s = MANUAL + " p.92"
    m = ctx.model
    lo, hi = bbox(f"{m} Lock Case")
    xf = X.MORT_BACKSET
    zl = X.MORT_LATCH
    yc = (lo.y + hi.y) / 2
    P(ctx, "pin", "Roll Pin", "L2", "Roll pin", "01-0273", s, (xf - 3.2, yc, zl + 2.3), (0.094, 0.9), (0, 1, 0))
    P(ctx, "hpin", "Guard Bolt Eyelet", "L3", "Guard bolt eyelet", "99-0072", s, (xf - 1.8, yc, zl + 1.2), (0.2, 0.25), (1, 0, 0))
    P(ctx, "spring", "Guard Bolt Spring", "L4", "Guard bolt spring", "99-0057", s, (xf - 1.6, yc, zl + 1.2), (0.2, 0.025, 0.7), (1, 0, 0), ex=(1.0, -1.2, 1.5))
    P(ctx, "pin", "Anti-Friction Pivot Pin", "L8", "Pivot pin anti-friction latchbolt", "99-0098", s, (xf - 0.35, yc, zl), (0.07, 0.6), (0, 1, 0))
    P(ctx, "screw", "Cylinder Set Screw", "L9", "Cylinder set screw", "99-0078", s, (xf, yc, hi.z - 0.35), (0.1, 0.1), (-1, 0, 0), head="FIL", size="#10", L=0.6, ex=(2.5, 0, 0))
    for k, z in enumerate((zl - 1.6, zl + 2.2)):
        P(ctx, "blk", f"Slide Spacer {k + 1}", "L10", "Slide spacer", "99-0076", s, (xf - 2.6, yc, z), (0.4, 0.5, 0.06))
        P(ctx, "blk", f"Slide Guide {k + 1}", "L11", "Slide guide", "99-0058", s, (xf - 2.6, yc, z + 0.12), (0.7, 0.5, 0.12))
    P(ctx, "blk", "Lever Slide", "L12", "Lever slide assembly", "99-2059", s, (xf - 2.6, yc, zl + 0.3), (0.5, 0.42, 3.4), moving="push")
    P(ctx, "spring", "Thumbpiece Lever Spring", "L13", "Spring thumbpiece lever", "99-0061", s, (xf - 3.3, yc, zl - 0.6), (0.16, 0.02, 0.5), (0, 0, 1))
    P(ctx, "blk", "Cylinder Screw Support", "L14", "Cylinder screw support", "99-0236", s, (xf - 0.6, yc, hi.z - 0.35), (0.6, 0.6, 0.4))
    P(ctx, "blk", "Guard Bolt Lever", "L15", "Guard bolt lever", "99-0060", s, (xf - 1.1, yc, zl + 0.85), (1.2, 0.12, 0.2))
    P(ctx, "ring", "Guard Lever Retaining Ring", "L16", "Retaining ring", "01-0098", s, (xf - 1.6, lo.y + 0.12, zl + 0.85), (0.24, 0.12, 0.025), (0, 1, 0))
    P(ctx, "tspring", "Guard Bolt Lever Spring", "L17", "Spring guard bolt lever", "99-0063", s, (xf - 1.6, yc - 0.1, zl + 0.85), (0.22, 0.025), (0, 1, 0))
    P(ctx, "blk", "Latchbolt Lever", "L18", "Latchbolt lever assembly", "99-2389", s, (xf - 1.3, yc, zl - 0.55), (1.6, 0.14, 0.3), moving="latch")
    P(ctx, "pin", "Lever Slide Pivot Pin", "L19", "Pivot pin lever slide", "99-0212", s, (xf - 2.1, yc, zl - 0.55), (0.11, 0.9), (0, 1, 0))
    cap = box("Lock Case Cap", lo.x + 0.05, hi.x - 0.05, lo.y - 0.04, lo.y + 0.005, lo.z + 0.05, hi.z - 0.05, mats()["casting"])
    ctx.add(cap, "L21", "Cap assembly", "99-2361", s, (0, -2.0, 0))
    s5 = F.screw("Lock Case Screw 5", "PAN", "#8", 0.25, ((lo.x + hi.x) / 2, lo.y - 0.04, lo.z + 0.6), (0, 1, 0), mats()["steel"])
    ctx.add(s5, "L22", "Case screw #8-32 x 1/4", "01-1142", s + " item 22 (qty 5)", (0, -2.5, 0))


def chassis_8700(ctx, nb=False):
    """8700 SVR centre chassis 68-2202 RHRB (p.28); NB-8700 chassis 68-4569 RHRB (p.37)."""
    s = MANUAL + (" p.37" if nb else " p.28")
    if not nb:
        shell(ctx, "8700 Chassis", -1.15, 1.15, -3.9, 3.9, -1.40, -0.06, "7", "Chassis and slide assembly, RHRB", "68-2414", s)
        P(ctx, "blk", "Main Slide", "3", "Main slide", "68-0327", s, (0, -0.75, 0), (0.75, 0.35, 6.6), moving="push")
        P(ctx, "blk", "Lift Lever", "4", "Lift lever", "68-1090", s, (0.55, -1.0, 0.9), (0.9, 0.14, 0.45))
        P(ctx, "spring", "Knob Return Spring", "5", "Knob return spring", "97-0050", s, (0.75, -1.15, -0.4), (0.2, 0.025, 0.7), (0, 0, 1))
        P(ctx, "pin", "Groove Pin", "6", "Groove pin", "01-0749", s, (-0.75, -0.75, 2.6), (0.094, 1.1), (0, 1, 0))
        for k, z in enumerate((3.0, -3.0)):
            P(ctx, "pin", f"Chassis Pin {k + 1}", "8", "Chassis pin", "68-0323", s, (0, -0.75, z), (0.125, 2.1), (1, 0, 0))
        P(ctx, "blk", "Lift Arm", "9", "Lift arm", "68-0241", s, (-0.8, -1.15, -0.4), (0.18, 0.14, 4.2), ex=(-1.2, -2.2, 0))
        P(ctx, "hub", "Knob Hub", "10", "Knob hub subassembly", "68-7803", s, (0, -0.45, X.SVR_CYL), (0.9, 0.55), (0, 1, 0), ex=(0, 3.0, 0))
        for k, x in enumerate((-0.6, 0.6)):
            P(ctx, "screw", f"Knob Hub Screw {k + 1}", "11", "8-32 x 7/16 PH FH MS", "01-3384", s, (x, -0.72, X.SVR_CYL + 0.6), d=(0, 1, 0), head="FH", size="#8", L=0.4375)
            P(ctx, "washer", f"Countersunk Lock Washer {k + 1}", "12", "Countersunk lock washer", "01-0930", s, (x, -0.74, X.SVR_CYL + 0.6), (0.36, 0.17, 0.02), (0, 1, 0))
        P(ctx, "hpin", "Spirol Pin", "13", "Spirol pin", "01-4512", s, (0.2, -0.75, 1.5), (0.094, 0.9), (0, 1, 0))
        P(ctx, "pin", "Lift Lever Pivot Pin", "14", "Lift lever pivot pin", "68-0324", s, (0.85, -0.75, 0.9), (0.11, 1.1), (0, 1, 0))
        P(ctx, "pin", "Top Rod Adjustment Pin", "15", "Top rod adjustment pin", "97-0049", s, (0, -X.ROD_Y, 3.7), (0.125, 0.8), (1, 0, 0), ex=(0, -1.0, 2.0))
        P(ctx, "pin", "Bottom Rod Adjustment Pin", "16", "Bottom rod adjustment pin", "97-0048", s, (0, -X.ROD_Y, -3.7), (0.125, 0.8), (1, 0, 0), ex=(0, -1.0, -2.0))
    else:
        shell(ctx, "NB-8700 Chassis", -1.15, 1.15, -3.9, 3.9, -1.40, -0.06, "7", "Chassis, RH", "68-1206", s)
        P(ctx, "blk", "Lift Arm", "3", "Lift arm", "68-1137", s, (-0.8, -1.15, -0.4), (0.18, 0.14, 4.2), ex=(-1.2, -2.2, 0))
        P(ctx, "blk", "Outside Actuator", "4", "Outside actuator, RH", "68-1171", s, (0.4, -0.9, X.SVR_CYL - 0.5), (0.9, 0.16, 0.6))
        P(ctx, "blk", "ET Cam", "5", "ET cam, RH", "68-1209", s, (0.0, -0.55, X.SVR_CYL), (0.6, 0.16, 0.6))
        P(ctx, "pin", "Guide Pin", "6", "Guide pin", "68-1184", s, (-0.5, -0.75, 2.4), (0.11, 1.1), (0, 1, 0))
        P(ctx, "pin", "Link Pin", "8", "Link pin", "68-1191", s, (0, -0.75, 3.1), (0.11, 1.2), (0, 1, 0))
        P(ctx, "ring", "Link Pin Retaining Ring", "9", "Retaining ring", "01-0005", s, (0, -1.36, 3.1), (0.24, 0.11, 0.025), (0, 1, 0))
        P(ctx, "pin", "Pivot Pin", "10", "Pivot pin", "68-0239", s, (0.7, -0.75, 0.0), (0.11, 1.1), (0, 1, 0))
        P(ctx, "hub", "Tube Support", "11", "Tube support", "68-1180", s, (0.0, -0.3, X.SVR_CYL), (0.9, 0.3), (0, 1, 0))
        for k, x in enumerate((-0.6, 0.6)):
            P(ctx, "screw", f"Tube Support Screw {k + 1}", "12", "Machine screw (oval head)", "01-3595", s, (x, -0.45, X.SVR_CYL), d=(0, 1, 0), head="OH", size="#8", L=0.375)
        P(ctx, "spring", "Upper Link Spring", "13", "Spring, upper link", "68-1193", s, (0.3, -0.9, 2.2), (0.2, 0.025, 0.7), (0, 0, 1))
        P(ctx, "pin", "Rod Adjustment Pin", "14", "Rod adjustment pin", "97-0048", s, (0, -X.ROD_Y, 3.7), (0.125, 0.8), (1, 0, 0), ex=(0, -1.0, 2.0))
        P(ctx, "blk", "Upper Link", "15", "Upper link assembly, RHRB", "68-4271", s, (0, -0.9, 2.6), (0.4, 0.2, 1.5), moving="push")
        P(ctx, "pin", "Hair Pin", "16", "Hair pin", "68-1210", s, (0.25, -1.1, 3.1), (0.04, 0.6), (1, 0, 0), m="spring")


def top_case_8700(ctx, nb=False):
    """8700 top case assembly 68-4557 (p.32); NB-8700 top case 68-3933 (p.38). Inside the skill's top case."""
    s = MANUAL + (" p.38" if nb else " p.32")
    lo, hi = bbox(f"{ctx.model} Top Case")
    zc = (lo.z + hi.z) / 2
    zt = hi.z
    P(ctx, "pin", "Latch Release Lever Pin", "3", "Latch release lever pin", "97-0065", s, (0, -0.75, zt - 1.2), (0.11, 1.9), (1, 0, 0))
    P(ctx, "tspring", "Top Case Torsion Spring", "4", "Spring, torsion", "97-0579", s, (0.55, -0.75, zt - 1.2), (0.25, 0.03), (1, 0, 0))
    P(ctx, "blk", "Latch Retracting Lever", "5", "Latch retracting lever", "68-1155", s, (-0.1, -0.85, zt - 1.6), (0.18, 0.5, 1.4), moving="latch")
    if not nb:
        P(ctx, "spring", "L.B. Spring", "7", "L.B. spring", "97-0300", s, (0.3, -0.95, zt - 1.0), (0.2, 0.025, 0.6), (0, 0, 1))
        shell(ctx, "Top Case Chassis", -0.9, 0.9, lo.z + 0.2, zt - 0.1, -1.4, -0.06, "8", "Chassis", "97-0299", s, wall=0.07)
        for k, z in enumerate((zt - 0.6, zt - 2.0, lo.z + 0.7)):
            P(ctx, "pin", f"Top Case Pivot Pin {k + 1}", "9", "Pivot pin", "97-0294", s, (0, -0.75, z), (0.094, 1.85), (1, 0, 0))
        P(ctx, "hpin", "Top Case Spirol Pin", "11", "Spirol pin", "01-0461", s, (-0.5, -0.75, zt - 0.6), (0.094, 0.7), (0, 1, 0))
        P(ctx, "hpin", "Top Case Roll Pin", "12", "Roll pin", "01-0002", s, (0.5, -0.75, lo.z + 0.7), (0.094, 0.7), (0, 1, 0))
        P(ctx, "blk", "Top Slide", "13", "Top slide", "97-0298", s, (0, -X.ROD_Y, lo.z + 0.9), (0.6, 0.5, 1.2), moving="push")
    else:
        P(ctx, "hpin", "Top Case Spirol Pin A", "7", "Spirol pin", "01-0697", s, (-0.5, -0.75, zt - 0.6), (0.094, 0.7), (0, 1, 0))
        P(ctx, "hpin", "Top Case Spirol Pin B", "7", "Spirol pin", "01-0697", s, (0.5, -0.75, zt - 0.6), (0.094, 0.7), (0, 1, 0))
        P(ctx, "spring", "Top Case Spring", "8", "Top case spring", "97-0400", s, (0.3, -0.95, zt - 1.0), (0.2, 0.025, 0.6), (0, 0, 1))
        P(ctx, "blk", "Link Pivot", "9", "Link, pivot", "68-1460", s, (0, -0.8, lo.z + 1.0), (0.3, 0.2, 1.1))
        shell(ctx, "Top Chassis", -0.9, 0.9, lo.z + 0.2, zt - 0.1, -1.4, -0.06, "10", "Top chassis", "97-0402", s, wall=0.07)
        P(ctx, "pin", "Latch Bolt Pivot Pin", "11", "Pivot pin, latch bolt", "97-0394", s, (0, -0.75, zt - 0.4), (0.094, 1.85), (1, 0, 0))
        P(ctx, "hpin", "Top Case Spirol Pin C", "12", "Spirol pin", "01-0461", s, (0, -0.4, zt - 2.0), (0.094, 0.7), (0, 1, 0))
        for k, z in enumerate((zt - 2.0, lo.z + 0.7)):
            P(ctx, "pin", f"Top Case Pivot Pin {k + 1}", "13", "Pivot pin", "97-0294", s, (0, -0.75, z), (0.094, 1.85), (1, 0, 0))
        P(ctx, "blk", "Fusible Link", "14", "Fusible link", "68-0991", s, (0.55, -1.1, zc), (0.3, 0.06, 0.5), m="brass")
        P(ctx, "spring", "Guide Spring", "15", "Guide spring", "68-0419", s, (-0.55, -1.0, zc), (0.16, 0.02, 0.5), (0, 0, 1))
        P(ctx, "screw", "Fire Stop Screw", "16", "#5-40 x 1/4 PH RD HD MS", "01-3563", s, (0.55, -1.15, zc + 0.5), d=(0, 1, 0), head="RH", size="#5", L=0.25)
        P(ctx, "pin", "Fire Stop Pin", "17", "Pin, fire stop", "68-0420", s, (-0.55, -0.9, zc + 0.6), (0.094, 0.5), (0, 0, 1))
        P(ctx, "blk", "Top Rod Link", "18", "Top rod link", "68-1458", s, (0, -X.ROD_Y, lo.z + 0.4), (0.35, 0.35, 0.8))
    # case to door (template: 16 #10-24 holes over chassis, cases and guides -> 4 per case)
    for k, (x, z) in enumerate(((-0.6, lo.z + 0.6), (0.6, lo.z + 0.6), (-0.6, zt - 0.5), (0.6, zt - 0.5))):
        P(ctx, "screw", f"Top Case Mounting Screw {k + 1}", "M5", "Case mounting screw #10-24 x 3/4 PH FL HD", "68-5991",
          INSTR[ctx.model] + "; template 4297: #10-24 tapped holes (16 places)", (x, -0.13, z), d=(0, 1, 0), m="zinc", head="FH", size="#10", L=0.75, ex=(0, -3.0, 2.0))
    ctx.missing.append(("646", "Top strike pack"))


def bottom_case_8700(ctx):
    """8700 bottom case assembly 68-4549 (p.33)."""
    s = MANUAL + " p.33"
    lo, hi = bbox("8700 Bottom Case")
    zb = lo.z
    P(ctx, "blk", "Retractor", "3", "Retractor", "97-0035", s, (0, -0.85, zb + 1.8), (0.5, 0.4, 1.4), moving="latch")
    P(ctx, "pin", "Bottom Rod Adjustment Pin", "4", "Adjustment pin, bottom rod", "97-0084", s, (0, -X.ROD_Y, hi.z - 0.4), (0.125, 0.8), (1, 0, 0))
    shell(ctx, "Bottom Chassis", -0.9, 0.9, zb + 0.1, hi.z - 0.2, -1.4, -0.06, "5", "Bottom chassis", "97-0025", s, wall=0.07)
    P(ctx, "hpin", "Bottom Case Spirol Pin", "7", "Spirol pin", "01-0697", s, (0, -0.75, zb + 0.7), (0.094, 1.85), (1, 0, 0))
    P(ctx, "spring", "Bottom Case Spring", "9", "Spring, compression", "97-0101", s, (0.5, -0.9, zb + 1.2), (0.25, 0.03, 1.2), (0, 0, 1))
    for k, (x, z) in enumerate(((-0.6, zb + 0.5), (0.6, zb + 0.5), (-0.6, hi.z - 0.5), (0.6, hi.z - 0.5))):
        P(ctx, "screw", f"Bottom Case Mounting Screw {k + 1}", "M5", "Case mounting screw #10-24 x 3/4 PH FL HD", "68-5991",
          INSTR[ctx.model] + "; template 4297: #10-24 tapped holes (16 places)", (x, -0.13, z), d=(0, 1, 0), m="zinc", head="FH", size="#10", L=0.75, ex=(0, -3.0, -2.0))
    ctx.missing.append(("624 / 655", "Bottom strike pack"))


def chassis_cvr(ctx, narrow, nb):
    """MD-8600 chassis 68-5069 RHRB (p.12, NB p.14); MD-8400 chassis 68-5945 RHRB (p.4, NB p.6)."""
    page = {(False, False): "p.12", (False, True): "p.14", (True, False): "p.4", (True, True): "p.6"}[(narrow, nb)]
    s = MANUAL + " " + page
    if narrow:
        shell(ctx, f"{ctx.model} Chassis", -0.48, 0.48, -3.9, 3.9, -1.40, -0.06, "7", "Chassis", "68-0486", s)
        P(ctx, "blk", "Lift Lever RHRB", "3", "Lift lever RHRB non-cladded", "68-1645", s, (0.0, -0.95, 1.2), (0.7, 0.14, 0.5))
        P(ctx, "pin", "Lift Lever Pivot Pin", "4", "Lift lever pivot pin", "68-0479", s, (0.3, -0.75, 1.2), (0.094, 1.0), (0, 1, 0))
        P(ctx, "blk", "Lift Arm", "5", "Lift arm", "68-0241", s, (-0.25, -1.15, -0.4), (0.18, 0.14, 4.0), ex=(-1.2, -2.2, 0))
        P(ctx, "pin", "Lift Arm Pivot Pin", "6", "Pivot pin (lift arm)", "68-0239", s, (-0.25, -0.75, 1.5), (0.11, 1.2), (0, 1, 0))
        items = dict(inner="8", rod="9", coil="10", bolt="11", case="12", brod="13", sleeve="14", roll="15", spring="16", bbolt="17", plate="18")
    else:
        shell(ctx, f"{ctx.model} Chassis", -1.15, 1.15, -3.9, 3.9, -1.40, -0.06, "4", "Chassis (RH)", "68-1506", s)
        P(ctx, "blk", "Main Slide", "3", "Main slide", "68-0011", s, (0, -0.75, 0), (0.75, 0.35, 6.6), moving="push")
        P(ctx, "blk", "Lift Lever", "5", "Lift lever", "68-1503", s, (0.55, -1.0, 0.9), (0.9, 0.14, 0.45))
        for k, z in enumerate((2.6, -2.6)):
            P(ctx, "roller", f"Main Slide Roller {k + 1}", "6", "Roller (main slide)", "68-0012", s, (0, -0.75, z), (0.3, 0.6), (1, 0, 0))
            P(ctx, "pin", f"Chassis Pin {k + 1}", "9", "Chassis pin", "68-0323", s, (0, -0.75, z), (0.125, 2.1), (1, 0, 0))
        P(ctx, "hpin", "Spirol Pin", "7", "Spirol pin", "01-4512", s, (0.2, -0.75, 1.5), (0.094, 0.9), (0, 1, 0))
        P(ctx, "pin", "Lift Lever Pivot Pin", "8", "Lift lever pivot pin", "68-0324", s, (0.85, -0.75, 0.9), (0.11, 1.1), (0, 1, 0))
        P(ctx, "blk", "Lift Arm", "10", "Lift arm", "68-0241", s, (-0.8, -1.15, -0.4), (0.18, 0.14, 4.2), ex=(-1.2, -2.2, 0))
        items = dict(inner="11", rod="12", coil="13", bolt="14", case="15", brod="16", sleeve="17", roll="18", spring="19", bbolt="20", plate="21")
    mid = X.DOOR / 2
    lo, hi = bbox(f"{ctx.model} Inner Chassis")
    for k, z in enumerate((hi.z - 0.2, lo.z + 0.2)):
        if nb and k == 1:
            continue
        P(ctx, "hpin", f"Coiled Pin {k + 1}", items["coil"], "Coiled pin", "01-0696", s, (0, mid, z), (0.094, 0.7), (1, 0, 0))
    if not nb:
        blo, bhi = bbox(f"{ctx.model} Bottom Plate")
        bot = blo.z
        P(ctx, "hpin", "Bottom Roll Pin", items["roll"], "Roll pin", "01-4389", s, (0, mid, bot + 1.0), (0.094, 0.6), (1, 0, 0))
        P(ctx, "spring", "Bottom Bolt Spring", items["spring"], "Spring (bottom bolt)", "97-0454", s, (0, mid, bot + 0.25), (0.36, 0.035, 0.9), (0, 0, 1))
        ctx.missing.append(("652", "Strike pack (top/bottom)"))
    else:
        ctx.missing.append(("650", "Top strike pack"))
    return items


def cvr_relabel(ctx, parts, items, narrow, nb):
    page = {(False, False): "p.12", (False, True): "p.14", (True, False): "p.4", (True, True): "p.6"}[(narrow, nb)]
    s = MANUAL + " " + page
    m = ctx.model
    rules = [(f"{m} Inner Chassis", (items["inner"], "Inner chassis assembly", "94-2008")),
             (f"{m} Rod Nut", (items["inner"], "Inner chassis assembly (rod nut)", "94-2008")),
             (f"{m} Top Bolt", (items["bolt"], "Latch bolt assembly", "68-4840")),
             (f"{m} Top Case", (items["case"], "Top case assembly STD", "68-5374")),
             (f"{m} Top Sleeve", (items["rod"], "Top rod MD660T (adjuster sleeve)", "MD660T")),
             (f"{m} Top Rod", (items["rod"], "Top rod", "MD660T")),
             (f"{m} Bottom Rod", (items["brod"], "Bottom rod", "660B")),
             (f"{m} Bottom Sleeve", (items["sleeve"], "Bolt sleeve", "94-0039")),
             (f"{m} Bottom Bolt", (items["bbolt"], "Bottom bolt", "94-0038")),
             (f"{m} Bottom Plate", (items["plate"], "Bottom plate", "68-0888"))]
    relabel_all(parts, rules, s)


def bake(objs):
    """put object transforms into the mesh so the LH mirror and exports treat them like the skill's parts"""
    for o in objs:
        if o.type != 'MESH':
            continue
        mw = o.matrix_world.copy()
        o.rotation_mode = 'XYZ'
        o.data.transform(mw)
        o.matrix_world = Matrix.Identity(4)


def complete(parts, model, size, pn_job):
    """Add every manual part and every fastener to one 80 Series device. Returns (parts, report)."""
    ctx = Ctx(model, pn_job)
    D = X.DEVICES[model]
    lock = D.get("lock")
    narrow = not D["wide"]
    nb = model.startswith("NB-")
    base = model.replace("NB-", "")
    x_chas = -D['w'] / 2 if D['wide'] else -D['bar'] / 2 - D['stem']
    replace_heads(ctx, parts, lock)
    y_base = -0.14                             # top of the chassis base plate (heads bear here)
    holes_w = [(-0.765, 3.345), (0.765, 3.345), (-0.765, -3.345), (0.765, -3.345)]
    holes_n = [(-0.27, 3.35), (0.27, 3.35), (-0.27, -3.35), (0.27, -3.35)]
    instr = INSTR.get(model, "")
    if base == "8500":
        chassis_8500(ctx)
        chassis_screws(ctx, holes_n, y_base, pn="68-2512", src=instr + "; ESTIMATE hole spacing (narrow template not on hand)")
        ctx.est.append("8500 chassis hole spacing")
    elif lock == "mortise":
        chassis_mortise(ctx, narrow)
        lock_900(ctx)
        chassis_screws(ctx, holes_n if narrow else holes_w, y_base, pn="68-2520", src=instr + ": center chassis mounted with (4) #10 screws" + ("; ESTIMATE spacing" if narrow else "; 8800 template 4415H spacing (ASSUMPTION same chassis)"))
        if model == "8900":
            ctx.est.append("8900 chassis inner parts follow the 8300 chassis (p.3); the manual lists only the lock for 8900")
    elif lock == "svr":
        chassis_8700(ctx, nb=nb)
        top_case_8700(ctx, nb=nb)
        if not nb:
            bottom_case_8700(ctx)
        chassis_screws(ctx, holes_w, y_base, pn="68-5991", src=instr + ": (4) #10 flat head screws, corner holes; 8800 template spacing (ASSUMPTION)")
    elif lock == "cvr":
        items = chassis_cvr(ctx, narrow, nb)
        cvr_relabel(ctx, parts, items, narrow, nb)
        if narrow:
            M = mats()
            s = F.screw(f"{model} Chassis Top Screw", "RH", "1/4", 0.5, (0, y_base, 3.4), (0, 1, 0), M["zinc"])
            ctx.add(s, "FF", "Chassis top screw 1/4-20 x 1/2 PH RD HD", "68-3676", instr + " FF (hole 2A)", (0, -3.5, 1.0))
            s = F.screw(f"{model} Chassis Screw", "FH", "#10", 0.75, (0, y_base, -1.6), (0, 1, 0), M["zinc"])
            ctx.add(s, "HH", "Outer to inner chassis screw #10-24 x 3/4 PH FL HD", "68-3676", instr + " HH with washer JJ (hole 5A)", (0, -3.5, -1.0))
            w = F.washer(f"{model} Chassis Screw Washer", 0.42, 0.2, 0.03, (0, y_base - 0.03, -1.6), (0, 1, 0), M["zinc"])
            ctx.add(w, "JJ", "Washer", "68-3676", instr + " JJ", (0, -3.0, -1.0))
        else:
            chassis_screws(ctx, holes_w, y_base, L=0.5, pn="68-4389", src=instr + ": chassis (D) to door with (4) screws AA, #10-24 x 1/2 flat head; 8800 template spacing (ASSUMPTION)", item="AA")
    else:                                      # 8800: chassis 68-4261 from exit_80_manual already added
        chassis_screws(ctx, holes_w, y_base, pn="68-2143", item="not shown",
                       src=MANUAL + " p.48 not shown: screw pack 68-2143 (" + instr + " p.2/p.4 calls the chassis mounting pack 68-3922): "
                       "(4) #10-24 x 3/4 PH FL HD; template 4415H holes 1.530 x 6.690")
        strike_649(ctx, fire="12-" in pn_job.upper())
    rail_screws(ctx, x_chas)
    end_bracket(ctx, 3 if model == "8900" else 2)
    if lock == "mortise":
        lo, hi = bbox(f"{model} Lock Front")
        relabel_all(parts, [(f"{model} Lock Front", ("L7", "Front RHRB", "99-0216")), (f"{model} Lock Case", ("L1", "Case assembly", "99-2351")),
                            (f"{model} Latch Bolt", ("L20", "Latchbolt assembly", "99-2247")), (f"{model} Anti-friction", ("L6", "Anti-friction latchbolt", "99-0075")),
                            (f"{model} Auxiliary Latch", ("L5", "Guard bolt assembly RHRB", "99-0280")), (f"{model} Set Screw Hole", ("L9", "Cylinder set screw hole", "99-0078"))],
                    MANUAL + " p.92")
    if lock == "svr":
        s32, s33 = MANUAL + (" p.38" if nb else " p.32"), MANUAL + " p.33"
        relabel_all(parts, [(f"{model} Top Case", ("1", "Top cover", "97-0392" if nb else "97-0018")), (f"{model} Top Latch", ("6", "Top case latch bolt" if nb else "Latch bolt", "68-1153" if nb else "97-0296")),
                            (f"{model} Top Rod Adjuster", ("10", "Top rod adjuster", "68-1455")), (f"{model} Top Rod", ("14", "Top rod", "670T")),
                            (f"{model} Top Guide", ("15", "Rod guide", "97-0020"))], s32)
        relabel_all(parts, [(f"{model} Bottom Case", ("1", "Bottom cover", "97-0018")), (f"{model} Bottom Latch", ("6", "Bottom latch bolt", "97-0053")),
                            (f"{model} Bottom Rod Adjuster", ("8", "Rod adjustment nut", "97-0572")), (f"{model} Bottom Rod", ("10", "Bottom rod", "670B")),
                            (f"{model} Bottom Guide", ("11", "Rod guide", "97-0020"))], s33)
    cover = {"8500": ("1", "Cover", "68-0495", "p.10"), "8300": ("6", "Cover", "68-0496", "p.3"), "8900": ("6", "Cover (wide, ASSUMPTION)", "68-0496", "p.3"),
             "8700": ("1", "Chassis cover", "68-0405", "p.28"), "8600": ("1", "Chassis cover", "68-0407", "p.12"), "8400": ("1", "Chassis cover, narrow", "68-0496", "p.4")}.get(base)
    if cover:
        relabel_all(parts, [(f"{model} Chassis Cover", cover[:3])], MANUAL + " " + cover[3])
    if base == "8500":
        relabel_all(parts, [(f"{model} Latch Bolt", ("7", "Latchbolt assembly (Std)", "68-6021"))], MANUAL + " p.10")
    relabel_all(parts, [("80 End Cap", ("2", "End cap", "68-0879"))], "8800 instructions A6770P p.2 screw packs and parts: 68-0879 end cap")
    bake(parts + ctx.parts)
    return parts + ctx.parts, ctx
