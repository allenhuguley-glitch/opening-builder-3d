"""Corbin Russwin ML2000 Muséo lever 102 (Georgia collection) with the X rose = trim 102X, v02
(person approved the render 12/21/2026; it replaces v01, which was never merged and had wrong sizes).

Documents: ML2000 Series catalog 45300 (ASSA ABLOY AADSS1006326).
  PDF p.42  printed: spindle center to tip 4-29/32, projection 2-17/32; "Lever: Cast, Non-Handed lever". The top-view drawing
            beside those numbers is to scale (both printed sizes give 15.94 pt = 1 in), so SPEC values marked "p.42 drawing" are measured on it.
  PDF p.58  X rose, wrought: 2-1/8 diameter.
  PDF p.78  How To Order: "111X" = "Museo lever 111 with X rose", so 102X = lever 102 with X rose.
Shape between those sizes: Corbin Russwin Design Lab pictures from above and below, read through a fitted camera.
Layout: door face = plane Y=0, trim projects toward -Y; rose and stem concentric at x=0, z=0; the lever points -X (non-handed).
Parts: Rose (X), Lever (round stem; halfway out from the rose it drops to bar height with a tilted step; flat bar).
The lever is one closed surface built directly: straight columns along the stem up to the step, then level
slices of the L-shaped rest, sharing the same edge points. No booleans, so there is no seam where the step meets the bar.
Job: {"family": "lever_cr_ml2000_102", "part_number": "ML2000 Museo trim 102X", "finish": "US26D", "hand": "NA",
      "name": "CorbinRusswin_ML2000-102X_Lever_NA_v02", "screws": false}
"""
import math
import bmesh
import bpy
from obm_core import finish_mat, revolve, tag, obj_from_bm, IN
from families import lever_trim as LT

CAT = "Corbin Russwin ML2000 Series Mortise Locksets catalog 45300 (AADSS1006326)"
SPEC = dict(
    tip=4.90625,      # p.42 printed 4-29/32, spindle center to tip
    proj=2.53125,     # p.42 printed 2-17/32, door face to lever front
    rose_d=2.125,     # p.58 printed 2-1/8, X rose
    rose_t=0.309,     # p.42 drawing (the drawing does not say which rose it shows)
    stem_d=0.927,     # p.42 drawing
    bar_d=0.802,      # p.42 drawing, bar front to back
    inner_r=0.188,    # p.42 drawing, inside corner
    rose_r=0.050,     # p.42 drawing, rose edge rounding
    bar_h=0.470,      # no document gives it: bar height
    edge_r=0.035,     # no document gives it: edge rounding
    step_top=1.36,    # no document gives it: out from the door, where the stem's top starts to drop
    step_bot=1.50,    # no document gives it: where the step face reaches bar height
    crown=0.018,      # no document gives it: front face curve
    tip_sag=0.015,    # no document gives it: tip end curve
)
SOURCE = (CAT + " PDF p.42, Georgia 102: 4-29/32 spindle center to tip, 2-17/32 projection, and the to-scale top drawing "
          "(stem 0.927, bar 0.802 front to back, rose 0.309 thick, inside corner radius 0.188); p.78: X = X rose")
ESTIMATES = [
    "no document gives it: bar height 0.47, read from Corbin Russwin Design Lab pictures through a fitted camera",
    "no document gives it: the round stem drops to bar height between 1.36 and 1.50 from the door, with a tilted step face and a 0.07 blend at its foot (Design Lab pictures)",
    "no document gives it: edge rounding 0.035, front face curve 0.018, tip end curve 0.015 (Design Lab pictures)",
    "no document gives it: rose thickness 0.309 is measured on the p.42 drawing, which does not name its rose; the X rose's own thickness is not printed",
    "no document gives it: the lever is one piece cast with its stem (parts manual item not read)",
]


def _arc_y(z, half, sag):
    """How far a face with a shallow circular curve has dropped at height z (0 in the middle, sag at the edge)."""
    R = (half * half + sag * sag) / (2 * sag)
    return R - math.sqrt(R * R - min(abs(z), half) ** 2)


def _outline(z, S):
    """The L's outline at height z as (x, y out from door, rounding share): hub side, front, tip, back, inside corner."""
    r = S["stem_d"] / 2; h = S["bar_h"] / 2; R = S["inner_r"]; B = S["proj"] - S["bar_d"]; E = B - R; c = S["edge_r"] + 0.001
    P = S["proj"] - _arc_y(z, h, S["crown"]); X = -S["tip"] + _arc_y(z, h, S["tip_sag"]); w = math.sqrt(r * r - z * z)
    # edge rounding fades in from nothing at the foot of the step, where the stem's own flat edge takes over
    fade = lambda y: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (y - E) / 0.16)))
    lin = lambda a, b, n: [a + (b - a) * i / n for i in range(n)]
    corner = lambda cx, cy, a0: [(cx + c * math.cos(math.radians(a0 + 90 * i / 8)), cy + c * math.sin(math.radians(a0 + 90 * i / 8)), 1.0) for i in range(9)]
    p = [(w, y, fade(y)) for y in lin(E, E + 0.16, 10) + lin(E + 0.16, P - c, 10)]
    p += corner(w - c, P - c, 0)
    p += [(x, P, 1.0) for x in lin(w - c, X + c, 40)[1:]]
    p += corner(X + c, P - c, 90)
    p += [(X, y, 1.0) for y in lin(P - c, B + c, 10)[1:]]
    p += corner(X + c, B + c, 180)
    xa = -math.sqrt((r + R) ** 2 - z * z)
    p += [(x, B, 1.0) for x in lin(X + c, xa, 40)[1:]]
    for i in range(17):                      # round blend between the bar's back and the stem (part of a ring around the stem)
        a = math.radians(90 * i / 16); q = r + R - R * math.sin(a); y = E + R * math.cos(a)
        p.append((-math.sqrt(q * q - z * z), y, fade(y)))
    return p


def _lever_bmesh(S):
    r = S["stem_d"] / 2; h = S["bar_h"] / 2; T = S["rose_t"]; E = S["proj"] - S["bar_d"] - S["inner_r"]; e = S["edge_r"]
    J, M, Q = 24, 24, 6
    bm = bmesh.new()
    V = lambda x, y, z: bm.verts.new((x, -y, z))
    # 1. stem: straight columns along the cylinder, each ending on the step (or at the foot of the step, at bar height)
    m = (S["step_bot"] - S["step_top"]) / (r - h); tilt = math.atan2(r - h, S["step_bot"] - S["step_top"])
    f = (E - S["step_bot"]) / math.tan(tilt / 2)             # foot blend radius: it ends where the inside corner starts
    a = math.asin(h / r); zb = h + f * (1 - math.cos(tilt))  # top of the foot blend
    def step_y(z):
        if z <= h + 1e-9: return E
        if z < zb: return E - f * math.sin(math.acos(1 - (z - h) / f))
        return S["step_top"] + m * (r - z)
    up = [math.asin((h + f * (1 - math.cos(tilt * i / 8))) / r) for i in range(1, 9)]
    up += [up[-1] + (math.pi / 2 - up[-1]) * i / 24 for i in range(1, 25)]
    th = [-q for q in reversed(up)] + [-a + 2 * a * j / J for j in range(J + 1)] + up
    n = len(up); K = 8
    col = lambda q, sx: [V(sx * r * math.cos(q), T + (step_y(abs(r * math.sin(q))) - T) * i / K, r * math.sin(q)) for i in range(K + 1)]
    right = [col(q, 1) for q in th]; left = [col(q, -1) for q in th]
    for side in (right, left):
        for A, C in zip(side[:-1], side[1:]):
            for i in range(K):
                bm.faces.new((A[i], A[i + 1], C[i + 1], C[i]))
    def rows(idx):                           # step face and foot blend: straight lines across, one per column height
        out = []
        for i in idx:
            A, C = right[i][-1], left[i][-1]
            out.append([A] + [bm.verts.new(A.co.lerp(C.co, k / M)) for k in range(1, M)] + [C])
        for A, C in zip(out[:-1], out[1:]):
            for k in range(M):
                bm.faces.new((A[k], A[k + 1], C[k + 1], C[k]))
        return out[0]                        # the row at bar height
    top = rows(range(n + J, len(th))); bot = rows(range(n, -1, -1))
    bm.faces.new([c[0] for c in right] + [c[0] for c in reversed(left)])      # end hidden in the rose
    # 2. the L from the foot of the step outward: level slices; the stem's last section supplies the open edge
    base = _outline(h, S); N = len(base)
    nrm = []
    for i in range(N):
        A, C = base[max(i - 1, 0)], base[min(i + 1, N - 1)]; dx, dy = C[0] - A[0], C[1] - A[1]; L = math.hypot(dx, dy) or 1
        nrm.append((dy / L, -dx / L))        # outward (the outline runs hub side > front > tip > back)
    cache = {}
    def at(i, z):
        key = round(z, 9)
        if key not in cache: cache[key] = _outline(z, S)
        return cache[key][i]
    def slice_at(j, q):
        """j = level -J/2..J/2 on the side wall; q = 0..Q step around the rounded edge"""
        sgn = 1 if j > 0 else -1; b = math.radians(90 * q / Q); row = []
        frac = r * math.sin(a * 2 * j / J) / h
        for i in range(N):
            ek = e * base[i][2]; side = h - ek
            z = frac * side if q == 0 else sgn * (side + ek * math.sin(b))
            x, y, _ = at(i, z); ins = ek * (1 - math.cos(b))
            row.append((x - nrm[i][0] * ins, y - nrm[i][1] * ins, z))
        return row
    levels = [(-J // 2, q) for q in range(Q, 0, -1)] + [(j, 0) for j in range(-J // 2, J // 2 + 1)] + [(J // 2, q) for q in range(1, Q + 1)]
    S2 = [[V(*p) for p in slice_at(j, q)] for j, q in levels]
    for A, B_ in zip(S2[:-1], S2[1:]):
        for i in range(N - 1):
            bm.faces.new((A[i], A[i + 1], B_[i + 1], B_[i]))
    bm.faces.new(S2[-1] + top[1:-1][::-1]); bm.faces.new((S2[0] + bot[1:-1][::-1])[::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    return bm


def _smooth(o, deg):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))


def build(job):
    S = SPEC
    m = finish_mat(job.get("finish", "US26D"))
    pn = job.get("part_number", "ML2000 Museo trim 102X")
    rr, t, c = S["rose_d"] / 2, S["rose_t"], S["rose_r"]
    edge = [(rr - c + c * math.cos(math.radians(90 * i / 8)), -(t - c + c * math.sin(math.radians(90 * i / 8)))) for i in range(9)]
    rose = revolve([(0.0005, 0), (rr, 0)] + edge + [(0.0005, -t)], "Rose", m, 128, 'Y')
    _smooth(rose, 30)
    tag(rose, "Rose X", "1", (0, -1.2, 0), "", pn)
    lever = obj_from_bm("Lever", _lever_bmesh(S), m)
    _smooth(lever, 25)
    tag(lever, "Lever 102 (Georgia, cast)", "2", (0, -2.5, 0), "lever", pn)
    R = dict(dia=S["rose_d"], thick=S["rose_t"], source=CAT + " PDF p.58 (X rose, wrought, 2-1/8)")
    L = dict(length=S["tip"] + S["stem_d"] / 2, proj=S["proj"], source=SOURCE, estimates=list(ESTIMATES))
    job = dict(job); job["screws"] = False
    man = LT._finish(job, L, R, rose, lever, pn, "NA", "102")
    man["family"] = "lever_cr_ml2000_102"
    man["published"][0]["label"] = "Lever overall length (4-29/32 + half the stem)"
    man["published"].insert(0, {"label": "Spindle center to tip", "value": S["tip"], "tol": 0.02, "measure": {"kind": "reach_origin", "node": "Lever", "axis": "x"}})
    w42, w58 = CAT + " PDF p.42 (Georgia 102)", CAT + " PDF p.58 (X rose)"
    man["values"] = [
        {"key": "tip", "label": "Spindle center to tip", "unit": "in", "required": True, "value": S["tip"], "from": "document", "where": w42},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": S["proj"], "from": "document", "where": w42},
        {"key": "rose_dia", "label": "Rose diameter", "unit": "in", "required": True, "value": S["rose_d"], "from": "document", "where": w58},
    ]
    return man
