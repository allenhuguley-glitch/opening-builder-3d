"""Corbin Russwin ML2000 lever trim (Armstrong, Citation, Dirke, Essex, Lustra, Newport, Princeton, Regis, each with
the A rose 2-1/4): the person's approved Dropbox models CorbinRusswin_ML2000_<Design>Lever_<hand>_v02, built by their
scripts, vendored unchanged in families/dropbox/_scripts:
  corbin_russwin_levers_v01.py (+ _adj.json)   outlines traced from catalog 45300 photos, the v01 builder
  corbin_russwin_levers_v02.py                 faired outlines and clean surfaces (execs the v01 builder as cr_levers.py)
  trim_parts.py (families/)                    the Sargent lever builder's trim parts library the v01 script execs
This wrapper points the scripts at those copies, builds one design and hand, reduces the lever to 40,000 faces for the
viewer (as the person's own .js export does), and adds part tags, the lever motion and the manifest.
Axes as the scripts: door face Y=0, trim toward -Y, hub at x=z=0. RH lever points +X, LH points -X.
"""
import os, json
import bpy
from obm_core import tag, IN, finish_mat

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)))
DROP = os.path.join(DIR, "dropbox", "_scripts")
DESIGNS = ("Armstrong", "Citation", "Dirke", "Essex", "Lustra", "Newport", "Princeton", "Regis")
VIEW_FACES = 40000


def _load():
    v1 = open(os.path.join(DROP, "corbin_russwin_levers_v01.py")).read()
    v1 = v1.replace('exec(open(BASE + "/Sargent Lever Builder/trim_parts.py").read())', "exec(open(_TRIM).read())")
    v2 = open(os.path.join(DROP, "corbin_russwin_levers_v02.py")).read()
    v2 = v2.replace('exec(open("/Users/allenhuguley/Documents/Claude Master/Projects/Corbin Russwin Mortise Levers/cr_levers.py").read())', "")
    g = {"__name__": "obm_dropbox", "_TRIM": os.path.join(DIR, "trim_parts.py")}
    exec(compile(v1, "corbin_russwin_levers_v01.py", "exec"), g)
    # v03 (Design Lab outlines): the round end at the hub is centred on the blade, not on the hub (zc_end; 0 = v02)
    v2 = v2.replace("top = z0[0]*e_; bot = z0[1]*e_; cr = top",
                    "zc = s.get(\"zc_end\", 0.0); top = zc + (z0[0]-zc)*e_; bot = zc + (z0[1]-zc)*e_; cr = top")
    exec(compile(v2, "corbin_russwin_levers_v02.py", "exec"), g)
    g["profiles_v02_saved"] = g["profiles"]
    exec(compile(open(os.path.join(DIR, "cr_levers_v03.py")).read(), "cr_levers_v03.py", "exec"), g)
    return g


def build(job):
    design = job.get("design", "Newport"); hand = job.get("hand", "RH")
    if design not in DESIGNS:
        raise ValueError(f"{design}: the Dropbox ML2000 levers are {', '.join(DESIGNS)}")
    pn = job.get("part_number", "")
    g = _load()
    v03 = design in g["FRONT"]
    if v03:
        g["use_front"](design)                                  # v03: Design Lab front outline
    else:
        g["S"][design]["adj"] = json.load(open(os.path.join(DROP, "corbin_russwin_levers_v01_adj.json"))).get(design) or {}
    rep = g["build"](design, hand, check=False)
    fin = finish_mat(job.get("finish", "US26D"))                # finishes are materials (person's rule)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(fin)
    src = (f"v03: blade outline re-traced from ASSA ABLOY Design Lab (cr_levers_v03.py) on the person's Dropbox scripts v01/v02"
           if v03 else f"person's approved Dropbox model CorbinRusswin_ML2000_{design}Lever_{hand}_v02")
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True); continue
        if o.name.endswith("Lever"):
            full = len(o.data.polygons)
            if full > VIEW_FACES:
                md = o.modifiers.new("d", "DECIMATE"); md.ratio = VIEW_FACES / full
                bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=md.name)
            tag(o, f"Lever, {design} (cast)", "1", (0, -1.2, 0), "lever", pn)
            o["obm_source"] = f"corbin_russwin_levers_v02.py ({src}); {full} faces reduced to {len(o.data.polygons)} for the viewer"
        elif o.name == "Rose":
            tag(o, "A rose 2-1/4 (wrought)", "2", (0, -0.6, 0), "", pn)
            o["obm_source"] = f"corbin_russwin_levers_v02.py ({src})"
    return {
        "family": "lever_cr_ml2000", "finish": job.get("finish", "US26D"), "design": design, "hand": hand, "part_number": pn,
        "source": f"{src}, built by corbin_russwin_levers_v02.py + v01 (unchanged copies); catalog 45300",
        "estimates": ["blade depth, shank and tube diameter, radii and rose profile (script note)"] +
                     (["blade outline from Design Lab's front close-up (visualization tool, perspective camera); sizes from catalog 45300"] if v03 else []) + [
                      "rose mounting (rose liner, screws) per the ML2000 installation instructions: not modeled yet"],
        "build": rep,
        "axes": {"up": "Z (Blender) = Y (program)", "door_face": "Y=0, trim toward -Y", "hub": "x=z=0"},
        "motions": {"lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 45]}},
        "published": [
            {"label": "Lever length (catalog 45300)", "value": rep.get("length"), "tol": 0.03, "measure": {"kind": "size", "node": f"{design} Lever", "axis": "x"}},
        ] if rep.get("length") else [],
    }
