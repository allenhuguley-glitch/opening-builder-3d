"""Corbin Russwin DC8210 parallel arm: the parts the installation instructions add to the surface-closer-creator
skill model (person's rules 12/14: real closer body under the cover, the mounting bracket, every fastener).

Documents (Master Document Index):
  * DC8210 with A2, A4 or A5 heavy duty parallel arm installation instructions 80-9380-8001-152 Rev 3 (MDI 1053878)
      p.2  hole layout, A / B table, mounting screw specifications
      p.3  B. QUIK-INSTALL bracket: #12-14 x 1-1/2 FH self-drilling (4) in countersunk holes (x4)
           C. closer body to QUIK-INSTALL bracket: #12-24 x 5/8 FHMS (4) through the four bracket slots
           E. arm (soffit) bracket to frame: #12-14 x 1-1/2 FH self-drilling (6)
           F. 5/16 hex head arm washer and screw assembly
      p.4  valves (latching speed, closing speed, backcheck intensity), spring power adjuster (1/4" Allen) on the end,
           cover held on each side with 6-32 x 1/4" PBHMS screws
  * Template T31052 DC8210 x A2, A4 or A5 parallel arm mounting (MDI 1058811): cover 12 x 4-7/16 x 2-1/4,
    door holes 10 x 1 (1" in from the cover end, 1-1/2 below the cover top), soffit bracket holes 2-3/4 and
    1-1/2 apart, A and B by opening.

Closer frame (closer_lib): X along the cover, world y = -v (v out from the door face), cover top z = 0, inches.
The cover is the skill's; the body casting proportions inside it are not published (estimates, labeled).
"""
import math
from obm_core import mat, box, cylinder, boolean, tag, parent, IN
import fasteners as FS
from families.closer_parts import solid_cyl, coil

OPENING = 110                       # template column the skill's arm geometry matches (A 4-7/8)
A_TABLE = {85: (8.75, 12.4375), 90: (7.75, 11.5), 100: (6.25, 10.0), 110: (4.875, 8.625)}   # A QUIK-INSTALL, B soffit
HOLE_X, HOLE_Z = 10.0, 1.0           # door hole pattern (p.2, template)
HOLE_END, HOLE_TOP = 1.0, 1.5        # holes 1" in from the cover end, 1-1/2 below the cover top (template)
SOFFIT_OUT, SOFFIT_IN = 2.75, 1.5    # soffit bracket hole pairs (template)
TMPL = "template T31052 (MDI 1058811)"
INSTR = "installation instructions 80-9380-8001-152 (MDI 1053878)"


def patch(C):
    """Before the skill builds: place the door hinge and the soffit bracket pivot by the template's A and B for the
    110 deg column, use the template's soffit hole pattern, and leave the pinion screw off the main arm (the
    instructions' 5/16 hex head arm screw and washer are added as their own parts)."""
    A, B = A_TABLE[OPENING]
    cfg = C.MOUNTS["parallel"]
    hinge_x = -(HOLE_X / 2) - A                          # A: hinge CL to the nearest door hole
    cfg["hinge"] = (hinge_x, cfg["hinge"][1])
    cfg["S"] = (hinge_x + B + SOFFIT_OUT / 2, cfg["S"][1])   # B: hinge CL to the nearest soffit bracket hole
    C.build_pa_bracket = _pa_bracket(C)
    C.build_main_arm = _main_arm(C)


def _main_arm(C):
    def build_main_arm(coll, arm):
        L = C.LA
        m = [C.cyl("hub", 0, 0, 0.13, 0.39, 0.55, coll, bevel=0.04),
             C.prism("bar", [(0.1, -0.47), (L, -0.31), (L, 0.31), (0.1, 0.47)], 0.14, 0.385, coll, bevel=0.05),
             C.cyl("elb", L, 0, 0.13, 0.39, 0.40, coll, bevel=0.04)]
        pad = C.hull(C.circ(L - 2.4, 0, 0.11, 24) + C.circ(L - 1.0, 0, 0.11, 24))
        m.append(C.prism("pad", pad, 0.38, 0.40, coll, bevel=0.008))
        return C.join(m, arm + " Main Arm")
    return build_main_arm


def soffit_holes(far):
    """(x, v) of the 6 soffit bracket holes, origin = shoe pivot. far = v of the frame stop edge.
    Spacings from the template; row depths scaled from the template drawing (not dimensioned)."""
    o, i = SOFFIT_OUT / 2, SOFFIT_IN / 2
    r_out, r_in, c1, c2 = far + 0.32, far + 0.57, far + 1.26, far + 2.0
    return [(-o, r_out), (o, r_out), (-i, r_in), (i, r_in), (0, c1), (0, c2)]


def _pa_bracket(C):
    def build_pa_bracket(coll, part):
        lip_v, far = 1.0, -3.8
        pts = [(-2.0, far), (2.0, far), (2.0, far + 0.85), (1.30, far + 1.35), (1.30, lip_v + 0.17),
               (-1.30, lip_v + 0.17), (-1.30, far + 1.35), (-2.0, far + 0.85)]
        plate = C.prism("soffit plate", [(x, -v) for x, v in pts], 1.43, 1.56, coll, bevel=0.04)
        C.boolean(plate, C.box("lip", -1.425, 1.425, -(lip_v + 0.17), -lip_v, 0.30, 1.56, coll, bevel=0), 'UNION')
        for x, v in soffit_holes(far):                    # countersunk from below for the FH screws
            C.boolean(plate, C.cyl("h", x, -v, 1.2, 1.8, 0.125, coll, bevel=0, n=32))
            C.boolean(plate, C.loft("cs", [[(px, py, z) for px, py in C.circ(x, -v, r, 32)] for r, z in ((0.23, 1.40), (0.125, 1.505))], coll, bevel=0))
        C.finish(plate, 0.02)
        parts = [plate]
        for x in (-0.62, 0.62):
            rib = C.hull(C.circ(x, -(far + 0.9), 0.14, 24) + C.circ(x, -(lip_v - 0.55), 0.14, 24))
            parts.append(C.prism("rib", rib, 1.37, 1.45, coll, bevel=0.03))
        return C.join(parts, part + " PA Bracket")
    return build_pa_bracket


def add(C, job):
    """After the skill builds (closed pose): add body, QUIK-INSTALL bracket and every fastener. Door-side parts
    are parented to the skill's DOOR HINGE so the poses carry them; the arm screw rides the main arm."""
    import bpy
    hinge = bpy.data.objects["DOOR HINGE"]
    main = next(o for o in bpy.data.objects if o.name.endswith("Main Arm"))
    arm_mat = C.MATS["arm"]
    iron = mat("DC8000 Cast Iron Body", (0.16, 0.16, 0.17), 0.55, 0.7)
    steel = mat("Zinc Plated Steel", (0.66, 0.67, 0.70), 0.35, 1.0)
    dark = mat("Black Oxide Steel", (0.06, 0.06, 0.065), 0.45, 0.8)
    new, door = [], []

    def put(o, comp, item, ex, on_door=True):
        tag(o, comp, item, ex, "door", job.get("part_number", ""))
        new.append(o)
        if on_door:
            door.append(o)
        return o

    # ---- QUIK-INSTALL bracket 754F18 (p.2-3): back plate on the door, end tabs with the closer slots ----
    t = 0.105                                         # 12 ga (estimate)
    bx, bz0, bz1 = 5.45, -0.45, -4.0                  # outline scaled from the p.2 drawing
    tab_x = 5.65                                      # end tabs just inside the cover ends (cover screws reach them)
    q = box("QUIK-INSTALL Bracket", -bx, bx, -t, 0.0, bz1, bz0, arm_mat)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (tab_x - t), sx * tab_x))
        boolean(q, box("tab", x0, x1, -1.9, 0.0, -3.45, -0.95, arm_mat), 'UNION')
        boolean(q, box("web", *sorted((sx * bx, sx * tab_x)), -t, 0.0, -3.45, -0.95, arm_mat), 'UNION')
        for z in (-1.4, -3.0):                        # the four slots, open to the front edge
            boolean(q, box("slot", x0 - 0.05, x1 + 0.05, -2.0, -0.45, z - 0.12, z + 0.12, arm_mat), 'DIFFERENCE')
        boolean(q, solid_cyl("cover screw hole", 0.06, x0 - 0.05, x1 + 0.05, arm_mat, 16, 'X', (0, -0.52, -2.0)), 'DIFFERENCE')
    boolean(q, solid_cyl("adjuster access", 0.32, -tab_x - 0.1, -tab_x + t + 0.1, arm_mat, 32, 'X', (0, -1.15, -2.2)), 'DIFFERENCE')
    holes = [(sx * HOLE_X / 2, -HOLE_TOP - dz) for dz in (0.0, HOLE_Z) for sx in (-1, 1)]
    for x, z in holes:                               # countersunk holes (x4), p.3
        boolean(q, solid_cyl("h", 0.125, -t - 0.05, 0.05, arm_mat, 24, 'Y', (x, 0, z)), 'DIFFERENCE')
    put(q, "QUIK-INSTALL bracket 754F18", "Q", (0, -0.6, 0))
    for k, (x, z) in enumerate(holes, 1):
        s = FS.screw(f"QUIK-INSTALL Bracket Screw {k}", "FH", "#12", 1.5, (x, -t, z), (0, 1, 0), steel, wood=True)
        put(s, "QUIK-INSTALL bracket screw #12-14 x 1-1/2 FH self-drilling", "B", (0, -1.2, 0))

    # ---- closer body (cast iron, rack and pinion) under the cover; proportions = estimate ----
    yc, zc, R = -1.15, -2.2, 0.80
    body = solid_cyl("Closer Body", R, -5.0, 5.0, iron, 48, 'X', (0, yc, zc))
    px, pv = C.MOUNTS["parallel"]["P"]
    boolean(body, box("boss", px - 1.0, px + 1.0, -2.0, -0.3, -3.6, -0.32, iron), 'UNION')
    boolean(body, box("back rail", -5.0, 5.0, -0.4, -t, zc - 0.5, zc + 0.5, iron), 'UNION')
    for sx in (-1, 1):                                # end lugs tapped for the four #12-24 screws
        boolean(body, box("lug", *sorted((sx * 4.9, sx * (tab_x - t))), -1.0, -0.3, -3.35, -1.05, iron), 'UNION')
    put(body, "Closer body DC8210 (cast iron, rack-and-pinion)", "1", (0, -2.2, -1.0))
    piston = solid_cyl("Piston", R - 0.1, px - 1.7, px + 1.7, steel, 40, 'X', (0, yc, zc))
    piston["obm_internal"] = True
    put(piston, "Piston with rack (inside closer body)", "1", (0, -2.2, -2.0))
    spring = coil("Closing Spring", -4.75, px - 1.75, R - 0.2, 0.11, (yc, zc), steel)
    spring["obm_internal"] = True
    put(spring, "Closing spring (inside closer body)", "1", (0, -2.2, -2.6))
    valves = [("Closing Speed Valve", "Closing speed valve, 1/8 hex (closer body)", (px + 0.65, -1.55, -0.32), (0, 0, 1)),
              ("Latching Speed Valve", "Latching speed valve, 1/8 hex (closer body)", (4.2, yc, zc + R), (0, 0, 1)),
              ("Backcheck Intensity Valve", "Backcheck intensity valve, 1/8 hex (closer body)", (px - 0.5, -2.0, -2.9), (0, -1, 0))]
    for name, comp, at, d in valves:
        v = FS.screw(name, "FIL", "#10", 0.25, at, (-d[0], -d[1], -d[2]), steel, recess=False)
        put(v, comp, "1", (0, -2.2, 0.6))
    adj = cylinder("Spring Power Adjuster", 0.24, -5.22, -5.0, steel, 6, 'X', (0, yc, zc))
    boolean(adj, cylinder("hex socket", 0.145, -5.3, -5.1, steel, 6, 'X', (0, yc, zc)), 'DIFFERENCE')
    put(adj, "Spring power adjuster, 1/4 hex (closer body)", "1", (-0.8, -2.2, 0))
    for sx in (-1, 1):
        for k, z in enumerate((-1.4, -3.0), 1):
            s = FS.screw(f"Closer Mounting Screw {'L' if sx < 0 else 'R'}{k}", "FH", "#12", 0.625,
                         (sx * tab_x, -0.6, z), (-sx, 0, 0), dark)
            put(s, "Closer mounting screw #12-24 x 5/8 FHMS (closer to QUIK-INSTALL bracket)", "C", (sx * 1.0, 0, 0))
        s = FS.screw(f"Cover Screw {'L' if sx < 0 else 'R'}", "PAN", "#6", 0.25, (sx * 6.0, -0.52, -2.0), (-sx, 0, 0), steel)
        put(s, "Cover screw 6-32 x 1/4 PBHMS", "Cover", (sx * 1.5, 0, 2.5))

    # ---- arm screw (p.3 F) on the pinion, rides the main arm ----
    w = FS.washer("Arm Washer", 0.80, 0.33, 0.06, (px, -pv, 0.45), (0, 0, -1), steel)
    put(w, "Arm screw assembly 5/16 hex head with arm washer", "F", (0, 0, 1.2), on_door=False)
    s = FS.screw("Arm Screw", "HEX", "5/16", 0.75, (px, -pv, 0.45), (0, 0, -1), steel)
    put(s, "Arm screw assembly 5/16 hex head with arm washer", "F", (0, 0, 1.6), on_door=False)
    for o in (w, s):
        parent(o, main)

    # ---- soffit bracket screws (p.3 E): 6 from below into the frame ----
    S = C.MOUNTS["parallel"]["S"]
    for k, (x, v) in enumerate(soffit_holes(-3.8), 1):
        s = FS.screw(f"Soffit Bracket Screw {k}", "FH", "#12", 1.5, (S[0] + x, -(S[1] + v), 1.43),
                     (0, 0, 1), steel, wood=True)
        put(s, "Soffit bracket screw #12-14 x 1-1/2 FH self-drilling", "E", (0, 0, -1.5), on_door=False)

    for o in door:
        parent(o, hinge)
    return new


def manifest_extras(C, job):
    A, B = A_TABLE[OPENING]
    P = C.MOUNTS["parallel"]
    values = [
        {"key": "H", "label": "Cover height", "unit": "in", "required": True, "value": 4.4375, "from": "document", "where": TMPL + ' (4-7/16)'},
        {"key": "cover_len", "label": "Cover length", "unit": "in", "required": True, "value": 12.0, "from": "document", "where": TMPL + ' (12)'},
        {"key": "cover_P", "label": "Cover projection", "unit": "in", "required": True, "value": 2.25, "from": "document", "where": TMPL + ' (2-1/4)'},
        {"key": "holes_x", "label": "Door hole pattern width", "unit": "in", "required": True, "value": HOLE_X, "from": "document", "where": INSTR + " p.2; " + TMPL},
        {"key": "holes_z", "label": "Door hole pattern height", "unit": "in", "required": True, "value": HOLE_Z, "from": "document", "where": INSTR + " p.2; " + TMPL},
        {"key": "A", "label": f"A, hinge CL to QUIK-INSTALL bracket hole ({OPENING} deg)", "unit": "in", "required": True, "value": A, "from": "document", "where": INSTR + " p.2 table"},
        {"key": "B", "label": f"B, hinge CL to soffit bracket hole ({OPENING} deg)", "unit": "in", "required": True, "value": B, "from": "document", "where": INSTR + " p.2 table"},
        {"key": "soffit_out", "label": "Soffit bracket outer holes apart", "unit": "in", "required": True, "value": SOFFIT_OUT, "from": "document", "where": TMPL},
        {"key": "soffit_in", "label": "Soffit bracket inner holes apart", "unit": "in", "required": True, "value": SOFFIT_IN, "from": "document", "where": TMPL},
        {"key": "LA", "label": "Main arm (pinion to elbow)", "unit": "in", "required": False, "value": C.LA, "from": "estimate", "where": "no document gives it: surface-closer-creator skill"},
        {"key": "PIN_X", "label": "Pinion from cover centre", "unit": "in", "required": False, "value": P["P"][0], "from": "estimate", "where": "no document gives it: surface-closer-creator skill"},
        {"key": "PIN_V", "label": "Pinion from mounting face", "unit": "in", "required": False, "value": P["P"][1], "from": "estimate", "where": "no document gives it: surface-closer-creator skill"},
    ]
    published = [
        {"label": f"Cover projection ({TMPL})", "value": 2.25, "tol": 0.03, "measure": {"kind": "size", "node": "Cover", "axis": "y"}},
        {"label": f"Door hole pattern width ({INSTR})", "value": HOLE_X, "tol": 0.01, "measure": {"kind": "dist", "a": "QUIK-INSTALL Bracket Screw 1", "b": "QUIK-INSTALL Bracket Screw 2", "axis": "x"}},
        {"label": f"Door hole pattern height ({INSTR})", "value": HOLE_Z, "tol": 0.01, "measure": {"kind": "dist", "a": "QUIK-INSTALL Bracket Screw 1", "b": "QUIK-INSTALL Bracket Screw 3", "axis": "z"}},
        {"label": f"Soffit bracket outer holes ({TMPL})", "value": SOFFIT_OUT, "tol": 0.01, "measure": {"kind": "dist", "a": "Soffit Bracket Screw 1", "b": "Soffit Bracket Screw 2", "axis": "x"}},
    ]
    estimates = [
        "no document gives it: closer body casting, piston and spring inside the cover (instructions show the body outline only; scaled to fit the 12 x 4-7/16 x 2-1/4 cover)",
        "no document gives it: QUIK-INSTALL bracket 754F18 outline, thickness and slot positions (scaled from the instructions p.2-3 drawings)",
        "no document gives it: soffit bracket hole row depths (spacings 2-3/4 and 1-1/2 are on the template; rows scaled from its drawing)",
        "no document gives it: main arm length, pinion position and shoe offsets (surface-closer-creator skill)",
        "no document gives it: valve positions on the body (from the instructions p.4 illustration)",
        "no document gives it: soffit bracket underside 1.43 above the cover top (template gives 1-9/16 from 3-1/16 less 1-1/2); kept so the skill's arm stays joined",
        "lettering on arms omitted",
    ]
    source = (f"Corbin Russwin DC8210 {INSTR}; {TMPL}; "
              "arm and cover from the surface-closer-creator skill (catalog 45528, MDI 1003808)")
    return values, published, estimates, source
