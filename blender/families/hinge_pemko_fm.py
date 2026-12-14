"""Pemko FM_HD1 full mortise continuous geared hinge (83, 85, 95, 107, 119): the person's approved Dropbox models
(Claude Master/Opening Builder Models), built by their script hinge_pemko_fm_v01.py, vendored unchanged in
families/dropbox/_scripts (cross section traced from Pemko drawing AADSS1051129; hole rows from templates FM83_1100,
FM85_STD_HD1, FM95_1100, FM120_STD_HD1; 107 and 119 are the 120 field cut from the bottom).
This wrapper points the script at the vendored copy, stops before its Blender timer, and adds what the program needs:
part tags, a screw in every countersunk hole (person's rule 12/14), the polymer bearings, the geared motion as solved
poses, and the manifest.
v02 (12/14, person "start by rebuilding the 5 Pemko FM hinges"; Inspector v0.37.0 rejected v01 for no bearings and
wrong screws):
  - Screws: #12-24 x 7/16 flat head undercut, Type C thread-forming, #3 Phillips, both leaves: installation
    instructions 81139 (MDI 1051132) p.2 steps 5 and 8. The catalog (MDI 1015059 p.68) says 12-24 x 11/16; the
    installation instructions win (person's rule: parts manuals and install instructions first, catalog as backup).
  - Polymer blended bearings: catalog p.68 ("each geared leaf rotates ... riding on proprietary polymer blended
    bearings ... held together by a full-length channel cap"; "uniform bearing spacing for the full length").
    No document gives their shape, length or spacing. Placed where drawing AADSS1051129 shows the only sliding fit:
    the cap's round journals inside each leaf's round socket. Shape = a C-shaped liner filling that gap, 1" long,
    one per socket at a uniform pitch of 6" max, ends 2" in. ESTIMATES, labeled.
Axes as the script: X across the gap (frame -X, door +X), barrel +Y, length Z centred on the origin. Built closed.
"""
import os, math
import bpy
from mathutils import Vector
from obm_core import mat, tag, parent, IN

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dropbox")
SCRIPT = "hinge_pemko_fm_v01.py"
LENGTHS = (83, 85, 95, 107, 119)
# Installation instructions 81139 (MDI 1051132) p.2 step 5: #12-24 x 7/16" thread forming screws, #3 Phillips;
# catalog p.68: flat head undercut, Type C thread-forming. The script's countersink (0.38" head, 82 deg) fits a #12 FH.
SCREW = ("FH", "#12", 0.4375, "#12-24 x 7/16\" FH undercut, Type C thread-forming, #3 Phillips")
# Bearings (ESTIMATE: no document gives shape, length or spacing). Socket centres and radii from the script's trace:
# leaf socket r = 20 px, cap journal r = 17 px (K = 281.6 px/in) -> the liner fills r 0.0615-0.0700.
BRG_R = (0.0615, 0.0700)
BRG_LEN, BRG_PITCH, BRG_END = 1.0, 6.0, 2.0
# arc of each liner (deg, +Y up): inside the leaf's socket arc, clear of the cap's neck
BRG_ARC = {-1: (-80.0, 140.0), 1: (40.0, 260.0)}


def _bearing_z(L):
    span = L - 2 * BRG_END - BRG_LEN
    n = max(1, math.ceil(span / BRG_PITCH))
    return [L / 2 - BRG_END - BRG_LEN / 2 - span * i / n for i in range(n + 1)]


def _liner(name, cx, a0, a1, zc, m, seg=24):
    """C-shaped polymer liner around the axis (cx, 0), length BRG_LEN centred at zc (inches)."""
    import bmesh
    from obm_core import obj_from_bm
    ri, ro = BRG_R
    bm = bmesh.new()
    ang = [math.radians(a0 + (a1 - a0) * i / seg) for i in range(seg + 1)]
    ring = lambda r, z: [bm.verts.new((cx + r * math.cos(a), r * math.sin(a), z)) for a in ang]
    z0, z1 = zc - BRG_LEN / 2, zc + BRG_LEN / 2
    io, oo, it, ot = ring(ri, z0), ring(ro, z0), ring(ri, z1), ring(ro, z1)
    for i in range(seg):
        bm.faces.new((io[i], oo[i], oo[i + 1], io[i + 1]))
        bm.faces.new((it[i], it[i + 1], ot[i + 1], ot[i]))
        bm.faces.new((oo[i], ot[i], ot[i + 1], oo[i + 1]))
        bm.faces.new((io[i], io[i + 1], it[i + 1], it[i]))
    for k in (0, seg):
        q = (io[k], it[k], ot[k], oo[k])
        bm.faces.new(q if k == 0 else q[::-1])
    return obj_from_bm(name, bm, m)


def _load():
    src = open(os.path.join(DIR, "_scripts", SCRIPT)).read()
    src = src.replace('root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")', "root = _DIR")
    src = src[:src.rindex("todo = list(JOBS)")]
    g = {"__name__": "obm_dropbox", "_DIR": DIR}
    exec(compile(src, SCRIPT, "exec"), g)
    return g


def _screw_points(g, L, side):
    """Head bearing point and shank direction of every hole the script's cutters() drills (same arithmetic)."""
    K = g["K"]; end = 956
    inner, outer = ((0.5 + 0.875), 0.5) if side < 0 else ((0.4375 + 0.875), 0.4375)
    pts = []
    for row, single in g["holes"](L, g["JOBS"][L]):
        for dist in ([inner] if single else [inner, outer]):
            y = (357 - end) / K + dist; py = 357 - y * K
            face = ((562 - 12 * (py - 370) / 586) - 565.5) / K if side < 0 else ((567 + 13 * (py - 372) / 521) - 565.5) / K
            pts.append(((face, y, L / 2 - row), (side, 0.0, 0.0)))
    return pts


def build(job):
    L = int(job.get("length", 83))
    if L not in LENGTHS:
        raise ValueError(f"FM{L}: the Dropbox Pemko FM models are {', '.join(map(str, LENGTHS))}")
    pn = job.get("part_number", "")
    g = _load()
    rep = g["build"](L)
    O = bpy.data.objects
    names = {"Frame Leaf": ("Frame leaf", "1", (-1.2, 0, 0), ""), "Door Leaf": ("Door leaf", "2", (1.2, 0, 0), "swing"),
             "Cap": ("Gear cap (covers the geared knuckles)", "3", (0, 1.2, 0), "swing")}
    for o in list(O):
        if o.name in names:
            c, it, ex, mv = names[o.name]; tag(o, c, it, ex, mv, pn)
            o["obm_source"] = f"{SCRIPT} (person's approved Dropbox model Pemko_FM_ContHinge{L}_NA_v01)"
            # the script's countersink booleans leave zero-length edges (closed, but merging them opens slivers):
            # keep the mesh exactly as the script made it, and check it watertight as made
            o["obm_no_merge"] = True
    import fasteners as F
    steel = mat("Screw Steel", (0.55, 0.56, 0.58), 0.35)
    hd, size, ln, desc = SCREW
    count = {}
    for leaf_name, side in (("Frame Leaf", -1), ("Door Leaf", 1)):
        leaf = O[leaf_name]; s0 = leaf_name.split()[0]
        for at, d in _screw_points(g, L, side):
            count[s0] = count.get(s0, 0) + 1
            s = F.screw(f"{s0} Leaf Screw {count[s0]}", hd, size, ln, at, d, steel)
            tag(s, f"Hinge screw, {s0.lower()} leaf ({desc})", "4", (1.6 * side, 0, 0), "", pn)
            s["obm_source"] = "hole from the template rows in " + SCRIPT + "; screw from installation instructions 81139 (MDI 1051132) p.2 step 5"
            parent(s, leaf)
    poly = mat("Polymer Bearing", (0.08, 0.08, 0.08), 0.6, 0.0)
    nb = 0
    for leaf_name, side in (("Frame Leaf", -1), ("Door Leaf", 1)):
        a0, a1 = BRG_ARC[side]
        for zc in _bearing_z(L):
            nb += 1
            b = _liner(f"{leaf_name.split()[0]} Bearing {nb}", side * g["AX"], a0, a1, zc, poly)
            tag(b, f"Polymer blended bearing ({leaf_name.split()[0].lower()} leaf socket)", "5", (0.8 * side, 0, 0), "", pn)
            b["obm_source"] = "catalog MDI 1015059 p.68 (polymer blended bearings, uniform spacing); place from drawing AADSS1051129; shape, length, spacing ESTIMATE"
            parent(b, O[leaf_name])
    # geared motion: the script's pose() solved every 5 deg (cap turns half the door angle, the door rolls around it)
    degs = list(range(0, 181, 5)); parts = {"Door Leaf": [], "Cap": []}
    for a in degs:
        g["pose"](a)
        for k in parts:
            m = O[k].matrix_world
            t = m.translation / IN
            parts[k].append([round(t.x, 5), round(t.y, 5), round(t.z, 5), round(m.to_euler().z, 6)])
    g["pose"](0)
    return {
        "family": "hinge_pemko_fm", "length": L, "part_number": pn,
        "source": f"person's approved Dropbox model Pemko_FM_ContHinge{L}_NA_v01, built by {SCRIPT} (unchanged copy)",
        "estimates": [
            "no document gives it: cross section inside the outline (gear teeth, sockets, cap journals) traced from drawing AADSS1051129, which dimensions only 25/32 wide, 23/32 cap, 1-7/8 leaf, 5/16 gap",
            f"no document gives it: polymer bearing shape, length ({BRG_LEN:g}\") and spacing (uniform, {BRG_PITCH:g}\" max, {BRG_END:g}\" from the ends); catalog p.68 names them and says the spacing is uniform; placed in the cap journal / leaf socket fit shown on drawing AADSS1051129",
            "note: FirePins (instructions p.3) are for 3-hour doors only and are not named in the part number",
            "note: screws #12-24 x 7/16 per installation instructions 81139 p.2; the catalog p.68 says 11/16",
            "note: leaf meshes have zero-length edges at the countersinks (from the script's booleans); watertight as built, not after merging"],
        "screws": count,
        "bearings": nb,
        "nonmanifold": rep,
        "axes": {"up": "Z (Blender) = Y (program)", "gap": "X (frame -X, door +X)"},
        "motions": {"swing": {"type": "pose", "axis": [0, 0, 1], "range_deg": [0, 180]}},
        "poses": {"deg": degs, "parts": parts},
        "published": [
            {"label": "Length", "value": L, "tol": 0.01, "measure": {"kind": "size", "node": "Frame Leaf", "axis": "z"}},
            {"label": "Width (drawing AADSS1051129: 25/32)", "value": 0.78125, "tol": 0.01, "measure": {"kind": "size", "node": "Cap", "axis": "x"}},
        ],
    }
