import { SERIES, blenderFinish, type CatalogItem } from '../catalog/series';
import { BUNDLED, active, history, type Definition } from '../models/definitions';
import type { ModelJob } from '../models/types';
import { copyFamily, productJob } from '../family/editor';
import type { DocRef } from './docindex';
import { nums, type Page } from './read';
import type { Val } from './recipes';

/**
 * Generate for a product that no family builds yet (e.g. Best 45H): draft a new part family by itself.
 *   1. Start from the family of the same kind (mortise lock -> lock_ml2000, ...): its parts and shape operations.
 *   2. Read each of its dimensions from the product's own documents (template first), keeping page and line.
 *   3. A dimension no document gives keeps the starting family's documented value, unscaled ("nearest" meter
 *      method), marked as an estimate with the reference it came from.
 *   4. The geometry codes (function, device, ...) are the starting family's nearest equivalent, matched by the
 *      catalog's own words (Best "N Passage" -> Corbin Russwin "ML2010 Passage or Closet").
 *   5. Part numbers of the starting maker are removed: the new maker's parts manual has to give them.
 * The draft is built as a preview and is saved as a family only when the person approves it (Part families).
 */
export interface Draft {
  family: string; base: string; definition: Definition; vals: Val[];
  codes: Record<string, unknown>; codeNotes: string[]; estimates: string[]; job: ModelJob;
}

/** Which existing family a kind of product starts from (first match wins). */
const BASES: [RegExp, RegExp, string][] = [
  [/^Locks$/, /mortise/i, 'lock_ml2000'],
  [/^Locks$/, /cylindrical|bored|tubular/i, 'lock_10x'],
  [/^Exit devices$/, /trim/i, 'lever_trim'],
  [/^Exit devices$/, /./, 'exit_80'],
  [/^Closers$/, /surface|parallel|closer/i, 'closer_dc8000'],
  [/^Hinges$/, /butt|5 knuckle|knuckle/i, 'hinge_5k'],
  [/^(Trim|Levers?)$/, /./, 'lever_trim'],
  [/^Protection plates$/, /./, 'plate'],
  [/^Thresholds$/, /./, 'threshold'],
];
export function baseFamilyFor(item: CatalogItem): string | null {
  for (const [cat, desc, fam] of BASES) if (cat.test(item.category) && desc.test(item.description) && (BUNDLED[fam] || active(fam))) return fam;
  return null;
}
/** Kinds with no family to start from, said plainly (Generate stops at the documents for these). */
export const noBaseReason = (item: CatalogItem) =>
  `No family of this kind (${item.category.toLowerCase()}: ${item.description.toLowerCase()}) exists yet to start a draft from. ` +
  'Use "Build with Claude" above: Claude builds the family once from these documents, the program checks it, and after your approval every product of it builds offline.';

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
export const draftId = (item: CatalogItem) => {
  const id = slug(`${item.manufacturer}_${item.series || item.pn.split(' ')[0]}`);
  return /^[a-z]/.test(id) ? id.slice(0, 40) : ('f_' + id).slice(0, 40);
};

// ---- reading a dimension by its label: each label word must appear (or a word the documents use for it)
const SAME: Record<string, string[]> = {
  front: ['front', 'faceplate', 'face plate', 'armor', 'armored front'], height: ['height', 'high', 'long', 'length', 'tall'], width: ['width', 'wide'],
  depth: ['depth', 'deep'], screws: ['screw', 'hole'], apart: ['c-c', 'c to c', 'center', 'centers', 'spacing', 'apart'], strike: ['strike'],
  throw: ['throw', 'projection'], backset: ['backset'], mortise: ['mortise', 'pocket', 'cutout', 'cut-out'], cylinder: ['cylinder', 'core'],
  lever: ['lever', 'hub', 'spindle', 'knob'], centerline: ['centerline', 'c/l', 'center line', 'cl'], cover: ['cover', 'case'], projection: ['projection'],
  thickness: ['thickness', 'thick', 'gauge'], diameter: ['diameter', 'dia'], rose: ['rose', 'escutcheon'], leaf: ['leaf'], barrel: ['barrel', 'knuckle'],
};
const SKIP = new Set(['from', 'above', 'below', 'the', 'and', 'of', 'to', 'in', 'on', 'at', 'with', 'side', 'face', 'outside', 'inside', 'case']);
function cueGroups(label: string): string[][] {
  return label.toLowerCase().replace(/\(.*?\)/g, ' ').split(/[^a-z/-]+/).filter((w) => w.length > 2 && !SKIP.has(w)).slice(0, 3).map((w) => SAME[w] ?? [w]);
}
export function readByLabel(pages: { doc: DocRef; pages: Page[] }[], label: string, ref: number | null): { v: number; where: string } | null {
  const groups = cueGroups(label);
  if (!groups.length) return null;
  const ok = (v: number) => (ref && ref > 0 ? v >= ref / 3 && v <= ref * 3 : v > 0.03 && v < 120);
  for (const { doc, pages: ps } of pages) for (const p of ps) for (const line of p.lines) {
    const lc = line.toLowerCase();
    if (!groups.every((g) => g.some((w) => lc.includes(w)))) continue;
    // the number nearest after the last cue word, else the nearest before it
    const at = Math.max(...groups.map((g) => Math.max(...g.map((w) => lc.lastIndexOf(w)))));
    const ns = nums(line).filter((n) => ok(n.v) && !/^\d{4,}$/.test(n.raw));
    const pick = ns.find((n) => n.at > at) ?? ns.reverse().find((n) => n.at < at);
    if (pick) return { v: +pick.v.toFixed(4), where: `${doc.title} p.${p.n}: "${line.slice(0, 120)}"` };
  }
  return null;
}

/** Remove the starting maker's part numbers everywhere in the copy. */
function stripPartNumbers(x: unknown): void {
  if (Array.isArray(x)) { x.forEach(stripPartNumbers); return; }
  if (x && typeof x === 'object') for (const [k, v] of Object.entries(x as Record<string, unknown>)) {
    if ((k === 'part_number' || k === 'mfr_pn') && typeof v === 'string') (x as Record<string, unknown>)[k] = '';
    else stripPartNumbers(v);
  }
}
const words = (s: string) => new Set(s.toLowerCase().split(/[^a-z]+/).filter((w) => w.length > 2));

/** The starting family's code for a product option, matched by the catalog's words for it. */
function nearestCode(base: string, key: string, item: CatalogItem, fallback: unknown): { code: unknown; note: string } {
  const mine = SERIES.find((s) => s.id === item.seriesId)?.options.find((o) => o.key === key)?.values.find((v) => v.code === item.options[key]);
  const theirs = SERIES.filter((s) => { try { const o: Record<string, string> = {}; s.options.forEach((x) => { o[x.key] = x.values[0]?.code ?? ''; }); const j = s.model?.(o); const body = typeof j !== 'string' && j?.family === 'set' ? (j.components as { role: string; job?: ModelJob }[]).find((c) => c.role === 'body')?.job : j; return typeof body === 'object' && body?.family === base; } catch { return false; } })
    .flatMap((s) => s.options.filter((o) => o.key === key).flatMap((o) => o.values));
  if (!mine?.label || !theirs.length) return { code: fallback, note: `${key}: ${String(fallback)} (the ${base} reference part; no catalog words to match)` };
  const w = words(mine.label);
  let best = { code: fallback as unknown, label: '', score: 0 };
  for (const t of theirs) { const s = [...words(t.label ?? '')].filter((x) => w.has(x)).length; if (s > best.score) best = { code: t.code, label: t.label ?? '', score: s }; }
  // only a code the starting family can build
  const can = (c: unknown) => { const d = BUNDLED[base] as Definition; const tables = Object.values((d?.data ?? {}) as Record<string, unknown>).filter((t) => t && typeof t === 'object' && !Array.isArray(t)) as Record<string, unknown>[]; return !tables.length || tables.some((t) => String(c) in t) || !(d.reject as unknown[] | undefined)?.length; };
  if (best.score && can(best.code)) return { code: best.code, note: `${key}: ${mine.code} "${mine.label}" drawn as ${String(best.code)} "${best.label}" (same words in the catalogs)` };
  return { code: fallback, note: `${key}: ${mine.code} "${mine.label}" drawn as ${String(fallback)} (no ${base} code with the same words)` };
}

export function draftFamily(item: CatalogItem, read: { doc: DocRef; pages: Page[] }[]): Draft | null {
  const base = baseFamilyFor(item);
  if (!base) return null;
  const src = (active(base) ?? BUNDLED[base]) as Definition;
  const refJob = ((BUNDLED[base]?.reference_jobs as Record<string, unknown>[] | undefined) ?? [])[0] ?? {};
  const family = draftId(item);
  const series = item.series || item.pn.split(' ')[0];
  const d = copyFamily(src, family, `${item.manufacturer} ${series} ${item.description.toLowerCase()} (draft: shapes from ${base}, dimensions from ${item.manufacturer} documents)`);
  stripPartNumbers(d.tag_rules); stripPartNumbers(d.parts);
  if (d.manual_items) d.manual_items = [];
  if (d.rule_sources) d.rule_sources = Object.fromEntries(Object.keys(d.rule_sources as object).map((k) => [k, `ESTIMATE: parts list of ${base}; check against the ${item.manufacturer} parts manual`]));
  d.naming = { manufacturer: item.manufacturer.replace(/\W+/g, ''), series, part: ((src.naming as { part?: string })?.part) ?? String(refJob.name ?? '').split('_')[2] ?? item.category.replace(/s$/, '').replace(/\W+/g, '') };
  if (Array.isArray(d.published)) for (const p of d.published as { label: string }[]) p.label = p.label.replace(/\s*\([^)]*\)/g, '');
  const docTitles = read.filter((r) => r.pages.length).map((r) => r.doc.title);
  d.source = docTitles.length ? docTitles.join('; ') : `no ${item.manufacturer} document read`;
  if (d.extra && typeof d.extra === 'object' && 'source' in (d.extra as object)) (d.extra as Record<string, string>).source = JSON.stringify(`${item.manufacturer} ${series}: ${d.source} (draft from ${base})`);

  // geometry codes: the reference job's codes, with the item's own options matched by the catalog's words
  const codes: Record<string, unknown> = {}; const codeNotes: string[] = [];
  for (const [k, v] of Object.entries(refJob)) if (!['family', 'name', 'part_number', 'finish', 'hand', 'definition'].includes(k)) codes[k] = v;
  for (const k of Object.keys(codes)) if (k in item.options) { const m = nearestCode(base, k, item, codes[k]); codes[k] = m.code; codeNotes.push(m.note); }

  const vals: Val[] = []; const estimates: string[] = [];
  const refSpec = (Object.values(src.specs ?? {})[0] ?? {}) as Record<string, unknown>;   // families whose values live in a spec table
  for (const [key, p] of Object.entries(d.params)) {
    if (p.default == null && typeof refSpec[key] === 'number') p.default = refSpec[key];
    if (p.unit !== 'in' || typeof p.default !== 'number') continue;
    const got = readByLabel(read, p.label, p.default);
    if (got) { vals.push({ key, label: p.label, required: !!p.required, value: got.v, from: 'document', where: got.where }); p.default = got.v; }
    else {
      vals.push({ key, label: p.label, required: !!p.required, value: p.default, from: 'metered', where: `no ${item.manufacturer} document gives it: ${base}'s documented value, unscaled (nearest part of the same kind)` });
      estimates.push(`${p.label}: ${p.default} in, from ${base} (no ${item.manufacturer} document gives it)`);
    }
    delete p.find;
  }
  d.estimates = [...estimates, ...codeNotes.map((n) => `drawn as: ${n}`), `parts and their shapes: from ${base}; part numbers removed until the ${item.manufacturer} parts manual is read`];
  d.status = 'draft';
  const job = draftJob({ family, base, definition: d, vals, codes, codeNotes, estimates, job: {} as ModelJob }, item);
  return { family, base, definition: d, vals, codes, codeNotes, estimates, job };
}

/** The Blender job for the draft with the values as they stand (after the person's edits in the review). */
export function draftJob(dr: Draft, item: CatalogItem): ModelJob {
  const values = Object.fromEntries(dr.vals.filter((v) => typeof v.value === 'number').map((v) => [v.key, v.value]));
  const def = JSON.parse(JSON.stringify(dr.definition)) as Definition;
  for (const v of dr.vals) if (def.params[v.key] && typeof v.value === 'number') def.params[v.key].default = v.value;
  const job = productJob(def, { spec: (item.options.function ?? item.pn.split(' ')[0]).replace(/\W+/g, ''), values, hand: 'RH', part_number: item.pn,
    finish: blenderFinish(item.options.finish ?? '') });
  Object.assign(job, dr.codes);
  return job;
}

/** True when the family id is free (not bundled, not saved). */
export const familyFree = (id: string) => !BUNDLED[id] && !history(id).some((v) => v.date);
