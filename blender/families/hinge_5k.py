"""5-knuckle full mortise butt hinge — ported from the hinge-creator skill (scripts/hinge_lib.py,
approved 2026-12-11 on McKinney TA2714 4-1/2 x 4-1/2 US26D).

Pin axis = Z and origin of every part. Modeled open 180 deg: frame leaf (3 knuckles) +X, door leaf
(2 knuckles) -X, screw face toward -Y at y = +gap. Pin, bottom plug and each ball bearing are separate.
Geometry comes from the McKinney TEMPLATE (D, S, holes); the catalog gives size, gauge and options.
"""
import math, bmesh
from obm_core import mat, finish_mat, finish_variant, prism, revolve, boolean, obj_from_bm, tag

# One spec per size, from that size's McKinney template. Add data, not geometry.
SPECS = {
    "TA2714 4-1/2 x 4-1/2": dict(
        H=4.5, W=4.5, T=0.134, D=0.603, S=1.90625, gap=1/32, pin_r=0.165, bearings=True,
        holes=[(0.508, 1.0), (1.633, 0.375), (2.867, 0.375), (3.992, 1.0)], csink=0.44, drill=0.255,
        source="McKinney template 1254032 (sheet 55319); catalog 1010289 p.36-43",
        screw=("FH", "#12", 0.5, "#12-24 x 1/2\" flat head machine screw (metal door and frame)"),
        estimates=["knuckle and bearing heights scaled from catalog photo", "pin diameter .33", "tip shape and height",
                   "countersink .44 / drill .255", "swage curve",
                   "screws: #12-24 x 1/2 FH machine screws, the standard furnished with 4-1/2 commercial hinges for metal doors and frames (catalog check pending)"]),
}

# The person's approved hinge-creator models in Dropbox (Claude Master/Opening Builder Models, 12/11), brought in from
# their scripts (_scripts/hinge_batch_v01.py, hinge_t4a_v01.py, hinge_mp5_v01.py, hinge_mpb79nrp_v01.py) on 12/14.
_B = SPECS["TA2714 4-1/2 x 4-1/2"]
_EST = [e for e in _B["estimates"] if not e.startswith("screws")]


def _holes(a, b):
    """McKinney template layout: .508 from the end, then a, b, a; 1.0 / .375 / .375 / 1.0 in from the leaf edge."""
    return list(zip((0.508, 0.508 + a, 0.508 + a + b, 0.508 + 2 * a + b), (1.0, 0.375, 0.375, 1.0)))


def _spec(src, **kw):
    d = dict(_B); d.update(kw); d["source"] = src
    d["estimates"] = list(_EST) + kw.get("more_est", []) + [_B["estimates"][-1]]
    d.pop("more_est", None)
    return d


SPECS.update({
    "TA2314 4-1/2 x 4-1/2": _spec("McKinney template 1254032 (sheet 55319); hinge_batch_v01.py (Dropbox model McKinney_TA2314_Hinge4.5x4.5_NA_v01)"),
    "TA2714 5 x 4-1/2": _spec("McKinney template 55320; hinge_batch_v01.py (Dropbox model McKinney_TA2714_Hinge5x4.5_NA_v01)",
                              H=5.0, T=0.146, D=0.648, S=1.875, holes=_holes(1.25, 1.484)),
    "BB1279 4-1/2 x 4-1/2": _spec("Hager template T311; hinge_batch_v01.py (Dropbox model Hager_BB1279_Hinge4.5x4.5_NA_v01)",
                                  D=39 / 64, S=1.875, more_est=["hole layout taken from the McKinney TA2714 template"]),
    "MPB79 4-1/2 x 4-1/2": _spec("McKinney MacPro template 55432; hinge_batch_v01.py (Dropbox model McKinney_MPB79_Hinge4.5x4.5_NA_v01)", D=0.612),
    "MPB68 5 x 4-1/2": _spec("McKinney MacPro template 55434; hinge_mp5_v01.py (Dropbox model McKinney_MPB68_Hinge5x4.5_NA_v01)",
                             H=5.0, T=0.190, D=0.752, S=1 + 53 / 64, holes=_holes(1.25, 1.484), stack="4B",
                             more_est=["4-bearing stack: knuckle = 3 x bearing height (cut sheet photo)"]),
    "T4A3786 4-1/2 x 4-1/2": _spec("McKinney template 55331; hinge_t4a_v01.py (Dropbox model McKinney_T4A3786_Hinge4.5x4.5_NA_v01)",
                                   T=0.180, D=0.752, S=1 + 13 / 16, holes=_holes(1.125, 1.234), stack="4B",
                                   more_est=["4-bearing stack: knuckle = 3 x bearing height (cut sheet photo)"]),
    "T4A3786 5 x 4-1/2": _spec("McKinney template 55332; hinge_t4a_v01.py (Dropbox model McKinney_T4A3786_Hinge5x4.5_NA_v01)",
                               H=5.0, T=0.190, D=0.752, S=1 + 53 / 64, holes=_holes(1.25, 1.484), stack="4B",
                               more_est=["4-bearing stack: knuckle = 3 x bearing height (cut sheet photo)"]),
})
SPECS["MPB99 5 x 4-1/2"] = dict(SPECS["MPB68 5 x 4-1/2"], source=SPECS["MPB68 5 x 4-1/2"]["source"].replace("MPB68", "MPB99") + " (stainless, same geometry)")
# products the NRP option is approved for (hinge_mp5_v01.py / hinge_mpb79nrp_v01.py; set screw size and position ESTIMATE)
NRP_OK = {"MPB79 4-1/2 x 4-1/2", "MPB68 5 x 4-1/2", "MPB99 5 x 4-1/2"}


def stack(s):
    """Knuckle segments top to bottom. F = frame leaf, D = door leaf, B = bearing."""
    H = s["H"]; k = H / 4.5
    if s.get("stack") == "4B":          # heavy weight, 4 bearings (hinge_mp5_v01.stack4): F B D B F B D B F
        b = H / 19; z = H / 2; seg = []
        for kind in "FBDBFBDBF":
            n = b if kind == "B" else 3 * b
            seg.append((kind, z - n, z)); z -= n
        return seg
    if s["bearings"]:
        L = [v * k for v in [0.85, 0.645, 0.31, 0.89, 0.31, 0.645, 0.85]]; kinds = "FDBFBDF"
    else:
        L = [H / 5] * 5; kinds = "FDFDF"
    z = H / 2; seg = []
    for length, kind in zip(L, kinds):
        seg.append((kind, z - length, z)); z -= length
    return seg


def bearing_name(spec):
    """Bearing named as the maker furnishes it: McKinney catalog MDI 1010289 p.10 (TA/T4A = oil-impregnated,
    TB/T4B = ball bearing), p.45-46 (MacPro MPB: "bearing", type not stated); Hager BB = ball bearing (catalog p.17)."""
    spec = (spec or "").upper()
    if spec.startswith(("TA", "T4A", "T2A")):
        return "Oil-impregnated bearing"
    if spec.startswith(("TB", "T4B", "BB")):
        return "Ball bearing"
    return "Bearing"


def build(job):
    # A spec found by the program's document reader arrives in job["params"]; otherwise use the approved table.
    s = dict(SPECS.get(job.get("spec"), {}))
    s.update({k: v for k, v in (job.get("params") or {}).items() if v is not None})
    s.setdefault("source", "document reader"); s.setdefault("estimates", [])
    s["holes"] = [tuple(h) for h in s["holes"]]
    pn = job.get("part_number", "")
    H, W, T, G = s["H"], s["W"], s["T"], s["gap"]
    R = s["D"] / 2; RP = s["pin_r"]; RI = RP + 0.003; NECK = W / 2 - s["S"]
    steel = finish_mat(job.get("finish", "US26D"))
    # the exposed bearing raceway is plated to match the hinge finish (US10B hinge = US10B bearings)
    brg = finish_variant(job.get("finish", "US26D"), "Bearing", rough_scale=0.65)
    seg = stack(s); gap = 0.006

    def tube(a, b, c=0.012):
        return revolve([(RI, a), (R - c, a), (R, a + c), (R, b - c), (R - c, b), (RI, b)], "k", steel)

    def leaf(kind, sx, name):
        plate = prism([(sx * NECK, G), (sx * W / 2, G), (sx * W / 2, G + T), (sx * NECK, G + T)], -H / 2, H / 2, steel, name)
        for k, z0, z1 in seg:
            if k != kind:
                continue
            a, b = z0 + gap, z1 - gap
            xm = 0.713 * R
            neck = prism([(sx * (NECK + 0.01), G), (sx * (NECK + 0.01), G + T), (sx * NECK, G + T),
                          (sx * xm, math.sqrt(R * R - xm * xm) - 0.004), (sx * 0.53 * R, 0.33 * R),
                          (sx * 0.70 * R, G)], a, b, steel)
            boolean(plate, neck, 'UNION')
            boolean(plate, tube(a, b), 'UNION')
        r0, r1 = s["csink"] / 2, s["drill"] / 2
        t41 = math.tan(math.radians(41)); dep = (r0 - r1) / t41
        for top, off in s["holes"]:
            x, zz, n = sx * (W / 2 - off), H / 2 - top, 64
            prof = [(G - 0.05, r0 + 0.05 * t41), (G, r0), (G + dep, r1), (G + T + 0.05, r1)]
            bm = bmesh.new()
            rings = [[bm.verts.new((x + r * math.cos(2 * math.pi * i / n), y, zz + r * math.sin(2 * math.pi * i / n)))
                      for i in range(n)] for y, r in prof]
            for j in range(len(prof) - 1):
                for i in range(n):
                    bm.faces.new((rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i]))
            bm.faces.new(rings[0]); bm.faces.new(rings[-1])
            boolean(plate, obj_from_bm("h", bm, steel), 'DIFFERENCE')
        return plate

    fl = leaf("F", 1, "Frame Leaf"); tag(fl, "Frame leaf (3 knuckles)", "1", (1.5, 0, 0), "", pn)
    dl = leaf("D", -1, "Door Leaf"); tag(dl, "Door leaf (2 knuckles)", "2", (-1.5, 0, 0), "swing", pn)
    bsegs = [q for q in seg if q[0] == "B"]
    for n, (k, z0, z1) in enumerate(bsegs):
        a, b, ro = z0 + gap, z1 - gap, R - 0.004
        o = revolve([(RI, a), (ro - 0.012, a), (ro, a + 0.012), (ro, a + 0.05), (ro - 0.012, a + 0.058),
                     (ro, a + 0.066), (ro, b - 0.066), (ro - 0.012, b - 0.058), (ro, b - 0.05),
                     (ro, b - 0.012), (ro - 0.012, b), (RI, b)],
                    "Ball Bearing " + (("Upper" if n == 0 else "Lower") if len(bsegs) == 2 else str(n + 1)), brg)
        tag(o, bearing_name(job.get("spec")), "3", (0, -1.0, (0.6 if n == 0 else -0.6) if len(bsegs) == 2 else (z0 + z1) / 2 * 0.3), "", pn)
    h = H / 2; rh = R - 0.008; rs = R - 0.034
    pin = revolve([(0.0005, -h + 0.02), (RP, -h + 0.02), (RP, h), (rs, h), (rs, h + 0.022), (rh, h + 0.028),
                   (rh, h + 0.12), (R - 0.04, h + 0.14), (0.0005, h + 0.14)], "Pin", steel)
    tag(pin, "Pin with top tip", "4", (0, 0, 3.0), "", pn)
    plug = revolve([(0.0005, -h - 0.13), (R - 0.04, -h - 0.13), (rh, -h - 0.11), (rh, -h - 0.026), (rs, -h - 0.022),
                    (rs, -h), (RP + 0.004, -h), (RP + 0.004, -h + 0.019), (0.0005, -h + 0.019)], "Bottom Plug", steel)
    tag(plug, "Bottom plug (tip)", "5", (0, 0, -2.0), "", pn)

    if job.get("nrp"):
        if job.get("spec") not in NRP_OK:
            raise ValueError(f"NRP is modeled only for {sorted(NRP_OK)}")
        _nrp(s, fl, pin, steel, pn)
        s["estimates"] = s["estimates"] + ["NRP set screw size and position (hinge_mp5_v01.py)"]

    # hinge screws: one in every leaf hole, head seated in the countersink (person's rule 12/14: all fasteners shown)
    import fasteners as F
    from obm_core import parent
    hd, size, ln, desc = s.get("screw", ("FH", "#12", 0.5, "#12-24 x 1/2\" flat head machine screw"))
    for lf, sx, side in (((fl, 1, "Frame"), (dl, -1, "Door")) if job.get("screws", True) else ()):
        for k, (top, off) in enumerate(s["holes"]):
            o = F.screw(f"{side} Leaf Screw {k + 1}", hd, size, ln, (sx * (W / 2 - off), G, H / 2 - top), (0, 1, 0), steel)
            tag(o, f"Hinge screw, {side.lower()} leaf ({desc})", "6", (0, -1.2, 0), "", pn)
            o["obm_source"] = s["source"]
            parent(o, lf)

    return {
        "family": "hinge_5k", "spec": job["spec"], "nrp": bool(job.get("nrp")), "part_number": pn, "source": s["source"],
        "estimates": s["estimates"], "axes": {"up": "Z (Blender) = Y (program)", "pin_axis": "origin"},
        "motions": {"swing": {"type": "rotate", "axis": [0, 0, 1], "origin": [0, 0, 0], "range_deg": [0, 180]}},
        "published": [
            {"label": "Leaf height", "value": H, "tol": 0.005, "measure": {"kind": "size", "node": "Door Leaf", "axis": "z"}},
            {"label": "Open width (leaf edge to leaf edge)", "value": W, "tol": 0.005, "measure": {"kind": "span", "a": "Door Leaf", "b": "Frame Leaf", "axis": "x"}},
            {"label": "Barrel diameter D", "value": s["D"], "tol": 0.005, "measure": {"kind": "size", "node": "Frame Leaf", "axis": "y"}},
                    ],
    }


def _nrp(s, frame, pin, m, pn):
    """Non-removable pin: set screw through the frame-leaf knuckle into a groove in the pin (hinge_mp5_v01.add_nrp)."""
    from mathutils import Vector
    ang = math.radians(-20)
    u = Vector((math.cos(ang), math.sin(ang), 0))
    rot = Vector((0, 0, 1)).rotation_difference(u).to_matrix().to_4x4()
    R, RP = s["D"] / 2, s["pin_r"]; ri = RP + 0.003
    rin, rout = RP - 0.022, R - 0.008
    cut = revolve([(0.0005, ri - 0.05), (0.072, ri - 0.05), (0.072, R + 0.05), (0.0005, R + 0.05)], "c", m, 48, 'Z')
    cut.data.transform(rot); boolean(frame, cut, 'DIFFERENCE')
    groove = revolve([(RP - 0.025, -0.08), (RP + 0.05, -0.08), (RP + 0.05, 0.08), (RP - 0.025, 0.08)], "g", m, 96, 'Z')
    boolean(pin, groove, 'DIFFERENCE')
    scr = revolve([(0.0005, rin), (0.06, rin), (0.07, rin + 0.012), (0.07, rout - 0.01), (0.06, rout), (0.0005, rout)], "NRP Set Screw", m, 48, 'Z')
    hexpts = [(0.036 * math.cos(i * math.pi / 3), 0.036 * math.sin(i * math.pi / 3)) for i in range(6)]
    boolean(scr, prism(hexpts, rout - 0.07, rout + 0.05, m), 'DIFFERENCE')
    scr.data.transform(rot)
    tag(scr, "NRP set screw (ESTIMATE size)", "7", (1.2, -0.4, 0), "", pn)
