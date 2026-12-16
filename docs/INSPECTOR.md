# The Inspector and the release gate

Boxes 4 and 8 of "Opening Builder 3D: goal and rules" (https://claude.ai/artifact/S2UuMkaedkffEyz2F82CJK),
checks numbered as in the hooks draft (https://claude.ai/artifact/FDgDbAeFquNy89vuq5DRVx).

## Inspector (`src/inspect/inspector.ts`)

The only code that decides a model's status. `inspect({ name, manifest, validators, values })` returns
Verified, Modeled or Rejected, the reasons and every finding. Nothing a builder writes can set the status:
a manifest with a `status` or `verified` key is Rejected, and the stored Generate result is never trusted
(`isVerified()` asks the Inspector again every time).

| Check | What it looks at | Result when it fails |
|---|---|---|
| 1 Full parts list | `parts_check` (parts manual) or `doc_check` (catalog/template/instructions, for hinges, flat goods, extrusions) | MISSING row, untagged part, "not modeled" without an allowed reason, "in model" with no part: **Rejected**. No list yet: **Modeled** |
| 2 Fasteners by count | in-model screw/bolt/nut/washer/pin/rivet rows (packs and assemblies count as one) | fewer parts than the quantity: **Rejected** |
| 3 Only what the number names (`src/inspect/partnumber.ts`) | a body-only number (`(lock body)`, ML2000 `LL`) carries no trim parts; option parts (53-, WS-, 12-, 16-, 59-) only when named | WARN only (status unchanged) |
| 4 Locksets include trim unless body only | a lockset number that names trim has a lever (or knob) and a rose (or escutcheon) | WARN only |
| 5 Verified gate (D14) | parts check passed, required values from documents, validators, not an edited copy (D15) | **Modeled** with the reason |
| 7 MDI id on cited documents | `source` names an MDI id or "not in MDI" | WARN only |
| 10 Estimate kinds | each estimate starts "no document gives it:" or "not read yet:" | unlabeled counts as "not read yet": **Modeled** |
| 12 Parts work together | mortise lock bodies (lock_8200, lock_ml2000) carry `mech` from blender/families/mortise_mech.py: every truth-table scenario of the function passes and no part passes more than 0.01" into another; the viewer rule (src/models/mortise.ts) gives the Blender rule's numbers | no mechanism: **Modeled**; a failed scenario or a rule mismatch: **Rejected** |
| 13 Outline vs drawing | every model. Lever handles (`HANDLE_NODES` in `src/validate/shape.ts`): the handle's exported triangles seen from above against the drawing outline in `src/data/*-outlines.json` (traced by `scripts/trace-*.py`, scaled to the printed sizes; numbers win over the drawing and the move is reported). Gap ≤ 0.06" beyond v = 0.6". Every other kind: a traced drawing outline must be recorded | gap too big, or no outline recorded: **Modeled** |
| 14 Surface evenness | lever handles: no two neighbouring faces turn more than 60° beyond v = 0.35". Every part of every model (`smoothChecks`): on edges exported smooth (shared normals) no fold over 60° and no flat standing off the curve more than 0.005" (facet width across the edge x tan(turn/4)) | **Modeled** with the parts and counts |
| 15 Overlay approved by the person | every model: an entry in `src/data/overlay-approvals.json` naming the person's message and the approved build's `glb_sha256` | **Modeled** until the person approves this build |
| 16 Fasteners stay on their parts | every model with a screw, bolt, nut, washer, pin, rivet or stud (latch bolts and deadbolts are working parts, not fasteners): within 0.015" of a part at rest, and through every pose the viewer plays (each animation at 1/4, 1/2, 3/4, full, then all at once, posed by `poseAll`) it never comes off every part it touched, nor off the part that carries it (its parent) by more than 0.01". A working part moving away from a fastener that stays on another part is shown as WARN (`src/validate/attach.ts`) | **Modeled** |
| 11 Quarantine | any hard failure | Rejected: hidden from Library list (shown under Rejected), Catalog badge, Assembly and asset pack |

Allowed "not modeled" reasons: not in this part number, optional, alternate of a modeled item, not a solid part,
inside a modeled sub-assembly, ships separately / separate file, needs a manual not yet in the MDI.

## Release gate

* CI (`.github/workflows/build.yml`, validate job): `inspector-test.ts`, then `inspect-models.ts` on the shipped
  models and on the fresh rebuild of every model. Any Rejected model, a status set anywhere in `src/` outside
  `src/inspect/`, or a builder script writing a status fails the job, so no installer is built.
  A Rejected model passes the gate only when it is listed in `models/QUARANTINE.json` (the person's decision
  12/14: hide any that fail). The program never shows it in the Catalog, Assembly or the asset pack; the Library
  lists it under Rejected for the person's decision (rebuild or remove).
* Git pre-commit (`.githooks/pre-commit`, turned on by `npm install`): runs the same gate when a commit touches
  `models/`, `blender/`, `src/inspect/` or `src/validate/`.
* `npm run inspect` prints every model's status and reasons.
* **No-regression gate (render gate step 2, v0.51.0).** `models/STATUS-BASELINE.json` holds every shipped model's
  status and the checks it does not pass (FAIL or WARN, as `check: name`). `inspect-models.ts` fails when a model
  drops in status, starts failing a check (an overlay approval lost = check 15), disappears, is not listed, or is
  better than its entry (gains are locked in too). The fresh rebuild is compared on every check but 15, since a
  rebuild has a new file hash. The only way past it is `npm run baseline` committed with the change; on a PR, CI
  lists each lowered entry as a warning and in the job summary (`scripts/baseline-diff.ts`) for the person.
  Self-test: `scripts/baseline-test.ts`. Limit: it compares checks, not amounts (a fold count growing on a part that
  already fails check 14 is not a new failure).

Claude Code guards that back the gate (no push to main, no skipping the pre-commit hook, rebuild after a script
edit): docs/HARNESS.md.

## Document parts lists (v0.37.0)

For the 40 models with no `parts_check` in their manifest, the parts list is read from the documents in
`src/research/doclists.ts` (box 1): one list per product with every part, its count and the document and page.
The Inspector matches each row to the model's own parts (component names), so the builder's own list is never
trusted. A row with no part, too few fasteners, or a model part no row covers = Rejected. A part whose name
contradicts the documents (e.g. "Ball bearing" on a TA hinge, catalog p.10: oil-impregnated) or a documented
feature the model lacks (K1050 beveled edges) keeps the model at Modeled.

Older unlabeled estimates are classified in `src/research/estimatekinds.ts`: "no document gives it" (allowed on
Verified), "not read yet" (blocks Verified) or "note" (not a value). `src/research/evidence.ts` hands both to
every caller of the Inspector (program, gate, asset pack export).

## Shape checks and guardrails (v0.49.0, person 12/15)

Lesson: the Sargent L lever passed every size check and was Verified while its outline missed the catalog p.11
drawing, and the first A, B, E, F, J, P, W levers had folds the person could see. Sizes alone don't prove a shape.

* Checks 13-15 above. Code: `src/validate/shape.ts` (results in suite `Shape`), mapped in `src/inspect/inspector.ts`.
  A failure drops the model to **Modeled**, never Rejected (it is still the right product, not yet proven to look
  like it).

**Guardrails**: the person's rules in docs/MODELING-RULES.md E ("Inspector guardrails"). In short: never loosen a
check, a tolerance, a reference outline, a node list or a label to make a model pass, and never add an approval the
person did not give.


Closed after the reviewer's pass (12/15): a lever family missing from `HANDLE_NODES`, or a handle part not found,
fails check 13 (never skipped silently); open or seam edges on a handle fail check 14; the app runs checks 13-15 on
prebuilt models too (it no longer takes the release gate's word for them); an approval names the approved build's
`glb_sha256`, so a rebuild needs a new approval. Known limits: the builder and check 13 use the same traced outline,
so a bad trace is caught only by the person's overlay approval (check 15); bar heights (elevation) are not compared
with a document by any check yet.


## QC gap fix: checks 13-16 on every kind (v0.50.0, person 12/15)

Lesson: checks 13-15 covered lever handles only, so 40 hinges, closers, lock bodies, FM hinges and the threshold
stayed Verified on sizes alone; and the person saw the closer's arm screw float off the arms while the door swung.

* Check 13 now asks every model for a drawing outline; check 15 asks every model for the person's overlay approval
  (matched to the build by `glb_sha256`; the app hashes the file it loads, CI hashes the shipped file).
* Check 14 runs on every part of every model (folds and faceting on smooth surfaces).
* Check 16 (new): fasteners stay on their parts at rest and through every animation pose. The viewer and the check
  pose models through one function, `poseAll` (src/models/motion.ts).
* Fixed: `poseCloser` posed the arm screw (a child of the main arm) a second time in body coordinates, so it floated
  up to 1/2" off the arm and spindle (351 and 281 CPS). A part carried by another now just rides with it.
* Check 16 measurement corrected in phase 3 (12/15): "touching" first compared only surface to surface, so a screw
  passing through a wall, or a bolt threaded into a nut's bore, read as 0.02-0.33" away (17 models wrongly listed as
  having a fastener touching nothing). It now also counts one part's edge passing through the other's face, and a
  point of one inside the other. All 66 models pass check 16; the closer test proves it still catches an elbow pivot
  screw left behind (`scripts/closer-anim-test.ts`).
* Known limits: check 16 cannot tell a working part that should carry a fastener from one sliding past it unless the
  file parents the fastener to it (reported as WARN); check 14 judges smoothness from the exported normals, so an
  edge meant to be sharp but exported smooth counts as a fold (that is a shading fault too).

## Known gaps (audit 12/16, not fixed yet)

Each needs its own PR; none is a reason to loosen a check.

* Check 14 still judges internal parts (springs, fasteners, hidden flat plates) for smoothness, although the person
  decided 12/16 they need not be smooth (docs/MODELING-RULES.md E). Most of the 51 -> 0 Verified drop on 12/15 is
  check 14 on such parts plus renders waiting for the person's approval (check 15).
* Checks 3, 4 and 7 are WARN only, so a model whose parts don't match its number can still reach Verified.
* For 16 models (10X, 8200, ML2000 and exit device families) the parts list check 1 reads is written by the builder
  itself (`parts_check` in the manifest), not by an independent document list.
* The asset pack export skips only Rejected models, so Modeled models reach the Opening Builder.
* A rebuild with identical geometry still drops the person's approval (check 15 matches the file hash).
* `npm run baseline` in the same commit gets past the no-regression gate; a lowered entry only warns.
