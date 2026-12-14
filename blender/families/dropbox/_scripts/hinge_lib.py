"""5-knuckle full mortise hinge builder for Blender. All sizes in inches.
Use:  ns={}; exec(open(path).read(), ns)
      ns["run_batch"]([spec, ...], folder, bpy.app.driver_namespace)
run_batch EMPTIES the open scene: save the user's work first."""
import bpy, bmesh, math, os
from mathutils import Vector
IN = 0.0254

# One dict per size. Copy and change data from that size's template.
TA2714_45x45 = dict(
    name="TA2714_4.5x4.5", H=4.5, W=4.5, T=0.134, D=0.603, S=1.90625, gap=1/32,
    pin_r=0.165, bearings=True,
    # (distance from top end, distance in from outer leaf edge), one leaf
    holes=[(0.508, 1.0), (1.633, 0.375), (2.867, 0.375), (3.992, 1.0)],
    csink=0.44, drill=0.255)

def _mat(name, col, rough):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = 1
    b.inputs["Roughness"].default_value = rough
    return m

def _obj(name, bm, m):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.scale(bm, vec=(IN, IN, IN), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o

def _prism(pts, z0, z1, m, name="p"):
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in pts]
    b = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((a[i], a[j], b[j], b[i]))
    return _obj(name, bm, m)

def _revolve(profile, name, m, seg=96):
    bm = bmesh.new()
    rings = [[bm.verts.new((r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), z))
              for i in range(seg)] for r, z in profile]
    for k in range(len(profile)):
        a, b = rings[k], rings[(k+1) % len(profile)]
        for i in range(seg):
            bm.faces.new((a[i], a[(i+1) % seg], b[(i+1) % seg], b[i]))
    return _obj(name, bm, m)

def _bool(base, other, op):
    md = base.modifiers.new("b", 'BOOLEAN')
    md.operation, md.solver, md.object = op, 'EXACT', other
    bpy.context.view_layer.objects.active = base
    bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(other, do_unlink=True)

def _stack(s):
    """Knuckle segments top to bottom. F = frame leaf, D = door leaf, B = bearing."""
    H = s["H"]; k = H / 4.5
    if s["bearings"]:   # measured from the TA2714 catalog photo
        L = [0.85, 0.645, 0.31, 0.89, 0.31, 0.645, 0.85]; kinds = "FDBFBDF"
        L = [v*k for v in L]
    else:               # equal knuckles: estimate
        L = [H/5]*5; kinds = "FDFDF"
    z = H/2; seg = []
    for length, kind in zip(L, kinds):
        seg.append((kind, z-length, z)); z -= length
    return seg

def build(s):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    H, W, T, G = s["H"], s["W"], s["T"], s["gap"]
    R = s["D"]/2; RP = s["pin_r"]; RI = RP + 0.003; NECK = W/2 - s["S"]
    steel = _mat("US26D", (0.55, 0.56, 0.58), 0.36)
    brg = _mat("Bearing", (0.80, 0.81, 0.82), 0.22)
    seg = _stack(s); gap = 0.006

    def tube(a, b, c=0.012):
        return _revolve([(RI, a), (R-c, a), (R, a+c), (R, b-c), (R-c, b), (RI, b)], "k", steel)

    def leaf(kind, sx, name):
        plate = _prism([(sx*NECK, G), (sx*W/2, G), (sx*W/2, G+T), (sx*NECK, G+T)],
                       -H/2, H/2, steel, name)
        for k, z0, z1 in seg:
            if k != kind:
                continue
            a, b = z0+gap, z1-gap
            xm = 0.713*R
            neck = _prism([(sx*(NECK+0.01), G), (sx*(NECK+0.01), G+T), (sx*NECK, G+T),
                           (sx*xm, math.sqrt(R*R-xm*xm)-0.004), (sx*0.53*R, 0.33*R),
                           (sx*0.70*R, G)], a, b, steel)
            _bool(plate, neck, 'UNION')
            _bool(plate, tube(a, b), 'UNION')
        r0, r1 = s["csink"]/2, s["drill"]/2
        t41 = math.tan(math.radians(41)); dep = (r0-r1)/t41
        for top, off in s["holes"]:
            x, zz, n = sx*(W/2-off), H/2-top, 64
            prof = [(G-0.05, r0+0.05*t41), (G, r0), (G+dep, r1), (G+T+0.05, r1)]
            bm = bmesh.new()
            rings = [[bm.verts.new((x+r*math.cos(2*math.pi*i/n), y, zz+r*math.sin(2*math.pi*i/n)))
                      for i in range(n)] for y, r in prof]
            for j in range(len(prof)-1):
                for i in range(n):
                    bm.faces.new((rings[j][i], rings[j][(i+1) % n], rings[j+1][(i+1) % n], rings[j+1][i]))
            bm.faces.new(rings[0]); bm.faces.new(rings[-1])
            _bool(plate, _obj("h", bm, steel), 'DIFFERENCE')
        return plate

    leaf("F", 1, "Frame Leaf")
    leaf("D", -1, "Door Leaf")
    for n, (k, z0, z1) in enumerate([q for q in seg if q[0] == "B"]):
        a, b, ro = z0+gap, z1-gap, R-0.004
        _revolve([(RI, a), (ro-0.012, a), (ro, a+0.012), (ro, a+0.05), (ro-0.012, a+0.058),
                  (ro, a+0.066), (ro, b-0.066), (ro-0.012, b-0.058), (ro, b-0.05),
                  (ro, b-0.012), (ro-0.012, b), (RI, b)],
                 "Ball Bearing " + ("Upper" if n == 0 else "Lower"), brg)
    h = H/2; rh = R-0.008; rs = R-0.034
    _revolve([(0.0005, -h+0.02), (RP, -h+0.02), (RP, h), (rs, h), (rs, h+0.022), (rh, h+0.028),
              (rh, h+0.12), (R-0.04, h+0.14), (0.0005, h+0.14)], "Pin", steel)
    _revolve([(0.0005, -h-0.13), (R-0.04, -h-0.13), (rh, -h-0.11), (rh, -h-0.026), (rs, -h-0.022),
              (rs, -h), (RP+0.004, -h), (RP+0.004, -h+0.019), (0.0005, -h+0.019)], "Bottom Plug", steel)

    report = {}
    for o in bpy.context.scene.collection.objects:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(30)
        for f in bm.faces:
            f.smooth = True; f.material_index = 0
        bm.to_mesh(o.data)
        report[o.name] = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
    bpy.context.view_layer.update()
    return {o.name: (report[o.name], [round(d/IN, 3) for d in o.dimensions])
            for o in bpy.context.scene.collection.objects}

def scene_setup(H):
    sc = bpy.context.scene
    sc.unit_settings.system = 'IMPERIAL'; sc.unit_settings.length_unit = 'INCHES'
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.18, 0.19, 0.20, 1); bg.inputs[1].default_value = 0.8

    def link(name, data):
        o = bpy.data.objects.new(name, data); sc.collection.objects.link(o); return o
    for name, energy, rot in (("Key", 3.0, (50, 0, 30)), ("Fill", 0.8, (70, 0, -50)), ("Rim", 2.5, (45, 0, 150))):
        l = bpy.data.lights.new(name, 'SUN'); l.energy = energy
        link(name, l).rotation_euler = [math.radians(a) for a in rot]
    a = bpy.data.lights.new("Softbox", 'AREA'); a.shape = 'RECTANGLE'; a.size, a.size_y = 0.5, 0.3; a.energy = 6
    o = link("Softbox", a); o.location = (-0.25, -0.5, 0.3)
    o.rotation_euler = (-o.location).to_track_quat('-Z', 'Y').to_euler()
    cams = []
    for name, rot, scale in (("Iso", (54.7356, 0, 45), 1.82*H), ("Front", (90, 0, 0), 1.52*H)):
        c = bpy.data.cameras.new(name); c.type = 'ORTHO'; c.ortho_scale = scale*IN
        o = link(name, c); o.rotation_euler = [math.radians(x) for x in rot]
        o.location = o.rotation_euler.to_matrix() @ Vector((0, 0, 1.0)); cams.append(o)
    sc.render.engine = 'CYCLES'
    try:
        p = bpy.context.preferences.addons['cycles'].preferences; p.get_devices()
        if any(d.use and d.type != 'CPU' for d in p.devices):
            sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.cycles.samples = 48; sc.render.resolution_x, sc.render.resolution_y = 1200, 900
    sc.view_settings.view_transform = 'AgX'
    return cams

def run_batch(specs, folder, status):
    """Queue builds and renders. Poll status['status'] until 'all done'. Skips existing .blend files."""
    todo = list(specs); status["status"] = "queued"

    def step():
        try:
            if not todo:
                status["status"] = "all done"; return None
            s = todo.pop(0); out = os.path.join(folder, s["name"]); os.makedirs(out, exist_ok=True)
            blend = os.path.join(out, s["name"] + ".blend")
            if not os.path.exists(blend):
                status[s["name"]] = build(s)
                sc = bpy.context.scene
                for cam, tag in zip(scene_setup(s["H"]), ("iso", "front")):
                    sc.camera = cam
                    sc.render.filepath = os.path.join(out, "%s_%s.png" % (s["name"], tag))
                    bpy.ops.render.render(write_still=True)
                sc.camera = bpy.data.objects["Iso"]
                bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
            status["status"] = "done %s, %d left" % (s["name"], len(todo))
            return 0.5
        except Exception as e:
            status["status"] = "error " + str(e); return None
    bpy.app.timers.register(step, first_interval=1)
