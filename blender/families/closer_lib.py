"""Surface closer builder - Corbin Russwin DC8000 (family 1: 688F95 / 688F77).

Run inside Blender:
    ns = {}; exec(open(PATH).read(), ns); ns["build"]("regular", "688F95", out_folder)
Units are inches. Closer-local frame: X = width, v = out from mounting face (world y = -v),
z = height, cover top at z=0 (pinion up). Sizes come from catalog 45528 06/26 (estimated
where the catalog gives no dimension - no templates used).
"""
import bpy, bmesh, math, os
from mathutils import Vector

IN = 0.0254
H = 4.4375                      # cover height
LA = 11.75                      # main arm, pinion to elbow
PIN_X, PIN_V = 1.94, 1.12       # pinion from cover centre / from mounting face

# One entry per mounting: placement only, no new geometry.
#   P pinion, S shoe pivot, E elbow (closed), hinge = (x, v) of the hinge axis
#   door = which side of the arm rides on the door; flip = pinion points down
#   elev = isometric camera elevation in degrees (negative looks up from below)
MOUNTS = {
    "regular":  dict(model="DC8200", P=(1.94, 1.12), S=(-2.77, 1.0), E=(0.88, 12.82),
                     hinge=(10.78, 0.25), door="closer", flip=False, shoe_turn=0.0, elev=35.2644),
    "parallel": dict(model="DC8210", P=(1.94, 1.12), S=(1.0, 3.8), E=(13.62, 2.40),
                     hinge=(-9.8, -2.0), door="closer", flip=False, shoe_turn=math.pi, elev=18.0),
    "topjamb":  dict(model="DC8220", P=(-1.94, 1.12), S=(1.78, -2.25), E=(2.70, 11.91),
                     hinge=(-11.4, -5.25), door="shoe", flip=True, shoe_turn=0.0, elev=-35.2644),
}
ARMS = {"688F95": dict(hold_open=False, pa_bracket="188F41"),
        "688F77": dict(hold_open=True, pa_bracket="509F49")}
MATS = {}


# ---------------------------------------------------------------- primitives
def mat(name, col, met, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = met
    b.inputs["Roughness"].default_value = rough
    return m


def obj(name, verts, faces, coll, m="arm"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(v) * IN for v in verts], [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.materials.append(MATS[m])
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old)


def finish(o, bevel=0.0, angle=35):
    if bevel > 0:
        md = o.modifiers.new("b", 'BEVEL'); md.width = bevel * IN; md.segments = 3
        md.limit_method = 'ANGLE'; md.angle_limit = math.radians(35); apply_mods(o)
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(angle))
    return o


def boolean(target, cutter, op='DIFFERENCE'):
    md = target.modifiers.new("c", 'BOOLEAN'); md.operation = op; md.object = cutter
    md.solver = 'EXACT'; apply_mods(target); bpy.data.objects.remove(cutter, do_unlink=True)


def loft(name, secs, coll, m="arm", bevel=0.0):
    n = len(secs[0]); V = [p for s in secs for p in s]; F = []
    for i in range(len(secs) - 1):
        a = i * n; b = a + n
        F += [(a + k, a + (k + 1) % n, b + (k + 1) % n, b + k) for k in range(n)]
    F += [tuple(range(n - 1, -1, -1)), tuple(range((len(secs) - 1) * n, len(secs) * n))]
    return finish(obj(name, V, F, coll, m), bevel)


def prism(name, pts, z0, z1, coll, m="arm", bevel=0.03):
    return loft(name, [[(x, y, z) for x, y in pts] for z in (z0, z1)], coll, m, bevel)


def circ(cx, cy, r, n=64):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def cyl(name, cx, cy, z0, z1, r, coll, m="arm", bevel=0.03, n=64):
    return prism(name, circ(cx, cy, r, n), z0, z1, coll, m, bevel)


def box(name, x0, x1, y0, y1, z0, z1, coll, m="arm", bevel=0.03):
    return prism(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, coll, m, bevel)


def xcyl(name, x0, x1, y, z, r, coll, m="arm", bevel=0.02, n=32):
    """Cylinder along X."""
    return loft(name, [[(x, y + a, z + b) for a, b in circ(0, 0, r, n)] for x in (x0, x1)], coll, m, bevel)


def hull(pts):
    pts = sorted(set(pts))
    def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for seq, out in ((pts, lo), (pts[::-1], up)):
        for p in seq:
            while len(out) > 1 and cr(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
    return lo[:-1] + up[:-1]


def join(parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    parts[0].name = name; parts[0].data.name = name
    return parts[0]


def screw(name, x, y, z, r, coll, h=0.07):
    parts = [cyl(name, x, y, z, z + h, r, coll, bevel=0.035)]
    for a in (20, 110):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); L, w = r * 0.55, r * 0.12
        pts = [(x + ca*i*L - sa*j*w, y + sa*i*L + ca*j*w) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        parts.append(prism(name + "_slot", pts, z + h - 0.004, z + h + 0.004, coll, "dark", 0))
    return parts


# ---------------------------------------------------------------- cover (887F30 ABS)
def build_cover(coll):
    k = 2.25 / 2.135
    prof = [(0,0),(1.0,0.04),(1.75,0.10),(1.87,0.16),(1.93,0.25),(1.965,0.36),(1.98,0.45),(1.89,0.47),
            (1.893,0.59),(1.99,0.61),(2.01,0.67),(2.04,0.85),(2.09,1.25),(2.13,1.80),(2.135,2.25),
            (2.128,2.65),(2.10,3.10),(2.055,3.55),(2.03,3.80),(2.02,3.855),(1.92,3.875),(1.905,3.995),
            (1.99,4.015),(1.95,4.17),(1.90,4.27),(1.82,4.34),(1.70,4.375),(1.0,4.41),(0,4.4375)]
    prof = [(v * k, d) for v, d in prof]
    r = 0.30; st = []
    for i in range(9):
        t = math.radians(90 * (1 - i / 8)); st.append((-(6 - r) - r * math.sin(t), r * (1 - math.cos(t))))
    st += [(-(6 - r) + i * 2 * (6 - r) / 23, 0.0) for i in range(1, 23)]
    for i in range(9):
        t = math.radians(90 * i / 8); st.append(((6 - r) + r * math.sin(t), r * (1 - math.cos(t))))
    secs = [[(x, -(v - 0.55 * ins * min(1.0, v / 0.5)), -(ins + d * (H - 2 * ins) / H)) for v, d in prof]
            for x, ins in st]
    n = len(secs[0]); V = [p for s in secs for p in s]; F = []
    for i in range(len(secs) - 1):
        a = i * n; b = a + n
        F += [(a + j, a + (j + 1) % n, b + (j + 1) % n, b + j) for j in range(n)]
    F += [tuple(range(n - 1, -1, -1)), tuple(range((len(secs) - 1) * n, len(secs) * n))]
    cover = obj("Cover", V, F, coll, "cover")
    for px in (PIN_X, -PIN_X):     # pinion reliefs, both ends (non-handed)
        boolean(cover, cyl("cutP", px, -PIN_V, -0.12, 0.5, 0.68, coll, "cover", 0))
    for sx in (1, -1):             # end grooves and end screw
        for d0 in (0.455, 3.86):
            h = 0.15; zc = -(d0 + h / 2); m = 12
            ol = [(-0.92 + h/2*math.cos(math.pi*i/m - math.pi/2), zc + h/2*math.sin(math.pi*i/m - math.pi/2))
                  for i in range(m + 1)] + [(-2.6, zc + h/2), (-2.6, zc - h/2)]
            boolean(cover, loft("cutG", [[(x, y, z) for y, z in ol] for x in (sx*(6 - 0.07), sx*6.3)], coll, "cover"))
        boolean(cover, xcyl("cutS", sx*(6 - 0.08), sx*6.3, -0.52, -2.0, 0.075, coll, "cover", 0))
    cover.data.materials.clear()
    cover.data.materials.append(MATS["cover"]); cover.data.materials.append(MATS["groove"])
    for p in cover.data.polygons:
        c = p.center / IN; d = -c.z; v = -c.y
        groove = v > 0.9 and (0.452 < d < 0.62 or 3.857 < d < 4.017)
        p.material_index = 1 if groove else 0
        p.use_smooth = not abs(p.normal.x) > 0.995
    cover.data.set_sharp_from_angle(angle=math.radians(25))
    md = cover.modifiers.new("WN", 'WEIGHTED_NORMAL'); md.keep_sharp = True; apply_mods(cover)
    return cover


# ---------------------------------------------------------------- arms
def build_main_arm(coll, arm):
    """Origin = pinion, +x toward elbow. Shared by 688F95 and 688F77."""
    L = LA
    m = [cyl("hub", 0, 0, 0.13, 0.39, 0.55, coll, bevel=0.04),
         prism("bar", [(0.1, -0.47), (L, -0.31), (L, 0.31), (0.1, 0.47)], 0.14, 0.385, coll, bevel=0.05),
         cyl("elb", L, 0, 0.13, 0.39, 0.40, coll, bevel=0.04),
         cyl("washer", 0, 0, 0.39, 0.42, 0.40, coll, bevel=0.01)]
    m += screw("pinion screw", 0, 0, 0.42, 0.26, coll, 0.06)
    pad = hull(circ(L - 2.4, 0, 0.11, 24) + circ(L - 1.0, 0, 0.11, 24))
    m.append(prism("pad", pad, 0.38, 0.40, coll, bevel=0.008))
    return join(m, arm + " Main Arm")


def elbow_parts(coll, L):
    return [cyl("eye", L, 0, 0.43, 0.79, 0.43, coll, bevel=0.05),
            cyl("spacer", L, 0, 0.385, 0.435, 0.28, coll, bevel=0.008)] + screw("elbow screw", L, 0, 0.79, 0.24, coll, 0.06)


def build_forearm_std(coll, L):
    """688F95: slotted channel + flat rod with quarter twist. Origin = shoe pivot."""
    ch0, ch1 = L - 6.8, L - 0.25
    channel = box("channel", ch0, ch1, -0.37, 0.37, 0.54, 0.80, coll, bevel=0.04)
    slot = hull(circ(L - 5.9, 0, 0.15, 24) + circ(L - 1.4, 0, 0.15, 24))
    boolean(channel, prism("slotcut", slot, 0.68, 0.9, coll, bevel=0))
    f = [channel, box("slot floor", L - 6.05, L - 1.25, -0.15, 0.15, 0.66, 0.685, coll, "dark", 0),
         cyl("nut washer", L - 3.6, 0, 0.78, 0.82, 0.31, coll, bevel=0.012),
         cyl("nut", L - 3.6, 0, 0.82, 0.89, 0.22, coll, bevel=0.02, n=6),
         box("rod", 1.7, ch0 + 0.4, -0.28, 0.28, 0.575, 0.755, coll, bevel=0.025)]
    tw = []
    for i in range(17):
        t = i / 16; x = 1.7 - 0.7 * t; a = math.radians(90) * t
        sec = []
        for yy, zz in ((-0.28, -0.09), (0.28, -0.09), (0.28, 0.09), (-0.28, 0.09)):
            s = 1 - 0.30 * math.sin(math.pi * t / 2)
            sec.append((x, (yy*math.cos(a) - zz*math.sin(a)) * s, 0.665 + (yy*math.sin(a) + zz*math.cos(a)) * s))
        tw.append(sec)
    f += [loft("twist", tw, coll, bevel=0.02),
          box("tab", 0.55, 1.05, -0.09, 0.09, 0.50, 0.83, coll, bevel=0.04),
          box("link", 0.12, 0.78, -0.2, 0.2, 0.57, 0.76, coll, bevel=0.04),
          cyl("link eye", 0, 0, 0.50, 0.93, 0.27, coll),
          cyl("tab rivet", 0.68, 0, 0.74, 0.86, 0.12, coll)]
    return join(f + elbow_parts(coll, L), "688F95 Forearm")


def build_forearm_ho(coll, L):
    """688F77: threaded rod into round tube, clevis knuckle at the hold-open shoe."""
    z = 0.665; t0, t1 = 1.45, max(L - 5.6, 5.0)
    prof = []                       # threaded rod as one revolved profile
    x = t1 - 0.3
    while x < L - 1.0:
        prof += [(x, 0.150), (x + 0.045, 0.185), (x + 0.09, 0.150)]
        x += 0.095
    prof += [(x, 0.17), (L - 0.3, 0.17)]
    rod = loft("thread", [[(px, a, z + b) for a, b in circ(0, 0, r, 24)] for px, r in prof], coll)
    f = [rod, xcyl("tube", t0, t1, 0, z, 0.27, coll, bevel=0.04),
         xcyl("collar", t1 - 0.02, t1 + 0.16, 0, z, 0.235, coll),
         box("neck", L - 1.0, L - 0.25, -0.2, 0.2, 0.57, 0.76, coll, bevel=0.06),
         xcyl("tube end", t0 - 0.28, t0 + 0.02, 0, z, 0.20, coll),
         box("clevis top", 0.62, 1.22, -0.27, 0.27, 0.80, 0.90, coll),
         box("clevis bottom", 0.62, 1.22, -0.27, 0.27, 0.43, 0.53, coll),
         cyl("clevis pin", 0.98, 0, 0.40, 0.95, 0.11, coll),
         box("tongue", 0.15, 0.85, -0.22, 0.22, 0.55, 0.78, coll, bevel=0.05)]
    return join(f + elbow_parts(coll, L), "688F77 Forearm")


def build_shoe(coll, hold_open):
    """Origin = pivot. Flange back face at v = -1.0 (world y = +1.0)."""
    arc = circ(0, 0, 0.80)
    base = [(-1.425, 1.0), (1.425, 1.0), (1.425, 0.7), (-1.425, 0.7)]
    plate = hull(base + arc)
    body = box("shoe body", -1.425, 1.425, 0.84, 1.0, 0.33, 1.10, coll, bevel=0)
    plates = [(0.33, 0.50)] if hold_open else [(0.93, 1.10), (0.33, 0.50)]
    for z0, z1 in plates:
        boolean(body, prism("pl", plate, z0, z1, coll, bevel=0), 'UNION')
    finish(body, 0.04)
    md = body.modifiers.new("WN", 'WEIGHTED_NORMAL'); md.keep_sharp = True; apply_mods(body)
    s = [body, cyl("lower nut", 0, 0, 0.09, 0.34, 0.49, coll, bevel=0.04)]
    if not hold_open:
        s.append(loft("dome", [[(x, y, zz) for x, y in circ(0, 0, r)] for r, zz in
                               ((0.44, 1.09), (0.43, 1.15), (0.26, 1.295), (0.2, 1.30))], coll, bevel=0.015))
    else:                            # adjustable hold-open: notched ring, hex, lock screw
        s.append(cyl("hub", 0, 0, 0.49, 0.90, 0.74, coll, bevel=0.05))
        ring = cyl("ring", 0, 0, 0.89, 1.02, 0.70, coll, bevel=0)
        for i in range(8):
            a = math.radians(45 * i + 22.5)
            boolean(ring, cyl("n", 0.70 * math.cos(a), 0.70 * math.sin(a), 0.8, 1.2, 0.11, coll, bevel=0, n=24))
        s += [finish(ring, 0.025), cyl("seat", 0, 0, 1.01, 1.06, 0.46, coll, bevel=0.012),
              cyl("hex", 0, 0, 1.05, 1.25, 0.37, coll, bevel=0.035, n=6),
              cyl("hex dot", 0, 0, 1.248, 1.27, 0.07, coll, bevel=0.008)]
        s += screw("lock screw", 0.62, 0.56, 0.48, 0.17, coll, 0.14)
    for dx in (-1.11, 1.11):          # flange screws on the face toward the pivot
        for r, y1, m in ((0.20, 0.785, "arm"), (0.115, 0.775, "dark"), (0.075, 0.765, "arm")):
            ring = circ(dx, 0.70, r, 40)
            s.append(loft("fs", [[(x, y, zz) for x, zz in ring] for y in (0.85, y1)], coll, m, 0.012))
    return join(s, ("688F77" if hold_open else "688F95") + " Arm Shoe")


def build_pa_bracket(coll, part):
    """188F41 / 509F49 soffit bracket. Origin = shoe pivot, shoe flange at v = +1.0."""
    lip_v = 1.0                      # shoe flange back sits against the lip
    far = -3.8                       # soffit end, back at the frame stop (v = pivot - 3.8)
    pts = [(-2.0, far), (2.0, far), (2.0, far + 0.85), (1.30, far + 1.35), (1.30, lip_v + 0.17),
           (-1.30, lip_v + 0.17), (-1.30, far + 1.35), (-2.0, far + 0.85)]
    world = [(x, -v) for x, v in pts]
    plate = prism("soffit plate", world, 1.43, 1.56, coll, bevel=0.04)
    lip = box("lip", -1.425, 1.425, -(lip_v + 0.17), -lip_v, 0.30, 1.56, coll, bevel=0)
    boolean(plate, lip, 'UNION')
    for x in (-1.65, -1.05, 1.05, 1.65):
        boolean(plate, cyl("h", x, -(far + 0.42), 1.2, 1.8, 0.14, coll, bevel=0, n=32))
    boolean(plate, cyl("h", 0, -(far + 2.2), 1.2, 1.8, 0.14, coll, bevel=0, n=32))
    finish(plate, 0.025)
    parts = [plate]
    for x in (-0.62, 0.62):          # stiffening ribs on the underside
        rib = hull(circ(x, -(far + 0.9), 0.14, 24) + circ(x, -(lip_v - 0.55), 0.14, 24))
        parts.append(prism("rib", rib, 1.37, 1.45, coll, bevel=0.03))
    return join(parts, part + " PA Bracket")


# ---------------------------------------------------------------- scene
def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for d in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for x in list(d):
            if x.users == 0:
                d.remove(x)


def mirror_z(o):
    for v in o.data.vertices:
        v.co.z = -v.co.z
    o.data.flip_normals()


def rig(below):
    sc = bpy.context.scene
    coll = bpy.data.collections.new("Render Rig"); sc.collection.children.link(coll)
    w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.30, 0.31, 0.33, 1); bg.inputs[1].default_value = 0.8

    def sun(n, e, rot):
        l = bpy.data.lights.new(n, 'SUN'); l.energy = e
        o = bpy.data.objects.new(n, l); coll.objects.link(o); o.rotation_euler = [math.radians(a) for a in rot]
    if below:
        sun("Key", 2.3, (120, 0, 20)); sun("Fill", 1.0, (80, 0, -60)); sun("Top", 1.2, (40, 0, 25))
    else:
        sun("Key", 2.6, (45, 0, 25)); sun("Fill", 0.8, (70, 0, -60)); sun("Rim", 2.0, (-40, 0, 150))
    al = bpy.data.lights.new("Softbox", 'AREA'); al.energy = 20; al.shape = 'RECTANGLE'; al.size = 0.6; al.size_y = 0.25
    o = bpy.data.objects.new("Softbox", al); coll.objects.link(o); o.location = (-0.4, -0.6, -0.4 if below else 0.5)
    o.rotation_euler = (-Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()
    cam = bpy.data.cameras.new("Iso"); cam.type = 'ORTHO'
    co = bpy.data.objects.new("Iso", cam); coll.objects.link(co); sc.camera = co


def frame(elev):
    sc = bpy.context.scene; co = sc.camera
    co.rotation_euler = [math.radians(a) for a in (90 - elev, 0, 45)]
    bpy.context.view_layer.update()
    R = co.rotation_euler.to_matrix(); Ri = R.inverted()
    pts = [Ri @ (o.matrix_world @ v.co) for o in sc.objects if o.type == 'MESH' for v in o.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
    co.location = R @ Vector(((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mx[2] + 1.0))
    co.data.ortho_scale = max(mx[0] - mn[0], (mx[1] - mn[1]) * 4 / 3) * 1.10


def build(mount, arm, folder):
    cfg, a = MOUNTS[mount], ARMS[arm]
    name = f'{cfg["model"]}_{arm}'
    clear()
    sc = bpy.context.scene
    sc.unit_settings.system = 'IMPERIAL'; sc.unit_settings.length_unit = 'INCHES'
    MATS.clear()
    MATS.update(cover=mat("689 Aluminum", (0.62, 0.63, 0.65), 0.85, 0.42),
                groove=mat("689 Groove", (0.30, 0.31, 0.33), 0.85, 0.45),
                arm=mat("689 Aluminum Arm", (0.58, 0.59, 0.61), 0.9, 0.36),
                dark=mat("Recess", (0.05, 0.05, 0.055), 0.6, 0.5))

    def newcoll(n):
        c = bpy.data.collections.new(n); sc.collection.children.link(c); return c
    C_cov, C_arm = newcoll("DC8000 Cover (887F30)"), newcoll(f"Arm {arm}")

    cover = build_cover(C_cov)
    neck = cyl("Pinion Neck", cfg["P"][0], -PIN_V, -0.14, 0.13, 0.52, C_cov, bevel=0.04)
    main = build_main_arm(C_arm, arm)
    P, S, E = (Vector(cfg[k]) for k in ("P", "S", "E"))
    E = P + (E - P).normalized() * LA
    LF = (E - S).length
    fore = (build_forearm_ho if a["hold_open"] else build_forearm_std)(C_arm, LF)
    shoe = build_shoe(C_arm, a["hold_open"])
    bracket = build_pa_bracket(C_arm, a["pa_bracket"]) if mount == "parallel" else None
    if cfg["flip"]:
        for o in (cover, neck, main, fore, shoe):
            mirror_z(o)

    hx, hv = cfg["hinge"]
    hinge = bpy.data.objects.new("DOOR HINGE", None); C_cov.objects.link(hinge)
    hinge.location = (hx * IN, -hv * IN, 0)
    bpy.context.view_layer.update()
    if cfg["door"] == "closer":
        for o in (cover, neck):
            o.parent = hinge; o.matrix_parent_inverse = hinge.matrix_world.inverted()

    def swing(pt, t):
        dx, dv = pt.x - hx, pt.y - hv
        return Vector((hx + dx*math.cos(t) + dv*math.sin(t), hv - dx*math.sin(t) + dv*math.cos(t)))

    def place(o, pt, ang):
        o.location = (pt.x * IN, -pt.y * IN, 0); o.rotation_euler = (0, 0, ang)

    def pose(deg):
        prev = E.copy(); steps = max(1, int(deg // 3))
        for i in range(0, steps + 1):
            t = math.radians(deg * i / steps)
            p = swing(P, t) if cfg["door"] == "closer" else P
            s = swing(S, t) if cfg["door"] == "shoe" else S
            u = s - p; D = u.length; u.normalize()
            x = (LA*LA - LF*LF + D*D) / (2*D); h = math.sqrt(max(LA*LA - x*x, 0))
            n = Vector((-u.y, u.x))
            prev = min((p + u*x + n*h, p + u*x - n*h), key=lambda q: (q - prev).length)
        t = math.radians(deg)
        hinge.rotation_euler = (0, 0, t if cfg["door"] == "closer" else 0)
        place(main, p, math.atan2(-(prev.y - p.y), prev.x - p.x))
        place(fore, s, math.atan2(-(prev.y - s.y), prev.x - s.x))
        place(shoe, s, cfg["shoe_turn"] + (t if cfg["door"] == "shoe" else 0))
        if bracket:
            place(bracket, S, 0)
        bpy.context.view_layer.update()
        return prev

    pose(0)
    rig(cfg["elev"] < 0)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    os.makedirs(folder, exist_ok=True)
    return dict(name=name, pose=pose, elev=cfg["elev"], folder=folder, LF=LF)


def render(model, deg, samples=64, size=(1600, 1200)):
    sc = bpy.context.scene
    model["pose"](deg); frame(model["elev"])
    sc.cycles.samples = samples; sc.render.resolution_x, sc.render.resolution_y = size
    tag = "closed" if deg == 0 else f"open{deg}"
    sc.render.filepath = os.path.join(model["folder"], f'{model["name"]}_{tag}.png')
    bpy.ops.render.render(write_still=True)


def run_batch(jobs, folder, status, samples=64, size=(1600, 1200)):
    """Build, save and render each (mount, arm) in a Blender timer."""
    queue = list(jobs)

    def step():
        try:
            if not queue:
                status["status"] = "all done"; return None
            mount, arm = queue.pop(0)
            m = build(mount, arm, folder)
            for deg in (0, 90):
                render(m, deg, samples, size)
            m["pose"](0); frame(m["elev"])
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, m["name"] + ".blend"))
            status["status"] = f'done {m["name"]}, {len(queue)} left'
            return 0.5
        except Exception as e:
            import traceback
            status["status"] = "error " + traceback.format_exc()[-900:]
            return None
    status["status"] = "queued"
    bpy.app.timers.register(step, first_interval=0.5, persistent=True)
