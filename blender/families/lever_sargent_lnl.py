"""Sargent L lever on the LN rose (LNL), built from scratch: lever + rose of the 8200 "LNL" trim (person 12/19).

Replaces the earlier LNL lever files (v02 / v04, lever_trim.py + lever_trim_l3.py). Nothing of that geometry is reused:
the lever is the visual hull of two outlines that are each read from a source, never fitted to a picture afterward.
  plan     (u, v): the catalog's own L plan drawing, 8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, traced from the
                   page at display resolution: length 5, projection 2-3/8, tip 5/16 from the door (numbers win; the drawing
                   is not to scale up/down, so the vertical scale is set from the two printed heights).
  elevation (u, w): the lever's front view, read off the person's straight-on front view of the LNL lever (uploaded 12/19/2026; shape only), scaled so the lever is the
                   viewer's camera angle and depth shift taken out (docs/reference/sargent-lnl-lever/README.md). Every
                   elevation value is "no document gives it".
  hull = plan prism ∩ elevation prism, edges rounded, joined to the round shank (plan stem width 1.12 = 2 x 0.56).
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0. u runs from the shank's back edge
(0) to the tip (5); world x = SHANK_R - u, so a RH lever points toward -X (LH is mirrored). Inches inside, meters out.
The motion, x-ray tags, spindle, adapter plate and screws are the shared Sargent LN trim kit from lever_trim.py (the kit is
not lever geometry; the lever and rose here are new).
Job: {"family": "lever_sargent_lnl", "lever": "L", "rose": "LN", "hand": "RH", "part_number": "LNL 26D (trim)",
      "finish": "US26D", "name": "Sargent_LNL_Lever_RH_v05"}
"""
import math, bmesh, bpy
from obm_core import finish_mat, obj_from_bm, revolve, cylinder, boolean, bevel, tag, IN
from families import lever_trim as LT

CAT = "SARGENT 7800/8200 Series Mortise Lock Catalog 90115 (AADSS1004639 / MDI 1004639)"
SHANK_R = 0.56   # catalog p.11 L plan drawing: stem 1.12 wide (drawn on the horizontal, to-scale axis)

SPECS = {
    "LNL": dict(
        length=5.0, proj=2.375, tip=0.3125,      # catalog p.11, L lever plan drawing
        shank_r=SHANK_R, bar_inner_v=2.012,       # inner face of the bar, read off the same drawing (drawing height scale set by the printed 2-3/8 and 5/16)
        rose="LN", rose_dia=2.0,   # catalog p.11 LN rose 2 (the person's straight-on view shows 2.77 across: job option rose_dia=2.75 draws it that size)
        # plan outline of the bar (u, v) inches, traced from the p.11 drawing (stem removed: it is the round shank)
        plan=[
        (0.032, 2.307), (0.007, 2.226), (0.011, 2.134), (0.046, 2.061), (0.117, 2.024), (0.211, 2.014),
        (0.310, 2.012), (0.410, 2.012), (0.510, 2.012), (0.611, 2.012), (0.711, 2.012), (0.811, 2.012),
        (0.911, 2.012), (1.011, 2.012), (1.112, 2.012), (1.212, 2.012), (1.312, 2.012), (1.412, 2.012),
        (1.513, 2.012), (1.613, 2.012), (1.713, 2.012), (1.813, 2.012), (1.913, 2.012), (2.014, 2.012),
        (2.114, 2.012), (2.214, 2.012), (2.314, 2.012), (2.415, 2.012), (2.515, 2.012), (2.615, 2.012),
        (2.715, 2.010), (2.815, 2.006), (2.915, 2.000), (3.015, 1.992), (3.117, 1.983), (3.217, 1.971),
        (3.318, 1.956), (3.418, 1.939), (3.518, 1.918), (3.616, 1.893), (3.713, 1.864), (3.809, 1.830),
        (3.903, 1.791), (3.994, 1.748), (4.082, 1.698), (4.165, 1.641), (4.243, 1.577), (4.312, 1.505),
        (4.370, 1.417), (4.415, 1.320), (4.456, 1.219), (4.495, 1.117), (4.536, 1.017), (4.579, 0.917),
        (4.621, 0.817), (4.666, 0.718), (4.713, 0.619), (4.761, 0.524), (4.813, 0.436), (4.871, 0.359),
        (4.934, 0.312), (4.985, 0.323), (5.000, 0.390), (4.988, 0.482), (4.965, 0.586), (4.940, 0.693),
        (4.914, 0.799), (4.885, 0.905), (4.855, 1.009), (4.822, 1.113), (4.788, 1.218), (4.751, 1.320),
        (4.712, 1.422), (4.669, 1.520), (4.623, 1.609), (4.573, 1.695), (4.515, 1.776), (4.447, 1.850),
        (4.370, 1.915), (4.287, 1.973), (4.201, 2.026), (4.112, 2.074), (4.020, 2.117), (3.926, 2.154),
        (3.830, 2.187), (3.733, 2.216), (3.635, 2.243), (3.536, 2.267), (3.437, 2.288), (3.337, 2.306),
        (3.236, 2.320), (3.135, 2.332), (3.034, 2.342), (2.933, 2.351), (2.833, 2.361), (2.733, 2.370),
        (2.633, 2.374), (2.533, 2.375), (2.433, 2.375), (2.332, 2.375), (2.232, 2.375), (2.132, 2.375),
        (2.032, 2.375), (1.932, 2.375), (1.832, 2.375), (1.732, 2.375), (1.631, 2.375), (1.531, 2.375),
        (1.431, 2.375), (1.331, 2.375), (1.230, 2.375), (1.130, 2.375), (1.030, 2.375), (0.930, 2.375),
        (0.830, 2.375), (0.730, 2.375), (0.630, 2.375), (0.529, 2.375), (0.429, 2.375), (0.329, 2.375),
        (0.229, 2.374), (0.134, 2.367), (0.057, 2.336)
        ],
        # elevation (u, w) inches about the hub axis (w = 0 is the rose center): top and bottom edges of the bar, person's straight-on front view
        top=[(0.56, 0.510), (1.0, 0.545), (1.5, 0.565), (2.0, 0.573), (2.5, 0.573), (3.0, 0.560), (3.5, 0.547), (4.0, 0.515), (4.5, 0.477), (5.1, 0.420)],
        bot=[(0.56, -0.554), (1.0, -0.575), (1.5, -0.597), (2.0, -0.611), (2.5, -0.611), (3.0, -0.599), (3.5, -0.579), (4.0, -0.547), (4.5, -0.503), (5.1, -0.440)],
        hub_end_a=0.55, neck_r=0.47, edge_r=0.045,
        source=CAT + " p.11: L lever 5 long x 2-3/8 projection, tip 5/16 from the door (plan drawing traced); LN rose 2 dia x 5/16 (p.11); "
               "bar heights from the person's straight-on front view (shape only)",
        estimates=[
            "no document gives it: bar height (elevation top and bottom edges) read off the person's straight-on front view (shape only) at 156.2 px/in, which makes the lever the catalog's 5 in long; accurate to about 0.03 in. Where the rose hides the edges (first 1.5 in) they are interpolated",
            "no document gives it: the hub end of the bar is a half ellipse (0.55 across, about the catalog's half stem width, x 0.532 high; the picture shows 0.50) centered on the rose/shank axis, from the front view; the neck behind it (r 0.47) is hidden",
            "no document gives it: bar plan thickness (0.36 in at the shank, 0.13 in at the tip) taken off the p.11 plan drawing, whose drawn vertical scale is stretched; only the printed 2-3/8 and 5/16 heights are exact",
            "no document gives it: edge rounding 0.045 in on the bar and shank (the catalog shows a soft edge but no radius)",
            "no document gives it: LN rose edge rounding 0.06 in and the 5/8 in center bore (hidden under the lever)",
            "no document gives it: the person's straight-on view shows the rose 2.77 in across against the 5 in lever (the catalog's 2-3/4 O rose size), but the catalog prints LN rose 2 in (p.11; Studio Collection catalog p.22 prints 2-1/8). The catalog 2 in is used; job option rose_dia=2.75 draws the picture's size"],
    ),
}


def _curve(tab, u):
    """smooth monotone interpolation (PCHIP) through a (u, w) table"""
    xs = [a for a, _ in tab]; ys = [b for _, b in tab]
    if u <= xs[0]: return ys[0]
    if u >= xs[-1]: return ys[-1]
    k = max(i for i in range(len(xs) - 1) if xs[i] <= u)
    h = [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]; d = [(ys[i + 1] - ys[i]) / h[i] for i in range(len(h))]
    def sl(i):
        if i == 0 or i == len(xs) - 1:
            return d[0] if i == 0 else d[-1]
        if d[i - 1] * d[i] <= 0: return 0.0
        w1 = 2 * h[i] + h[i - 1]; w2 = h[i] + 2 * h[i - 1]
        return (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    t = (u - xs[k]) / h[k]; m0, m1 = sl(k) * h[k], sl(k + 1) * h[k]
    return ((2 * t ** 3 - 3 * t * t + 1) * ys[k] + (t ** 3 - 2 * t * t + t) * m0 + (-2 * t ** 3 + 3 * t * t) * ys[k + 1] + (t ** 3 - t * t) * m1)


def _prism_xy(pts, z0, z1, name, m):
    bm = bmesh.new(); a = [bm.verts.new((x, y, z0)) for x, y in pts]; b = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((a[i], a[j], b[j], b[i]))
    return obj_from_bm(name, bm, m)


def _prism_xz(pts, y0, y1, name, m):
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(b[::-1]); bm.faces.new(a)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((a[j], a[i], b[i], b[j]))
    return obj_from_bm(name, bm, m)


def elevation_outline(S):
    """closed (x, z) outline of the bar seen from the front: top curve, square tip end, bottom curve, half-round hub end"""
    r0, top, bot, a_ = S["shank_r"], S["top"], S["bot"], S["hub_end_a"]
    u0 = r0; zc = (_curve(top, u0) + _curve(bot, u0)) / 2; b_ = (_curve(top, u0) - _curve(bot, u0)) / 2
    us = [u0 + (S["length"] + 0.2 - u0) * i / 120 for i in range(121)]
    pts = [(r0 - u, _curve(top, u)) for u in us]                      # top, hub to tip
    pts += [(r0 - u, _curve(bot, u)) for u in us[::-1]]               # bottom, tip to hub
    for k in range(1, 24):                                          # half circle about the shank axis, bottom to top
        a = math.pi * k / 24
        pts.append((a_ * math.sin(a), zc - b_ * math.cos(a)))
    return pts


def build(job):
    S = SPECS[job.get("spec", "LNL")]; R = dict(LT.ROSES[S["rose"]]); R["dia"] = float(job.get("rose_dia", S["rose_dia"]))
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    sr = S["shank_r"]; nr = S["neck_r"]
    # --- rose (LN): turned disc, filleted outer edge, center bore for the 5/8-18 lever hub
    rose = revolve([(0.3125, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.3125, -R["thick"])], "Rose", m, 128, 'Y')
    bevel(rose, 0.06, 6, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    # --- lever bar = plan prism (catalog) intersect elevation prism (Design Lab)
    plan = [(sr - u, -v) for u, v in S["plan"]]
    bar = _prism_xy(plan, -2.0, 2.0, "Lever", m)
    elev = _prism_xz(elevation_outline(S), -2.7, 0.2, "elev", m)
    boolean(bar, elev, 'INTERSECT')
    bevel(bar, S["edge_r"], 4, 35)
    # --- round shank from the rose face to the bar's outer face, outer rim filleted
    shank = revolve([(0.0005, -R["thick"]), (nr, -R["thick"]), (nr, -(S["bar_inner_v"] + 0.16)), (0.0005, -(S["bar_inner_v"] + 0.16))], "shank", m, 128, 'Y')
    bevel(shank, 0.06, 5, 40)
    boolean(bar, shank, 'UNION')
    bevel(bar, 0.04, 4, 30)
    bar.data.materials.clear(); bar.data.materials.append(m)
    for p in bar.data.polygons:
        p.material_index = 0; p.use_smooth = True
    es = bar.modifiers.new("es", 'EDGE_SPLIT'); es.split_angle = math.radians(35)
    with bpy.context.temp_override(object=bar, active_object=bar):
        bpy.ops.object.modifier_apply(modifier=es.name)
    tag(bar, "Lever (L)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=S["length"], proj=S["proj"], tip=S["tip"], source=S["source"], estimates=list(S["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "L")
    man["family"] = "lever_sargent_lnl"
    where = CAT + " p.11 (L lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": S["length"], "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": S["proj"], "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": S["tip"], "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
