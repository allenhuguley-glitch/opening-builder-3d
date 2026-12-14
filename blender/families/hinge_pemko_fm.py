"""Pemko FM_HD1 full mortise continuous geared hinge (83, 85, 95, 107, 119): the person's approved Dropbox models
(Claude Master/Opening Builder Models), built by their script hinge_pemko_fm_v01.py, vendored unchanged in
families/dropbox/_scripts (cross section traced from Pemko drawing AADSS1051129; hole rows from templates FM83_1100,
FM85_STD_HD1, FM95_1100, FM120_STD_HD1; 107 and 119 are the 120 field cut from the bottom).
This wrapper points the script at the vendored copy, stops before its Blender timer, and adds what the program needs:
part tags, a screw in every countersunk hole (person's rule 12/14), the geared motion as solved poses, and the manifest.
Axes as the script: X across the gap (frame -X, door +X), barrel +Y, length Z centred on the origin. Built closed.
"""
import os, math
import bpy
from mathutils import Vector
from obm_core import mat, tag, parent, IN

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dropbox")
SCRIPT = "hinge_pemko_fm_v01.py"
LENGTHS = (83, 85, 95, 107, 119)
# Countersink in the script: 0.38" head, 0.22" shank, 82 deg -> #12 flat head. Length: ESTIMATE.
SCREW = ("FH", "#12", 0.75, "#12 x 3/4\" flat head screw")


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
            s["obm_source"] = f"hole from {SCRIPT}; #12 from the countersink, length ESTIMATE"
            parent(s, leaf)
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
        "estimates": ["cross section trace and screw sizes (script note)", "bearings and FirePins not modeled (script note)",
                      "hinge screws #12 x 3/4 FH: size from the countersink, length ESTIMATE",
                      "leaf meshes have zero-length edges at the countersinks (from the script's booleans); watertight as built, not after merging"],
        "screws": count,
        "nonmanifold": rep,
        "axes": {"up": "Z (Blender) = Y (program)", "gap": "X (frame -X, door +X)"},
        "motions": {"swing": {"type": "pose", "axis": [0, 0, 1], "range_deg": [0, 180]}},
        "poses": {"deg": degs, "parts": parts},
        "published": [
            {"label": "Length", "value": L, "tol": 0.01, "measure": {"kind": "size", "node": "Frame Leaf", "axis": "z"}},
        ],
    }
