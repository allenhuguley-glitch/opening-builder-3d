# Modeling rules

The one home for the person's modeling rules, with the date each was set (how to work is in CLAUDE.md, the checks
that enforce these rules in docs/INSPECTOR.md). The person's doc "Opening Builder 3D: goal and rules"
(https://claude.ai/artifact/S2UuMkaedkffEyz2F82CJK) is the reviewed source; this file mirrors it for Claude Code.

## Goal

The original goal (12/12) stays in force. Later decisions are dated so nothing drifts.

1. **Desktop program**: originally Mac and Windows installers plus an offline web build. Testing phase (12/16): Mac only; the Windows and web builds are paused, and the Mac installer is built only when the person asks.
2. **Real products from manufacturer data**: catalogs, templates, parts manuals, installation instructions. Only named makers' real products (12/13).
3. **No AI needed to use it.** Internet is allowed and required for documents (12/13). New product designs are built by Claude (Generate > Build with Claude, Claude Code or API key), validated by the program, approved by the person, then build offline (12/13 2 PM; supersedes "without Claude").
4. **Viewer for anyone**: turn, explode, x-ray, animate; every part movable and dissectible like the parts manual shows it.
5. **Assembly**: door + frame + hardware per installation instructions, dropped into building models.
6. **Code compliance**: ADA/IBC/NFPA heights, clear widths and the like.
7. **Manufacturer document database**; MDI first (12/13).
8. **Independent validators**: scale, mesh, parts and code checks separate from the build.
9. **Extensible**: new makers, series, families without rewriting the program. The program lists all part numbers; a model is built only when asked.
10. **Blender is the 3D engine** until the person says otherwise (12/13); Blender models only in the program (12/14).
11. **Open data with protection**: users edit dimensions and parts tables; Verified edits save as `-ALTn`, others as a new version; changes sync through Dropbox.
12. **Opening Builder link**: the Opening Builder Hardware tab uses this program's models (12/13), via per-project asset packs.
13. **Never settle on quality** until proven accurate to the manufacturer, or to a labeled estimate where no document gives a value.

### Charter (person 12/14; adds to the goal, never replaces it)

1. **Accuracy**: every model is built to the utmost accuracy the manufacturer documents allow, and checked against them.
2. **Rejection**: a model that fails point 1 is rejected and removed (removal only with the person's approval).
3. **Design that prevents errors**: code and structure catch a missing or mis-modeled part automatically.
4. **Buildable**: each model carries the weight of a finished product: every part, hidden part and fastener.
5. **Trust**: true to real products, so beginners and experts can trust it like disassembling the product in the field.

Rollback decision (12/13 8:35 PM): skill scripts + parts manuals are the only source of truth; no automatic
drafting or generic estimates; new products only by Claude with the matching skill + the person's approval.

## A. Sources

0. **MDI first** (12/13): look in the Master Document Index before any other source; search the web only when it has nothing, and record which.
1. Manufacturer documents are the only source of truth. Order: parts manual, installation instructions, template, catalog/cut sheet. Installation instructions beat the catalog when they differ (e.g. Pemko FM screws). Photos and videos confirm shape only; they never set a dimension.
2. The parts manual is the source for every part, visible and hidden, including every fastener (12/12). Products with no parts manual use the cut sheet, template, catalog and installation instructions instead (12/14): flat goods (kick plates), extrusions (thresholds, weatherstripping), butt and continuous hinges (no McKinney, Hager or Pemko hinge parts manual exists; Corbin Russwin ML2000 does have one).
3. Every dimension cites its document and page, and MDI id where there is one (or "not in MDI").
4. Estimates are listed on the model (shown orange), in two kinds (12/14 4:16 PM):
   - `no document gives it:` e.g. internal parts the manual draws but never dimensions: model the manual's shape, scaled so the parts work together when animated. Allowed on Verified.
   - `not read yet:` the document exists but hasn't been read. Blocks Verified.

## B. Completeness

5. Every item on the parts manual page is in the model, or listed "not modeled" with an allowed reason: not in this part number, optional, alternate of a modeled item, not a solid part (grease), inside a modeled sub-assembly, ships separately / separate file, needs a manual not yet in the MDI.
6. The 80 Series chassis page (manual A8231, our copy p.48 = the person's p.52) is the standard for "complete": assembly 68-4261 / 68-6075 (LHRB/RHRB), items 1-20, plus not-shown 68-2143 screw pack and 649 strike pack. The parts list carries assembly and item numbers (12/14 11:29 AM).
7. All fasteners on all models, right count, size and head (12/13 10:36 PM).
8. Real internals: closer body under the cover, mounting brackets; exit devices show every part, visible and hidden.
9. Finish and position: closer arms and brackets take the ordered finish; parallel arms start in the door-closed position per the maker's data (Corbin Russwin DC8000 is the reference); levers animate down; closer showcase uses a generic door + frame only in the viewer.

## C. Part numbers

10. Build only what the number names, decoded with the maker's How To Order page (12/13 2:15 PM). E.g. Sargent 8200 = `{function} {trim}{lever} {finish}` ("8205 LNA 3" = 8205 body + LN rose + A lever + finish 3); ML2000 trim = design letter + S/W/Z + rose letter; body only = Sargent with no rose code, ML2000 with a trim key (LL, KK...).
11. Locksets include trim unless the number is body only, for every maker and series (12/13 2:11 PM). Body and trim are separate files combined when the number calls for both.
12. Option-only parts (53-, WS-, 12-) appear only when the number names the option.

## D. Status

13. Blender models only. Non-Blender stand-ins are translucent labeled placeholders.
14. Verified only when the parts check passes, every required dimension comes from a document, no `not read yet:` estimate remains, all validators pass and (for shapes with a drawing check) the shape matches the drawing, the surface is smooth and the person approved the overlay render (E below). Computed by the Inspector, never set by hand.
15. Verified models are locked; edits save as `-ALTn`.
16. Failing models are Rejected and hidden (`models/QUARANTINE.json`). Removing a model needs the person's approval; Dropbox copies move to `_rejected`, never deleted (12/14).

## E. Shape and surface (lever lessons, person 12/15)

17. **Matching the printed sizes is not enough.** The shape must match the document's drawing, scaled to the printed
    sizes, and the visible surfaces must be smooth. (The Sargent L lever was Verified on its length, projection and
    rose while its outline missed the catalog p.11 drawing; the first A-W levers had folds and creases at their bends.)
18. **When the drawing and the printed numbers disagree, the numbers win**, and the disagreement is recorded (how far
    the numbers moved the drawing) and shown on the overlay render, never hidden.
19. Plan-shaped parts (lever handles) are built from the traced drawing outline itself (the outline is exact by
    construction), not from a swept bar: a bar swept round a tight bend folds on its inside and rounds the outside
    corner more than the drawing does.
20. A traced drawing is traced sub-pixel (blurred mask, 0.5 level) and lightly smoothed: a raw pixel contour steps
    along shallow edges and shows as ripples on the model.

- **Internal parts need not be smooth** (person 12/16): springs, screws and other fasteners, and flat plates hidden
  inside a product, are not judged for smooth surfaces. Check 14 still judges every part until that change is made in
  the Inspector (its own PR; see docs/INSPECTOR.md).
- QC gap fix (12/15): checks 13-15 apply to EVERY kind (closers, exits, hinges, locks, plates, thresholds), not
  just levers; and check 16: every fastener stays on its part through every animation pose (person: the closer arm
  screw floated). A part carried by another part rides with it; never pose it a second time.

### Inspector guardrails (person 12/15)

1. **Outline vs drawing** (check 13): every lever handle's plan outline is compared with its document drawing. No
   drawing outline recorded = not compared = not Verified.
2. **Smoothness** (check 14): no crease or fold on a handle's surface.
3. **No Verified without the person's approval of the overlay render** (check 15): the model drawn over its document
   drawing, approved by the person in their own words (`src/data/overlay-approvals.json`, with their message id).
4. **Every new check is re-run on all existing Verified models**; a model that fails drops to Modeled.
5. **Inspectors and reviewers never loosen a check, a tolerance or a label to make a model pass.** They report the
   failure instead (fix the model, or ask the person). That includes widening a tolerance, shrinking a reference,
   dropping a node from a check list, relabeling a `not read yet:` estimate, or adding an approval the person did
   not give.

## How the work is done

- MDI first; decode, then gather; parts check on every model.
- Record what you read (12/15): when a value is read from a document, record the document's MDI id, page and value in the model's source list and in `docs/DOCUMENT-NOTES.md`. Before opening a document, check those notes first, and reopen the document only if the value isn't recorded.
- Work straight through; no pause after a phase and no "proceed" prompt (person 12/16, replaces the 12/13 and 12/14 pause rule).
- Make assumptions, label them, ask only when blocked (12/11).
- When the person points at a page or table ("don't forget the parts in the table"), model every row of it.

## Reading documents

- **MDI**: `~/Library/CloudStorage/Dropbox/Claude Master/Master Document Index.html`, about 10,000 records `{"i","k","t","b","url"?}` in page-script arrays; records without `url` get links from the page's `linkFor` (brand rules, e.g. Best/Precision -> dhwsupport.dormakaba.com/hc/article_attachments/<i>). `parseMdi` in `src/research/docindex.ts` reads it.
- **Sargent / Corbin Russwin PDFs** (ids `AADSS<n>`): open `https://www.sargentlock.com/en/view-pdf?id=AADSS<n>` (or corbinrusswin.com) in a browser, then fetch `https://assets.assaabloy.us/dam/AADSS<n>` from that page and read it with `window.pdfjsLib`. These hosts often refuse plain curl. Image-only templates must be viewed, not text-read.
- **Key document ids**: 80 Series parts manual A8231; 80 install instructions 8800 = 1055349 (screw chart p.2), 8800 template 1055914; 8200 parts manual A4741 = AADSS1014667; 8200 catalog AADSS1004639 (How To Order p.51); 10X manual A8287 = AADSS1182311, template A8294 = AADSS1181919; ML2000 catalog AADSS1006326 (How To Order p.77-80); Sargent closer parts manual 90902 = AADSS1061306; PE80 manual AADSS1234154 (not read yet); DC8210 instructions MDI 1053878, template T31052 MDI 1058811; Pemko FM install instructions 81139.
- **Securitron** templates are inside their installation instructions.
- **Videos** (motion and internals only, never dimensions): YouTube works in a browser, not from the cloud. Notes on 51 Sargent videos: project files `opening-builder-3d/youtube-learning/sargent-youtube-notes.md`. Closer motion: free to 70 deg, back check after 70, sweep to about 10, latch last 10, about 7 s from 90.
- **Corbin Russwin lever shapes**: ASSA ABLOY Design Lab (designlab.frontend-assaabloy.com) "Back Closeup" view is the shape reference.
