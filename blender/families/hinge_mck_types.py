"""McKinney swing clear, half mortise, half surface and spring hinges: the person's approved Dropbox models
(Claude Master/Opening Builder Models, 12/11), built by their own scripts, vendored unchanged in families/dropbox/_scripts:
  hinge_swingclear_v02.py        TA2895 (4-1/2, 5), T4A3795 (4-1/2, 5)          templates 55353, 55354, 55358, 55359
  hinge_mckinney_half_spring_v01 TA2774, T4A3784 (half mortise), TA2772, T4A3782 (half surface), T4A3789, T4A3796
                                 (swing clear half types), 1502 (spring)       templates 55361-55379, 210-15, 540-98
This wrapper only points the scripts at the vendored copies, stops before their Blender timer, and adds what the program
needs: part tags, the ordered finish, a screw in every countersunk hole (person's rule 12/14), motion and manifest.
Pin axis = Z through the origin (as the scripts). Swing clear and spring are built open 180, half types open 90 (flat).
v02 (12/14, person "Rebuild the 10 McKinney hinges"; Inspector v0.37.0 rejected 10 of these), from McKinney catalog
MDI 1010289 and the templates named in src/research/doclists.ts:
  - NRP set screw on the half mortise (TA2774, T4A3784) and half surface (TA2772, T4A3782) hinges: catalog p.51-55
    "The pin is held in place by an NRP set screw"; p.10 "a set screw is driven into the barrel ... inaccessible when
    the door is in the closed position". Centre frame knuckle, pointing between the leaves when the door is closed
    (the side that is inaccessible); the exact angle is not given (estimate, labeled).
  - Half surface door leaves (TA2772, T4A3782, T4A3796): catalog "door leaf is applied full surface with thru bolts
    and grommet nuts"; fastener chart p.27: 2 x 1/4-20 thru bolts, oval Phillips head machine screw with grommet nut;
    standard door 1-3/4" (catalog: "specify if the door thickness is greater than 1-3/4").
  - T4A3789 jamb leaf (face applied): 1/2 x 1/4-20 FH machine screws (template 210-15, MDI 1010620).
  - Other leaves: 1/2 x 12-24 FH machine screws (fastener chart p.27, templates).
  - TA/T4A bearings named as the catalog furnishes them (p.10: oil-impregnated; TB/T4B = ball bearing).
  - 1502: concealed bearings at the two knuckle joints (template 540-98 "Concealed Bearing Adjustable Spring Hinge");
    their size is not given (estimate, labeled), recessed into the knuckles so they stay hidden.
"""
import os, math
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from obm_core import finish_mat, finish_variant, tag, parent, IN

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dropbox")
SC, HS = "hinge_swingclear_v02.py", "hinge_mckinney_half_spring_v01.py"
# spec -> (script, the script's job name, kind)
SPECS = {
    "TA2895 4-1/2 x 4-1/2": (SC, "McKinney_TA2895_Hinge4.5x4.5_NA_v02", "swing clear"),
    "TA2895 5 x 4-1/2": (SC, "McKinney_TA2895_Hinge5x4.5_NA_v02", "swing clear"),
    "T4A3795 4-1/2 x 4-1/2": (SC, "McKinney_T4A3795_Hinge4.5x4.5_NA_v01", "swing clear"),
    "T4A3795 5 x 4-1/2": (SC, "McKinney_T4A3795_Hinge5x4.5_NA_v01", "swing clear"),
    "TA2774 4-1/2 x 4-1/2": (HS, "McKinney_TA2774_Hinge4.5x4.5_NA_v01", "half mortise"),
    "TA2774 5 x 4-1/2": (HS, "McKinney_TA2774_Hinge5x4.5_NA_v01", "half mortise"),
    "T4A3784 4-1/2 x 4-1/2": (HS, "McKinney_T4A3784_Hinge4.5x4.5_NA_v01", "half mortise"),
    "TA2772 4-1/2 x 4-1/2": (HS, "McKinney_TA2772_Hinge4.5x4.5_NA_v01", "half surface"),
    "TA2772 5 x 4-1/2": (HS, "McKinney_TA2772_Hinge5x4.5_NA_v01", "half surface"),
    "T4A3782 4-1/2 x 4-1/2": (HS, "McKinney_T4A3782_Hinge4.5x4.5_NA_v01", "half surface"),
    "T4A3782 5 x 4-1/2": (HS, "McKinney_T4A3782_Hinge5x4.5_NA_v01", "half surface"),
    "T4A3789 5 x 4-1/2": (HS, "McKinney_T4A3789_Hinge5x4.5_NA_v02", "swing clear half mortise"),
    "T4A3796 5 x 4-1/2": (HS, "McKinney_T4A3796_Hinge5x4.5_NA_v01", "swing clear half surface"),
    "1502 4-1/2 x 4-1/2": (HS, "McKinney_1502_Hinge4.5x4.5_NA_v01", "spring"),
}
SCREW = ("FH", "#12", 0.5, "#12-24 x 1/2\" flat head machine screw (metal door and frame)")
JAMB_14 = ("FH", "1/4", 0.5, "1/2 x 1/4-20 flat head machine screw (template 210-15)")
BOLT = ("OH", "1/4", 2.0, "thru-bolt 2 x 1/4-20 oval Phillips head machine screw (catalog p.27)")
DOOR_T = 1.75          # standard door thickness the packed bolt fits (catalog)
GN_LEN = 0.75          # grommet nut barrel: not given (estimate)
HOLES = []


def _hook(ns):
    """Record every countersunk hole the script cuts (a revolved cutter named 'h'), before the boolean removes it."""
    orig = ns["_bool"]

    def _bool(base, other, op):
        if op == 'DIFFERENCE' and other.name.startswith("h") and len(other.data.vertices) == 6 * 64:
            v = [other.matrix_world @ p.co for p in other.data.vertices]
            ring = lambda k: sum(v[k * 64:(k + 1) * 64], Vector()) / 64
            HOLES.append((base.name, ring(2) / IN, (ring(4) - ring(2)).normalized()))
        return orig(base, other, op)
    ns["_bool"] = _bool


def _load(script):
    src = open(os.path.join(DIR, "_scripts", script)).read()
    src = src.replace('root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")', "root = _DIR")
    src = src.replace('ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns)',
                      'ns = {}; exec(open(root + "/_scripts/hinge_lib.py").read(), ns); _HOOK(ns)', 1)
    src = src[:src.rindex("st = bpy.app.driver_namespace")]
    g = {"__name__": "obm_dropbox", "_DIR": DIR, "_HOOK": _hook}
    exec(compile(src, script, "exec"), g)
    return g


def _dir_angle(o):
    v = [o.matrix_world @ p.co for p in o.data.vertices]
    c = sum(v, Vector()) / len(v)
    return math.atan2(c.y, c.x)


def _nrp(S, frame, pin, door, m, pn):
    """NRP set screw in the centre frame knuckle (z = 0), facing between the leaves when the door is closed."""
    from obm_core import revolve, prism, boolean
    R, RP = S["D"] / 2, S["pin_r"]; RI = RP + 0.003
    dg = bpy.context.evaluated_depsgraph_get()
    tf, td = BVHTree.FromObject(frame, dg), BVHTree.FromObject(door, dg)
    fa = _dir_angle(frame)
    closed = math.pi / 2                         # half types are built open 90 (flat); closed = door turned 90
    da = _dir_angle(door) + closed
    bis = math.atan2(math.sin(fa) + math.sin(da), math.cos(fa) + math.cos(da))
    best = None
    for k in range(72):                          # clear of the frame neck and the door leaf (open and closed)
        a = math.radians(5 * k)
        u = Vector((math.cos(a), math.sin(a), 0))
        o = u * (R + 0.003) * IN
        if tf.ray_cast(o, u, 0.25 * IN)[0] or td.ray_cast(o, u, 0.25 * IN)[0]:
            continue
        uc = Matrix.Rotation(-closed, 3, 'Z') @ u
        if td.ray_cast(uc * (R + 0.003) * IN, uc, 0.25 * IN)[0]:
            continue
        dev = abs(math.atan2(math.sin(a - bis), math.cos(a - bis)))
        if best is None or dev < best[0]:
            best = (dev, a)
    a = best[1] if best else bis
    q = Vector((0, 0, 1)).rotation_difference(Vector((math.cos(a), math.sin(a), 0))).to_matrix().to_4x4()
    cut = revolve([(0.0005, RI - 0.05), (0.072, RI - 0.05), (0.072, R + 0.05), (0.0005, R + 0.05)], "c", m, 48)
    cut.data.transform(q); boolean(frame, cut, 'DIFFERENCE')
    boolean(pin, revolve([(RP - 0.025, -0.08), (RP + 0.05, -0.08), (RP + 0.05, 0.08), (RP - 0.025, 0.08)], "g", m), 'DIFFERENCE')
    rin, rout = RP - 0.022, R - 0.008
    scr = revolve([(0.0005, rin), (0.06, rin), (0.07, rin + 0.012), (0.07, rout - 0.01), (0.06, rout), (0.0005, rout)], "NRP Set Screw", m, 48)
    boolean(scr, prism([(0.036 * math.cos(i * math.pi / 3), 0.036 * math.sin(i * math.pi / 3)) for i in range(6)], rout - 0.07, rout + 0.05, m), 'DIFFERENCE')
    scr.data.transform(q)
    tag(scr, "NRP set screw", "7", (1.2, -0.4, 0), "", pn)
    scr["obm_source"] = "catalog MDI 1010289 p.10 and p.51-55 (pin held by an NRP set screw); size and angle ESTIMATE"
    parent(scr, frame)
    return f"no document gives it: NRP set screw size and angle ({math.degrees(a):.0f} deg, centre frame knuckle, between the leaves when closed)"


def _concealed_bearings(S, frame, door, m, pn):
    """1502: a bearing hidden in a recess at each joint between the frame and door knuckles."""
    from obm_core import revolve, boolean
    R, RP = S["D"] / 2, S["pin_r"]; RI = RP + 0.003
    ri, ro, h = RI + 0.006, R - 0.035, 0.04
    for k, z in enumerate((1.55, -1.55)):        # joints of the script's spring stack F / D / F
        for leaf in (frame, door):
            boolean(leaf, revolve([(ri - 0.002, z - h - 0.003), (ro + 0.003, z - h - 0.003), (ro + 0.003, z + h + 0.003), (ri - 0.002, z + h + 0.003)], "r", m, 64), 'DIFFERENCE')
        b = revolve([(ri, z - h), (ro, z - h), (ro, z + h), (ri, z + h)], f"Concealed Bearing {k + 1}", m, 64)
        tag(b, "Concealed bearing (knuckle joint)", "3", (0, -1.0, 0), "", pn)
        b["obm_source"] = "template 540-98 (MDI 1010578) title: Concealed Bearing Adjustable Spring Hinge; size ESTIMATE"
    return "no document gives it: concealed bearing size (ring in a recess at each knuckle joint)"


def build(job):
    spec = job["spec"]
    if spec not in SPECS:
        raise ValueError(f"{spec}: not one of the Dropbox hinge models ({', '.join(SPECS)})")
    script, jname, kind = SPECS[spec]
    pn = job.get("part_number", "")
    HOLES.clear()
    g = _load(script)
    if script == SC:
        name, S, J = next(j for j in g["JOBS"] if j[0] == jname)
        g["ns"]["_stack"] = g["stack4"] if J["heavy"] else g["std_stack"]
        rep = g["build"](S, J)
    else:
        S = next(j for j in g["JOBS"] if j["name"] == jname)
        rep = g["build"](S)
    for o in list(bpy.data.objects):          # the script's cutters are removed by its booleans; keep meshes only
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
    half = kind in ("half mortise", "half surface")
    fin = job.get("finish", "US26D")
    steel = finish_mat(fin); brg = finish_variant(fin, "Bearing", rough_scale=0.65)
    O = bpy.data.objects
    for o in O:
        o.data.materials.clear(); o.data.materials.append(brg if o.name.startswith("Bearing") else steel)
    names = {"Frame Leaf": ("Frame leaf", "1", (1.5, 0, 0), ""), "Door Leaf": ("Door leaf", "2", (-1.5, 0, 0), "swing"),
             "Pin": ("Pin with top tip", "4", (0, 0, 3.0), ""), "Bottom Plug": ("Bottom plug (tip)", "5", (0, 0, -2.0), ""),
             "NRP Set Screw": ("NRP set screw", "7", (1.2, -0.4, 0), ""), "Spring Core": ("Spring core (estimate)", "8", (0, 0, 3.0), ""),
             "Adjustment Cap": ("Spring adjustment cap", "9", (0, 0, 3.5), "")}
    for o in list(O):
        if o.name.startswith("Bearing"):
            tag(o, "Oil-impregnated bearing" if spec.startswith(("TA", "T4A")) else "Bearing", "3", (0, -1.0, 0), "", pn)
        elif o.name in names:
            c, it, ex, mv = names[o.name]; tag(o, c, it, ex, mv, pn)
        o["obm_source"] = f"{script} (person's approved Dropbox model {jname})"

    extra = []
    if kind in ("half mortise", "half surface"):
        extra.append(_nrp(S, O["Frame Leaf"], O["Pin"], O["Door Leaf"], steel, pn))
    if kind == "spring":
        extra.append(_concealed_bearings(S, O["Frame Leaf"], O["Door Leaf"], brg, pn))
    # a fastener in every countersunk hole, carried by its leaf
    import fasteners as F
    n = {}
    for leaf_name, at, d in HOLES:
        side = leaf_name.split()[0]
        if side == "Door" and kind in ("half surface", "swing clear half surface"):
            hd, size, ln, desc = BOLT
        elif side == "Frame" and kind == "swing clear half mortise":
            hd, size, ln, desc = JAMB_14
        else:
            hd, size, ln, desc = SCREW
        leaf = O.get(leaf_name)
        if not leaf:
            continue
        bm_tree = BVHTree.FromObject(leaf, bpy.context.evaluated_depsgraph_get())
        p = at * IN
        if bm_tree.find_nearest(p)[3] > 0.01 * IN:     # the script turned this leaf after drilling it (opened 180)
            R = Matrix.Rotation(math.pi, 3, 'Z'); at, d = R @ at, R @ d
        n[side] = n.get(side, 0) + 1
        s = F.screw(f"{side} Leaf Screw {n[side]}", hd, size, ln, tuple(at), tuple(d), steel)
        bolt = desc.startswith("thru-bolt")
        tag(s, f"{'Thru-bolt' if bolt else 'Hinge screw'}, {side.lower()} leaf ({desc})", "6", (0, -1.2, 0), "", pn)
        s["obm_source"] = "hole from " + script + "; fastener from McKinney catalog MDI 1010289 p.27 fastener chart / template"
        parent(s, leaf)
        if bolt:
            far = Vector(at) + Vector(d) * (S["T"] + DOOR_T)
            gn = F.grommet_nut(f"{side} Grommet Nut {n[side]}", "1/4", GN_LEN, tuple(far), tuple(-Vector(d)), steel)
            tag(gn, "Grommet nut for door-leaf thru-bolt (far face of a 1-3/4\" door)", "7", (0, 1.2, 0), "", pn)
            gn["obm_source"] = "catalog p.27 (thru bolts & grommet nut); barrel and head sizes ESTIMATE"
            parent(gn, leaf)
    H = S["H"]
    return {
        "family": "hinge_mck_types", "spec": spec, "kind": kind, "part_number": pn,
        "source": f"person's approved Dropbox model {jname}, built by {script} (unchanged copy)",
        "estimates": [l.strip() for l in (g.get("__doc__") or "").split("\n") if "estimate" in l.lower()]
                     + ["note: fasteners per McKinney catalog MDI 1010289 p.27 fastener chart and the template"]
                     + [e for e in extra if e]
                     + (["no document gives it: grommet nut barrel 3/4\" and head sizes (proportions); door 1-3/4\" (catalog standard)"]
                        if kind in ("half surface", "swing clear half surface") else []),
        "nonmanifold": rep,
        "axes": {"up": "Z (Blender) = Y (program)", "pin_axis": "origin"},
        "motions": {"swing": {"type": "rotate", "axis": [0, 0, 1], "origin": [0, 0, 0], "range_deg": [0, 90 if half else 180]}},
        "published": [
            {"label": "Leaf height", "value": H, "tol": 0.005, "measure": {"kind": "size", "node": "Frame Leaf", "axis": "z"}},
        ],
    }
