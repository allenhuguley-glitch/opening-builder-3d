"""Part definitions: one Blender builder for every product family that has a definition file.

A definition (blender/definitions/<family>.json) is data, not a script:
  params     every value the product needs: label, unit, required, words to find it in documents, default
  specs      per-product values read from documents (e.g. one McKinney template per hinge size)
  derived    named formulas of the params, evaluated in order
  materials  name -> {"finish": true} (ordered finish) | {"variant": "Bearing", "rough_scale": .65} | {"color": [r,g,b], ...}
  parts      every item of the parts manual: name, component, item no., explode, moving, material, shape
  published  the checks the validators measure (values are formulas)
  motions, estimates, source, reference_jobs (jobs the old script built, to prove the definition)

Shapes are trees of fixed operations on inches (see SHAPES below). A value anywhere may be a formula
string such as "W/2 - S"; formulas see the params, derived values and loop variables, plus a fixed set
of math functions. No other code runs.
"""
import ast, json, math, os
import bmesh
import obm_core
from obm_core import mat, finish_mat, finish_variant, obj_from_bm, boolean, tag

HERE = os.path.dirname(os.path.abspath(__file__))
DEF_DIR = os.path.join(HERE, "definitions")


# ---------------------------------------------------------------- formulas
def stack_down(top, lengths, labels):
    """Segments laid end to end downward from `top`: [(label, z0, z1), ...]."""
    out, z = [], top
    for ln, lb in zip(lengths, labels):
        out.append((lb, z - ln, z)); z -= ln
    return out


FUNCS = {
    "min": min, "max": max, "abs": abs, "round": round, "int": int, "float": float, "len": len, "sum": sum,
    "range": range, "zip": zip, "list": list, "tuple": tuple, "enumerate": enumerate,
    "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan, "atan2": math.atan2,
    "radians": math.radians, "degrees": math.degrees, "pi": math.pi, "floor": math.floor, "ceil": math.ceil,
    "stack_down": stack_down, "True": True, "False": False, "None": None,
}
_ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Call, ast.Name, ast.Load,
            ast.Store, ast.Constant, ast.List, ast.Tuple, ast.Subscript, ast.Slice, ast.ListComp, ast.GeneratorExp,
            ast.comprehension, ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.Dict)
_cache = {}


def _compile(src):
    c = _cache.get(src)
    if c is None:
        tree = ast.parse(src, mode="eval")
        for n in ast.walk(tree):
            if not isinstance(n, _ALLOWED):
                raise ValueError(f"formula {src!r}: {type(n).__name__} is not allowed")
            if isinstance(n, ast.Name) and n.id.startswith("_"):
                raise ValueError(f"formula {src!r}: name {n.id} is not allowed")
        c = _cache[src] = compile(tree, "<formula>", "eval")
    return c


def ev(v, env):
    """Evaluate a value: formula strings are computed, lists and dicts recursively."""
    if isinstance(v, str):
        return eval(_compile(v), {"__builtins__": {}}, {**FUNCS, **env})
    if isinstance(v, list):
        return [ev(x, env) for x in v]
    if isinstance(v, dict):
        return {k: ev(x, env) for k, x in v.items()}
    return v


# ---------------------------------------------------------------- shape operations
def _caps_revolve(profile, name, m, seg, axis, center, caps):
    """Revolve an (r, h) profile. caps=False closes the profile back to its first point (a solid of
    revolution); caps=True leaves it open and closes both end rings with flat faces."""
    if not caps:
        return obm_core.revolve(profile, name, m, seg, axis, center)
    bm = bmesh.new(); cx, cy, cz = center

    def pt(r, h, a):
        c, s = r * math.cos(a), r * math.sin(a)
        return {"Z": (cx + c, cy + s, cz + h), "Y": (cx + c, cy + h, cz + s)}.get(axis, (cx + h, cy + c, cz + s))
    rings = [[bm.verts.new(pt(r, h, 2 * math.pi * i / seg)) for i in range(seg)] for r, h in profile]
    for j in range(len(profile) - 1):
        for i in range(seg):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % seg], rings[j + 1][(i + 1) % seg], rings[j + 1][i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return obj_from_bm(name, bm, m)


def _apply_rotation(o, deg):
    import bpy
    o.rotation_euler = tuple(math.radians(d) for d in deg)
    with bpy.context.temp_override(object=o, active_object=o, selected_editable_objects=[o]):
        bpy.ops.object.transform_apply(rotation=True)


def _loop(spec, env):
    """'each' expands to one environment per item: {"each": "segs", "as": "s", "if": "s[0] == 'F'"}."""
    items = ev(spec["each"], env)
    names = spec.get("as", "it")
    out = []
    for it in items:
        e = dict(env)
        if isinstance(names, list):
            e.update(dict(zip(names, it)))
        else:
            e[names] = it
        if "if" not in spec or ev(spec["if"], e):
            out.append(e)
    return out


def shape(s, env, m, name):
    """Build one shape tree and return the Blender object (or a list for 'each')."""
    op = s["op"]
    mm = env["_mats"][s["material"]] if "material" in s else m
    if op == "prism":                       # closed XY outline extruded between z[0] and z[1]
        pts = [tuple(p) for p in ev(s["outline"], env)]
        z0, z1 = ev(s["z"], env)
        o = obm_core.prism(pts, z0, z1, mm, name)
    elif op == "box":
        x0, x1, y0, y1, z0, z1 = ev(s["bounds"], env)
        o = obm_core.box(name, x0, x1, y0, y1, z0, z1, mm)
    elif op == "revolve":                   # (r, h) profile about an axis through center
        o = _caps_revolve([tuple(p) for p in ev(s["profile"], env)], name, mm, int(ev(s.get("segments", 96), env)),
                          s.get("axis", "Z"), tuple(ev(s.get("center", [0, 0, 0]), env)), bool(s.get("caps")))
    elif op == "cylinder":
        r, z0, z1 = ev(s["r"], env), *ev(s["z"], env)
        o = obm_core.cylinder(name, r, z0, z1, mm, int(ev(s.get("segments", 64), env)), s.get("axis", "Z"),
                              tuple(ev(s.get("center", [0, 0, 0]), env)))
    elif op in ("union", "difference", "intersect"):
        o = shape(s["base"], env, mm, name)
        for t in s.get("with", []):
            for tool in _as_list(shape(t, env, mm, "tool")):
                boolean(o, tool, {"union": "UNION", "difference": "DIFFERENCE", "intersect": "INTERSECT"}[op])
    elif op == "each":                      # repeat a shape (or several, in order) for every item of a list
        subs = s["shapes"] if "shapes" in s else [s["shape"]]
        return [shape(x, _let(s, e), mm, name) for e in _loop(s, env) for x in subs]
    elif op == "use":                       # a named shape from the definition's templates, with its own values
        return shape(env["_templates"][s["template"]], _let(s, env), mm, name)
    elif op == "rotate":                    # rotate about the origin and apply (degrees XYZ)
        o = shape(s["shape"], env, mm, name)
        _apply_rotation(o, ev(s["deg"], env))
    elif op == "bevel":
        o = shape(s["shape"], env, mm, name)
        obm_core.bevel(o, ev(s["width"], env), int(s.get("segments", 3)), ev(s.get("angle", 40), env))
    else:
        raise ValueError(f"unknown shape operation {op!r} in {name}")
    return o


def _let(spec, env):
    """Named values local to a part, loop item or template use: {"let": {"sx": 1, "a": "z0 + kgap"}}."""
    if "let" not in spec:
        return env
    e = dict(env)
    for k, f in spec["let"].items():
        e[k] = ev(f, e)
    return e


def _as_list(o):
    if isinstance(o, list):
        return [y for x in o for y in _as_list(x)]
    return [o]


SHAPES = ["prism", "box", "revolve", "cylinder", "union", "difference", "intersect", "each", "use", "rotate", "bevel"]


# ---------------------------------------------------------------- materials, definitions
def materials(defn, finish):
    out = {}
    for key, md in defn.get("materials", {}).items():
        if md.get("finish"):
            out[key] = finish_mat(md.get("default") if finish is None else finish)
        elif md.get("variant"):
            out[key] = finish_variant(finish or md.get("default", "US26D"), md["variant"],
                                      md.get("rough_scale", 1.0), md.get("shade", 1.0))
        else:
            out[key] = mat(md.get("name", key), tuple(md["color"]), md.get("rough", 0.4), md.get("metal", 1.0))
    return out


def load(family):
    p = os.path.join(DEF_DIR, family + ".json")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def resolve(defn, job):
    """Params for a job: defaults <- spec table <- job fields <- job['params'] (values read from documents)."""
    env = {k: p.get("default") for k, p in defn.get("params", {}).items()}
    spec = job.get("spec")
    if spec is not None and spec in defn.get("specs", {}):
        env.update(defn["specs"][spec])
    for k in defn.get("params", {}):
        if k in job and job[k] is not None:
            env[k] = job[k]
    env.update({k: v for k, v in (job.get("params") or {}).items() if v is not None})
    missing = [k for k, p in defn.get("params", {}).items() if p.get("required") and env.get(k) is None]
    if missing:
        raise ValueError("missing required values: " + ", ".join(missing))
    for k, p in defn.get("params", {}).items():   # numbers from JSON/job text
        if p.get("unit") in ("in", "deg", "ratio") and isinstance(env.get(k), str):
            env[k] = float(env[k])
    env["part_number"] = job.get("part_number", "")
    env["spec"] = spec
    for k, f in defn.get("derived", {}).items():
        env[k] = ev(f, env)
    return env


def build(job, defn=None):
    defn = defn or load(job["family"])
    env = resolve(defn, job)
    env["_mats"] = materials(defn, job.get("finish"))
    env["_templates"] = defn.get("templates", {})
    for part in defn["parts"]:
        envs = _loop(part, env) if "each" in part else [env]
        for e in envs:
            e = _let(part, e)
            nm = part["name"].format(**e)
            o = shape(part["shape"], e, e["_mats"][part["material"]], nm)
            o.name = nm
            tag(o, part.get("component", nm).format(**e), str(part.get("item", "")),
                tuple(ev(part.get("explode", [0, 0, 0]), e)), part.get("moving", ""), env["part_number"])
            if part.get("mfr_pn"):
                o["obm_mfr_pn"] = part["mfr_pn"]
    return manifest(defn, env, job)


def manifest(defn, env, job):
    src = defn.get("source", "")
    m = {"family": defn["family"], "definition_version": defn.get("version", 1), "part_number": env["part_number"],
         "source": env.get("source") or src, "estimates": list(env.get("estimates") or defn.get("estimates", [])),
         "published": [{**c, "value": ev(c["value"], env)} for c in defn.get("published", [])]}
    if job.get("spec") is not None:
        m["spec"] = job["spec"]
    m["values"] = values(defn, env, job)
    if job.get("edit"):
        m["edit"] = job["edit"]
    for k in ("motions", "axes"):
        if k in defn:
            m[k] = defn[k]
    for k, v in defn.get("extra", {}).items():
        m[k] = ev(v, env)
    return m


VALUE_UNITS = ("in", "deg", "ratio", "bool")


def values(defn, env, job):
    """The dimensions table: every value the model was built from, with where it came from.
    from = document | estimate | ordered | default | person | approved"""
    spec = defn.get("specs", {}).get(job.get("spec")) or {}
    est_keys = set(spec.get("estimated_keys", []))
    srcs = job.get("param_sources") or {}
    out = []
    for k, p in defn.get("params", {}).items():
        if p.get("unit") not in VALUE_UNITS:
            continue
        if k in srcs:
            fr, wh = srcs[k].get("from", ""), srcs[k].get("where", "")
        elif k in (job.get("params") or {}):
            fr, wh = "document", ""
        elif k in spec:
            fr, wh = ("estimate", "estimate kept with this spec, not on the document") if k in est_keys else ("document", spec.get("source", ""))
        elif k in job:
            fr, wh = "ordered", job.get("part_number") or job.get("name", "")
        else:
            fr, wh = "default", "definition default"
        out.append({"key": k, "label": p.get("label", k), "unit": p.get("unit", ""), "required": bool(p.get("required")),
                    "value": env.get(k), "from": fr, "where": wh})
    return out
