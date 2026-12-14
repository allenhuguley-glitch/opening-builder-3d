"""Prove each part definition rebuilds the models its old family script built.

python prove_definitions.py [family ...]      (bpy module, or blender -b -P prove_definitions.py -- ...)

For every reference job in blender/definitions/<family>.json the old script (families/<family>.py) and
the definition are both built. They pass only if they have the same parts (names, components, items,
explode, motion, materials) and every part's surface is within 0.005" of the other's, both ways,
with the same volume and the same published checks. Exit code 1 on any failure.
"""
import sys, os, json, importlib, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils.bvhtree import BVHTree
import obm_core, obm_define

TOL = 0.005  # inches
IN = obm_core.IN


def capture():
    out = {}
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        verts = [v.co.copy() / IN for v in bm.verts]
        tris = [[v.index for v in f.verts] for f in bm.faces]
        vol = abs(bm.calc_volume()) / IN ** 3
        bm.free()
        out[o.name] = {"verts": verts, "tris": tris, "vol": vol,
                       "meta": {k: (list(o[k]) if k == "obm_explode" else o[k]) for k in o.keys() if k.startswith("obm_")},
                       "mats": [m.name for m in o.data.materials]}
    return out


def deviation(a, b):
    """Largest distance (inches) from any vertex of one mesh to the other's surface, both ways."""
    ta = BVHTree.FromPolygons(a["verts"], a["tris"]); tb = BVHTree.FromPolygons(b["verts"], b["tris"])
    worst = 0.0
    for verts, tree in ((a["verts"], tb), (b["verts"], ta)):
        for v in verts:
            hit = tree.find_nearest(v)
            d = hit[3] if hit and hit[0] is not None else math.inf
            worst = max(worst, d)
    return worst


def published(m):
    return [(c["label"], round(float(c["value"]), 6)) for c in m.get("published", [])]


def prove(family):
    defn = obm_define.load(family)
    results = []
    for job in defn.get("reference_jobs", []):
        obm_core.reset()
        # fasteners come from the shared library (fasteners.py, person's rule 12/14) and are not part of the definitions:
        # the script is built without them for the comparison, and the texts that name them are not compared
        old_m = importlib.import_module("families." + family).build(dict(job, screws=False))
        old = capture()
        obm_core.reset()
        new_m = obm_define.build(dict(job), defn)
        new = capture()
        problems, worst = [], 0.0
        if set(old) != set(new):
            problems.append(f"parts differ: script {sorted(old)} vs definition {sorted(new)}")
        for name in sorted(set(old) & set(new)):
            a, b = old[name], new[name]
            if a["meta"] != b["meta"]:
                problems.append(f"{name}: metadata {a['meta']} vs {b['meta']}")
            if a["mats"] != b["mats"]:
                problems.append(f"{name}: material {a['mats']} vs {b['mats']}")
            d = deviation(a, b); worst = max(worst, d)
            if d > TOL:
                problems.append(f"{name}: surface off by {d:.4f}\"")
            if abs(a["vol"] - b["vol"]) > max(1e-4, 1e-3 * a["vol"]):
                problems.append(f"{name}: volume {a['vol']:.5f} vs {b['vol']:.5f} in^3")
        for k in sorted(set(old_m) - {"published", "geometry", "job", "family", "estimates", "source", "nrp"}):
            if json.dumps(old_m.get(k), sort_keys=True) != json.dumps(new_m.get(k), sort_keys=True):
                problems.append(f"manifest {k}: {old_m.get(k)!r} vs {new_m.get(k)!r}")
        if published(old_m) != published(new_m):
            problems.append(f"published checks differ: {published(old_m)} vs {published(new_m)}")
        results.append({"job": job["name"], "finish": job.get("finish"), "parts": len(new), "max_dev_in": round(worst, 6),
                        "pass": not problems, "problems": problems})
    return results


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    fams = argv or sorted(f[:-5] for f in os.listdir(obm_define.DEF_DIR) if f.endswith(".json"))
    bad = 0
    report = {}
    for fam in fams:
        report[fam] = prove(fam)
        for r in report[fam]:
            bad += not r["pass"]
            print(("PASS" if r["pass"] else "FAIL"), fam, r["job"], r["finish"], f"{r['parts']} parts",
                  f"max deviation {r['max_dev_in']:.6f}\"", *r["problems"], sep="  ")
    json.dump(report, open(os.path.join(obm_define.DEF_DIR, "_proof.json"), "w"), indent=1)
    sys.exit(1 if bad else 0)
