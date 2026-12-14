"""MacPro MPB79 4-1/2 NRP. Run inside Blender. Standard weight geometry from hinge_lib.py
(template 55432: D .612); NRP and render steps reused from hinge_mp5_v01.py."""
import bpy, bmesh, os, json, math
from mathutils import Matrix, Vector
root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")
ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns)
IN = 0.0254
src = open(root + "/_scripts/hinge_batch_v01.py").read()
exec(src[src.index('JS = """'):src.index('st = bpy.app.driver_namespace')])
mp5 = open(root + "/_scripts/hinge_mp5_v01.py").read()
SPEC = dict(ns["TA2714_45x45"], D=0.612)
exec(mp5[mp5.index('ANG = math.radians'):mp5.index('JOBS = [')])
JOBS = [("McKinney_MPB79_Hinge4.5x4.5NRP_NA_v01", "US26D", True)]
exec(mp5[mp5.rindex('st = bpy.app.driver_namespace'):])
