"""Sargent B lever (LNB) on the LN rose, v03: built with the approved LNA v07 method (analytic centerline, swept rounded flat oval).

  plan (depth, bend, stem, arm angle): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, B lever plan drawing: length 5,
      projection 2-5/8 (outer face), tip / arm inner face 1-5/8 from the door, stem 1-1/4 wide. The arm is a blade that leans back toward the door
      after its first 2.1 in and narrows toward the tip; its depth and angle are read off the catalog plan drawing (scripts/trace-p11-levers.py,
      data/sargent_std_levers_p11.json) between the printed dimensions.
  elevation (height): the person's straight-on picture of the B lever (12/20/2026, cut-out, 836 x 371 px), scaled so the tip is the catalog 5 in from the
      shank back edge with the rose center on the shank axis (149 px/in). Heights are read at 0.25 in stations.
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; u runs from the shank back edge (0) to the tip (5);
world x = R0 - u, so an RH lever points toward -X.
Job: {"family": "lever_sargent_lnb", "lever": "B", "rose": "LN", "hand": "RH", "part_number": "LNB 26D (trim)", "finish": "US26D",
      "name": "Sargent_LNB_Lever_RH_v03"}
"""
import math
import numpy as np, bmesh
from obm_core import finish_mat, revolve, bevel, tag, obj_from_bm
from families import lever_trim as LT
from families import lever_sargent_lna as OLD

CAT = OLD.CAT
R0 = 0.625                   # stem 1-1/4 wide -> shank half width / axis position (catalog p.11)
LENGTH = 5.0; PROJ = 2.625; TIP = 1.625
V_FLAT = 2.354               # centerline of the flat part of the arm (outer face 2-5/8, inner face 2.083 read from the plan drawing)
H_FLAT = PROJ - V_FLAT       # arm half depth in the flat part, 0.271
U_KINK = 2.1                 # the arm leans back toward the door after this u (plan drawing)
C1, C2 = -0.1366, -0.0328    # leaning part: centerline v = V_FLAT + C1 t + C2 t^2, t = u - U_KINK (least squares to the traced plan drawing at u 2.4..4.8)
H1, H2 = -0.0325, -0.0034    # the arm narrows toward the tip (same fit): half depth 0.271 -> 0.16
BEND_R = 0.80                # no document gives it; the traced shank reaches the arm at u about 1.4
V_BEND0 = V_FLAT - BEND_R
V_START = 0.12               # shank starts inside the rose (rose face is at 0.3125)
H_SHANK = 0.625              # shank half width in plan (stem 1.25 printed)
EXP = 2.8                    # cross-section roundness (superellipse exponent); no document gives it
SMOOTH = 0.50                # arclength smoothing of heights and depth along the path (removes the crease where the shank turns into the arm)

# front outline from the person's straight-on picture: (u, y center about the hub axis, half height), inches. u = R0 is the axis.
ELEV = [(0.625, -0.007, 0.440), (0.85, -0.034, 0.480), (1.10, -0.039, 0.503), (1.35, -0.040, 0.510), (1.60, -0.040, 0.513),
        (2.00, -0.0403, 0.5134), (2.25, -0.0403, 0.5134), (2.50, -0.0403, 0.5134), (2.75, -0.0436, 0.5101), (3.00, -0.0436, 0.5034),
        (3.25, -0.0369, 0.4899), (3.50, -0.0369, 0.4765), (3.75, -0.0369, 0.4631), (4.00, -0.0369, 0.4430), (4.25, -0.0336, 0.4396),
        (4.50, -0.0336, 0.4329), (4.75, -0.0302, 0.4161), (4.90, -0.020, 0.380), (5.00, -0.013, 0.300)]

SPEC = dict(
    source=CAT + " p.11: B lever 5 long x 2-5/8 projection, arm inner face / tip 1-5/8 from the door, stem 1-1/4 wide (plan drawing); LN rose 2 dia x 5/16 (p.11); "
           "front heights from the person's straight-on picture of the B lever (12/20/2026), scaled so the lever is the catalog's 5 in long",
    estimates=[
        "no document gives it: bar heights (front outline) read off the person's straight-on picture at 149 px/in (tip to shank back edge = the catalog 5 in, rose center on the shank axis); "
        "the arm is 1.0 tall at its widest, 0.6 at the tip; the hub dome is 0.88 tall in the picture against the catalog's 1.25 stem width (the A lever agreed within 12 percent, this one is 30 percent off, so the shank is drawn 1.25 wide by 0.88 tall); accurate to about 0.03 in",
        "no document gives it: arm depth and lean angle between the printed dimensions are read off the catalog plan drawing (flat 0.54 deep to u 2.1, then leaning back (about 8 degrees at first, 18 at the tip) and narrowing to 0.32 at the tip)",
        "no document gives it: the arm's cross-section is a rounded flat oval (superellipse exponent 2.8)",
        "no document gives it: bend radius 0.80 in (quarter circle from the round shank into the arm) and the shank narrowing from 1.25 to the arm depth through the bend",
        "no document gives it: the tip is a rounded end over the last 0.2 in",
        "no document gives it: lever heights in the rose region (u 0.6 to 1.8) are read by eye from the shading, the lever outline is not cut out there",
        "no document gives it: LN rose edge rounding 0.06 in and the 5/8 in center bore (hidden under the lever)",
        "the person's picture shows a rose about 2.4 in across; the catalog prints LN rose 2 in (p.11). The catalog 2 in is used (person 12/19: the catalog is correct); job option rose_dia=2.4 draws the picture's size",
    ],
)


def _hermite(tab):
    x = np.array([a for a, *_ in tab], float); y = np.array([b for _, b in tab], float)
    d = np.diff(y) / np.diff(x); m = np.zeros(len(x)); m[0] = d[0]; m[-1] = d[-1]
    for i in range(1, len(x) - 1):
        m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    def f(u):
        u = min(max(u, x[0]), x[-1]); k = min(max(int(np.searchsorted(x, u) - 1), 0), len(x) - 2); h = x[k + 1] - x[k]; t = (u - x[k]) / h
        return float((2*t**3 - 3*t**2 + 1)*y[k] + (t**3 - 2*t**2 + t)*h*m[k] + (-2*t**3 + 3*t**2)*y[k + 1] + (t**3 - t**2)*h*m[k + 1])
    return f


_fyc = _hermite([(u, c) for u, c, h in ELEV]); _fhy = _hermite([(u, h) for u, c, h in ELEV])


def _hz(u):
    u = max(u, R0); return _fyc(u), _fhy(u)


def _t(u):
    k = 0.15                                   # soft corner where the arm starts to lean back
    return k * math.log(1 + math.exp((u - U_KINK) / k))


def _v_arm(u):
    t = _t(u); return V_FLAT + C1 * t + C2 * t * t


def _h_arm(u):
    t = _t(u); return H_FLAT + H1 * t + H2 * t * t


def _centerline():
    pts = [(R0, v, 0.0, 1.0) for v in np.linspace(V_START, V_BEND0, 60, endpoint=False)]
    for q in np.linspace(0, math.pi / 2, 80, endpoint=False):
        pts.append((R0 + BEND_R * (1 - math.cos(q)), V_BEND0 + BEND_R * math.sin(q), math.sin(q), math.cos(q)))
    for u in np.linspace(R0 + BEND_R, LENGTH, 300):
        dv = (_v_arm(u + 1e-4) - _v_arm(u - 1e-4)) / 2e-4; n = math.hypot(1, dv)
        pts.append((u, _v_arm(u), 1 / n, dv / n))
    return np.array(pts)


def _half_depth(C):
    """plan half depth along the path: shank 1.25 wide, narrowing through the bend to the arm"""
    out = []
    for (u, v, tu, tv) in C:
        if tu == 0.0 and tv == 1.0: out.append(H_SHANK); continue
        if v < V_FLAT - 1e-9 and u < R0 + BEND_R - 1e-9:
            t = (v - V_BEND0) / BEND_R; t = min(max(t, 0), 1); w = t * t * (3 - 2 * t); out.append(H_SHANK + (_h_arm(R0 + BEND_R) - H_SHANK) * w)
        else: out.append(_h_arm(u))
    return np.array(out)


def lever_object(m, M=56):
    C = _centerline(); n = len(C)
    seg = np.hypot(*np.diff(C[:, :2], axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    Cs = C[:, :2]; Tn = C[:, 2:]; N = np.stack([-Tn[:, 1], Tn[:, 0]], 1)
    ue = LENGTH - 0.2
    th = np.linspace(0, 2 * math.pi, M, endpoint=False)
    def ring(c, nn, aa, bb, zc):
        out = []
        for q in th:
            cq, sq = math.cos(q), math.sin(q)
            ca = abs(cq) ** (2 / EXP) * (1 if cq >= 0 else -1); sb = abs(sq) ** (2 / EXP) * (1 if sq >= 0 else -1)
            out.append((R0 - (c[0] + nn[0] * aa * ca), -(c[1] + nn[1] * aa * ca), zc + bb * sb))
        return out
    YC = np.array([_hz(Cs[i, 0])[0] for i in range(n)]); HH = np.array([_hz(Cs[i, 0])[1] for i in range(n)])
    def gs(x, sig):
        s_ = sig / (cum[-1] / n); k_ = int(3 * s_); w_ = np.exp(-0.5 * (np.arange(-k_, k_ + 1) / s_) ** 2); w_ /= w_.sum()
        return np.convolve(np.concatenate([np.repeat(x[0], k_), x, np.repeat(x[-1], k_)]), w_, 'valid')
    YC = gs(YC, SMOOTH); HH = gs(HH, SMOOTH); HD = np.minimum(gs(_half_depth(C), SMOOTH), PROJ - Cs[:, 1])   # smoothing must not push the outer face past the printed 2-5/8
    rings = []
    for i in range(n):
        f = 1.0
        if Cs[i, 0] > ue:
            f = (1 - ((Cs[i, 0] - ue) / (LENGTH - ue)) ** 2.4) ** (1 / 2.4)
        rings.append(ring(Cs[i], N[i], HD[i] * f, max(HH[i] * f, 0.004), YC[i]))
    apex = (R0 - LENGTH, -_v_arm(LENGTH), YC[-1])
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in rg] for rg in rings]; ap = bm.verts.new(apex)
    for i in range(len(V) - 1):
        for j in range(M):
            bm.faces.new((V[i][j], V[i][(j + 1) % M], V[i + 1][(j + 1) % M], V[i + 1][j]))
    bm.faces.new(V[0][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm("Lever", bm, m)


def build(job):
    R = dict(LT.ROSES["LN"]); R["dia"] = float(job.get("rose_dia", 2.0))
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.3125, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.3125, -R["thick"])], "Rose", m, 128, 'Y')
    bevel(rose, 0.06, 6, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    bar = lever_object(m)
    bar.data.materials.clear(); bar.data.materials.append(m)
    for p in bar.data.polygons:
        p.material_index = 0; p.use_smooth = True
    tag(bar, "Lever (B)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=LENGTH, proj=PROJ, tip=TIP, source=SPEC["source"], estimates=list(SPEC["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "B")
    man["family"] = "lever_sargent_lnb"
    where = CAT + " p.11 (B lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": LENGTH, "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": PROJ, "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": TIP, "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
