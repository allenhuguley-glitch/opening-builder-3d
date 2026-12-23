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
from obm_core import tag, IN, finish_mat, mat, cylinder, box, boolean, revolve
from families import lever_cr_outlines

# ---- Lever x rose trim parts (person's rule: every part and fastener on the parts manual page) ----
# Parts manual 45556-11/26, locks made after Jan 2016 (MDI 1048101) p.55 "Lever or Knob x Rose"; part numbers p.58,
# p.69, p.71, p.74-76; sectional trim installation instructions FM475 (MDI 1060532) p.3-4; template T30600-13 (MDI 1059160).
DOOR = 1.75                       # ASSUMPTION: standard 1-3/4" door (T30600-13: "1-3/4 Min. Standard"); part numbers below are the 1-3/4" ones
OUTSIDE_LEVER_PN = {"Armstrong": "670F73", "Citation": "670F66", "Dirke": "670F67/670F68", "Essex": "670F69",
                    "Lustra": "670F70", "Newport": "670F72", "Princeton": "670F74", "Regis": "670F71"}   # p.58, 1-3/4" door
POST_Z = 0.75                     # T30600-13: two 3/8 dia thru holes 1-1/2 apart, 3/4 each side of the lever centreline
TRIM_SRC = ("; parts manual 45556-11/26 (MDI 1048101) p.55 lever x rose, p.58 levers, p.69 rose packet 487F08, p.71 adapter "
            "packet 466F41, p.74 adjusting bolt 483F35-8, p.76 nylon bushing 698F229; installation instructions FM475 "
            "(MDI 1060532) p.3 steps 5-7; template T30600-13 (MDI 1059160)")


INSIDE_LEVER_PN = {"Armstrong": "670F37", "Citation": "670F30", "Dirke": "670F31/670F32", "Essex": "670F33",
                   "Lustra": "670F34", "Newport": "670F36", "Princeton": "670F38", "Regis": "670F35"}    # p.58
DOWEL_Y = 0.55    # dowel screw / adjusting bolt cross hole, behind the inside door face (no document gives it)


def _plate(name, side, steel):
    """Adapter plate: one turned piece with the threaded rim the rose screws onto (FM475 step 6) and the bushing bore."""
    plate = revolve([(0.30, 0.0), (1.0, 0.0), (1.0, -0.20), (0.92, -0.20), (0.92, -0.06), (0.30, -0.06)], name, steel, 90, 'Y')   # 90: no lathe edge on the screw holes at 12 and 6 o'clock
    import bmesh
    bm = bmesh.new(); bm.from_mesh(plate.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(plate.data); bm.free()   # close the lathe seam
    if side == "inside":     # countersunk clearance holes for the two #8-32 flat head screws
        for z in (POST_Z, -POST_Z):
            boolean(plate, cylinder("h", 0.09, -0.1, 0.1, steel, 24, 'Y', (0, 0, z)), 'DIFFERENCE')
    tag(plate, f"Adapter plate, {side} (adapter packet 466F41)", "A", (0, -0.9, 0), "", "466F41")
    return plate


def trim_pack(design, rose_obj, pn, side="outside"):
    """One side of the lever x rose trim on a 1-3/4" door (inside and outside trim are separate files, person's rule).
    Outside: spindle of the outside lever & spindle assembly, outside adapter plate (466F41) with its two tapped posts,
    nylon bushing 698F229, and the adjusting bolt 483F35-8 that holds the outside lever from the opposite side
    (FM475 p.3 step 7). Inside: inside adapter plate (466F41), the packet's two #8-32 flat head undercut screws into
    the outside plate's posts (FM475 fig 10), nylon bushing and the dowel screw 483F30 that holds the inside lever on
    the adjusting bolt (FM475 p.4 step 8, fig 14-15). Door face y=0, trim toward -y, door toward +y."""
    import fasteners as F
    from obm_core import parent
    steel = mat("Steel", (0.6, 0.6, 0.62), 0.4, 1.0)
    nylon = mat("Nylon", (0.93, 0.92, 0.88), 0.6, 0.0)
    fixed, moving = [], []
    fixed.append(_plate("Adapter Plate", side, steel))
    bush = cylinder("Nylon Bushing", 0.30, -0.25, 0.0, nylon, 48, 'Y')          # bearing in the plate bore: does not turn
    boolean(bush, cylinder("h", 0.20, -0.4, 0.1, nylon, 48, 'Y'), 'DIFFERENCE')
    tag(bush, "Nylon bushing 698F229", "NB", (0, -1.4, 0), "", "698F229"); fixed.append(bush)
    est = ["no document gives it: adapter plate diameter, thickness and threaded rim (parts manual p.55 and FM475 fig 10-11 show the shape only); sized to sit inside the 2-1/4 A rose",
           "no document gives it: nylon bushing 698F229 size (fits the adapter plate bore)"]
    if side == "outside":
        lpn = OUTSIDE_LEVER_PN[design]
        h = 0.3125 / 2                                              # square spindle
        sp = box("Spindle", -h, h, -1.0, DOOR - 0.45, -h, h, steel)
        tag(sp, f"Spindle (outside lever & spindle assembly {lpn})", "S", (0, 1.6, 0), "lever", lpn); moving.append(sp)
        bolt = cylinder("Adjusting Bolt", 0.17, DOOR - 0.45, DOOR + 0.80, steel, 32, 'Y')
        boolean(bolt, cylinder("thread", 0.095, DOOR - 0.95, DOOR - 0.44, steel, 24, 'Y'), 'UNION')   # threads into the spindle end
        boolean(bolt, cylinder("dowel hole", 0.07, -0.3, 0.3, steel, 24, 'Z', (0, DOOR + DOWEL_Y, 0)), 'DIFFERENCE')  # FM475 fig 15
        tag(bolt, "Adjusting bolt 483F35-8 (1-3/4\" door; its end sits in the inside lever's hub)", "AB", (0, 3.0, 0), "lever", "483F35-8")
        moving.append(bolt)
        for k, z in enumerate((POST_Z, -POST_Z), 1):                                # posts through the template's 3/8 holes
            post = cylinder(f"Adapter Plate Post {k}", 0.15625, 0.0, DOOR - 0.06, steel, 32, 'Y', (0, 0, z))
            boolean(post, cylinder("tap", 0.06, DOOR - 0.6, DOOR, steel, 16, 'Y', (0, 0, z)), 'DIFFERENCE')
            tag(post, "Adapter plate post, #8-32 tapped (outside adapter plate, adapter packet 466F41)", "A", (0, -0.9, 0), "", "466F41")
            fixed.append(post)
        est += ["no document gives it: adapter plate post diameter 5/16 (fits the template's 3/8 thru holes) and length to suit a 1-3/4 door",
                "no document gives it: spindle square size 5/16 and length; adjusting bolt diameter, thread and dowel hole position (parts manual p.74 names the parts only)"]
    else:
        for k, z in enumerate((POST_Z, -POST_Z), 1):
            s = F.screw(f"Adapter Screw {k}", "FH", "#8", 0.5, (0, -0.06, z), (0, 1, 0), steel)
            tag(s, "Machine screw #8-32 Phillips flat head undercut (adapter packet 466F41)", "G", (0, -1.2, 0), "", "466F41")
            fixed.append(s)
        dw = cylinder("Dowel Screw", 0.07, -0.50, -0.05, steel, 24, 'Z', (0, -DOWEL_Y, 0))   # up through the hub into the bolt's cross hole
        tag(dw, "Dowel screw 483F30 (comes with the inside lever)", "DS", (0, 0, -1.2), "lever", "483F30"); moving.append(dw)
        est += ["no document gives it: #8-32 adapter screw length (1/2 used; the packet names size and head only)",
                "no document gives it: dowel screw 483F30 size and position (FM475 fig 14-15 show it entering the hub from below into the adjusting bolt)"]
    for o in fixed + moving:
        o["obm_internal"] = True
    for o in fixed:
        parent(o, rose_obj)
    return {"estimates": est}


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
    g["fair"] = lever_cr_outlines.steady(g["fair"])             # same outline on every processor
    g["profiles_v02_saved"] = g["profiles"]
    exec(compile(open(os.path.join(DIR, "cr_levers_v03.py")).read(), "cr_levers_v03.py", "exec"), g)
    return g


def build(job):
    design = job.get("design", "Newport"); hand = job.get("hand", "RH")
    if design not in DESIGNS:
        raise ValueError(f"{design}: the Dropbox ML2000 levers are {', '.join(DESIGNS)}")
    pn = job.get("part_number", "")
    side = job.get("side", "outside")
    # the inside lever of a door points the other way when seen from its own side (LH door: outside lever -X, inside +X)
    geo_hand = hand if side == "outside" else {"LH": "RH", "RH": "LH"}[hand]
    g = _load()
    v03 = design in g["FRONT"]
    if v03:
        g["use_front"](design)                                  # v03: Design Lab front outline
    else:
        g["S"][design]["adj"] = json.load(open(os.path.join(DROP, "corbin_russwin_levers_v01_adj.json"))).get(design) or {}
    rep = g["build"](design, geo_hand, check=False)
    fin = finish_mat(job.get("finish", "US26D"))                # finishes are materials (person's rule)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(fin)
    rose_obj = next((o for o in bpy.data.objects if o.name == "Rose"), None)
    kit = trim_pack(design, rose_obj, pn, side) if job.get("trim_pack", True) else {"estimates": []}
    src = (f"v03: blade outline re-traced from ASSA ABLOY Design Lab (cr_levers_v03.py) on the person's Dropbox scripts v01/v02"
           if v03 else f"person's approved Dropbox model CorbinRusswin_ML2000_{design}Lever_{hand}_v02")
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True); continue
        if o.get("obm_component"):
            continue                                            # trim pack parts, already tagged
        if o.name.endswith("Lever"):
            full = len(o.data.polygons)
            if full > VIEW_FACES:
                md = o.modifiers.new("d", "DECIMATE"); md.ratio = VIEW_FACES / full
                bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=md.name)
            lpn = OUTSIDE_LEVER_PN[design] if side == "outside" else INSIDE_LEVER_PN[design]
            tag(o, f"Lever, {design} (cast), " + (f"outside lever & spindle assembly {lpn}" if side == "outside" else f"inside lever {lpn}"),
                "L", (0, -1.2, 0), "lever", lpn)
            o["obm_source"] = f"corbin_russwin_levers_v02.py ({src}); {full} faces reduced to {len(o.data.polygons)} for the viewer"
        elif o.name == "Rose":
            tag(o, "A rose 2-1/4 (wrought), rose packet 487F08", "R", (0, -0.6, 0), "", "487F08")
            o["obm_source"] = f"corbin_russwin_levers_v02.py ({src})"
    return {
        "family": "lever_cr_ml2000", "finish": job.get("finish", "US26D"), "design": design, "hand": hand, "side": side, "points": "+X" if geo_hand == "RH" else "-X", "part_number": pn,
        "source": f"{src}, built by corbin_russwin_levers_v02.py + v01 (unchanged copies); catalog 45300 (AADSS1006326)" + TRIM_SRC,
        "estimates": ["no document gives it: blade depth, shank and tube diameter, radii and rose profile (catalog 45300 gives length, projection and the 2-1/4 rose only)"] +
                     (["no document gives it: blade outline from Design Lab's front close-up (visualization tool, perspective camera); sizes from catalog 45300"] if v03 else []) +
                     kit["estimates"],
        "build": rep,
        "axes": {"up": "Z (Blender) = Y (program)", "door_face": "Y=0, trim toward -Y", "hub": "x=z=0"},
        "motions": {"lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 45]}},
        "published": [
            {"label": "Lever length (catalog 45300)", "value": rep.get("length"), "tol": 0.03, "measure": {"kind": "size", "node": f"{design} Lever", "axis": "x"}},
        ] if rep.get("length") else [],
    }
