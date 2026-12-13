"""Part definitions: one Blender builder for every product family that has a definition file.

A definition (blender/definitions/<family>.json) is data, not a script:
  params     every value the product needs: label, unit, required, words to find it in documents, default
  specs      per-product values read from documents (e.g. one McKinney template per hinge size)
  derived    named formulas of the params, evaluated in order
  materials  name -> {"finish": true} (ordered finish) | {"variant": "Bearing", "rough_scale": .65} | {"color": [r,g,b], ...}
  parts      every item of the parts manual: name, component, item no., explode, moving, material, shape
  published  the checks the validators measure (values are formulas)
  reject     [{"when": formula, "message": formula}]: products the family cannot build yet
  data       fixed tables from the documents (e.g. hold-open template rows), given to formulas as they are
  motions, estimates, source, reference_jobs (jobs the old script built, to prove the definition)
Parts may also carry "location" (inches) and "rotation" (radians) kept as object transforms (moving links),
and "internal": true (inside the housing; hidden unless dissected).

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


def rounded_rect(x0, x1, y0, y1, r, n=8):
    """Closed outline of a rectangle with round corners (radius r, n steps per corner)."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def strap_outline(length, w, r_start, r_end, n=24):
    """Plan outline of a link (arm) along +X from a pivot at the origin: round bosses r_start, r_end, web width w."""
    pts = []
    for i in range(n + 1):
        a = math.pi / 2 + math.pi * i / n; pts.append((r_start * math.cos(a), r_start * math.sin(a)))
    pts.append((r_start * 0.6, -w / 2)); pts.append((length - r_end * 0.6, -w / 2))
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n; pts.append((length + r_end * math.cos(a), r_end * math.sin(a)))
    pts.append((length - r_end * 0.6, w / 2)); pts.append((r_start * 0.6, w / 2))
    return pts


def elbow(S, F, L1, L2, sign):
    """Two-link joint: the elbow point of links L1 (from S) and L2 (to F); sign picks the branch."""
    dx, dy = F[0] - S[0], F[1] - S[1]; d = math.hypot(dx, dy)
    d = min(max(d, abs(L1 - L2) + 1e-4), L1 + L2 - 0.02)
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(0.0, L1 * L1 - a * a))
    ex, ey = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    mx, my = S[0] + ex * a, S[1] + ey * a
    return (mx - sign * ey * h, my + sign * ex * h)


def bezier(p0, p1, p2, p3, n):
    """Cubic Bezier through 2D control points, n segments (n + 1 points)."""
    out = []
    for i in range(n + 1):
        t = i / n; a = (1 - t) ** 3; b = 3 * t * (1 - t) ** 2; c = 3 * t * t * (1 - t); d = t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


FUNCS = {
    "min": min, "max": max, "abs": abs, "round": round, "int": int, "float": float, "len": len, "sum": sum,
    "range": range, "zip": zip, "list": list, "tuple": tuple, "enumerate": enumerate,
    "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan, "atan2": math.atan2,
    "radians": math.radians, "degrees": math.degrees, "pi": math.pi, "floor": math.floor, "ceil": math.ceil,
    "str": str, "dict": dict, "set": set, "sorted": sorted, "hypot": math.hypot, "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "rounded_rect": rounded_rect, "strap_outline": strap_outline, "elbow": elbow, "bezier": bezier,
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
        return eval(_compile(v), {"__builtins__": {}, **FUNCS, **env})   # as globals, so comprehensions see them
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
    elif op == "sweep":
        o = _sweep(s, env, mm, name)
    elif op == "join":                      # several closed solids in one mesh (no boolean), one material
        objs = [y for t in s["shapes"] for y in _as_list(shape(t, env, mm, name))]
        o = _join(objs, mm)
    elif op == "remesh":                    # voxel remesh: fuses overlapping solids into one surface
        o = shape(s["shape"], env, mm, name)
        _modifier(o, 'REMESH', mode='VOXEL', voxel_size=ev(s["voxel"], env) * obm_core.IN, use_smooth_shade=True)
    elif op == "smooth":                    # Laplacian-style smoothing; "weight" (formula of x, y, z) limits it to a region
        o = shape(s["shape"], env, mm, name)
        vg = None
        if "weight" in s:
            vg = o.vertex_groups.new(name="region")
            for v in o.data.vertices:
                w = ev(s["weight"], {**env, "x": v.co.x / obm_core.IN, "y": v.co.y / obm_core.IN, "z": v.co.z / obm_core.IN})
                if w is not None:
                    vg.add([v.index], w, 'REPLACE')
        _modifier(o, 'SMOOTH', factor=ev(s["factor"], env), iterations=int(ev(s["iterations"], env)), **({"vertex_group": "region"} if vg else {}))
    elif op == "decimate":                  # fewer triangles for the viewer (ratio 1 = unchanged)
        o = shape(s["shape"], env, mm, name)
        r = float(ev(s["ratio"], env))
        if r < 1:
            _modifier(o, 'DECIMATE', ratio=r)
    else:
        raise ValueError(f"unknown shape operation {op!r} in {name}")
    return o


def _modifier(o, kind, **props):
    import bpy
    md = o.modifiers.new(kind.title(), kind)
    for k, v in props.items():
        setattr(md, k, v)
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=md.name)


def _join(objs, m):
    import bpy
    g = objs[0]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=g, selected_editable_objects=objs, object=g):
            bpy.ops.object.join()
    g.data.materials.clear(); g.data.materials.append(m)
    for p in g.data.polygons:
        p.material_index = 0
    return g


def _sweep(s, env, m, name):
    """Sections swept along a plan path.
    path     formula: dense polyline [(u, v), ...] (plan coordinates)
    stations formula of `total` (path length): arc lengths where a section is placed
    let      per-station formulas; they see sv (arc length), u, v, nx, ny (inward unit normal), total
    section  formula: closed outline [(a, z), ...] in the section plane (a along the normal)
    point    formula of a, z (and the station values): the 3D point (x, y, z) in inches
    Ends are capped flat."""
    path = [tuple(p) for p in ev(s["path"], env)]
    arc = [0.0]
    for (a, b), (c, d) in zip(path, path[1:]):
        arc.append(arc[-1] + math.hypot(c - a, d - b))
    total = arc[-1]
    stations = ev(s["stations"], {**env, "total": total})
    bm = bmesh.new(); rings = []
    pc = _compile(s["point"]) if isinstance(s["point"], str) else None
    for sv in stations:
        j = max(1, next((k for k, x in enumerate(arc) if x >= sv), len(arc) - 1))
        f = (sv - arc[j - 1]) / ((arc[j] - arc[j - 1]) or 1)
        u = path[j - 1][0] + f * (path[j][0] - path[j - 1][0]); v = path[j - 1][1] + f * (path[j][1] - path[j - 1][1])
        tx, ty = path[j][0] - path[j - 1][0], path[j][1] - path[j - 1][1]; n = math.hypot(tx, ty) or 1
        e = {**env, "sv": sv, "u": u, "v": v, "nx": ty / n, "ny": -tx / n, "total": total}
        e = _let(s, e)
        ring = []
        for a, z in ev(s["section"], e):
            e["a"], e["z"] = a, z
            ring.append(bm.verts.new(tuple(eval(pc, {"__builtins__": {}, **FUNCS, **e}) if pc else ev(s["point"], e))))
        rings.append(ring)
    k = len(rings[0])
    for A, B in zip(rings, rings[1:]):
        for i in range(k):
            bm.faces.new((A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return obj_from_bm(name, bm, m)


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


SHAPES = ["prism", "box", "revolve", "cylinder", "union", "difference", "intersect", "each", "use", "rotate", "bevel",
          "sweep", "join", "remesh", "smooth", "decimate"]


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
    for field, table in defn.get("specs_by", {}).items():   # one spec table per ordered option, e.g. lever and rose
        code = job.get(field, defn.get("params", {}).get(field, {}).get("default"))
        if code not in table:
            raise ValueError(f"{field} {code} is not in the {defn['family']} definition yet (has: {', '.join(table)})")
        env.update(table[code])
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
    for k, v in defn.get("data", {}).items():      # fixed tables from the documents (not formulas)
        env[k] = v
    for r in defn.get("reject", []):            # products the family cannot build yet: a clear message, no model
        if ev(r["when"], env):
            raise ValueError(ev(r["message"], env))
    for k, f in defn.get("derived", {}).items():
        env[k] = ev(f, env)
    return env


def build(job, defn=None):
    defn = defn or load(job["family"])
    env = resolve(defn, job)
    env["_mats"] = materials(defn, job.get("finish"))
    env["_templates"] = defn.get("templates", {})
    for part in defn["parts"]:
        envs = _loop(part, env) if "each" in part else ([env] if "if" not in part or ev(part["if"], env) else [])
        for e in envs:
            e = _let(part, e)
            nm = part["name"].format(**e)
            o = shape(part["shape"], e, e["_mats"][part["material"]], nm)
            o.name = nm
            tag(o, part.get("component", nm).format(**e), str(part.get("item", "")),
                tuple(ev(part.get("explode", [0, 0, 0]), e)), part.get("moving", ""), env["part_number"])
            if part.get("mfr_pn"):
                o["obm_mfr_pn"] = part["mfr_pn"]
            if part.get("internal"):
                o["obm_internal"] = True
            if "location" in part:                  # object placement (inches), kept as a transform (moving parts)
                o.location = tuple(c * obm_core.IN for c in ev(part["location"], e))
            if "rotation" in part:                  # object rotation, radians XYZ, kept as a transform
                o.rotation_euler = tuple(ev(part["rotation"], e))
            if "scale" in part:                     # object scale, e.g. [-1, 1, 1] mirrors a left-hand part
                o.scale = tuple(ev(part["scale"], e))
            if part.get("smooth_shade"):
                for p in o.data.polygons:
                    p.use_smooth = True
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
    spec = dict(defn.get("specs", {}).get(job.get("spec")) or {})
    for field, table in defn.get("specs_by", {}).items():
        spec.update(table.get(job.get(field, defn.get("params", {}).get(field, {}).get("default")), {}))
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
