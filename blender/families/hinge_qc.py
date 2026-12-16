"""McKinney TA2714 4-1/2 x 4-1/2 ElectroLynx QC4 / QC8 / QC12 (electrified hinge): the person's approved Dropbox models
(12/11), built the way their script does it: the TA2714 hinge (hinge_5k, proven equal to the Dropbox TA2714 v01 model),
then the person's hinge_ta2714_qc_v01.py (vendored unchanged in families/dropbox/_scripts) adds the eyelets, leads and
connectors. Door-side parts are carried by the door leaf.
v02 (12/15): eyelet centre moved to template 55438 (MDI 1253376, "QC Hinge (2 to 12 Wires)"): E 1.125 down from the
hinge end, F .688 in from the leaf's outer edge, both leaves. (55450 / MDI 1253377 is the QC x MM template.) The
person's script is left unchanged; its eyelet line is replaced here. No document gives the eyelet size, lead routing
or connector sizes (template 55438, instructions 51536 / MDI 1010839 p.1, catalog MDI 1010289 p.69 checked).
"""
import os
import bpy
from obm_core import tag, parent
from families import hinge_5k

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dropbox")
SCRIPT = "hinge_ta2714_qc_v01.py"
TEMPLATE = "McKinney template 55438 (MDI 1253376)"
E, F = 1.125, 0.688          # template 55438: wire location E from the hinge end, F from the leaf's outer edge
EYELET_V01 = "ex, ez, yb = sx*1.25, 2.25-1.15, G+T"


def build(job):
    q = int(job.get("qc", 4))
    if q not in (4, 8, 12):
        raise ValueError("QC must be 4, 8 or 12 (McKinney ElectroLynx)")
    pn = job.get("part_number", "")
    man = hinge_5k.build(dict(job, family="hinge_5k", spec="TA2714 4-1/2 x 4-1/2"))
    before = set(bpy.data.objects)
    src = open(os.path.join(DIR, "_scripts", SCRIPT)).read()
    src = src.replace('root = os.path.expanduser("~/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models")', "root = _DIR")
    src = src[:src.index("def build_one")]
    assert EYELET_V01 in src, "QC script eyelet line changed; update hinge_qc.py"
    W = 4.5                      # TA2714 4-1/2 open width: pin centre to leaf edge = W/2
    src = src.replace(EYELET_V01, f"ex, ez, yb = sx*{W / 2 - F!r}, {W / 2 - E!r}, G+T")
    g = {"__name__": "obm_dropbox", "_DIR": DIR}
    exec(compile(src, SCRIPT, "exec"), g)
    g["add_side"]("Frame", 1, g["WIRES"][q]); g["add_side"]("Door", -1, g["WIRES"][q])
    door = bpy.data.objects["Door Leaf"]
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True); continue
        n = o.name
        kind = ("Eyelet", "10") if "Eyelet" in n else ("Connector", "12") if "Connector" in n else ("Lead (cable jacket)", "11") if "Jacket" in n else ("Lead wire " + n.split("Wire ")[-1], "13")
        tag(o, f"{kind[0]} ({n.split()[0].lower()} side)", kind[1], (0, 1.5, -1.0), "", pn)
        o["obm_source"] = SCRIPT + " (person's approved Dropbox model McKinney_TA2714QC%d_Hinge4.5x4.5_NA_v01)" % q
        if n.startswith("Door"):
            parent(o, door)
    man.update({"family": "hinge_qc", "qc": q, "part_number": pn,
                "source": man["source"] + "; " + TEMPLATE + " sheet 1: eyelet centre E 1.125 from the hinge end, F .688 from "
                          "the leaf edge; QC install instructions 51536 (MDI 1010839) p.1: 8 position connector (2-8 wires), "
                          "8 + 4 position (10-12), wire colors by pin; McKinney catalog MDI 1010289 p.69 (EH-1): brass eyelets; "
                          + SCRIPT + " (person's approved Dropbox model)",
                "estimates": man["estimates"] + [
                    "no document gives it: eyelet size (flange .35 dia, barrel .24 dia, from the QC script); template 55438 "
                    "(MDI 1253376) draws the eyelet without a size, instructions 51536 (MDI 1010839) and catalog MDI 1010289 "
                    "p.69 give none",
                    "no document gives it: lead routing and length and connector sizes (QC script); instructions 51536 "
                    "(MDI 1010839) p.1 give connector positions and wire colors only"]})
    man["published"] = man.get("published", []) + [
        {"label": f"Eyelet centre E from the hinge end ({TEMPLATE})", "value": W / 2 - E, "tol": 0.01,
         "measure": {"kind": "dist", "a": "Frame Eyelet", "b": "Frame Leaf", "axis": "z"}},
        {"label": f"Eyelet centres, leaf to leaf = 2 x (W/2 - F) ({TEMPLATE})", "value": 2 * (W / 2 - F), "tol": 0.01,
         "measure": {"kind": "dist", "a": "Frame Eyelet", "b": "Door Eyelet", "axis": "x"}}]
    return man
