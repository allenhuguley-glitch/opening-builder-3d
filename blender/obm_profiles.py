"""Profile shapes for part definitions: each function returns loft rings (lists of (x, y, z) points, inches)
for the builder's loft operation (use "metres": true so the numbers match the skill scripts exactly).

Ported unchanged in their arithmetic from the exit-device-creator skill (families/exit_lib.py), so a
definition can say "a crowned chassis cover this high with this depth table" instead of a script doing it.
Frame as the skill: x along the door, y = depth (device side is -y), z = height."""
import math
from mathutils import Vector


def interp(q, table):
    if q <= table[0][0]:
        return table[0][1]
    for (a, va), (b, vb) in zip(table, table[1:]):
        if q <= b:
            return va + (vb - va) * (q - a) / (b - a)
    return table[-1][1]


def smooth_interp(q, table):
    """monotone cubic through the table (a traced profile without banding)"""
    xs, ys = [t[0] for t in table], [t[1] for t in table]
    if q <= xs[0]:
        return ys[0]
    if q >= xs[-1]:
        return ys[-1]
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(len(xs) - 1)]
    m = [d[0]] + [0.0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]
    i = next(k for k in range(len(xs) - 1) if q <= xs[k + 1])
    h = xs[i + 1] - xs[i]
    t = (q - xs[i]) / h
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i]
            + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1])


def xd_rings(poly, z0, z1, side=-1):
    """a polygon in (x, depth) extruded from z0 to z1; side -1 = device side (-y), +1 = trim side"""
    return [[(x, side * d, z) for x, d in poly] for z in (z0, z1)]


def cyl_rings(c, axis, r, length, segs=64, chamfer=0.0):
    """a cylinder starting at c running along axis, optional chamfer at the far end"""
    a = Vector(axis).normalized()
    u = a.orthogonal().normalized()
    w = a.cross(u)
    prof = [(0, r), (length - chamfer, r), (length, r - chamfer)] if chamfer else [(0, r), (length, r)]
    return [[tuple(Vector(c) + a * h + (u * math.cos(t) + w * math.sin(t)) * rr)
             for t in [2 * math.pi * i / segs for i in range(segs)]] for h, rr in prof]


def _crown_pts(x0, x1, d, r, crown, n_mid=20):
    w = x1 - x0
    pts = [(x0, 0.0), (x0, (d - r) * 0.5)]
    for k in range(9):
        a = math.radians(180 - 90 * k / 8)
        pts.append((x0 + r + r * math.cos(a), d - crown - r + r * math.sin(a)))
    for k in range(1, n_mid):
        t = k / n_mid
        pts.append((x0 + r + (w - 2 * r) * t, d - crown + crown * (1 - (2 * t - 1) ** 2)))
    for k in range(9):
        a = math.radians(90 - 90 * k / 8)
        pts.append((x1 - r + r * math.cos(a), d - crown - r + r * math.sin(a)))
    pts += [(x1, (d - r) * 0.5), (x1, 0.0)]
    return pts


def crowned_rings(z0, z1, depth, width, side, rc, crown, y_back=0.0, n_end=18, bow=0.0):
    """vertical cover, sections in (x, depth) lofted along z; depth / width: tables of distance from the
    nearest end -> value (width may be a number); bow drops the corners of the ends."""
    H = z1 - z0
    d_end = [H / 2 * (i / n_end) ** 2.2 for i in range(n_end + 1)]
    zs = [z0 + d for d in d_end] + [z1 - d for d in d_end[::-1]][1:]
    wmax = width if isinstance(width, (int, float)) else max(v for _, v in width)
    rings = []
    for z in zs:
        e = min(z - z0, z1 - z)
        w = width if isinstance(width, (int, float)) else interp(e, width)
        d = interp(e, depth)
        r = min(rc, 0.45 * d, 0.45 * w)
        pts = [(-w / 2, 0.0), (-w / 2, (d - r) * 0.5)]
        for k in range(9):
            a = math.radians(180 - 90 * k / 8)
            pts.append((-w / 2 + r + r * math.cos(a), d - crown - r + r * math.sin(a)))
        for k in range(1, 20):
            x = -w / 2 + r + (w - 2 * r) * k / 20
            pts.append((x, d - crown + crown * (1 - (2 * x / (w - 2 * r)) ** 2)))
        for k in range(9):
            a = math.radians(90 - 90 * k / 8)
            pts.append((w / 2 - r + r * math.cos(a), d - crown - r + r * math.sin(a)))
        pts += [(w / 2, (d - r) * 0.5), (w / 2, 0.0)]
        k_end = max(0.0, 1 - e / 1.0)
        sgn = -1 if z > (z0 + z1) / 2 else 1
        rings.append([(x, y_back + side * dd, z + sgn * bow * k_end * (2 * x / wmax) ** 2) for x, dd in pts])
    return rings


def narrow_rings(H, bar, stem, stem_h, depth):
    """T-shaped narrow stile cover: full-height bar on the lock side, stem toward the rail, filleted."""
    R = 0.55
    h2 = stem_h / 2
    xr, xb = bar / 2, -bar / 2
    zs = {-H / 2, H / 2, -h2 - R, h2 + R}
    for i in range(19):
        d = H / 2 * (i / 18) ** 2.2
        zs |= {-H / 2 + d, H / 2 - d}
    for i in range(13):
        a = math.radians(90 * i / 12)
        zs |= {h2 + R - R * math.sin(a), -(h2 + R - R * math.sin(a))}
    zs |= {h2, h2 + 0.002, -h2, -h2 - 0.002, 0.0}
    rings = []
    for z in sorted(zs):
        az = abs(z)
        e = H / 2 - az
        if az <= h2 + 0.001:
            ext = stem
        elif az < h2 + R:
            ext = R - math.sqrt(max(0.0, R * R - (h2 + R - az) ** 2))
        else:
            ext = 0.0
        inset = interp(e, [(0, 0.16), (0.04, 0.08), (0.14, 0.0)])
        x0, x1 = xb - ext + inset, xr - inset
        d = interp(e, depth)
        w = x1 - x0
        r = min(0.2, 0.45 * d, 0.45 * w)
        rings.append([(x, -dd, z) for x, dd in _crown_pts(x0, x1, d, r, 0.04)])
    return rings


def section(x0, x1, d, z, r=0.18, crown=0.035):
    """cross-section of a surface-mounted housing: flat back on the door, rounded front corners"""
    w = x1 - x0
    r = min(r, 0.45 * d, 0.45 * w)
    return [(x, -dd, z) for x, dd in _crown_pts(x0, x1, d, r, crown, 16)]


CASE_D = [(0, 0.12), (0.03, 0.62), (0.12, 1.02), (0.38, 1.28), (1.0, 1.45), (1.5, 1.53), (2.4, 1.62)]


def rod_case_rings(z_flat, height, toward):
    """surface rod latch case; z_flat = latch end, toward = +1 if the latch points up. Domed end toward the chassis."""
    z_dome = z_flat - toward * height
    es = {height}
    for i in range(61):
        es.add(height * (i / 60) ** 2.2)
    es |= {0.03, 0.12, 0.38, 1.0, 1.5, 2.4}
    rings = []
    for e in sorted(es):
        inset = interp(e, [(0, 0.24), (0.04, 0.13), (0.10, 0.06), (0.24, 0.0)])
        end = interp(height - e, [(0, 0.03), (0.05, 0.0)])
        hw = 1.0625 - inset - end
        rings.append(section(-hw, hw, smooth_interp(e, CASE_D) - end, z_dome + toward * e, r=0.2))
    return rings


def rod_guide_rings(z, H=1.125, W=1.625, D=0.62):
    rings = []
    for i in range(17):
        u = i / 16
        t = H * (u * u * (3 - 2 * u))
        e = min(t, H - t)
        inset = interp(e, [(0, 0.14), (0.04, 0.07), (0.14, 0.0)])
        rings.append(section(-W / 2 + inset, W / 2 - inset, D - inset * 0.4, z - H / 2 + t, r=0.16, crown=0.02))
    return rings


def rounded_pad_rings(x0, x1, hh, corner, d0, d1, er):
    """slab raised off a face: rounded corners in elevation, rounded front edge (radius er)"""
    def outline(inset, d):
        r = corner - inset
        pts = []
        for cx, cz, a0 in ((x1 - corner, hh - corner, 0), (x0 + corner, hh - corner, 90),
                           (x0 + corner, -hh + corner, 180), (x1 - corner, -hh + corner, 270)):
            for k in range(9):
                a = math.radians(a0 + 90 * k / 8)
                pts.append((cx + r * math.cos(a), -d, cz + r * math.sin(a)))
        return pts
    rings = [outline(0.0, d0)]
    for k in range(9):
        a = math.radians(90 * k / 8)
        rings.append(outline(er * (1 - math.cos(a)), d1 - er + er * math.sin(a)))
    return rings


ESC_END = [(0, 0.035), (0.014, 0.15), (0.05, 0.255), (0.085, 0.345), (0.12, 0.43), (0.155, 0.51),
           (0.19, 0.58), (0.225, 0.645), (0.26, 0.70), (0.295, 0.732), (0.33, 0.75)]
ESC_FRONT = [(0.33, 0.75), (0.93, 0.78), (1.64, 0.815), (2.35, 0.85), (3.5, 0.878), (4.7, 0.885)]


def _esc_stations(H):
    BOT = 0.38 / 0.33
    st = [(u, d, u == 0.33) for u, d in ESC_END]
    n = 60
    for i in range(1, n):
        u = 0.33 + (H - 0.33 - 0.38) * i / n
        st.append((u, interp(min(u, H - u), ESC_FRONT), False))
    for u, d in ESC_END[::-1]:
        st.append((H - u * BOT, d, u == 0.33))
    return st


def escutcheon_rings(z_top, height, width):
    """P700 plate (PE80 catalog p74): curved end faces meeting the front at a sharp corner, arched ends,
    gently bellied front. Trim side (+y)."""
    H = height
    rings = []
    for u, d, _ in _esc_stations(H):
        e = min(u, H - u)
        w = interp(e, [(0, width - 0.15), (0.04, width - 0.06), (0.12, width)])
        r = min(0.12, 0.45 * d, 0.45 * w)
        crown = 0.07 * min(1.0, d / 0.75)
        pts = [(-w / 2, 0.0), (-w / 2, (d - r) * 0.5)]
        for k in range(9):
            a = math.radians(180 - 90 * k / 8)
            pts.append((-w / 2 + r + r * math.cos(a), d - crown - r + r * math.sin(a)))
        for k in range(1, 20):
            x = -w / 2 + r + (w - 2 * r) * k / 20
            pts.append((x, d - crown + crown * (1 - (2 * x / (w - 2 * r)) ** 2)))
        for k in range(9):
            a = math.radians(90 - 90 * k / 8)
            pts.append((w / 2 - r + r * math.cos(a), d - crown - r + r * math.sin(a)))
        pts += [(w / 2, (d - r) * 0.5), (w / 2, 0.0)]
        k_bow = 1.0 if e <= 0.5 else max(0.0, 1 - (e - 0.5) / 1.1)
        sgn = -1 if u < H / 2 else 1
        rings.append([(x, dd, z_top - u + sgn * 0.135 * k_bow * (2 * x / width) ** 2) for x, dd in pts])
    return rings


def escutcheon_corners(height):
    """indices of the rings where the end face meets the front (drawn as sharp edges)"""
    return [i for i, (_, _, c) in enumerate(_esc_stations(height)) if c]


FUNCS = {"interp": interp, "smooth_interp": smooth_interp, "xd_rings": xd_rings, "cyl_rings": cyl_rings,
         "crowned_rings": crowned_rings, "narrow_rings": narrow_rings, "section": section,
         "rod_case_rings": rod_case_rings, "rod_guide_rings": rod_guide_rings, "rounded_pad_rings": rounded_pad_rings,
         "escutcheon_rings": escutcheon_rings, "escutcheon_corners": escutcheon_corners}
