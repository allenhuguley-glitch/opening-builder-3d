import bpy, math, sys
F = "/Users/allenhuguley/Documents/Claude Master/Projects/Corbin Russwin Mortise Levers/armstrong_loft/"
FINAL = "--final" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open(F + "armstrong_extrude.py").read())
exec(open(BUILDER + "lever_loft.py").read())
setup_scene(center=(-1.6, -1.3, -0.3), ortho=6.8)
sc = bpy.context.scene; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = -0.7
m = finish("26D"); rose(m, dia=2.25, th=0.36, name="A Rose")
lev = build(m)
vs = [v.co for v in lev.data.vertices]; print("DIMS", [round((max(c[i] for c in vs)-min(c[i] for c in vs))/IN,3) for i in range(3)], "faces", len(lev.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=F + "CorbinRusswin_ML2000_ArmstrongLever_LH_ext_v01.blend")
import os; os.makedirs(F + "ext/", exist_ok=True)
render_checks(F + "ext/", "Armstrong", final=FINAL, views=("iso", "ref", "plan", "front"))
