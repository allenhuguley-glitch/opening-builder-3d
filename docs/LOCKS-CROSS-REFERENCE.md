# Lock bodies: cross-reference against Sargent documents (2026-12-13)

Models come from the person's lock skills, run unchanged except for the fixes listed below:
`blender/families/lockbody_sargent_8205_v02.py` (mortise-lockbody-creator) and
`blender/families/lockbody_sargent_10x_v02.py` (cylindrical-lockbody-creator). Wrappers `lock_8200.py` and
`lock_10x.py` tag every part with its parts-manual item and part number, and write a `parts_check` into the
manifest. The program shows it under **Parts manual check** and the validator fails a model that is missing a
manual item.

## Documents read
| Document | Id | Used for |
|---|---|---|
| 8200 Lockbody Parts Manual A4741 07/2026 | AADSS1014667 | 8205 parts list, manual p.2 (22 items) |
| Template 7057 (8200/7800 door prep, 09-May-19) | (Shopify CDN copy) | front 8 x 1-1/4, screws 7-1/4, 1.797, 3-7/8, 2.469, mortise 29/32 x 4-1/8 |
| ANSI curved lip strike | AADSS1055593 | 4-7/8, screws 4-1/8, lip 3-3/8 centered, 3/8 above lock front C/L, lip 1-1/4 |
| 10X Parts Manual A8287 02/26 | AADSS1182311 | parts (p.3-14), latch p.8, strike p.9 |
| Template A8294 (12/22) | AADSS1181919 | 2-1/8 bore, 1" edge bore, through-bolts 2 x 1-3/8, front 2-1/4 x 1-1/8, screws 1-5/8 |
| 10X catalog 02/26 | AADSS1182289 | p.5 latch/front, p.6 L lever 4-1/2 x 2-15/16, L rose 3-1/2 |

## Fixes made
- **8205 strike lip** (v02): v01 drew the curved lip 2.1" long, centered 0.67" below the strike center. The
  strike drawing shows the lip 3-3/8" long, centered on the strike. Fixed.
- **10X cylinder spacer** (v02): A8287 item 7 (10-1278) was missing. Added; the manual gives no size, so it is an estimate.

## Parts check result
- 8205: all 21 solid items of A4741 p.2 are in the model (item 19 is grease). Also in the model, outside that
  page: lock front (case assembly), armor front + screws, front mounting screws, spindles, mortise cylinder,
  thumbturn, strike. Two small pieces (cylinder retainer boss, locking piece guide pin) are not separate manual
  items; they are labelled as part of the case assembly with estimated shapes.
- 10XG05: items 1-9, 11, 12 in the lock set; strike box (item 10) is the optional WBS- part. The lock body file
  leaves out the levers and roses, as the skill says.

## Open questions
- 10X L lever: catalog p.6 says 4-1/2" long, 2-15/16" from the door; parts manual p.14 says 5" and 2-1/2". The
  model uses the catalog.
- 10X latch tube is exactly the 1" edge bore (no clearance).
- 8205 armor screws 6-3/8 apart and the case outline are the skill's numbers (template A8399); 7057 confirms only that they fit.
