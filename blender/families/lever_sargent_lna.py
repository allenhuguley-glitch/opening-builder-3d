"""Sargent A lever on the LN rose (LNA), from a straight-on front view + the catalog plan (person 12/19/2026).

Same method as lever_sargent_lnl.py (whose helpers it reuses): the lever is plan prism (catalog p.11 A plan drawing) intersected
with elevation prism (the person's straight-on Design Lab front view, shape only), edges rounded, joined to the round shank.
  plan (u, v): SARGENT 7800/8200 catalog 90115 (AADSS1004639 / MDI 1004639) p.11, A lever plan drawing, traced to
               blender/families/data/sargent_std_levers_p11.json by scripts/trace-p11-levers.py. Printed: length 5, projection
               2-15/16, tip 1-15/16 from the door. The drawing's vertical axis is stretched, so v is rescaled linearly so the bar's
               inner face is the printed 1-15/16 and its outer face the printed 2-15/16. The stem (1.0 wide) is kept to the rose face and trimmed by the elevation prism to the hub-end shape; the round shank sits inside it.
  elevation (u, w): read off the person's straight-on front view of the A lever (12/19/2026), scale 167.8 px/in set from the
               lever being the catalog's 5 in long (tip to shank back edge). Every elevation value is "no document gives it".
Door face = plane Y=0, trim projects toward -Y; rose and shank concentric at x=0, z=0; u runs from the shank back edge (0) to the
tip (5); world x = SHANK_R - u, so a RH lever points toward -X.
Job: {"family": "lever_sargent_lna", "lever": "A", "rose": "LN", "hand": "RH", "part_number": "LNA 26D (trim)",
      "finish": "US26D", "name": "Sargent_LNA_Lever_RH_v05"}
"""
import math, bpy
from obm_core import finish_mat, revolve, boolean, bevel, tag, obj_from_bm
from families import lever_trim as LT
from families import lever_sargent_lnl as LNL

CAT = LNL.CAT
SHANK_R = 0.50   # catalog p.11 A plan drawing: stem 1.0 wide

SPECS = {
    "LNA": dict(
        length=5.0, proj=2.9375, tip=1.9375,       # catalog p.11, A lever plan
        shank_r=SHANK_R, bar_inner_v=1.9375,
        rose="LN", rose_dia=2.0,
        path=[
        (0.507, 0.309), (0.507, 0.373), (0.507, 0.438), (0.507, 0.503), (0.507, 0.569), (0.507, 0.636),
        (0.507, 0.704), (0.507, 0.773), (0.507, 0.842), (0.507, 0.912), (0.505, 0.983), (0.502, 1.054),
        (0.502, 1.126), (0.502, 1.199), (0.502, 1.272), (0.502, 1.346), (0.502, 1.42), (0.502, 1.495),
        (0.502, 1.57), (0.503, 1.646), (0.514, 1.722), (0.526, 1.797), (0.541, 1.873), (0.56, 1.949),
        (0.581, 2.024), (0.605, 2.099), (0.635, 2.174), (0.685, 2.236), (0.751, 2.281), (0.825, 2.312),
        (0.902, 2.332), (0.98, 2.347), (1.058, 2.36), (1.137, 2.371), (1.216, 2.383), (1.295, 2.391),
        (1.374, 2.398), (1.453, 2.399), (1.533, 2.397), (1.612, 2.39), (1.691, 2.388), (1.771, 2.388),
        (1.85, 2.388), (1.93, 2.388), (2.01, 2.388), (2.089, 2.388), (2.168, 2.388), (2.248, 2.388),
        (2.328, 2.388), (2.407, 2.388), (2.487, 2.388), (2.566, 2.388), (2.646, 2.388), (2.725, 2.388),
        (2.805, 2.388), (2.884, 2.388), (2.964, 2.388), (3.043, 2.388), (3.123, 2.388), (3.202, 2.388),
        (3.282, 2.388), (3.361, 2.388), (3.441, 2.388), (3.52, 2.388), (3.6, 2.388), (3.679, 2.388),
        (3.759, 2.388), (3.838, 2.388), (3.918, 2.389), (3.997, 2.397), (4.076, 2.407), (4.155, 2.41),
        (4.235, 2.412), (4.314, 2.41), (4.393, 2.416), (4.472, 2.412), (4.551, 2.419)
        ],
        plan=[
        (1.317, 2.934), (1.228, 2.93), (1.138, 2.915), (1.039, 2.915), (0.959, 2.897), (0.87, 2.886),
        (0.78, 2.867), (0.711, 2.838), (0.631, 2.812), (0.562, 2.783), (0.492, 2.75), (0.427, 2.711),
        (0.363, 2.67), (0.303, 2.632), (0.248, 2.581), (0.199, 2.527), (0.154, 2.471), (0.107, 2.409),
        (0.07, 2.346), (0.038, 2.273), (0.013, 2.201), (0.0, 2.11), (0.0, 2.011), (0.0, 1.913),
        (0.0, 1.817), (0.0, 1.721), (0.0, 1.625), (0.0, 1.531), (0.0, 1.437), (0.0, 1.344),
        (0.0, 1.252), (0.0, 1.16), (0.0, 1.07), (0.0, 0.981), (0.0, 0.892), (0.0, 0.805),
        (0.0, 0.719), (0.0, 0.635), (0.0, 0.551), (0.0, 0.468), (0.0, 0.387), (0.001, 0.308),
        (0.075, 0.288), (0.174, 0.288), (0.273, 0.288), (0.373, 0.288), (0.472, 0.288), (0.572, 0.288),
        (0.671, 0.288), (0.77, 0.288), (0.87, 0.288), (0.969, 0.288), (1.014, 0.331), (1.014, 0.412),
        (1.014, 0.493), (1.014, 0.576), (1.014, 0.66), (1.014, 0.745), (1.014, 0.831), (1.014, 0.919),
        (1.014, 1.007), (1.014, 1.097), (1.014, 1.188), (1.014, 1.279), (1.014, 1.372), (1.014, 1.465),
        (1.014, 1.559), (1.014, 1.654), (1.014, 1.749), (1.032, 1.826), (1.074, 1.884), (1.138, 1.918),
        (1.218, 1.937), (1.317, 1.938), (1.417, 1.938), (1.516, 1.938), (1.615, 1.938), (1.715, 1.938),
        (1.814, 1.938), (1.914, 1.938), (2.013, 1.938), (2.112, 1.938), (2.212, 1.938), (2.311, 1.938),
        (2.411, 1.938), (2.51, 1.938), (2.609, 1.938), (2.709, 1.938), (2.808, 1.938), (2.908, 1.938),
        (3.007, 1.938), (3.106, 1.938), (3.206, 1.938), (3.305, 1.938), (3.405, 1.938), (3.504, 1.938),
        (3.603, 1.938), (3.703, 1.938), (3.802, 1.938), (3.902, 1.938), (4.001, 1.938), (4.1, 1.938),
        (4.2, 1.938), (4.299, 1.938), (4.389, 1.946), (4.478, 1.957), (4.563, 1.972), (4.637, 1.993),
        (4.717, 2.019), (4.776, 2.053), (4.84, 2.09), (4.89, 2.14), (4.928, 2.201), (4.965, 2.27),
        (4.995, 2.343), (5.0, 2.441), (4.984, 2.527), (4.958, 2.613), (4.915, 2.674), (4.87, 2.733),
        (4.806, 2.776), (4.747, 2.818), (4.677, 2.851), (4.602, 2.877), (4.518, 2.893), (4.438, 2.911),
        (4.339, 2.915), (4.24, 2.915), (4.16, 2.897), (4.061, 2.893), (3.961, 2.893), (3.862, 2.893),
        (3.763, 2.893), (3.663, 2.893), (3.574, 2.878), (3.484, 2.871), (3.385, 2.871), (3.285, 2.871),
        (3.186, 2.871), (3.087, 2.871), (2.987, 2.871), (2.888, 2.871), (2.788, 2.871), (2.689, 2.871),
        (2.59, 2.871), (2.49, 2.871), (2.391, 2.871), (2.291, 2.871), (2.192, 2.871), (2.092, 2.871),
        (2.013, 2.889), (1.914, 2.893), (1.814, 2.893), (1.715, 2.893), (1.615, 2.893), (1.531, 2.91),
        (1.436, 2.915), (1.347, 2.925)
        ],
        # elevation (u, w) inches about the hub axis (w = 0 is the rose center): person's straight-on front view
        top=[(0.5, 0.416), (0.75, 0.422), (1.0, 0.45), (1.25, 0.479), (1.5, 0.505), (1.75, 0.523), (2.0, 0.533), (2.25, 0.541), (2.5, 0.546), (2.75, 0.545), (3.0, 0.535), (3.25, 0.513), (3.5, 0.478), (3.75, 0.435), (4.0, 0.383), (4.25, 0.325), (4.5, 0.258), (4.75, 0.179), (4.9, 0.139)],
        bot=[(0.5, -0.404), (0.75, -0.321), (1.0, -0.231), (1.25, -0.145), (1.5, -0.072), (1.75, -0.013), (2.0, 0.057), (2.25, 0.091), (2.5, 0.106), (2.75, 0.11), (3.0, 0.109), (3.25, 0.105), (3.5, 0.099), (3.75, 0.085), (4.0, 0.055), (4.25, 0.021), (4.5, -0.012), (4.75, -0.046), (4.9, -0.054)],
        hub_end_a=0.50, thin=0.88, lift=0.03, neck_r=0.42, edge_r=0.09,
        source=CAT + " p.11: A lever 5 long x 2-15/16 projection, tip 1-15/16 from the door (plan drawing traced); LN rose 2 dia x 5/16 (p.11); "
               "bar heights from the person's straight-on front view (shape only)",
        estimates=[
            "no document gives it: the person asked 12/19 for a slightly thinner lever: the bar height is 12% less than the picture's (thin=0.88, about its center line, fading to the full size at the hub), and the tip end is rounded (half ellipse 0.1 in long). The values below are the picture's before thinning: bar height (elevation top and bottom edges) read off the person's straight-on front view (shape only) at 167.8 px/in, which makes the lever the catalog's 5 in long; accurate to about 0.03 in. The bar rises above the hub axis and returns down at the tip, as the picture shows",
            "no document gives it: the hub end of the bar is a half ellipse (0.50 across, the catalog stem half width, which makes the lever the catalog's 5 in long; the picture shows 0.45, so it overshoots the picture's hub end by about 0.05 in; x 0.43 high, read from the picture) centered on the rose/shank axis; the neck behind it (r 0.42) is hidden",
            "no document gives it: the plan's vertical scale is stretched; v is rescaled so the bar's inner face is the printed 1-15/16 and its outer face the printed 2-15/16. The bar's plan thickness (about 1.0 in) and the tip shape between them come from the traced drawing, not from a printed number",
            "no document gives it: edge rounding 0.09 in on the bar (10 segments; the person's angled Design Lab picture shows fully rounded, tube-like edges, which the angled picture confirms but does not measure) and 0.03 in where the shank joins",
            "no document gives it: LN rose edge rounding 0.06 in and the 5/8 in center bore (hidden under the lever)",
            "no document gives it: the person's picture (Design Lab, standard L rose) shows the rose about 2.55 in across against the 5 in lever; the catalog prints LN rose 2 in (p.11) and standard L rose 3-1/2 (p.11). The catalog 2 in LN rose is used (person 12/19: the catalog is correct); job option rose_dia=2.55 draws the picture's size"],
    ),
}


def _spline(tab):
    """natural cubic spline (C2: smooth in reflections) through a (u, w) table; returns f(u)"""
    import numpy as np
    x = np.array([a for a, _ in tab], float); y = np.array([b for _, b in tab], float); n = len(x)
    h = np.diff(x); A = np.zeros((n, n)); r = np.zeros(n); A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1] = h[i - 1]; A[i, i] = 2 * (h[i - 1] + h[i]); A[i, i + 1] = h[i]
        r[i] = 3 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    c = np.linalg.solve(A, r); b = (y[1:] - y[:-1]) / h - h * (2 * c[:-1] + c[1:]) / 3; d = (c[1:] - c[:-1]) / (3 * h)
    def f(u):
        u = min(max(u, x[0]), x[-1]); k = min(max(int(np.searchsorted(x, u) - 1), 0), n - 2); t = u - x[k]
        return float(y[k] + b[k] * t + c[k] * t * t + d[k] * t ** 3)
    return f


def elevation_outline(S):
    """closed (x, z) front outline: top and bottom edges as C2 splines (bar thinned about its center line by S["thin"] away from
    the hub), half-ellipse hub end on the shank axis, rounded (half-ellipse) tip end"""
    r0, a_ = S["shank_r"], S["hub_end_a"]; ft0, fb0 = _spline(S["top"]), _spline(S["bot"]); k = S.get("thin", 1.0)
    def mid(u): return (ft0(u) + fb0(u)) / 2
    def wt(u):   # 0 at the hub, 1 from 1.5 in on: the hub end and neck keep the picture's size
        t = min(max((u - r0) / 1.0, 0.0), 1.0); return t * t * (3 - 2 * t)
    ft = lambda u: mid(u) + (ft0(u) - mid(u)) * (1 - (1 - k) * wt(u))
    fb = lambda u: mid(u) + (fb0(u) - mid(u)) * (1 - (1 - k) * wt(u))
    zc = (ft(r0) + fb(r0)) / 2; b_ = (ft(r0) - fb(r0)) / 2
    ue = S["top"][-1][0]; cap = S["length"] - ue
    us = [r0 + (ue - r0) * i / 160 for i in range(161)]
    pts = [(r0 - u, ft(u)) for u in us]
    h = (ft(ue) - fb(ue)) / 2; zm = (ft(ue) + fb(ue)) / 2
    for j in range(1, 16):                                        # rounded tip, top to bottom around the tip
        a = math.pi * j / 16
        pts.append((r0 - ue - cap * math.sin(a), zm + h * math.cos(a)))
    pts += [(r0 - u, fb(u)) for u in us[::-1]]
    for kk in range(1, 32):
        a = math.pi * kk / 32
        pts.append((a_ * math.sin(a), zc - b_ * math.cos(a)))
    return pts


def _smooth_plan(pts, step=0.02, sigma=0.30, passes=2):
    """The traced plan is a pixel polyline with small steps. Resample the closed outline evenly, then smooth it (Gaussian over
    arc length) so the lever surface has no facets or bands. The printed extremes (outer face 2-15/16, inner face 1-15/16,
    length 5) are restored after smoothing by a linear rescale of the smoothed extent."""
    import numpy as np
    P = np.array(pts, float); n = len(P)
    seg = np.hypot(*(np.roll(P, -1, 0) - P).T); L = seg.sum(); cum = np.concatenate([[0], np.cumsum(seg)])
    m = int(L / step); t = np.linspace(0, L, m, endpoint=False)
    Q = np.stack([np.interp(t, cum, np.append(P[:, k], P[0, k])) for k in (0, 1)], 1)
    k = int(3 * sigma / step); w = np.exp(-0.5 * (np.arange(-k, k + 1) * step / sigma) ** 2); w /= w.sum()
    for _ in range(passes):
        Q = np.stack([np.convolve(np.concatenate([Q[-k:, c], Q[:, c], Q[:k, c]]), w, 'valid') for c in (0, 1)], 1)
    for c, lo, hi in ((0, P[:, 0].min(), P[:, 0].max()), (1, None, P[:, 1].max())):
        if lo is None:
            Q[:, c] = Q[:, c] * (hi / Q[:, c].max()) if False else Q[:, c] + (hi - Q[:, c].max()) * (Q[:, c] - Q[:, c].min()) / (Q[:, c].max() - Q[:, c].min())
        else:
            Q[:, c] = lo + (Q[:, c] - Q[:, c].min()) * (hi - lo) / (Q[:, c].max() - Q[:, c].min())
    return [(float(a), float(b)) for a, b in Q]


def _sweep_bar(S, m):
    """The lever as one swept tube with an elliptical cross-section (fully rounded edges, no flat faces):
    centerline = the catalog plan drawing's own centerline (traced, smoothed); plan half-width a = the distance from the centerline to
    the (smoothed, rescaled) plan outline, so the tube touches the printed outer and inner faces; half-height b and center height from the
    straight-on picture's top and bottom edges at the same u (thinned by S["thin"]). Ends in a half-ellipsoid tip cap."""
    import numpy as np, bmesh
    r0 = S["shank_r"]; ft0, fb0 = _spline(S["top"]), _spline(S["bot"]); k = S.get("thin", 1.0)
    def wt(u):
        t = min(max((u - r0) / 1.0, 0.0), 1.0); return t * t * (3 - 2 * t)
    def hz(u):
        u = max(u, r0); t0, b0 = ft0(u), fb0(u); c = (t0 + b0) / 2; h = (t0 - b0) / 2 * (1 - (1 - k) * wt(u)); return c, h
    # centerline: resample evenly, smooth (Gaussian over arc length), keep the ends
    P = np.array(S["path"], float); seg = np.hypot(*np.diff(P, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    n = 400; t = np.linspace(0, cum[-1], n); C = np.stack([np.interp(t, cum, P[:, c]) for c in (0, 1)], 1)
    sg = 0.12 / (cum[-1] / n); kk = int(3 * sg); w = np.exp(-0.5 * (np.arange(-kk, kk + 1) / sg) ** 2); w /= w.sum()
    Cs = np.stack([np.convolve(np.concatenate([np.repeat(C[:1, c], kk) * 0 + C[0, c] - (C[kk:0:-1, c] - C[0, c]), C[:, c], C[-1, c] + (C[-1, c] - C[-2:-kk - 2:-1, c])]), w, 'valid') for c in (0, 1)], 1)
    # plan half-width: distance to the plan outline
    O = np.array(_smooth_plan(S["plan"]), float); osg = np.hypot(*(np.roll(O, -1, 0) - O).T)
    dense = np.concatenate([O[i] + (O[(i + 1) % len(O)] - O[i]) * np.linspace(0, 1, max(2, int(osg[i] / 0.01)))[:, None] for i in range(len(O))])
    a = np.array([np.min(np.hypot(*(dense - c).T)) for c in Cs])
    a = np.convolve(np.pad(a, (kk, kk), mode='edge'), w, 'valid')
    # tangent and in-plan normal
    T = np.gradient(Cs, axis=0); T /= np.hypot(T[:, 0], T[:, 1])[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1)
    # inside a bend the tube must be narrower than the bend's radius of curvature or the rings cross (a pinch): clamp
    ds = np.hypot(*np.diff(Cs, axis=0).T).mean(); dT = np.gradient(T, axis=0) / ds; kap = np.hypot(dT[:, 0], dT[:, 1])
    a = np.minimum(a, 0.8 / np.maximum(kap, 1e-6)); a = np.convolve(np.pad(a, (kk, kk), mode='edge'), w, 'valid')
    # the smoothed centerline rides slightly low: lift it so the outer face reaches the printed projection
    Cs[:, 1] += S.get("lift", 0.0) * np.clip((Cs[:, 0] - 0.8) / 0.6, 0, 1)
    # end cap: extend along the end tangent so the tip reaches the printed length; start: flat end hidden inside the rose
    ue = Cs[-1, 0] + a[-1] * 0.0; ext = S["length"] - (Cs[-1, 0] + 0.0)
    M = 48; th = np.linspace(0, 2 * np.pi, M, endpoint=False)
    rings = []
    def ring(c, tn, nn, aa, bb, zc, kscale=1.0):
        pts = []
        for q in th:
            pu = c[0] + nn[0] * aa * math.cos(q) * kscale; pv = c[1] + nn[1] * aa * math.cos(q) * kscale
            pts.append((r0 - pu, -pv, zc + bb * math.sin(q) * kscale))
        return pts
    for i in range(n):
        zc, h = hz(Cs[i, 0]); rings.append(ring(Cs[i], T[i], N[i], a[i], h, zc))
    # tip: the centerline runs on along its end tangent to the printed length; the plan end is a circle (half-width a falls as a
    # quarter circle) and the height follows the picture's table, closing blunt like the picture's rounded tip
    ue = Cs[-1, 0]; L = (S["length"] - ue) / max(T[-1, 0], 0.5); nc = 24; ae = a[-1]
    for j in range(1, nc):
        f = j / nc; c = Cs[-1] + T[-1] * L * f; zc, h = hz(c[0]); aa = ae * math.sqrt(1 - f * f) if False else ae * (1 - f ** 2.2) ** (1 / 2.2)
        rings.append(ring(c, T[-1], N[-1], aa, h * (1 - f ** 6) ** 0.5, zc))
    c = Cs[-1] + T[-1] * L; zc, h = hz(c[0])
    apex = (r0 - c[0], -c[1], zc)
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in rg] for rg in rings]; ap = bm.verts.new(apex)
    for i in range(len(V) - 1):
        for j in range(M):
            bm.faces.new((V[i][j], V[i][(j + 1) % M], V[i + 1][(j + 1) % M], V[i + 1][j]))
    for j in range(M):
        bm.faces.new((V[-1][j], V[-1][(j + 1) % M], ap))
    bm.faces.new(V[0][::-1])
    bar = obj_from_bm("Lever", bm, m)
    return bar


def build(job):
    S = SPECS[job.get("spec", "LNA")]; R = dict(LT.ROSES[S["rose"]]); R["dia"] = float(job.get("rose_dia", S["rose_dia"]))
    pn = job.get("part_number", ""); hand = job.get("hand", "RH")
    m = finish_mat(job.get("finish", "US26D"))
    sr = S["shank_r"]; nr = S["neck_r"]
    rose = revolve([(0.3125, 0), (R["dia"] / 2, 0), (R["dia"] / 2, -R["thick"]), (0.3125, -R["thick"])], "Rose", m, 128, 'Y')
    bevel(rose, 0.06, 6, 40)
    tag(rose, "Rose", "1", (0, -1.2, 0), "", pn)
    bar = _sweep_bar(S, m)
    bar.data.materials.clear(); bar.data.materials.append(m)
    for p in bar.data.polygons:
        p.material_index = 0; p.use_smooth = True
    tag(bar, "Lever (A)", "2", (0, -2.5, 0), "lever", pn)
    LL = dict(length=S["length"], proj=S["proj"], tip=S["tip"], source=S["source"], estimates=list(S["estimates"]))
    man = LT._finish(job, LL, R, rose, bar, pn, hand, "A")
    man["family"] = "lever_sargent_lna"
    where = CAT + " p.11 (A lever plan: length, projection, tip from the door face)"
    man["values"] = [
        {"key": "length", "label": "Lever length", "unit": "in", "required": True, "value": S["length"], "from": "document", "where": where},
        {"key": "proj", "label": "Projection from door", "unit": "in", "required": True, "value": S["proj"], "from": "document", "where": where},
        {"key": "tip", "label": "Tip from door face", "unit": "in", "required": True, "value": S["tip"], "from": "document", "where": where},
        {"key": "rose_dia", "label": "LN rose diameter", "unit": "in", "required": True, "value": R["dia"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
        {"key": "rose_thick", "label": "LN rose thickness", "unit": "in", "required": True, "value": R["thick"], "from": "document", "where": CAT + " p.11 (LN rose 2 x 5/16)"},
    ]
    return man
