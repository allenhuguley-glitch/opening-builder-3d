import type { Manifest } from '../models/types';
import type { Result } from '../validate/types';
import type { DocList } from '../research/doclists';
import { partNumberChecks } from './partnumber';
import { mortiseRule } from '../models/mortise';
import approvals from '../data/overlay-approvals.json';

/** Check 15: the person's own approval of a model's overlay render (model over its document drawing). Only the person
 *  can approve: each entry names their message. Never add an entry the person did not give (guardrail, 12/15). */
const OVERLAY_APPROVALS = (approvals as { models: Record<string, { overlay: string; date: string; message: string; glb_sha256: string }> }).models;
/** Check 15, the other answer: models the person rejected on review (12/16). A rejection holds only for the build it
 *  names (glb_sha256); it makes the model Rejected, so it must be listed in models/QUARANTINE.json. */
const PERSON_REJECTIONS = ((approvals as { rejections?: Record<string, { date: string; message: string; reason: string; glb_sha256: string }> }).rejections) ?? {};

/**
 * THE INSPECTOR (box 4 of "Opening Builder 3D: goal and rules").
 *
 * This is the only code in the program that decides a model's status: Verified, Modeled or Rejected.
 * Builders (blender/, the family editor, Build with Claude, Check this part) only make models; nothing a
 * builder writes into a manifest can set the status, and a manifest that tries ("status"/"verified" keys)
 * is Rejected. The status is always computed here from evidence, never stored and trusted.
 *
 * Checks (numbers from the hooks draft):
 *  1  full parts list: every row of the parts manual page (or, for products with no parts manual, the
 *     catalog/template/installation-instruction list) is in the model or "not modeled" with an allowed reason
 *  2  fasteners: every in-model screw/bolt/nut/washer/pin/rivet row has at least its quantity of parts
 *  3  only what the part number names (no trim on a body-only number, option parts only when named): WARN for now
 *  4  locksets include trim unless the number is body only: WARN for now (both in ./partnumber.ts)
 *  5  Verified gate (rule D14): parts check passed + every required value from a document + no "not read yet"
 *     estimate + all validators pass + not an edited copy
 *  7  every cited document names its MDI id or says "not in MDI" (WARN only while the 40 models are checked)
 * 10  every estimate is labeled "no document gives it" or "not read yet"; unlabeled counts as "not read yet"
 * 11  quarantine: any hard failure makes the model Rejected (hidden from Catalog and Assembly, listed for review)
 * 13  outline vs the document drawing; 14 smooth surfaces; 15 the person's approval of the overlay render;
 * 16  fasteners stay on their parts in every animation pose (all kinds; src/validate/shape.ts, attach.ts)
 * 12  parts work together (person's x-ray test 12/15, docs/MORTISE-LOCKS.md): a mortise lock body carries a mechanism
 *     whose Blender check passed (function truth table + no part passing through another); none = not Verified,
 *     a failed check = Rejected. The viewer's rule must give the Blender rule's numbers on the manifest's rows.
 *
 * Builders must not edit this folder; CI (scripts/inspect-models.ts, the release gate) fails a release that
 * has a Rejected model or any status set outside src/inspect/.
 */

export type ModelStatus = 'Verified' | 'Modeled' | 'Rejected';
/** Mortise lock body families: they must show their parts driving each other (check 12). */
export const MORTISE_FAMILIES = new Set(['lock_8200', 'lock_ml2000']);
export type FindingStatus = 'PASS' | 'FAIL' | 'WARN' | 'INFO';
export interface Finding { check: number; name: string; status: FindingStatus; note: string }
export interface Inspection {
  name: string; status: ModelStatus;
  /** Rejected: what failed. Modeled: what stands between this model and Verified. Verified: empty. */
  reasons: string[];
  findings: Finding[];
  /** What the parts list was checked against. */
  basis: 'parts manual' | 'catalog/template/instructions' | 'none';
}
/** A required value as Generate 3D model read it (src/research/recipes.ts Val) or a manifest values row. */
export interface ValueSource { label: string; required: boolean; from: string; where?: string }
export interface InspectInput {
  name: string;
  manifest: Manifest;
  /** Results of the independent validators (src/validate). 'release-gate' = a prebuilt model shipped with the
   *  program, whose validators passed in CI (the release fails otherwise). Omitted = not run: never Verified. */
  validators?: Result[] | 'release-gate';
  /** Values read by Generate 3D model; when omitted the manifest's own values table is used. */
  values?: ValueSource[];
  /** Box 1 evidence: the parts list read from the documents (for models whose builder carries no parts-manual
   *  check) and the kinds of the model's older, unlabeled estimates. */
  docList?: DocList;
  estimateKind?: (e: string) => { kind: EstimateKind; why: string } | null;
  /** sha256 of the model's .glb (node runs): an overlay approval holds only for the build it was given for. */
  glbHash?: string;
}

/** Families whose products have no parts manual: checked against cut sheet, template, catalog and install
 *  instructions instead (person 12/14: flat goods, extrusions, hinges). */
export const NO_MANUAL_FAMILIES = new Set(['hinge_5k', 'plate', 'threshold', 'cont_hinge', 'pemko_fm', 'weatherstrip', 'sweep']);
const noManual = (m: Manifest) => NO_MANUAL_FAMILIES.has(m.family) || /hinge|plate|threshold|weatherstrip|sweep/i.test(m.family);

/** Reasons a manual row may be left out of a model. Anything else fails check 1. */
export const ALLOWED_NOT_MODELED: { label: string; re: RegExp }[] = [
  { label: 'not in this part number', re: /not in this part number|not named in the part number|option not named/i },
  { label: 'optional item', re: /optional/i },
  { label: 'alternate of a modeled item', re: /alternate/i },
  { label: 'not a solid part (grease, adhesive)', re: /not a solid part/i },
  { label: 'inside a modeled sub-assembly', re: /part of .*sub-assembly/i },
  { label: 'ships separately / separate file', re: /ships separately|separate file|in the lock set file/i },
  { label: 'needs a manual not yet in the MDI', re: /manual not yet in (the )?MDI|needs .*manual/i },
];
const FASTENER = /\b(screws?|bolts?|nuts?|washers?|pins?|rivets?)\b/i;
const NOT_SINGLE = /assembly|sub-assembly|\bpack\b|\bkit\b/i;
const OK_FROM = new Set(['document', 'you', 'part number', 'ordered']);

export type EstimateKind = 'no document gives it' | 'not read yet' | 'note' | 'unlabeled';
/** Rule A4 / check 10. An estimate is labeled by starting with its kind, e.g.
 *  "no document gives it: spring wire .040, scaled from the manual drawing". */
export function estimateKind(e: string): EstimateKind {
  const s = e.trim().toLowerCase();
  if (s.startsWith('no document gives it') || s.startsWith('[no document]')) return 'no document gives it';
  if (s.startsWith('not read yet') || s.startsWith('[not read yet]')) return 'not read yet';
  if (s.startsWith('note:')) return 'note';
  return 'unlabeled';
}

type Row = { item: string; description: string; part_number: string; qty: number; status: string; objects: string[]; contents?: string[] };

export function inspect(input: InspectInput): Inspection {
  const { name, manifest: m } = input;
  const F: Finding[] = [];
  const fail = (check: number, n: string, note: string) => F.push({ check, name: n, status: 'FAIL', note });
  const block: string[] = [];   // keeps the model from Verified (Modeled)

  // builders cannot mark their own work
  const raw = m as unknown as Record<string, unknown>;
  for (const k of ['status', 'verified', 'Verified']) if (k in raw) fail(5, 'Status set by a builder', `manifest has "${k}"; only the Inspector decides status`);

  // ---- check 1 + 2: parts list ----
  const nm = noManual(m);
  const pc = m.parts_check as (Manifest['parts_check'] & { basis?: string }) | undefined;
  const dc = (raw.doc_check as { sources?: string[]; rows: Row[]; untagged?: string[] } | undefined);
  let basis: Inspection['basis'] = 'none';
  let rows: Row[] = [];
  let docUntagged: string[] | undefined;
  if (pc) { basis = 'parts manual'; rows = pc.manual as Row[]; }
  else if (dc) { basis = 'catalog/template/instructions'; rows = dc.rows; }
  else if (input.docList) {
    // match the documents' parts list against the parts the model really contains (not the builder's own list)
    const L = input.docList; basis = L.basis;
    const comps = Object.entries(m.geometry ?? {}).map(([obj, g]) => ({ obj, comp: g.component || obj }));
    const used = new Set<string>();
    rows = L.rows.map((r) => {
      const objs = comps.filter((c) => r.match.test(c.comp)).map((c) => c.obj);
      objs.forEach((o) => used.add(o));
      const status = r.notModeled ? `not modeled: ${r.notModeled}` : objs.length && (r.qty === 0 || objs.length >= r.qty) ? 'in model'
        : objs.length ? `MISSING: ${objs.length} of ${r.qty}` : 'MISSING';
      if (r.wrongName && comps.some((c) => objs.includes(c.obj) && r.wrongName!.re.test(c.comp))) block.push(r.wrongName.note);
      return { item: r.item, description: r.description, part_number: r.source, qty: r.qty, status, objects: objs };
    });
    docUntagged = [...new Set(comps.filter((c) => !used.has(c.obj)).map((c) => c.comp))];
    for (const d of L.deviations ?? []) block.push(d);
    for (const f of L.features ?? []) if (f.missing(m as unknown as Record<string, any>)) block.push(f.note);
    F.push({ check: 1, name: 'Parts list read from', status: 'INFO', note: L.sources.join('; ') });
  }
  if (basis === 'none') {
    F.push({ check: 1, name: 'Parts list check', status: 'WARN', note: nm ? 'no catalog/template/instructions parts check yet (no parts manual for this kind of product)' : 'no parts manual check yet' });
    block.push(nm ? 'catalog/template parts check not run' : 'parts manual check not run');
  } else {
    if (pc && nm) F.push({ check: 1, name: 'Parts list basis', status: 'INFO', note: 'checked against a parts manual' });
    const miss = rows.filter((r) => /^MISSING/i.test(r.status));
    for (const r of miss) fail(1, 'Parts list check', `MISSING ${r.item} ${r.description} ${r.part_number}`);
    for (const r of rows) {
      const out = r.status !== 'in model' && !/^MISSING/i.test(r.status);
      if (out && !ALLOWED_NOT_MODELED.some((a) => a.re.test(r.status))) fail(1, 'Parts list check', `${r.item} ${r.description}: "${r.status}" is not an allowed reason`);
      if (r.status === 'in model' && !r.objects?.length) fail(1, 'Parts list check', `${r.item} ${r.description}: marked in model but no part carries it`);
    }
    const untagged = (pc?.untagged ?? dc?.untagged ?? docUntagged ?? []);
    if (untagged.length) fail(1, 'Parts list check', 'parts not matched to the list: ' + untagged.join(', '));
    for (const r of (pc?.not_in_manual ?? [])) if (!r.source?.trim()) fail(1, 'Parts not in the manual', `${r.description}: no source document`);
    if (!miss.length && !untagged.length) F.push({ check: 1, name: 'Parts list check', status: F.some((f) => f.check === 1 && f.status === 'FAIL') ? 'FAIL' : 'PASS', note: `${rows.filter((r) => r.status === 'in model').length} of ${rows.length} rows in model (${basis})` });
    // check 2: fasteners by count
    let fasteners = 0;
    for (const r of rows) {
      if (r.status !== 'in model') continue;
      const text = r.description + ' ' + (r.contents ?? []).join(' ');
      if (!FASTENER.test(text)) continue;
      fasteners++;
      if (!NOT_SINGLE.test(r.description) && r.objects.length < r.qty) fail(2, 'Fastener count', `${r.item} ${r.description}: ${r.objects.length} of ${r.qty}`);
    }
    if (!F.some((f) => f.check === 2)) F.push({ check: 2, name: 'Fastener count', status: 'PASS', note: `${fasteners} fastener rows, counts match` });
  }

  // ---- check 3 + 4: the part number decides what is in the model ----
  F.push(...partNumberChecks(m));

  // ---- validators ----
  const v = input.validators;
  if (v === undefined) block.push('validators not run');
  else if (v !== 'release-gate') {
    const bad = v.filter((r) => r.status === 'FAIL' && r.suite !== 'Shape' && r.suite !== 'Attach' && !/^Parts manual check/.test(r.check));
    for (const r of bad) fail(5, 'Validator', `${r.check}: ${r.measured ?? ''}`.trim());
    if (!bad.length) F.push({ check: 5, name: 'Validators', status: 'PASS', note: `${v.filter((r) => r.status === 'PASS').length} pass` });
  } else F.push({ check: 5, name: 'Validators', status: 'PASS', note: 'passed at the release gate' });

  // ---- required values from documents (D14) ----
  const vals: ValueSource[] = input.values ?? (m.values ?? []).map((x) => ({ label: x.label, required: x.required, from: x.from, where: x.where }));
  const notDoc = vals.filter((x) => x.required && !OK_FROM.has(x.from));
  if (notDoc.length) block.push(`${notDoc.length} required value${notDoc.length > 1 ? 's' : ''} not from a document (${notDoc.slice(0, 4).map((x) => x.label).join(', ')}${notDoc.length > 4 ? ', …' : ''})`);
  if (!vals.some((x) => x.required) && !(m.published ?? []).length) block.push('no required values or published dimensions to check');

  // ---- check 10: estimates ----
  const est = m.estimates ?? [];
  const kinds = est.map((e) => { const k = estimateKind(e); return k === 'unlabeled' ? input.estimateKind?.(e)?.kind ?? k : k; });
  const unl = kinds.filter((k) => k === 'unlabeled').length, nry = kinds.filter((k) => k === 'not read yet').length;
  if (unl) F.push({ check: 10, name: 'Estimates labeled', status: 'WARN', note: `${unl} of ${est.length} estimates not labeled "no document gives it" or "not read yet" (counted as not read yet)` });
  else F.push({ check: 10, name: 'Estimates labeled', status: 'PASS', note: `${est.length} labeled: ${kinds.filter((k) => k === 'no document gives it').length} no document gives it, ${nry} not read yet, ${kinds.filter((k) => k === 'note').length} notes` });
  if (unl + nry) block.push(`${unl + nry} estimate${unl + nry > 1 ? 's' : ''} not read from a document yet${unl ? ' or not labeled' : ''}`);

  // ---- check 7: MDI ids on cited documents (warning during rollout) ----
  const src = m.source ?? '';
  if (src && !/AADSS\d+|not in MDI|\b(template|manual|catalog|instructions?)\s+[A-Z]?\d{4,}/i.test(src)) F.push({ check: 7, name: 'MDI id on cited documents', status: 'WARN', note: 'source names no MDI id or "not in MDI"' });
  else if (src) F.push({ check: 7, name: 'MDI id on cited documents', status: 'PASS', note: 'document ids given' });

  // ---- check 12: the parts drive each other (mortise lock bodies) ----
  if (MORTISE_FAMILIES.has(m.family)) {
    const M = m.mech;
    if (!M) {
      F.push({ check: 12, name: 'Parts work together', status: 'WARN', note: 'no mechanism: the parts are present but not shown driving each other (x-ray test)' });
      block.push('mechanism not checked (parts present, not shown working together)');
    } else {
      const bad = M.check.rows.filter((r) => !r.pass);
      for (const r of bad) fail(12, 'Parts work together', `${r.scenario}: ${[...(r.problems ?? []), ...r.collisions.map((c) => `${c[0]} passes ${c[2]}" into ${c[1]}`)].join('; ')}`);
      if (bad.length === 0 && !M.check.pass) fail(12, 'Parts work together', 'mechanism check did not pass');
      let off = 0;
      for (const row of M.selftest ?? []) {
        const out = mortiseRule(M.params, row.in);
        for (const [k, v] of Object.entries(row.out)) if (Math.abs((out[k] ?? 0) - v) > 1e-3) off++;
      }
      if (!M.selftest?.length) fail(12, 'Parts work together', 'no rule rows to compare the viewer with Blender');
      else if (off) fail(12, 'Parts work together', `viewer rule differs from the Blender rule on ${off} values`);
      if (!bad.length && M.check.pass && !off && M.selftest?.length) F.push({ check: 12, name: 'Parts work together', status: 'PASS', note: `${M.check.rows.length} scenarios pass, no part passes more than ${M.check.tol_in}" into another; viewer rule matches` });
    }
  }

  // ---- checks 13-16: shape, smoothness, the person's overlay approval, fasteners through the animation (docs/INSPECTOR.md;
  // person 12/15). They apply to EVERY kind of model. A failure drops the model to Modeled (never Rejected): it is
  // still the right product, just not proven to look and move like it yet.
  if (Array.isArray(v)) {
    for (const r of v.filter((r) => r.suite === 'Shape')) {
      const ck = /^Surface evenness/.test(r.check) ? 14 : 13;
      F.push({ check: ck, name: r.check, status: r.status === 'PASS' ? 'PASS' : 'WARN', note: [r.measured, r.note].filter(Boolean).join('; ') });
      if (r.status !== 'PASS') block.push(`${r.check}: ${r.measured ?? ''}`.trim());
    }
    for (const r of v.filter((r) => r.suite === 'Attach')) {
      F.push({ check: 16, name: r.check, status: r.status === 'PASS' ? 'PASS' : 'WARN', note: [r.measured, r.note].filter(Boolean).join('; ') });
      if (r.status === 'FAIL') block.push(`${r.check}: ${r.measured ?? ''}`.trim());
    }
    if (!v.some((r) => r.suite === 'Shape')) { F.push({ check: 13, name: 'Shape checks', status: 'WARN', note: 'shape checks did not run' }); block.push('shape checks did not run'); }
  }
  // check 15, every model: Verified only with the person's approval of this build's overlay render
  {
    const ok = OVERLAY_APPROVALS[name];
    const no = PERSON_REJECTIONS[name];
    const sameBuild = (h?: string) => !!h && (input.glbHash ? h === input.glbHash : v === 'release-gate');
    if (no && sameBuild(no.glb_sha256)) F.push({ check: 15, name: 'Rejected by the person on review', status: 'FAIL', note: `${no.date}: ${no.reason}` });
    else if (ok && input.glbHash && ok.glb_sha256 !== input.glbHash) { F.push({ check: 15, name: 'Overlay approved by the person', status: 'WARN', note: 'the approval was for a different build of this model (file changed since)' }); block.push('overlay approved for an earlier build; the person must approve this one'); }
    // no hash: only a shipped prebuilt file ('release-gate') is taken as the build the approval names; the gate (CI,
    // scripts/inspect-models.ts) hashes that same file
    else if (ok && !input.glbHash && ok.glb_sha256 && v !== 'release-gate') { F.push({ check: 15, name: 'Overlay approved by the person', status: 'WARN', note: 'build not identified (no file hash), so the approval cannot be matched to it' }); block.push('overlay approval not matched to this build'); }
    else if (ok) F.push({ check: 15, name: 'Overlay approved by the person', status: 'PASS', note: `${ok.date}: ${ok.overlay}` });
    else { F.push({ check: 15, name: 'Overlay approved by the person', status: 'WARN', note: 'the person has not approved this model\'s overlay render yet' }); block.push('overlay render not approved by the person yet'); }
  }

  // ---- an edited copy is never Verified (D15) ----
  if (m.edit) block.push(`edited copy (${m.edit.kind}) of ${m.edit.of}`);

  const hard = F.filter((f) => f.status === 'FAIL');
  const status: ModelStatus = hard.length ? 'Rejected' : block.length ? 'Modeled' : 'Verified';
  F.push({ check: 5, name: 'Verified gate', status: status === 'Verified' ? 'PASS' : status === 'Rejected' ? 'FAIL' : 'INFO', note: status === 'Verified' ? 'all conditions met' : (status === 'Rejected' ? hard.map((f) => f.note) : block).join('; ') });
  return { name, status, reasons: status === 'Rejected' ? hard.map((f) => `${f.name}: ${f.note}`) : block, findings: F, basis };
}

/** Rejected models are kept out of the Catalog, the Assembly and the asset pack (check 11). */
export const quarantined = (i: Inspection) => i.status === 'Rejected';
