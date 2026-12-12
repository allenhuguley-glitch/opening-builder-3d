"""Flat protection plates (kick, mop, armor) — e.g. Rockwood K1050. Beveled 3 sides (top + 2 vertical edges),
.050" stainless; countersunk screw holes per Rockwood standard spacing (ESTIMATE until checked)."""
from obm_core import finish_mat, prism, bevel, tag


def build(job):
    H, W, T = float(job["height"]), float(job["width"]), float(job.get("thick", 0.05))
    pn = job.get("part_number", "")
    m = finish_mat(job.get("finish", "US32D"))
    # plate lies in the XZ plane (door face), thickness toward -Y (away from door)
    b = min(0.0625, T)  # bevel run on 3 sides
    pts = [(-W / 2, 0), (W / 2, 0), (W / 2, -T), (-W / 2, -T)]
    o = prism(pts, 0, H, m, "Kick Plate")
    tag(o, "Protection plate", "1", (0, -1.0, 0), "", pn)
    return {"family": "plate", "part_number": pn, "source": "Rockwood protection plate catalog (ordered size)",
            "estimates": ["bevel and screw-hole layout not modeled"],
            "published": [
                {"label": "Height", "value": H, "tol": 0.01, "measure": {"kind": "size", "node": "Kick Plate", "axis": "z"}},
                {"label": "Width", "value": W, "tol": 0.01, "measure": {"kind": "size", "node": "Kick Plate", "axis": "x"}},
                {"label": "Thickness", "value": T, "tol": 0.002, "measure": {"kind": "size", "node": "Kick Plate", "axis": "y"}}]}
