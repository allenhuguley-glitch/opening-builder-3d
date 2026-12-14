"""Sargent 351 Powerglide parallel-arm surface closer (CPS, CPSH arms).

Sources (checked 12/14 against the MDI documents):
  - Parts manual 90902 10/25 (AADSS1061306): p.4 351 body (351-CB closer body, 351-C plastic cover, 351-CMC metal cover,
    63-3684 screw pack); p.10 CPS and p.11 CPSH arms (same arm parts as the 281).
  - Template 351 CPS/CPSH heavy duty parallel arm (AADSS1055752; data sheet A7379): Dim A / Dim B table, body holes
    9" x 2-1/2" with the top row 2-5/8" below the top of the door, #12-24 x 2-1/4 FHMS through the body, cover 13-1/16",
    foot bracket detail, #12-24 x 5/8 FHMS, bumper screws, elbow 14-3/4" past the Dim A hole.
  - build-closer-model skill (cover shape: two-piece with parting line and bottom ledge; linkage lengths).
The 351 body mounts straight to the door (no mounting bracket in the parts manual).
Built by closer_parts.build_parallel (shared with the 281).
"""
from obm_core import prism, box, bevel, boolean
from families.closer_parts import build_parallel, rounded_rect, strap, elbow, ARMS  # noqa: F401  (re-exported for older imports)

HOLD_OPEN = {85: (9.5, 10.1875), 90: (8.75, 9.4375), 95: (8.125, 8.8125), 100: (7.5625, 8.25), 105: (7.0625, 7.75), 110: (6.625, 7.3125)}


def cover(x0, x1, zt, zb, P, fin, put, metal):
    upper = prism(rounded_rect(x0, x1, 0, P, 0.35), zb + 0.55, zt, fin, "Cover")
    bevel(upper, 0.12, 3, 40)
    groove = box("g", x0 - 0.1, x1 + 0.1, P - 0.02, P + 0.1, (zb + zt) / 2 + 0.25 - 0.02, (zb + zt) / 2 + 0.25 + 0.02, fin)
    boolean(upper, groove, 'DIFFERENCE')
    ledge = prism(rounded_rect(x0 + 0.1, x1 - 0.1, 0, P - 0.12, 0.3), zb, zb + 0.55, fin, "Cover Ledge")
    for zz in (zb + 0.18, zb + 0.36):
        g = box("g", x0, x1, P - 0.17, P, zz - 0.025, zz + 0.025, fin); boolean(ledge, g, 'DIFFERENCE')
    key, item, pn, d = (("body:cover_metal", "3", "351-CMC", "Metal cover 351-CMC") if metal
                        else ("body:cover", "2", "351-C", "Plastic cover 351-C (non-handed)"))
    put(upper, key, d + ", upper shell", item, pn, (0, 2.6, 0))
    put(ledge, key, d + ", bottom ledge", item, pn, (0, 2.6, -0.6))


SERIES = {
    "family": "closer_351", "series": "351",
    "tables": {"CPS": HOLD_OPEN, "CPSH": HOLD_OPEN},
    "default_deg": {"CPS": 105, "CPSH": 105},
    "cover": {"L": 13.0625, "H": 3.875, "P": 2.1875}, "cover_src": "template / data sheet A7379", "cover_fn": cover,
    "holes": {"cols": 9.0, "rows": 2.5, "top_row_below": 2.625},
    "top_row_from": ("document", "351 CPS/CPSH template: 2-5/8\" below top of door"),
    "stop_below_top": 0.5,
    "mount_bracket": None,
    "mount_screw": {"desc": "#12-24 x 2-1/4 flat head machine screw, through the body to the door (template)", "len": 2.25, "y_head": 2.0},
    "screw_pack": "63-3684", "body_pn": "351-CB", "body_page": "p.4 351 body",
    "body_items": [("1", "Closer body", "351-CB", "body:1"), ("2", "Plastic cover (non-handed)", "351-C", "body:cover"),
                   ("3", "Metal cover (LH or RH)", "351-CMC", "body:cover_metal"), ("", "Screw pack", "63-3684", "screw:mount")],
    "template": "351 CPS/CPSH template (A7379)",
    "check_height": False,
    "source": "Sargent parts manual 90902 (AADSS1061306) p.4, p.10-11; 351 CPS/CPSH template A7379 (AADSS1055752); build-closer-model skill",
}


def build(job):
    return build_parallel(job, SERIES)
