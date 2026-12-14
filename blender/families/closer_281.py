"""Sargent 281 Powerglide parallel-arm surface closer (P10, PS, CPS, CPSH arms).

Sources (checked 12/14 against the MDI documents):
  - Parts manual 90902 10/25 "281, 351 and 1431 Series" (AADSS1061306): p.3 body (281-CB closer body, 63-0555 mounting
    bracket pk, 281-C plastic cover, 281-CMC metal cover, 63-3481 screw pack); p.9 P10, p.10 CPS, p.11 CPSH, p.12 PS arms.
  - Templates: A7389 281 CPS/CPSH (AADSS1055787), 281 P10/PH10 (AADSS1055788), 281 PS/PSH (AADSS1055791): Dim A / Dim B
    tables, 281 mounting bracket 11-3/4" with holes 10-3/8" x 1" 3" below the stop line, #12-24 x 5/8 FHMS, foot bracket
    detail, bumper screws (two #12-24 x 1-3/4, one #12-24 x 1), elbow 14-3/4" past the Dim A hole.
  - Sargent 281 catalog 90119 05/23: housing 11-13/16" x 4-3/8" x 2-3/16".
Built by closer_parts.build_parallel (shared with the 351): real body under the cover, arms in the closer's finish,
every fastener from the template, closed position as on the Corbin Russwin DC8210.
"""
from obm_core import prism, bevel
from families.closer_parts import build_parallel, rounded_rect, ARM_ITEMS, ARMS  # noqa: F401  (ARMS: older imports)


def cover(x0, x1, zt, zb, P, fin, put, metal):
    o = prism(rounded_rect(x0, x1, 0, P, 0.3), zb, zt, fin, "Cover")
    bevel(o, 0.18, 3, 40)
    if metal:
        put(o, "body:cover_metal", "Metal cover 281-CMC", "4", "281-CMC", (0, 2.6, 0))
    else:
        put(o, "body:cover", "Plastic cover 281-C (non-handed)", "3", "281-C", (0, 2.6, 0))


SERIES = {
    "family": "closer_281", "series": "281",
    "tables": {
        "CPS": {85: (9.4375, 4.5625), 90: (8.75, 3.9375), 95: (8.125, 3.3125), 100: (7.5625, 2.6875), 105: (7.0625, 2.1875)},
        "CPSH": {85: (9.4375, 4.5625), 90: (8.75, 3.9375), 95: (8.125, 3.3125), 100: (7.5625, 2.6875), 105: (7.0625, 2.1875)},
        "P10": {120: (8.5625, 3.875), 180: (6.6875, 2.0)},
        "PS": {85: (10.5, 5.6875), 90: (9.8125, 5.0), 95: (9.1875, 4.375), 100: (8.5625, 3.75), 105: (8.0625, 3.25), 110: (7.5625, 2.75)},
    },
    "default_deg": {"CPS": 105, "CPSH": 105, "P10": 120, "PS": 105},
    "cover": {"L": 11.8125, "H": 4.375, "P": 2.1875}, "cover_src": "catalog 90119", "cover_fn": cover,
    "holes": {"cols": 10.375, "rows": 1.0, "top_row_below": 3.5},
    "top_row_from": ("estimate", "template: 3\" below the stop edge; stop edge 1/2\" below top of door is an estimate"),
    "stop_below_top": 0.5,
    "mount_bracket": {"L": 11.75, "pn": "63-0555", "item": "2"},
    "mount_screw": {"desc": "#12-24 x 5/8 flat head machine screw, mounting bracket to door (template)", "len": 0.625, "y_head": 0.105},
    "screw_pack": "63-3481", "body_pn": "281-CB", "body_page": "p.3 281 body",
    "body_items": [("1", "Closer body", "281-CB", "body:1"), ("2", "Mounting bracket pk", "63-0555", "body:2"),
                   ("3", "Plastic cover (non-handed)", "281-C", "body:cover"), ("4", "Metal cover (LH or RH)", "281-CMC", "body:cover_metal"),
                   ("", "Screw pack", "63-3481", "screw:mount")],
    "template": "281 template (A7389 CPS/CPSH, P10/PH10, PS/PSH)",
    "source": "Sargent parts manual 90902 (281/351/1431, AADSS1061306); 281 templates A7389 CPS/CPSH, P10/PH10, PS/PSH; Sargent 281 catalog 90119",
}


def build(job):
    return build_parallel(job, SERIES)
