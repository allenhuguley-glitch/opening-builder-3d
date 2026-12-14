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
| 11 Quarantine | any hard failure | Rejected: hidden from Library list (shown under Rejected), Catalog badge, Assembly and asset pack |

Allowed "not modeled" reasons: not in this part number, optional, alternate of a modeled item, not a solid part,
inside a modeled sub-assembly, ships separately / separate file, needs a manual not yet in the MDI.

## Release gate

* CI (`.github/workflows/build.yml`, validate job): `inspector-test.ts`, then `inspect-models.ts` on the shipped
  models and on the fresh rebuild of every model. Any Rejected model, a status set anywhere in `src/` outside
  `src/inspect/`, or a builder script writing a status fails the job, so no installer is built.
* Git pre-commit (`.githooks/pre-commit`, turned on by `npm install`): runs the same gate when a commit touches
  `models/`, `blender/`, `src/inspect/` or `src/validate/`.
* `npm run inspect` prints every model's status and reasons.

Not built yet (hooks draft): Claude Code hooks for MDI-first (6), pause after phase (8) and rebuild after a
script edit (9); check 3 (only what the number names) and 4 (trim unless body only) as model checks.

## State at v0.36.0

0 Verified, 54 Modeled, 0 Rejected. Why not Verified: 40 models have no parts check yet (33 need the
catalog/template check, 7 a parts manual check); every model has estimates not yet labeled by kind;
ML2051 (14) and DC8210 (5) have required values from the skill table rather than a document.
