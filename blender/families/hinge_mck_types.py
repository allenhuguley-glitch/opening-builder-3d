"""McKinney swing clear, half mortise, half surface and spring hinges: the person's approved Dropbox models
(Claude Master/Opening Builder Models, 12/11), built by their own scripts, vendored unchanged in families/dropbox/_scripts:
  hinge_swingclear_v02.py        TA2895 (4-1/2, 5), T4A3795 (4-1/2, 5)          templates 55353, 55354, 55358, 55359
  hinge_mckinney_half_spring_v01 TA2774, T4A3784 (half mortise), TA2772, T4A3782 (half surface), T4A3789, T4A3796
                                 (swing clear half types), 1502 (spring)       templates 55361-55379, 210-15, 540-98
This wrapper only points the scripts at the vendored copies, stops before their Blender timer, and adds what the program
needs: part tags, the ordered finish, a screw in every countersunk hole (person's rule 12/14), motion and manifest.
Pin axis = Z through the origin (as the scripts). Swing clear and spring are built open 180, half types open 90 (flat).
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
            tag(o, "Ball bearing", "3", (0, -1.0, 0), "", pn)
        elif o.name in names:
            c, it, ex, mv = names[o.name]; tag(o, c, it, ex, mv, pn)
        o["obm_source"] = f"{script} (person's approved Dropbox model {jname})"

    # a screw in every countersunk hole, carried by its leaf
    import fasteners as F
    hd, size, ln, desc = SCREW
    n = {}
    for leaf_name, at, d in HOLES:
        leaf = O.get(leaf_name)
        if not leaf:
            continue
        bm_tree = BVHTree.FromObject(leaf, bpy.context.evaluated_depsgraph_get())
        p = at * IN
        if bm_tree.find_nearest(p)[3] > 0.01 * IN:     # the script turned this leaf after drilling it (opened 180)
            R = Matrix.Rotation(math.pi, 3, 'Z'); at, d = R @ at, R @ d
        side = leaf_name.split()[0]
        n[side] = n.get(side, 0) + 1
        s = F.screw(f"{side} Leaf Screw {n[side]}", hd, size, ln, tuple(at), tuple(d), steel)
        tag(s, f"Hinge screw, {side.lower()} leaf ({desc})", "6", (0, -1.2, 0), "", pn)
        s["obm_source"] = "hole from " + script + "; screw size ESTIMATE (standard furnished #12-24 x 1/2 FH)"
        parent(s, leaf)
    H = S["H"]
    return {
        "family": "hinge_mck_types", "spec": spec, "kind": kind, "part_number": pn,
        "source": f"person's approved Dropbox model {jname}, built by {script} (unchanged copy)",
        "estimates": [l.strip() for l in (g.get("__doc__") or "").split("\n") if "estimate" in l.lower()]
                     + ["hinge screws #12-24 x 1/2 FH (standard furnished; catalog check pending)"],
        "nonmanifold": rep,
        "axes": {"up": "Z (Blender) = Y (program)", "pin_axis": "origin"},
        "motions": {"swing": {"type": "rotate", "axis": [0, 0, 1], "origin": [0, 0, 0], "range_deg": [0, 90 if half else 180]}},
        "published": [
            {"label": "Leaf height", "value": H, "tol": 0.005, "measure": {"kind": "size", "node": "Frame Leaf", "axis": "z"}},
        ],
    }
