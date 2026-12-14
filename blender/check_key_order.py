"""Every family resolves its reference jobs the same with its derived keys sorted (as a JSON tool without key order
would leave them). The desktop app's Rust layer once sorted them: dormakaba closer draft, "name 'link' is not defined"."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: F401  (bmesh needs it loaded first)
import obm_define

bad = 0
d = os.path.join(os.path.dirname(__file__), "definitions")
for f in sorted(os.listdir(d)):
    if not f.endswith(".json"):
        continue
    defn = json.load(open(os.path.join(d, f)))
    for job in defn.get("reference_jobs", [])[:3]:
        try:
            a = obm_define.resolve(defn, job)
            s = dict(defn, derived=dict(sorted(defn.get("derived", {}).items())))
            b = obm_define.resolve(s, job)
            same = all(repr(a[k]) == repr(b.get(k)) for k in defn.get("derived", {}))
            print(("ok  " if same else "FAIL") + f" {f} {job.get('name')}" + ("" if same else ": values differ when sorted"))
            bad += 0 if same else 1
        except Exception as e:
            print(f"FAIL {f} {job.get('name')}: {e}")
            bad += 1
sys.exit(1 if bad else 0)
