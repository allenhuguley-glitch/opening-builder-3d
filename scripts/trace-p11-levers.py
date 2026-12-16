"""Trace the SARGENT 8200 catalog 90115 p.11 standard lever plan drawings (MDI 1004639) into inch data.

python -I scripts/trace-p11-levers.py <catalog.pdf rendered p.11 at 300 dpi, PNG>
Writes blender/families/data/sargent_std_levers_p11.json (centerline + half-depth for the lever builder) and
src/data/sargent-lever-outlines.json (outline polygon per lever for the Inspector's outline check).

The drawings are not to scale: each is scaled to its own dimension lines: across, the catalog length between the
two extension lines; up, the top line = catalog projection and the tip line = catalog tip distance (so both printed
heights hold; the baseline is not used). Concave (inside) corners get a 0.10" fillet (a cast part has one;
it also keeps the swept section from folding at the inside of the bend). The neck is carried straight down to
v = 0.15 (inside the rose; the drawing stops the shank above the door line).
"""
import sys, json, os, numpy as np
from PIL import Image
from scipy import ndimage
from skimage.morphology import skeletonize
from skimage import measure

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = {'A': (5.0, 2.9375, 1.9375), 'B': (5.0, 2.625, 1.625), 'E': (4.5, 2.5, 2.0), 'F': (4.5, 2.75, 1.9375),
       'J': (5.25, 2.8125, 0.3125), 'L': (5.0, 2.375, 0.3125), 'P': (5.5, 2.5, 0.3125), 'W': (4.5, 2.5, 2.0625)}
CELLS = {'A': (560, 900, 1000, 1120), 'B': (540, 1180, 1000, 1370), 'E': (560, 1420, 1000, 1600), 'F': (560, 1670, 1000, 1850),
         'J': (1620, 920, 1990, 1110), 'L': (1620, 1180, 1990, 1360), 'P': (1620, 1420, 1990, 1600), 'W': (1660, 1670, 1990, 1870)}
G = 0.01   # grid, inches
FILLET = 0.10


def trace(im, k):
    r, g, b = [im[..., i].astype(int) for i in range(3)]
    sil = (abs(r - g) < 12) & (abs(g - b) < 12) & (r > 150) & (r < 220)
    dark = (r < 90) & (g < 90) & (b < 90)
    x0, y0, x1, y1 = CELLS[k]
    lab, n = ndimage.label(sil[y0:y1, x0:x1]); sz = ndimage.sum(sil[y0:y1, x0:x1], lab, range(1, n + 1))
    c = np.zeros_like(sil); c[y0:y1, x0:x1] = lab == (np.argmax(sz) + 1)
    ys, xs = np.nonzero(c); top, left, right, bot = ys.min(), xs.min(), xs.max(), ys.max()
    base = next(y for y in range(bot + 3, bot + 200) if dark[y, left:right].sum() > 0.6 * (right - left))
    # the tip dimension line: the short rule right of the drawing (its value is the catalog tip distance)
    tipl = next(y for y in range(top, base) if dark[y, right + 5:right + 60].sum() > 30)
    L, P, T = CAT[k]; sx = L / (right - left); sy = (P - T) / (tipl - top)   # top line = projection, tip line = tip
    soft = ndimage.gaussian_filter(c.astype(float), 1.0)
    U = np.arange(-0.2, L + 0.2, G); V = np.arange(-0.2, P + 0.2, G)
    uu, vv = np.meshgrid(U, V)
    px = left + uu / sx; py = top + (P - vv) / sy
    m = ndimage.map_coordinates(soft, [py, px], order=1) > 0.5
    # neck straight down to v = 0.15: copy the lowest full neck row
    m[V < 0.15] = False                                         # inside the rose: the neck is rebuilt below
    rows = np.nonzero(m.any(1))[0]; vlow = rows.min()
    neck = m[vlow + 20].copy(); cols = np.nonzero(neck)[0]      # a full neck row, above the drawing's slanted shank end
    first = cols[:np.argmax(np.diff(cols) > 1) + 1] if (np.diff(cols) > 1).any() else cols
    neck[:] = False; neck[first] = True                       # the neck only (not a return leg that also reaches down)
    for i in range(len(V)):
        if 0.15 <= V[i] <= V[vlow + 20]:
            m[i] |= neck
    # fillet concave corners: closing with a disc
    rr = int(round(FILLET / G)); yy, xx = np.ogrid[-rr:rr + 1, -rr:rr + 1]; disc = xx * xx + yy * yy <= rr * rr
    m = ndimage.binary_closing(np.pad(m, rr + 2), disc)[rr + 2:-rr - 2, rr + 2:-rr - 2]
    m[V < 0.15] = False
    return m, U, V, dict(sx=sx, sy=sy, aspect=sy / sx, base_v=P - (base - top) * sy, left=int(left), top=int(top))


def centerline(m, U, V):
    dist = ndimage.distance_transform_edt(m) * G
    sk = skeletonize(m)
    pts = set(zip(*np.nonzero(sk)))
    def nbrs(p):
        return [(p[0] + a, p[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (p[0] + a, p[1] + b) in pts]
    # the neck: centre of the leftmost run of the mask at v = 1.0 (the skeleton forks at the neck's square bottom)
    i1 = int(round((1.0 - V[0]) / G)); row = np.nonzero(m[i1])[0]
    run = row[:np.argmax(np.diff(row) > 1) + 1] if (np.diff(row) > 1).any() else row
    hub = U[0] + (run[0] + run[-1]) / 2 * G; jh = int(round((hub - U[0]) / G))
    start = min(pts, key=lambda p: (p[0] - i1) ** 2 + (p[1] - jh) ** 2)
    def bfs(s):
        prev = {s: None}; q = [s]
        for p in q:
            for n in nbrs(p):
                if n not in prev: prev[n] = p; q.append(n)
        return prev, q[-1]
    prev, far = bfs(start)
    path = []; p = far
    while p is not None: path.append(p); p = prev[p]
    path = path[::-1]
    P = np.array([(U[j], V[i]) for i, j in path]); R = np.array([dist[i, j] for i, j in path])
    # straight neck from v = 0.15 up to the skeleton start, on the hub line
    nv = np.arange(0.15, P[0, 1], 0.02); hw = (run[-1] - run[0] + 1) * G / 2
    P = np.r_[np.c_[np.full(len(nv), hub), nv], P]; R = np.r_[np.full(len(nv), hw), R]
    # drop the tail where the skeleton veers to a corner of a square tip: keep while the turn is gentle
    def smooth(a, w):
        k = np.ones(w) / w; pad = np.pad(a, ((w // 2, w // 2),) + ((0, 0),) * (a.ndim - 1), mode='edge')
        return np.stack([np.convolve(pad[:, d], k, 'valid') for d in range(a.shape[1])], 1) if a.ndim > 1 else np.convolve(pad, k, 'valid')
    P = smooth(P, 9); R = smooth(R, 15)
    # resample by arc length, 0.02"
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    t = np.arange(0, seg[-1], 0.02)
    P = np.c_[np.interp(t, seg, P[:, 0]), np.interp(t, seg, P[:, 1])]; R = np.interp(t, seg, R)
    for _ in range(3):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    # trim the last bit that bends toward a tip corner (direction change > 15 deg from the run before it)
    d = np.diff(P, axis=0); ang = np.arctan2(d[:, 1], d[:, 0])
    ref = ang[-40] if len(ang) > 60 else ang[len(ang) // 2]
    cut = len(P)
    for i in range(len(ang) - 1, len(ang) - 40, -1):
        if abs(np.angle(np.exp(1j * (ang[i] - ref)))) > np.radians(15): cut = i
    P, R = P[:cut], R[:cut]
    # tip extension: from the path end, straight on to the outline
    tu, tv = P[-1] - P[-2]; n = np.hypot(tu, tv); tu, tv = tu / n, tv / n
    ext = 0.0
    while True:
        u, v = P[-1][0] + tu * (ext + G), P[-1][1] + tv * (ext + G)
        i, j = int(round((v - V[0]) / G)), int(round((u - U[0]) / G))
        if not (0 <= i < m.shape[0] and 0 <= j < m.shape[1]) or not m[i, j]: break
        ext += G
    return P, R, ext, hub


def pchip(xs, ys, x):
    from scipy.interpolate import PchipInterpolator
    p = PchipInterpolator(xs, ys, extrapolate=False); y = p(x)
    lo, hi = x < xs[0], x > xs[-1]
    d0 = (ys[1] - ys[0]) / (xs[1] - xs[0]); d1 = (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
    y[lo] = ys[0] + d0 * (x[lo] - xs[0]); y[hi] = ys[-1] + d1 * (x[hi] - xs[-1])
    return y


def fit_print(poly, hub, cat):
    """The printed sizes win over the drawing: scale across about the hub to the printed length, then a smooth
    monotone remap up so the drawing's own top = projection and its tip = tip distance (same rule as the builder's
    fit_catalog). Returns the remap so the centreline can take it too, and how far any outline point moved."""
    L, P, T = cat; u, v = poly[:, 0], poly[:, 1]
    k = L / (u.max() - u.min())
    def fu(x): return hub + (x - hub) * k
    uu = fu(u); umax = uu.max(); tip = v[uu > umax - 0.35].min(); proj = v.max()
    X, Y = ([0.0, tip, proj], [0.0, T, P]) if T > 1.0 else ([tip, proj], [T, P])
    def fv(y): return pchip(np.array(X), np.array(Y), np.asarray(y, float))
    out = np.stack([uu, fv(v)], 1)
    return out, fu, fv, float(np.hypot(*(out - poly).T).max())


def main(png):
    im = np.array(Image.open(png).convert('RGB'))
    fam, outl = {}, {}
    for k in CAT:
        m, U, V, sc = trace(im, k)
        P, R, ext, hub = centerline(m, U, V)
        hub = float(hub)
        # sub-pixel outline: the 0.5 level of the lightly blurred mask (a raw pixel contour steps along shallow edges)
        cs = measure.find_contours(ndimage.gaussian_filter(m.astype(float), 1.5), 0.5); cnt = max(cs, key=len)
        poly = [(round(float(U[0] + x * G), 4), round(float(V[0] + y * G), 4)) for y, x in cnt[::2]]
        drawing = np.array(poly); fitted, fu, fv, moved = fit_print(drawing, hub, CAT[k])
        poly = [(round(float(a), 4), round(float(b), 4)) for a, b in fitted]
        P = np.stack([fu(P[:, 0]), fv(P[:, 1])], 1); ext = ext * (fu(1.0) - fu(0.0))
        fam[k] = dict(hub_u=round(hub, 4), tip_ext=round(ext, 3), outline=poly, path=[(round(float(u), 4), round(float(v), 4), round(float(r), 4)) for (u, v), r in zip(P, R)],
                      scale=sc, catalog=dict(length=CAT[k][0], proj=CAT[k][1], tip=CAT[k][2]))
        outl[k] = dict(hub_u=round(hub, 4), outline=poly, catalog=dict(length=CAT[k][0], proj=CAT[k][1], tip=CAT[k][2]),
                       drawing=[(round(float(a), 4), round(float(b), 4)) for a, b in drawing],
                       print_over_drawing=round(moved, 3))
        print(k, 'printed sizes moved the drawing outline up to %.3f in' % moved)
        print(k, 'hub u %.3f, path %d pts, tip ext %.3f, depth at bend-out %.3f, tip %.3f' % (hub, len(P), ext, 2 * R[len(R) // 2], 2 * R[-1]))
    src = 'SARGENT 8200 catalog 90115 12/26 (MDI 1004639) p.11 plan drawings, traced by scripts/trace-p11-levers.py'
    os.makedirs(os.path.join(ROOT, 'blender/families/data'), exist_ok=True)
    json.dump(dict(source=src, levers=fam), open(os.path.join(ROOT, 'blender/families/data/sargent_std_levers_p11.json'), 'w'))
    json.dump(dict(source=src, grid=G, fillet=FILLET, levers=outl), open(os.path.join(ROOT, 'src/data/sargent-lever-outlines.json'), 'w'))


if __name__ == '__main__':
    main(sys.argv[1])
