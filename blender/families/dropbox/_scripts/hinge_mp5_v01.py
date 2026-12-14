"""MacPro MPB68 / MPB99 5 x 4-1/2 heavy weight, plain and NRP. Run inside Blender.
Uses hinge_lib.py unchanged; overrides the knuckle stack (4 bearings) and adds NRP.
Template 55434: holes, D .752, T .190, S 1-53/64. NRP screw size/position are estimates."""
import bpy, bmesh, os, json, math
from mathutils import Matrix, Vector
root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")
ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns)
IN = 0.0254
src = open(root + "/_scripts/hinge_batch_v01.py").read()
exec(src[src.index('JS = """'):src.index('st = bpy.app.driver_namespace')])

def stack4(s):  # F B D B F B D B F; knuckle = 3 x bearing (from cut sheet photo)
    b = s["H"] / 19; z = s["H"] / 2; seg = []
    for kind in "FBDBFBDBF":
        n = b if kind == "B" else 3 * b
        seg.append((kind, z - n, z)); z -= n
    return seg
ns["_stack"] = stack4

SPEC = dict(ns["TA2714_45x45"], H=5.0, W=4.5, T=0.190, D=0.752, S=1 + 53/64,
            holes=[(0.508, 1.0), (1.758, 0.375), (3.242, 0.375), (4.492, 1.0)])
ANG = math.radians(-20)   # set screw direction: from frame leaf plane toward screw face

def clean(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(30)
    for f in bm.faces:
        f.smooth = True; f.material_index = 0
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    bm.to_mesh(o.data); bm.free(); return bad

def radial(o):  # turn a Z-axis part to point out along the screw direction
    u = Vector((math.cos(ANG), math.sin(ANG), 0))
    o.data.transform(Vector((0, 0, 1)).rotation_difference(u).to_matrix().to_4x4())
    return o

def add_nrp():
    O = bpy.data.objects; frame, pin = O["Frame Leaf"], O["Pin"]
    R, RP = SPEC["D"]/2, SPEC["pin_r"]; m = frame.data.materials[0]
    rin, rout = RP - 0.022, R - 0.008
    cut = radial(ns["_revolve"]([(0.0005, ns_ri - 0.05), (0.072, ns_ri - 0.05), (0.072, R + 0.05), (0.0005, R + 0.05)], "c", m, 48))
    ns["_bool"](frame, cut, 'DIFFERENCE')
    groove = ns["_revolve"]([(RP - 0.025, -0.08), (RP + 0.05, -0.08), (RP + 0.05, 0.08), (RP - 0.025, 0.08)], "g", m)
    ns["_bool"](pin, groove, 'DIFFERENCE')
    scr = ns["_revolve"]([(0.0005, rin), (0.06, rin), (0.07, rin + 0.012), (0.07, rout - 0.01),
                          (0.06, rout), (0.0005, rout)], "NRP Set Screw", m, 48)
    hexpts = [(0.036*math.cos(i*math.pi/3), 0.036*math.sin(i*math.pi/3)) for i in range(6)]
    ns["_bool"](scr, ns["_prism"](hexpts, rout - 0.07, rout + 0.05, m), 'DIFFERENCE')
    radial(scr)
    return {o.name: clean(o) for o in (frame, pin, scr)}
ns_ri = SPEC["pin_r"] + 0.003

JOBS = [(f"McKinney_{mod}_Hinge5x4.5{'NRP' if nrp else ''}_NA_v01", fin, nrp)
        for mod, fin in (("MPB68", "US26D"), ("MPB99", "US32D")) for nrp in (False, True)]

st = bpy.app.driver_namespace; st["status"] = "queued"; st["report"] = {}
todo = list(JOBS)
def step():
    try:
        if not todo:
            st["status"] = "all done"; return None
        name, finish, nrp = todo.pop(0); blend = f"{root}/{name}.blend"
        if os.path.exists(blend) or os.path.exists(f"{root}/{name}.js"):
            st["status"] = "exists " + name; return None
        rep = ns["build"](SPEC)
        balls = sorted((o for o in bpy.data.objects if o.name.startswith("Ball")),
                       key=lambda o: -sum(v.co.z for v in o.data.vertices) / len(o.data.vertices))
        for i, o in enumerate(balls):
            o.name = "tmp%d" % i
        for i, o in enumerate(balls):
            o.name = "Ball Bearing %d" % (i + 1)
        if nrp:
            rep["nrp_nonmanifold"] = add_nrp()
        st["report"][name] = rep
        cams = ns["scene_setup"](SPEC["H"])
        if finish == "US32D":
            m = ns["_mat"]("US32D", (0.62, 0.61, 0.58), 0.44)
            for o in bpy.context.scene.collection.objects:
                if o.type == 'MESH' and not o.name.startswith("Ball"):
                    o.data.materials[0] = m
        sc = bpy.context.scene
        shots = list(zip(cams, ("iso", "front")))
        if nrp:
            c = bpy.data.cameras.new("NRP"); c.type = 'ORTHO'; c.ortho_scale = 2.0*IN
            cam = bpy.data.objects.new("NRP", c); sc.collection.objects.link(cam)
            cam.rotation_euler = [math.radians(a) for a in (78, 0, 40)]
            cam.location = cam.rotation_euler.to_matrix() @ Vector((0, 0, 1.0))
            shots.append((cam, "nrp"))
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        export_js(name, SPEC, finish)
        for cam, tag in shots:
            sc.camera = cam; sc.render.filepath = f"{root}/renders/{name}_{tag}.png"
            bpy.ops.render.render(write_still=True)
        sc.camera = cams[0]; bpy.ops.wm.save_mainfile()
        st["status"] = "done " + name
        return 0.5
    except Exception as e:
        st["status"] = "error " + repr(e); return None
bpy.app.timers.register(step, first_interval=1)
