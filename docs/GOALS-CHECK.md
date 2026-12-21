# Goals check

Reviewed at the end of every step, before the pause. Each line: the person's requirement, where it
stands, and what is still open. Status: DONE, PARTIAL, OPEN.

## Program (12/12 goal, 12/13 restatement)
| # | Requirement | Status | Where / what is open |
|---|---|---|---|
| G1 | Mac + Windows desktop program (not a website) | DONE | Tauri 2; CI builds .dmg (Windows .msi/.exe paused 12/16, testing phase: Mac only) |
| G2 | True-to-scale manufacturer parts, built in Blender (engine until further notice) | PARTIAL | Hinges, levers, 351/281/DC8000 closers, 80 Series exits, 8200/10X/ML2000 locks. Door and frame still placeholders |
| G3 | Every part separate, movable, dissectible like the parts manual | PARTIAL | Explode, motions, parts-manual check on locks/exits; not every family has a parts check |
| G4 | Lists all part numbers; a model is generated only when asked | DONE | Catalog 37,667 numbers (most series ASSUMPTION, not verified) |
| G5 | Generate finds catalog/template/manual itself (internet required), reads values, builds, validates | PARTIAL | v0.21.0: reads every Master Document Index record (10,144 documents, was ~2,800: records without a plain link were never seen), MDI first, web search only as fallback. Products with no family: drafts a new family from the same kind's family + values read from documents, preview build, saved only on approval. Reading values by label is a heuristic: not yet run against a real Best template (dormakaba/bestaccess hosts are blocked from the container). Web search still returned 0 results in the app (open) |
| G6 | Independent scale validators | DONE | validate-all, self-tests, Blender model checks |
| G7 | Assemble door + frame + hardware per install instructions; into building models; code checks | PARTIAL | Opening assembly + code checks; building import not started |
| G8 | Open-ended, extensible; no new Blender script per product | MET for kinds that have a family (v0.21.0: new makers/series of those kinds are drafted automatically). New designs and new kinds: Claude builds the family once from the documents (v0.22.0), the program checks it, approval, then offline (person's choice 12/13; the rough offline draft stays only as a quick look) | Every family is a definition built by one builder; new products and new families are made in the family editor. A product with a shape no operation or profile function covers yet would need a new builder function (a program update), not a per-product script |
| G9 | Standing rule: parts manual full breakdown + parts check on every model | PARTIAL | Locks, 8810 exit; hinges/plates/thresholds have no parts manual check yet |
| G13 | "This doesn't look right, check this part" with a Claude connector, approval required | DONE | Check this part (v0.12.0): Claude Code, Claude API, or Dropbox for a Claude chat |
| G12 | Program's changes to part definitions shown for approval | DONE | Changes tab (v0.11.0) |
| G10 | Quality never settled: proven to manufacturer data or metered scaling | PARTIAL | Verified only when all required values come from documents; missing values are metered from documented parts or left empty (v0.13.0); script families still carry hand-set estimates until converted |
| G11 | Not a generic designer; existing library models stay as proven | DONE | Conversion only when the rebuild matches within 0.005" (prove_definitions.py in CI) |
| G14 | Improvements and tweaks sync between computers through Dropbox | DONE | v0.14.0 library sync (step 6); waiting on a first real two-computer run

## Part builder (design doc, approved 12/13)
| # | Step | Status | Open |
|---|---|---|---|
| S1 | Definition format + one Blender builder; hinge, plate, threshold | DONE v0.9.0 | |
| S2 | Dimensions table with sources; edits = new version; Verified → ALT model | DONE v0.10.0 | Panel not screenshotted (headless browser cannot load library models) |
| S3 | Proposals from documents, approval screen, versions, rollback | DONE v0.11.0 | Versions are kept on each computer until Dropbox sync (S6). Parts-manual items missing from a definition are not proposed yet (needs parts-manual readers per family, S7) |
| S4 | Check this part (offline check, then Claude, approval) | DONE v0.12.0 (CI 49128702048 green) | Not yet run against live Claude (no key/Claude Code tested here); the offline check does not re-run Generate's document reading itself (the request lists the documents Generate used) |
| S5 | Metered estimates (scale from nearest documented part) | DONE v0.13.0 | Generate (hinge) uses the meter; the hand-set estimates inside not-yet-converted family scripts (e.g. 281 cover height) are replaced as each family converts (S7) |
| S6 | Dropbox library sync (_library: definitions, models, proposals, history) | DONE v0.14.0 | Per-computer files merge without overwriting; conflicts listed in Changes. Not yet run between two real computers (the container has no Dropbox folder); the merge itself is tested with two simulated computers |
| S7 | Convert remaining families (levers, closers, exits, locks) | DONE v0.20.0 (revisited 12/13, one family per go-ahead) | Every family is a definition, each proven against its old script in CI: hinge, plate, threshold, lever, 351, 281, DC8000 closers, ML2000 (v0.17.0), 8200 (v0.18.0), 10X (v0.19.0), 80 / PE80 exits and P700 trim (v0.20.0). New products in any family now go through definitions and the family editor, not new scripts |
| S8 | Family editor for new categories | DONE v0.16.0 | Script tab > Part families. A family made only in the editor builds in Blender and passes its checks (CI). Not yet used on a real new product category |
| RB | ROLLBACK (person 12/14, every recommendation chosen): skill scripts and parts manuals are the only source of truth | DONE v0.26.0 | blender/build_part.py runs families/<family>.py (the skill scripts) for every product; an approved script version (Check this part, or a family Claude wrote with the matching skill) travels as job.family_script. Removed: automatic drafting (research/draftfamily.ts), metered estimates (research/meter.ts), proposals from documents, the family editor's editing (Script > Part families is view only). Build with Claude writes or extends the skill's script (skills in blender/skills/*.md); a kind with no skill gets a new skill for review. Kept: MDI reading, part-number decoding, lockset trim rules, Reset, animation, Opening Builder export, validators, Check this part, Dimensions edits (person's ALT/version, built from the data transcription proven equal to the script). Catalog lists only the numbers that build a complete model (about 4,240); any other valid number still decodes when typed. Supersedes S9 (drafting), step 5 (metering), step 8 (editing) |
| S10 | New design: Claude builds the family once, the program checks and reuses it (person's choice 12/13, 2:01 PM) | DONE v0.22.0 (program side) | src/check/newfamily.ts: Generate sends the MDI documents + their text + the same-kind example family to Claude Code (may run Blender to test) or the Claude API; the program refuses a definition without sources, documented checks or valid operations, builds it, checks every documented dimension and the parts manual list, and saves it only on Approve. Not yet run against live Claude. Best 45H waits for dhwsupport.dormakaba.com / bestaccess.com in a new cloud environment. Offline drawing-to-geometry step dropped by the person |
| S11 | Build with Claude gets the right documents and can read them (Securitron M32 report 12/14) | DONE v0.25.0 | Search words lead with the product code when the series name is descriptive (M32, not "Magnetic locks and strikes"); once any document names the product, documents that only share the kind word are dropped. Each document goes beside the request as the PDF (Claude Code's Read tool shows drawings; API gets document blocks) and as page-by-page text, so no PDF extractor or shell command is needed. Securitron installation instructions count as templates (person 12/14). With no parts manual, the installation instructions' parts list is the breakdown. Catalog Reset button |
| R1 | Locksets include their trim unless ordered body only, any maker (person 12/13 2:11 PM); separate files placed together | DONE v0.23.0 for Sargent 8200 (L lever) and the ML2000 body; Sargent A, B, E, F, J, P, W levers and L v02 built as LN rose trim files from the traced p.11 plan outlines (v0.49.0: catalog 90115 p.11 sizes, Design Lab heights; Inspector checks 13 outline vs drawing and 14 creases pass; Modeled until the person approves the overlays, check 15); L v01 moved to _rejected (outline off the drawing); Corbin Russwin ML2000 levers: 5 designs in the program as outside + inside trim files (v0.41.0), Dirke/Essex/Princeton to re-trace; 10X set is still one file | catalog `lockset()` + library loadSet: body file + trim file on the body's mounts, only on the sides the function has trim (parts manual), inside = mirror through the door |
| R2 | Build only what the catalog number names, decoded with the maker's How To Order page (person 12/13 2:15 PM) | DONE v0.24.0 for Sargent 8200 and Corbin Russwin ML2000; OPEN: other series still on seed tables (10X, CL3300, exit devices, the other makers) | Codes read from the catalogs in the built-in browser: Sargent 90115 p.51 (functions p.18-27, roses/escutcheons and levers p.7-13, Gramercy p.52), ML2000 45300 p.77-80 (trim designs p.22-58). `decode()` reads any typed number with every listed code plus the codes kept as `more` (not listed one by one); `valid()` holds the page's rules (lever only with a rose, WT/LS/FE standard levers, Vineyard G/L, lock-only trim keys). Body only: Sargent = no rose/escutcheon code ("8205 26D"); ML2000 = trim key ("ML2055 LL 626"). scripts/howtoorder-test.ts |
| S9 | Generate drafts a new family when none exists; MDI first (person 12/13 1:28 PM) | DONE v0.21.0 | src/research/draftfamily.ts; MDI records in docindex.ts parseMdi. Draft keeps the starting family's shapes; its part numbers are removed until the new maker's parts manual is read |
| L1 | Sargent LNA lever v07 (person 12/20: "approved and should be the standard") | DONE (Modeled; checks 13/15 same limits as v06) | Remodeled from the person's 6 angle pictures + catalog 90115 p.11 (flat blade 1.0 deep, analytic centerline); replaces v06 in keep-list; lever-creator skill rewritten to this method. OPEN: LNL and other levers not yet remodeled with it; rose 2.0 (catalog) vs 2.6 (pictures) unanswered |

## Process rules
- Pause after every step; the person decides whether to proceed (12/13).
- Review this file at the end of each step and update it in the same commit.

## v0.26.1 (12/14): Sargent 281 checked against its parts manual
| Goal | Check | Result |
|---|---|---|
| Parts manual on every model | 281 vs parts manual 90902 p.3 (body) and p.9-12 (P10, CPS, CPSH, PS) | every item in the model with the manual's part number; mounting bracket 63-0555, pivot, pivot screw, spacer, bumper, CPSH insert, PS stop and hole plug were missing and are added |
| True to the templates | 281 templates A7389 (CPS/CPSH), P10/PH10, PS/PSH | body was placed at Dim A + 11/16 (wrong): now at Dim B; per-arm A/B tables; mounting bracket 11-3/4; foot bracket detail; closed elbow at 14-3/4 beyond the Dim A hole |
| Never estimate silently | remaining unpublished values | listed in the manifest: stop line 1/2" below top of door, cover centred on the holes, spindle depth, bracket thickness, bumper/spacer/stop placement |
| Animation | levers turn down | the viewer picks the turn direction from the lever's own geometry (scripts/lever-motion-test.ts) |

## v0.26.2 (12/14): closer animation on a generic door and frame
| Goal | Check | Result |
|---|---|---|
| Showcase the closer (person 12/14) | Library view of any parallel-arm closer (281, 351) | generic 36" door (top 30") and frame added only in the viewer; never listed, exploded, exported or put in assemblies; door and closer body swing, frame and foot bracket stay |
| Real closer motion (Sargent videos) | scripts/closer-anim-test.ts | opening free to 70°, back check after 70°; closing sweep to 10°, latch last 10°; 6.97 s from 90° |

## v0.27.0 (12/14): closer corrections (person's list, phase 1 of 3)
| Goal | Check | Result |
|---|---|---|
| Arms/brackets in the ordered finish | materials of Main Arm, Forearm, Foot Bracket, Bumper Holder | "<finish> arm" material (was black); 351 catalog no longer turns BRZ/WHT into black |
| Correct closed start | elbow toward the latch, both arms near parallel to the door (DC8210, Sargent templates 14-3/4") | 281 and 351 share closer_parts.closed_start; 351 was on the wrong branch |
| Real body under the cover | 281-CB / 351-CB | cast body: bore housing, end caps, pinion boss, flange, ribs; pinion, piston, spring (internal), three valves, power adjust nut; 281 mounting bracket 63-0555 with flanges |
| Every fastener | templates + parts manual | door screws (#12-24 x 5/8 on 281 bracket, x 2-1/4 through 351 body), body-to-bracket screws (281, ESTIMATE), foot bracket #12-24 x 5/8 (4), bumper #12-24 x 1-3/4 (2) + x 1 (1), pivot screw, arm screw |
| Code check | 351 on a 7'-0" frame | now 78-3/16" AFF (PASS) because the 351 holes are placed from the template (top row 2-5/8"); depends on the ESTIMATE that the cover is centred on the holes |

## v0.28.0 (12/14, phase 2 of the person's corrections: exit devices)
- Every Sargent 80 Series device (8300, 8400/NB, 8500, 8600/NB, 8700/NB, 8800, 8900) now carries the parts manual A8231 items for its chassis (p.3, 4, 6, 10, 12, 14, 28, 37, 48), the 8700 top and bottom cases (p.32, 33, 38), the 900 mortise lock (p.92, all 22 items) and the rail (p.112-113), each tagged with item and part number.
- Fasteners from the installation instructions and screw chart (A6770P p.2): chassis mounting #10-24 x 3/4 FH (template 4415H holes 1.530 x 6.690), rail #8-32 x 3/8 truss, end cap mounting plate (1.125 x 2.438) with #10-24 x 3/4 round head screws (3 on 8900), #8-32 x 5/16 oval head cover and end cap screws, SVR case and guide screws, CVR top chassis, inner chassis and bottom plate screws, mortise case and front screws. The skill's head-only screw discs were replaced by whole screws (new shared library blender/fasteners.py).
- Manifest parts_check lists manual items, fastener count and what is still missing.
- NOT done / gaps: strike packs (649, 657, 646, 624/655, 650, 652, 908/815) are listed as missing; inner part sizes are proportioned from the manual drawings (ESTIMATE); narrow chassis hole spacing ESTIMATE; PE80 devices and P700 trim still need the PE80 parts manual pass.

## v0.29.0 (12/14): Assembly tab uses Blender models only (person 12/13 10:55 PM)
- Every hardware product in the Assembly tab comes from its Blender model: hinge (TA2714 4-1/2 x 4-1/2), 8200 lock bodies + L lever/LN rose, 10XG05 lockset, 8800 exit device + P700 trim, closer (351 CPS or 281 CPS, new selector), K1050 kick plate, 171A threshold (now cut to any opening width instead of only 36").
- Anything without a Blender model is a PLACEHOLDER: translucent material, a floating label, a warning in the side panel and the notes. Today: door, frame (no door/frame skill yet), the 80 Series strike (strike packs not modeled), locks 8265 / 10U15 / 10U65, and hinge sizes other than 4-1/2 x 4-1/2.
- 8810 exit only: no outside trim placed.
- Real finding: 281 CPS on a 7'-0" frame bottoms at 77-11/16" AFF (fails ADA 78"); 351 CPS passes.
- Goals check: on track (true-to-source parts only, nothing generic posing as real). Gap: door + frame need their own skill (new kind, needs the person's approval).

## v0.30.0 (12/14): phase 3, fasteners on the remaining models (person's rule 5)
- Hinge TA2714 4-1/2 x 4-1/2: 8 FH #12-24 x 1/2 screws seated in the template countersinks, carried by their leaf (screw size = standard furnished for metal doors/frames, ESTIMATE until the McKinney sheet is read).
- LN rose (lever_trim): 2 #8-32 x 5/8 screws (01-1495) holding the adapter and plate assembly, per SARGENT 7800/8200 installation instructions; spacing 1-1/4 ESTIMATE (hidden under the rose).
- K1050 kick plate: countersunk holes + #6 x 5/8 oval head sheet metal screws (Rockwood K1050 cut sheet); hole layout ESTIMATE.
- 171A threshold: #10 flat head screws on 12" centres (Pemko full line catalog, General Information); length 1-1/2 ESTIMATE.
- Lock bodies (8200, 10X, ML2000), closers (phase 1) and 80 Series devices (phase 2) already carry their manual screws.
- Validators: a part's own size no longer includes the parts it carries; kick plate screw heads are door surface for ADA 404.2.3; threshold height measured above the floor.
- prove_definitions builds the scripts without the shared-library fasteners (definitions describe the product body). Gap: a dimension edit built from a definition has no fasteners.
- Open: P700 exit trim mounting (needs PE80 manual AADSS1234154).

## v0.31.0 (12/14): Dropbox hinge check (batches 1-3) and x-ray views
- Dropbox models brought in (each rebuilt from the person's own scripts and matched to the Dropbox file within 0.0001" both ways): TA2314, TA2714 5x4.5, BB1279, MPB79/68/99 with NRP, T4A3786 4.5/5 (hinge_5k); 14 swing clear, half mortise, half surface and spring hinges (hinge_mck_types); TA2714 QC4/QC8/QC12 electrified (hinge_qc, catalog QC option). Still to bring in: Pemko FM continuous hinges, Corbin Russwin ML2000 levers.
- X-ray (person 12/13 11:20 PM): src/models/xray.ts names each family's enclosing parts (hinge leaves, rose, closer cover + body, lock case + cap + front, 10X body/cover/housings/roses, 80 Series rail, push pad, chassis cover, end cap). Covers go nearly clear, a body inside a cover half clear, everything else stays solid. Toolbar X-ray, the X key and a new X-ray button on the Animate panel share one state; works in the Library and the Assembly tab.
- Closers: the hidden body parts now move with the door: spindle and pinion turn with the main arm, piston slides toward the spring end, spring shortens. Pinion pitch radius 0.3" ASSUMPTION (Sargent publishes the cover, not the casting).
- scripts/xray-test.ts (in npm test): every seed model with something inside has see-through parts with solid parts inside them; closer piston, spring and spindle move and return.
- Not covered: P700 trim (no inner parts until the PE80 manual), DC8000 (no body under the cover yet), 80 Series lift levers do not move with the push bar yet.
- Goals check: on track. X-ray rules are by part name, so models built later in a family get x-ray without a rebuild.

## v0.32.0 (12/14): Dropbox model check, batches 4 and 5
- Pemko CFM83/85/95/107/119 HD1 geared continuous hinges (hinge_pemko_fm runs the person's hinge_pemko_fm_v01.py unchanged; matched to the Dropbox files within 0.0001"). Added: #12 x 3/4 FH screws in every countersink (size from the countersink, length ESTIMATE), the geared motion as solved poses (cap turns half the door angle), x-ray cap. Leaf meshes keep the script's zero-length countersink edges (checked watertight as built: obm_no_merge).
- Corbin Russwin ML2000 levers: Armstrong, Citation, Dirke, Essex, Lustra, Newport, Princeton, Regis with the A rose (lever_cr_ml2000 runs the person's v02 + v01 scripts unchanged; all 16 hand builds matched to the Dropbox v02 files within 0.0005"; lever reduced to 40,000 faces for the viewer as the person's own export does). Catalog: ML2000 numbers with AS/CS/DS/ES/LS/NS/PS/RS + A rose (e.g. ML2055 NSA 626) build the full lockset. Gap: rose mounting parts per the ML2000 installation instructions not modeled yet.
- Every Dropbox model folder item is now in the program except the v01 lever versions (superseded by v02).
- Queued next (pause first): 80 Series to the full chassis-page standard (person 12/14: chassis 68-4261 page; missing strike pack 649 and screw pack 68-2143 check).

## v0.33.0 (12/14): 80 Series chassis page standard (8800)
- Standard (person): the 8800 chassis page (manual A8231 p.48; p.52 in the person's copy) is what a finished device must carry. The 8800 parts check now shows the page's assembly table: 68-4261 (all functions, WS-) or 68-6075 (53-, WS-53-), LHRB/RHRB from the hand, sellable, the functions on the page and whether the ordered function is one of them.
- Items 1-20 in page order. 53- items 12-18 and latchbolt 68-7417 listed as "not in this part number" unless the number has 53- (then 68-7417 is the latchbolt and the switch kit rows show "not modeled": the manual gives no sizes).
- Not shown packs now modeled: 68-2143 screw pack = (4) #10-24 x 3/4 PH FL HD chassis screws (the 2012 instructions call this pack 68-3922); 649 strike pack from template 4004K (3.764 x 1.184 x 0.233 base, 0.744 projection, outer slots 3.000 c-c with (2) #10-24 x 3/4 OV HD + (2) star washers; fire 12- adds (2) inner RD HD on 1.565 c-c).
- Fixed labels: cover screws = item 20 screw pack 68-3905 (one pack); end cap screws = end cap mounting pack 68-3367 (were labelled 68-3905).
- Gaps: 53- switch kit geometry; strike engagement with the latch not checked (skill latch tip stops 3/16 short of the door edge); frame/stop geometry belongs to the Assembly; the other 80 chassis pages (8300/8500/8700/8400/8600/8900) still need the same table treatment.

## v0.34.0 (12/14): Corbin Russwin levers v03 (Design Lab outlines)
- Person: ASA, CSA, NSA, LSA looked wrong from the front. Finding: the program matched the person's Dropbox v02 files (0.0014" max), but v01 traced the blade edges from angled catalog photos, so Armstrong, Citation and Newport came out tapered and centred on the hub.
- Fix (person said Proceed): blender/families/cr_levers_v03.py re-traces the top and bottom edges from ASSA ABLOY Design Lab's front close-up (ML2053, A rose), scaled to the catalog lengths; the round hub end is centred on the blade. v01/v02 untouched. Models renamed _v03; catalog ASA/CSA/NSA use them. Overlay check vs Design Lab: within the trace.
- Lustra and Regis (tube levers) match Design Lab; no change.
- Still off vs Design Lab, NOT changed yet: Dirke (real: straight teardrop taper; ours hooks), Essex (real: round disc at the hub + straight blade with angled tip), Princeton (real: thick curved blade narrowing at the tip; ours gets taller toward the tip). Their darker shading needs a better trace.
- ESTIMATE: Design Lab is a visualization tool with a perspective camera; dark undersides may read about 0.04" high.

## v0.35.0 (12/14): 5 models removed for remodeling (person's decision)
- Removed from the program (copies in models/_rejected, not loaded): Sargent PE8800-F device and P700 WEx LNL trim (need the PE80 parts manual AADSS1234154), Corbin Russwin Dirke, Essex, Princeton levers (shapes do not match Design Lab).
- Catalog: PE8800 numbers, P700 trim and ML2000 DS/ES/PS trim now read "not modeled" with the reason; Opening Builder asset pack drops SAR-PE8800; the Assembly shows no outside exit trim and says why.
- Rule (person 12/14): products with no parts manual (flat goods, extrusions such as thresholds and weatherstripping, most hinges) are checked against cut sheet, template, catalog and installation instructions instead.

## v0.36.0 (12/14): the Inspector and the release gate (person: "Proceed with the inspector")

* Goal point 1 (accuracy) and 3 (a design that catches errors): status is now computed only in src/inspect/
  from evidence (parts list, document values, validators, estimate kinds). The old Verified test in
  src/research/recipes.ts is gone; isVerified() asks the Inspector.
* Point 2 (reject what falls short): hard failures make a model Rejected, hidden from Catalog, Assembly and
  the asset pack, and listed for the person's Rebuild/Remove decision.
* Release gate: CI runs the Inspector on the shipped models and the fresh rebuild; any Rejected model or a status
  set outside the Inspector blocks the installers. Git pre-commit runs the same gate.
* Honest result: 0 Verified, 54 Modeled, 0 Rejected. Nothing was Verified before either (no shipped model had a
  Generate result); now the reasons are listed per model (docs/INSPECTOR.md).
* Paused before checking the 40 models without a parts check (person's instruction).

## v0.37.0 (12/14): the 40 models checked against their documents (person: "proceed")

* Document parts lists for the 40 (catalog/template/instructions for hinges, FM, threshold, kick plate; parts
  manual or install instructions for the levers, LNL and DC8210), estimate kinds for every old estimate.
* Result 8 Verified / 24 Modeled / 22 Rejected. Rejected models are hidden and listed in models/QUARANTINE.json,
  waiting for the person's decision: rebuild or remove. Details in docs/INSPECTOR.md.

## v0.38.0 (12/14): 15 rejected models rebuilt, bearing names fixed

* Pemko FM HD1 x5: polymer bearings (catalog p.68; shape/spacing estimate) and #12-24 x 7/16 FH undercut
  thread-forming screws (installation instructions 81139 p.2).
* McKinney x10: NRP set screws (half mortise/half surface), 2 x 1/4-20 OH thru-bolts with grommet nuts on half
  surface door leaves (catalog p.27), T4A3789 jamb 1/2 x 1/4-20 FH, 1502 concealed bearings.
* Bearings named as furnished: TA/T4A oil-impregnated (catalog p.10), MacPro MPB "bearing" (p.45-46).
* Result 35 Verified / 12 Modeled / 7 Rejected (hidden: DC8210, 5 CR ML2000 levers, Sargent LNL).

## v0.39.0 (12/15): DC8210 parallel arm rebuilt from its installation instructions

* Sources: installation instructions 80-9380-8001-152 (MDI 1053878) and template T31052 (MDI 1058811).
* Added: closer body under the cover (cast iron, piston, spring, closing/latching/backcheck valves, spring power
  adjuster), QUIK-INSTALL bracket 754F18, 4 #12-14 x 1-1/2 FH bracket screws, 4 #12-24 x 5/8 FHMS closer screws,
  2 cover screws 6-32 x 1/4 PBHMS, 5/16 hex head arm screw and washer, 6 #12-14 x 1-1/2 FH soffit bracket screws.
* Placed by the template: door holes 10 x 1, A 4-7/8 and B 8-5/8 (110 deg column), soffit holes 2-3/4 / 1-1/2.
* Body casting, bracket outline and hole row depths are labeled estimates (no document gives them).
* Result 36 Verified / 12 Modeled / 6 Rejected (hidden: 5 CR ML2000 levers, Sargent LNL).

## v0.40.0 (12/15): Claude Code harness for the Mac (docs/HARNESS.md)

* Hooks: MDI first (6, `npm run mdi` checks DOCUMENT-NOTES + MDI before any web search), phase gate (8, `/phase-done`
  locks edits until "proceed"), rebuild after a family script edit (9, enforced in pre-commit), guards (no push to
  main, no merge, no model deletes, no skipping the gate).
* Inspector checks 3 and 4 added as warnings: 9 lock bodies carry trim parts (lever spindles, 8205 thumbturn).
* Result unchanged: 36 Verified / 12 Modeled / 6 Rejected.

## v0.41.0 (12/15): Sargent LNL and Corbin Russwin ML2000 levers complete to their parts lists

* Sargent LNL (from PR 8's branch): adapter and plate assembly, cap nut, washers, mounting posts, spindle springs,
  82-0368 spindle (MDI 1055246 items 5-10, A5759B MDI 1055239). Verified.
* CR ML2000 Armstrong, Citation, Lustra, Newport, Regis: read the MDI parts manual 45556-11/26 (MDI 1048101; the
  Inspector list had cited a non-MDI copy with other page numbers), sectional trim instructions FM475 (MDI 1060532)
  and template T30600-13 (MDI 1059160). Lever x rose set (p.55) split into an outside file (lever & spindle assembly,
  rose 487F08, outside adapter plate 466F41 with posts, nylon bushing 698F229, adjusting bolt 483F35-8) and a new
  inside file (inside lever, rose, inside adapter plate, 2 #8-32 FH undercut screws, bushing, dowel screw 483F30).
  ASSUMPTION 1-3/4" door. Undimensioned sizes labeled "no document gives it". Hex wrench: a tool, not modeled.
* Old versions (v03 / v01) moved to models/_rejected (person chose 12/15), not deleted.
* Result 47 Verified / 12 Modeled / 0 Rejected.
## 8205 mechanism fix, phase 1 of 3 (12/15): plan and mortise lock notes
| Goal | Check | Result |
|---|---|---|
| Parts work together, not only present (person's x-ray test 12/15) | 8205 x-ray report (project files reports/8205-xray-check) | FAILED on v01; plan written. Nothing in models or scripts changed yet |
| Lessons apply to every mortise lock, any maker (person 12/15) | docs/MORTISE-LOCKS.md | roles, drive chains, function truth tables, geometry rules, mechanism check drafted |

## 8205 mechanism fix, phase 2 of 3 (12/15): the parts drive each other
| Goal | Check | Result |
|---|---|---|
| Parts work together (x-ray test) | 8205 script v03 + families/mortise_mech.py: 10 scenarios (levers, locked lever, thumbturn, key lock / unlock + retract, door / guard bolt), no part more than 0.01" into another | PASS on Sargent_8200-8205_LockBody_RH_v02; the check was proven to catch a lever forced through the locking piece and a guard lever left up |
| Hubs, lever direction, locking, guard bolt, springs (report items 1-9) | viewer runs the Blender rule (src/models/mortise.ts, scripts/mortise-test.ts) | hubs split, turn the retracting way; turn and key move the control hub and locking piece; locked outside lever moves only its 2.25 deg free play; key cam lifts the cylinder latch lever which pushes the latch; guard lever deadlocks with the door closed; springs stretch and compress |
| Design that prevents errors (charter 3) | Inspector check 12 | mortise bodies without a mechanism are not Verified; a failed scenario is Rejected |
| More documents (person 12/15) | Sargent patent US 5,678,870 (DOCUMENT-NOTES) | guard lever behavior taken from FIG. 6A-7; hub / plate / locking member layout confirmed (no dimensions) |
| Open | the other 7 functions still v01 (phase 3); ML2051 body has no mechanism yet (Modeled) | |

## v0.42.0 (12/15): 8205 mechanism fix, phase 3 of 3: all 8 Sargent 8200 functions work in x-ray
| Goal | Check | Result |
|---|---|---|
| Parts work together, every function (person's x-ray test) | mortise_mech check on 8204, 8205, 8206, 8213, 8231, 8236, 8237, 8238 v02 (each function's truth table, no part more than 0.01" into another) | PASS all 8; scripts/mortise-test.ts: 8 models ok |
| 8238 classroom security (two cylinders) | inside key retracts, outside key locks, idle cam stays clear | fixed: inside cylinder stops behind the outside cam, own cam layer, lever pad thickened, arm notched (estimates labeled) |
| Rejection with approval (charter 2) | the 8 v01 bodies | moved to models/_rejected (person chose 12/15), not deleted |
| Viewer x-ray recheck | dev viewer, 8238: rest, inside key, locked outside lever, inside lever | latch moves only when the truth table says (reports/8205-mechanism/8238_v02_xray_viewer.png) |
| Release gate | npm test, npm run inspect | pass; 48 Verified / 11 Modeled / 0 Rejected (8206/8213/8231/8236 keep 1 value not read yet from A4741 p.2) |

## v0.43.0 (12/15): 8206, 8213, 8231, 8236 Verified; 8238 back to Modeled
| Goal | Check | Result |
|---|---|---|
| Every value from a document (person approved 12/15) | install instructions A7772-8 (MDI 1055246) p.2, read in the built-in browser; 4 rows in DOCUMENT-NOTES | Trim One Side Kit is chosen by the trim (82-3208 roses / 82-3209 escutcheons / 82-4611), so it goes with the trim, not the body-only model: 8206, 8213, 8231, 8236 Verified |
| Accuracy (charter 1) | same page: #41 (1-1/8) cylinder standard for double cylinder functions | 8238's shortened inside cylinder disagrees: relabeled `not read yet`, 8238 now Modeled (fix noted in docs/MORTISE-LOCKS.md) |
| Release gate | npm test, npm run inspect | pass; 51 Verified / 8 Modeled / 0 Rejected |


## v0.44.0 (12/15): 8200 lock bodies v03, #41 cylinder to the Sargent catalog; 8238 Verified
| Goal | Check | Result |
|---|---|---|
| Accuracy (charter 1) | Sargent cylinder catalog 90106 (AADSS1004604) p.7: #41 = 1-1/8 under the head, body 1-5/32, head 1-11/32 x 1/8 | skill v04: v02's cylinder ran about 1-1/4 under the head; now to the catalog. The old validator read 7057's "1-1/8" as a diameter; it now checks the head 1-11/32 |
| 8238 two cylinders (A7772-8 p.2) | mechanism check, all 10 scenarios | both #41 cylinders fit; cams meet at the case middle; the cylinder latch lever's tab sits between them and its arm stays clear of the bore |
| Design that prevents errors (charter 3) | mortise_mech inside test | 5 skew rays, none at 45 deg (a 45 deg ray ran along cylinder edges and counted wrong) |
| Release gate | npm test, npm run inspect | pass; 52 Verified / 7 Modeled / 0 Rejected (v02 bodies moved to models/_rejected with the person's approval) |

## v0.49.0 (12/15): Sargent A, B, E, F, J, L, P, W levers; shape checks

| Goal / rule | Checked against | Result |
|---|---|---|
| Accuracy (charter 1): shape, not just sizes (person 12/15) | catalog 90115 (MDI 1004639) p.11 plan drawings, traced and fitted to the printed sizes | all 8 levers within 0.020-0.042" of the drawing outline (check 13); printed sizes and drawings disagree by up to 0.129" (A), recorded and shown on the overlays |
| Smooth surfaces (person 12/15 "uneven spots") | check 14, before/after renders | rebuilt from the plan outline (heightfield over the traced outline): no fold or crease; phase-2 B, E, P had 84-151° folds |
| L lever (person 12/15: "the outline doesn't line up") | check 13 | L v01 0.425" off the drawing and a 174° fold: moved to models/_rejected (person: "Yes, clean these up"); L v02 passes |
| Design that prevents errors (charter 3) | checks 13-15 re-run on every model | CR ML2000 levers and the 10X lockset levers have no drawing outline yet: Modeled until traced; guardrails in MODELING-RULES E |
| Release gate | npm test, npm run inspect | pass; 48 Verified / 18 Modeled / 0 Rejected (the person approved the 8 Sargent lever overlays 12/15 2:38 PM; check 15 passes) |

## v0.50.0 (12/15): QC gap fix, Inspector checks 13-16 on every kind

| Goal / rule | Checked against | Result |
|---|---|---|
| Accuracy (charter 1): shape, not just sizes, for every kind | checks 13 and 15 on all 66 models | no kind other than the Sargent levers has a drawing outline yet: all Modeled until traced and approved |
| Smooth surfaces (person 12/15) | check 14 on every part of every model | 58 models show folds or flats somewhere (springs, adapter plates, closer covers, screws, 8200 cases) |
| Moving parts stay together (person 12/15: closer arm screw floats) | check 16, every pose of every animation | closer arm screw fixed (351, 281 pass); after the phase-3 measurement fix (screws through walls and bolts in nut bores count as touching) all 66 models pass; a left-behind pivot screw still fails |
| Release gate | npm test, npm run inspect | pass; 0 Verified / 66 Modeled / 0 Rejected |
## v0.51.0 (12/16): render gate steps 1 and 2, guards in every session + no-regression gate

| Goal / rule | Checked against | Result |
|---|---|---|
| Design that prevents errors (charter 3): guards actually run | cloud thread 12/16: `.claude/state` never created, `--no-verify` not blocked | cause: cloud threads start above the repo, so `.claude/settings.json` never loads. `npm install` now installs the hooks for cloud sessions (`install-user-hooks.mjs`) and sets `core.hooksPath`; the project's cloud environment runs it before each thread (person added it 12/16). Commits and `/phase-done` say `hooks OFF` when they are off |
| Rules cover every tool that reaches the models | Mac folder tools, Dropbox tools | matcher + guards: no deletes, no writes to `_scripts`, moves only into `_rejected` after the person's OK; `scripts/harness-test.mjs` 21 cases pass |
| A lost Verified never passes quietly (plan gap 3; person's choice: fail, plan default ASSUMPTION) | `models/STATUS-BASELINE.json`, 68 models | CI fails on a status drop, a newly failing check, a lost approval (check 15), a missing or unlisted model, or an unrecorded gain; `scripts/baseline-test.ts` 11 cases; a PR that lowers the baseline lists each drop as a warning |
| Testing phase: Mac build only (person 12/16) | `.github/workflows/build.yml` | Windows installer and web build removed |
| Faster CI, no gate weakened (person 12/16 "Yes") | `.github/workflows/build.yml` | a newer push cancels the run it replaces (not tags); npm + pip (bpy) cached; the model rebuild is reused when `blender/` and the bpy version are unchanged (the Inspector still runs on it); docs-only changes (docs/, renders/, *.md) skip the Blender steps and the Mac installer but still run npm test and the release gate; the duplicate Inspector run on the shipped models (already in npm test) removed |
| Release gate | npm test, npm run inspect | pass; 0 Verified / 68 Modeled / 0 Rejected, every model matches the baseline |

## PE8800-F + P700 remodel, phase 1 (12/15): PE80 documents read and recorded
| Goal | Check | Result |
|---|---|---|
| MDI first (rule) | MDI file not reachable from the cloud container (Dropbox download host blocked); ids found by web search, PDFs from storage.googleapis.com | PE80 parts manual AADSS1234154, PE80 catalog AADSS1234160, PE8800 install A8301-1 AADSS1234574, P700 install A8312-1 AADSS1234558; confirm in the MDI on the Mac |
| Parts manual (rule) | PE80 manual p.48 chassis 68-4263 (20 items + 68-2143 + 649), p.116 rail PE80W F (18 items), p.127 P704 WE trim (9 items + thru bolts, backplate, connecting screws) | 12 rows added to DOCUMENT-NOTES; no model built yet |

## PE8800-F + P700 remodel, phase 2 (12/15): PE8804 F device rebuilt as v02
| Goal | Check | Result |
|---|---|---|
| Parts manual (rule) | PE80 manual p.48 chassis 68-4263 items 1-20 + 68-2143 + 649; p.116 rail PE80W F items 1-18; quantities from the manual tables (MANUAL_QTY), a missing item shows MISSING | all in model or "not in this part number (53- only)"; trim thru-bolts and cylinder screws listed as "in the P704 WE trim file" |
| Every fastener | screw chart A8301-1 p.2: 4 #10-24 x 3/4 FH chassis (MEDT44_4 holes), 2 #10-24 x 3/4 RH end cap plate, 6 #8-32 x 5/16 OH (4 cover + 2 end cap), 649: 2 OH outer + 2 RH inner + washers | in model |
| Design that prevents errors (charter 3) | independent review found a strike screw at the origin (stale matrix before bake) | fixed: view layer updated before bake |
| Release gate | npx tsx scripts/inspect-models.ts | PE8800-F v02 Verified; 53 Verified / 7 Modeled / 0 Rejected |

## PE8800-F + P700 remodel, phase 3 (12/15): P704 WE trim with the L lever rebuilt as v02

- New `Sargent_P704WE-L_Trim_RHR_v02` (part number P704 WEL 32D, trim for PE8804 F WEL): builder `blender/families/exit_p700_parts.py`.
- Every PE80 manual p.127 item is a tagged part: case PE-0630, bushing insert, cap nut, 3 #4-40 x 3/16 FH (2 on the retainer plate, 1 on the hub plate, per A8312-1 p.3-4), lower hub plate, spindle, retainer plate, L lever (rigid for 04), rim cylinder 11-34 (head 1-11/32 x 1/8, body 1-1/16, tailpiece, per catalog 90106 p.7), backplate, 2 connecting screws, 2 thru-bolts 1/4-20 x 2-3/8 on the MEDT20_4 holes.
- Inspector: Verified [parts manual]. Catalog: `P704 WE{lever}` with lever L maps to this model; other levers not modeled yet.
- Goals: 1 accuracy (values cite manual / template / catalog pages), 3 parts check, 4 every part and fastener. Estimates labeled `no document gives it:`.

## v0.48.0 (12/15): PE8800-F + P700 remodel, phase 4: ship (local); 54 Verified / 7 Modeled / 0 Rejected

- Assembly: new exit choice "PE8804 Night latch (P704 WE L trim)" puts the PE8800-F v02 device on the inside face and the P704 WE trim on the outside face (thru-bolts land on the MEDT44_4 rows, 39-5/8 latch CL from catalog p.15). The PE device carries its own 649 strike, so the placeholder rim strike is not drawn. The 80 Series choices are unchanged (their ETL outside trim is still not modeled).
- `scripts/check-models.ts` builds the PE8804 exterior and checks the trim is there; the seed model set loads both new models.
- Version 0.48.0 (0.45.0-0.47.0 are taken by other open branches: QC hinges / Modeled fixes in PR 12, ML2051 local).
- Goals: 2 assemble per install instructions (trim through the chassis, A8301-1 p.12 step 20a), 5 trust (only Verified Blender models in the opening).
## 12/15: McKinney QC4/QC8/QC12 template read (phase 1 of 2, no model change)
| Goal | Check | Result |
|---|---|---|
| MDI first, record what you read (12/15) | MDI lists three TA2714 4-1/2 QC templates: 55438 QC 2-12 wires (1253376), 55450 QC x MM 2-8 (1253377), 55462 QC x MM 10-12 (1253378); all read, 4 rows in DOCUMENT-NOTES | 55450 is the magnetic monitoring version; plain QC4/8/12 use 55438, which also covers QC12 (the old "12-wire template not in MDI" note was wrong). Inspector source lists now cite 55438 + install instructions 51536 (1010839) + catalog p.69 |
| Accuracy (charter 1) | 55438: eyelet center E 1.125 from the end, F .688 from the leaf's outer edge (= 1.562 from the pin) | v01 puts it 1.15 / 1.25 from the pin: about 5/16" off. Eyelet diameter: no document gives it (template, instructions and catalog checked). Rebuild as v02 is phase 2 |
| Release gate | npm run inspect | unchanged: 52 Verified / 7 Modeled / 0 Rejected |

## v0.45.0 (12/15): McKinney QC4/QC8/QC12 v02, eyelet to template 55438; 3 Verified (phase 2 of 2)
| Goal | Check | Result |
|---|---|---|
| Accuracy (charter 1) | template 55438 (MDI 1253376): eyelet E 1.125 from the end, F .688 from the leaf edge | hinge_qc.py replaces the eyelet line of the person's script (left unchanged) with the template values; measured in the .blend: 1.562 from the pin, 1.125 from the end |
| Design that prevents errors (charter 3) | two new published checks per QC model (eyelet E; eyelet to eyelet = 2 x (W/2 - F)); hinge_qc.py asserts the script's eyelet line is still the one it replaces | PASS 1.1250 / 3.1240 on all three |
| Labels | eyelet size, lead routing, connector sizes: `no document gives it:` (template, instructions 51536, catalog p.69 checked) | QC4, QC8, QC12 Verified |
| Found | barrel D: 55319 says .603, the QC templates say .585 for the same TA2714 | recorded in DOCUMENT-NOTES; models keep .603; open for the person |
| Release gate | npm test, npm run inspect | pass; 55 Verified / 4 Modeled / 0 Rejected (v01 QC hinges moved to models/_rejected with the person's approval) |

## 12/15: last 4 Modeled models, phase 1 (person: "do that before merging")
| Model | Check | Result |
|---|---|---|
| Rockwood K1050 | catalog MDI 1014778 p.75: all edges beveled; no size, no hole layout (Fastener Prep MDI 1183595 checked) | plate.py + definition v2 bevel all four room-face edges (1/8" to a .015" edge, `no document gives it`); the Inspector's bevel rule now reads the manifest (`features`), so a square-edged plate is still caught. K1050 v02 Verified; v01 stays until the person approves moving it to _rejected |
| Sargent 8800-F | catalog MDI 1004788 p.10 / p.73: touchbar 3" neutral, 2-1/8" depressed | model: pad 2-7/8" out, stroke 1/2". Rebuild as v02 is next (phase 2) |
| Hager BB1279 | MDI has no Hager template | blocked: hagerco.com not reachable from the cloud session |
| CR ML2051 | 14 values default, mechanism not checked | phase 3: template T30600-13 (MDI 1059160) values + mechanism, like the 8200 bodies |
| Hager BB1279 (12/15, person saved T311 to Dropbox) | Hager template T311 Rev. '96: hole layout, E 39/64, F 1-7/8 | same as the model; estimate relabeled `note` (checked). BB1279 Verified; 57 Verified / 2 Modeled / 0 Rejected |
| Sargent 8800-F (phase 2) | catalog MDI 1004788 p.10 / p.73 | exit_80.py: push stroke 7/8" (3 -> 2-1/8), new published check: touchbar 3" neutral PASS 3.000; pad-end shape relabeled `no document gives it`. v02 Verified; v01 moved to models/_rejected (person approved) |
| CR ML2051 (phase 3, part 1) | template T30600-13 (MDI 1059160) + catalog MDI 1006326 p.3 | all 14 required values now cite the document (all equal the old defaults, so the geometry is unchanged and the name stays v01). Still Modeled: no mechanism (check 12) and the cylinder size (cylinder template not read) |
| CR ML2051 (phase 3, part 2: mechanism, v02) | parts manual MDI 1048101 p.26 (ML2051 table) + p.27 (exploded view); catalog MDI 1006326 p.6 (function F04) | parts list updated to the current manual (stop 853F497, latchbolt 864F107, toggle 851F617, toggle spring 857F478 now its own item). Hollow case; hub lever, latch tail, deadlocking lever, auxiliary latch, toggle + toggle-action stop, cylinder cam and cylinder latch lever drive each other through mortise_mech (roles map CR names to the shared truth table). All 8 scenarios pass the x-ray check. Person 12/15: mortise internals are NOT exact, drawn like the 8200 for now, to be redone from the person's photos (docs/MORTISE-LOCKS.md). Still Modeled: cylinder size `not read yet` (cylinder template). lock_ml2000 definition retired (stale) |

## 12/15: CLAUDE.md section on how this program feeds the Opening Builder (docs only)
| Goal | Check | Result |
|---|---|---|
| Future sessions know the Opening Builder link | read src/export/obpack.ts, scripts/export-ob-pack.ts, scripts/patch-opening-builder-pack-slots.cjs, src/main.ts, reference/opening-builder/ | CLAUDE.md section added; OPENING-BUILDER-HARDWARE.md fixed (v73 copy listed; PE88xx rule was removed in v0.35.0) |
| Asset pack export for every modeled product | RULES in obpack.ts | OPEN: 4 of 68 models exported (TA2714 4.5x4.5, K1050 v02, 171A, 8800-F v02); list of what is not exported is in CLAUDE.md |

## 12/21: Opening Builder v74, import a hardware pack from the File menu
| Goal | Check | Result |
|---|---|---|
| Import a pack from Opening Builder Models without finding the Hardware tab's own menu | v74 in Chromium: File > Import hardware pack…, 4-line test pack from `export-ob-pack.ts` | opens the Hardware tab; 4 products, 0 lines without a model, no page errors. Not tested with a real project file |

## 12/21: Opening Builder v75, models load by themselves
| Goal | Check | Result |
|---|---|---|
| The Opening Builder imports the models automatically | v75 in Chromium: open a 4-line test project, Hardware tab, opening 101, download blocked | all 4 lines show the model with no export or import, no page errors |
| Newer models arrive without a new HTML | same, with the download faked to a newer library | the downloaded library is used. The real download works only after this is merged to main |
| Every modeled product | RULES | OPEN: still 4 products |

## 12/21: Opening Builder v76, hinges in the model library
| Goal | Check | Result |
|---|---|---|
| Hinges draw from our models | obpack-test mapping; v76 in Chromium (test project, download blocked) and `wtHwBuild` measurements | 13 full mortise butt + 5 continuous models load; TA2714 sits within the built-in hinge's depth; CFM83 is 83 long, 1.00 wide |
| Threshold fits its line | `wtHwBuild` measurement | 5 wide centred on the door (v75 drew it 10 wide) |
| Every hinge model | RULES | OPEN: 13 half mortise / half surface / swing clear hinges not placed by the tab. Real World view not checked |

## 12/21: Opening Builder v77, closers in the model library
| Goal | Check | Result |
|---|---|---|
| Closers draw from our models | obpack-test mapping; v77 in Chromium (test project, download blocked) | 351 CPS, 281 CPS, DC8210 draw from the models, no page errors; a 351 P9 keeps the tab's drawing |
| Arm stays joined while the door swings | `wtHwBuild` swing steps | arm to forearm gap 0.25 in or less at every step checked; 351 stops at 90, 281 at 93, DC8210 follows to 180 |
| Every closer model | RULES | DONE: all 3. Real World view not checked by eye; pull side and other arms not modeled |
