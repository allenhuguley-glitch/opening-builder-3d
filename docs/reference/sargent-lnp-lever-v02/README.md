# Sargent LNP lever, v02 (12/20/2026)
Family `blender/families/lever_sargent_lnp_v02.py`, model `Sargent_LNP_Lever_RH_v02`, built with the approved LNA v07 / LNB v03 / LNL v07 method (lever-creator skill). The older unapproved `Sargent_LNP_Lever_RH_v01` is untouched. Not in keep-list.json until the person approves the render.
Sources: catalog 90115 p.11 P plan (5-1/2 long, 2-1/2 projection, tip 5/16, hub end 0.54, LN rose 2 x 5/16); heights from the straight-on picture (`person_front_view.png`, 123.1 px/in, tip to hub end = 5.5 in). Front outline matches the picture 97% (IoU, left of the rose).
Sweep (start u 2.25, exponent 2.05) is a fit of the traced p.11 drawing (about 0.03 in); its constant is solved so length 5.5 and tip 5/16 come out exact.
Guesses (labeled in the model): picture heights (about 0.04), plate thickness 0.36, hub end half ellipse 0.60, cross-section exponent 4, shank 1.08 dia, edge rounding, picture rose 3.05 vs catalog 2.
Review sheet: `lnp_v02_review_sheet.png` (angled-picture camera angles are fitted to outlines, about +/-10 deg).
