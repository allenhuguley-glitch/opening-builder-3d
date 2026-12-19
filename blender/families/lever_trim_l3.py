"""Sargent LNL lever, rev 3 (person 12/19: "the one in the preview is lacking true likeness").

Same builder as lever_trim.py (plan = catalog p.11 outline, numbers win), with three changes read off Sargent's own
front view (ASSA ABLOY Design Lab, L lever on LN rose; shape only, never a size):
  - the hub end seen from the front is a half circle about the hub axis (v02 ended square);
  - a crisper bar: section squareness n 8 (was 4), tip squareness 3 (was 2);
  - lengths, projection, tip, rose size stay the catalog's (p.11, LN cut sheet).
lever_trim.py is not edited (the Sargent LN lever files built from it stay as they are).
Job: the lever_trim job (lever "L", rose "LN"); family stays "lever_trim" in the manifest.
"""
import math
import bpy
from families import lever_trim as LT

STD_L3 = dict(LT.STD["L"], n=8.0, tip_p=3.0, rev=3)
STD_L3["estimates"] = list(LT.STD["L"]["estimates"]) + [
    "no document gives it: bar section squareness (edge radius), tip end shape and the half-round hub end, from the ASSA ABLOY Design Lab front view (shape only)"]


# rev 4 (person 12/19: "the top and bottom of the lever, the curve, still has a slight unevenness"): v03's bar swelled to
# 0.56 / -0.57 about 1.5 in out and narrowed to the 0.50 neck near the hub, a hump on both edges. rev 4 draws each edge as one
# smooth curve: top falls monotonically from the hub-end radius to the tip, bottom dips once and rises to the tip.
# Hub-end half height 0.558 = the half-round end's radius; tip 0.43 / -0.40 as before. Overall length, projection, tip unchanged.
_N = 20
_S = [i / _N for i in range(_N + 1)]
_TOP = [0.558 - 0.13 * s ** 1.4 for s in _S]
_BOT = [-0.558 - 0.025 * math.sin(math.pi * s) + 0.16 * s ** 2.5 for s in _S]
STD_L4 = dict(STD_L3, neck_h=1.116, height=[(s, t - b) for s, t, b in zip(_S, _TOP, _BOT)],
              zc=[(s, (t + b) / 2) for s, t, b in zip(_S, _TOP, _BOT)], rev=4)


def build(job):
    saved = LT.STD["L"]; LT.STD["L"] = STD_L4 if int(job.get("rev", 3)) >= 4 else STD_L3
    try:
        man = LT.build(dict(job, lever="L", rev=2))   # rev 2 = the std builder; the table above is swapped in
    finally:
        LT.STD["L"] = saved
    # hub end: half circle about the hub axis. Mesh x = hub back edge at +R (inches); squeeze the bar's height there.
    lv = bpy.data.objects["Lever"]
    hc = LT.P11["L"]["hub_u"]; R = hc + 0.013; IN = 0.0254
    # the lever mesh is in metres, hub axis at x=0; RH lever builds toward -X, hub back edge at +R
    me = lv.data
    for v in me.vertices:
        x = v.co.x / IN
        if x > 0:
            v.co.z *= math.sqrt(max(0.0, 1 - (x / R) ** 2))
    me.update()
    man["estimates"] = list(man["estimates"]) + [STD_L3["estimates"][-1]]
    man["source"] = man["source"] + "; rev 3: front-view shape from Design Lab (shape only)"
    return man
