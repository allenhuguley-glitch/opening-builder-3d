"""Entry point.  blender -b --factory-startup -P build_part.py -- job.json outdir
or (bpy module) python build_part.py job.json outdir
job.json: {"family": "hinge_5k", "spec": "...", "part_number": "...", "finish": "US26D", "name": "MFR_Series_Part_Hand_v01"}"""
import sys, os, json, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import obm_core, obm_define

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
job = json.load(open(argv[0]))
outdir = argv[1]
obm_core.reset()
# A family with an active part definition is built from that data by the one builder (obm_define);
# the rest still use their family script until their definition is proven (prove_definitions.py).
# An approved newer version travels inside the job ("definition"); otherwise the bundled file is used.
defn = job.get("definition") or obm_define.load(job["family"])
if defn and defn.get("status") == "active":
    manifest = obm_define.build(job, defn)
    manifest["built_from"] = f"definition {job['family']} v{defn.get('version', 1)}"
elif job.get("family_script"):
    # an approved fix from Check this part: the complete family script, kept with the program's versions
    import importlib.util
    path = os.path.join(outdir, "_family_" + job["family"] + ".py")
    os.makedirs(outdir, exist_ok=True)
    open(path, "w").write(job["family_script"])
    spec = importlib.util.spec_from_file_location("families._fixed_" + job["family"], path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    manifest = mod.build(job)
    manifest["built_from"] = f"fixed script families/{job['family']}.py (Check this part)"
else:
    manifest = importlib.import_module("families." + job["family"]).build(job)
    manifest["built_from"] = f"script families/{job['family']}.py"
if job.get("doc_source"):
    manifest["source"] = job["doc_source"]
if job.get("doc_estimates") is not None:
    manifest["estimates"] = list(dict.fromkeys(list(manifest.get("estimates", [])) + list(job["doc_estimates"])))
manifest["job"] = job
glb = obm_core.export(outdir, job["name"], manifest)
print("OBM_OK " + glb)
