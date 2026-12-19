"""Shared wrapper code for the lock body skills (mortise-lockbody-creator, cylindrical-lockbody-creator).

The skill scripts (lockbody_sargent_8205_v02.py, lockbody_sargent_10x_v02.py) are run as the skills say:
exec the script, call build(). This module then turns their grouped, animated scene into the program's
format: flat named parts at frame 1, each tagged with its parts-manual item and manufacturer part number
(person's standing rule: full parts breakdown and parts check from the manufacturer's parts manual).
"""
import os, bpy
from obm_core import tag, FINISHES

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_8205 = os.path.join(HERE, "lockbody_sargent_8205_v02.py")      # helpers the 10X script borrows
SKILL_8205_V3 = os.path.join(HERE, "lockbody_sargent_8205_v03.py")   # 8200 lock body with working mechanism (12/15)
SKILL_8205_V4 = os.path.join(HERE, "lockbody_sargent_8205_v04.py")   # v03 + #41 cylinder to catalog 90106 (12/15)
SKILL_10X = os.path.join(HERE, "lockbody_sargent_10x_v02.py")
TRIM_PARTS = os.path.join(HERE, "trim_parts.py")


def run_skill(path, patches=()):
    """patches: (old, new) text replacements applied to the skill script before it runs; each old must occur exactly once.
    The script file itself stays unchanged (approved models built from it rebuild the same)."""
    g = {"__name__": "obm_skill", "KEYWAY_SRC": TRIM_PARTS, "HELPERS_SRC": SKILL_8205}
    src = open(path).read()
    for old, new in patches:
        if src.count(old) != 1:
            raise ValueError(f"skill patch does not match exactly once in {os.path.basename(path)}: {old[:60]}")
        src = src.replace(old, new)
    exec(compile(src, path, "exec"), g)
    root, G = g["build"]()
    return g, root, G


def flatten(root_name):
    """Frame 1 pose, no animation, every mesh unparented (world transform kept), empties removed."""
    sc = bpy.context.scene
    sc.frame_set(1)
    bpy.context.view_layer.update()
    mw = {o.name: o.matrix_world.copy() for o in sc.objects}
    for o in sc.objects:
        o.animation_data_clear()
    mounts = {}
    for o in list(sc.objects):
        if o.type == "MESH":
            o.parent = None
            o.matrix_world = mw[o.name]
    for o in list(sc.objects):
        if o.type == "EMPTY":
            if o.name.startswith("MOUNT_"):
                t = mw[o.name].translation
                mounts[o.name[6:]] = [round(v / 0.0254, 4) for v in t]
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    return mounts


def repair():
    """Close the few open sliver edges the exact booleans can leave (e.g. a groove cut flush with a face).
    Only meshes that are not already manifold are touched; returns the names repaired."""
    import bmesh
    fixed = []
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        if all(e.is_manifold for e in bm.edges):
            bm.free(); continue
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
        bm.to_mesh(o.data); bm.free(); fixed.append(o.name)
    return fixed


def set_finish(code):
    """The skill scripts colour exposed trim with a material named 26D; recolour it for the ordered finish."""
    m = bpy.data.materials.get("26D")
    if not m or code in ("US26D", "626", "26D", None, ""):
        return
    c, rough, metal = FINISHES.get(code, FINISHES["US26D"])
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.name = code


def tag_parts(rules, pn_job, fallback_explode=(0, 0, 0)):
    """rules: list of (name test, item, description, manufacturer p/n, explode, moving, internal, source).
    First matching rule wins, so list longer names first. Returns (rows used, untagged object names)."""
    used, missing = {}, []
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        for test, item, desc, mpn, ex, mv, internal, src in rules:
            if (test(o.name) if callable(test) else o.name.startswith(test)):
                comp = f"{desc} {mpn}".strip() if mpn and mpn[0].isdigit() else desc
                tag(o, comp, item, ex, mv, pn_job)
                o["obm_mfr_pn"] = mpn
                o["obm_source"] = src
                o["obm_keep_shading"] = True
                if internal:
                    o["obm_internal"] = True
                used.setdefault(item, {"item": item, "description": desc, "part_number": mpn, "source": src, "objects": []})["objects"].append(o.name)
                break
        else:
            tag(o, o.name, "", fallback_explode, "", pn_job)
            missing.append(o.name)
    return used, missing


def parts_check(manual_items, used, missing):
    """Compare the parts manual list with what the model has. Each manual item: (item, description, p/n, qty, True or the reason it is not modeled)."""
    rows = []
    for item, desc, mpn, qty, modeled in manual_items:
        have = used.get(item)
        status = "in model" if have else ("not modeled: " + modeled if isinstance(modeled, str) else "MISSING from model")
        rows.append({"item": item, "description": desc, "part_number": mpn, "qty": qty, "status": status,
                     "objects": have["objects"] if have else []})
    extra = [{"item": u["item"], "description": u["description"], "part_number": u["part_number"], "source": u["source"], "objects": u["objects"]}
             for k, u in used.items() if k not in {m[0] for m in manual_items}]
    return {"manual": rows, "not_in_manual": extra, "untagged": missing}
