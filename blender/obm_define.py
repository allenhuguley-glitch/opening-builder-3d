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
import obm_profiles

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


def circle(cx, cy, r, n=64):
    """n points on a circle (closed outline, first point at angle 0)."""
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def hull(pts):
    """Convex hull of 2D points (outline, counter-clockwise)."""
    pts = sorted(set(pts))
    def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for seq, out in ((pts, lo), (pts[::-1], up)):
        for p in seq:
            while len(out) > 1 and cr(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
    return lo[:-1] + up[:-1]


def prism_secs(pts, z0, z1):
    """Two loft sections: a plan outline at z0 and at z1."""
    return [[(x, y, z) for x, y in pts] for z in (z0, z1)]


def swing_linkage(P, S, E0, LA):
    """Surface closer two-link arm: elbow on the line pinion P -> closed elbow E0 at main-arm length LA, and the
    forearm length to the shoe/bracket pivot S. Returns (E, LF). (Blender vectors, as the closer skills solve it.)"""
    from mathutils import Vector
    P, S, E0 = Vector(P), Vector(S), Vector(E0)
    E = P + (E0 - P).normalized() * LA
    return (tuple(E), (E - S).length)


def swing_pose(P, S, E, LA, LF, hinge, door, deg):
    """Pinion p, pivot s and elbow at a door angle: the door side swings about the hinge; the elbow is re-solved
    every 3 degrees on the branch nearest the last one (surface-closer-creator method)."""
    from mathutils import Vector
    P, S, prev = Vector(P), Vector(S), Vector(E)
    hx, hv = hinge
    def swing(pt, t):
        dx, dv = pt.x - hx, pt.y - hv
        return Vector((hx + dx * math.cos(t) + dv * math.sin(t), hv - dx * math.sin(t) + dv * math.cos(t)))
    steps = max(1, int(deg // 3))
    for i in range(0, steps + 1):
        t = math.radians(deg * i / steps)
        p = swing(P, t) if door == "closer" else P
        s = swing(S, t) if door == "shoe" else S
        u = s - p; D = u.length; u.normalize()
        x = (LA * LA - LF * LF + D * D) / (2 * D); h = math.sqrt(max(LA * LA - x * x, 0))
        n = Vector((-u.y, u.x))
        prev = min((p + u * x + n * h, p + u * x - n * h), key=lambda q: (q - prev).length)
    return (tuple(p), tuple(s), tuple(prev))


FUNCS = {
    "min": min, "max": max, "abs": abs, "round": round, "int": int, "float": float, "len": len, "sum": sum,
    "range": range, "zip": zip, "list": list, "tuple": tuple, "enumerate": enumerate,
    "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan, "atan2": math.atan2,
    "radians": math.radians, "degrees": math.degrees, "pi": math.pi, "floor": math.floor, "ceil": math.ceil,
    "str": str, "dict": dict, "set": set, "sorted": sorted, "track_euler": lambda dx, dy, dz: track_euler(dx, dy, dz), "join": lambda sep, items: sep.join(str(i) for i in items), "hypot": math.hypot, "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "circle": circle, "hull": hull, "prism_secs": prism_secs, "swing_linkage": swing_linkage, "swing_pose": swing_pose,
    "rounded_rect": rounded_rect, "strap_outline": strap_outline, "elbow": elbow, "bezier": bezier,
    "stack_down": stack_down, "True": True, "False": False, "None": None,
}
FUNCS.update(obm_profiles.FUNCS)      # profile shapes (covers, housings, escutcheons) as loft rings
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
    mm = (env["_mats"][s["material"]] if s["material"] in env["_mats"] else env["_mats"][ev(s["material"], env)]) if "material" in s else m
    if op == "prism":                       # closed XY outline extruded between z[0] and z[1]
        pts = [tuple(p) for p in ev(s["outline"], env)]
        z0, z1 = ev(s["z"], env)
        ax = s.get("axis", "Z")             # Y: outline is (x, z), extruded along y; X: outline is (y, z)
        o = obm_core.prism(pts, z0, z1, mm, name) if ax == "Z" else _prism_axis(pts, z0, z1, mm, name, ax.rstrip("m") or "Z")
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
    elif op == "join":                      # several closed solids in one mesh (no boolean); one material unless keep_materials
        objs = [y for t in s["shapes"] for y in _as_list(shape(t, env, mm, name))]
        o = _join(objs, None if s.get("keep_materials") else mm)
    elif op == "loft":                      # closed sections (lists of 3D points, same count) joined in order, ends capped
        secs = [[tuple(p) for p in sec] for sec in ev(s["sections"], env)]
        metres = s.get("metres")             # built in metres like the lock skills (exact booleans, remesh see the same numbers)
        IN = obm_core.IN
        bm = bmesh.new(); rings = [[bm.verts.new(tuple(c * IN for c in p) if metres else p) for p in sec] for sec in secs]
        k = len(rings[0])
        for A, B in zip(rings, rings[1:]):
            for i in range(k):
                bm.faces.new((A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]))
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        o = _obj_m(name, bm, mm) if metres else obj_from_bm(name, bm, mm)
        if s.get("finish", True):
            _finish(o, ev(s.get("bevel", 0.0), env), ev(s.get("sharp", 35), env))
    elif op == "finish":                    # bevel edges sharper than 35 degrees, smooth shading, sharp edges by angle
        o = shape(s["shape"], env, mm, name)
        _finish(o, ev(s.get("bevel", 0.0), env), ev(s.get("sharp", 35), env))
    elif op == "faces":                     # per-face material and shading by rules (cx, cy, cz face centre; nx, ny, nz normal)
        o = shape(s["shape"], env, mm, name)
        o.data.materials.clear()
        for k in s["materials"]:
            o.data.materials.append(env["_mats"][k])
        ci = _compile(s["index"]); cs = _compile(s["smooth"]) if "smooth" in s else None
        g = {"__builtins__": {}, **FUNCS, **env}
        for p in o.data.polygons:
            c = p.center / obm_core.IN
            g.update(cx=c.x, cy=c.y, cz=c.z, nx=p.normal.x, ny=p.normal.y, nz=p.normal.z)
            p.material_index = int(eval(ci, g))
            if cs:
                p.use_smooth = bool(eval(cs, g))
        if "sharp" in s:
            o.data.set_sharp_from_angle(angle=math.radians(ev(s["sharp"], env)))
        if s.get("weighted_normal"):
            _weighted_normal(o)
    elif op == "weighted_normal":
        o = shape(s["shape"], env, mm, name)
        _weighted_normal(o)
    elif op == "mirror_z":                  # mirror the mesh top to bottom (e.g. a closer mounted pinion down)
        o = shape(s["shape"], env, mm, name)
        if ev(s.get("when", True), env):
            for v in o.data.vertices:
                v.co.z = -v.co.z
            o.data.flip_normals()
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
        r = float(ev(s["ratio"], {**env, "faces": len(o.data.polygons)}))   # ratio may use faces (the count before)
        if r < 1:
            _modifier(o, 'DECIMATE', ratio=r)
    elif op == "helix":                     # coil spring: wire of radius `wire` wound `turns` times at radius r from p0 to p1
        o = _helix(name, ev(s["p0"], env), ev(s["p1"], env), ev(s["r"], env), ev(s["wire"], env), ev(s["turns"], env), mm)
    elif op == "tube":                      # round wire along a 3D polyline (inches), e.g. a wound return spring
        o = _tube(name, ev(s["points"], env), ev(s["wire"], env), s.get("resolution"), mm)
    elif op == "family_part":               # one part of another family's definition, built in place (e.g. the program's lever)
        o = _family_part(s, env)
    elif op == "move":                      # translate the mesh (inches)
        from mathutils import Matrix
        o = shape(s["shape"], env, mm, name)
        o.data.transform(Matrix.Translation(tuple(c * obm_core.IN for c in ev(s["by"], env))))
    elif op == "warp":                      # move every vertex by formulas of x, y, z (inches), e.g. a raked lock front
        o = shape(s["shape"], env, mm, name)
        cx_, cy_, cz_ = (_compile(s.get(k, k)) for k in ("x", "y", "z"))
        g = {"__builtins__": {}, **FUNCS, **env}
        for v in o.data.vertices:
            g.update(x=v.co.x / obm_core.IN, y=v.co.y / obm_core.IN, z=v.co.z / obm_core.IN)
            v.co = tuple(eval(c, g) * obm_core.IN for c in (cx_, cy_, cz_))
    elif op == "mirror":                    # mirror through the plane axis = at (inches), e.g. an inside copy of an outside part
        o = shape(s["shape"], env, mm, name)
        i, at = "xyz".index(s.get("axis", "x")), ev(s.get("at", 0), env) * obm_core.IN
        for v in o.data.vertices:
            v.co[i] = 2 * at - v.co[i]
        o.data.flip_normals()
    else:
        raise ValueError(f"unknown shape operation {op!r} in {name}")
    return o


def _prism_axis(pts, a0, a1, m, name, axis):
    """Coordinates are scaled to metres before the mesh is made (as the lock skills do), so booleans see the same numbers."""
    import bpy
    IN = obm_core.IN
    f3 = {"Y": lambda p, a: (p[0] * IN, a * IN, p[1] * IN), "X": lambda p, a: (a * IN, p[0] * IN, p[1] * IN),
          "Z": lambda p, a: (p[0] * IN, p[1] * IN, a * IN)}[axis]
    bm = bmesh.new()
    lo = [bm.verts.new(f3(p, a0)) for p in pts]; hi = [bm.verts.new(f3(p, a1)) for p in pts]
    bm.faces.new(lo); bm.faces.new(hi); n = len(pts)
    for i in range(n):
        bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def _helix(name, p0, p1, r, wire, turns, m):
    import bpy
    from mathutils import Vector
    IN = obm_core.IN
    p0, p1 = Vector(p0) * IN, Vector(p1) * IN; d = p1 - p0; L = d.length; z = d / L
    x = z.orthogonal().normalized(); y = z.cross(x)
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = wire * IN; cu.bevel_resolution = 2; cu.use_fill_caps = True
    n = int(turns * 14); sp = cu.splines.new("POLY"); sp.points.add(n)
    for i in range(n + 1):
        t = i / n; a = 2 * math.pi * turns * t; p = p0 + z * (L * t) + (x * math.cos(a) + y * math.sin(a)) * r * IN
        sp.points[i].co = (*p, 1)
    c = bpy.data.objects.new(name + "_c", cu); bpy.context.scene.collection.objects.link(c)
    me = bpy.data.meshes.new_from_object(c.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(c); bpy.data.curves.remove(cu)
    me.materials.clear(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def _obj_m(name, bm, m):
    import bpy
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def _tube(name, pts, wire, resolution, m):
    import bpy
    IN = obm_core.IN
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = wire * IN; cu.use_fill_caps = True
    if resolution is not None:
        cu.bevel_resolution = int(resolution)
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0] * IN, p[1] * IN, p[2] * IN, 1)
    c = bpy.data.objects.new(name + "_c", cu); bpy.context.scene.collection.objects.link(c)
    me = bpy.data.meshes.new_from_object(c.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(c); bpy.data.curves.remove(cu)
    me.materials.clear(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def _family_part(s, env):
    """Build another family's definition for job s["job"] (formulas) and keep the first mesh whose name starts
    with s["pick"]; the rest of that build is removed."""
    import bpy
    before = set(bpy.data.objects)
    sub = load(s["family"])
    build(ev(s["job"], env), sub)
    new = [o for o in bpy.data.objects if o not in before]
    out = next(o for o in new if o.name.startswith(s["pick"]))
    for o in new:
        if o is not out:
            bpy.data.objects.remove(o, do_unlink=True)
    return out


def _skill_finish(o, bevel=0.0, angle=35):
    """The exit-device skill's finish: smooth shading, sharp edges by angle, and a live (unapplied) bevel and
    weighted-normal modifier, applied when the model is exported."""
    me = o.data
    for p in me.polygons:
        p.material_index = 0
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(angle))
    if bevel:
        b = o.modifiers.new("Bevel", 'BEVEL')
        b.width = bevel * obm_core.IN; b.segments = 4; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(30); b.harden_normals = False
    w = o.modifiers.new("WN", 'WEIGHTED_NORMAL'); w.keep_sharp = True


def track_euler(dx, dy, dz):
    """Rotation (radians XYZ) that points +Z along the direction (dx, dy, dz), Y up: a rod placed between two points."""
    from mathutils import Vector
    return tuple(Vector((dx, dy, dz)).to_track_quat("Z", "Y").to_euler())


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
    if m is not None:
        g.data.materials.clear(); g.data.materials.append(m)
        for p in g.data.polygons:
            p.material_index = 0
    return g


def _finish(o, bevel, sharp):
    if bevel > 0:
        obm_core.bevel(o, bevel, 3, 35)
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(sharp))


def _weighted_normal(o):
    import bpy
    md = o.modifiers.new("WN", 'WEIGHTED_NORMAL'); md.keep_sharp = True
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=md.name)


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
          "sweep", "join", "remesh", "smooth", "decimate", "loft", "finish", "faces", "weighted_normal", "mirror_z",
          "helix", "warp", "mirror", "tube", "family_part", "move"]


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
            sw = md.get("swap")             # a skill colour replaced by the ordered finish (unless the finish is the skill's own)
            if sw and (finish or sw.get("default")) not in sw.get("skip", []):
                code = finish or sw.get("default")
                out[key] = finish_variant(code, sw["variant"], sw.get("rough_scale", 1.0), sw.get("shade", 1.0)) if sw.get("variant") else finish_mat(code)
                continue
            rc = md.get("recolor")          # a fixed colour that takes the ordered finish when one is ordered
            skip = rc.get("skip") if rc else None
            if rc and finish and finish not in (skip if isinstance(skip, list) else [skip]):
                obm_core.recolor(out[key].name, finish, rc.get("rough_scale", 1.0), rc.get("shade", 1.0), rc.get("part"))
                if rc.get("rename"):            # the material takes the finish code as its name (lock skills' set_finish)
                    out[key].name = finish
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
    # derived values are worked out in the order written; if the definition reached here with its keys reordered
    # (e.g. sorted by a JSON tool), a formula that names a value not worked out yet waits for it instead of failing
    pending = list(defn.get("derived", {}).items())
    while pending:
        later, first_err = [], None
        for k, f in pending:
            try:
                env[k] = ev(f, env)
            except NameError as e:
                later.append((k, f))
                first_err = first_err or e
        if len(later) == len(pending):
            raise first_err
        pending = later
    return env


def build(job, defn=None):
    defn = defn or load(job["family"])
    env = resolve(defn, job)
    env.setdefault("finish", job.get("finish"))
    env["_mats"] = materials(defn, job.get("finish"))
    env["_templates"] = defn.get("templates", {})
    for part in defn["parts"]:
        envs = _loop(part, env) if "each" in part else ([env] if "if" not in part or ev(part["if"], env) else [])
        for e in envs:
            e = _let(part, e)
            nm = part["name"].format(**e)
            o = shape(part["shape"], e, e["_mats"][part["material"]], nm)
            o.name = nm
            if "skill_finish" in part:
                _skill_finish(o, ev(part["skill_finish"].get("bevel", 0.0), e), ev(part["skill_finish"].get("angle", 35), e))
            if "sharp_rings" in part:              # loft rings whose edges are drawn sharp (e.g. where an end face meets the front)
                n = int(ev(part["ring_size"], e)); ring_edges = set()
                for c in ev(part["sharp_rings"], e):
                    ids = list(range(c * n, (c + 1) * n))
                    ring_edges |= {tuple(sorted(p)) for p in zip(ids, ids[1:])}
                for ed in o.data.edges:
                    if tuple(sorted(ed.vertices)) in ring_edges:
                        ed.use_edge_sharp = True
            if part.get("keep_shading"):
                o["obm_keep_shading"] = True
            if "tag_rules" not in defn:             # else tagged afterwards by the parts-manual rules
                tag(o, part.get("component", nm).format(**e), str(part.get("item", "")).format(**e),
                    tuple(ev(part.get("explode", [0, 0, 0]), e)), part.get("moving", "").format(**e), env["part_number"])
            if part.get("mfr_pn"):
                v = part["mfr_pn"].format(**e)
                if v:
                    o["obm_mfr_pn"] = v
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
    if "poses" in defn:
        env["poses"], env["max_deg"] = _poses(defn["poses"], env)
    for step in defn.get("cleanup", []):
        if step == "fill_holes":
            _fill_holes()
        elif step == "smooth_sharp":            # every mesh smooth shaded, edges sharper than sharp_deg kept sharp
            _smooth_sharp(defn.get("sharp_deg", 35))
        elif step == "repair":                  # close sliver openings on meshes that are not manifold; names kept
            env["repaired_meshes"] = _repair()
    if "tag_rules" in defn:
        env["parts_check"] = _tag_rules(defn, env)
    if "mirror_x" in defn and ev(defn["mirror_x"], env):   # left hand = mirror of the right hand, every mesh
        from mathutils import Matrix
        import bpy
        for o in bpy.context.scene.objects:
            if o.type == "MESH":
                o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
                o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
    return manifest(defn, env, job)


def _tag_rules(defn, env):
    """Tag every mesh from the parts-manual rules (first match wins: "match" is a name prefix, or "=Name" exact),
    then compare the manual's item list with the model: the parts check shown in the parts table."""
    import bpy
    srcs = defn.get("rule_sources", {})
    used, missing = {}, []
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        for r in defn["tag_rules"]:
            m = r["match"]
            if (o.name == m[1:]) if m.startswith("=") else o.name.startswith(m):
                mpn, desc, src = r.get("part_number", ""), r["description"], srcs.get(r.get("source", ""), r.get("source", ""))
                if "{" in mpn:                  # a part number that depends on the order, e.g. "{body_pn}"
                    mpn = mpn.format_map(env)
                comp = f"{desc} {mpn}".strip() if mpn and mpn[0].isdigit() else desc
                tag(o, comp, r["item"], tuple(r.get("explode", (0, 0, 0))), r.get("moving", ""), env["part_number"])
                o["obm_mfr_pn"] = mpn
                o["obm_source"] = src
                o["obm_keep_shading"] = True
                if r.get("internal"):
                    o["obm_internal"] = True
                used.setdefault(r["item"], {"item": r["item"], "description": desc, "part_number": mpn, "source": src, "objects": []})["objects"].append(o.name)
                break
        else:
            tag(o, o.name, "", (0, 0, 0), "", env["part_number"])
            missing.append(o.name)
    rows = []
    mi = defn.get("manual_items", [])
    mi = ev(mi, env) if isinstance(mi, str) else mi     # a formula when the list depends on the order (lock body or full set)
    for item, desc, mpn, qty, modeled in mi:
        have = used.get(item)
        status = "in model" if have else ("not modeled: " + modeled if isinstance(modeled, str) else "MISSING from model")
        rows.append({"item": item, "description": desc, "part_number": mpn, "qty": qty, "status": status, "objects": have["objects"] if have else []})
    manual = {m[0] for m in mi}
    extra = [{"item": u["item"], "description": u["description"], "part_number": u["part_number"], "source": u["source"], "objects": u["objects"]}
             for k, u in used.items() if k not in manual]
    return {"manual": rows, "not_in_manual": extra, "untagged": missing}


def _poses(spec, env):
    """Each part's world placement at door angles (for parts moved by a solver, e.g. a closer arm).
    spec: deg (list), pivot / pivot_rot / on_pivot (parts riding the door about the hinge), parts {name: {location,
    rotation}} as formulas of deg (and pose = the let values), stop (formula: the arm can no longer reach)."""
    import bpy
    sc = bpy.context.scene
    meshes = [o for o in sc.objects if o.type == 'MESH']
    by = {o.name: o for o in meshes}
    hinge = bpy.data.objects.new("_pivot", None); sc.collection.objects.link(hinge)
    hinge.location = tuple(c * obm_core.IN for c in ev(spec["pivot"], env))
    bpy.context.view_layer.update()
    riders = [by[n] for n in ev(spec.get("on_pivot", "[]"), env)]
    for o in riders:
        o.parent = hinge; o.matrix_parent_inverse = hinge.matrix_world.inverted()

    def place(deg):
        e = _let(spec, {**env, "deg": deg})
        hinge.rotation_euler = (0, 0, ev(spec.get("pivot_rot", 0), e))
        for nm, pl in spec["parts"].items():
            o = by.get(nm.format(**e))
            if o is None:
                continue
            o.location = tuple(c * obm_core.IN for c in ev(pl["location"], e))
            o.rotation_euler = (0, 0, ev(pl["rotation"], e))
        bpy.context.view_layer.update()
        return e

    degs, table, max_deg = [], {o.name: [] for o in meshes}, 0
    for deg in ev(spec["deg"], env):
        e = place(deg)
        if "stop" in spec and ev(spec["stop"], e):
            break
        max_deg = deg; degs.append(deg)
        for o in meshes:
            mw = o.matrix_world; loc = mw.translation / obm_core.IN
            table[o.name].append([round(loc.x, 4), round(loc.y, 4), round(loc.z, 4), round(mw.to_euler().z, 5)])
    place(0)
    for o in riders:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.data.objects.remove(hinge, do_unlink=True)
    return {"deg": degs, "parts": table}, max_deg


def _fill_holes():
    """Close tiny openings left by booleans (shape unchanged)."""
    import bpy
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        edges = [e for e in bm.edges if not e.is_manifold]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data); bm.free()


def _smooth_sharp(deg):
    import bpy
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            for f in o.data.polygons:
                f.use_smooth = True
            o.data.set_sharp_from_angle(angle=math.radians(deg))


def _repair():
    import bpy
    fixed = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        if all(e.is_manifold for e in bm.edges):
            bm.free(); continue
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
        bm.to_mesh(o.data); bm.free(); fixed.append(o.name)
    return fixed


def manifest(defn, env, job):
    src = defn.get("source", "")
    m = {"family": defn["family"], "definition_version": defn.get("version", 1), "part_number": env["part_number"],
         "source": env.get("source") or src, "estimates": list(env.get("estimates") or defn.get("estimates", [])),
         "published": [{**{k: v for k, v in c.items() if k != "if"}, "value": ev(c["value"], env),
                        "measure": {k: (v.format_map(env) if isinstance(v, str) and "{" in v else v) for k, v in c["measure"].items()}} for c in defn.get("published", [])
                       if ("if" not in c or ev(c["if"], env)) and _present(defn, c)]}
    if job.get("spec") is not None:
        m["spec"] = job["spec"]
    m["values"] = values(defn, env, job)
    if job.get("edit"):
        m["edit"] = job["edit"]
    for k in ("motions", "axes"):
        if k in defn:
            m[k] = defn[k]
    if defn.get("motions_present_only") and "motions" in m:   # only the motions some part of this build has
        import bpy
        have = {o.get("obm_moving") for o in bpy.context.scene.objects if o.type == 'MESH'}
        m["motions"] = {k: v for k, v in m["motions"].items() if k in have}
    for k, v in defn.get("extra", {}).items():
        m[k] = ev(v, env)
    return m


def _present(defn, c):
    """published_present_only: a check is kept only if the parts it measures exist in this build."""
    if not defn.get("published_present_only"):
        return True
    import bpy
    names = {o.name for o in bpy.context.scene.objects}
    return all(c["measure"][k] in names for k in ("node", "a", "b") if k in c["measure"])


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
