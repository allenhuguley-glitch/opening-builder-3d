"""Corbin Russwin ML2000 Armstrong (ASA) outside lever, lever-creator skill loft method (12/16).
Sizes: catalog 45300 p.ML2000.30: length 4-1/2, projection 2-5/8 (from door face), A rose 2-1/4.
Outline: ASSA ABLOY Design Lab front view (ML2053, A rose, Armstrong), traced in cr_levers_v03.py FRONT,
blade hangs mostly below the hub. ESTIMATES: neck dia 0.84, blade depth 0.46 -> 0.30, bend radius 0.45,
section squareness n=3.6, rose thickness 0.36."""
import numpy as np
BUILDER = "/Users/allenhuguley/Documents/Claude Master/Projects/Sargent Lever Builder/"
exec(open(BUILDER + "trim_parts.py").read())
exec(open(BUILDER + "lever_loft.py").read())
# Design Lab front outline (x from hub centre, z), cr_levers_v03.py FRONT["Armstrong"], scaled to catalog length
TOP = [(0.211,0.052),(0.547,0.025),(0.994,-0.008),(1.441,-0.034),(1.889,-0.073),(2.336,-0.106),(2.783,-0.146),(3.231,-0.166),(3.678,-0.192),(4.014,-0.205)]
BOT = [(0.211,-0.85),(0.547,-0.87),(0.994,-0.896),(1.441,-0.916),(1.889,-0.935),(2.336,-0.942),(2.783,-0.948),(3.231,-0.955),(3.678,-0.962),(4.014,-0.968)]
L, PROJ, NR = 4.5, 2.625, 0.42          # catalog length/projection; neck radius (estimate)
T0, T1 = 0.46, 0.30                     # blade depth hub -> tip (estimate)
R = 0.45; TIP = 0.07; N = 3.6
SC = NR                                 # u=0 is the back of the hub end, so u at the tip = L
U0 = SC + R; UE = L - TIP; VC = PROJ - T0/2
fit = lambda pts, k: np.polyval(np.polyfit([p[0] for p in pts], [p[1] for p in pts], k), 0)
ct = np.polyfit([p[0] for p in TOP], [p[1] for p in TOP], 2); cb = np.polyfit([p[0] for p in BOT], [p[1] for p in BOT], 2)
def sec(s):
    x = U0 - SC + (UE - U0)*s           # distance from the hub centre
    top = float(np.polyval(ct, x)); bot = float(np.polyval(cb, x))
    t = T0 + (T1 - T0)*s
    return dict(kind="super", a=t/2, b=(top-bot)/2, n=N, zc=(top+bot)/2, x0=(T0-t)/2)
SPEC = dict(name="Armstrong Lever", sc=SC, neck=dict(a=NR, b=NR, n=2), neck_v0=0.2, bend_r=R,
            blade=[(U0, VC), (U0+(UE-U0)/3, VC), (U0+2*(UE-U0)/3, VC), (UE, VC)], sec=sec, tip=("flat", TIP), ns=128)
