"""SARGENT P704 WE lever trim (outside trim for the PE8804 rim exit device): every part on the PE80 parts manual's
P704/P710 page and every fastener from the installation instructions (remodel of the P700 WEx trim removed v0.35.0).

Sources (storage.googleapis.com/aa-americas/dam/AADSS<id>; MDI not readable from the cloud 12/15)
  PE80 parts manual A8373:8 07/26 (AADSS1234154) p.126 (PE8800 04 = P704), p.127 (P704/P710 parts list)
  P700 installation instructions A8312-1 5/23 (AADSS1234558) p.1 exploded view, p.3-6 (#4-40 x 3/16 FH screws,
    cover plate, bushing, spindle, hub plate)
  PE8800 installation instructions A8301-1 5/23 (AADSS1234574) p.2 screw chart (2 1/4-20 x 2-3/8 knurled FH for
    the exit trim), p.12 step 20a (trim attached through the chassis)
  Template MEDT20_4 02/12/25 (AADSS1238391): rim exit trim; 2x Ø11/32 thru door 6-11/16 apart; cylinder hole Ø1-3/8
    thru 1-9/16 below the top bolt (P704-8 / P744-8: cylinder hole only)
  PE80 catalog 90894 (AADSS1234160) p.74: P700 WEX 2.74 wide x 9.40 high x .885, lever 3-9/16 max from the door;
    p.78: L lever 4-1/2 long, 2-3/8 projection, 13/16 hub, returns within 1/2
  XC cylinder catalog 90106 (AADSS1004604) p.7: 11-34 rim cylinder, 27/32 screw pattern for thru-bolted exits; drawing:
    head 1-11/32 dia x 1/8, body 1-1/16 under the head, tailpiece 5/32 x 1/4, tailpiece and screws 2-3/8 from the head

Frame (exit_lib): trim on the outside face y = 0, projecting +y; the inside face is y = -DOOR. x = 0 trim CL,
z = 0 latch CL (cylinder at X.Z_CYL, lever at X.Z_LEVER). Inches.
"""
import bpy
import bmesh
import fasteners as F
from mathutils import Matrix
from obm_core import box, cylinder, boolean
from families import exit_lib as X
from families import exit_80_parts as EP

MANUAL = "SARGENT PE80 Series Exit Device Parts Manual A8373:8 07/26 (AADSS1234154)"
INSTR = "P700 installation instructions A8312-1 5/23 (AADSS1234558)"
DEV_INSTR = "PE8800 installation instructions A8301-1 5/23 (AADSS1234574)"
TEMPLATE = "template MEDT20_4 (AADSS1238391)"
CATALOG = "PE80 catalog 90894 (AADSS1234160)"
P127 = MANUAL + " p.127"

HEAD_SHIFT = 0.26                              # skill plug face 1.27 -> head face .885 + 1/8
MANUAL_QTY = dict(T1=1, T2=1, T3=1, T4=3, T5=1, T6=1, T7=1, T8=1, T9=1)
ESTIMATES = [
    "no document gives it: inner parts (bushing insert, cap nut, hub plate, spindle, retainer plate) are sized and placed from the manual's p.127 and A8312-1 p.1 drawings inside the catalog escutcheon; no document gives their sizes",
    "no document gives it: L lever shape from the program's Verified Sargent L lever (4-1/2 from the hub CL, 2-3/8 projection, matching catalog p.78); its seat on the P700 hub is taken as on the LN rose",
    "no document gives it: rim cylinder body diameter (catalog 90106 p.7 gives head 1-11/32 x 1/8, body length 1-1/16, tailpiece 5/32 x 1/4 and 2-3/8 reach), backplate size, connecting screw thread size; the head sits on the case face",
    "no document gives it: how the 2-3/8 tailpiece (catalog 90106 p.7, as shipped) reaches the PE8800 chassis through a .885 case on a 1-3/4 door; drawn at the catalog length",
    "no document gives it: P704 case outline placed with its top 2-1/8 above the cylinder CL (skill shape); catalog p.74 gives only 2.74 x 9.40 x .885 and MEDT20_4 gives only the holes",
    "no document gives it: retainer plate size (about half the case width, round spindle hole) drawn from A8312-1 p.3 step 2 and manual p.127; screw split 2 on the retainer (cover) plate, 1 on the hub plate from A8312-1 p.3 step 2 and p.4 step 5",
    "no document gives it: spindle 97-0573 length; it stays inside the case because function 04 has no lever hole through the door (MEDT20_4 and MEDT44_4: hole 2 only)",
    "note: hole positions follow MEDT20_4 (cylinder 1-9/16 below the top thru-bolt, bolts 6-11/16 apart), within 1/64 of the device template MEDT44_4; MEDT20 names the trim P704-8, the PE80 manual p.126 and catalog p.16 call it P704 for the PE8800",
    "note: thru bolts 01-4451 (1/4-20 x 2-3/8) are for a 1-3/4 door (manual p.127); 2 and 2-1/4 doors use 01-4372 / 01-4373",
    "note: the P704 lever is rigid (function 04: key retracts the latch); it is not animated",
    "note: LH hand is a mirror of the RHR build",
]


def _relabel(o, item, desc, pn, src, internal=False):
    o["obm_item"] = item
    o["obm_component"] = f"{desc} {pn}".strip()
    o["obm_mfr_pn"] = pn
    o["obm_source"] = src
    o["obm_keep_shading"] = True
    if internal:
        o["obm_internal"] = True


def complete(parts, coll, design, pn):
    ctx = EP.Ctx("P704 WE", pn)
    M = EP.mats()
    D = X.DOOR
    zc, zl = X.Z_CYL, X.Z_LEVER
    keep = []
    for o in parts:
        if o.name == "Cylinder Collar":                     # skill collar 1.414 x .42 -> real 11-34 head 1-11/32 x 1/8 (90106 p.7)
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if o.name in ("Cylinder Plug", "Keyway"):           # bring the plug face onto the head face
            o.data.transform(Matrix.Translation((0, -HEAD_SHIFT * X.IN, 0)))
        keep.append(o)
    parts = keep
    head = cylinder("Cylinder Head", X.CYL_FACE / 2, 0.885, 0.885 + 0.125, M["brass"], axis='Y', center=(0, 0, zc))
    for o in [head]:
        X.finish(o, M["brass"])
    parts.append(head)
    for o in parts:
        n = o.name
        if n == "P700 WEx Escutcheon":
            o.name = "P704 WE Lever Trim Case"
            _relabel(o, "T1", "Lever trim case wide (P704)", "PE-0630", P127 + "; " + CATALOG + " p.74 (2.74 x 9.40 x .885)")
        elif n in ("Cylinder Head", "Cylinder Plug", "Keyway"):
            _relabel(o, "T9", "Rim cylinder #34 (P704 only) " + n.split()[-1].lower(), "11-34",
                     P127 + " item 9; XC cylinder catalog 90106 (AADSS1004604) p.7 (head 1-11/32 x 1/8)")
        elif n == "Lever Collar":
            _relabel(o, "T2", "Bushing insert", "97-0477", P127 + " drawing (item 2 between the case and the lever)")
            o["obm_moving"] = ""
        elif n.endswith("Lever"):
            o.name = "L Lever"
            _relabel(o, "T8", f"Lever handle, {design} design, RH", "L", P127 + " item 8 (specify design and hand); " + CATALOG + " p.78")
            o["obm_moving"] = ""                         # 04: rigid lever
    add = ctx.add
    # inside the case: cap nut on the lever hub, lower hub plate, retainer plate and its 3 screws, spindle
    EP.P(ctx, "hub", "Lever Hub Cap Nut", "T3", "Cap nut premium", "PE-0248", P127, (0, 0.22, zl), (0.75, 0.30), (0, 1, 0), m="steel", ex=(0, -1.5, 0))
    plate = box("Lower Hub Plate", -1.05, 1.05, 0.08, 0.16, zl - 0.95, zl + 0.95, M["steel"])
    add(plate, "T5", "Lower hub plate (04 & 10 function)", "PE-0048", P127 + "; " + INSTR + " p.4 step 6", (0, -2.0, 0))
    ret = box("Retainer Plate", -0.70, 0.70, 0.0, 0.06, zl - 0.70, zl + 0.70, M["zinc"])
    boolean(ret, cylinder("rp_hole", 0.22, -0.1, 0.2, M["zinc"], axis='Y', center=(0, 0, zl)), 'DIFFERENCE')
    bm = bmesh.new()
    bm.from_mesh(ret.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)          # boolean left the plate's back face turned in
    bm.to_mesh(ret.data)
    bm.free()
    for f in ret.data.polygons:
        f.use_smooth = False
    add(ret, "T7", "Retainer plate", "97-0852", P127 + "; " + INSTR + " p.3 step 2 (cover plate)", (0, -2.8, 0))
    for k, (x, y, z, step) in enumerate(((-0.55, 0.0, zl + 0.55, "p.3 step 1-2"), (0.55, 0.0, zl - 0.55, "p.3 step 1-2"),
                                         (0.80, 0.08, zl - 0.80, "p.4 step 5, 7 (hub plate)"))):
        s = F.screw(f"{'Retainer Plate' if k < 2 else 'Hub Plate'} Screw {k + 1 if k < 2 else 1}", "FH", "#4", 0.1875, (x, y, z), (0, 1, 0), M["ss"])
        add(s, "T4", "4-40 x 3/16\" FH SS machine screw VC-3", "01-9708", P127 + "; " + INSTR + " " + step, (0, -3.4, 0))
    sp = box("Spindle", -0.155, 0.155, 0.02, 0.55, zl - 0.155, zl + 0.155, M["steel"])     # 04: no lever hole in the door (MEDT20_4 / MEDT44_4)
    add(sp, "T6", "Spindle (704/710)", "97-0573", P127 + "; " + INSTR + " p.3 step 4", (0, -4.5, 0))
    # rim cylinder through the door: body, backplate on the inside face, 2 connecting screws on the 27/32 pattern
    body = X.cyl("Rim Cylinder Body", coll, (0, 0.885 - 1.0625, zc), (0, 1, 0), 0.62, 1.0625)
    X.finish(body, M["brass"])
    add(body, "T9", "Rim cylinder #34 (P704 only) body", "11-34", P127 + " item 9; catalog 90106 p.7 (1-1/16 under the head)", (0, 3.5, 0), internal=True)
    tp = box("Rim Cylinder Tailpiece", -0.125, 0.125, 0.885 - 2.375, 0.885 - 1.0625, zc - 5 / 64, zc + 5 / 64, M["steel"])
    add(tp, "T9", "Rim cylinder #34 (P704 only) tailpiece", "11-34", P127 + " item 9; catalog 90106 p.7 (5/32 x 1/4, 2-3/8 from the head)", (0, 2.0, 0), internal=True)
    bp = box("Cylinder Backplate", -0.75, 0.75, -D - 0.08, -D, zc - 0.75, zc + 0.75, M["zinc"])
    add(bp, "not shown", "Backplate (P704 only)", "13-0086", P127 + " not shown", (0, -2.5, 0))
    for k, x in enumerate((27 / 64, -27 / 64)):
        s = F.screw(f"Cylinder Connecting Screw {k + 1}", "PAN", "#8", 2.375, (x, -D - 0.08, zc), (0, 1, 0), M["zinc"])
        add(s, "not shown", "Connecting screw (P704 only)", "13-0074", P127 + " not shown; catalog 90106 p.7 (27/32 screw pattern, 2-3/8 drawn length)", (0, -3.5, 0))
    # 2 thru bolts 1/4-20 x 2-3/8 from inside the device chassis into the case (6-11/16 apart, MEDT20_4)
    zt = zc + 1.5625
    for k, z in enumerate((zt, zt - 6.6875)):
        s = F.screw(f"Trim Thru Bolt {k + 1}", "FH", "1/4", 2.375, (0, -D - 0.14, z), (0, 1, 0), M["zinc"])
        add(s, "not shown", "Thru bolt #1/4-20 x 2-3/8\" (1-3/4\" door), knurled FH", "01-4451",
            P127 + " not shown; " + DEV_INSTR + " p.2 screw chart, p.12 step 20a; " + TEMPLATE + " 2x Ø11/32 thru, 6-11/16 apart", (0, -5.0, 0))
    ctx.est = list(ESTIMATES)
    bpy.context.view_layer.update()
    EP.bake(parts + ctx.parts)
    return parts + ctx.parts, ctx


def _alive(o):
    try:
        return bool(o.name)
    except ReferenceError:
        return False


def parts_check(parts, ctx):
    rows, untagged = {}, []
    for o in parts:
        if not _alive(o):
            continue
        pnum = o.get("obm_mfr_pn")
        if not pnum:
            untagged.append(o.name)
            continue
        item = o.get("obm_item", "")
        comp = o.get("obm_component", o.name)
        r = rows.setdefault((item, pnum), {"item": item, "description": comp, "part_number": pnum, "n": 0, "objects": []})
        r["n"] += 1
        r["objects"].append(o.name)
    manual = []
    for (item, pnum), r in rows.items():
        if item == "T9":                                    # the cylinder is one part drawn as collar, plug, keyway and body
            r["n"] = 1
            r["description"] = "Rim cylinder #34 (P704 only) 11-34"
        want = MANUAL_QTY.get(item, {"13-0086": 1, "13-0074": 2, "01-4451": 2}.get(pnum, r["n"]))
        manual.append({"item": item, "description": r["description"], "part_number": pnum, "qty": want,
                       "status": "in model" if r["n"] >= want else f"MISSING: {r['n']} of {want}", "objects": r["objects"]})
    for item, q in MANUAL_QTY.items():
        if not any(m["item"] == item for m in manual):
            manual.append({"item": item, "description": "(manual item)", "part_number": "", "qty": q, "status": "MISSING", "objects": []})
    manual += [
        {"item": "T1", "description": "Lever trim case narrow (P704) PE-0629", "part_number": "PE-0629", "qty": 1, "objects": [], "status": "alternate: NE escutcheon, not in this part number (WE)"},
        {"item": "T1", "description": "Lever trim case narrow / wide (P710) PE-0062 / PE-0071", "part_number": "PE-0071", "qty": 1, "objects": [], "status": "not in this part number (P710)"},
        {"item": "not shown", "description": "Thru bolt #1/4-20 x 2-5/8\" (2\" door) / 2-7/8\" (2-1/4\" door)", "part_number": "01-4372 / 01-4373", "qty": 2, "objects": [], "status": "alternate of a modeled item (other door thickness)"},
        {"item": "not shown", "description": "Connecting screw (P704 only) (2-1/2\" door and over)", "part_number": "13-0075", "qty": 2, "objects": [], "status": "alternate of a modeled item (2-1/2\" door and over)"},
    ]
    order = {f"T{n}": n for n in range(1, 10)}
    manual.sort(key=lambda r: order.get(r["item"], 50))
    return {"manual": manual, "manual_doc": MANUAL, "instructions": INSTR + "; " + DEV_INSTR,
            "assembly": {"page": "p.127", "number": "P704 WE", "description": "Lever trim, wide escutcheon, function 04", "applies": "PE8804 (manual p.126)"},
            "not_in_manual": [], "untagged": untagged}
