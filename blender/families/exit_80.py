"""SARGENT 80 / PE80 exit devices and P700 WEx lever trim, from the exit-device-creator skill.

exit_lib.py is the skill's approved script, copied unchanged. This wrapper only:
  - builds one device (model x rail size) or one outside trim per job, so each is its own file
    (the person's rule: devices and inside/outside trim are separate files);
  - uses the program's own L lever (lever_trim family) where the skill imports the hero lever .glb;
  - tags every part for the parts list, exploded view and motions, and lists published sizes for the validators.
Frame (from the skill): x along the door (+ toward lock edge), x=0 chassis / trim centreline, z=0 latch
centreline; device projects -Y from the inside face, trim +Y from the outside face. Hand: RHR.
"""
import bpy
from mathutils import Matrix
from obm_core import tag, reset, finish_mat, finish_variant
from families import exit_lib as X

# Catalog / template numbers the skill gives (inches): chassis cover H x w, chassis depth, rail data.
CATALOG_PAGES = "SARGENT 80 Series and PE80 catalog (cover sizes, rail size page 73, trim p74); templates MEDT44_4, MEDT19, MEDT42, MEDT12_5, 1238379, 1238378"
# 80 Series catalog 11/26 (MDI 1004788) p.10 (8800) and p.73: touchbar projection 3" neutral, 2-1/8" depressed.
CAT80 = "SARGENT 80 Series catalog (MDI 1004788) p.10, p.73"
PROJ_NEUTRAL, PROJ_DEPRESSED = 3.0, 2.125
STROKE = PROJ_NEUTRAL - PROJ_DEPRESSED          # 7/8"
PAD_EST = ("no document gives it: 80 Series push pad 45 degree ends and the black pad's 1/8\" rise to the 3\" projection: "
           + CAT80 + " p.73 draws the angled ends and gives only the 3\" / 2-1/8\" projections")
SKILL_ESTIMATES = {
    "8800": [PAD_EST],
    "8500": [PAD_EST, "narrow stile backset 1.0 (template 1238391 / 1238406 not on hand)"],
    "PE8500": ["narrow stile backset 1.0 (template 1238391 / 1238406 not on hand)"],
    "cvr": ["top chassis length and face screws, adjuster lengths, bottom plate width"],
    "all": ["visual model: do not take clearances or hole locations from it", "LH hand is a mirror (skill builds RHR)"],
}


def _program_lever(coll, design="LNL"):
    """Stands in for exit_lib.lever(): the program's lever-creator L lever, placed exactly as the skill places the hero lever."""
    from families import lever_trim
    before = set(bpy.data.objects)
    lever_trim.build({"lever": design[-1] if design.startswith("LN") else "L", "rose": "LN", "hand": "RH", "finish": _FIN[0]})
    new = [o for o in bpy.data.objects if o not in before]
    out = next(o for o in new if o.name.startswith("Lever"))
    for o in new:
        if o is not out:
            bpy.data.objects.remove(o, do_unlink=True)
    me = out.data
    shift = 0.885 - 0.3125 - 0.02
    me.transform(Matrix.Scale(-1, 4, (0, 1, 0)))
    me.flip_normals()
    me.transform(Matrix.Translation(X.V(0, shift, X.Z_LEVER)))
    for c in list(out.users_collection):
        c.objects.unlink(out)
    coll.objects.link(out)
    out.name = design + " Lever"
    M = X.mats()
    ring = X.finish(X.cyl("Lever Collar", coll, (0, 0.86, X.Z_LEVER), (0, 1, 0), 0.62, 0.09, 96, chamfer=0.04), M['ss'])
    return [out, ring]


# name word -> (component label, item no., explode direction in inches, moving)
RULES = [
    ("Push Pad", "Push pad", "1", (0, -3.0, 0), "push"), ("Touchpad Insert", "Touchpad insert", "1a", (0, -3.6, 0), "push"),
    ("Pad Nose", "Pad nose", "1b", (0, -3.2, 0), "push"), ("Pad Gap", "Pad gap trim", "1c", (0, -3.0, 0), "push"),
    ("Pad Link", "Pad link (simplified block, not from a parts manual)", "1d", (0, -3.0, 0), "push"), ("Dogging Hex", "Dogging hex", "1e", (0, -3.6, 0), "push"),
    ("End Cap Screw", "End cap screw", "2a", (-2.0, -2.5, 0), ""), ("End Cap", "End cap", "2", (-4.0, -1.5, 0), ""),
    ("Rail", "Rail (channel)", "3", (0, -1.2, 0), ""),
    ("Chassis Cover", "Chassis cover", "4", (2.0, -3.0, 0), ""), ("Cover Screw", "Chassis cover screw", "4a", (3.0, -2.0, 0), ""),
    ("Inner Chassis", "Inner chassis", "5", (2.0, -1.5, 0), ""), ("Inner Screw", "Inner chassis screw", "5a", (2.6, -1.0, 0), ""),
    ("Latch Bolt", "Latch bolt", "6", (2.5, 0, 0), "latch"), ("Auxiliary Latch", "Auxiliary latch", "6a", (2.5, 0, 0), "latch"),
    ("Anti-friction", "Anti-friction tongue", "6b", (2.5, 0, 0), ""),
    ("Lock Case", "Mortise lock case", "7", (3.5, 0, 0), ""), ("Lock Front", "Mortise lock front", "7a", (4.5, 0, 0), ""),
    ("Case Screw", "Case screw", "7b", (3.8, 0, 0), ""), ("Front Screw", "Front screw", "7c", (5.0, 0, 0), ""), ("Set Screw", "Set screw hole", "7d", (4.0, 0, 0), ""),
    ("Top Case", "Top latch case", "8", (0, -1.5, 3.0), ""), ("Top Guide", "Top guide", "8a", (0, -1.5, 2.0), ""), ("Top Latch", "Top latch", "8b", (0, -1.5, 4.0), "latch"),
    ("Top Rod", "Top rod", "8c", (0, -1.0, 2.0), ""), ("Top Strike", "Top strike", "8d", (0, -1.5, 5.0), ""),
    ("Bottom Case", "Bottom latch case", "9", (0, -1.5, -3.0), ""), ("Bottom Guide", "Bottom guide", "9a", (0, -1.5, -2.0), ""), ("Bottom Latch", "Bottom latch", "9b", (0, -1.5, -4.0), "latch"),
    ("Bottom Rod", "Bottom rod", "9c", (0, -1.0, -2.0), ""), ("Bottom Bolt", "Bottom bolt", "9d", (0, -1.0, -4.0), "latch"),
    ("Bottom Plate", "Bottom plate", "9e", (0, -1.0, -5.0), ""), ("Bottom Sleeve", "Bottom sleeve", "9f", (0, -1.0, -3.0), ""),
    ("Escutcheon", "P700 WEx escutcheon", "10", (0, 3.0, 0), ""), ("Cylinder", "Rim cylinder", "11", (0, 5.0, 0), ""), ("Keyway", "Keyway", "11a", (0, 5.5, 0), ""),
    ("Lever Collar", "Lever collar", "12a", (0, 4.0, 0), "lever"), ("Lever", "Lever", "12", (0, 6.0, 0), "lever"),
    ("Rod", "Rod", "13", (0, -1.0, 0), ""), ("Case", "Latch case", "14", (0, -1.5, 0), ""), ("Guide", "Guide", "15", (0, -1.5, 0), ""),
]


def _tag(o, pn):
    o["obm_keep_shading"] = True            # keep the skill's sharp edges and normals
    dark = o.name.endswith(("Slot", "Socket")) or " Slot " in o.name or "Shadow" in [m.name for m in o.data.materials if m]
    for word, comp, item, ex, mv in RULES:
        if word in o.name:
            tag(o, comp, item, ex, mv, pn)
            break
    else:
        tag(o, o.name, "", (0, -1.0, 0), "", pn)
    if dark:
        o["obm_component"] = o["obm_component"] + " (detail)"


_FIN = ["US32D"]


def _apply_finish(parts, code):
    """The skill script colours every finished part 32D. Exposed parts take the ordered finish; parts inside
    the rail and chassis (manual inner parts) stay plain steel, as they are not plated."""
    if code in ("US32D", "630"):
        return
    fm, pad = finish_mat(code), finish_variant(code, "Pad", shade=1.08, rough_scale=0.9)
    for o in parts:
        if o.type != 'MESH' or o.get("obm_internal"):
            continue
        for i, m in enumerate(o.data.materials):
            if m and m.name == "32D":
                o.data.materials[i] = fm
            elif m and m.name == "32D pad":
                o.data.materials[i] = pad


def build(job):
    _FIN[0] = job.get("finish", "US32D")
    kind = job.get("kind", "device")
    pn = job.get("part_number", "")
    coll = bpy.context.scene.collection
    X.lever = _program_lever
    tr = None
    if kind == "trim" and job.get("trim") == "P704":
        # P704 WE from the PE80 parts manual p.127 (AADSS1234154) with the program's lever
        from families import exit_p700_parts as TR
        design = job.get("lever", "L")
        parts = X.trim_p700_wex(coll, design, True)
        for o in parts:
            _tag(o, pn)                                   # explode directions etc. from RULES; names fixed below
        parts, tr = TR.complete(parts, coll, design, pn)
        model = "P704 WE"
    elif kind == "trim":
        design = job.get("lever", "LNL")
        parts = X.trim_p700_wex(coll, design, job.get("cylinder", True))
        model = "P700 WEx"
    else:
        model = job["model"]
        size = job.get("rail", "F")
        parts = X.device(coll, model, size=size)
    for o in parts:
        if not o.get("obm_mfr_pn"):
            _tag(o, pn)
    manual_note = ""
    pe = None
    if kind == "device" and model == "PE8800":
        # PE80 Parts Manual (AADSS1234154): chassis 68-4263 (p.48), rail PE80W F (p.116), screw pack, 649 strike
        from families import exit_pe80_parts as PEP
        parts, pe = PEP.complete(parts, coll, size, pn)
        manual_note = (f"; {PEP.MANUAL}: chassis 68-4263 (p.48), rail assembly PE80W {size} (p.116); {PEP.INSTR} (p.2 screw chart); "
                       f"{PEP.TEMPLATE}; {PEP.STRIKE_T}; {PEP.CATALOG} p.15, p.73")
    elif kind == "device" and X.DEVICES[model]["rail"] is X.rail_80:
        # 80 Series Parts Manual: no exposed link block; add the rail (and 8800 chassis) parts it lists
        from families import exit_80_manual as MAN
        for o in [o for o in parts if o.name.endswith("Pad Link")]:
            parts.remove(o); bpy.data.objects.remove(o, do_unlink=True)
        MAN.relabel(parts, model, size, pn)
        extra, info = MAN.rail_parts(coll, model, size, pn)
        if model == "8800":
            extra += MAN.chassis_8800(coll, pn)
        manual_note = f"; {MAN.MANUAL}: rail assembly {info['assy']} (p.112-113)" + (", chassis 68-4261 (p.48)" if model == "8800" else "")
        parts = parts + extra
        from families import exit_80_parts as EP
        parts, done = EP.complete(parts, model, size, pn)
    if job.get("hand", "RH").startswith("L"):
        for o in parts:
            o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
            o.data.flip_normals()
    done = locals().get("done")
    est = list(SKILL_ESTIMATES["all"])
    if pe:
        est = list(pe.est)
    if tr:
        est = list(tr.est)
        manual_note = (f"; {TR.P127}; {TR.INSTR}; {TR.DEV_INSTR} p.2, p.12; {TR.TEMPLATE}; {TR.CATALOG} p.74, p.78; "
                       "XC cylinder catalog 90106 (AADSS1004604) p.7")
    if done:
        est += done.est
    if manual_note and not pe and not tr:
        est.append("inner parts from the parts manual: part numbers and counts from the manual, sizes and positions proportioned from its drawings (it gives no dimensions)")
    published = []
    if kind == "device":
        D = X.DEVICES[model]
        base = model.replace("NB-", "")
        if not pe:
            est += SKILL_ESTIMATES.get(base, []) + (SKILL_ESTIMATES["cvr"] if D.get("lock") == "cvr" else [])
        published.append({"label": "Chassis cover height", "value": D["H"], "tol": 0.03, "measure": {"kind": "size", "node": model + " Chassis Cover", "axis": "z"}})
        if D["wide"]:
            published.append({"label": "Chassis cover width", "value": D["w"], "tol": 0.03, "measure": {"kind": "size", "node": model + " Chassis Cover", "axis": "x"}})
        published.append({"label": "Chassis projection", "value": D["depth"][-1][1], "tol": 0.03, "measure": {"kind": "size", "node": model + " Chassis Cover", "axis": "y"}})
        if any(o.name == "80 Touchpad Insert" for o in parts):
            published.append({"label": f"Touchbar projection, neutral ({CAT80})", "value": PROJ_NEUTRAL, "tol": 0.03, "measure": {"kind": "reach_origin", "node": "80 Touchpad Insert", "axis": "y"}})
        if pe:
            published = [dict(p, label=p["label"] + " (catalog AADSS1234160 p.73)") for p in published] + [
                {"label": "Touchbar projection (catalog AADSS1234160 p.15, p.73)", "value": 2.88, "tol": 0.03, "measure": {"kind": "size", "node": "PE80 Rail", "axis": "y"}},
                {"label": "End cap length 1-11/16 (template MEDT44_4)", "value": 1.6875, "tol": 0.03, "measure": {"kind": "size", "node": "PE80 End Cap", "axis": "x"}},
                {"label": "End cap height 2-1/8 (template MEDT44_4)", "value": 2.125, "tol": 0.03, "measure": {"kind": "size", "node": "PE80 End Cap", "axis": "z"}},
                {"label": "649 strike height 3.764 (template MEDT38)", "value": 3.764, "tol": 0.02, "measure": {"kind": "size", "node": "649 Strike Base", "axis": "z"}},
                {"label": "649 strike width 1.184 (template MEDT38)", "value": 1.184, "tol": 0.02, "measure": {"kind": "size", "node": "649 Strike Base", "axis": "x"}}]
    if tr:
        published += [
            {"label": "Escutcheon width 2.74 (catalog AADSS1234160 p.74)", "value": 2.74, "tol": 0.05, "measure": {"kind": "size", "node": "P704 WE Lever Trim Case", "axis": "x"}},
            {"label": "Escutcheon height 9.40 (catalog AADSS1234160 p.74)", "value": 9.40, "tol": 0.1, "measure": {"kind": "size", "node": "P704 WE Lever Trim Case", "axis": "z"}},
            {"label": "Escutcheon projection .885 (catalog AADSS1234160 p.74)", "value": 0.885, "tol": 0.02, "measure": {"kind": "size", "node": "P704 WE Lever Trim Case", "axis": "y"}},
            {"label": "L lever length from hub CL 4-1/2 + hub radius (catalog p.78; lever-creator L)", "value": 5.0, "tol": 0.05, "measure": {"kind": "size", "node": "L Lever", "axis": "x"}},
        ]
    elif kind == "trim":
        published += [
            {"label": "Escutcheon width (catalog p74)", "value": 2.74, "tol": 0.05, "measure": {"kind": "size", "node": "P700 WEx Escutcheon", "axis": "x"}},
            {"label": "Escutcheon height (catalog p74)", "value": 9.40, "tol": 0.1, "measure": {"kind": "size", "node": "P700 WEx Escutcheon", "axis": "z"}},
        ]
    _apply_finish([o for o in bpy.context.scene.objects], _FIN[0])
    motions = {
        "push": {"type": "translate", "axis": [0, 1, 0], "range_in": [0, STROKE]},   # catalog: 3" -> 2-1/8"
        "latch": {"type": "translate", "axis": [-1, 0, 0], "range_in": [0, 0.75]},
        "lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, X.Z_LEVER], "range_deg": [0, 45]},
    }
    return {
        "family": "exit_80", "part_number": pn, "model": model, "rail": job.get("rail", ""), "hand": job.get("hand", "RH"),
        "source": (("exit-device-creator skill (approved Dec 2026) shapes" + manual_note) if (pe or tr) else ("exit-device-creator skill (approved Dec 2026): " + CATALOG_PAGES + manual_note))
                  + (f"; {CAT80}: touchbar 3\" neutral, 2-1/8\" depressed (stroke 7/8\")" if kind == "device" and not pe else ""),
        "estimates": est, "motions": {k: v for k, v in motions.items() if any(o.get("obm_moving") == k for o in parts)},
        "published": published,
        "parts_check": (TR.parts_check(parts, tr) if tr else PEP.parts_check(parts, pe, job.get("hand", "RH")) if pe else _parts_check(parts, done, job.get("hand", "RH")) if done else None),
    }


CHASSIS_8800_FUNCTIONS = ("04", "06", "10", "13", "15", "40", "43", "44", "46", "73", "74", "75", "76", "77", "78", "81", "82", "88")
CHASSIS_8800_53 = [("C12", "68-1685", "Switch bracket (53- only)"), ("C13", "01-1482", "#6-32 x 1/8\" Ph Pn Hd machine screw (53- only)"),
                   ("C14", "52-4545", "Switch assembly (53- only)"), ("C15", "01-9446", "#1-72 x 11/32\" Ph Fl Hd machine screw (53- only)"),
                   ("C16", "01-0909", "Hex machine screw nut (53- only)"), ("C17", "52-0310", "Cable clamp (53- only)"),
                   ("C18", "01-1482", "Cr-Phms #2-56 x 1/8\" (53- only)")]


def _alive(o):
    try:
        return bool(o.name)
    except ReferenceError:
        return False


def _chassis_8800(pn, hand):
    """Assembly table on the 8800 chassis page (manual p.48; p.52 in the person's copy)."""
    import re
    P = pn.upper()
    m53 = "53-" in P
    fn = re.search(r"88(\d\d)", P)
    fn = fn.group(1) if fn else ""
    hb = ("LH" if hand.upper().startswith("L") else "RH") + "RB"
    return {"page": "p.48 (8800 chassis; p.52 in the person's copy)", "number": "68-6075" if m53 else "68-4261",
            "description": hb, "sellable": "Yes",
            "applies": ("53- " if m53 else "") + "All functions" + (" (WS-)" if "WS-" in P else ""),
            "function": "88" + fn, "function_on_page": fn in CHASSIS_8800_FUNCTIONS,
            "functions": ["(WS-/53-)88" + f for f in CHASSIS_8800_FUNCTIONS]}, m53


def _parts_check(parts, done, hand="RH"):
    """Same format as the closers: one row per parts-manual item (status 'in model' or 'not modeled (reason)'),
    plus instruction fasteners that the manual does not list (not_in_manual) and untagged objects."""
    from families import exit_80_parts as EP
    rows, extra, untagged = {}, {}, []
    for o in parts:
        try:
            name = o.name
        except ReferenceError:
            continue
        pn = o.get("obm_mfr_pn")
        comp = o.get("obm_component", name).replace(" (detail)", "")
        if not pn:
            untagged.append(name)
            continue
        src = o.get("obm_source", "")
        item = o.get("obm_item", "")
        key = (item, pn)
        tgt = extra if (item.startswith(("M", "S")) or item in ("FF", "HH", "JJ", "AA")) and "manual" not in src.lower() else rows
        r = tgt.setdefault(key, {"item": item, "description": comp, "part_number": pn, "qty": 0, "objects": [], "source": src})
        r["qty"] += 1
        r["objects"].append(name)
    manual = [{"item": r["item"], "description": r["description"], "part_number": r["part_number"], "qty": r["qty"],
               "status": "in model", "objects": r["objects"]} for r in rows.values()]
    for r in manual:                         # "not shown" packs are one pack each; list what is in them
        if r["item"] == "not shown" or (done.model == "8800" and r["item"] == "C20"):
            r["contents"] = sorted({o.get("obm_component", "").replace(" (detail)", "") for o in parts if _alive(o) and o.get("obm_mfr_pn") == r["part_number"] and o.get("obm_item") == r["item"]})
            r["description"] = {"649": "Strike pack", "68-2143": "Screw pack", "68-3905": "Screw pack (cover)"}.get(r["part_number"], r["description"])
            r["qty"] = 1
    manual += [{"item": "not shown", "description": d, "part_number": p, "qty": 1, "status": "not modeled (strike or option pack: separate template, not yet modeled)",
                "objects": []} for p, d in done.missing]
    assembly = None
    if done.model == "8800":
        assembly, m53 = _chassis_8800(done.pn, hand)
        if m53:
            manual += [{"item": i, "description": d, "part_number": p, "qty": 1, "objects": [],
                        "status": "not modeled (53- latchbolt monitoring switch kit: the manual gives no sizes)"} for i, p, d in CHASSIS_8800_53]
            manual.append({"item": "C5", "description": "Standard latchbolt (68-4261)", "part_number": "68-4413", "qty": 1, "objects": [],
                           "status": "not in this part number (68-4261 only; 53- uses 68-7417)"})
        else:
            manual += [{"item": i, "description": d, "part_number": p, "qty": 1, "objects": [],
                        "status": "not in this part number (53- only)"} for i, p, d in CHASSIS_8800_53]
            manual.append({"item": "C5", "description": "53- standard latchbolt (68-6075)", "part_number": "68-7417", "qty": 1, "objects": [],
                           "status": "not in this part number (53- only; 68-4413 used)"})
        order = {f"C{n}": n for n in range(1, 21)}
        manual.sort(key=lambda r: (0, order[r["item"]]) if r["item"] in order else ((2, 0) if r["item"] == "not shown" else (1, 0)))
    return {"manual": manual, "manual_doc": EP.MANUAL, "instructions": EP.INSTR.get(done.model, ""), "assembly": assembly,
            "not_in_manual": [{"item": r["item"], "description": r["description"], "part_number": r["part_number"], "source": r["source"], "objects": r["objects"]} for r in extra.values()],
            "untagged": untagged}
