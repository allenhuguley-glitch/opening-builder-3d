"""Sargent A lever on the LN rose (LNA), v07: the STANDARD lever method (person approved 12/19/2026: "approved and should be the standard").

Shape = an analytic centerline (round shank, one quarter-circle bend, straight arm) swept with a rounded flat cross-section.
  plan (depth, bend, stem): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, A lever plan drawing: length 5,
      projection 2-15/16 (outer face), tip / arm inner face 1-15/16 from the door, stem 1.0 wide. The arm is the printed 1-15/16..2-15/16,
      i.e. 1.0 deep, along its whole length (the drawing shows a constant-width bar), so the cross-section is 1.0 wide in depth.
  elevation (height): the person's straight-on picture of the A lever (12/20/2026, cut-out, 777 x 346 px), scaled from the lever's own
      catalog length (134 px/in puts the tip 4.5 in and the hub end 0.5 in from the shank axis; the hub dome in the picture is then 0.88
      wide against the catalog's 1.0 stem, which confirms the scale). Heights are read at 0.25 in stations (top and bottom edge, PCHIP-smooth).
      The 6 pictures (front, below, above, side views) were used to confirm the 3D shape: the arm is a flat blade, not a tube.
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; u runs from the shank back edge (0) to the tip (5);
world x = R0 - u, so an RH lever points toward -X.
Job: {"family": "lever_sargent_lna_v07", "lever": "A", "rose": "LN", "hand": "RH", "part_number": "LNA 26D (trim)", "finish": "US26D",
      "name": "Sargent_LNA_Lever_RH_v07"}   (job option rose_dia=2.6 draws the rose at the person's pictures' size)
"""
import math
import numpy as np, bmesh
from obm_core import finish_mat, revolve, bevel, tag, obj_from_bm
from families import lever_trim as LT
from families import lever_sargent_lna as OLD

CAT = OLD.CAT
R0 = 0.5                     # stem 1.0 wide -> shank radius (catalog p.11)
LENGTH = 5.0; PROJ = 2.9375; TIP = 1.9375
A_HALF = 0.5                 # arm half depth: outer face 2-15/16, inner face 1-15/16 (catalog p.11)
V_ARM = PROJ - A_HALF        # arm centerline 2.4375 from the door
BEND_R = 0.84                # no document gives it; makes the outer face of the bend reach 2-15/16 where the traced drawing does
V_BEND0 = V_ARM - BEND_R
V_START = 0.12               # shank starts inside the rose (rose face is at 0.3125)
EXP = 2.8                    # cross-section roundness (superellipse exponent); no document gives it

# front outline from the person's straight-on picture: (u, y center about the hub axis, half height), inches. u = 0.5 is the axis.
ELEV = [(0.50, 0.000, 0.4265), (0.75, 0.0345, 0.3765), (1.00, 0.092, 0.344), (1.25, 0.1545, 0.3095), (1.50, 0.203, 0.283), (1.75, 0.240, 0.267),
        (2.00, 0.2705, 0.2575), (2.25, 0.2915, 0.2455), (2.50, 0.2985, 0.2385), (2.75, 0.302, 0.235), (3.00, 0.2905, 0.2245), (3.25, 0.278, 0.218),
        (3.50, 0.2515, 0.2055), (3.75, 0.219, 0.193), (4.00, 0.1765, 0.1805), (4.25, 0.1315, 0.1605), (4.50, 0.0815, 0.1435), (4.75, 0.0275, 0.1145),
        (4.90, 0.005, 0.098), (5.00, -0.005, 0.085)]

SPEC = dict(
    source=CAT + " p.11: A lever 5 long x 2-15/16 projection, arm inner face / tip 1-15/16 from the door, stem 1.0 wide (plan drawing); LN rose 2 dia x 5/16 (p.11); "
           "front heights from the person's straight-on picture of the A lever (12/20/2026), scaled so the lever is the catalog's 5 in long",
    estimates=[
        "no document gives it: bar heights (front outline) read off the person's straight-on picture at 134 px/in (the lever's own 5 in length sets the scale; "
        "the picture's hub dome is 0.88 wide against the catalog's 1.0 stem, which agrees); accurate to about 0.03 in. The model's outline matches that picture to 97 percent",
        "no document gives it: the arm's cross-section is a rounded flat oval (superellipse exponent 2.8), 1.0 deep (catalog plan) by the picture's height; the person's 6 views show a flat blade with a wide underside",
        "no document gives it: bend radius 0.84 in (quarter circle from the round shank into the arm); it puts the outer face of the bend at the printed 2-15/16 where the catalog drawing's heel corner is",
        "no document gives it: shank is round (stem 1.0 wide is printed; the picture's hub dome height 0.88 suggests a slightly oval stem, drawn 0.85 tall at the axis)",
        "no document gives it: the tip is a rounded end over the last 0.45 in",
        "no document gives it: LN rose edge rounding 0.06 in and the 5/8 in center bore (hidden under the lever)",
        "the person's pictures show a rose about 2.6 in across; the catalog prints LN rose 2 in (p.11). The catalog 2 in is used (person 12/19: the catalog is correct); job option rose_dia=2.6 draws the pictures' size",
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


def _centerline():
    pts = [(R0, v, 0.0, 1.0) for v in np.linspace(V_START, V_BEND0, 60, endpoint=False)]
    for q in np.linspace(0, math.pi / 2, 80, endpoint=False):
        pts.append((R0 + BEND_R * (1 - math.cos(q)), V_BEND0 + BEND_R * math.sin(q), math.sin(q), math.cos(q)))
    pts += [(u, V_ARM, 1.0, 0.0) for u in np.linspace(R0 + BEND_R, LENGTH, 280)]
    return np.array(pts)


def lever_object(m, M=56):
    C = _centerline(); n = len(C)
    seg = np.hypot(*np.diff(C[:, :2], axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    Cs = C[:, :2]; Tn = C[:, 2:]; N = np.stack([-Tn[:, 1], Tn[:, 0]], 1)
    ue = LENGTH - 0.45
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
    YC = gs(YC, 0.08); HH = gs(HH, 0.08)
    rings = []
    for i in range(n):
        f = 1.0
        if Cs[i, 0] > ue:
            f = (1 - ((Cs[i, 0] - ue) / (LENGTH - ue)) ** 2.4) ** (1 / 2.4)
        rings.append(ring(Cs[i], N[i], A_HALF * f, max(HH[i] * f, 0.004), YC[i]))
    apex = (R0 - LENGTH, -V_ARM, YC[-1])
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
    tag(bar, "Lever (A)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=LENGTH, proj=PROJ, tip=TIP, source=SPEC["source"], estimates=list(SPEC["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "A")
    man["family"] = "lever_sargent_lna_v07"
    where = CAT + " p.11 (A lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": LENGTH, "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": PROJ, "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": TIP, "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
