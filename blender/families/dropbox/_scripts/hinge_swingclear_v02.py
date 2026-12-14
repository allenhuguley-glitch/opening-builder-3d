"""McKinney swing clear: TA2895 v02 and T4A3795 v01, both sizes. Run inside Blender.
Templates 55353, 55354 (TA2895), 55358 (T4A3795 5 in), 55359 (T4B3795 4-1/2 in, used for T4A3795 4-1/2).
v02 change: 1-37/64 is measured to the jamb leaf inner face, so fa = CL (v01 was 1/32 off).
Axes as v01. Bend radius, neck shape, set screw, knuckles, bearings and pin are estimates."""
import bpy, bmesh, os, json, math
from mathutils import Vector, Matrix
root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")
ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns)
IN = 0.0254
src = open(root + "/_scripts/hinge_batch_v01.py").read()
exec(src[src.index('JS = """'):src.index('st = bpy.app.driver_namespace')])
prism, rev, boo, obj, mat = (ns[k] for k in ("_prism", "_revolve", "_bool", "_obj", "_mat"))
CL = -(1 + 37/64)          # door/jamb gap centerline
BR = 0.20                  # outside bend radius (estimate)
NK = -0.62                 # flat part ends, neck to barrel starts

def arc(cx, cy, r, a0, a1, n=12):
    return [(cx + r*math.cos(math.radians(a0 + (a1-a0)*i/n)), cy + r*math.sin(math.radians(a0 + (a1-a0)*i/n)))
            for i in range(n+1)]

def bent(a, c, end):            # L section: vertical u[a,a+T] from v=-2, flat v[c,c+T] out to NK
    b, d, ri = a + T, c + T, BR - T
    return ([(a, -end), (b, -end)] + arc(b + ri, c - ri, ri, 180, 90) + [(NK, c), (NK, d)]
            + arc(a + BR, d - BR, BR, 90, 180))

def build(S, J):
    global T
    T, R, RP, H = S["T"], S["D"]/2, S["pin_r"], S["H"]
    RI = RP + 0.003
    end = J["end"]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    steel = mat("US26D", (0.55, 0.56, 0.58), 0.36); brg = mat("Bearing", (0.80, 0.81, 0.82), 0.22)
    seg = ns["_stack"](S); gap = 0.006
    def tube(a, b, c=0.012):
        return rev([(RI, a), (R-c, a), (R, a+c), (R, b-c), (R-c, b), (RI, b)], "k", steel)
    fa, da = CL, CL - S["gap"] - T        # frame and door vertical parts
    fc, dc = J["fc"], -T                      # flat parts
    necks = {"F": [(NK-0.02, fc), (-0.45, fc), (-0.105, -0.268), (-0.268, -0.10), (-0.45, fc+T), (NK-0.02, fc+T)],
             "D": [(NK-0.02, dc), (-0.36, dc), (-0.272, -0.104), (-0.23, 0.17), (-0.45, 0.0), (NK-0.02, 0.0)]}
    def leaf(kind, a, c, face, into, name):
        plate = prism(bent(a, c, end), -H/2, H/2, steel, name)
        for k, z0, z1 in seg:
            if k != kind:
                continue
            boo(plate, prism(necks[kind], z0+gap, z1-gap, steel), 'UNION')
            boo(plate, tube(z0+gap, z1-gap), 'UNION')
        r0, r1 = S["csink"]/2, S["drill"]/2
        t41 = math.tan(math.radians(41)); dep = (r0-r1)/t41
        for top, off in J["holes"]:
            cut = rev([(0.0005, -0.05), (r0+0.05*t41, -0.05), (r0, 0), (r1, dep), (r1, T+0.05), (0.0005, T+0.05)],
                      "h", steel, 64)
            cut.data.transform(Vector((0, 0, 1)).rotation_difference(Vector((into, 0, 0))).to_matrix().to_4x4())
            cut.data.transform(Matrix.Translation((face*IN, (-end+off)*IN, (H/2-top)*IN)))
            boo(plate, cut, 'DIFFERENCE')
        return plate
    frame = leaf("F", fa, fc, fa, 1, "Frame Leaf")
    door = leaf("D", da, dc, da + T, -1, "Door Leaf")
    door.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))   # closed -> open 180
    for n, (k, z0, z1) in enumerate([q for q in seg if q[0] == "B"]):
        a, b, ro = z0+gap, z1-gap, R-0.004
        rev([(RI, a), (ro-0.012, a), (ro, a+0.012), (ro, a+0.05), (ro-0.012, a+0.058), (ro, a+0.066),
             (ro, b-0.066), (ro-0.012, b-0.058), (ro, b-0.05), (ro, b-0.012), (ro-0.012, b), (RI, b)],
            "Bearing %d" % (n+1), brg)
    h = H/2; rh = R-0.008; rs = R-0.034
    pin = rev([(0.0005, -h+0.02), (RP, -h+0.02), (RP, h), (rs, h), (rs, h+0.022), (rh, h+0.028),
               (rh, h+0.12), (R-0.04, h+0.14), (0.0005, h+0.14)], "Pin", steel)
    rev([(0.0005, -h-0.13), (R-0.04, -h-0.13), (rh, -h-0.11), (rh, -h-0.026), (rs, -h-0.022),
         (rs, -h), (RP+0.004, -h), (RP+0.004, -h+0.019), (0.0005, -h+0.019)], "Bottom Plug", steel)
    # NRP set screw, center frame knuckle, covered by the door leaf when closed
    ang = math.radians(185); u = Vector((math.cos(ang), math.sin(ang), 0))
    q = Vector((0, 0, 1)).rotation_difference(u).to_matrix().to_4x4()
    cut = rev([(0.0005, RI-0.05), (0.072, RI-0.05), (0.072, R+0.05), (0.0005, R+0.05)], "c", steel, 48)
    cut.data.transform(q); boo(frame, cut, 'DIFFERENCE')
    boo(pin, rev([(RP-0.025, -0.08), (RP+0.05, -0.08), (RP+0.05, 0.08), (RP-0.025, 0.08)], "g", steel), 'DIFFERENCE')
    rin, rout = RP-0.022, R-0.008
    scr = rev([(0.0005, rin), (0.06, rin), (0.07, rin+0.012), (0.07, rout-0.01), (0.06, rout), (0.0005, rout)],
              "NRP Set Screw", steel, 48)
    boo(scr, prism([(0.036*math.cos(i*math.pi/3), 0.036*math.sin(i*math.pi/3)) for i in range(6)],
                   rout-0.07, rout+0.05, steel), 'DIFFERENCE')
    scr.data.transform(q)
    rep = {}
    for o in bpy.context.scene.collection.objects:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(30)
        for f in bm.faces:
            f.smooth = True; f.material_index = 0
        rep[o.name] = sum(1 for e in bm.edges if not e.is_manifold)
        bm.to_mesh(o.data); bm.free()
    return rep

def camera(name, rot, scale):
    c = bpy.data.cameras.new(name); c.type = 'ORTHO'; c.ortho_scale = scale*IN
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
    o.location = o.rotation_euler.to_matrix() @ Vector((0, 0, 1.0))
    return o

def holes(a, b):
    return list(zip((0.508, 0.508+a, 0.508+a+b, 0.508+2*a+b), (1.0, 0.375, 0.375, 1.0)))

mp5 = open(root + "/_scripts/hinge_mp5_v01.py").read()
exec(mp5[mp5.index('def stack4'):mp5.index('ns["_stack"] = stack4')])
std_stack = ns["_stack"]

def job(name, H, T, D, gap, pin_r, a, b, end, fc, heavy):
    S = dict(name=name, H=H, W=4.5, T=T, D=D, gap=gap, pin_r=pin_r, bearings=True, csink=0.44, drill=0.255)
    return name, S, dict(end=end, fc=fc, holes=holes(a, b), heavy=heavy)

JOBS = [
    job("McKinney_TA2895_Hinge4.5x4.5_NA_v02", 4.5, .134, .585, 1/16, .165, 1.125, 1.234, 2.0, -.312, False),
    job("McKinney_TA2895_Hinge5x4.5_NA_v02", 5.0, .146, .648, 1/16, .18, 1.25, 1.484, 2.0, -.312, False),
    job("McKinney_T4A3795_Hinge4.5x4.5_NA_v01", 4.5, .180, .752, 3/32, .165, 1.125, 1.234, 2.125, -.437, True),
    job("McKinney_T4A3795_Hinge5x4.5_NA_v01", 5.0, .190, .752, 3/32, .165, 1.25, 1.484, 2.125, -.437, True),
]
st = bpy.app.driver_namespace; st["status"] = "queued"; st["report"] = {}
todo = list(JOBS)

def fit(cam, sc):
    bpy.context.view_layer.update()
    R = cam.rotation_euler.to_matrix(); inv = R.inverted()
    pts = [inv @ (o.matrix_world @ Vector(c)) for o in sc.objects
           if o.type == 'MESH' and len(o.data.polygons) > 10 and max(o.dimensions) < 0.3 for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]
    cam.location = R @ Vector(((min(xs)+max(xs))/2, (min(ys)+max(ys))/2, 1.0))
    cam.data.ortho_scale = max(max(xs)-min(xs), (max(ys)-min(ys))*sc.render.resolution_x/sc.render.resolution_y)*1.12

def step():
    try:
        if not todo:
            st["status"] = "all done"; return None
        name, S, J = todo.pop(0); blend = f"{root}/{name}.blend"
        if os.path.exists(blend) or os.path.exists(f"{root}/{name}.js"):
            st["status"] = "exists " + name; return None
        ns["_stack"] = stack4 if J["heavy"] else std_stack
        st["report"][name] = build(S, J)
        H = S["H"]; ns["scene_setup"](H); sc = bpy.context.scene
        iso = camera("Iso S", (60, 0, -50), 8.2); top = camera("Plan", (0, 0, 0), 5.0)
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        export_js(name, S, "US26D")
        door = bpy.data.objects["Door Leaf"]
        for cam, tag, turn in ((iso, "iso", 0), (top, "plan_open", 0), (top, "plan_closed", math.pi), (iso, "iso_90", math.pi/2)):
            door.rotation_euler.z = turn; sc.camera = cam
            if cam == iso:
                fit(cam, sc)
            sc.render.filepath = f"{root}/renders/{name}_{tag}.png"
            bpy.ops.render.render(write_still=True)
        door.rotation_euler.z = 0; sc.camera = iso; bpy.ops.wm.save_mainfile()
        st["status"] = "done " + name
        return 0.5
    except Exception:
        import traceback; st["status"] = "error " + traceback.format_exc(); return None
bpy.app.timers.register(step, first_interval=1)
