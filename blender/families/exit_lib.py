"""SARGENT exit device library (Blender). Inches.
Shared frame (device and trim interchange on it):
  x = along door, +x toward lock edge; x=0 = chassis / trim centreline
  z = height; z=0 = latch bolt centreline (39-5/8" AFF)
  Device: inside door face y=0, projects -Y.  Trim: outside door face y=0, projects +Y.
  Assembly: trim moved +DOOR in Y.
Hand: RHR (hinge toward -x seen from inside).
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

IN = 0.0254
DOOR = 1.75
BACKSET = 2.25                       # chassis centreline to lock edge (SARGENT wide stile rim)
Z_CYL = 3.345 - 1.552                # MEDT44_4 hole 2, above latch CL
Z_LEVER = -(6.690 / 2 - 1.765)       # MEDT44_4 hole 1; agrees with MEDT19 (3-3/8 below cylinder)
CYL_FACE = 1 + 11 / 32                # cylinder face diameter
LEVERS = r"C:\Claude\Lever Models"
# Mortise lock (templates MEDT42 / SARGENT 1238412 and 80 Series 1055934).  z=0 = push bar centreline.
MORT_BACKSET = 2.75
MORT_CYL = 2.125                     # cylinder above push bar CL (PE80 41-3/4 vs 39-5/8; 80: 43-1/8 vs 41)
MORT_LATCH = MORT_CYL - 2.375        # latch bolt 1/4" below push bar CL


def V(x, y, z):
    return Vector((x * IN, y * IN, z * IN))


def interp(q, table):
    if q <= table[0][0]:
        return table[0][1]
    for (a, va), (b, vb) in zip(table, table[1:]):
        if q <= b:
            return va + (vb - va) * (q - a) / (b - a)
    return table[-1][1]


# ---------------------------------------------------------------- materials
def mat(name, col, rough, metal=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    return m


def mats():
    return dict(ss=mat("32D", (0.62, 0.62, 0.60), 0.36),
                pad=mat("32D pad", (0.70, 0.70, 0.68), 0.30),
                bolt=mat("Latch bolt", (0.80, 0.80, 0.80), 0.18),
                dark=mat("Shadow", (0.02, 0.02, 0.02), 0.6, 0.0))


def finish(o, m, bevel=0.0, angle=35):
    me = o.data
    me.materials.clear()
    me.materials.append(m)
    for p in me.polygons:
        p.material_index = 0
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(angle))
    if bevel:
        b = o.modifiers.new("Bevel", 'BEVEL')
        b.width = bevel * IN
        b.segments = 4
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(30)
        b.harden_normals = False
    w = o.modifiers.new("WN", 'WEIGHTED_NORMAL')
    w.keep_sharp = True
    return o


def make(name, bm, coll):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def loft(bm, rings):
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(vs[0][::-1])
    bm.faces.new(vs[-1])


def prism_xd(name, coll, poly, z0, z1, side=-1):
    """polygon in (x, depth) extruded in z; side -1 = inside device, +1 = outside"""
    bm = bmesh.new()
    loft(bm, [[V(x, side * d, z) for x, d in poly] for z in (z0, z1)])
    return make(name, bm, coll)


def cyl(name, coll, c, axis, r, length, segs=64, chamfer=0.0):
    """cylinder starting at c, running along axis (unit vector)"""
    a = Vector(axis).normalized()
    u = a.orthogonal().normalized()
    w = a.cross(u)
    prof = [(0, r), (length - chamfer, r), (length, r - chamfer)] if chamfer else [(0, r), (length, r)]
    bm = bmesh.new()
    loft(bm, [[(Vector(c) + a * h + (u * math.cos(t) + w * math.sin(t)) * rr) * IN
               for t in [2 * math.pi * i / segs for i in range(segs)]] for h, rr in prof])
    return make(name, bm, coll)


def crowned_body(name, coll, z0, z1, depth, width, side, rc, crown, y_back=0.0, n_end=18, bow=0.0):
    """vertical cover: sections in (x, depth) lofted along z.  depth/width are tables of
    distance-from-nearest-end -> value.  bow drops the corners of the ends (arched ends)."""
    H = z1 - z0
    d_end = [H / 2 * (i / n_end) ** 2.2 for i in range(n_end + 1)]
    zs = [z0 + d for d in d_end] + [z1 - d for d in d_end[::-1]][1:]
    bm = bmesh.new()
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
        rings.append([V(x, y_back + side * dd, z + sgn * bow * k_end * (2 * x / width_max(width)) ** 2)
                      for x, dd in pts])
    loft(bm, rings)
    return make(name, bm, coll)


def width_max(width):
    return width if isinstance(width, (int, float)) else max(v for _, v in width)


# ---------------------------------------------------------------- DEVICES: rim (rail x chassis)
# rail size: (door width that needs no cutting, push pad change from F in inches)
# pad change = pivot-to-pivot difference (E 8-1/2, F 11-1/4, J 14, G 20-1/2); the end housing takes the rest
RAILS = {"E": (32, -2.75), "F": (36, 0.0), "J": (42, 2.75), "G": (48, 9.25)}


def rail_pe80(coll, M, x_end, x_chas, wider=0.0, dp=0.0):
    parts = []
    x_cap = x_end + 1.6875                    # end cap 1-11/16 (MEDT44_4)
    x_house = x_end + 11.1 + wider - dp       # raised end housing (catalog p73 side view)
    # rail channel + raised end housing (one extrusion), 1.86 high (MEDT44_4)
    rail = prism_xd("PE80 Rail", coll,
                    [(x_cap + 0.012, 0), (x_cap + 0.012, 2.88), (x_house - 0.55, 2.88), (x_house, 2.10),
                     (x_house, 1.83), (x_chas, 1.83), (x_chas, 0)], -0.93, 0.93)
    parts.append(finish(rail, M['ss'], bevel=0.05))

    # push pad 1-3/8 high, neutral at 2.88 projection
    seam = x_chas - 0.55
    pad = prism_xd("PE80 Push Pad", coll,
                   [(x_house + 0.06, 2.80), (x_house + 0.16, 2.88), (seam, 2.88), (seam, 1.80),
                    (x_house + 0.66, 1.80)], -0.69, 0.69)
    parts.append(finish(pad, M['pad'], bevel=0.07))
    nose = prism_xd("PE80 Pad Nose", coll,
                    [(seam + 0.02, 1.80), (seam + 0.02, 2.88), (x_chas - 0.01, 2.88), (x_chas - 0.01, 1.80)],
                    -0.69, 0.69)
    parts.append(finish(nose, M['pad'], bevel=0.07))
    for s in (-1, 1):                          # shadow gap beside the pad
        g = prism_xd("PE80 Pad Gap %d" % s, coll,
                     [(x_house + 0.6, 1.82), (x_house + 0.6, 1.838), (x_chas - 0.02, 1.838), (x_chas - 0.02, 1.82)],
                     s * 0.69, s * 0.745)
        parts.append(finish(g, M['dark']))

    # flush end cap 1-11/16 x 2-1/8 x 2.88 with sloped nose
    cap_poly = [(x_cap, 0), (x_cap, 2.88), (x_cap - 0.62, 2.88), (x_cap - 0.90, 2.80),
                (x_cap - 1.10, 2.62), (x_end + 0.10, 1.62), (x_end + 0.02, 1.40), (x_end, 1.20), (x_end, 0)]
    parts.append(finish(prism_xd("PE80 End Cap", coll, cap_poly, -1.0625, 1.0625), M['ss'], bevel=0.07))
    for s in (-1, 1):
        c = (x_cap - 0.55, -1.15, s * 1.055)
        parts.append(finish(cyl("PE80 End Cap Screw %d" % s, coll, c, (0, 0, s), 0.11, 0.03, chamfer=0.015), M['bolt']))
        parts.append(finish(cyl("PE80 End Cap Screw Slot %d" % s, coll, (c[0], c[1], s * 1.082), (0, 0, s), 0.045, 0.006, 6), M['dark']))

    return parts


def rounded_pad(name, coll, x0, x1, hh, corner, d0, d1, er):
    """slab raised off a face: rounded corners in elevation, rounded front edge (radius er)"""
    def outline(inset, d):
        r = corner - inset
        pts = []
        for cx, cz, a0 in ((x1 - corner, hh - corner, 0), (x0 + corner, hh - corner, 90),
                           (x0 + corner, -hh + corner, 180), (x1 - corner, -hh + corner, 270)):
            for k in range(9):
                a = math.radians(a0 + 90 * k / 8)
                pts.append(V(cx + r * math.cos(a), -d, cz + r * math.sin(a)))
        return pts
    rings = [outline(0.0, d0)]
    for k in range(9):
        a = math.radians(90 * k / 8)
        rings.append(outline(er * (1 - math.cos(a)), d1 - er + er * math.sin(a)))
    bm = bmesh.new()
    loft(bm, rings)
    return make(name, bm, coll)


def rail_80(coll, M, x_end, x_chas, wider=0.0, dp=0.0):
    """80 Series: flat channel, push pad with black Lexan insert (3" neutral), low end cap.
    Pad, insert and dogging positions are proportioned from the catalog p10 photo."""
    black = mat("Lexan touchpad", (0.012, 0.012, 0.013), 0.38, 0.0)
    x0 = x_end + 0.45
    L = x_chas - x0 - wider                   # F rail length: pad parts are proportioned from it
    p0, p1 = x_chas - 0.685 * L - dp, x_chas - 0.35
    # push pad: both ends sloped 45 deg and parallel (back end leans like the front), face at 2.875; black pad stands 1/8 proud to the 3" projection
    face, low = 2.875, 1.86
    run = face - low
    pad = [(p0 + run, 1.80), (p0 + run, low), (p0, face), (p1 - run, face), (p1, low), (p1, 1.80)]
    short = dp < 0                            # E rail: long black pad with the dogging hex inside it
    if short:
        bx0, bx1 = p0 + 1.45, p1 - 1.35
        hx = bx0 + 1.25
    else:
        bx0, bx1 = x_chas - 0.485 * L - dp, x_chas - 0.074 * L
        hx = x_chas - 0.57 * L - dp
    parts = [finish(prism_xd("80 Rail", coll, [(x0, 0), (x0, 1.83), (x_chas, 1.83), (x_chas, 0)], -1.0625, 1.0625),
                    M['ss'], bevel=0.05),
             finish(prism_xd("80 Push Pad", coll, pad, -0.82, 0.82), M['pad'], bevel=0.05),
             finish(prism_xd("80 Pad Link", coll, [(p1, 1.80), (p1, 2.30), (x_chas - 0.01, 2.30), (x_chas - 0.01, 1.80)],
                             -0.55, 0.55), M['ss'], bevel=0.03),
             finish(rounded_pad("80 Touchpad Insert", coll, bx0, bx1, 0.68, 0.24, face - 0.03, face + 0.125, 0.09), black),
             finish(prism_xd("80 End Cap", coll,
                             [(x_end, 0), (x_end, 1.72), (x_end + 0.14, 1.90), (x0 - 0.012, 1.90), (x0 - 0.012, 0)],
                             -1.10, 1.10), M['ss'], bevel=0.06)]
    top = face + 0.125 if short else face
    if short:
        parts.append(finish(cyl("80 Dogging Ring", coll, (hx, -(top - 0.01), 0), (0, -1, 0), 0.19, 0.022, chamfer=0.008), M['bolt']))
        top += 0.012
    parts.append(finish(cyl("80 Dogging Hex", coll, (hx, -(top - 0.005), 0), (0, -1, 0), 0.12 if short else 0.2, 0.02, 6), M['dark']))
    for s in (-1, 1):
        parts.append(finish(cyl("80 End Cap Screw %d" % s, coll, (x_end + 0.25, -1.0, s * 1.093), (0, 0, s),
                                0.09, 0.03, chamfer=0.015), M['bolt']))
    return parts


def chassis_narrow(coll, name, H, bar, stem, stem_h, depth):
    """T-shaped narrow stile cover: full-height bar on the lock side, stem toward the rail.
    Bar is centred on x=0.  Concave fillet where the bar meets the stem."""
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
    bm = bmesh.new()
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
        crown = 0.04
        pts = [(x0, 0.0), (x0, (d - r) * 0.5)]
        for k in range(9):
            a = math.radians(180 - 90 * k / 8)
            pts.append((x0 + r + r * math.cos(a), d - crown - r + r * math.sin(a)))
        for k in range(1, 20):
            t = k / 20
            pts.append((x0 + r + (w - 2 * r) * t, d - crown + crown * (1 - (2 * t - 1) ** 2)))
        for k in range(9):
            a = math.radians(90 - 90 * k / 8)
            pts.append((x1 - r + r * math.cos(a), d - crown - r + r * math.sin(a)))
        pts += [(x1, (d - r) * 0.5), (x1, 0.0)]
        rings.append([V(x, -dd, z) for x, dd in pts])
    loft(bm, rings)
    return make(name, bm, coll)


# chassis depth vs distance from end.  PE80: catalog p73 end view.  80: traced from p73 side view.
D_PE80 = [(0, 0.35), (0.04, 0.72), (0.12, 1.05), (0.30, 1.36), (0.55, 1.50),
          (1.13, 1.75), (2.13, 1.96), (3.13, 2.08), (4.13, 2.125)]
D_80 = [(0, 0.55), (0.05, 0.90), (0.14, 1.20), (0.30, 1.45), (0.75, 1.66),
        (1.80, 1.90), (3.00, 2.03), (4.19, 2.125)]

DEVICES = {
    "PE8800": dict(rail=rail_pe80, wide=True, H=8.25, w=2.5, depth=D_PE80),
    "PE8500": dict(rail=rail_pe80, wide=False, H=8.25, bar=1.0, stem=1.5, stem_h=2.16, depth=D_PE80),
    "8800": dict(rail=rail_80, wide=True, H=8.375, w=2.625, depth=D_80),
    "8500": dict(rail=rail_80, wide=False, H=8.3125, bar=1.0625, stem=1.4375, stem_h=2.3125, depth=D_80),
}
for _m, _base in (("PE8900", "PE8800"), ("PE8300", "PE8500"), ("8900", "8800"), ("8300", "8500")):
    DEVICES[_m] = dict(DEVICES[_base], lock="mortise")
for _m, _base, _cl, _bot in (("PE8700", "PE8800", 39.625, True), ("NB-PE8700", "PE8800", 39.625, False),
                             ("8700", "8800", 41.0, True), ("NB-8700", "8800", 41.0, False)):
    DEVICES[_m] = dict(DEVICES[_base], lock="svr", rail_cl=_cl, bottom=_bot)
for _base, _src, _cl in (("PE8600", "PE8800", 39.625), ("PE8400", "PE8500", 39.625),
                         ("8600", "8800", 41.0), ("8400", "8500", 41.0)):
    for _pre, _bot in (("", True), ("NB-", False)):
        DEVICES[_pre + _base] = dict(DEVICES[_src], lock="cvr", rail_cl=_cl, bottom=_bot)
NARROW_BACKSET = 1.0       # ESTIMATE until a narrow stile rim template is on hand


def mortise_lock(coll, M, name):
    """SARGENT mortise lock in the door edge: 1-1/4 x 8 front, 2-3/4 backset (template MEDT42).
    Case screws and the auxiliary latch height are taken from the catalog p27 photo."""
    zinc = mat("Zinc case", (0.55, 0.47, 0.24), 0.45)
    xf = MORT_BACKSET                      # outer face of the lock front
    yc = DOOR / 2                          # lock is centred in the door thickness
    zl = MORT_LATCH
    zt = zl + 5 / 16 + 4.0                 # front: 8" high, centre 5/16 above the latch bolt
    zb = zt - 8.0

    def box(n, x0, x1, y0, y1, z0, z1, m, bev):
        return finish(prism_xd("%s %s" % (name, n), coll, [(x0, -y0), (x1, -y0), (x1, -y1), (x0, -y1)], z0, z1), m, bevel=bev)

    parts = [box("Lock Front", xf - 7 / 32, xf, yc - 0.625, yc + 0.625, zb, zt, M['ss'], 0.025),
             box("Lock Case", xf - 4.0, xf - 7 / 32 + 0.01, yc - 0.53, yc + 0.53, zb + 1.25, zt - 1.0, zinc, 0.04),
             box("Lock Case Boss", xf - 1.9, xf - 0.55, yc - 0.575, yc - 0.52, zl - 1.0, zl + 1.2, zinc, 0.02)]
    face = yc - 0.53
    for i, (x, z) in enumerate(((xf - 3.6, zt - 1.35), (xf - 3.6, zb + 1.6), (xf - 0.75, zb + 1.6), (xf - 2.3, zl + 1.7))):
        parts.append(finish(cyl("%s Case Screw %d" % (name, i), coll, (x, face - 0.012, z), (0, -1, 0), 0.14, 0.03,
                                chamfer=0.02), M['dark']))
    for i, z in enumerate((zt - 0.375, zt - 0.375 - 7.25)):          # front screws, 7-1/4 apart
        parts.append(finish(cyl("%s Front Screw %d" % (name, i), coll, (xf + 0.006, yc, z), (1, 0, 0), 0.17, 0.02,
                                chamfer=0.012), M['bolt']))
        for k, (dy, dz) in enumerate(((0.11, 0.022), (0.022, 0.11))):
            parts.append(box("Front Screw Slot %d%d" % (i, k), xf + 0.012, xf + 0.030, yc - dy, yc + dy,
                             z - dz, z + dz, M['dark'], 0.0))
    parts.append(finish(cyl(name + " Set Screw Hole", coll, (xf + 0.003, yc, zt - 1.35), (1, 0, 0), 0.11, 0.008), M['dark']))

    def bolt(n, z0, z1, throw, tip):       # bevelled bolt; polygon is (x, depth), depth = -y
        poly = [(xf - 0.05, -(yc - 0.33)), (xf + throw, -(yc - 0.33)), (xf + throw, -(yc - 0.13)),
                (xf + tip, -(yc + 0.33)), (xf - 0.05, -(yc + 0.33))]
        return finish(prism_xd("%s %s" % (name, n), coll, poly, z0, z1), M['bolt'], bevel=0.025)

    parts += [bolt("Latch Bolt Upper", zl + 0.07, zl + 0.55, 0.75, 0.30),
              bolt("Latch Bolt Lower", zl - 0.55, zl - 0.07, 0.75, 0.30),
              bolt("Anti-friction Tongue", zl - 0.09, zl + 0.09, 0.45, 0.20),
              bolt("Auxiliary Latch", zl + 0.98, zl + 1.42, 0.60, 0.22)]
    return parts


# ---------------------------------------------------------------- surface vertical rod (template MEDT12_5)
SVR_BACKSET = 2.75
SVR_CYL = MORT_CYL                   # 2-1/8 above push bar CL, same as mortise
ROD_Y = 0.55                         # rod centre off the door face
CASE_D = [(0, 0.12), (0.03, 0.62), (0.12, 1.02), (0.38, 1.28), (1.0, 1.45), (1.5, 1.53), (2.4, 1.62)]


def section(x0, x1, d, z, r=0.18, crown=0.035):
    """cross-section of a surface-mounted housing: flat back on the door, rounded front corners"""
    w = x1 - x0
    r = min(r, 0.45 * d, 0.45 * w)
    pts = [(x0, 0.0), (x0, (d - r) * 0.5)]
    for k in range(9):
        a = math.radians(180 - 90 * k / 8)
        pts.append((x0 + r + r * math.cos(a), d - crown - r + r * math.sin(a)))
    for k in range(1, 16):
        t = k / 16
        pts.append((x0 + r + (w - 2 * r) * t, d - crown + crown * (1 - (2 * t - 1) ** 2)))
    for k in range(9):
        a = math.radians(90 - 90 * k / 8)
        pts.append((x1 - r + r * math.cos(a), d - crown - r + r * math.sin(a)))
    pts += [(x1, (d - r) * 0.5), (x1, 0.0)]
    return [V(x, -dd, z) for x, dd in pts]


def smooth(q, table):
    """monotone cubic through the table, so a traced profile renders without banding"""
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


def rod_case(name, coll, z_flat, height, toward, M):
    """top or bottom latch case. z_flat = latch end; toward = +1 if the latch points up (top case).
    The domed end faces the chassis."""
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
        rings.append(section(-hw, hw, smooth(e, CASE_D) - end, z_dome + toward * e, r=0.2))
    bm = bmesh.new()
    loft(bm, rings)
    parts = [finish(make(name, bm, coll), M['ss'])]
    for i, e in enumerate((0.9, height - 0.45)):
        c = (1.05, -0.45, z_dome + toward * e)
        parts.append(finish(cyl("%s Screw %d" % (name, i), coll, c, (1, 0, 0), 0.085, 0.03, chamfer=0.012), M['bolt']))
        parts.append(finish(cyl("%s Screw Slot %d" % (name, i), coll, (1.078, c[1], c[2]), (1, 0, 0), 0.035, 0.006, 6), M['dark']))
    return parts


def case_latch(name, coll, z_end, toward, M):
    """pullman latch standing out of the case end; sloped toward the door-swing side"""
    h = 0.5
    prof = [(0.32, -0.05), (1.38, -0.05), (1.38, 0.16), (0.82, h), (0.32, h)]   # (depth, height past the end)
    bm = bmesh.new()
    loft(bm, [[V(x, -d, z_end + toward * u) for d, u in prof] for x in (-0.42, 0.42)])
    parts = [finish(make(name, bm, coll), M['bolt'], bevel=0.05)]
    for s in (-1, 1):                       # latch guide ears
        x0, x1 = sorted((s * 0.46, s * 0.64))
        parts.append(finish(prism_xd("%s Ear %d" % (name, s), coll, [(x0, 0.22), (x1, 0.22), (x1, 1.28), (x0, 1.28)],
                                     *sorted((z_end - toward * 0.05, z_end + toward * 0.16))), M['ss'], bevel=0.03))
    return parts


def rod_guide(name, coll, z, M):
    """1-5/8 x 1-1/8 guide with two screws"""
    H, W, D = 1.125, 1.625, 0.62
    rings = []
    for i in range(17):
        u = i / 16
        t = H * (u * u * (3 - 2 * u))
        e = min(t, H - t)
        inset = interp(e, [(0, 0.14), (0.04, 0.07), (0.14, 0.0)])
        rings.append(section(-W / 2 + inset, W / 2 - inset, D - inset * 0.4, z - H / 2 + t, r=0.16, crown=0.02))
    bm = bmesh.new()
    loft(bm, rings)
    parts = [finish(make(name, bm, coll), M['ss']),
             finish(cyl(name + " Boss", coll, (0, -ROD_Y, z - H / 2 + 0.02), (0, 0, 1), 0.37, H - 0.04, chamfer=0.05), M['ss'])]
    for s in (-1, 1):
        parts.append(finish(cyl("%s Screw %+d" % (name, s), coll, (s * 0.55, -D + 0.01, z), (0, -1, 0), 0.14, 0.035,
                                chamfer=0.015), M['bolt']))
        for k, (dx, dz) in enumerate(((0.09, 0.018), (0.018, 0.09))):
            parts.append(finish(prism_xd("%s Slot %+d%d" % (name, s, k), coll,
                                         [(s * 0.55 - dx, D + 0.018), (s * 0.55 + dx, D + 0.018),
                                          (s * 0.55 + dx, D + 0.03), (s * 0.55 - dx, D + 0.03)], z - dz, z + dz), M['dark']))
    return parts


def rod(name, coll, z0, z1, M):
    return [finish(cyl(name, coll, (0, -ROD_Y, z0), (0, 0, 1), 0.25, z1 - z0), M['bolt']),
            finish(cyl(name + " Adjuster", coll, (0, -ROD_Y, z0 if z0 > 0 else z1 - 0.55), (0, 0, 1), 0.31, 0.55, 6,
                       chamfer=0.03), M['ss'])]


def svr_hardware(coll, M, name, H, rail_cl, bottom=True, door_height=84.0):
    """rods, guides and latch cases. z = 0 is the push bar centreline, rail_cl above the floor."""
    half = H / 2
    top = door_height - 0.75 - rail_cl                     # top case latch end
    parts = rod_case(name + " Top Case", coll, top, 3.625, 1, M)
    parts += case_latch(name + " Top Latch", coll, top, 1, M)
    parts += rod(name + " Top Rod", coll, half - 0.1, top - 3.625 + 0.1, M)
    zg = (door_height - 4.3 - rail_cl + 3.344) / 2
    parts += rod_guide(name + " Top Guide", coll, zg, M)
    if bottom:
        bot = 0.5 - rail_cl                                # bottom case latch end
        parts += rod_case(name + " Bottom Case", coll, bot, 4.0, -1, M)
        parts += case_latch(name + " Bottom Latch", coll, bot, -1, M)
        parts += rod(name + " Bottom Rod", coll, bot + 4.0 - 0.1, -half + 0.1, M)
        parts += rod_guide(name + " Bottom Guide", coll, -3.344 - 18.0, M)
    return parts


CVR_BACKSET = 2.75                   # templates 1238379 (PE8600) and 1238378 (PE8400)
CVR_Y = -DOOR / 2                    # "depth" of the rods: door midplane, behind the inside face


def cvr_box(name, coll, x0, x1, d0, d1, z0, z1, m, bevel=0.04):
    """block inside the door; d = distance into the door from the inside face"""
    o = prism_xd(name, coll, [(x0, -d1), (x1, -d1), (x1, -d0), (x0, -d0)], z0, z1)
    return finish(o, m, bevel=bevel)


def cvr_rod(name, coll, z0, z1, r, m, chamfer=0.02, segs=48):
    return finish(cyl(name, coll, (0, DOOR / 2, z0), (0, 0, 1), r, z1 - z0, segs, chamfer=chamfer), m)


def cvr_screw(name, coll, d, z, M, face_d=None, face_x=None, r=0.085):
    """slotted-dot screw head on a front face (face_d) or on the +x side (face_x)"""
    if face_x is None:
        return [finish(cyl(name, coll, (0 + d, face_d + 0.004, z), (0, -1, 0), r, 0.03, chamfer=0.01), M['bolt']),
                finish(cyl(name + " Socket", coll, (d, face_d - 0.027, z), (0, -1, 0), r * 0.45, 0.006, 6), M['dark'])]
    return [finish(cyl(name, coll, (face_x - 0.004, d, z), (1, 0, 0), r, 0.03, chamfer=0.01), M['bolt']),
            finish(cyl(name + " Socket", coll, (face_x + 0.027, d, z), (1, 0, 0), r * 0.45, 0.006, 6), M['dark'])]


def cvr_hardware(coll, M, name, rail_cl, bottom=True, door_height=84.0):
    """concealed rods, inner chassis, top chassis and bottom bolt.  z = 0 is the push bar centreline.
    Sizes from template 1238379: top chassis 1-1/4 (1-3/8 flange), 1-5/16 opening, bolt dia 1/2 out 7/16;
    rod dia .374, adjuster dia .562; inner chassis 5-1/8 tall, 3-15/16 below the push bar CL."""
    mid = DOOR / 2
    top = door_height - 0.125 - rail_cl          # top of door
    bot = 0.625 - rail_cl                        # bottom of door (5/8 gap)
    parts = []
    # inner chassis behind the cover
    i0, i1 = -3.9375, 1.1875
    parts.append(cvr_box(name + " Inner Chassis", coll, -0.6, 0.6, 0.0, 1.42, i0, i1, M['bolt']))
    for z in (-3.35, -1.6, 0.45):
        parts += cvr_screw("%s Inner Screw %+.2f" % (name, z), coll, mid + 0.15, z, M, face_x=0.6)
    for z in (i0 - 0.30, i1):
        parts.append(finish(cyl("%s Rod Nut %+.0f" % (name, z), coll, (0, mid, z), (0, 0, 1), 0.30, 0.30, 6,
                                chamfer=0.04), M['bolt']))
    # top chassis and its bolt
    c0 = top - 3.4
    parts.append(cvr_box(name + " Top Case", coll, -0.625, 0.625, 0.31, 1.44, c0, top - 0.09, M['ss'], 0.05))
    parts.append(cvr_box(name + " Top Case Flange", coll, -0.6875, 0.6875, 0.27, 1.48, top - 0.1, top, M['ss'], 0.02))
    parts.append(cvr_box(name + " Top Case Foot", coll, -0.6875, 0.6875, 0.27, 1.48, c0, c0 + 0.16, M['ss'], 0.02))
    parts.append(cvr_box(name + " Top Case Seam", coll, -0.40, 0.40, 0.304, 0.33, c0 + 0.45, c0 + 0.475, M['dark'], 0.0))
    for x, z in ((-0.32, top - 0.55), (0.32, top - 1.45), (-0.32, c0 + 0.85), (0.32, c0 + 0.85)):
        parts += cvr_screw("%s Top Case Screw %+.2f %.1f" % (name, x, z), coll, x, z, M, face_d=0.31)
    for z in (top - 1.0, c0 + 1.3):
        parts += cvr_screw("%s Top Case Side Screw %.1f" % (name, z), coll, mid, z, M, face_x=0.625)
    parts.append(finish(cyl(name + " Top Bolt", coll, (0, mid, top - 0.02), (0, 0, 1), 0.25, 0.4575, chamfer=0.11), M['bolt']))
    # top adjuster sleeve and rod
    s0 = c0 - 2.75
    parts.append(cvr_rod(name + " Top Sleeve", coll, s0, c0 - 0.2, 0.281, M['ss'], 0.04))
    parts.append(cvr_rod(name + " Top Sleeve Neck", coll, c0 - 0.25, c0 + 0.05, 0.2, M['bolt']))
    parts.append(cvr_rod(name + " Top Sleeve Collar", coll, s0 - 0.22, s0 + 0.02, 0.23, M['bolt'], 0.04))
    for k in range(4):
        z = s0 + 0.45 + 0.55 * k
        parts.append(finish(cyl("%s Top Sleeve Hole %d" % (name, k), coll, (0, mid - 0.285, z), (0, 1, 0), 0.05, 0.012, 16), M['dark']))
    parts.append(cvr_rod(name + " Top Rod", coll, i1 + 0.2, s0 - 0.1, 0.187, M['bolt']))
    if bottom:
        plate = 0.140625                         # 9/64 plate, flush with the bottom of the door
        b1 = bot + 1.35                          # lower end of the adjuster sleeve
        s1 = b1 + 4.6
        parts.append(cvr_rod(name + " Bottom Rod", coll, s1 - 0.05, i0 - 0.2, 0.187, M['bolt']))
        parts.append(cvr_rod(name + " Bottom Sleeve Collar", coll, s1 - 0.05, s1 + 0.2, 0.23, M['bolt'], 0.04))
        parts.append(cvr_rod(name + " Bottom Sleeve", coll, b1, s1, 0.281, M['ss'], 0.04))
        for z in (b1 + 1.6, b1 + 3.1):
            parts.append(finish(cyl("%s Bottom Sleeve Hole %.1f" % (name, z), coll, (0, mid - 0.285, z), (0, 1, 0), 0.07, 0.012, 24), M['dark']))
        for k in range(9):                       # knurled adjusting band
            z = bot + 0.62 + 0.08 * k
            parts.append(cvr_rod("%s Bottom Sleeve Knurl %d" % (name, k), coll, z, z + 0.065, 0.30, M['bolt'], 0.025, 24))
        parts.append(cvr_rod(name + " Bottom Bolt Stem", coll, bot + 0.1, b1 + 0.05, 0.22, M['bolt']))
        # mounting plate: 3-1/2 long, screws 2-3/4 apart, square boss round the bolt
        parts.append(cvr_box(name + " Bottom Plate", coll, -1.75, 1.75, mid - 0.4, mid + 0.4, bot, bot + plate, M['ss'], 0.03))
        parts.append(cvr_box(name + " Bottom Plate Boss", coll, -0.4375, 0.4375, mid - 0.4375, mid + 0.4375, bot - 0.02, bot + 0.6, M['ss'], 0.05))
        for s in (-1, 1):
            x = s * 1.375
            parts.append(finish(cyl("%s Bottom Plate Screw %+d" % (name, s), coll, (x, mid, bot + plate - 0.01), (0, 0, 1), 0.17, 0.13, chamfer=0.02), M['bolt']))
            parts.append(finish(cyl("%s Bottom Plate Socket %+d" % (name, s), coll, (x, mid, bot + plate + 0.117), (0, 0, 1), 0.075, 0.006, 6), M['dark']))
        parts.append(finish(cyl(name + " Bottom Bolt", coll, (0, mid, bot + 0.05), (0, 0, -1), 0.25, 0.55, chamfer=0.09), M['bolt']))
    return parts


def device(coll, model, door_width=36.0, size=None):
    if size:
        door_width = RAILS[size][0]
        if size == "E":                       # E rail cut to its shortest catalog door: pad runs to the end
            door_width = 24 if DEVICES[model]['rail'] is rail_80 else 26
    dp = RAILS[size][1] if size else 0.0
    M = mats()
    D = DEVICES[model]
    H = D['H']
    mortise = D.get('lock') == "mortise"
    if D['wide']:
        lock, xr, x_chas = BACKSET, D['w'] / 2, -D['w'] / 2
        width = [(0, D['w'] - 0.48), (0.03, D['w'] - 0.30), (0.09, D['w'] - 0.14),
                 (0.22, D['w'] - 0.04), (0.35, D['w']), (4.3, D['w'])]
        body = crowned_body(model + " Chassis Cover", coll, -H / 2, H / 2, D['depth'], width, -1,
                            rc=0.34, crown=0.07)
    else:
        lock, xr, x_chas = NARROW_BACKSET, D['bar'] / 2, -D['bar'] / 2 - D['stem']
        body = chassis_narrow(coll, model + " Chassis Cover", H, D['bar'], D['stem'], D['stem_h'], D['depth'])
    parts = [finish(body, M['ss'])]
    svr = D.get('lock') == "svr"
    if mortise:
        lock = MORT_BACKSET
    if svr:
        lock = SVR_BACKSET
    cvr = D.get('lock') == "cvr"
    if cvr:
        lock = CVR_BACKSET
    parts += D['rail'](coll, M, lock - door_width + 1.25, x_chas, door_width - 36.0, dp)
    if mortise:
        parts += mortise_lock(coll, M, model)
    elif svr:
        parts += svr_hardware(coll, M, model, H, D['rail_cl'], D['bottom'])
    elif cvr:
        parts += cvr_hardware(coll, M, model, D['rail_cl'], D['bottom'])
    else:
        # latch bolt, 3/4 throw, bevel facing away from door
        bolt = prism_xd(model + " Latch Bolt", coll,
                        [(xr - 0.05, 0.22), (xr - 0.05, 1.12), (xr + 0.30, 1.12), (xr + 0.75, 0.50), (xr + 0.75, 0.22)],
                        -0.55, 0.55)
        parts.append(finish(bolt, M['bolt'], bevel=0.04))
    for z in (-2.55, 2.55):                    # chassis cover side screws
        parts.append(finish(cyl(model + " Cover Screw %+.0f" % z, coll, (xr - 0.015, -0.55, z), (1, 0, 0), 0.09, 0.03, chamfer=0.015), M['bolt']))
        parts.append(finish(cyl(model + " Cover Screw Slot %+.0f" % z, coll, (xr + 0.012, -0.55, z), (1, 0, 0), 0.038, 0.006, 6), M['dark']))
    return parts


def device_pe8800(coll, door_width=36.0):
    return device(coll, "PE8800", door_width)


# ---------------------------------------------------------------- TRIM: P700 WEx with SARGENT lever
def escutcheon_body(name, coll, z_top, height, width, m):
    """P700 plate, traced from the PE80 catalog p74 side and front views: a curved end face
    that meets the front at a sharp corner (0.33" below the top, 0.38" above the bottom),
    arched ends (0.135") and a gently bellied front (0.885" max)."""
    end = [(0, 0.035), (0.014, 0.15), (0.05, 0.255), (0.085, 0.345), (0.12, 0.43), (0.155, 0.51),
           (0.19, 0.58), (0.225, 0.645), (0.26, 0.70), (0.295, 0.732), (0.33, 0.75)]
    front = [(0.33, 0.75), (0.93, 0.78), (1.64, 0.815), (2.35, 0.85), (3.5, 0.878), (4.7, 0.885)]
    BOT = 0.38 / 0.33
    H = height
    st = []                                    # (distance below top, depth, is_corner)
    for u, d in end:
        st.append((u, d, u == 0.33))
    n = 60
    for i in range(1, n):
        u = 0.33 + (H - 0.33 - 0.38) * i / n
        st.append((u, interp(min(u, H - u), front), False))
    for u, d in end[::-1]:
        st.append((H - u * BOT, d, u == 0.33))
    bm = bmesh.new()
    rings = []
    corner = []
    for u, d, is_c in st:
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
        rings.append([V(x, dd, z_top - u + sgn * 0.135 * k_bow * (2 * x / width) ** 2) for x, dd in pts])
        if is_c:
            corner.append(len(rings) - 1)
    loft(bm, rings)
    n_pts = len(rings[0])
    o = make(name, bm, coll)
    finish(o, m, bevel=0.014)
    me = o.data
    ring_edges = set()
    for c in corner:
        ids = range(c * n_pts, (c + 1) * n_pts)
        ring_edges |= {tuple(sorted((a, b))) for a, b in zip(ids, list(ids)[1:])}
    for ed in me.edges:
        if tuple(sorted(ed.vertices)) in ring_edges:
            ed.use_edge_sharp = True
    return o


def escutcheon_p700(coll, name, width, height, with_cylinder):
    M = mats()
    z_top = Z_CYL + 2.125                      # cylinder 2-1/8 below top; lever 5-1/2 below top (catalog p74)
    parts = [escutcheon_body(name, coll, z_top, height, width, M['ss'])]
    if with_cylinder:
        t = 0.87
        face_r = CYL_FACE / 2                 # flat face 1-11/32" (user-confirmed)
        ch = 0.035                             # small chamfer outside the face
        parts.append(finish(cyl("Cylinder Collar", coll, (0, t - 0.06, Z_CYL), (0, 1, 0), face_r + ch, 0.42, chamfer=ch), M['ss']))
        parts.append(finish(cyl("Cylinder Plug", coll, (0, t + 0.30, Z_CYL - 0.28), (0, 1, 0), 0.31, 0.10, chamfer=0.025), M['bolt']))
        key = [(-0.025, 0.11), (0.025, 0.11), (0.055, 0.05), (0.02, 0.0), (0.045, -0.06), (0.02, -0.17), (-0.025, -0.17)]
        bm = bmesh.new()
        loft(bm, [[V(x, y, Z_CYL - 0.28 + z) for x, z in key] for y in (t + 0.38, t + 0.403)])
        parts.append(finish(make("Keyway", bm, coll), M['dark']))
    return parts


def lever(coll, design="LNL"):
    """import the approved hero lever (lever-creator), drop its rose, mirror it onto the outside face"""
    M = mats()
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(LEVERS, design, design + ".glb"))
    new = [o for o in bpy.data.objects if o not in before]
    out = None
    for o in new:
        if o.type == 'MESH' and "Rose" not in o.name:
            out = o
    me = out.data
    me.transform(out.matrix_world)
    for o in new:
        if o is not out:
            bpy.data.objects.remove(o, do_unlink=True)
    out.parent = None
    out.matrix_world = Matrix.Identity(4)
    shift = 0.885 - 0.3125 - 0.02
    me.transform(Matrix.Scale(-1, 4, (0, 1, 0)))
    me.flip_normals()
    me.transform(Matrix.Translation(V(0, shift, Z_LEVER)))
    for c in list(out.users_collection):
        c.objects.unlink(out)
    coll.objects.link(out)
    out.name = design + " Lever"
    me.materials.clear()
    me.materials.append(M['ss'])
    for p in me.polygons:
        p.material_index = 0
        p.use_smooth = True
    ring = finish(cyl("Lever Collar", coll, (0, 0.86, Z_LEVER), (0, 1, 0), 0.62, 0.09, 96, chamfer=0.04), M['ss'])
    return [out, ring]


def trim_p700_wex(coll, design="LNL", cylinder=True):
    return escutcheon_p700(coll, "P700 WEx Escutcheon", 2.74, 9.40, cylinder) + lever(coll, design)


# ---------------------------------------------------------------- scene, camera, render
def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for _ in range(3):
        bpy.data.orphans_purge(do_recursive=True)


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def stage():
    sc = bpy.context.scene
    st = collection("STAGE")
    w = sc.world or bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.30, 0.31, 0.33, 1)
    bg.inputs['Strength'].default_value = 0.8
    for n, e, rot in (("Key", 2.6, (50, 0, 35)), ("Fill", 0.8, (65, 0, -55)), ("Rim", 2.0, (45, 0, 160))):
        l = bpy.data.lights.new(n, 'SUN')
        l.energy = e
        l.angle = math.radians(12)
        o = bpy.data.objects.new(n, l)
        o.rotation_euler = [math.radians(a) for a in rot]
        st.objects.link(o)
    a = bpy.data.lights.new("Softbox", 'AREA')
    a.shape = 'RECTANGLE'
    a.size, a.size_y, a.energy = 40 * IN, 14 * IN, 14
    o = bpy.data.objects.new("Softbox", a)
    o.location = V(-6, -28, 24)
    o.rotation_euler = (math.radians(50), 0, 0)
    st.objects.link(o)
    cam = bpy.data.cameras.new("Cam")
    cam.type = 'ORTHO'
    co = bpy.data.objects.new("Cam", cam)
    st.objects.link(co)
    sc.camera = co
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'GPU'
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    return co


def bounds(objs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        e = o.evaluated_get(dg)
        pts += [e.matrix_world @ v.co for v in e.data.vertices]
    return pts


def shot(path, objs, rot, res, samples, margin=1.08):
    sc = bpy.context.scene
    co = sc.camera
    co.rotation_euler = [math.radians(a) for a in rot]
    R = co.rotation_euler.to_matrix()
    pts = [R.transposed() @ p for p in bounds(objs)]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi) / 2
    co.location = R @ Vector((ctr.x, ctr.y, hi.z + 2.0))
    wx, wy = hi.x - lo.x, hi.y - lo.y
    asp = res[0] / res[1]
    co.data.ortho_scale = (max(wx, wy * asp) if asp >= 1 else max(wy, wx / asp)) * margin
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def size_in(objs):
    pts = bounds(objs)
    return [round((max(p[i] for p in pts) - min(p[i] for p in pts)) / IN, 3) for i in range(3)]


def export_glb(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True)


# ---------------------------------------------------------------- family runs
def run_family(root, status, folder, models):
    out = os.path.join(root, folder)
    os.makedirs(out, exist_ok=True)
    sizes = {}
    for m in models:
        status['step'] = m
        p = lambda n: os.path.join(out, m + n)
        if os.path.exists(p(".blend")):
            raise RuntimeError("will not overwrite " + p(".blend"))
        clear()
        objs = device(collection(m), m)
        stage()
        sizes[m] = size_in(objs)
        export_glb(p(".glb"), objs)
        shot(p("_iso.png"), objs, (62, 0, 38), (2000, 1200), 64, 1.04)
        shot(p("_front.png"), objs, (90, 0, 0), (2000, 560), 48, 1.03)
        bpy.ops.wm.save_as_mainfile(filepath=p(".blend"), copy=True)
    status['sizes'] = sizes


def detail_shots(out, m, objs):
    """close-ups: top case, bottom case, and one rod guide (SVR) or the inner chassis (CVR)"""
    cvr = DEVICES[m].get('lock') == "cvr"
    for tag, keys, rot in (("top", ("Top Case", "Top Latch", "Top Bolt"), (68, 0, 38)),
                           ("bottom", ("Bottom Case", "Bottom Latch", "Bottom Plate", "Bottom Bolt"),
                            (64, 0, 38) if cvr else (106, 0, 38)),
                           ("guide", ("Inner Chassis", "Rod Nut") if cvr else ("Top Guide",), (68, 0, 62 if cvr else 38))):
        sub = [o for o in objs if any(k in o.name for k in keys)]
        if sub:
            shot(os.path.join(out, "%s_detail_%s.png" % (m, tag)), sub, rot, (900, 1200), 64, 1.2)


def run_vertical(root, status, folder, models):
    """tall devices: portrait isometric and elevation, plus close-ups of the first model's ends"""
    out = os.path.join(root, folder)
    os.makedirs(out, exist_ok=True)
    sizes = {}
    for n, m in enumerate(models):
        status['step'] = m
        p = lambda s: os.path.join(out, m + s)
        if os.path.exists(p(".blend")):
            raise RuntimeError("will not overwrite " + p(".blend"))
        clear()
        objs = device(collection(m), m)
        stage()
        sizes[m] = size_in(objs)
        export_glb(p(".glb"), objs)
        shot(p("_iso.png"), objs, (72, 0, 38), (1400, 2600), 64, 1.04)
        shot(p("_front.png"), objs, (90, 0, 0), (1400, 2600), 48, 1.03)
        if n == 0:
            detail_shots(out, m, objs)
        bpy.ops.wm.save_as_mainfile(filepath=p(".blend"), copy=True)
    status['sizes'] = sizes


def elevation_fixed(path, objs, frame=(50.0, 10.0), samples=48):
    """front elevation at one scale for every rail size, lock side aligned at the right"""
    sc = bpy.context.scene
    co = sc.camera
    co.rotation_euler = (math.radians(90), 0, 0)
    pts = bounds(objs)
    co.location = Vector((max(p.x for p in pts) + (0.75 - frame[0] / 2) * IN, min(p.y for p in pts) - 2.0, 0))
    co.data.ortho_scale = frame[0] * IN
    sc.render.resolution_x, sc.render.resolution_y = int(frame[0] * 48), int(frame[1] * 48)
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def run_rails(root, status, folder, models, sizes="EFJG", render=True, iso=False):
    """every model in every rail size: .blend, .glb and (optionally) a common-scale elevation"""
    out = os.path.join(root, folder)
    os.makedirs(out, exist_ok=True)
    dims = {}
    for m in models:
        for z in sizes:
            n = "%s-%s" % (m, z)
            status['step'] = n
            p = lambda s: os.path.join(out, n + s)
            if os.path.exists(p(".blend")):
                raise RuntimeError("will not overwrite " + p(".blend"))
            clear()
            objs = device(collection(n), m, size=z)
            stage()
            dims[n] = size_in(objs)
            export_glb(p(".glb"), objs)
            if render:
                elevation_fixed(p("_front.png"), objs)
            if iso:
                shot(p("_iso.png"), objs, (68, 0, 32), (2200, 1100), 64, 1.05)
            bpy.ops.wm.save_as_mainfile(filepath=p(".blend"), copy=True)
    status['sizes'] = dims


# ---------------------------------------------------------------- sample run
def run_sample(root, status, only=None, folder="Sample PE8800F WEL"):
    sample = os.path.join(root, folder)
    os.makedirs(sample, exist_ok=True)
    p = lambda n: os.path.join(sample, n)
    jobs = [("PE8800F RHR device", lambda c: device_pe8800(c)),
            ("P700 WEx LNL RHR trim", lambda c: trim_p700_wex(c))]
    sizes = {}
    for name, builder in jobs:
        if only and only not in name:
            continue
        clear()
        objs = builder(collection(name))
        stage()
        sizes[name] = size_in(objs)
        trim = "trim" in name
        status['step'] = name
        export_glb(p(name + ".glb"), objs)
        if trim:
            shot(p("trim_iso.png"), objs, (60, 0, 135), (1200, 1500), 96)
            shot(p("trim_front.png"), objs, (90, 0, 180), (900, 1400), 48)
            shot(p("trim_match.png"), objs, (78, 0, 155), (900, 1400), 96)
            shot(p("trim_side.png"), objs, (90, 0, 90), (700, 1400), 48)
        else:
            shot(p("device_iso.png"), objs, (62, 0, 38), (2200, 1400), 96, 1.04)
            shot(p("device_front.png"), objs, (90, 0, 0), (2400, 700), 48, 1.03)
            shot(p("device_plan.png"), objs, (0, 0, 0), (2400, 500), 48, 1.03)
            chassis = [o for o in objs if "Chassis" in o.name or "Latch" in o.name or "Cover Screw" in o.name]
            shot(p("device_chassis.png"), chassis + [], (62, 0, 38), (1100, 1100), 64, 1.5)
        bpy.ops.wm.save_as_mainfile(filepath=p(name + ".blend"), copy=True)
    status['sizes'] = sizes
