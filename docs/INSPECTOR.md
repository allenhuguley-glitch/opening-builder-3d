# The Inspector and the release gate (v0.36.0)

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
| 5 Verified gate (D14) | parts check passed, required values from documents, validators, not an edited copy (D15) | **Modeled** with the reason |
| 7 MDI id on cited documents | `source` names an MDI id or "not in MDI" | WARN only while the 40 models are checked |
| 10 Estimate kinds | each estimate starts "no document gives it:" or "not read yet:" | unlabeled counts as "not read yet": **Modeled** |
| 12 Parts work together | mortise lock bodies (lock_8200, lock_ml2000) carry `mech` from blender/families/mortise_mech.py: every truth-table scenario of the function passes and no part passes more than 0.01" into another; the viewer rule (src/models/mortise.ts) gives the Blender rule's numbers | no mechanism: **Modeled**; a failed scenario or a rule mismatch: **Rejected** |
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

Built in v0.40.0 (docs/HARNESS.md): Claude Code hooks for MDI-first (6), pause after phase (8) and rebuild after
a script edit (9, also in the pre-commit hook); checks 3 (only what the number names) and 4 (trim unless body only)
in `src/inspect/partnumber.ts`, WARN during rollout.

## State at v0.36.0

0 Verified, 54 Modeled, 0 Rejected. Why not Verified: 40 models have no parts check yet (33 need the
catalog/template check, 7 a parts manual check); every model has estimates not yet labeled by kind;
ML2051 (14) and DC8210 (5) have required values from the skill table rather than a document.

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

## State at v0.37.0

8 Verified (Pemko 171A, Sargent 10XG05 body and 10XG05-LL, 281-CPS, 351-CPS, 8204, 8205, 8237),
24 Modeled, 22 Rejected and hidden (models/QUARANTINE.json): DC8210, 5 CR ML2000 levers, Sargent LNL,
5 Pemko FM HD1, McKinney 1502, TA2772 x2, T4A3782 x2, T4A3796, TA2774 x2, T4A3784, T4A3789.
