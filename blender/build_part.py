"""Entry point.  blender -b --factory-startup -P build_part.py -- job.json outdir
or (bpy module) python build_part.py job.json outdir
job.json: {"family": "hinge_5k", "spec": "...", "part_number": "...", "finish": "US26D", "name": "MFR_Series_Part_Hand_v01"}"""
import sys, os, json, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import obm_core

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
job = json.load(open(argv[0]))
outdir = argv[1]
obm_core.reset()
fam = importlib.import_module("families." + job["family"])
manifest = fam.build(job)
manifest["job"] = job
glb = obm_core.export(outdir, job["name"], manifest)
print("OBM_OK " + glb)
