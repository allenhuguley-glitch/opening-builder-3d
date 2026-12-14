"""Shared fastener and small-part library (inches). Every hardware family uses these, so every model shows
its real screws, nuts, washers, pins, retaining rings and springs (the person's rule, 12/14: ALL fasteners on
ALL hardware, from the parts manuals and installation instructions).

Head proportions follow ASME B18.6.3 (machine screws) closely enough to read at viewing size; the size,
length, head style and count of each screw come from the product's own documents, passed in by the family.

Placement: `at` is the point on the surface where the head bears (for flat and oval heads, the top of the
countersink, flush with the surface); `d` is the unit direction of the shank, pointing INTO the material.
"""
import math
import bmesh
from mathutils import Vector
from obm_core import revolve, box, boolean, obj_from_bm, IN

# major diameters
DIA = {"#1": 0.073, "#2": 0.086, "#4": 0.112, "#5": 0.125, "#6": 0.138, "#8": 0.164, "#10": 0.190, "#12": 0.216,
       "#14": 0.242, "1/4": 0.250, "5/16": 0.3125, "3/8": 0.375, "7/16": 0.4375}
# head diameter / height as multiples of the major diameter, and whether the head sits in a countersink
HEADS = {
    "FH": (1.95, None, True),     # flat (82 deg countersunk)
    "OH": (1.95, 0.25, True),     # oval: countersunk plus a raised dome (fraction of head dia)
    "RH": (1.85, 0.70, False),    # round
    "TRUSS": (2.35, 0.40, False), # truss: wide low dome
    "PAN": (1.90, 0.62, False),
    "FIL": (1.60, 0.80, False),   # fillister
    "HEX": (1.75, 0.65, False),
}


def _orient(o, at, d):
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(d).normalized())
    o.location = Vector(at) * IN
    return o


def screw(name, head, size, length, at, d, m, recess=True, wood=False, seg=24):
    """Screw with its shank along +Z before orientation. length = nominal length (overall for flat/oval
    heads, under the head for the others), per the screw callout."""
    r = DIA[size] / 2
    k, hk, sunk = HEADS[head]
    hr = r * k
    tip = [(r, length * (0.78 if wood else 1.0)), (r * (0.15 if wood else 0.75), length + (0.0 if wood else 0.02)),
           (0.0005, length + (0.0 if wood else 0.02))]
    if sunk:
        hh = (hr - r) / math.tan(math.radians(41))
        top = [(0.0005, 0.0), (hr, 0.0)]
        if hk:                                     # oval dome above the surface
            dome = hr * hk * 0.5
            top = [(0.0005, -dome), (hr * 0.5, -dome * 0.8), (hr * 0.85, -dome * 0.35), (hr, 0.0)]
        prof = top + [(r, hh)] + tip
        top_z = top[0][1]
    else:
        hh = 2 * r * hk
        if head in ("FIL", "HEX"):
            prof = [(0.0005, -hh), (hr * 0.92, -hh), (hr, -hh + 0.02), (hr, 0.0), (r, 0.0)] + tip
        else:
            prof = [(0.0005, -hh), (hr * 0.45, -hh * 0.95), (hr * 0.8, -hh * 0.7), (hr * 0.97, -hh * 0.3), (hr, 0.0), (r, 0.0)] + tip
        top_z = -hh
    o = revolve(prof, name, m, seg, 'Z')
    if head == "HEX":
        pass
    elif recess:
        depth = r * 0.9
        for ang in (0, 90):
            c = box("x", -hr * 0.5, hr * 0.5, -r * 0.16, r * 0.16, top_z - 0.05, top_z + depth, m)
            c.rotation_euler.z = math.radians(ang)
            boolean(o, c, 'DIFFERENCE')
    return _orient(o, at, d)


def thru_bolt(name, size, length, at, d, m, head="FH"):
    return screw(name, head, size, length, at, d, m)


def grommet_nut(name, size, length, at, d, m, head_d=None, head_t=None):
    """Grommet (sex) nut: flat oval head with a barrel tapped for the thru-bolt. `at` = where the head bears on
    the far face of the door, `d` = barrel direction INTO the door. Head and barrel sizes are proportions
    (no maker document gives them); the bolt size comes from the product's documents."""
    D = DIA[size]
    hr = (head_d or D * 2.4) / 2
    ht = head_t or D * 0.35
    rb = D * 0.72
    ri = D * 0.42
    prof = [(ri, -ht), (hr * 0.6, -ht), (hr * 0.9, -ht * 0.6), (hr, -ht * 0.15), (hr, 0.0), (rb, 0.0),
            (rb, length - 0.02), (rb - 0.02, length), (ri, length)]
    o = revolve(prof, name, m, 32, 'Z')
    c = box("x", -hr * 0.7, hr * 0.7, -D * 0.08, D * 0.08, -ht - 0.05, -ht + D * 0.15, m)   # driver slot
    boolean(o, c, 'DIFFERENCE')
    return _orient(o, at, d)


def hex_nut(name, size, at, d, m, af=None, t=None):
    """Hex nut centred on the axis; `at` is the bearing face."""
    D = DIA[size]
    af = af or D * 1.6 + 0.07
    t = t or D * 0.85
    R = af / math.sqrt(3)
    bm = bmesh.new()
    lo = [bm.verts.new((R * math.cos(math.radians(30 + 60 * i)), R * math.sin(math.radians(30 + 60 * i)), 0)) for i in range(6)]
    hi = [bm.verts.new((v.co.x, v.co.y, t)) for v in lo]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    o = obj_from_bm(name, bm, m)
    hole = revolve([(0.0005, -0.05), (D * 0.42, -0.05), (D * 0.42, t + 0.05), (0.0005, t + 0.05)], "h", m, 20, 'Z')
    boolean(o, hole, 'DIFFERENCE')
    return _orient(o, at, d)


def washer(name, od, idd, t, at, d, m, cup=False):
    prof = [(idd / 2, 0.0), (od / 2, 0.0), (od / 2, t), (idd / 2, t)]
    if cup:
        prof = [(idd / 2, 0.0), (od / 2, 0.0), (od / 2, t * 2.2), (od / 2 - t, t * 2.2), (od / 2 - t, t), (idd / 2, t)]
    return _orient(revolve(prof, name, m, 32, 'Z'), at, d)


def pin(name, dia, length, at, d, m, hollow=False, seg=20):
    """Straight pin (pivot, groove, roll/spirol when hollow); `at` = centre of the pin."""
    r = dia / 2
    c = min(0.012, r * 0.25)
    if hollow:
        ri = r * 0.6
        prof = [(ri, -length / 2), (r - c, -length / 2), (r, -length / 2 + c), (r, length / 2 - c), (r - c, length / 2), (ri, length / 2)]
    else:
        prof = [(0.0005, -length / 2), (r - c, -length / 2), (r, -length / 2 + c), (r, length / 2 - c), (r - c, length / 2), (0.0005, length / 2)]
    return _orient(revolve(prof, name, m, seg, 'Z'), at, d)


def retaining_ring(name, od, idd, t, at, d, m):
    """Truarc-style external ring: flat annulus with an opening; `at` = centre."""
    bm = bmesh.new()
    seg, gap = 28, math.radians(50)
    a0 = -math.pi / 2 + gap / 2
    ang = [a0 + (2 * math.pi - gap) * i / seg for i in range(seg + 1)]
    rings = []
    for z in (-t / 2, t / 2):
        rings.append([bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)) for a in ang for rr in (idd / 2, od / 2)])
    lo, hi = rings
    n = len(ang)
    for i in range(n - 1):
        a, b = 2 * i, 2 * (i + 1)
        bm.faces.new((lo[a], lo[b], lo[b + 1], lo[a + 1]))
        bm.faces.new((hi[a], hi[a + 1], hi[b + 1], hi[b]))
        bm.faces.new((lo[a + 1], lo[b + 1], hi[b + 1], hi[a + 1]))
        bm.faces.new((lo[a], hi[a], hi[b], lo[b]))
    for e, f in ((0, 1), (2 * (n - 1), 2 * (n - 1) + 1)):
        q = (lo[e], lo[f], hi[f], hi[e])
        bm.faces.new(q if e == 0 else q[::-1])
    return _orient(obj_from_bm(name, bm, m), at, d)


def spring(name, coil_d, wire, length, at, d, m, turns=None):
    """Helical compression spring; `at` = centre of one end, coils run along d."""
    turns = turns or max(3, int(length / (wire * 2.2)))
    R = (coil_d - wire) / 2
    bm = bmesh.new()
    seg, steps = 8, turns * 16
    rings = []
    for i in range(steps + 1):
        t = i / steps
        a = 2 * math.pi * turns * t
        c = Vector((R * math.cos(a), R * math.sin(a), length * t))
        tang = Vector((-R * math.sin(a) * 2 * math.pi * turns, R * math.cos(a) * 2 * math.pi * turns, length)).normalized()
        n1 = Vector((math.cos(a), math.sin(a), 0))
        n2 = tang.cross(n1)
        rings.append([bm.verts.new(c + (n1 * math.cos(2 * math.pi * j / seg) + n2 * math.sin(2 * math.pi * j / seg)) * wire / 2) for j in range(seg)])
    for i in range(steps):
        for j in range(seg):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % seg], rings[i + 1][(j + 1) % seg], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return _orient(obj_from_bm(name, bm, m), at, d)


def torsion_spring(name, coil_d, wire, at, d, m, turns=3):
    """Torsion spring body (the coils; legs are hidden in the parts they load); `at` = one end of the coil."""
    return spring(name, coil_d, wire, wire * 1.25 * turns, at, d, m, turns)
