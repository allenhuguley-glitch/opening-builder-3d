"""Sargent P lever on the LN rose (LNP), v02: built with the approved LNA v07 / LNB v03 / LNL v07 method (analytic centerline, swept rounded flat section).

  plan (depth, sweep, stem): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, P lever plan drawing: length 5-1/2, projection 2-1/2
      (outer face), tip 5/16 from the door, stem about 1.08 wide (hub end 0.54 read off the drawing). The P is a flat plate (inner face 2.14, outer face 2.50
      from the door) that runs straight for about 2.25 in and then sweeps toward the door along a smooth power curve (v = VC - K (u - 2.25)^2.05) to the tip.
      Start and exponent are a fit of the traced p.11 drawing (equal plate thickness on both sides of the centerline, residual about 0.03 in);
      K and the end of the sweep are solved so the outer face ends at the printed length 5.5 and the tip's lowest point is the printed 5/16 from the door.
  elevation (height): the person's straight-on picture of the P lever (12/20/2026, cut-out, 778 x 375 px), scaled so the lever is the catalog's 5.5 in long
      (tip to hub end = 123.1 px/in). Heights are read at stations from the cut-out edge and, over the rose, from the dark edge line; the hub end is a half ellipse.
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; u runs from the hub end (0) to the tip (5.5);
world x = R0 - u, so an RH lever points toward -X.
Job: {"family": "lever_sargent_lnp_v02", "lever": "P", "rose": "LN", "hand": "RH", "part_number": "LNP 26D (trim)", "finish": "US26D",
      "name": "Sargent_LNP_Lever_RH_v02"}   (job option rose_dia=3.05 draws the rose at the person's picture size)
"""
import math
import numpy as np, bmesh
from obm_core import finish_mat, revolve, bevel, boolean, tag, obj_from_bm
from families import lever_trim as LT
from families import lever_sargent_lna as OLD

CAT = OLD.CAT
R0 = 0.54                    # stem about 1.08 wide -> shank radius / axis distance from the hub end (catalog p.11 P plan drawing, hub end at 0.54)
LENGTH = 5.5; PROJ = 2.5; TIP = 0.3125
H_PLATE = 0.18               # half depth of the plate; no document gives it (p.11 draws 0.37, the L plate is 0.363): 0.36 used
V_IN = PROJ - 2 * H_PLATE    # inner face of the flat plate 2.14
VC = V_IN + H_PLATE          # centerline of the flat plate 2.32
US = 2.25                    # where the sweep starts: fit of the traced p.11 drawing
PW = 2.05                    # sweep curve exponent: same fit
EXP = float(__import__('os').environ.get('LNP_EXP', 4.0))   # cross-section roundness (superellipse exponent); no document gives it
SMOOTH = 0.05
HUB_A = 0.60                 # hub end half ellipse: length (in u)
SHANK_R = 0.54               # round shank = stem 1.08 wide; its back edge is flush with the plate hub end (u = 0), as on the LNL v07


def _sweep(K, ue):
    """centerline point and unit tangent (tu, tv) of the sweep at u = ue"""
    x = max(ue - US, 0.0); v = VC - K * x ** PW; dv = -K * PW * x ** (PW - 1) if x > 0 else 0.0
    n = math.hypot(1.0, dv); return ue, v, 1.0 / n, dv / n


def _solve():
    """K and the end u so the outer face reaches u = LENGTH and the lowest point of the end is TIP from the door (the printed numbers)"""
    def end_for(K):
        lo, hi = US + 0.5, 6.5
        for _ in range(60):                                  # outer-face max u = Cu + H*Nu, with N = (-tv, tu)
            mid = (lo + hi) / 2; u, v, tu, tv = _sweep(K, mid)
            if u + H_PLATE * (-tv) < LENGTH: lo = mid
            else: hi = mid
        return _sweep(K, (lo + hi) / 2)
    lo, hi = 0.05, 0.6
    for _ in range(60):
        K = (lo + hi) / 2; u, v, tu, tv = end_for(K)
        if v - H_PLATE * tu < TIP: hi = K                    # lowest point of the end face = v - H*Nv, Nv = tu
        else: lo = K
    K = (lo + hi) / 2; return K, end_for(K)[0]


K_SWEEP, U_END = _solve()

# front outline from the person's straight-on picture: (u from the hub end, y center about the hub axis, half height), inches
ELEV = [(0.60, -0.0447, 0.5971), (0.80, -0.0487, 0.6174), (1.00, -0.0447, 0.6377), (1.25, -0.0447, 0.6540), (1.50, -0.0447, 0.6621), (1.75, -0.0487, 0.6581),
        (2.00, -0.0467, 0.6640), (2.25, -0.0284, 0.6702), (2.50, -0.0366, 0.6621), (2.75, -0.0325, 0.6581), (3.00, -0.0325, 0.6499), (3.25, -0.0325, 0.6337),
        (3.50, -0.0325, 0.6174), (3.75, -0.0284, 0.5971), (4.00, -0.0244, 0.5768), (4.25, -0.0284, 0.5403), (4.50, -0.0203, 0.4996), (4.75, -0.0162, 0.4549),
        (5.00, -0.0162, 0.3981), (5.25, -0.0162, 0.3250), (5.40, -0.0041, 0.2965), (5.50, -0.0122, 0.2478)]

SPEC = dict(
    source=CAT + " p.11: P lever 5-1/2 long x 2-1/2 projection, tip 5/16 from the door (plan drawing: flat plate, then swept toward the door); LN rose 2 dia x 5/16 (p.11); "
           "front heights from the person's straight-on picture of the P lever (12/20/2026), scaled so the lever is the catalog's 5.5 in long",
    estimates=[
        "no document gives it: plate heights (front outline) read off the person's straight-on picture at 123.1 px/in (tip to hub end = the catalog 5.5 in), about 1.3 in tall along the straight part, 0.5 at the tip; accurate to about 0.04 in; the dark edge line over the rose is read directly (the u 2.0 station sits on the rose edge and is interpolated)",
        "no document gives it: the hub end is a half ellipse 0.60 long x 0.60 high; the picture's rose center sits about 0.09 in farther from the hub end than the drawing's 0.54 puts the shank axis, so the rose is concentric with the shank",
        "no document gives it: the sweep (start u 2.25, exponent 2.05) is a fit of the traced catalog plan drawing, whose vertical scale is stretched (only the printed 5-1/2, 2-1/2 and 5/16 are exact); its constant K is solved from the printed length and tip; fit residual about 0.03 in",
        "no document gives it: plate thickness 0.36 in (p.11 draws 0.37 but the drawing is stretched; the L plate is 0.363), constant along the sweep (the traced drawing shows about 0.34 to 0.36 all along)",
        "no document gives it: the plate's cross-section is a rounded flat section (superellipse exponent 4); the end face is flat",
        "no document gives it: the round shank is the 1.08 in stem read off the drawing, back edge flush with the plate hub end, from the rose face into the plate, joined with a 0.04 in edge rounding",
        "no document gives it: LN rose edge rounding 0.06 in and the 5/8 in center bore (hidden under the lever)",
        "the person's picture shows a rose about 3.05 in across (cropped at the right; measured top to bottom); the catalog prints LN rose 2 in (p.11). The catalog 2 in is used (person 12/19: the catalog is correct); job option rose_dia=3.05 draws the picture's size",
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
    """(u, v, tu, tv) from the hub end: half-ellipse hub end, flat plate, then the sweep toward the door (power curve) to the solved end"""
    pts = []
    for t in np.linspace(0, math.pi / 2, 50, endpoint=False): pts.append((HUB_A * (1 - math.cos(t)), VC, 1.0, 0.0))
    for u in np.linspace(HUB_A, US, 100, endpoint=False): pts.append((u, VC, 1.0, 0.0))
    for u in np.linspace(US, U_END, 260): pts.append(_sweep(K_SWEEP, u))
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
    UF = Cs[:, 0] + H_PLATE * N[:, 0]                      # outer-face u seen from the front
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
    tag(bar, "Lever (P)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=LENGTH, proj=PROJ, tip=TIP, source=SPEC["source"], estimates=list(SPEC["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "P")
    man["family"] = "lever_sargent_lnp_v02"
    where = CAT + " p.11 (P lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": LENGTH, "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": PROJ, "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": TIP, "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
