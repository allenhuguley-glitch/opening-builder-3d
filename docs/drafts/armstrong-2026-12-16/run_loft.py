import bpy, math, sys
from mathutils import Vector
F = "/Users/allenhuguley/Documents/Claude Master/Projects/Corbin Russwin Mortise Levers/armstrong_loft/"
FINAL = "--final" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(F + "armstrong_spec.py").read())
setup_scene(center=(-1.6, -1.3, -0.2), ortho=6.8)
sc = bpy.context.scene; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = -0.7
m = finish("26D"); rose(m, dia=2.25, th=0.36, name="A Rose")
s = dict(SPEC); s["material"] = m.name
dims = build_lever(s); print("DIMS", [round(d,3) for d in dims])
bpy.ops.wm.save_as_mainfile(filepath=F + "CorbinRusswin_ML2000_ArmstrongLever_LH_loft_v01.blend")
render_checks(F, "Armstrong", final=FINAL, views=("iso", "ref", "plan", "front"))
