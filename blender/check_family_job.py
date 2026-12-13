"""Build one product of a family made in the family editor and check its published sizes.
python check_family_job.py job.json   (job carries its definition; written by scripts/family-editor-test.ts)"""
import sys, os, json, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
job_path = sys.argv[1]
job = json.load(open(job_path))
out = tempfile.mkdtemp()
r = subprocess.run([sys.executable, os.path.join(HERE, "build_part.py"), job_path, out], capture_output=True, text=True)
if "OBM_OK" not in r.stdout:
    print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit(1)
m = json.load(open(os.path.join(out, job["name"] + ".json")))
bad = 0
for c in m.get("published", []):
    ms = c["measure"]
    if ms.get("kind") != "size":
        continue
    got = m["geometry"][ms["node"]]["dims_in"]["xyz".index(ms["axis"])]
    cmp = ms.get("cmp")                  # "max": must fit inside (e.g. lock body in its mortise)
    good = got <= c["value"] + c["tol"] if cmp == "max" else got >= c["value"] - c["tol"] if cmp == "min" else abs(got - c["value"]) <= c["tol"]
    bad += not good
    print("PASS" if good else "FAIL", job["family"], c["label"], f"{got:.4f} vs {c['value']:.4f}")
print(m["built_from"], f"{len(m['geometry'])} parts")
sys.exit(1 if bad else 0)
