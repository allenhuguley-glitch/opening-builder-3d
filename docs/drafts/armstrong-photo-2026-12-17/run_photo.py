import bpy, math, sys, os
from mathutils import Vector
F = "/Users/allenhuguley/Documents/Claude Master/Projects/Corbin Russwin Mortise Levers/armstrong_loft/"
FINAL = "--final" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(F + "armstrong_photo.py").read()); exec(open(BUILDER + "lever_loft.py").read())
setup_scene(center=(-1.6, -1.3, 0), ortho=6.8)
sc = bpy.context.scene; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = -0.7
m = finish("26D"); rose(m, dia=2.25, th=0.36, name="A Rose")
lev = build(m)
vs = [v.co for v in lev.data.vertices]
print("DIMS", [round((max(c[i] for c in vs)-min(c[i] for c in vs))/IN,3) for i in range(3)], "miny", round(min(c[1] for c in vs)/IN,3))
bpy.ops.wm.save_as_mainfile(filepath=F + "CorbinRusswin_ML2000_ArmstrongLever_LH_photo_v01.blend")
os.makedirs(F + "photo/", exist_ok=True)
# camera like the person's photo: in front of the door, above the lever, looking at the hub area
cd = bpy.data.cameras.new("pc"); cd.lens = 55
pc = bpy.data.objects.new("Photo Cam", cd); sc.collection.objects.link(pc)
pc.location = Vector((-0.6, -13.0, 8.0)) * IN; tgt = Vector((-1.7, -1.4, -0.1)) * IN
pc.rotation_euler = (tgt - pc.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = pc; sc.cycles.samples = 128 if FINAL else 32; sc.render.resolution_percentage = 100 if FINAL else 50
sc.render.filepath = F + "photo/photo_angle.png"; bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(pc); sc.camera = bpy.data.objects["Iso Cam"]
render_checks(F + "photo/", "Armstrong", final=FINAL, views=("iso", "plan", "front"))
