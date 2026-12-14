"""McKinney TA2714 4-1/2 x 4-1/2 ElectroLynx QC4 / QC8 / QC12 (electrified hinge): the person's approved Dropbox models
(12/11), built the way their script does it: the TA2714 hinge (hinge_5k, proven equal to the Dropbox TA2714 v01 model),
then the person's hinge_ta2714_qc_v01.py (vendored unchanged in families/dropbox/_scripts) adds the eyelets, leads and
connectors. Door-side parts are carried by the door leaf. Estimates (from the script): eyelet position and size, lead
routing and length, connector sizes.
"""
import os
import bpy
from obm_core import tag, parent
from families import hinge_5k

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dropbox")
SCRIPT = "hinge_ta2714_qc_v01.py"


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
                "source": man["source"] + "; " + SCRIPT + " (person's approved Dropbox model)",
                "estimates": man["estimates"] + ["eyelet position and size, lead routing and length, connector sizes (QC script)"]})
    return man
