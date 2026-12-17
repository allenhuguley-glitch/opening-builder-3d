import sys, os, math
REPO = "/home/claude/opening-builder-3d/blender"
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "families"))
import bpy, obm_core
from obm_core import IN
out = sys.argv[1]; samples = int(sys.argv[2]) if len(sys.argv) > 2 else 48
os.makedirs(out, exist_ok=True)
obm_core.reset()
import importlib; lp = importlib.import_module("lever_photo")
g = lp.build({"lever": "curved_sweep"})
# a plain door-face backdrop strip is left out; lever only
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.31, 0.33, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
def sun(name, e, rot):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = e; o = bpy.data.objects.new(name, l); o.rotation_euler = [math.radians(a) for a in rot]
    sc.collection.objects.link(o)
sun("Key", 2.2, (50, 10, -30)); sun("Fill", 0.8, (60, 0, 140)); sun("Rim", 2.5, (-40, 0, 200))
al = bpy.data.lights.new("Softbox", 'AREA'); al.energy = 30; al.size = 0.5
ao = bpy.data.objects.new("Softbox", al); ao.location = (0.05, -0.4, 0.3); ao.rotation_euler = (math.radians(55), 0, 0); sc.collection.objects.link(ao)
cam = bpy.data.cameras.new("C"); cam.type = 'ORTHO'; co = bpy.data.objects.new("C", cam); sc.collection.objects.link(co); sc.camera = co
cx = 2.25
views = {
    "front": ((cx, -20, 0), (90, 0, 0), 6.6),
    "top":   ((cx, -1.4, 20), (0, 0, 0), 6.6),
    "end":   ((20, -1.4, 0), (90, 0, 90), 4.4),
    "iso":   None,
    "photo": "photo",
}
for name, v in views.items():
    if v == "photo":
        import mathutils
        a = math.radians(lp.SPECS["curved_sweep"]["view_az"])
        d = mathutils.Vector((math.sin(a), math.cos(a), 0))
        right = mathutils.Vector((math.cos(a), -math.sin(a), 0))
        target = right * (2.5 * IN)
        co.location = target - d * 0.6
        co.rotation_euler = mathutils.Matrix((right, (0, 0, 1), -d)).transposed().to_euler(); cam.ortho_scale = 6.6 * IN
    elif v is None:
        # isometric from the front, above and beyond the tip
        import mathutils
        target = mathutils.Vector((cx * IN, -1.4 * IN, 0))
        d = mathutils.Vector((1, -1, 0.8)).normalized()
        co.location = target + d * 0.6
        co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.ortho_scale = 7.2 * IN
    else:
        loc, rot, s = v
        co.location = [c * IN for c in loc]; co.rotation_euler = [math.radians(a) for a in rot]; cam.ortho_scale = s * IN
    sc.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
# dimensions
import numpy as np
vs = np.array([v.co[:] for v in g.data.vertices]) / IN
print("X", vs[:, 0].min(), vs[:, 0].max(), "Y", vs[:, 1].min(), vs[:, 1].max(), "Z", vs[:, 2].min(), vs[:, 2].max(), "verts", len(vs))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "lever.blend"))
