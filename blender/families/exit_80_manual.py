"""SARGENT 80 Series parts from the 80 Series Parts Manual (A8231:M 09/22).

  Rail assemblies, standard non-fire rated: p.112 (parts list) and p.113 (exploded view, assembly 68-2695).
  8800 rim chassis, standard (assembly 68-4261): p.48.

The manual gives part numbers, quantities and the exploded drawing but no dimensions, so the sizes and
positions of these inner parts are proportioned from the drawings and fitted inside the skill's approved
rail, push rail and cover. Every part keeps its manual item number and part number.

What the manual corrects: the push rail is not tied to the chassis by an exposed block. It hangs from the
mounting rail on 2 brackets (item 4) and 2 connecting arm assemblies (item 5) with rail-arm springs (9),
pivot pins (10, 12) and retaining rings (11), all inside the rail.
"""
import bpy
from families import exit_lib as X

MANUAL = "SARGENT 80 Series Parts Manual A8231:M 09/22"
# part numbers by rail size (p.112)
MOUNT_RAIL = {"wide": dict(E="68-0950", F="68-0952", J="68-0948", G="68-0949"),
              "narrow": dict(E="68-0958", F="68-0955", J="68-0956", G="68-0957")}
RAIL_INSERT = {"wide": dict(E="68-0550", F="68-0549", J="68-0554", G="68-0551"),
               "narrow": dict(E="68-1375", F="68-1375", J="68-0553", G="68-0552")}
PUSH_RAIL = dict(E="68-0615", F="68-0618", J="68-0616", G="68-0617")
RAIL_ASSY = {"wide": dict(E="68-2694", F="68-2695", G="68-2696", J="68-2697"),
             "narrow": dict(E="68-2716", F="68-2717", G="68-2718", J="68-2719")}


def _mk(o, M, item, desc, pn, explode, moving="", internal=True, mat="bolt", pn_job=""):
    from obm_core import tag
    X.finish(o, M[mat])
    tag(o, f"{desc} {pn}".strip(), item, explode, moving, pn_job)
    o["obm_mfr_pn"] = pn
    o["obm_keep_shading"] = True
    if internal:
        o["obm_internal"] = True
    return o


def rail_geometry(model, size):
    """Same numbers rail_80 uses, so the inner parts line up with the skill's rail and push rail."""
    D = X.DEVICES[model]
    door_width = X.RAILS[size][0]
    if size == "E":
        door_width = 24
    dp = X.RAILS[size][1]
    if D['wide']:
        lock, x_chas = X.BACKSET, -D['w'] / 2
    else:
        lock, x_chas = X.NARROW_BACKSET, -D['bar'] / 2 - D['stem']
    lock = {"mortise": X.MORT_BACKSET, "svr": X.SVR_BACKSET, "cvr": X.CVR_BACKSET}.get(D.get('lock'), lock)
    x_end = lock - door_width + 1.25
    wider = door_width - 36.0
    x0 = x_end + 0.45
    L = x_chas - x0 - wider
    p0, p1 = x_chas - 0.685 * L - dp, x_chas - 0.35
    short = dp < 0
    hx = (p0 + 1.45 + 1.25) if short else (x_chas - 0.57 * L - dp)
    return dict(x0=x0, x_chas=x_chas, p0=p0, p1=p1, hx=hx)


def rail_parts(coll, model, size, pn_job):
    M = X.mats()
    g = rail_geometry(model, size)
    stile = "wide" if X.DEVICES[model]['wide'] else "narrow"
    out = []
    # 1 mounting rail insert: closes the channel face between the end cap and the push rail
    o = X.prism_xd("Mounting Rail Insert", coll, [(g['x0'] + 0.05, 1.83), (g['x0'] + 0.05, 1.86), (g['p0'] - 0.08, 1.86), (g['p0'] - 0.08, 1.83)], -0.95, 0.95)
    out.append(_mk(o, M, "R1", "Mounting rail insert", RAIL_INSERT[stile][size], (0, -1.5, 0), internal=False, mat="ss", pn_job=pn_job))
    for k, x in enumerate((g['x0'] + 0.35, g['p0'] - 0.4)):           # 2 screws #6-32 x 3/8 (4)
        for z in (-0.6, 0.6):
            import fasteners as F
            o = F.screw(f"Insert Screw {k}{'+' if z > 0 else '-'}", "FH", "#6", 0.375, (x, -1.86, z), (0, 1, 0), M['ss'])
            out.append(_mk(o, M, "R2", "#6-32 x 3/8 PH FL U'Cut screw", "01-1236", (0, -2.2, 0), internal=False, mat="ss", pn_job=pn_job))
    # 4 brackets, 5 connecting arms, 9 springs, 10 pivot pins, 11 retaining rings, 12 push rail pivot pins (2 each)
    for k, xa in enumerate((g['p0'] + 1.2, g['p1'] - 1.0)):
        s = f" {k + 1}"
        base = X.prism_xd("Rail Bracket Base" + s, coll, [(xa - 0.45, 0.10), (xa - 0.45, 0.18), (xa + 0.45, 0.18), (xa + 0.45, 0.10)], -0.8, 0.8)
        ear = X.prism_xd("Rail Bracket Ear" + s, coll, [(xa + 0.30, 0.18), (xa + 0.30, 1.45), (xa + 0.38, 1.45), (xa + 0.38, 0.18)], -0.55, 0.55)
        from obm_core import IN
        with bpy.context.temp_override(active_object=base, selected_editable_objects=[base, ear], object=base):
            bpy.ops.object.join()
        base.name = "Rail Bracket" + s
        out.append(_mk(base, M, "R4", "Bracket", "68-0943", (0, 1.0, 0), mat="ss", pn_job=pn_job))
        # arm: from the bracket pivot (inside the mounting rail) out to the push rail pin, leaning toward the chassis
        px, py, qx, qy = xa + 0.34, 1.25, xa - 0.55, 2.15
        w = 0.11
        arm = X.prism_xd("Connecting Arm" + s, coll, [(px + w, py), (qx + w, qy), (qx - w, qy), (px - w, py)], -0.42, 0.42)
        out.append(_mk(arm, M, "R5", "Connecting arm assembly", "68-3609", (0, -0.6, 1.6), "push", mat="ss", pn_job=pn_job))
        sp = X.cyl("Rail Arm Spring" + s, coll, (px, -py, 0.45), (0, 0, 1), 0.16, 0.22)
        out.append(_mk(sp, M, "R9", "Spring, rail arm", "68-0236", (0, -0.3, 2.4), pn_job=pn_job))
        pin = X.cyl("Pivot Pin" + s, coll, (px, -py, -0.75), (0, 0, 1), 0.08, 1.5)
        out.append(_mk(pin, M, "R10", "Pivot pin", "68-0945", (0, 0, 3.2), pn_job=pn_job))
        ring = X.cyl("Retaining Ring" + s, coll, (px, -py, 0.75), (0, 0, 1), 0.13, 0.03)
        out.append(_mk(ring, M, "R11", "Retaining ring", "01-0098", (0, 0, 3.8), pn_job=pn_job))
        pp = X.cyl("Push Rail Pivot Pin" + s, coll, (qx, -qy, -0.78), (0, 0, 1), 0.08, 1.56)
        out.append(_mk(pp, M, "R12", "Pivot pin, push rail", "68-0229", (0, -1.0, -3.2), "push", pn_job=pn_job))
    # 6 SEMS screw, 7 lockdown cam, 8 wave spring washer under the lockdown (dogging) button (13)
    hx = g['hx']
    cam = X.prism_xd("Lockdown Cam", coll, [(hx - 0.28, 2.05), (hx - 0.28, 2.25), (hx + 0.28, 2.25), (hx + 0.28, 2.05)], -0.3, 0.3)
    out.append(_mk(cam, M, "R7", "Lockdown cam", "68-0582", (0, -1.2, -1.2), "push", mat="ss", pn_job=pn_job))
    wash = X.cyl("Wave Spring Washer", coll, (hx, -2.30, 0), (0, -1, 0), 0.2, 0.03)
    out.append(_mk(wash, M, "R8", "Wave spring washer", "01-0610", (0, -1.8, -1.2), "push", pn_job=pn_job))
    import fasteners as F
    scr = F.screw("Lockdown SEMS Screw", "PAN", "#6", 0.5, (hx, -2.0, 0), (0, -1, 0), M['bolt'])
    out.append(_mk(scr, M, "R6", "Machine screw SEMS", "01-4466", (0, -0.6, -1.2), "push", pn_job=pn_job))
    return out, dict(stile=stile, assy=RAIL_ASSY[stile].get(size, ""))


def chassis_8800(coll, pn_job):
    """8800 standard rim chassis 68-4261 (p.48): inner parts inside the skill's cover (2-5/8 x 8-3/8 x 2-1/8)."""
    M = X.mats()
    out = []
    blank = X.prism_xd("Chassis Blank", coll, [(-1.15, 0.06), (-1.15, 0.16), (1.15, 0.16), (1.15, 0.06)], -3.9, 3.9)
    for side in (-1, 1):
        wall = X.prism_xd(f"Chassis Wall {side}", coll, [(side * 0.95 - 0.05, 0.16), (side * 0.95 - 0.05, 1.45), (side * 0.95 + 0.05, 1.45), (side * 0.95 + 0.05, 0.16)], -2.9, 2.9)
        with bpy.context.temp_override(active_object=blank, selected_editable_objects=[blank, wall], object=blank):
            bpy.ops.object.join()
    blank.name = "Chassis Blank"
    out.append(_mk(blank, M, "C1", "Chassis blank (Std)", "68-1389", (0, 2.0, 0), mat="ss", pn_job=pn_job))
    for k, z in enumerate((X.Z_CYL, X.Z_LEVER)):                    # 2 outside cylinder hubs (trim drive)
        o = X.cyl(f"Outside Cylinder Hub {k + 1}", coll, (0, -0.16, z), (0, -1, 0), 0.30, 0.55)
        out.append(_mk(o, M, "C2", "Outside cylinder hub", "98-0018", (0, 3.2, 0), "", pn_job=pn_job))
    for k, (z, hand, pn) in enumerate(((X.Z_CYL, "RH", "68-1367"), (X.Z_LEVER, "LH", "68-1366"))):
        o = X.prism_xd(f"Lift Lever {hand}", coll, [(0.15, 0.75), (0.15, 0.95), (0.85, 0.95), (0.85, 0.75)], z - 0.22, z + 0.22)
        out.append(_mk(o, M, "C3" if hand == "RH" else "C4", f"Lift lever ({hand})", pn, (2.0, 2.4, 0), "", mat="ss", pn_job=pn_job))
    o = X.cyl("Latchbolt Spring", coll, (0.30, -0.70, 0.0), (1, 0, 0), 0.12, 0.65)
    out.append(_mk(o, M, "C6", "Latchbolt spring", "98-0028", (2.6, -0.4, 1.4), pn_job=pn_job))
    o = X.prism_xd("Lift Arm", coll, [(-0.35, 1.05), (-0.35, 1.20), (0.10, 1.20), (0.10, 1.05)], -2.4, 1.6)
    out.append(_mk(o, M, "C7", "Lift arm", "68-1137", (-1.5, 2.0, 0), "", mat="ss", pn_job=pn_job))
    for k, z in enumerate((X.Z_CYL, X.Z_LEVER)):
        o = X.cyl(f"Latchbolt Lever Pivot Pin {k + 1}", coll, (-0.9, -0.85, z), (1, 0, 0), 0.06, 1.8)
        out.append(_mk(o, M, "C8", "Latchbolt lever pivot pin", "98-0011", (0, 2.8, 0.6), pn_job=pn_job))
        o = X.cyl(f"Spirol Pin {k + 1}", coll, (-0.2, -0.3, z + 0.55), (0, -1, 0), 0.05, 0.9)
        out.append(_mk(o, M, "C9", "Spirol pin", "01-4512", (0, 3.4, 1.0), pn_job=pn_job))
        o = X.cyl(f"Retaining Ring C{k + 1}", coll, (0.91, -0.85, z), (1, 0, 0), 0.11, 0.03)
        out.append(_mk(o, M, "C10", "Retaining ring, Truarc 5100-43", "01-0005", (2.0, 3.0, 0.6), pn_job=pn_job))
    o = X.cyl("Groove Pin", coll, (-0.6, -0.3, -3.0), (0, -1, 0), 0.05, 0.9)
    out.append(_mk(o, M, "C11", "Groove pin", "01-0008", (0, 3.4, -1.0), pn_job=pn_job))
    return out


# the skill's own parts, named with the manual's item and part number (80 Series, standard rails)
def relabel(parts, model, size, pn_job):
    stile = "wide" if X.DEVICES[model]['wide'] else "narrow"
    rim_8800 = model == "8800"
    names = {
        "80 Rail": ("R3", "Mounting rail", MOUNT_RAIL[stile][size]),
        "80 Push Pad": ("R15", "Push rail", PUSH_RAIL[size]),
        "80 Touchpad Insert": ("R14", "Touch pad assembly", "809"),
        "80 Dogging Hex": ("R13", "Lockdown button", "68-0583"),
    }
    if rim_8800:
        names.update({"Chassis Cover": ("C19", "Cover", "68-0406"), "Latch Bolt": ("C5", "53- standard latchbolt", "68-7417") if "53-" in pn_job.upper() else ("C5", "Standard latchbolt", "68-4413"),
                      "Cover Screw": ("C20", "Screw pack", "68-3905")})
    for o in parts:
        for key, (item, desc, pn) in names.items():
            if key in o.name:
                o["obm_item"] = item
                o["obm_component"] = f"{desc} {pn}" + (" (detail)" if "Slot" in o.name else "")
                o["obm_mfr_pn"] = pn
                break
