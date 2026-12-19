"""Sargent 8200 lock set: the approved lock body file, unchanged, with lever trim (lever + rose + trim pack) on each side.

Person 12/19: "the model requested will use the same lock body but add the LNL trim to each side". The body is not rebuilt:
its .blend is opened as is; only an x-ray tag (a property, no geometry) is added. Trim comes from families/lever_trim.py
(the same build as the LNL lever file), mirrored to +X and mirrored through the door for the inside.
Job: {family: lock_8200_set, body, function, lever, rose, part_number, trim_part_number, finish, name}.
"""
import bpy
from mathutils import Matrix


# ---------------------------------------------------------------------------------------------------------------
# kind "set": the approved lock body file, unchanged, with the lever trim (lever + rose + trim pack) on each side.
# person 12/19: "the model requested will use the same lock body but add the LNL trim to each side".
TRIM_XRAY = {"Rose": "shell"}   # trim part -> x-ray look (shell = nearly clear); lever, screws and the rest stay solid
BODY_XRAY = {"Case": "shell", "Cap Plate": "shell", "Body Label": "shell", "Lock Front": "casing", "Armor Front": "casing"}


def build(job):
    import os, json
    from obm_core import IN
    from families import lever_trim, lever_trim_l3
    body_name = job["body"]
    here = os.path.dirname(os.path.abspath(__file__))
    models = os.path.join(here, "..", "..", "models")
    bpy.ops.wm.open_mainfile(filepath=os.path.join(models, body_name + ".blend"))
    man = json.load(open(os.path.join(models, body_name + ".json")))
    # person 12/19: the strike plate mounts on the frame, so it is not part of the lock (nor of this set)
    for o in list(bpy.context.scene.objects):
        if o.name.startswith("Strike"):
            bpy.data.objects.remove(o, do_unlink=True)
    before = {o.name for o in bpy.context.scene.objects}
    # the body file is not rebuilt: its own parts are only given an x-ray tag (a property, no geometry change)
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.name in BODY_XRAY:
            o["obm_xray"] = BODY_XRAY[o.name]
    tjob = dict(job, family="lever_trim", lever=job.get("lever", "L"), rev=int(job.get("trim_rev", 2)), rose=job.get("rose", "LN"), hand="RH",
                part_number=job["trim_part_number"], name=job["name"])
    if job.get("trim_family"):     # a lever from its own family script (e.g. lever_sargent_lnl); the spec comes from the job's "spec"
        import importlib
        tfam = importlib.import_module("families." + job["trim_family"])
        tjob = dict(tjob, family=job["trim_family"], spec=job.get("trim_spec", "LNL"))
        tman = tfam.build(tjob)
    else:
        tman = (lever_trim_l3 if int(job.get("trim_rev", 2)) >= 3 else lever_trim).build(tjob)
    new = [o for o in bpy.context.scene.objects if o.name not in before]
    bpy.context.view_layer.update()
    # the body's own spindles (82-0368 stand-ins in the skill) are kept; the trim's spindle would double them
    for o in list(new):
        if o.name.startswith("Spindle") and not o.name.startswith("Spindle Spring"):
            bpy.data.objects.remove(o, do_unlink=True); new.remove(o)
    new = [o for o in new if o.name in bpy.data.objects]
    mx = Matrix.Scale(-1, 4, (1, 0, 0))                                   # the set puts levers toward +X (RH, seen from outside)
    inside = Matrix.Translation((0, 1.75 * IN, 0)) @ Matrix.Scale(-1, 4, (0, 1, 0))   # inside trim = outside trim mirrored through the door
    made = []
    for o in new:
        if o.type != "MESH":
            continue
        base = o.name
        for side, M in (("Outside", mx), ("Inside", inside @ mx)):
            T = M @ o.matrix_world
            me = o.data.copy(); me.transform(T)
            if T.determinant() < 0:
                me.flip_normals()
            c = bpy.data.objects.new(f"{side} {base}", me)
            for k in o.keys():
                if k not in ("_RNA_UI",):
                    c[k] = o[k]
            ex = list(o.get("obm_explode", (0, 0, 0)))
            if side == "Inside":
                ex[1] = -ex[1]
            c["obm_explode"] = ex
            if base in TRIM_XRAY:
                c["obm_xray"] = TRIM_XRAY[base]
            bpy.context.scene.collection.objects.link(c)
            made.append(c.name)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.context.scene.objects):          # empties left by the trim build
        if o.type == "EMPTY" and not o.children and o.name not in before:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    man = dict(man)
    man["published"] = [r for r in man["published"] if "trike" not in json.dumps(r)]
    man["parts_check"]["not_in_manual"] = [r for r in man["parts_check"].get("not_in_manual", []) if not r.get("item", "").startswith("S")]
    for sec in ("manual",):
        for r in man["parts_check"].get(sec, []):
            r["objects"] = [n for n in r.get("objects", []) if not n.startswith("Strike")]
    man["estimates"] = [e for e in man["estimates"] if "trike" not in e or "guard bolt" in e]
    if not any("strike not drawn" in e for e in man["estimates"]):
        man["estimates"].append("the strike plate and its screws are left out: they mount on the frame (person 12/19). The guard bolt rests where the closed door's strike holds it")
    man.pop("built_from", None); man.pop("job", None); man.pop("geometry", None)
    man["family"] = "lock_8200"
    man["kind"] = "set"
    man["part_number"] = job["part_number"]
    man["body_file"] = body_name
    man["trim_file_basis"] = "lever_trim L rev 2 + LN rose (same build as Sargent_LNL_Lever_RH_v02), mirrored to +X and onto both sides"
    man["source"] = (man["source"] + "; trim: " + tman["source"] +
                     "; trim parts list: SARGENT 7800/8200 installation instructions A7772-8 (MDI 1055246) p.1")
    man["estimates"] = list(dict.fromkeys(man["estimates"] + ["trim: " + e for e in tman["estimates"]] + [
        "the lever's height (elevation) is not on any dimensioned drawing: lever-creator photo fit (flagged in the LNL lever file); length 5, projection 2-3/8 and tip 5/16 are catalog p.11",
        "no document gives it: the body's spindles (skill stand-ins) are used; the trim's own 82-0368 spindle is not added a second time",
        "inside trim is the outside trim mirrored through the door (levers point the same way, toward the hinges, as the lock set skill says)"]))
    man["published"] = man["published"] + [
        {"label": "Lever length (catalog p.11: 5.0)", "value": 5.0, "tol": 0.03, "measure": {"kind": "size", "node": "Outside Lever", "axis": "x"}},
        {"label": "Rose diameter (LN cut sheet: 2)", "value": 2.0, "tol": 0.01, "measure": {"kind": "size", "node": "Outside Rose", "axis": "x"}},
    ]
    man["trim_parts"] = made
    return man
