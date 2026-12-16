"""SARGENT PE8800 wide stile rim exit device: every part from the PE80 parts manual and every fastener from
the PE8800 installation instructions (person's rules 12/14 and 12/15; remodel of the device removed in v0.35.0).

Sources (all served at storage.googleapis.com/aa-americas/dam/AADSS<id>; MDI not readable from the cloud 12/15)
  PE80 Series Exit Device Parts Manual A8373:8 07/26 (AADSS1234154):
    p.48  chassis assembly 68-4263 (STD & 12-) / 68-6076 (WS-, 53-), items 1-20 + not shown 68-2143, 649
    p.116 rail assembly PE80W F (carrier sub-assembly PE-2005), items 1-18
  PE8800 installation instructions A8301-1 5/23 (AADSS1234574): p.2 screw chart, p.3 exploded view,
    p.5 steps 2-4 (strike, oval head #10-24 x 3/4 with washers), p.6 steps 7-8 (4 #10-24 + 2 1/4-20 chassis
    holes), p.10 steps 12-16 (end cap bracket), p.11 steps 18-20 (inner strike screws, cover screws)
  Template MEDT44_4 02/12/25 (AADSS1238414): chassis holes 4x #10-24 on 1.530 x 6.690, hole 2 (cylinder)
    1.552 below the top row, hole 1 1.765 above the bottom row, 1/4-20 trim holes 2.687 apart (1.344 each side
    of the latch CL); PE8804 needs hole 2 only
  Template MEDT38 04/19/2022 (AADSS1238408): 649 strike 3.764 x 1.184 x .744, holes 3.000 / 1.565 c-c,
    backset 2-1/4 (wide stile rim) from the chassis CL to the strike screw CL
  PE80 catalog 90894 12/26 (AADSS1234160): p.15 specification, p.73 rails and covers (cover 8-1/4 x 2-1/2 x
    2-1/8, touchbar projection 2.88)

The manual gives part numbers, counts and exploded drawings but no sizes for inner parts: they are proportioned
from the drawings and fitted inside the skill's approved rail and cover (labeled "no document gives it").
Frame (exit_lib): x along the door (+ toward the lock edge), y < 0 out of the inside face, z = 0 latch CL. Inches.
"""
import re
import bpy
import fasteners as F
from obm_core import box
from families import exit_lib as X
from families import exit_80_parts as EP
from families import exit_80_manual as MAN

MANUAL = "SARGENT PE80 Series Exit Device Parts Manual A8373:8 07/26 (AADSS1234154)"
INSTR = "PE8800 installation instructions A8301-1 5/23 (AADSS1234574)"
TEMPLATE = "template MEDT44_4 (AADSS1238414)"
STRIKE_T = "649 strike template MEDT38 (AADSS1238408)"
CATALOG = "PE80 catalog 90894 (AADSS1234160)"
P48, P116 = MANUAL + " p.48", MANUAL + " p.116"

# p.116 part numbers by rail size (wide stile)
MOUNT_RAIL = dict(E="PE-0107", F="PE-0108", J="PE-0109", G="PE-0110")
CARRIER = dict(E="PE-0120", F="PE-0121", J="PE-0122", G="PE-0123")
RAIL_INSERT = dict(E="PE-0112", F="PE-0113", J="PE-0114", G="PE-0115")
PUSH_BODY = dict(E="PE-3036", F="PE-3037", J="PE-3038", G="PE-3039")
CARRIER_SUB = dict(E="PE-2004", F="PE-2005", J="PE-2006", G="PE-2007")

# quantities as the manual lists them (p.48 chassis, p.116 rail): the parts check compares the model to these
MANUAL_QTY = dict(C1=1, C2=2, C3=1, C4=1, C5=1, C6=1, C7=1, C8=2, C9=2, C10=2, C11=1, C19=1, C20=1,
                  R1=1, R2=1, R3=1, R4=1, R5=2, R6=2, R7=1, R8=1, R9=1, R10=1, R11=1, R12=1, R13=4, R14=4, R15=8, R16=2, R17=1, R18=1)
FUNCTIONS_48 = ("04", "06", "10", "13", "15", "40", "43", "44", "46", "73", "74", "75", "76", "77", "78", "81", "82", "88")
CHASSIS_53 = [("C12", "68-1685", "Switch bracket (53- only)"), ("C13", "01-1220", "#6-32 x 1/8\" Ph Pn Hd machine screw (53- only)"),
              ("C14", "52-4545", "Switch assembly (53- only)"), ("C15", "01-9446", "#1-72 x 11/32\" Ph Fl Hd machine screw (53- only)"),
              ("C16", "01-0909", "Hex machine screw nut (53- only)"), ("C17", "52-0310", "Cable clamp (53- only)"),
              ("C18", "01-1482", "Cr-Phms #2-56 x 1/8\" (53- only)")]

ESTIMATES = [
    "no document gives it: chassis inner parts (items 1-4, 6-11) are sized and placed from the manual's p.49 drawing inside the catalog cover; the manual gives no sizes",
    "no document gives it: rail inner parts (p.116 items 2-7, 9-18) are sized and placed from the manual's p.117 drawing inside the skill's rail; the manual gives no sizes",
    "no document gives it: push rail stroke 1/2 (no PE80 document gives the stroke)",
    "no document gives it: cover screw positions (instructions p.2: 4 cover screws; 2 each side at the skill's heights)",
    "no document gives it: end cap mounting plate size and screw spacing (instructions p.3 and p.10 show it without dimensions)",
    "no document gives it: 649 strike catch shape proportioned from MEDT38's views; strike mounting face drawn in the door face plane (the frame stop comes from the Assembly)",
    "note: chassis screws drawn for a metal door (MD: #10-24 x 3/4 flat head, MEDT44_4 and screw chart p.2); a wood door uses #10 x 1-1/4 wood screws",
    "note: the 2 inner 1/4-20 x 5/8 chassis screws are for fire rated (12-) metal doors only (screw chart p.2), not this part number",
    "note: end cap bracket screws #10-24 x 3/4 round head per the screw chart p.2; step 16 (p.10) says #10-24 x 1, the chart is used",
    "note: 649 strike sized to template MEDT38 (3.764 high, .744 deep); catalog p.20 rounds it to 3-11/16 and 1-5/32 (the template wins, document order)",
    "note: LH hand is a mirror of the RHR build",
]


def _ctx(pn):
    return EP.Ctx("PE8800", pn)


def _relabel(o, item, desc, pn, src, internal=False):
    o["obm_item"] = item
    o["obm_component"] = f"{desc} {pn}".strip() + (" (detail)" if o.get("obm_component", "").endswith("(detail)") else "")
    o["obm_mfr_pn"] = pn
    o["obm_source"] = src
    o["obm_keep_shading"] = True
    if internal:
        o["obm_internal"] = True


def _rm(o):
    bpy.data.objects.remove(o, do_unlink=True)


def skill_parts(ctx, parts, size, pn):
    """Name the skill's visible parts with the manual's items; swap the skill's screw heads for whole screws."""
    M = EP.mats()
    m53 = "53-" in pn.upper()
    out = []
    for o in list(parts):
        n = o.name
        if "Slot" in n:                                   # screw slot discs: the new screws carry their own recess
            _rm(o)
            continue
        if n.startswith("PE8800 Cover Screw"):
            lo, hi = EP.bbox(n)
            c = (lo + hi) / 2
            _rm(o)
            for side in (1, -1):                          # 4 cover screws (instructions p.2), 2 each side
                s = F.screw(f"Cover Screw {'+' if c.z > 0 else '-'}{'L' if side > 0 else 'H'}", "OH", "#8", 0.3125,
                            (side * 1.25, c.y, c.z), (-side, 0, 0), M["ss"])
                ctx.add(s, "C20", "Cover screw #8-32 x 5/16 PH OV HD", "68-3905", P48 + "; " + INSTR + " p.2 (4 chassis cover), p.11 step 20",
                        (side * 2.0, -2.0, 0), internal=False)
            continue
        if n.startswith("PE80 End Cap Screw"):
            lo, hi = EP.bbox(n)
            c = (lo + hi) / 2
            s_ = 1 if c.z > 0 else -1
            _rm(o)
            s = F.screw(f"End Cap Screw {'+' if s_ > 0 else '-'}", "OH", "#8", 0.3125, (c.x, c.y, s_ * 1.0625), (0, 0, -s_), M["ss"])
            ctx.add(s, "C20", "End cap screw #8-32 x 5/16 PH OV HD", "68-3905", P48 + " cover screw pack; " + INSTR + " p.2 (2 end cap), p.11 step 20",
                    (-1.5, -1.5, 2.0 * s_), internal=False)
            continue
        if n == "PE8800 Chassis Cover":
            _relabel(o, "C19", "Cover", "PE-0145", P48)
        elif n == "PE8800 Latch Bolt":
            _relabel(o, "C5", "12-53- standard latchbolt" if m53 else "Fire rated latchbolt", "68-7418" if m53 else "68-4414", P48)
            o["obm_moving"] = "latch"
        elif n == "PE80 Rail":
            _relabel(o, "R1", "PE mount rail wide (" + size + ")", MOUNT_RAIL[size], P116)
        elif n.startswith("PE80 Pad Gap"):
            _relabel(o, "R1", "PE mount rail wide (" + size + ") (shadow gap)", MOUNT_RAIL[size], P116)
            o["obm_component"] += " (detail)"
        elif n in ("PE80 Push Pad", "PE80 Pad Nose"):
            _relabel(o, "R8", "PE push body (" + size + ")" + (" nose" if "Nose" in n else ""), PUSH_BODY[size], P116)
            o["obm_moving"] = "push"
        elif n == "PE80 End Cap":
            _relabel(o, "M7", "End cap (flush, standard)", "PE80 end cap", INSTR + " p.3 exploded view; " + CATALOG + " p.73 flush end cap; " + TEMPLATE + " 1-11/16 x 2-1/8")
        out.append(o)
    parts[:] = out
    return parts


def chassis(ctx, coll, pn):
    """Chassis assembly 68-4263 items 1-4, 6-11 (p.48); same part numbers as the 80 Series 8800 chassis except the
    blank (68-1378), so the 80 builder's shapes are reused and renamed."""
    built = MAN.chassis_8800(coll, ctx.pn)
    for o in built:
        o["obm_source"] = P48
        if o.get("obm_item") == "C1":
            _relabel(o, "C1", "Chassis blank (12-)", "68-1378", P48, internal=True)
    ctx.parts += built
    return built


def rail(ctx, coll, size):
    """Rail assembly PE80W F (p.116): carrier sub-assembly inside the skill's mount rail and push body."""
    M = EP.mats()
    D = X.DEVICES["PE8800"]
    door_width, dp = X.RAILS[size]
    x_end = X.BACKSET - door_width + 1.25
    x_chas = -D["w"] / 2
    x_house = x_end + 11.1 + (door_width - 36.0) - dp
    x0, x1 = x_house + 0.7, x_chas - 0.35                 # carrier span inside the mount rail, under the push body
    add = ctx.add
    car = X.prism_xd("PE Carrier", coll, [(x0, 1.30), (x0, 1.72), (x1, 1.72), (x1, 1.30)], -0.55, 0.55)
    add(car, "R2", "PE carrier wide (" + size + ")", CARRIER[size], P116 + " (carrier sub-assembly " + CARRIER_SUB[size] + ")", (0, -0.8, 0), "push")
    ins = X.prism_xd("PE Rail Insert", coll, [(x_house + 0.62, 1.79), (x_house + 0.62, 1.83), (x_chas - 0.6, 1.83), (x_chas - 0.6, 1.79)], -0.66, 0.66)
    X.finish(ins, M["ss"])
    add(ins, "R7", "PE rail insert wide (" + size + ")", RAIL_INSERT[size], P116, (0, -1.4, 0), internal=False)
    for k, (xb, item, desc, pnb) in enumerate(((x0 + 0.55, "R3", "SA PE rear bracket (standard)", "PE-2002"),
                                               (x1 - 0.55, "R4", "SA PE front bracket (standard)", "PE-2003"))):
        b = X.prism_xd(desc.split(" (")[0].replace("SA PE ", "PE ") + " " + str(k + 1), coll,
                       [(xb - 0.4, 0.25), (xb - 0.4, 1.28), (xb + 0.4, 1.28), (xb + 0.4, 0.25)], -0.78, 0.78)
        add(b, item, desc, pnb, P116, (0, 1.2, 0))
        EP.P(ctx, "pin", f"Lower Pivot Pin {k + 1}", "R6", "Lower pivot pin", "PE-0077", P116, (xb, -1.15, 0), (0.125, 1.5), (0, 0, 1), ex=(0, -1.0, 2.6))
        EP.P(ctx, "hpin", f"Rail Spirol Pin {k + 1}", "R5", "Spirol pin .0562 x .125", "01-0696", P116, (xb + 0.25, -1.20, 0.70), (0.0562, 0.125), (0, 0, -1), ex=(0, -1.0, 3.0))
        for j, (zs, sgn) in enumerate(((0.78, -1), (-0.78, 1))):      # 4 FHPMS #6-32 x 1/4 per bracket (8)
            for xo in (-0.22, 0.22):
                EP.P(ctx, "screw", f"Bracket Screw {k + 1}{j}{'a' if xo < 0 else 'b'}", "R15", "FHPMS #6-32 x 1/4", "01-4607", P116,
                     (xb + xo, -0.8, zs), d=(0, 0, sgn), head="FH", size="#6", L=0.25, m="zinc", ex=(0, -0.6, -2.0 * sgn))
    for k, xw in enumerate((x0 + 1.4, x0 + 2.8, x1 - 2.8, x1 - 1.4)):   # 4 wear guides + 4 plastite screws
        EP.P(ctx, "blk", f"Wear Guide {k + 1}", "R13", "PE wear guide snap-in", "PE-0337", P116, (xw, -1.76, 0.0), (0.45, 0.06, 1.0), m="casting", ex=(0, -2.2, 0))
        EP.P(ctx, "screw", f"Carrier Plastite Screw {k + 1}", "R14", "PFHS plastite #6-19 x 3/8", "01-4608", P116,
             (xw, -1.72, 0.35), d=(0, 1, 0), head="FH", size="#6", L=0.375, m="zinc", ex=(0, -1.6, 0.6), moving="push")
    # dogging (hex key, standard): hex and cam in the push body near the end housing, slope and spring on the carrier
    xh = x_house + 1.5
    EP.P(ctx, "hub", "Dogging Hex", "R9", "SA PE dogging hex and cam", "PE-2000", P116, (xh, -2.60, 0), (0.36, 0.55), (0, 1, 0), m="steel", ex=(0, -3.2, 0), moving="push", internal=False)
    EP.P(ctx, "blk", "Dogging Cam", "R9", "SA PE dogging hex and cam (cam)", "PE-2000", P116, (xh, -2.20, 0), (0.5, 0.12, 0.35), ex=(0, -2.6, 0), moving="push")
    EP.P(ctx, "blk", "Dogging Slope", "R10", "SA dogging slope", "PE-2014", P116, (xh + 0.55, -1.55, 0), (0.6, 0.30, 0.5), ex=(0, -1.6, 1.0), moving="push")
    EP.P(ctx, "spring", "Cylinder Dogging Spring", "R11", "Cylinder dogging spring", "PE-0206", P116, (xh + 1.1, -1.55, 0), (0.16, 0.02, 0.45), (1, 0, 0), ex=(0, -1.6, 1.6))
    sc = X.prism_xd("Dogging Slope Scalp", coll, [(x_house - 0.50, 2.82), (x_house - 0.08, 2.16), (x_house - 0.08, 2.20), (x_house - 0.50, 2.86)], -0.5, 0.5)
    X.finish(sc, M["ss"])
    ctx.add(sc, "R12", "PE dogging slope scalp, Sar", "PE-0153", P116, (0, -1.2, 0), internal=False)
    for k, z in enumerate((0.35, -0.35)):
        EP.P(ctx, "screw", f"Scalp Screw {k + 1}", "R16", "PPHS #4-20 x 1/4", "01-4617", P116, (x_house - 0.3, -2.55, z), d=(0, 1, 0), head="PAN", size="#4", L=0.25, m="zinc", ex=(0, -1.5, 0.6))
    EP.P(ctx, "blk", "Carrier Retainer Clip", "R18", "Carrier retainer clip wide", "PE-0523", P116, (x1 - 0.2, -1.50, 0), (0.25, 0.30, 0.9), m="spring", ex=(1.2, -1.0, 0))
    EP.P(ctx, "screw", "Clip Screw", "R17", "6-32 x 3/16 round head self tapping screw", "01-1596", P116, (x1 - 0.2, -1.66, 0.3), d=(0, 1, 0), head="RH", size="#6", L=0.1875, m="zinc", ex=(1.2, -1.6, 0.4))
    return x_end


def mounting(ctx, x_end, pn):
    """Door fasteners: chassis screw pack 68-2143 (not shown on p.48), end cap mounting plate and its screws, 649 strike."""
    M = EP.mats()
    src = P48 + " not shown: screw pack 68-2143; " + INSTR + " p.2 screw chart, p.6 steps 7-8; " + TEMPLATE + " 4x #10-24 on 1.530 x 6.690"
    for k, (x, z) in enumerate(((-0.765, 3.345), (0.765, 3.345), (-0.765, -3.345), (0.765, -3.345))):
        s = F.screw(f"PE8800 Chassis Mounting Screw {k + 1}", "FH", "#10", 0.75, (x, -0.14, z), (0, 1, 0), M["zinc"])
        ctx.add(s, "not shown", "Chassis mounting screw #10-24 x 3/4 PH FL HD", "68-2143", src, (0, -3.5, 0), internal=False)
    xp = x_end + 0.15
    plate = box("End Cap Mounting Plate", xp, xp + 1.25, -0.09, 0.0, -0.95, 0.95, M["zinc"])
    ctx.add(plate, "M3", "End cap mounting plate (bracket)", "PE80 end cap", INSTR + " p.3 exploded view (mounting plate), p.10 steps 12-16", (-2.5, 0.8, 0))
    for k, z in enumerate((0.6, -0.6)):
        s = F.screw(f"End Cap Mounting Screw {k + 1}", "RH", "#10", 0.75, (xp + 0.62, -0.09, z), (0, 1, 0), M["zinc"])
        ctx.add(s, "not shown", "Rear mounting plate screw #10-24 x 3/4 PH RD HD", "68-2143",
                P48 + " not shown: screw pack 68-2143; " + INSTR + " p.2 screw chart (2 rear mounting plate, metal door), p.10 step 16", (-2.5, -1.5, 0), internal=False)
    EP.strike_649(ctx, fire=True, src=P48 + " not shown: strike pack 649; " + STRIKE_T + "; " + INSTR + " p.5 steps 2-4, p.11 steps 18-19",
                  note=False)
    for o in ctx.parts:                                   # PE8800: inner strike screws on every device (steps 18-19, MEDT38 note 5)
        if o.name.startswith("649 Strike Inner Screw"):
            o["obm_component"] = "Strike lock down screw #10-24 x 3/4 PH RD HD (inner) 649"


def complete(parts, coll, size, pn):
    ctx = _ctx(pn)
    skill_parts(ctx, parts, size, pn)
    chassis(ctx, coll, pn)
    x_end = rail(ctx, coll, size)
    mounting(ctx, x_end, pn)
    ctx.est = list(ESTIMATES)
    ctx.size = size
    bpy.context.view_layer.update()                       # new objects' matrix_world is stale until updated; bake reads it
    EP.bake(parts + ctx.parts)
    return parts + ctx.parts, ctx


def _assembly(pn, hand):
    P = pn.upper()
    m53 = "53-" in P
    ws = "WS-" in P
    fn = re.search(r"PE88\s*(\d\d)", P)
    fn = fn.group(1) if fn else ""
    hb = ("LH" if hand.upper().startswith("L") else "RH") + "RB"
    return {"page": "p.48 (PE8800 chassis)", "number": "68-6076" if (m53 or ws) else "68-4263", "description": hb, "sellable": "Yes",
            "applies": ("(12-) WS-53- " if (m53 and ws) else "(12-) 53- " if m53 else "(12-) WS- " if ws else "STD & 12- ") + "(All functions)",
            "function": "PE88" + fn, "function_on_page": fn in FUNCTIONS_48,
            "functions": ["PE88" + f for f in FUNCTIONS_48]}, m53


def _alive(o):
    try:
        return bool(o.name)
    except ReferenceError:
        return False


def parts_check(parts, ctx, hand="RH"):
    rows, extra, untagged = {}, {}, []
    for o in parts:
        if not _alive(o):
            continue
        pnum = o.get("obm_mfr_pn")
        comp = o.get("obm_component", o.name).replace(" (detail)", "")
        if not pnum:
            untagged.append(o.name)
            continue
        item = o.get("obm_item", "")
        src = o.get("obm_source", "")
        tgt = extra if item.startswith("M") else rows
        key = (item, pnum)
        r = tgt.setdefault(key, {"item": item, "description": comp, "part_number": pnum, "qty": 0, "objects": [], "source": src})
        if not o.get("obm_component", "").endswith("(detail)") and not (item == "R8" and "nose" in comp):
            r["qty"] += 1
        r["objects"].append(o.name)
    manual = [{"item": r["item"], "description": r["description"], "part_number": r["part_number"],
               "qty": MANUAL_QTY.get(r["item"], r["qty"]), "in_model": r["qty"],
               "status": "in model" if r["qty"] >= MANUAL_QTY.get(r["item"], 0) else f"MISSING: {r['qty']} of {MANUAL_QTY[r['item']]}",
               "objects": r["objects"]} for r in rows.values()]
    for item in MANUAL_QTY:                                   # a manual item with no part at all is MISSING, never silently dropped
        if not any(r["item"] == item for r in manual):
            manual.append({"item": item, "description": "(manual item)", "part_number": "", "qty": MANUAL_QTY[item], "status": "MISSING", "objects": []})
    for r in manual:
        if r["item"] in ("R1", "R8"):
            r["description"] = r["description"].replace(" nose", "").replace(" (shadow gap)", "")
        if r["item"] == "not shown" or r["item"] == "C20":
            r["contents"] = sorted({o.get("obm_component", "") for o in parts if _alive(o) and o.get("obm_mfr_pn") == r["part_number"] and o.get("obm_item") == r["item"]})
            r["description"] = {"649": "Strike pack", "68-2143": "Screw pack", "68-3905": "Cover screw pack (#8-32 x 5/16)"}[r["part_number"]]
            r["qty"] = 1
    assembly, m53 = _assembly(ctx.pn, hand)
    if m53:
        manual += [{"item": i, "description": d, "part_number": p, "qty": 1, "objects": [],
                    "status": "not modeled (53- latchbolt monitoring switch kit: the manual gives no sizes)"} for i, p, d in CHASSIS_53]
        manual.append({"item": "C5", "description": "Fire rated latchbolt (68-4263)", "part_number": "68-4414", "qty": 1, "objects": [],
                       "status": "not in this part number (68-4263 only; 68-6076 uses 68-7418)"})
    else:
        manual += [{"item": i, "description": d, "part_number": p, "qty": 1, "objects": [],
                    "status": "not in this part number (53- only)"} for i, p, d in CHASSIS_53]
        manual.append({"item": "C5", "description": "12-53- standard latchbolt (68-6076)", "part_number": "68-7418", "qty": 1, "objects": [],
                       "status": "not in this part number (68-6076 only; 68-4414 used)"})
    for item, d, p in (("T8", "Thru bolt 1/4-20 x 2-3/8 (exit trim, 1-3/4 door; screw chart p.2 knurled FH)", "01-4451"),
                       ("T9", "Rim cylinder connecting screws (P704 only; instructions p.12 step 20a)", "13-0074")):
        manual.append({"item": "not shown", "description": d, "part_number": p, "qty": 2, "objects": [],
                       "status": "ships separately: in the P704 WE trim file (PE80 manual p.127 lists it with the trim)"})
    order = {f"C{n}": n for n in range(1, 21)}
    order.update({f"R{n}": 100 + n for n in range(1, 19)})
    manual.sort(key=lambda r: order.get(r["item"], 500 if r["item"] == "not shown" else 400))
    return {"manual": manual, "manual_doc": MANUAL, "instructions": INSTR, "assembly": assembly,
            "rail_assembly": {"page": "p.116", "number": f"PE80W {getattr(ctx, 'size', 'F')} x Fin", "carrier": CARRIER_SUB.get(getattr(ctx, 'size', 'F'))},
            "not_in_manual": [{"item": r["item"], "description": r["description"], "part_number": r["part_number"], "source": r["source"], "objects": r["objects"]} for r in extra.values()],
            "untagged": untagged}
