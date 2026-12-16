"""Mortise lock mechanism: one rule for every mortise lock body, any maker (docs/MORTISE-LOCKS.md, person 12/15).

A lock body script describes its working parts as MECH (which part moves with which mechanism value, and how) and
MECH_GEOM (the few contact points the rule needs). This module
  1. solves the contact tables from MECH_GEOM (latch travel per hub angle, the locked lever's free play, key cam -> cylinder
     latch lever -> latch travel),
  2. runs the mechanism rule (inputs: levers, thumbturn, key, door -> mechanism values) -- the same rule as
     src/models/mortise.ts, which the viewer runs; the manifest carries sample rows both sides are tested on,
  3. bakes each moving part's pose table (Blender world transform per mechanism value) for the viewer,
  4. checks the function's truth table and that no moving part passes through another part (the x-ray test).
Units: inches, Blender axes (door face Y=0, Z up). Status is never set here: the Inspector reads `check`.
"""
import math
import re
import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

IN = 0.0254
RULE_VERSION = 1
TOL = 0.01           # inches a part may sink into another (contact, mesh facets) before it counts as passing through


# ---------------------------------------------------------------- the rule (keep equal to src/models/mortise.ts)
def interp(table, x):
    if not table:
        return 0.0
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0) if x1 > x0 else y1
    return table[-1][1]


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def rule(P, I):
    """P: manifest mech params. I: inputs lever, lever_in, turn (deg), key, key_in (deg; negative = locking direction),
    door (0 closed .. 1 open). Returns the mechanism values every part pose is keyed on."""
    g = lambda k: float(I.get(k, 0) or 0)
    lever, lever_in, turn, key, key_in, door = g("lever"), g("lever_in"), g("turn"), g("key"), g("key_in"), clamp(g("guard"))
    if not P.get("key_inside"):
        key_in = 0.0
    if P.get("always_locked"):
        L = 1.0
    else:
        L = 0.0
        if P.get("lock_by_turn"):
            L = clamp(turn / P["turn_deg"])
        if P.get("lock_by_key"):
            L = max(L, clamp(max(-key, -key_in, 0.0) / P["key_lock"]))
            L *= 1 - clamp(max(key, key_in, 0.0) / P["key_lock"])
    locked = L >= 0.5
    hub_out = min(lever, P["play_deg"]) if locked else lever
    hub_in = lever_in
    kk = max(key, key_in, 0.0)
    keylever = interp(P["keylever"], kk)
    retract = max(interp(P["retract_hub"], hub_out), interp(P["retract_hub"], hub_in), interp(P["retract_key"], kk))
    kmax = max([r[1] for r in P["keylever"]] or [1.0]) or 1.0
    drive = max(hub_out / P["lever_max"], hub_in / P["lever_max"], keylever / kmax)
    deadlock = (1 - door) * (1 - clamp(drive / P["trip"]))
    return {"hub_out": hub_out, "hub_in": hub_in, "hub_max": max(hub_out, hub_in), "retract": clamp(retract),
            "lock": L, "key": key, "key_in": key_in, "keylever": keylever, "door": door, "deadlock": deadlock}


# ---------------------------------------------------------------- contact tables from the lock body's geometry
def _rot_ccw(p, c, deg):
    """Rotate point p (x, z) about c counter-clockwise as seen from outside (= Blender rotation of -deg about Y)."""
    a = math.radians(deg); x, z = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - z * math.sin(a), c[1] + x * math.sin(a) + z * math.cos(a))


def solve(G, F):
    """Mechanism params for function flags F from geometry G (MECH_GEOM)."""
    lm, throw = G["lever_max"], G["throw"]
    fx, fz = G["hub_finger"]
    retract_hub = []
    for d in range(0, int(lm) + 1):
        a = math.radians(d)
        x = fx * math.cos(a) + fz * math.sin(a)          # hub turns clockwise seen from outside (Blender +deg)
        retract_hub.append([float(d), round(clamp((x - G["hub_lug_face"]) / throw), 4)])
    play = lm
    for i in range(0, int(lm * 20) + 1):                  # the case hub lug reaches the locking piece face
        a = math.radians(i / 20)
        if max(cx * math.cos(a) + cz * math.sin(a) for cx, cz in G["hub_stop_corners"]) >= G["stop_face"]:
            play = i / 20; break
    # key cam tip lifts the cylinder latch lever's pad; the lever's nose pushes the latch tail ear
    C = G["lever_pivot"]; (p0x, pz), (p1x, _) = G["lever_pad"]
    keylever, retract_key, phi = [], [], 0.0
    key_max = float(G["key_max"])
    for k in range(0, int(G["key_max"]) + 1):
        a = math.radians(k)
        w = G.get("cam_half_width", 0.0)                  # both corners of the cam tip
        cz = G.get("cyl_z", 3.875)                        # cylinder centre above the lever (Sargent 8200: 3-7/8)
        tips = [(G["cam_tip"] * math.sin(a) + s * w * math.cos(a), cz - G["cam_tip"] * math.cos(a) + s * w * math.sin(a)) for s in (-1, 1)]
        while phi < 60:
            inside = False
            for tip in tips:
                tx, tz = _rot_ccw(tip, C, -phi)           # tip seen in the lever's rest frame
                inside |= p0x - 0.01 <= tx <= p1x and tz > pz - 0.012
            if not inside:
                break
            phi += 0.05
        nx = _rot_ccw(G["lever_nose"], C, phi)[0]
        r = (nx - G["tail_ear_face"]) / throw
        keylever.append([float(k), round(phi, 3)])
        retract_key.append([float(k), round(clamp(r), 4)])
        if r >= 1.0:              # latch fully in: the key (and the lever) stop here
            key_max = float(k); break
    keylever, retract_key = keylever[::2] + ([keylever[-1]] if len(keylever) % 2 == 0 else []), \
        retract_key[::2] + ([retract_key[-1]] if len(retract_key) % 2 == 0 else [])
    return {"rule_version": RULE_VERSION, "lever_max": lm, "turn_deg": G["turn_deg"], "key_lock": G["key_lock"],
            "key_max": key_max, "play_deg": play, "trip": G["trip"], "retract_hub": retract_hub,
            "keylever": keylever, "retract_key": retract_key,
            "lock_by_turn": bool(F.get("turn")), "lock_by_key": bool(F.get("lock_by_key")),
            "key_inside": bool(F.get("cyl_in")), "always_locked": bool(F.get("always_locked"))}


# ---------------------------------------------------------------- poses
def _spec_for(name, MECH):
    """MECH key for a part: its exact name, or the name with a Blender/glTF copy suffix (".001", "_1")."""
    base = re.sub(r"(\.\d{3}|_\d+)$", "", name)
    return name if name in MECH else base if base in MECH else None


def _matrix(spec, v, rest, L0):
    kind = spec[1]
    if kind in ("rot", "rotf"):
        (px, pz) = spec[2]
        deg = spec[3] * v if kind == "rot" else spec[3](v)
        p = Vector((px * IN, 0, pz * IN))
        return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, "Y") @ Matrix.Translation(-p) @ rest
    if kind in ("slide", "slidef"):
        d = [c * v for c in spec[2]] if kind == "slide" else spec[2](v)
        return Matrix.Translation(Vector(d) * IN) @ rest
    if kind == "spring":
        a, b = Vector(spec[2]), Vector(spec[3](v))
        d = b - a; L = math.hypot(d.x, d.z)
        return (Matrix.Translation(a * IN) @ Matrix.Rotation(math.atan2(-d.z, d.x), 4, "Y")
                @ Matrix.Diagonal((L / L0, 1, 1, 1)))
    raise ValueError(kind)


def domain(var, P):
    if var in ("hub_out", "hub_in", "hub_max"):
        return [float(d) for d in range(0, int(P["lever_max"]) + 1)]
    if var in ("key", "key_in"):
        return [float(k) for k in range(-int(P["key_lock"]), int(P["key_max"]) + 1, 5)]
    if var == "keylever":
        top = max(r[1] for r in P["keylever"])
        return [round(top * i / 20, 3) for i in range(21)]
    return [i / 20 for i in range(21)]


def moving_objects(MECH):
    out = {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            k = _spec_for(o.name, MECH)
            if k:
                out[o.name] = MECH[k]
    return out


def bake(MECH, P, L0):
    """Pose table per moving part: {name: {var, v: [...], T: [[x,y,z (in), qw,qx,qy,qz, sx,sy,sz], ...]}}."""
    parts = {}
    for name, spec in moving_objects(MECH).items():
        o = bpy.data.objects[name]; rest = o.matrix_world.copy()
        vs = domain(spec[0], P); T = []
        for v in vs:
            M = _matrix(spec, v, rest, L0.get(_spec_for(name, MECH) or name, 1.0))
            loc, q, s = M.decompose()
            T.append([round(c / IN, 5) for c in loc] + [round(c, 6) for c in q] + [round(c, 5) for c in s])
        parts[name] = {"var": spec[0], "v": vs, "T": T}
    return parts


def apply_pose(parts, vals):
    """Put the Blender objects where the baked tables say for these mechanism values (same interpolation as the viewer)."""
    for name, t in parts.items():
        v = vals.get(t["var"], 0.0); vs = t["v"]
        i = 0
        while i < len(vs) - 2 and vs[i + 1] <= v:
            i += 1
        f = clamp((v - vs[i]) / (vs[i + 1] - vs[i])) if len(vs) > 1 and vs[i + 1] != vs[i] else 0.0
        a, b = t["T"][i], t["T"][min(i + 1, len(vs) - 1)]
        loc = Vector([a[k] + (b[k] - a[k]) * f for k in range(3)]) * IN
        q = Quaternion(a[3:7]).slerp(Quaternion(b[3:7]), f)
        s = Vector([a[k] + (b[k] - a[k]) * f for k in range(7, 10)])
        bpy.data.objects[name].matrix_world = Matrix.LocRotScale(loc, q, s)
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- the check
class _Shape:
    """A part for the collision test: its surface (BVH) and points filling its inside, each with its depth below the surface.
    Two parts pass through each other when some point lies inside both, deeper than TOL below both surfaces; parts that
    only touch (spindle in its hub, a lever against its stop) never have such a point."""
    def __init__(self, o, budget=20000):
        me = o.data
        vs = [v.co[:] for v in me.vertices]
        me.calc_loop_triangles()
        self.bvh = BVHTree.FromPolygons(vs, [t.vertices[:] for t in me.loop_triangles])
        self.o = o
        V = np.array(vs, dtype=float) if vs else np.zeros((1, 3))
        self.lo, self.hi = V.min(0), V.max(0)
        ext = np.maximum(self.hi - self.lo, 1e-6)
        h = min(0.03 * IN, max(0.015 * IN, float((np.prod(ext) / budget) ** (1 / 3))))
        axes = [np.arange(self.lo[i] + h / 2, self.hi[i], h) for i in range(3)]
        pts, dep = [], []
        if all(len(a) for a in axes):
            for x in axes[0]:
                for y in axes[1]:
                    for z in axes[2]:
                        p = Vector((x, y, z))
                        if self.parity(p):
                            hit = self.bvh.find_nearest(p)
                            if hit[0] is not None:
                                pts.append((x, y, z)); dep.append(hit[3])
        self.pts = np.array(pts, dtype=float).reshape(-1, 3); self.dep = np.array(dep, dtype=float)

    def parity(self, p):
        """Inside by ray parity, voted over five skew rays (a ray that grazes an edge can count a face twice or miss one).
        No ray may lie at 45 deg in any axis plane: from a point on a round part's axis such a ray runs exactly along the
        edges of a 96- or 128-sided cylinder (the 8238 v03 cylinder plug showed it)."""
        votes = 0
        for d in ((0.6402, 0.5318, 0.5543), (0.8018, -0.2673, 0.5345), (-0.3271, 0.9045, -0.2734),
                  (0.1237, -0.4581, -0.8803), (-0.7071, -0.3162, 0.6325)):
            D = Vector(d).normalized(); n, o, last = 0, p.copy(), None
            for _ in range(64):
                hit = self.bvh.ray_cast(o, D)
                if hit[0] is None:
                    break
                if last is None or (hit[0] - last).length > 1e-7:
                    n += 1
                last = hit[0]; o = hit[0] + D * 1e-7
            votes += n % 2
        return votes >= 3

    def world_box(self):
        M = np.array(self.o.matrix_world)
        c = np.array([[x, y, z] for x in (self.lo[0], self.hi[0]) for y in (self.lo[1], self.hi[1]) for z in (self.lo[2], self.hi[2])])
        w = c @ M[:3, :3].T + M[:3, 3]
        return w.min(0), w.max(0)

    def world(self):
        M = np.array(self.o.matrix_world)
        V = np.array([v.co[:] for v in self.o.data.vertices], dtype=float)
        return V @ M[:3, :3].T + M[:3, 3]

    def depth_in(self, other):
        """Deepest point of this part's inside that is also inside `other` (inches, the smaller of the two depths)."""
        if not len(self.pts):
            return 0.0
        M = np.array(self.o.matrix_world); Oi = np.array(other.o.matrix_world.inverted())
        W = self.pts @ M[:3, :3].T + M[:3, 3]
        L = W @ Oi[:3, :3].T + Oi[:3, 3]
        keep = np.all((L >= other.lo) & (L <= other.hi), axis=1) & (self.dep > TOL * IN)
        worst = 0.0
        for p, d in zip(L[keep], self.dep[keep]):
            if d <= worst * IN:
                continue
            q = Vector(p)
            if other.parity(q):
                hit = other.bvh.find_nearest(q)
                worst = max(worst, min(d, hit[3]) / IN)
        return worst


def _aabb(pts):
    return pts.min(0), pts.max(0)


def collisions(shapes, movers, skip):
    """Pairs (a, b, depth) where a moving part passes more than TOL into another part, at the current pose."""
    box = {n: s.world_box() for n, s in shapes.items()}
    tol = TOL * IN
    out = []
    names = list(shapes)
    for a in movers:
        for b in names:
            if a == b or (b in movers and b < a) or skip(a, b):
                continue
            (alo, ahi), (blo, bhi) = box[a], box[b]
            if np.any(alo > bhi + tol) or np.any(blo > ahi + tol):
                continue
            d = max(shapes[a].depth_in(shapes[b]), shapes[b].depth_in(shapes[a]))
            if d > TOL:
                out.append((a, b, round(d, 3)))
    return out


def scenarios(F, P, roles=None, lock_word="thumbturn"):
    """The function's truth table (docs/MORTISE-LOCKS.md section 3) as input sweeps with what must move and stay.
    roles: this lock's part name for each role named below (e.g. Corbin Russwin "Guard Lever" = "Deadlocking Lever")."""
    rn = (roles or {}).get
    S = []
    locked_base = ({} if P["always_locked"] else {"turn": P["turn_deg"]} if P["lock_by_turn"]
                   else {"key": -P["key_lock"]} if P["lock_by_key"] else None)
    can_lock = locked_base is not None
    if F.get("trim_out"):
        if P["always_locked"]:
            S.append(("outside lever is always locked", {}, {"lever": P["lever_max"]}, [], [rn("Latchbolt", "Latchbolt")]))
        else:
            S.append(("outside lever retracts the latch", {}, {"lever": P["lever_max"]}, [rn("Latchbolt", "Latchbolt"), rn("Case Hub", "Case Hub"), rn("Guard Lever", "Guard Lever")], [rn("Cap Hub", "Cap Hub")]))
            if can_lock:
                S.append(("outside lever is stopped when locked", locked_base, {"lever": P["lever_max"]}, [], [rn("Latchbolt", "Latchbolt")]))
    if F.get("trim_in"):
        S.append(("inside lever retracts the latch", {}, {"lever_in": P["lever_max"]}, [rn("Latchbolt", "Latchbolt"), rn("Cap Hub", "Cap Hub"), rn("Guard Lever", "Guard Lever")], [rn("Case Hub", "Case Hub")]))
        if can_lock and F.get("trim_out"):
            S.append(("inside lever works when locked", locked_base, {"lever_in": P["lever_max"]}, [rn("Latchbolt", "Latchbolt")], [rn("Case Hub", "Case Hub")]))
    if P["lock_by_turn"]:
        S.append((f"{lock_word} locks the outside lever", {}, {"turn": P["turn_deg"]}, [rn("Locking Piece", "Locking Piece"), rn("Control Hub", "Control Hub")], [rn("Latchbolt", "Latchbolt")]))
    if P["lock_by_key"]:
        S.append(("key locks the outside lever", {}, {"key": -P["key_lock"]}, [rn("Locking Piece", "Locking Piece"), rn("Control Hub", "Control Hub")], [rn("Latchbolt", "Latchbolt")]))
    if F.get("cyl_out") and F.get("key_retracts", True):
        base = locked_base if (can_lock and not P["always_locked"]) else {}
        moves = [rn("Latchbolt", "Latchbolt"), rn("Cylinder Latch Lever", "Cylinder Latch Lever")] + ([rn("Locking Piece", "Locking Piece")] if base and P["lock_by_key"] else [])
        S.append(("key unlocks and retracts the latch" if base and P["lock_by_key"] else "key retracts the latch (outside lever locked)" if base else "key retracts the latch", base, {"key": P["key_max"]}, moves, []))
    if F.get("cyl_in"):
        S.append(("inside key retracts the latch", {}, {"key_in": P["key_max"]}, [rn("Latchbolt", "Latchbolt")], []))
    S.append(("door opens: guard bolt springs out, guard lever drops", {}, {"guard": 1.0}, [rn("Guard Bolt", "Guard Bolt"), rn("Guard Lever", "Guard Lever")], [rn("Latchbolt", "Latchbolt")]))
    return S


def _centroids(shapes):
    """World vertex positions (inches) per part; a part's movement is its largest vertex displacement."""
    return {n: s.world() / IN for n, s in shapes.items()}


def check(MECH, P, F, parts, allow=(), roles=None, lock_word="thumbturn"):
    """Run every scenario: truth table + no part passing through another at 6 steps. Returns the manifest's mech.check.
    Parts that move as one rigid piece are not tested against each other; `allow` lists (prefix, prefix) pairs that touch
    by design (a spring's end on its seat or post)."""
    spec = {n: _spec_for(n, MECH) for n in parts}
    rigid = {n: "|".join(str(id(x)) if callable(x) else repr(x) for x in MECH[k]) for n, k in spec.items()}
    def skip(a, b):
        if a in rigid and b in rigid and rigid[a] == rigid[b]:
            return True
        return any((a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)) for x, y in allow)
    shapes = {o.name: _Shape(o) for o in bpy.context.scene.objects if o.type == "MESH"}
    movers = [n for n in parts if n in shapes]
    rows, ok = [], True
    rest_vals = rule(P, {})
    apply_pose(parts, rest_vals)
    hits = collisions(shapes, movers, skip)
    rows.append({"scenario": "at rest (door closed, latch out)", "pass": not hits, "collisions": hits})
    ok &= not hits
    for title, base, sweep, must_move, must_stay in scenarios(F, P, roles, lock_word):
        prob, allhits = [], []
        for t in (0.0, 0.1, 0.25, 0.5, 0.75, 1.0):
            I = dict(base); I.update({k: v * t for k, v in sweep.items()})
            apply_pose(parts, rule(P, I))
            for h in collisions(shapes, movers, skip):
                if h[:2] not in [x[:2] for x in allhits]:
                    allhits.append(h)
        apply_pose(parts, rule(P, dict(base)))
        cb = _centroids(shapes)
        I = dict(base); I.update(sweep)
        apply_pose(parts, rule(P, I))
        c1 = _centroids(shapes)
        for n in must_move:
            hit = [k for k in shapes if k == n or k.startswith(n + " ")] or [n]
            d = max((float(np.linalg.norm(c1[k] - cb[k], axis=1).max()) for k in hit if k in c1), default=0.0)
            need = 0.70 if n == "Latchbolt" else 0.02
            if d < need:
                prob.append(f"{n} should move (moved {d:.3f} in)")
        for n in must_stay:
            hit = [k for k in shapes if k == n]
            d = max((float(np.linalg.norm(c1[k] - cb[k], axis=1).max()) for k in hit), default=0.0)
            if d > 0.01:
                prob.append(f"{n} should not move (moved {d:.3f} in)")
        good = not prob and not allhits
        ok &= good
        rows.append({"scenario": title, "inputs": I, "pass": good, "problems": prob, "collisions": allhits})
    apply_pose(parts, rest_vals)
    return {"pass": ok, "tol_in": TOL, "rows": rows}


def selftest_rows(P):
    """Inputs -> mechanism values, for the viewer's test (src/models/mortise.ts must give the same numbers)."""
    cases = [{}, {"lever": 15}, {"lever": 30}, {"lever_in": 30}, {"turn": 90, "lever": 30}, {"turn": 45},
             {"key": -30}, {"key": 60}, {"turn": 90, "key": 110}, {"guard": 1}, {"lever": 1}, {"key_in": 80}]
    return [{"in": c, "out": {k: round(v, 5) for k, v in rule(P, c).items()}} for c in cases]


def build_mech(MECH, G, L0, F, allow=()):
    """Everything the manifest needs. Run after tagging, before an LH mirror."""
    P = solve(G, F)
    if not F.get("key_retracts", True):
        P["retract_key"] = [[r[0], 0.0] for r in P["retract_key"]]
        P["keylever"] = [[r[0], 0.0] for r in P["keylever"]]
    parts = bake(MECH, P, L0)
    chk = check(MECH, P, F, parts, allow, G.get("roles"), G.get("lock_word", "thumbturn"))
    inputs = {}
    if F.get("trim_out"):
        inputs["lever"] = {"label": "Outside lever (°)", "range": [0, P["lever_max"]]}
    if F.get("trim_in"):
        inputs["lever_in"] = {"label": "Inside lever (°)", "range": [0, P["lever_max"]]}
    if F.get("turn"):
        inputs["turn"] = {"label": G.get("turn_label", "Thumbturn (°)"), "range": [0, P["turn_deg"]]}
    if F.get("cyl_out"):
        inputs["key"] = {"label": "Outside key (°, - locks)" if P["lock_by_key"] or P["lock_by_turn"] else "Outside key (°)",
                         "range": [-P["key_lock"] if P["lock_by_key"] else 0, P["key_max"]]}
    if F.get("cyl_in"):
        inputs["key_in"] = {"label": "Inside key (°, - locks)", "range": [-P["key_lock"], P["key_max"]]}
    inputs["guard"] = {"label": "Door open: guard bolt out (0-1)", "range": [0, 1]}
    return {"kind": "mortise", "params": P, "inputs": inputs, "parts": parts, "check": chk, "selftest": selftest_rows(P)}


def mirror_x(mech):
    """LH: mirror the baked tables through the YZ plane (the lock body is mirrored the same way)."""
    for t in mech["parts"].values():
        for r in t["T"]:
            r[0] = -r[0]; r[4] = r[4]; r[5], r[6] = -r[5], -r[6]
    return mech
