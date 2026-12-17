"""Lever traced from a photo when no maker or cut sheet is known (lever-creator skill, loft method).

Door face = plane Y=0, the lever projects toward -Y, hub axis at x=0, z=0 (lever-creator coordinates).
The lever points +X when facing the trim, as the photo shows it.

Shape: one loft of superellipse sections along a 3D centreline: a neck straight out from the door (flared where it
meets the door), a bend, then the blade along +X with a slight return toward the door at the tip. The blade's
front-view (elevation) top and bottom edges are the photo's silhouette, traced column by column and smoothed
(families/data/lever_photo_<name>.json). Everything not in the photo is an estimate and is listed as one.
"""
import json, math, os
import bmesh
from obm_core import finish_mat, obj_from_bm, tag

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

SPECS = {
    # Unknown maker, 12/17 photo (sweeping, tapering blade with a flared base). All sizes are estimates.
    "curved_sweep": dict(
        trace="lever_photo_curved_sweep.json",
        view_az=40.0,        # the photo is an angled product shot: seen 40 deg off straight-on (base face reads as a 0.77 ellipse)
        hub_px=(60, 81),     # photo pixel of the base face centre
        length=None,         # hub centre to tip: solved so the tip lands on the photo's tip
        proj=2.5,            # door face to the blade's outer face
        flare_r=0.56,        # neck radius where it meets the door (ASSUMPTION: 1.12" base; sets the photo scale)
        bend_r=1.05,         # centreline bend radius, neck -> blade (must exceed the section's inner offset)
        depth=[(0.0, 0.36), (0.35, 0.28), (0.7, 0.18), (1.0, 0.11)],   # blade half-thickness front to back
        tip_return=0.30,     # how far the tip curls back toward the door
        n=2.6,               # section squareness (2 = ellipse)
        tip_round=0.12,
    ),
}


def _interp(tab, s):
    if s <= tab[0][0]:
        return tab[0][1]
    for (x0, y0), (x1, y1) in zip(tab, tab[1:]):
        if s <= x1:
            t = (s - x0) / ((x1 - x0) or 1); t = t * t * (3 - 2 * t)
            return y0 + (y1 - y0) * t
    return tab[-1][1]


def load_trace(spec):
    d = json.load(open(os.path.join(DATA, spec["trace"])))
    S = (d["base_px"][1] - d["base_px"][0]) / (2 * spec["flare_r"])      # photo px per inch, from the base face
    hx, hz = spec["hub_px"]
    cols = [((x - hx) / S, (hz - t) / S, (hz - b) / S) for x, t, b in d["px_cols"]]   # (h, top z, bottom z)
    # smooth both edges (gaussian, 9 columns) so pixel steps don't show as ripples
    def sm(k):
        out = []
        for i in range(len(cols)):
            acc = ws = 0.0
            for j in range(max(0, i - 12), min(len(cols), i + 13)):
                w = math.exp(-0.5 * ((j - i) / 4.5) ** 2); acc += w * cols[j][k]; ws += w
            out.append(acc / ws)
        return out
    xs = [c[0] for c in cols]; top = sm(1); bot = sm(2)
    return xs, top, bot


def solve_length(spec):
    """hub-to-tip length that puts the tip on the photo's tip in the angled view: h = x cos(az) - y sin(az)"""
    if spec.get("length"):
        return spec["length"]
    xs, _, _ = load_trace(spec); a = math.radians(spec["view_az"])
    y_tip = -(spec["proj"] - spec["depth"][0][1]) + spec["tip_return"]
    return (xs[-1] + y_tip * math.sin(a)) / math.cos(a)


def photo_h(spec, x, y):
    a = math.radians(spec["view_az"]); return x * math.cos(a) - y * math.sin(a)


def _at(xs, ys, x):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if xs[m] <= x: lo = m
        else: hi = m
    t = (x - xs[lo]) / ((xs[hi] - xs[lo]) or 1)
    return ys[lo] + (ys[hi] - ys[lo]) * t


def centreline(spec):
    """plan path (x, y) with y negative away from the door: neck along -Y, bend, blade along +X curling back"""
    P, Rb, L = spec["proj"], spec["bend_r"], solve_length(spec)
    d0 = spec["depth"][0][1]
    yb = -(P - d0)                          # blade centreline distance from the door
    pts = []
    y_end_neck = yb + Rb                    # neck runs from y=0 to here
    nN = 40
    for i in range(nN):
        pts.append((0.0, y_end_neck * i / nN, "neck"))
    for i in range(31):                     # quarter arc, centre (Rb, y_end_neck)
        a = math.pi * i / 60
        pts.append((Rb - Rb * math.cos(a), y_end_neck - Rb * math.sin(a), "bend"))
    x0 = Rb; xe = L - spec["tip_round"] * 0.0
    nB = 260
    for i in range(1, nB + 1):
        x = x0 + (xe - x0) * i / nB
        s = (x - x0) / (xe - x0)
        ret = spec["tip_return"] * s ** 3   # gentle curl back toward the door
        pts.append((x, yb + ret, "blade"))
    return pts


def build_bmesh(spec):
    xs, top, bot = load_trace(spec)
    path = centreline(spec)
    L = solve_length(spec); Rb = spec["bend_r"]
    # arc length
    arc = [0.0]
    for a, b in zip(path, path[1:]):
        arc.append(arc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = arc[-1]
    sec = []
    for i, (x, y, part) in enumerate(path):
        a = path[max(i - 1, 0)]; b = path[min(i + 1, len(path) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]; m = math.hypot(tx, ty) or 1; tx, ty = tx / m, ty / m
        s_bl = max(0.0, min(1.0, (x - Rb) / (L - Rb)))
        xp = max(photo_h(spec, x, y), 0.45)       # where this station sits across the photo
        hp = (_at(xs, top, xp) - _at(xs, bot, xp)) / 2; zp = (_at(xs, top, xp) + _at(xs, bot, xp)) / 2
        if part == "neck":                        # round; flares to flare_r at the door over the first 40%
            f = min(1.0, (-y / (-path[39][1] or 1)) / 0.4); f = f * f * (3 - 2 * f)
            r = spec["flare_r"] + (hp - spec["flare_r"]) * f; zn = zp * f; w = 0.0
        else:
            r = hp; zn = zp
            w = 1.0 if part == "blade" else (i - 40) / 30
            w = w * w * (3 - 2 * w)
        d = _interp(spec["depth"], s_bl)
        sec.append([x, y, -ty, tx, r + (d - r) * w, r if part == "neck" else hp, zn, 2.0 + (spec["n"] - 2.0) * w])
    # smooth the section sizes along the path (0.10" gaussian) so joins between neck, bend and blade don't show
    sig = 0.10; sm = []
    for i in range(len(sec)):
        acc = [0.0] * 4; ws = 0.0
        for j in range(len(sec)):
            dd = abs(arc[j] - arc[i])
            if dd > 3 * sig: continue
            wt = math.exp(-0.5 * (dd / sig) ** 2); ws += wt
            for k in range(4): acc[k] += wt * sec[j][4 + k]
        sm.append([v / ws for v in acc])
    for i in range(len(sec)):
        if arc[i] > 0.15:                        # keep the flat base end as built
            sec[i][4:] = sm[i]
    bm = bmesh.new(); rings = []
    NS = 48
    for i, (x, y, nx, ny, hw, hh, zc, n) in enumerate(sec):
        tr = spec["tip_round"]
        if arc[i] > total - tr:                  # round off the tip
            q = (arc[i] - (total - tr)) / tr; kk = max(0.05, math.sqrt(max(0.0, 1 - q * q)))
            hh *= kk; hw *= kk
        ring = []
        for j in range(NS):
            t = 2 * math.pi * j / NS; c, s = math.cos(t), math.sin(t)
            ca = math.copysign(abs(c) ** (2 / n), c); sa = math.copysign(abs(s) ** (2 / n), s)
            aa, zz = hw * ca, zc + hh * sa
            ring.append(bm.verts.new((x + nx * aa, y + ny * aa, zz)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for j in range(NS):
            bm.faces.new((A[j], A[(j + 1) % NS], B[(j + 1) % NS], B[j]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build(job):
    spec = SPECS[job.get("lever", "curved_sweep")]
    m = finish_mat(job.get("finish", "US26D"))
    g = obj_from_bm("Lever", build_bmesh(spec), m)
    for p in g.data.polygons:
        p.use_smooth = True
    tag(g, "Lever", "1", (0, -2.5, 0), "lever", job.get("part_number", ""))
    return g
