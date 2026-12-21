"""Sargent L lever on the LN rose (LNL), v07: built with the approved LNA v07 / LNB v03 method (analytic centerline, swept rounded flat section).

  plan (depth, hook, stem): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, L lever plan drawing: length 5, projection 2-3/8
      (outer face), tip 5/16 from the door, stem 1-1/8 wide (1.12 read off the drawing; the drawing's own stem dimension). The L is a flat plate
      2.012..2.375 from the door (0.363 deep) that runs straight for about 3 in and then hooks toward the door in a circular arc that ends 5/16 from the
      door. The arc start, radius and the short straight end are a least-squares fit of the traced p.11 drawing (data in this file) with the two printed
      numbers (length 5.0, tip 5/16) forced; fit error about 0.05 in rms against the traced outline.
  elevation (height): the person's straight-on picture of the L lever (12/20/2026, cut-out, 900 x 432 px), scaled so the lever is the catalog's 5 in long
      (tip to hub end = 151 px/in). Heights are read at stations from the cut-out edge and, over the rose, from the dark edge line; the hub end is a half ellipse
      (0.60 long x 0.56 high) fitted to the picture. The shank is round, the stem width wide, concentric with the rose (the picture puts the rose center 0.12 in
      farther from the hub end than a 1.12 stem does; the catalog stem is kept).
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; u runs from the hub end (0) to the tip (5);
world x = R0 - u, so an RH lever points toward -X.
Job: {"family": "lever_sargent_lnl_v07", "lever": "L", "rose": "LN", "hand": "RH", "part_number": "LNL 26D (trim)", "finish": "US26D",
      "name": "Sargent_LNL_Lever_RH_v07"}   (job option rose_dia=2.86 draws the rose at the person's picture size)
"""
import math
import numpy as np, bmesh
from obm_core import finish_mat, revolve, bevel, boolean, tag, obj_from_bm
from families import lever_trim as LT
from families import lever_sargent_lna as OLD

CAT = OLD.CAT
R0 = 0.56                    # stem 1.12 wide -> shank radius / axis distance from the hub end (catalog p.11 L plan)
LENGTH = 5.0; PROJ = 2.375; TIP = 0.3125
V_IN = 2.012                 # inner face of the flat plate, printed projection 2-3/8 = outer face (p.11 plan drawing, scaled on the two printed heights)
H_PLATE = (PROJ - V_IN) / 2  # half depth of the plate 0.1815
VC = V_IN + H_PLATE          # centerline of the flat plate 2.1935
ARC_R = 1.734                # hook arc radius: fit of the traced drawing with length 5 and tip 5/16 forced
V_END = TIP                  # the hook ends 5/16 from the door (printed)
HOOK_STRAIGHT = VC - ARC_R - V_END     # short straight run after the quarter circle (0.147)
UK = LENGTH - H_PLATE - ARC_R          # where the hook starts (3.0845); outer face of the quarter circle ends at u = 5.0 (printed)
EXP = float(__import__('os').environ.get('LNL_EXP', 4.0))   # cross-section roundness (superellipse exponent); no document gives it
SMOOTH = 0.05
HUB_A = 0.60                 # hub end half ellipse: length (in u)
SHANK_R = 0.56               # round shank = catalog stem 1.12 wide; its back edge is flush with the plate hub end (u = 0), person 12/19

# front outline from the person's straight-on picture: (u from the hub end, y center about the hub axis, half height), inches
ELEV = [(0.60, -0.043, 0.5700), (0.80, -0.0397, 0.5728), (1.00, -0.043, 0.5894), (1.25, -0.043, 0.6026), (1.50, -0.043, 0.6093), (1.75, -0.040, 0.6144),
        (2.00, -0.0415, 0.6225), (2.25, -0.0397, 0.6258), (2.50, -0.0364, 0.6159), (2.75, -0.0331, 0.6126), (3.00, -0.0390, 0.6026), (3.25, -0.0364, 0.5960),
        (3.50, -0.0331, 0.5927), (3.75, -0.0323, 0.5786), (4.00, -0.0331, 0.5596), (4.25, -0.0265, 0.5397), (4.50, -0.0248, 0.5149),
        (4.75, -0.0298, 0.4834), (4.90, -0.0232, 0.4503), (5.00, -0.0199, 0.3742)]

SPEC = dict(
    source=CAT + " p.11: L lever 5 long x 2-3/8 projection, tip 5/16 from the door, stem 1-1/8 (plan drawing: flat plate 2.012..2.375 from the door, hooked toward the door); LN rose 2 dia x 5/16 (p.11); "
           "front heights from the person's straight-on picture of the L lever (12/20/2026), scaled so the lever is the catalog's 5 in long",
    estimates=[
        "no document gives it: plate heights (front outline) read off the person's straight-on picture at 151 px/in (tip to hub end = the catalog 5 in), 1.2 in tall along the arm, 0.75 at the tip; accurate to about 0.03 in; the dark edge line over the rose is read directly",
        "no document gives it: the hub end is a half ellipse 0.60 long x 0.56 high fitted to the picture; the picture's rose center sits 0.12 in farther from the hub end than a 1.12 stem puts the shank axis, so the lever is drawn on the catalog stem and the rose is concentric with the shank",
        "no document gives it: hook arc start (u 3.08), radius 1.73 and the 0.15 straight end are a fit of the traced catalog plan drawing, whose vertical scale is stretched (only the printed 5, 2-3/8 and 5/16 are exact); fit error about 0.05 in rms",
        "no document gives it: the plate's cross-section is a rounded flat section (superellipse exponent 4, flatter than the A and B levers); the end face is flat",
        "no document gives it: the round shank is the catalog 1.12 in stem, back edge flush with the plate hub end, from the rose face into the plate, joined with a 0.04 in edge rounding; plate height at the hub end raised 0.014 above the picture so the shank stays inside its silhouette",
        "no document gives it: LN rose edge rounding 0.06 in and the 5/8 in center bore (hidden under the lever)",
        "the person's picture shows a rose about 2.86 in across (the rose is cropped on the right, measured on the visible arc); the catalog prints LN rose 2 in (p.11). The catalog 2 in is used (person 12/19: the catalog is correct); job option rose_dia=2.86 draws the picture's size",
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


def _hz(uf):
    uf = min(max(uf, 0.0), LENGTH)
    b = _fhy(max(uf, HUB_A))
    if uf < HUB_A: b *= math.sqrt(max(1 - ((HUB_A - uf) / HUB_A) ** 2, 0.0))
    return _fyc(max(uf, HUB_A)), b


def _centerline():
    """(u, v, tu, tv, turn angle) from the hub end, flat plate, quarter-circle hook, short straight end"""
    pts = []
    for t in np.linspace(0, math.pi / 2, 50, endpoint=False): pts.append((HUB_A * (1 - math.cos(t)), VC, 1.0, 0.0, 0.0))
    for u in np.linspace(HUB_A, UK, 130, endpoint=False): pts.append((u, VC, 1.0, 0.0, 0.0))
    for q in np.linspace(0, math.pi / 2, 190, endpoint=False):
        pts.append((UK + ARC_R * math.sin(q), VC - ARC_R * (1 - math.cos(q)), math.cos(q), -math.sin(q), q))
    for d in np.linspace(0, HOOK_STRAIGHT, 8): pts.append((UK + ARC_R, VC - ARC_R - d, 0.0, -1.0, math.pi / 2))
    return np.array(pts)


def lever_object(m, M=64):
    C = _centerline(); n = len(C)
    seg = np.hypot(*np.diff(C[:, :2], axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    Cs = C[:, :2]; Tn = C[:, 2:4]; N = np.stack([-Tn[:, 1], Tn[:, 0]], 1)
    th = np.linspace(0, 2 * math.pi, M, endpoint=False)
    def ring(c, nn, aa, bb, zc):
        out = []
        for q in th:
            cq, sq = math.cos(q), math.sin(q)
            ca = abs(cq) ** (2 / EXP) * (1 if cq >= 0 else -1); sb = abs(sq) ** (2 / EXP) * (1 if sq >= 0 else -1)
            out.append((R0 - (c[0] + nn[0] * aa * ca), -(c[1] + nn[1] * aa * ca), zc + bb * sb))
        return out
    UF = Cs[:, 0] + H_PLATE * np.sin(C[:, 4])              # outer-face u seen from the front
    YC = np.array([_hz(u)[0] for u in UF]); HH = np.array([_hz(u)[1] for u in UF])
    def gs(x, sig):
        s_ = sig / (cum[-1] / n); k_ = int(3 * s_); w_ = np.exp(-0.5 * (np.arange(-k_, k_ + 1) / s_) ** 2); w_ /= w_.sum()
        return np.convolve(np.concatenate([np.repeat(x[0], k_), x, np.repeat(x[-1], k_)]), w_, 'valid')
    k0 = 52                                                 # keep the hub-end ellipse (first 0.6 in) unsmoothed
    YC[k0:] = gs(YC, SMOOTH)[k0:]; HH[k0:] = gs(HH, SMOOTH)[k0:]
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in ring(Cs[i], N[i], H_PLATE, max(HH[i], 0.004), YC[i])] for i in range(n)]
    for i in range(n - 1):
        for j in range(M):
            bm.faces.new((V[i][j], V[i][(j + 1) % M], V[i + 1][(j + 1) % M], V[i + 1][j]))
    bm.faces.new(V[0][::-1]); bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm("Lever", bm, m)


def build(job):
    R = dict(LT.ROSES["LN"]); R["dia"] = float(job.get("rose_dia", 2.0))
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    rose = revolve([(0.3125, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.3125, -R["thick"])], "Rose", m, 128, 'Y')
    bevel(rose, 0.06, 6, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    bar = lever_object(m)
    shank = revolve([(0.0005, -R["thick"]), (SHANK_R, -R["thick"]), (SHANK_R, -(V_IN + 0.10)), (0.0005, -(V_IN + 0.10))], "shank", m, 128, 'Y')
    boolean(bar, shank, 'UNION')
    bevel(bar, 0.04, 4, 30)
    bar.data.materials.clear(); bar.data.materials.append(m)
    for p in bar.data.polygons:
        p.material_index = 0; p.use_smooth = True
    tag(bar, "Lever (L)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=LENGTH, proj=PROJ, tip=TIP, source=SPEC["source"], estimates=list(SPEC["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "L")
    man["family"] = "lever_sargent_lnl_v07"
    where = CAT + " p.11 (L lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": LENGTH, "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": PROJ, "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": TIP, "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
