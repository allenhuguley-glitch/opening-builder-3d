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
# The skill scripts are the source of truth (person 12/14, rollback): every product is built by its family's skill
# script (families/<family>.py, from the hinge/lever/closer/exit/lock skills and the parts manuals).
#  - job.family_script: a script Claude wrote or extended for this family (Build with Claude / Check this part),
#    approved by the person and kept with the program's versions.
#  - job.edit: a person's own dimension edit (saved as -ALTn or a new _vNN, never Verified). The skill scripts take
#    no dimension overrides, so the edited values are built from the family's data transcription, which
#    prove_definitions.py holds equal to the script (deviation 0) for the unedited product.
defn = obm_define.load(job["family"])
if job.get("family_script"):
    import importlib.util
    path = os.path.join(outdir, "_family_" + job["family"] + ".py")
    os.makedirs(outdir, exist_ok=True)
    open(path, "w").write(job["family_script"])
    spec = importlib.util.spec_from_file_location("families._fixed_" + job["family"], path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    manifest = mod.build(job)
    manifest["built_from"] = f"approved script for {job['family']} (Claude, person's approval)"
elif job.get("edit") and job.get("params") and defn:
    manifest = obm_define.build(job, defn)
    manifest["built_from"] = f"person's edit of {job['family']}: edited values on the family's data transcription (proven equal to the skill script)"
else:
    manifest = importlib.import_module("families." + job["family"]).build(job)
    manifest["built_from"] = f"skill script families/{job['family']}.py"
    if defn and "values" not in manifest:     # the dimensions table, shown read-only (values the script was written from)
        try:
            manifest["values"] = obm_define.values(defn, obm_define.resolve(defn, job), job)
        except Exception as e:  # the table is information only; the model stands
            manifest["values_note"] = f"dimensions table not available: {e}"
if job.get("doc_source"):
    manifest["source"] = job["doc_source"]
if job.get("doc_estimates") is not None:
    manifest["estimates"] = list(dict.fromkeys(list(manifest.get("estimates", [])) + list(job["doc_estimates"])))
manifest["job"] = job
glb = obm_core.export(outdir, job["name"], manifest)
print("OBM_OK " + glb)
