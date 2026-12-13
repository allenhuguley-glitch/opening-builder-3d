# Goals check

Reviewed at the end of every step, before the pause. Each line: the person's requirement, where it
stands, and what is still open. Status: DONE, PARTIAL, OPEN.

## Program (12/12 goal, 12/13 restatement)
| # | Requirement | Status | Where / what is open |
|---|---|---|---|
| G1 | Mac + Windows desktop program (not a website) | DONE | Tauri 2; CI builds .dmg and .msi/.exe |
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
| S10 | New design: Claude builds the family once, the program checks and reuses it (person's choice 12/13, 2:01 PM) | DONE v0.22.0 (program side) | src/check/newfamily.ts: Generate sends the MDI documents + their text + the same-kind example family to Claude Code (may run Blender to test) or the Claude API; the program refuses a definition without sources, documented checks or valid operations, builds it, checks every documented dimension and the parts manual list, and saves it only on Approve. Not yet run against live Claude. Best 45H waits for dhwsupport.dormakaba.com / bestaccess.com in a new cloud environment. Offline drawing-to-geometry step dropped by the person |
| R1 | Locksets include their trim unless ordered body only, any maker (person 12/13 2:11 PM); separate files placed together | DONE v0.23.0 for Sargent 8200 (L lever) and the ML2000 body; OPEN: Sargent A, B, E, F, J, P, W levers not modeled; Corbin Russwin ML2000 levers exist in Dropbox (8 designs, v02) but are not in the program yet; 10X set is still one file | catalog `lockset()` + library loadSet: body file + trim file on the body's mounts, only on the sides the function has trim (parts manual), inside = mirror through the door |
| R2 | Build only what the catalog number names, decoded with the maker's How To Order page (person 12/13 2:15 PM) | DONE v0.24.0 for Sargent 8200 and Corbin Russwin ML2000; OPEN: other series still on seed tables (10X, CL3300, exit devices, the other makers) | Codes read from the catalogs in the built-in browser: Sargent 90115 p.51 (functions p.18-27, roses/escutcheons and levers p.7-13, Gramercy p.52), ML2000 45300 p.77-80 (trim designs p.22-58). `decode()` reads any typed number with every listed code plus the codes kept as `more` (not listed one by one); `valid()` holds the page's rules (lever only with a rose, WT/LS/FE standard levers, Vineyard G/L, lock-only trim keys). Body only: Sargent = no rose/escutcheon code ("8205 26D"); ML2000 = trim key ("ML2055 LL 626"). scripts/howtoorder-test.ts |
| S9 | Generate drafts a new family when none exists; MDI first (person 12/13 1:28 PM) | DONE v0.21.0 | src/research/draftfamily.ts; MDI records in docindex.ts parseMdi. Draft keeps the starting family's shapes; its part numbers are removed until the new maker's parts manual is read |

## Process rules
- Pause after every step; the person decides whether to proceed (12/13).
- Review this file at the end of each step and update it in the same commit.
