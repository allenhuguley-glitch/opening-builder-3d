"""McKinney TA2714 five-knuckle full mortise hinge, rebuilt 12/22/2026 only from documents on mckinneyhinge.com
(person 12/21): sizes and hole positions from template 55319, shape from the catalog.

hinge_5k.py stays frozen: it is behind the approved v01 models. This family differs in what template 55319's end view
and the catalog give: the swaged neck (outer face tangent to the barrel, inner face meeting it square), the pin size
that follows from barrel and gauge, one-piece bearings, the notches cut in each leaf, and the wide screw holes.

Inches. Pin axis = Z and origin of every part. Modeled open 180 deg: frame leaf (3 knuckles) +X, door leaf
(2 knuckles) -X, screw face toward -Y at y = +G.
"""
import math
import bmesh
import fasteners as F
from obm_core import finish_mat, finish_variant, obj_from_bm, parent, prism, revolve, boolean, tag

CATEGORY = "Butt hinges"
TEMPLATE = "McKinney template 55319, 9/23 (MDI 1254032)"
CATALOG = "McKinney full line catalog (MDI 1010289)"
PICTURE = "TA2314/TA2714 26D picture on mckinneyhinge.com (AADSS1184653)"
NONE = "no document gives it: "

SPECS = {
    "TA2714 4-1/2 x 4-1/2": dict(
        H=4.5, W=4.5, T=0.134, D=0.603, S=1 + 29 / 32, G=1 / 32,
        holes=[(0.508, 1.0), (1.633, 0.375), (2.867, 0.375), (3.992, 1.0)],
        # top to bottom; F = frame leaf knuckle, D = door leaf knuckle, B = bearing
        stack=[("F", 0.831), ("D", 0.689), ("B", 0.264), ("F", 0.932), ("B", 0.264), ("D", 0.689), ("F", 0.831)],
        pin_play=0.0025, joint=0.004, csink=0.450, drill=0.337, tip_h=0.115, notch=0.385, notch_r=0.036, plug_stem=0.150),
}

VALUES = [  # key, label, source ("" = guess), note
    ("H", "Leaf height", TEMPLATE, ""), ("W", "Open width", TEMPLATE, ""),
    ("T", "Leaf thickness (gauge)", TEMPLATE + "; " + CATALOG + " p.37", ""), ("D", "Barrel diameter", TEMPLATE, ""),
    ("S", "Leaf edge to swage line", TEMPLATE, ""),
    ("G", "Leaf face to pin center plane", TEMPLATE, "half of the 1/16 gap between closed leaves"),
    ("holes", "Screw holes [from end, in from leaf edge]", TEMPLATE, ""),
    ("stack", "Knuckle and bearing heights", "", f"measured off the {PICTURE}, scaled to the 4.5 height; the catalog p.37 photo agrees within .02"),
    ("pin_play", "Pin clearance per side", "", "pin diameter .330 = barrel .603 - two gauges .268 - clearance"),
    ("joint", "Clearance at each knuckle joint, per side", "", ""),
    ("csink", "Countersink diameter", "", f"measured off the {PICTURE}"),
    ("drill", "Screw hole diameter", "", f"measured off the {PICTURE}; the template draws it smaller but gives no size"),
    ("tip_h", "Button tip and plug height", "", f"measured off the {PICTURE}"),
    ("notch", "Pin center to the edge of the leaf notches", "", f"measured off the {PICTURE}"),
    ("notch_r", "Leaf notch corner radius", "", f"measured off the {PICTURE}"),
    ("plug_stem", "Bottom plug stem length", "", "hidden inside the barrel"),
]
PARTS = [("Frame leaf (3 knuckles)", "1"), ("Door leaf (2 knuckles)", "2"), ("Oil-impregnated bearing", "3"),
         ("Pin with button tip", "4"), ("Bottom plug (button)", "5"), ("Hinge screw", "6")]
EDGE = 0.010        # edge break on knuckles, bearings and tips
SEG = 96
SCREW = "#12-24 x 1/2\" flat head machine screw"


def _knuckle(s, sx, a, b, m):
    """One knuckle with its swaged neck: a single closed outline lofted a..b, so no seams or slivers."""
    R, G, T, neck = s["D"] / 2, s["G"], s["T"], s["W"] / 2 - s["S"]
    # outer face: straight from the swage line, tangent to the barrel (template end view)
    t0 = math.atan2(G + T, neck) + math.acos(R / math.hypot(neck, G + T))
    # inner face: from the swage line, square onto the barrel (template end view)
    t1 = 2 * math.pi + math.atan2(G, neck) + math.radians(5)
    n = 84
    arc = [t0 + (t1 - t0) * i / n for i in range(n + 1)]

    def outline(r):
        return ([(neck + 0.004, G), (neck + 0.004, G + T), (neck, G + T)] +
                [(r * math.cos(t), r * math.sin(t)) for t in arc] + [(neck, G)])

    bm = bmesh.new()
    rings = [[bm.verts.new((sx * x, y, z)) for x, y in outline(r)]
             for z, r in ((a, R - EDGE), (a + EDGE, R), (b - EDGE, R), (b, R - EDGE))]
    bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    for lo, hi in zip(rings, rings[1:]):
        for i in range(len(lo)):
            j = (i + 1) % len(lo)
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return obj_from_bm("k", bm, m)


def _cutter(rings, axis, center, m, seg):
    """Solid round cutter from (r, h) rings with capped ends (revolve() leaves a needle on the axis)."""
    cx, cy, cz = center
    bm = bmesh.new()
    loops = []
    for r, h in rings:
        pts = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        loops.append([bm.verts.new((cx + u, cy + v, cz + h) if axis == 'Z' else (cx + u, cy + h, cz + v)) for u, v in pts])
    bm.faces.new(loops[0]); bm.faces.new(loops[-1])
    for lo, hi in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return obj_from_bm("cut", bm, m)


def _ends(s, z0, z1):
    """Knuckle ends: a joint gap between knuckles, none at the hinge ends (the leaf edge runs straight to the barrel)."""
    h = s["H"] / 2
    return (z0 if z0 < -h + 1e-6 else z0 + s["joint"]), (z1 if z1 > h - 1e-6 else z1 - s["joint"])


def _plate(s, sx, ends, m, name):
    """Flat leaf: edge outline with a tab at each knuckle and rounded corners where the notches are cut."""
    H, W, T, G = s["H"], s["W"], s["T"], s["G"]
    neck, x, r = W / 2 - s["S"], s["notch"], s["notch_r"]
    pts = [(W / 2, -H / 2), (W / 2, H / 2)]
    for a, b in sorted(ends, reverse=True):
        arc = [i * math.pi / 16 for i in range(9)]
        if b < H / 2 - 1e-6:
            pts += [(x - r + r * math.cos(t), b + r - r * math.sin(t)) for t in arc]
        pts += [(neck, b), (neck, a)]
        if a > -H / 2 + 1e-6:
            pts += [(x - r + r * math.sin(t), a - r + r * math.cos(t)) for t in arc]
    if sorted(ends)[0][0] > -H / 2 + 1e-6:
        pts.append((x, -H / 2))
    if max(b for _, b in ends) < H / 2 - 1e-6:
        pts.insert(2, (x, H / 2))
    bm = bmesh.new()
    front, back = ([bm.verts.new((sx * u, y, v)) for u, v in pts] for y in (G, G + T))
    bm.faces.new(front); bm.faces.new(back)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((front[i], front[j], back[j], back[i]))
    return obj_from_bm(name, bm, m)


def _leaf(s, kind, sx, name, seg, m):
    H, W, T, G = s["H"], s["W"], s["T"], s["G"]
    bore = s["D"] / 2 - T
    ends = [_ends(s, z0, z1) for k, z0, z1 in seg if k == kind]
    leaf = _plate(s, sx, ends, m, name)
    for a, b in ends:
        boolean(leaf, _knuckle(s, sx, a, b, m), 'UNION')
    boolean(leaf, _cutter([(bore, -H), (bore, H)], 'Z', (0, 0, 0), m, SEG), 'DIFFERENCE')
    r0, r1 = s["csink"] / 2, s["drill"] / 2
    slope = math.tan(math.radians(41))
    for top, off in s["holes"]:
        cut = _cutter([(r0 + 0.05 * slope, -0.05), (r1, (r0 - r1) / slope), (r1, T + 0.05)], 'Y',
                      (sx * (W / 2 - off), G, H / 2 - top), m, 64)
        boolean(leaf, cut, 'DIFFERENCE')
    return leaf


def _button(s, bottom, m, name):
    """Button tip on its stem: pin (top) or plug (bottom), as (r, z) turned about the pin axis."""
    h, R, rp = s["H"] / 2, s["D"] / 2, s["D"] / 2 - s["T"] - s["pin_play"]
    r, t = R, s["tip_h"]
    e = 0.012 if bottom else 0.035      # the catalog shows a rounded button on top and a crisp plug below
    # groove under the button, side, rounded edge, slight crown
    head = [(R - 0.022, h), (R - 0.022, h + 0.010), (r - 0.006, h + 0.010), (r, h + 0.016)]
    head += [(r - e + e * math.cos(a), h + t - 0.008 - e + e * math.sin(a)) for a in (i * math.pi / 12 for i in range(7))]
    end = h - s["plug_stem"] if bottom else -h + s["plug_stem"] + 0.01
    prof = [(0.0005, end), (rp, end), (rp, h)] + head + [(r * 0.5, h + t - 0.002), (0.0005, h + t)]
    if bottom:
        prof = [(x, -z) for x, z in prof]
    return revolve(prof, name, m, SEG)


def build(job):
    if job.get("nrp"):
        raise ValueError("NRP is not modeled in this family")
    s = SPECS[job["spec"]]
    pn = job.get("part_number", "")
    H, W, G, R = s["H"], s["W"], s["G"], s["D"] / 2
    steel = finish_mat(job.get("finish", "US26D"))
    brg = finish_variant(job.get("finish", "US26D"), "Bearing", rough_scale=0.9, shade=1.2)
    z, seg = H / 2, []
    for k, n in s["stack"]:
        seg.append((k, z - n, z)); z -= n
    if abs(z + H / 2) > 1e-6:
        raise ValueError("knuckle stack does not add up to the hinge height")

    frame = _leaf(s, "F", 1, "Frame Leaf", seg, steel)
    door = _leaf(s, "D", -1, "Door Leaf", seg, steel)
    tag(frame, PARTS[0][0], "1", (1.5, 0, 0), "", pn)
    tag(door, PARTS[1][0], "2", (-1.5, 0, 0), "swing", pn)
    ri, ro = R - s["T"], R
    for name, dz, (_, z0, z1) in zip(("Upper", "Lower"), (0.6, -0.6), [q for q in seg if q[0] == "B"]):
        a, b = z0 + s["joint"], z1 - s["joint"]
        o = revolve([(ri, a), (ro - EDGE, a), (ro, a + EDGE), (ro, b - EDGE), (ro - EDGE, b), (ri, b)], f"Bearing {name}", brg, SEG)
        tag(o, PARTS[2][0], "3", (0, -1.0, dz), "", pn)
    tag(_button(s, False, steel, "Pin"), PARTS[3][0], "4", (0, 0, 3.0), "", pn)
    tag(_button(s, True, steel, "Bottom Plug"), PARTS[4][0], "5", (0, 0, -2.0), "", pn)

    # the head is slightly smaller than the countersink, so it seats just below the leaf face
    head_r = F.DIA["#12"] / 2 * F.HEADS["FH"][0]
    sink = (s["csink"] / 2 - head_r) / math.tan(math.radians(41))
    for leaf, sx, side in ((frame, 1, "Frame"), (door, -1, "Door")):
        for i, (top, off) in enumerate(s["holes"]):
            o = F.screw(f"{side} Leaf Screw {i + 1}", "FH", "#12", 0.5, (sx * (W / 2 - off), G + sink, H / 2 - top), (0, 1, 0), steel)
            tag(o, f"{PARTS[5][0]}, {side.lower()} leaf ({SCREW})", "6", (0, -1.2, 0), "", pn)
            o["obm_source"] = f"{TEMPLATE}; {CATALOG} p.37"
            parent(o, leaf)

    def size(label, value, **measure):
        return {"label": label, "value": value, "tol": 0.005, "measure": measure}
    return {
        "family": "hinge_mck_5k", "spec": job["spec"], "nrp": False, "part_number": pn,
        "source": f"{TEMPLATE}; {CATALOG} p.9, 11, 12, 37; {PICTURE}",
        "estimates": [f"{NONE}{label.lower()}" + (f" ({note})" if note else "") for _, label, src, note in VALUES if not src]
                     + [f"{NONE}edge breaks .010 on knuckles and bearings, tip edge .035 top and .012 bottom",
                        f"{NONE}screw head and recess proportions (size and length are from {TEMPLATE})"],
        "values": [{"key": k, "label": label, "unit": "in", "required": bool(src), "value": s[k],
                    "from": "document" if src else "estimate", "where": src or NONE + (note or "guess")} for k, label, src, note in VALUES],
        "not_modeled": ["ASSA ABLOY stamp on the leaf (shown in the catalog photo, no drawing)",
                        "#12 x 1-1/4 wood screws (used instead of machine screws in wood)"],
        "axes": {"up": "Z (Blender) = Y (program)", "pin_axis": "origin"},
        "motions": {"swing": {"type": "rotate", "axis": [0, 0, 1], "origin": [0, 0, 0], "range_deg": [0, 180]}},
        "published": [size("Leaf height", H, kind="size", node="Door Leaf", axis="z"),
                      size("Open width (leaf edge to leaf edge)", W, kind="span", a="Door Leaf", b="Frame Leaf", axis="x"),
                      size("Barrel diameter D", s["D"], kind="size", node="Frame Leaf", axis="y")],
    }
