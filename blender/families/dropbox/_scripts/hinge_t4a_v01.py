"""McKinney T4A3786 heavy weight, 4-1/2 and 5 x 4-1/2. Run inside Blender.
Templates 55331 (D .752, T .180, S 1-13/16) and 55332 (D .752, T .190, S 1-53/64).
Four bearings, stack reused from hinge_mp5_v01.py; hinge_lib.py unchanged."""
import bpy, bmesh, os, json, math
from mathutils import Vector
root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")
ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns)
IN = 0.0254
src = open(root + "/_scripts/hinge_batch_v01.py").read()
exec(src[src.index('JS = """'):src.index('st = bpy.app.driver_namespace')])
mp5 = open(root + "/_scripts/hinge_mp5_v01.py").read()
exec(mp5[mp5.index('def stack4'):mp5.index('ns["_stack"] = stack4')])
ns["_stack"] = stack4
def spec(H, T, S, a, b):
    return dict(ns["TA2714_45x45"], H=H, T=T, D=0.752, S=S,
                holes=list(zip((0.508, 0.508+a, 0.508+a+b, 0.508+2*a+b), (1.0, 0.375, 0.375, 1.0))))
JOBS = [("McKinney_T4A3786_Hinge4.5x4.5_NA_v01", spec(4.5, 0.180, 1+13/16, 1.125, 1.234)),
        ("McKinney_T4A3786_Hinge5x4.5_NA_v01", spec(5.0, 0.190, 1+53/64, 1.25, 1.484))]
st = bpy.app.driver_namespace; st["status"] = "queued"; st["report"] = {}
todo = list(JOBS)
def step():
    try:
        if not todo:
            st["status"] = "all done"; return None
        name, s = todo.pop(0); blend = f"{root}/{name}.blend"
        if os.path.exists(blend) or os.path.exists(f"{root}/{name}.js"):
            st["status"] = "exists " + name; return None
        st["report"][name] = ns["build"](s)
        balls = sorted((o for o in bpy.data.objects if o.name.startswith("Ball")),
                       key=lambda o: -sum(v.co.z for v in o.data.vertices) / len(o.data.vertices))
        for i, o in enumerate(balls): o.name = "tmp%d" % i
        for i, o in enumerate(balls): o.name = "Bearing %d" % (i + 1)
        cams = ns["scene_setup"](s["H"]); sc = bpy.context.scene
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        export_js(name, s, "US26D")
        for cam, tag in zip(cams, ("iso", "front")):
            sc.camera = cam; sc.render.filepath = f"{root}/renders/{name}_{tag}.png"
            bpy.ops.render.render(write_still=True)
        sc.camera = cams[0]; bpy.ops.wm.save_mainfile()
        st["status"] = "done " + name
        return 0.5
    except Exception as e:
        st["status"] = "error " + repr(e); return None
bpy.app.timers.register(step, first_interval=1)
