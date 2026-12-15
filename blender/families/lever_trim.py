"""Lever trim (lever + rose) — from the lever-creator skill (proven on Sargent LNL, Dec 2026).

Door face = plane Y=0, trim projects toward -Y. Rose and shank concentric at x=0, z=0 (hub axis).
Lever local: u along the lever (0 = back edge of shank), v = projection from door, w = vertical.
World = ((shank_r - u), -v, w) inches. RH lever points -X when facing the trim; LH is mirrored.
Method (lever-creator revision approved 2026-12-10): rounded-rectangle loft along the plan path, revolved
shank with a 0.14" filleted rim, joined, voxel remeshed and smoothed. The program decimates the result for
the viewer (performance choice). Loft levers (B, E, F, W, A) need their spec entry first.
"""
import math, bmesh
from obm_core import finish_mat, mat, obj_from_bm, revolve, cylinder, boolean, bevel, tag, box, IN

LEVERS = {
    # Sargent L lever (LNL): catalog + user's photo fit, lever-creator skill
    "L": dict(length=5.0, proj=2.375, tip_ret=0.3125, shank_r=0.5, depth0=0.47, depth1=0.18,
              path=[(3.9, 2.375), (4.75, 2.375), (5.0, 1.7), (5.0, 0.3125)], edge_r=0.14, tip_round=0.08,
              top=(0.5, 0.3201, -0.4237, 0.0308), bot=(-0.5, -0.4028, 0.5523, -0.0384),
              source="Sargent 8200 cut sheet p.11 (length, projection, tip) + photo fit (elevation), lever-creator skill",
              estimates=["shank and bar thickness measured off the plan drawing", "0.14\" edge radius and return-bend control points (lever-creator)"]),
}
ROSES = {
    "LN": dict(dia=2.0, thick=0.3125, source="Sargent LN rose cut sheet (2\" x 5/16\")",
               # 7800/8200 installation instructions: the rose screws onto the adapter and plate assembly (F), which is
               # held by two #8-32 screws (G); parts list 01-1495 machine screw #8-32 x 5/8
               screws=dict(n=2, size="#8", length=0.625, head="FH", pn="01-1495", spacing=1.25,
                           source="SARGENT 7800/8200 installation instructions (trim step: two #8-32 screws (G); parts list 01-1495 #8-32 x 5/8)")),
}


def bezier(p0, p1, p2, p3, n):
    out = []
    for i in range(n + 1):
        t = i / n; a = (1 - t) ** 3; b = 3 * t * (1 - t) ** 2; c = 3 * t * t * (1 - t); d = t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def grip(L, m, name):
    sc = L["shank_r"]; length = L["length"]; P = L["proj"]
    ub = length - 1.0
    outer = [(sc + i * 0.05, P) for i in range(int((ub - sc) / 0.05) + 1)]
    outer += bezier((ub, P), (length - 0.3, P), (length, P - 0.55), (length, L["tip_ret"]), 40)[1:]
    # inner edge: offset toward the inside of the curve by a depth tapering from depth0 to depth1
    inner = []
    for i, (u, v) in enumerate(outer):
        a = outer[max(i - 1, 0)]; b = outer[min(i + 1, len(outer) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]; n = math.hypot(tx, ty) or 1
        nx, ny = ty / n, -tx / n  # right-hand normal points toward the door / inside of curl
        s = max(0.0, min(1.0, (u - sc) / (length - sc)))
        d = L["depth0"] + (L["depth1"] - L["depth0"]) * s
        inner.append((u + nx * d, v + ny * d))
    loop = outer + inner[::-1]

    def zt(u):
        s = max(0.0, min(1.0, (u - sc) / (length - sc))); c = L["top"]
        return (c[0] + c[1] * s + c[2] * s * s + c[3] * s ** 3) * 0.994
    def zb(u):
        s = max(0.0, min(1.0, (u - sc) / (length - sc))); c = L["bot"]
        return (c[0] + c[1] * s + c[2] * s * s + c[3] * s ** 3) * 0.994

    bm = bmesh.new()
    lo = [bm.verts.new((sc - u, -v, zb(u))) for u, v in loop]
    hi = [bm.verts.new((sc - u, -v, zt(u))) for u, v in loop]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(len(loop)):
        j = (i + 1) % len(loop)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method='BEAUTY', ngon_method='BEAUTY')
    return obj_from_bm(name, bm, m)


def _bez(P, t):
    a = (1 - t) ** 3; b = 3 * t * (1 - t) ** 2; c = 3 * t * t * (1 - t); d = t ** 3
    return (a * P[0][0] + b * P[1][0] + c * P[2][0] + d * P[3][0], a * P[0][1] + b * P[1][1] + c * P[2][1] + d * P[3][1])


def grip_loft(L):
    """lever-creator revision approved 2026-12-10: one loft of rounded-rectangle sections along the outer
    plan path (straight at the projection, then the Bezier return), depth tapering with arc length,
    tip rounded over the last 0.08" on a quarter circle, both ends capped flat. Returns a bmesh in inches."""
    sc, length, P = L["shank_r"], L["length"], L["proj"]
    dense = [(sc + (L["path"][0][0] - sc) * i / 400, P) for i in range(400)] + [_bez(L["path"], i / 800) for i in range(801)]
    arc = [0.0]
    for (a, b), (c, d) in zip(dense, dense[1:]):
        arc.append(arc[-1] + math.hypot(c - a, d - b))
    total = arc[-1]; tr = L["tip_round"]
    st = [i * 0.03 for i in range(int((total - tr) / 0.03) + 1)] + [total - tr + tr * (1 - math.cos(math.pi / 2 * k / 12)) for k in range(1, 13)]
    st = sorted(set(round(x, 6) for x in st if x <= total))

    def at(sv):
        j = max(1, next((k for k, x in enumerate(arc) if x >= sv), len(arc) - 1))
        f = (sv - arc[j - 1]) / ((arc[j] - arc[j - 1]) or 1)
        u = dense[j - 1][0] + f * (dense[j][0] - dense[j - 1][0]); v = dense[j - 1][1] + f * (dense[j][1] - dense[j - 1][1])
        tx, ty = dense[j][0] - dense[j - 1][0], dense[j][1] - dense[j - 1][1]; n = math.hypot(tx, ty) or 1
        return u, v, ty / n, -tx / n          # inward normal (toward the door / inside of the curl)

    def poly(c, s):
        return c[0] + c[1] * s + c[2] * s * s + c[3] * s ** 3

    bm = bmesh.new(); rings = []
    for sv in st:
        u, v, nx, ny = at(sv)
        d = L["depth0"] + (L["depth1"] - L["depth0"]) * sv / total
        s = max(0.0, min(1.0, (u - sc) / (length - sc)))
        zt, zb = poly(L["top"], s), poly(L["bot"], s)
        k = 1.0
        if sv > total - tr:                    # quarter-circle tip rounding
            x = (sv - (total - tr)) / tr; k = max(0.08, math.sqrt(max(0.0, 1 - x * x)))
        h = (zt - zb) * k; zc = (zt + zb) / 2; dd = d * k
        r = min(L["edge_r"], 0.48 * dd, 0.48 * h)
        # section in (depth a from the outer edge inward, height z), rounded rectangle, 9 points per corner
        a0 = d / 2 - dd / 2; a1 = d / 2 + dd / 2; z0, z1 = zc - h / 2, zc + h / 2
        pts = []
        for (ca, cz, ang0) in ((a1 - r, z1 - r, 0), (a0 + r, z1 - r, 90), (a0 + r, z0 + r, 180), (a1 - r, z0 + r, 270)):
            for q in range(9):
                t = math.radians(ang0 + 90 * q / 8); pts.append((ca + r * math.cos(t), cz + r * math.sin(t)))
        rings.append([bm.verts.new((sc - (u + nx * aa), -(v + ny * aa), zz)) for aa, zz in pts])
    n = len(rings[0])
    for A, B in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return bm


# ---- Sargent 8200 standard levers A, B, E, F, J, L (v02), P, W (12/15) ------------------------------------------------
# Plan: the 8200 catalog 90115 12/26 (MDI 1004639) p.11 plan drawings, traced by scripts/trace-p11-levers.py into
# families/data/sargent_std_levers_p11.json: centerline + half bar depth, each drawing scaled to its own dimension lines
# (length between the extension lines, top line = projection, tip line = tip distance). The lever is swept along that
# centerline, so its outline is the catalog's outline (Inspector: "Plan outline vs catalog drawing").
# Elevation: no Sargent document gives bar heights; ASSA ABLOY Design Lab front views (LN rose), scaled with the
# Verified L lever (L v02 keeps L v01's photo-fit heights). Those are "no document gives it" estimates.
import json as _json, os as _os
CAT_SRC = "SARGENT 8200 catalog 90115 (MDI 1004639) p.11"
P11 = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "data", "sargent_std_levers_p11.json")))["levers"]


def _lpoly(c, s):
    return c[0] + c[1] * s + c[2] * s * s + c[3] * s ** 3


_LT, _LB = (0.5, 0.3201, -0.4237, 0.0308), (-0.5, -0.4028, 0.5523, -0.0384)   # L v01 photo fit (lever-creator)
STD = {
    # height / zc: (s, value), s along the lever from the neck (0) to the tip (1); n: section squareness (2 = round);
    # tip_p: tip end shape (2 = round end, 4 = squared end with rounded corners)
    "A": dict(neck_h=0.62, height=[(0, 0.56), (0.3, 0.42), (0.6, 0.32), (1, 0.20)], zc=[(0, 0.22), (0.3, 0.22), (0.6, 0.08), (1, -0.13)],
              n=2.2, tip_p=2.0, handed=True),
    "B": dict(neck_h=1.0, height=[(0, 1.06), (0.3, 1.04), (0.6, 0.97), (1, 0.88)], zc=[(0, 0.0), (1, -0.03)], n=4.0, tip_p=3.0),
    "E": dict(neck_h=0.9, height=[(0, 0.88), (1, 0.88)], zc=[(0, -0.02), (1, -0.02)], n=6.0, tip_p=4.0),
    "F": dict(neck_h=0.55, height=[(0, 0.45), (0.4, 0.38), (1, 0.34)], zc=[(0, 0.0), (0.4, -0.08), (1, -0.16)], n=4.0, tip_p=4.0),
    "J": dict(neck_h=0.70, height=[(0, 0.62), (1, 0.62)], zc=[(0, -0.02), (1, -0.02)], n=2.0, tip_p=4.0),
    "L": dict(neck_h=1.0, height=[(x / 10, _lpoly(_LT, x / 10) - _lpoly(_LB, x / 10)) for x in range(11)],
              zc=[(x / 10, (_lpoly(_LT, x / 10) + _lpoly(_LB, x / 10)) / 2) for x in range(11)], n=4.0, tip_p=2.0, rev=2),
    "P": dict(neck_h=1.1, height=[(0, 1.12), (0.35, 1.02), (0.55, 0.90), (0.75, 0.77), (0.92, 0.57), (1, 0.45)],
              zc=[(0, 0.04), (0.35, 0.04), (0.55, 0.07), (0.75, 0.10), (0.92, 0.15), (1, 0.20)], n=4.0, tip_p=2.0),
    "W": dict(neck_h=0.65, height=[(0, 0.60), (1, 0.60)], zc=[(0, -0.03), (1, -0.03)], n=2.0, tip_p=4.0),
}
STD_EST = [
    "no document gives it: bar height and its rise or drop (elevation) from the ASSA ABLOY Design Lab front view with the LN rose, scaled with the Verified L lever",
    "no document gives it: neck height, section roundness and tip end shape (Design Lab view)",
    "no document gives it: plan outline between the catalog's printed sizes, traced from the p.11 plan drawing (sub-pixel, scaled to its own dimension lines, then fitted to the printed length, projection and tip: numbers win, the move is in src/data/sargent-lever-outlines.json; 0.10 fillet in the inside corner); edge rounding across the bar to the traced half-width",
]
for _c, _L in STD.items():
    _d = P11[_c]; _L.update(length=_d["catalog"]["length"], proj=_d["catalog"]["proj"], tip=_d["catalog"]["tip"])
    _L["source"] = (f"{CAT_SRC}: {_c} lever {_L['length']} long x {_L['proj']} projection, tip {_L['tip']} from the door"
                    + ("; handed" if _L.get("handed") else "") + "; plan traced from the p.11 drawing; heights: ASSA ABLOY Design Lab (LN rose) front view")
    _L["estimates"] = list(STD_EST)
STD["L"]["source"] = STD["L"]["source"].replace("heights: ASSA ABLOY Design Lab (LN rose) front view", "heights: L v01 photo fit (lever-creator)")
STD["L"]["estimates"] = [STD_EST[2], "no document gives it: bar height (elevation) from the L v01 photo fit (lever-creator)"]


def _interp(tab, s):
    """smooth (cubic Hermite, finite-difference slopes) through the table points"""
    if s <= tab[0][0]:
        return tab[0][1]
    if s >= tab[-1][0]:
        return tab[-1][1]
    i = max(k for k in range(len(tab) - 1) if tab[k][0] <= s)
    (x0, y0), (x1, y1) = tab[i], tab[i + 1]
    def slope(k):
        a, b = tab[max(k - 1, 0)], tab[min(k + 1, len(tab) - 1)]
        return (b[1] - a[1]) / ((b[0] - a[0]) or 1)
    h = x1 - x0; t = (s - x0) / (h or 1); m0, m1 = slope(i) * h, slope(i + 1) * h
    return ((2 * t ** 3 - 3 * t * t + 1) * y0 + (t ** 3 - 2 * t * t + t) * m0 + (-2 * t ** 3 + 3 * t * t) * y1 + (t ** 3 - t * t) * m1)


def _gauss(pts, sig, hold=False):
    """gaussian smoothing of a point list (ends padded by reflection; hold=True keeps both end points fixed)"""
    n = len(pts); w = [math.exp(-0.5 * (k / sig) ** 2) for k in range(-3 * sig, 3 * sig + 1)]; out = []
    for i in range(n):
        acc = [0.0] * len(pts[0]); ws = 0.0
        for k, wk in zip(range(-3 * sig, 3 * sig + 1), w):
            j = i + k
            if j < 0 or j >= n:
                e = 0 if j < 0 else n - 1; j2 = 2 * e - j
                if j2 < 0 or j2 >= n:
                    continue
                q = [2 * pts[e][c] - pts[j2][c] for c in range(len(acc))] if hold else pts[j2]
            else:
                q = pts[j]
            acc = [a + wk * b for a, b in zip(acc, q)]; ws += wk
        out.append(tuple(a / ws for a in acc))
    if hold:
        out[0], out[-1] = tuple(pts[0]), tuple(pts[-1])
    return out


def _smooth_loop(p, sig):
    """gaussian smoothing of a closed loop of (u, v) points"""
    n = len(p); w = [math.exp(-0.5 * (k / sig) ** 2) for k in range(-3 * sig, 3 * sig + 1)]; ws = sum(w)
    return [tuple(sum(wk * p[(i + k) % n][c] for k, wk in zip(range(-3 * sig, 3 * sig + 1), w)) / ws for c in (0, 1))
            for i in range(n)]


def _resample_loop(p, step):
    out = []; n = len(p)
    for i in range(n):
        (a, b), (c, d) = p[i], p[(i + 1) % n]; L = math.hypot(c - a, d - b); k = max(1, int(round(L / step)))
        out += [(a + (c - a) * t / k, b + (d - b) * t / k) for t in range(k)]
    return out


def _softmin(a, b, k=8):
    """smooth minimum of two 0..1 edge coordinates; stays proportional to the smaller one near an edge, and is the
    other one (scaled to reach 1) where one of them is 1"""
    import numpy as np
    a = np.maximum(a, 1e-9); b = np.maximum(b, 1e-9)
    return np.clip((a ** -k + b ** -k - 1) ** (-1 / k), 0, 1)


def std_lever_bmesh(code):
    """The lever as the catalog draws it: the p.11 plan outline is the lever's silhouette seen from above (exact by
    construction), and each point inside it gets the bar's thickness: full height in the middle of the bar, rounding
    to the outline at its edges (superellipse across the bar, so the edge reads like a cast, polished lever). The bar's
    local half-width, height and centre come from the nearest stretch of the traced centreline. A plan shape cannot
    fold or ripple this way (the swept bar of the first build folded on the inside of its bends)."""
    import numpy as np
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector
    L = STD[code]; d = P11[code]; hc = d["hub_u"]
    pts = [(u, v) for u, v, r in d["path"]]; raw = [r for u, v, r in d["path"]]; n_ = len(pts)
    lo = [min(raw[max(0, i - 20):i + 21]) for i in range(n_)]
    rad = [r[0] for r in _gauss([[r] for r in lo], 8)]
    tan = []
    for i in range(n_):
        p = pts[max(i - 1, 0)]; q = pts[min(i + 1, n_ - 1)]
        tu, tv = q[0] - p[0], q[1] - p[1]; m = math.hypot(tu, tv) or 1; tan.append((tu / m, tv / m))
    k = []; kmax = 0.0
    for tu, tv in tan:      # neck -> blade weight: how far the path has turned from straight up
        x = max(0.0, min(1.0, abs(tu) * 1.15)); x = x * x * (3 - 2 * x); kmax = max(kmax, x); k.append(kmax)
    u0 = hc + rad[0]; ut = max(u for u, v in pts) + d["tip_ext"]
    secs = []
    for i in range(n_):
        u, v = pts[i]; s = max(0.0, min(1.0, (u - u0) / ((ut - u0) or 1))); w = k[i]
        secs.append((rad[i], L["neck_h"] / 2 + (_interp(L["height"], s) / 2 - L["neck_h"] / 2) * w,
                     _interp(L["zc"], s) * w, 2.0 + (L["n"] - 2.0) * w))
    C = np.array(pts); S = np.array(secs)
    # outline: the traced silhouette, resampled and smoothed (0.04"), cut flat where the neck enters the rose
    vb = pts[0][1]
    ol = _smooth_loop(_resample_loop([tuple(q) for q in d["outline"]], 0.015), 6)
    ol = [(u, max(v, vb)) for u, v in ol]
    ol = [q for i, q in enumerate(ol) if math.hypot(q[0] - ol[i - 1][0], q[1] - ol[i - 1][1]) > 0.004]
    O = np.array(ol); n_o = len(O)
    base = O[:, 1] < vb + 0.004          # points on the flat neck end
    A, B = O, np.roll(O, -1, axis=0); side = ~(base & np.roll(base, -1))   # segments that are lever edges
    SA, SB = A[side], B[side]

    def edge_dist(P, SA=SA, SB=SB):
        out = np.full(len(P), 1e9)
        for c in range(0, len(P), 4000):
            Q = P[c:c + 4000, None, :]; ab = (SB - SA)[None]; t = np.clip(((Q - SA[None]) * ab).sum(-1) / (ab * ab).sum(-1), 0, 1)
            out[c:c + 4000] = np.sqrt((((SA[None] + t[..., None] * ab) - Q) ** 2).sum(-1)).min(1)
        return out

    def inside(P):
        x, y = P[:, 0][:, None], P[:, 1][:, None]; x1, y1, x2, y2 = A[:, 0][None], A[:, 1][None], B[:, 0][None], B[:, 1][None]
        cr = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / np.where(y2 - y1 == 0, 1e-12, y2 - y1) + x1)
        return cr.sum(1) % 2 == 1
    # points: rings just inside the edge (dense where the edge rounds), then a grid in the middle
    nrm = np.roll(O, -4, axis=0) - np.roll(O, 4, axis=0); nrm = np.stack([-nrm[:, 1], nrm[:, 0]], 1)
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    if inside(O[:1] + nrm[:1] * 0.01).sum() == 0:
        nrm = -nrm
    RINGS = (0.003, 0.010, 0.020, 0.034, 0.052, 0.075, 0.103, 0.137, 0.177, 0.225, 0.28, 0.34, 0.41)
    cand, want = [], []
    for dd in RINGS:
        cand.append(O[~base] + nrm[~base] * dd); want.append(np.full((~base).sum(), dd))
    gu, gv = np.meshgrid(np.arange(O[:, 0].min(), O[:, 0].max(), 0.025), np.arange(vb + 0.025, O[:, 1].max(), 0.025))
    cand.append(np.stack([gu.ravel(), gv.ravel()], 1)); want.append(np.full(gu.size, -1.0))
    P = np.concatenate(cand); want = np.concatenate(want)
    ok = inside(P) & (P[:, 1] > vb + 0.003); P, want = P[ok], want[ok]
    ed = edge_dist(P)
    # a ring point is kept only where it really is that far from the edge (not where the rings from the two sides
    # of a narrow bar cross); grid points only in the middle; no two points closer than their ring spacing allows
    ok = np.where(want > 0, np.where(want <= 0.055, ed > 0.6 * want, np.abs(ed - want) < 0.25 * want + 0.002), ed > 0.44)
    P, ed = P[ok], ed[ok]
    order = np.argsort(ed); keep = []; cell = {}; CS = 0.03
    for i in order:
        x, y = P[i]; rmin = 0.003 if ed[i] < 0.06 else min(0.02, 0.35 * ed[i]); cx, cy = int(x // CS), int(y // CS); bad = False
        for ax in (cx - 1, cx, cx + 1):
            for ay in (cy - 1, cy, cy + 1):
                for q in cell.get((ax, ay), ()):
                    if (P[q, 0] - x) ** 2 + (P[q, 1] - y) ** 2 < rmin * rmin:
                        bad = True; break
                if bad: break
            if bad: break
        if bad:
            continue
        keep.append(i); cell.setdefault((cx, cy), []).append(i)
    # outline points count as taken too (a ring point right on top of an outline point makes a sliver)
    P = P[keep]; ed = ed[keep]
    # a triangle with all three corners on the outline would lie flat in the mid-plane, top and bottom coinciding (a
    # fin): give each such triangle a point at its centre and triangulate again
    from mathutils.geometry import delaunay_2d_cdt as _cdt
    from mathutils import Vector as _V
    for _ in range(4):
        allp = np.concatenate([O, P])
        _, _, fs0, _, _, _ = _cdt([_V((float(x), float(y))) for x, y in allp], [(i, (i + 1) % n_o) for i in range(n_o)], [], 0, 1e-7)
        add = [allp[list(f)].mean(0) for f in fs0 if max(f) < n_o]
        add = [c for c in add if inside(np.array([c]))[0]]
        if not add:
            break
        add = np.array(add); P = np.concatenate([P, add]); ed = np.concatenate([ed, edge_dist(add)])
    T = np.array(tan); N = np.stack([-T[:, 1], T[:, 0]], 1)
    rmed = np.array(rad)          # local minimum of the traced half-width: never wider than the bar, so no ridge
    # the tip edge: outline segments near the end of the centreline that face on along it
    sd = B - A; sn = np.stack([sd[:, 1], -sd[:, 0]], 1); sn /= np.linalg.norm(sn, axis=1)[:, None] + 1e-12
    mid = (A + B) / 2
    if inside(mid[:1] - sn[:1] * 0.005).sum() == 0:
        sn = -sn                                   # outward normals
    tipseg = side & ((sn @ T[-1]) > 0.5) & (np.linalg.norm(mid - C[-1], axis=1) < 1.0)
    TA, TB = A[tipseg], B[tipseg]

    def section(Q, eq):
        D2 = ((Q[:, None, :] - C[None]) ** 2).sum(-1); dm = D2.min(1, keepdims=True)
        W = np.exp(-(np.sqrt(D2) - np.sqrt(dm)) ** 2 / (2 * 0.05 ** 2)); W /= W.sum(1, keepdims=True)
        b, zc, n = (W @ S[:, 1:]).T
        rel = Q[:, None, :] - C[None]; lon = (rel * T[None]).sum(-1)
        # across the bar: distance to the nearest edge over the bar's own half-width there (the traced inscribed
        # radius, so the profile reaches full height just short of mid-bar and leaves no ridge line)
        x = np.clip(eq / (0.95 * (W @ rmed)), 0, 1)
        # past the tip end of the centreline: round off toward the tip edge too (soft minimum of the two)
        # tip end: the outline is tip_ext beyond the last station, along its tangent; round over the bar's half-depth
        at = rmed[-1]
        xt = np.where(lon[:, -1] > -0.6, np.clip(edge_dist(Q, TA, TB) / at, 0, 1), 1.0)
        x = _softmin(x, xt)
        return np.clip(x, 0, 1), b, zc, n
    allp = np.concatenate([O, P]); ne = np.concatenate([np.zeros(n_o), ed])
    x, b_, zc_, n_e = section(allp, ne)
    x[:n_o] = 0.0
    eb = edge_dist(O[base]); xb, _, _, _ = section(O[base], eb); x[:n_o][base] = xb; ne[:n_o][base] = eb
    zh = b_ * (1 - (1 - x) ** n_e) ** (1 / n_e)
    edges = [(i, (i + 1) % n_o) for i in range(n_o)]
    vs, es, fs, ov, _, _ = delaunay_2d_cdt([Vector((float(x), float(y))) for x, y in allp], edges, [], 0, 1e-7)
    if len(vs) != len(allp) or any(len(o) != 1 or o[0] != k2 for k2, o in enumerate(ov)):
        raise RuntimeError("lever outline: triangulation added or merged points (outline self-intersects?)")
    bm = bmesh.new()
    top = [bm.verts.new((hc - u, -v, z0 + h)) for (u, v), z0, h in zip(allp, zc_, zh)]
    bot = [top[i] if (i < n_o and (not base[i] or ne[i] < 0.002)) else bm.verts.new((hc - u, -v, z0 - h))
           for i, ((u, v), z0, h) in enumerate(zip(allp, zc_, zh))]   # on the outline edge, top and bottom meet
    cen = Vector((0, 0))
    for f in fs:
        if all(i < n_o and (not base[i] or ne[i] < 0.002) for i in f):
            continue        # three outline points: top and bottom would be the same flat sliver (a fin); leave it out
        c = sum((Vector(allp[i]) for i in f), cen) / len(f)
        if not inside(np.array([[c.x, c.y]]))[0]:
            continue
        a0, a1, a2 = (Vector(allp[i]) for i in f); ccw = (a1 - a0).cross(a2 - a0) > 0
        ft = [top[i] for i in f]; fb = [bot[i] for i in f]
        # world x = hc - u mirrors the plan, so a plan-ccw triangle seen from +z is clockwise: flip for outward normals
        bm.faces.new(ft[::-1] if ccw else ft); bm.faces.new(fb if ccw else fb[::-1])
    # flat neck end (inside the rose): the gap between the top and bottom along the base
    bi = [i for i in range(n_o) if base[i]]
    for i in bi:
        j = (i + 1) % n_o
        if base[j]:
            q = [top[i], top[j], bot[j], bot[i]]
            if len({id(x) for x in q}) == 4:
                bm.faces.new(q)
            elif len({id(x) for x in q}) == 3:
                bm.faces.new([x for k2, x in enumerate(q) if x not in q[:k2]])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fit_catalog(bm, L)
    return bm


def _pchip(xs, ys, x):
    """monotone cubic through the points (Fritsch-Carlson), straight beyond the ends"""
    n = len(xs); h = [xs[i + 1] - xs[i] for i in range(n - 1)]; dl = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [dl[0]] + [0.0 if dl[i - 1] * dl[i] <= 0 else 2 / (1 / dl[i - 1] + 1 / dl[i]) for i in range(1, n - 1)] + [dl[-1]]
    if x <= xs[0]: return ys[0] + m[0] * (x - xs[0])
    if x >= xs[-1]: return ys[-1] + m[-1] * (x - xs[-1])
    i = max(k for k in range(n - 1) if xs[k] <= x); t = (x - xs[i]) / h[i]
    return ((2 * t ** 3 - 3 * t * t + 1) * ys[i] + (t ** 3 - 2 * t * t + t) * h[i] * m[i] + (-2 * t ** 3 + 3 * t * t) * ys[i + 1]
            + (t ** 3 - t * t) * h[i] * m[i + 1])


def fit_catalog(bm, L):
    """The swept bar lands within a few hundredths of the traced outline; bring the three printed sizes onto the catalog
    values exactly: length (scaled about the hub, which stays on the lock's hub), projection and tip distance (a smooth
    monotone remap of the height off the door, which keeps the shape between them)."""
    xs = [v.co.x for v in bm.verts]; length = max(xs) - min(xs); k = L["length"] / length
    for v in bm.verts:
        v.co.x *= k
    umax = -min(v.co.x for v in bm.verts)
    proj = max(-v.co.y for v in bm.verts)
    tip = min(-v.co.y for v in bm.verts if -v.co.x > umax - 0.35)
    if L["tip"] > 1.0:
        X, Y = [0.0, tip, proj], [0.0, L["tip"], L["proj"]]
    else:
        X, Y = [tip, proj], [L["tip"], L["proj"]]
    for v in bm.verts:
        v.co.y = -_pchip(X, Y, -v.co.y)


# ---- LN trim mounting parts (outside trim pack), person's rule: every part and fastener on the parts list ----
DOOR = 1.75     # 1055246 parts list footnote: parts specified for 1-3/4" thick doors
SPINDLE = dict(sq=0.3125, y0=-1.482, y1=DOOR / 2)    # into the lever's square hole (1.482 deep, A5759B) to the lock hub
TRIM_SRC = ("; 7800/8200 installation instructions A7772-8 (MDI 1055246) p.1 parts list items 5-10 and steps 7-9; "
            "trim mounting kit A5759B (MDI 1055239) outside trim pack items 8-12 and outside lever specification")


def trim_pack(F, R, rose, steel, pn):
    """Adapter and plate assembly, cap nut, 2 washers, 2 mounting posts (fixed) and 2 spindle springs (ride the lever).
    Door face y=0, trim toward -y, door toward +y. Shapes not dimensioned in either document: labeled estimates."""
    from obm_core import parent
    sc = R["screws"]; posts_z = [(k - (sc["n"] - 1) / 2) * sc["spacing"] for k in range(sc["n"])]
    t = 0.06
    plate = cylinder("Adapter and Plate", 0.85, -t, 0.0, steel, 64, 'Y')
    boolean(plate, cylinder("hub", 0.62, -0.22, -t + 0.001, steel, 64, 'Y'), 'UNION')       # threaded collar the rose screws onto
    boolean(plate, cylinder("bore", 0.30, -0.4, 0.1, steel, 48, 'Y'), 'DIFFERENCE')        # clears the 5/8-18 lever hub
    tag(plate, "Adapter and plate assembly", "8", (0, -0.6, 0), "", pn)
    out = [plate]
    for k, (y0, y1) in enumerate(((-0.25, -0.22), (-0.3125, -0.2825)), 1):
        w = cylinder(f"Washer {k}", 0.42, y0, y1, steel, 48, 'Y')
        boolean(w, cylinder("h", 0.32, y0 - 0.1, y1 + 0.1, steel, 48, 'Y'), 'DIFFERENCE')
        tag(w, "Washer 01-0079", "7", (0, -0.9 - 0.15 * k, 0), "", pn); out.append(w)
    nut = revolve([(0.3125, -0.2825), (0.40, -0.2825), (0.40, -0.25), (0.3125, -0.25)], "Cap Nut", steel, 48, 'Y')   # ring on the 5/8-18 hub
    tag(nut, "Cap nut 82-0184", "6", (0, -1.05, 0), "", pn); out.append(nut)
    for k, z in enumerate(posts_z, 1):
        p = cylinder(f"Mounting Post {k}", 0.125, 0.0, DOOR - 0.03, steel, 24, 'Y', (0, 0, z))
        boolean(p, cylinder("head", 0.19, -t, 0.001, steel, 24, 'Y', (0, 0, z)), 'UNION')
        tag(p, "Mounting post 81-0723", "9", (0, 0.8, 0), "", pn); out.append(p)
    springs = []
    for k, y in enumerate((SPINDLE["y0"], SPINDLE["y0"] - 0.30), 1):   # large end first, into the lever's spindle hole
        s = F.spring(f"Spindle Spring {k}", 0.30, 0.03, 0.28, (0, y - 0.01, 0), (0, -1, 0), steel, 5)
        tag(s, "Spindle spring (outside trim pack)", "12", (0, -3.2 - 0.3 * k, 0), "lever", pn)
        s["obm_internal"] = True; springs.append(s)
    for o in out:
        parent(o, rose)
    return {"lever": springs, "estimates": [
        "no document gives it: adapter and plate outline, collar and thickness (A5759B: 'shape will vary with the trim design'); sized to sit under the 2\" LN rose",
        "no document gives it: cap nut and washer sizes (fit to the 5/8-18 lever hub, A5759B)",
        "no document gives it: mounting post diameter and head; length to suit a 1-3/4\" door (1055246 footnote)",
        "no document gives it: spindle 82-0368 length (from the lever's 1.482 square hole to the lock hub at mid-door)",
        "no document gives it: spindle spring coil size (fits the lever's .3445 spring bore, A5759B)"]}


def shank_profile(L, rose_t):
    """the lever's round end: radius shank_r from the rose face to the lever's outer face, outer rim filleted edge_r"""
    r, P, f = L["shank_r"], L["proj"], L["edge_r"]
    prof = [(0.0005, rose_t), (r, rose_t)]
    prof += [(r - f + f * math.cos(math.radians(90 * q / 8)), P - f + f * math.sin(math.radians(90 * q / 8))) for q in range(9)]
    prof += [(0.0005, P)]
    return [(rr, -h) for rr, h in prof]        # trim projects toward -Y


def build(job):
    code = job.get("lever", "L")
    L = STD[code] if code in STD and (code != "L" or int(job.get("rev", 1)) >= 2) else LEVERS[code]; R = ROSES[job.get("rose", "LN")]
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.0005, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.0005, -R["thick"])], "Rose", m, 96, 'Y')
    bevel(rose, 0.06, 5, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    import bpy
    code = job.get("lever", "L")
    if code in STD and (code != "L" or int(job.get("rev", 1)) >= 2):     # L v01 keeps its own builder (Verified file)
        g = std_build(code, m)
    else:
        g = l_build(L, R, m, job)
    tag(g, "Lever (" + code + ")", "2", (0, -2.5, 0), "lever", pn)
    return _finish(job, L, R, rose, g, pn, hand, code)


def std_build(code, m):
    g = obj_from_bm("Lever", std_lever_bmesh(code), m)
    for p in g.data.polygons:
        p.use_smooth = True
    return g


def l_build(L, R, m, job):
    import bpy
    bm = grip_loft(L)
    g = obj_from_bm("Lever", bm, m)
    shank = revolve(shank_profile(L, R["thick"]), "shank", m, 128, 'Y')
    # one mesh, overlapping closed solids, then fuse: voxel remesh and smoothing (lever-creator step 7)
    with bpy.context.temp_override(active_object=g, selected_editable_objects=[g, shank], object=g):
        bpy.ops.object.join()
    vox = float(job.get("voxel_in", 0.005))   # lever-creator: 0.005"
    rm = g.modifiers.new("Remesh", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = vox * IN; rm.use_smooth_shade = True
    with bpy.context.temp_override(object=g, active_object=g):
        bpy.ops.object.modifier_apply(modifier=rm.name)
    sm = g.modifiers.new("Smooth", 'SMOOTH'); sm.factor = 0.5; sm.iterations = 6
    with bpy.context.temp_override(object=g, active_object=g):
        bpy.ops.object.modifier_apply(modifier=sm.name)
    vg = g.vertex_groups.new(name="junction")
    for v in g.data.vertices:
        x, y = v.co.x / IN, -v.co.y / IN
        if y > 1.85 and -0.55 < x < 0.3:
            vg.add([v.index], max(0.0, 1.0 - abs(x + 0.12) / 0.43), 'REPLACE')
    sj = g.modifiers.new("SmoothJ", 'SMOOTH'); sj.factor = 1.0; sj.iterations = 40; sj.vertex_group = "junction"
    with bpy.context.temp_override(object=g, active_object=g):
        bpy.ops.object.modifier_apply(modifier=sj.name)
    if job.get("decimate", 0.05) < 1:   # program performance: fewer triangles for the viewer, shape unchanged within ~0.002"
        dm = g.modifiers.new("Dec", 'DECIMATE'); dm.ratio = float(job.get("decimate", 0.05))
        with bpy.context.temp_override(object=g, active_object=g):
            bpy.ops.object.modifier_apply(modifier=dm.name)
    g.data.materials.clear(); g.data.materials.append(m)
    for p in g.data.polygons:
        p.material_index = 0; p.use_smooth = True
    return g


def _finish(job, L, R, rose, g, pn, hand, code):
    import bpy
    full = job.get("screws", True)       # trim-pack parts and fasteners (left out when prove_definitions compares)
    steel = mat("Steel", (0.6, 0.6, 0.62), 0.4, 1.0)
    if full:   # 82-0368, 5/16 square: the lever's spindle hole is .3135-.3155 square (A5759B outside lever spec)
        h = SPINDLE["sq"] / 2
        sp = box("Spindle", -h, h, SPINDLE["y0"], SPINDLE["y1"], -h, h, steel)
        tag(sp, "Spindle 82-0368, 5/16 square", "5", (0, 1.5, 0), "lever", pn)
    else:
        sp = box("Spindle", -0.19, 0.19, 0.0, 1.2, -0.19, 0.19, steel)
        tag(sp, "Spindle (estimate)", "3", (0, 1.5, 0), "lever", pn)
    extra_est, moving_extra = [], []
    sc = R.get("screws")
    if sc and full:
        import fasteners as F
        from obm_core import parent
        extra_est.append("no document gives it: rose screw spacing 1-1/4 (hidden under the rose; spacing not in the instructions)")
        kit = trim_pack(F, R, rose, steel, pn)
        moving_extra = kit["lever"]
        for k in range(sc["n"]):
            z = (k - (sc["n"] - 1) / 2) * sc["spacing"]
            # A5759B: the #8-32 x 5/8 screws come in the inside trim pack and thread into these mounting posts
            o = F.screw(f"Rose Screw {k + 1}", sc["head"], sc["size"], sc["length"], (0, DOOR + 0.06, z), (0, -1, 0), steel)
            tag(o, "Adapter plate screw #8-32 x 5/8 (inside trim pack, into the mounting posts)", "G", (0, 1.2, 0), "", sc["pn"])
            o["obm_source"] = sc["source"] + "; A5759B (MDI 1055239) inside trim pack item 3"
        extra_est += kit["estimates"]
    if hand == "LH":
        for o in (rose, g, sp):
            o.scale.x = -1
    out = {
        "family": "lever_trim", "part_number": pn, "hand": hand, "source": L["source"] + "; " + R["source"],
        "estimates": L["estimates"] + ([] if full else ["spindle size"]) + extra_est,
        "motions": {"lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 45]}},
        "published": [
            {"label": "Lever length", "value": L["length"], "tol": 0.02, "measure": {"kind": "size", "node": "Lever", "axis": "x"}},
            {"label": "Projection from door", "value": L["proj"], "tol": 0.02, "measure": {"kind": "reach_origin", "node": "Lever", "axis": "y"}},
            {"label": "Rose diameter", "value": R["dia"], "tol": 0.01, "measure": {"kind": "size", "node": "Rose", "axis": "x"}},
            {"label": "Rose thickness", "value": R["thick"], "tol": 0.01, "measure": {"kind": "size", "node": "Rose", "axis": "y"}},
        ],
    }
    if L.get("tip") is not None and code in STD and L is STD[code]:
        # the standard levers' dimensions table: only the catalog's printed values (the shape between them is the traced
        # drawing, listed as an estimate); written here so the L v01 definition's photo-fit values never stand in
        where = f"{CAT_SRC} (length, projection, tip from the door face)"
        out["values"] = [
            {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": L["length"], "from": "document", "where": where},
            {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": L["proj"], "from": "document", "where": where},
            {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": L["tip"], "from": "document", "where": where},
            {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": f"{CAT_SRC} (LN rose 2 x 5/16)"},
            {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": f"{CAT_SRC} (LN rose 2 x 5/16)"},
        ]
    return out
