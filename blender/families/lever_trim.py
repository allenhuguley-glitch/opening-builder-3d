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


# ---- Sargent 8200 standard levers A, B, E, F, J, P, W (12/15) -------------------------------------------------------
# Plan sizes: 8200 catalog 90115 12/26 (MDI 1004639) p.11: length (back of the shank to the tip), projection (total from
# the door face) and tip distance from the door face. ASSUMPTION (12/15): the tip dimension is the door-side face of the
# tip (the p.11 dimension line sits on that face; A, E and W drawings agree), so the bar depth at the tip = projection -
# tip. Plan path: the p.11 plan drawing, scaled to the catalog length and projection (the drawings are not to scale).
# Heights (elevation): ASSA ABLOY Design Lab front views (LN rose), scaled with the Verified L lever. Neither document
# gives the bar height, the neck size or the bend radius: those are "no document gives it" estimates.
CAT_SRC = "SARGENT 8200 catalog 90115 (MDI 1004639) p.11"
STD = {
    # outer: blade outer-edge plan points (u along the lever from the back of the shank, v from the door face), after the
    # bend; depth/height/zc: (s, value) along the blade (s 0 = end of the bend, 1 = tip); n: section squareness (2 = round)
    "A": dict(length=5.0, proj=2.9375, tip=1.9375, handed=True, hc=0.475, neck_h=0.62, R=0.60,
              outer=[(2.5, 2.9375), (3.8, 2.9375), (4.8, 2.9375)],
              depth=[(0, 0.80), (1, 1.0)], height=[(0, 0.56), (0.3, 0.42), (0.6, 0.32), (1, 0.20)],
              zc=[(0, 0.22), (0.3, 0.22), (0.6, 0.08), (1, -0.13)], n=2.2, tip_cap=("dome", 0.20)),
    "B": dict(length=5.0, proj=2.625, tip=1.625, hc=0.5, neck_h=1.0, R=0.5,
              outer=[(2.0, 2.62), (2.5, 2.56), (3.0, 2.47), (3.5, 2.36), (4.0, 2.23), (4.5, 2.07), (4.95, 1.895)],
              depth=[(0, 0.40), (1, 0.28)], height=[(0, 1.06), (0.3, 1.04), (0.6, 0.97), (1, 0.88)],
              zc=[(0, 0.0), (1, -0.03)], n=4.0, tip_cap=("flat", 0.08)),
    "E": dict(length=4.5, proj=2.5, tip=2.0, hc=0.45, neck_h=0.9, R=0.45,
              outer=[(2.5, 2.5), (4.42, 2.5)],
              depth=[(0, 0.5), (1, 0.5)], height=[(0, 0.88), (1, 0.88)], zc=[(0, -0.02), (1, -0.02)], n=6.0, tip_cap=("flat", 0.08)),
    "F": dict(length=4.5, proj=2.75, tip=1.9375, hc=0.475, neck_h=0.55, R=0.5,
              outer=[(2.5, 2.75), (4.44, 2.75)],
              depth=[(0, 0.8125), (1, 0.8125)], height=[(0, 0.45), (0.4, 0.38), (1, 0.34)],
              zc=[(0, 0.0), (0.4, -0.08), (1, -0.16)], n=4.0, tip_cap=("flat", 0.06)),
    "J": dict(length=5.25, proj=2.8125, tip=0.3125, hc=0.45, neck_h=0.70, R=0.55, bar=0.6,
              ret=dict(R=0.55, end_v=0.3125),
              depth=[(0, 0.6), (1, 0.6)], height=[(0, 0.62), (1, 0.62)], zc=[(0, -0.02), (1, -0.02)], n=2.0, tip_cap=("flat", 0.06)),
    "P": dict(length=5.5, proj=2.5, tip=0.3125, hc=0.5, neck_h=1.1, R=0.45,
              outer=[(2.3, 2.49), (3.0, 2.39), (3.5, 2.25), (4.0, 2.0), (4.5, 1.60), (5.0, 1.12), (5.25, 0.88), (5.43, 0.62), (5.497, 0.43)],
              depth=[(0, 0.34), (0.6, 0.32), (1, 0.25)], height=[(0, 1.12), (0.35, 1.02), (0.55, 0.90), (0.75, 0.77), (0.92, 0.57), (1, 0.45)],
              zc=[(0, 0.04), (0.35, 0.04), (0.55, 0.07), (0.75, 0.10), (0.92, 0.15), (1, 0.20)], n=4.0, tip_cap=("flat", 0.06)),
    "W": dict(length=4.5, proj=2.5, tip=2.0625, hc=0.385, neck_h=0.65, R=0.5,
              outer=[(2.5, 2.5), (4.43, 2.5)],
              depth=[(0, 0.4375), (1, 0.4375)], height=[(0, 0.60), (1, 0.60)], zc=[(0, -0.03), (1, -0.03)], n=2.0, tip_cap=("flat", 0.07)),
}
STD_EST = [
    "no document gives it: bar height and its rise or drop (elevation) from the ASSA ABLOY Design Lab front view with the LN rose, scaled with the Verified L lever",
    "no document gives it: neck size and bend radius (catalog p.11 plan drawing, not to scale)",
    "no document gives it: plan path between the catalog's length, projection and tip points traced from the p.11 plan drawing",
    "no document gives it: section roundness and tip rounding (Design Lab view)",
    "no document gives it: bar depth at the tip (p.11 gives the tip distance only; ASSUMPTION: that distance is to the door-side face of the tip, so depth = projection - tip)",
]
for _c, _L in STD.items():
    _L["source"] = (f"{CAT_SRC}: {_c} lever {_L['length']} long x {_L['proj']} projection, tip {_L['tip']} from the door"
                    + ("; handed" if _L.get("handed") else "") + "; shape: ASSA ABLOY Design Lab (LN rose) front view")
    _L["estimates"] = list(STD_EST)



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


def _catmull(P, per=24):
    out = [P[0]]
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for k in range(1, per + 1):
            t = k / per; t2 = t * t; t3 = t2 * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    return out


def std_path(L):
    """centerline in (u, v): neck straight up from inside the rose, a bend of radius R, then the blade centerline (the
    outer edge offset toward the door by half the bar depth). Returns (points, index where the blade starts)."""
    hc, R = L["hc"], L["R"]
    d0 = _interp(L["depth"], 0.0)
    if "ret" in L:          # J: straight bar, then a bend down to the door
        cv = L["proj"] - L["bar"] / 2; ue = L["length"] - L["bar"] / 2; r2 = L["ret"]["R"]
        cl = [(hc + R + (ue - r2 - hc - R) * i / 40, cv) for i in range(41)]
        cl += [(ue - r2 + r2 * math.sin(math.pi / 2 * k / 24), cv - r2 + r2 * math.cos(math.pi / 2 * k / 24)) for k in range(1, 25)]
        end = L["ret"]["end_v"] + L["tip_cap"][1]
        cl += [(ue, cv - r2 - (cv - r2 - end) * i / 30) for i in range(1, 31)]
    else:
        outer = [(hc + R, L["outer"][0][1])] + L["outer"]
        dense = _catmull(outer, 30)
        arc = [0.0]
        for a, b in zip(dense, dense[1:]):
            arc.append(arc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        cl = []
        for i, (u, v) in enumerate(dense):
            a = dense[max(i - 1, 0)]; b = dense[min(i + 1, len(dense) - 1)]
            tx, ty = b[0] - a[0], b[1] - a[1]; n = math.hypot(tx, ty) or 1
            d = _interp(L["depth"], arc[i] / arc[-1])
            cl.append((u + ty / n * d / 2, v - tx / n * d / 2))     # right-hand normal: toward the door
    cv0 = cl[0][1]; vb = cv0 - R
    pts = [(hc, 0.2 + (vb - 0.2) * i / 30) for i in range(31)]
    pts += [(hc + R - R * math.cos(math.pi / 2 * k / 30), vb + R * math.sin(math.pi / 2 * k / 30)) for k in range(1, 31)]
    nb = len(pts)
    pts += cl[1:]
    return pts, nb - 1


def std_lever_bmesh(L, ns=72):
    pts, ib = std_path(L)
    arc = [0.0]
    for a, b in zip(pts, pts[1:]):
        arc.append(arc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    a0, a1 = arc[ib], arc[-1]; abend = arc[31] if len(arc) > 31 else 0.0
    na, nb_ = L["hc"], L["neck_h"] / 2

    def sec(i):
        s = max(0.0, (arc[i] - a0) / ((a1 - a0) or 1))
        ba = _interp(L["depth"], s) / 2; bb = _interp(L["height"], s) / 2; zc = _interp(L["zc"], s); n = L["n"]
        k = 0.0 if arc[i] <= abend else min(1.0, (arc[i] - abend) / ((a0 - abend) or 1))
        k = k * k * (3 - 2 * k)
        return na + (ba - na) * k, nb_ + (bb - nb_) * k, zc * k, 2.0 + (n - 2.0) * k

    def ring(u, v, tu, tv, a, b, zc, n, shrink=0.0, scale=1.0):
        Nu, Nv = -tv, tu; out = []
        a = max(a - shrink, 0.004) * scale; b = max(b - shrink, 0.004) * scale
        for j in range(ns):
            th = 2 * math.pi * j / ns; c, s_ = math.cos(th), math.sin(th)
            x = math.copysign(abs(c) ** (2 / n), c) * a; z = math.copysign(abs(s_) ** (2 / n), s_) * b + zc
            out.append((L["hc"] - (u + Nu * x), -(v + Nv * x), z))
        return out

    rings = []
    for i, (u, v) in enumerate(pts):
        p = pts[max(i - 1, 0)]; q = pts[min(i + 1, len(pts) - 1)]
        tu, tv = q[0] - p[0], q[1] - p[1]; m = math.hypot(tu, tv) or 1
        rings.append(ring(u, v, tu / m, tv / m, *sec(i)))
    (u, v), p = pts[-1], pts[-2]
    tu, tv = u - p[0], v - p[1]; m = math.hypot(tu, tv) or 1; tu, tv = tu / m, tv / m
    a, b, zc, n = sec(len(pts) - 1)
    kind, amt = L["tip_cap"]
    for i in range(1, 11):
        ph = math.pi / 2 * i / 10
        if kind == "flat":
            rings.append(ring(u + tu * amt * math.sin(ph), v + tv * amt * math.sin(ph), tu, tv, a, b, zc, n, shrink=amt * (1 - math.cos(ph))))
        else:
            rings.append(ring(u + tu * amt * math.sin(ph), v + tv * amt * math.sin(ph), tu, tv, a, b, zc, n, scale=max(math.cos(ph), 0.03)))
    bm = bmesh.new(); vr = [[bm.verts.new(p) for p in r] for r in rings]
    for r0, r1 in zip(vr, vr[1:]):
        for j in range(ns):
            bm.faces.new((r0[j], r0[(j + 1) % ns], r1[(j + 1) % ns], r1[j]))
    bm.faces.new(vr[-1]); bm.faces.new(vr[0][::-1])
    return bm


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
    L = STD.get(job.get("lever", "L")) or LEVERS[job.get("lever", "L")]; R = ROSES[job.get("rose", "LN")]
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.0005, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.0005, -R["thick"])], "Rose", m, 96, 'Y')
    bevel(rose, 0.06, 5, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    import bpy
    code = job.get("lever", "L")
    if code in STD:
        g = std_build(STD[code], m)
    else:
        g = l_build(L, R, m, job)
    tag(g, "Lever (" + code + ")", "2", (0, -2.5, 0), "lever", pn)
    return _finish(job, L, R, rose, g, pn, hand, code)


def std_build(L, m):
    g = obj_from_bm("Lever", std_lever_bmesh(L), m)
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
        extra_est.append("rose screw spacing 1-1/4 (hidden under the rose; spacing not in the instructions)")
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
    return {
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
