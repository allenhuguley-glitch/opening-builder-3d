import { active, BUNDLED } from '../models/definitions';
import { allResults } from './results';
import type { Val } from './recipes';

/** Metered estimates (the person's rule, 12/13): a value no document gives is never typed in as a guess.
 *  It is scaled from the nearest part of the same family whose value DID come from a manufacturer document,
 *  by the ratio of a dimension both parts have. Each metered value records the reference part, the dimension
 *  and the ratio. No documented reference part means no estimate: the value stays empty and Generate stops
 *  at the review step and asks for it.
 *
 *  How each value scales is part of the family definition (params.<key>.meter):
 *    {"by": "H", "method": "ratio"}             value × (target H / reference H)
 *    {"by": "W", "method": "offset", "half": true}  value + (target W − reference W) / 2
 *    {"by": "H", "method": "nearest"}           the nearest part's value, unscaled (ratio 1)
 *    {"by": "H", "method": "ratio", "index": 0} lists of pairs: only element 0 of each pair is scaled
 */
export interface MeterSpec { by: string; method: 'ratio' | 'offset' | 'nearest'; half?: boolean; index?: number }
export interface MeterRef { name: string; values: Record<string, unknown>; documented: Set<string>; where: string }
export interface Metered { value: Val['value']; ref: string; by: string; refBy: number; targetBy: number; ratio: number; refValue: unknown; method: string; where: string }

const num = (x: unknown) => (typeof x === 'number' && Number.isFinite(x) ? x : null);

/** Parts of the family with documented values: the definition's spec table (values not marked estimated)
 *  and models Generate built as Verified. */
export function references(family: string): MeterRef[] {
  const out: MeterRef[] = [];
  const d = active(family);
  for (const [name, sp] of Object.entries(d?.specs ?? {})) {
    const est = new Set((sp.estimated_keys as string[] | undefined) ?? []);
    const documented = new Set(Object.keys(sp).filter((k) => !est.has(k) && !['source', 'estimates', 'estimated_keys'].includes(k)));
    out.push({ name, values: sp, documented, where: String(sp.source ?? 'definition spec') });
  }
  for (const r of allResults()) {
    if (r.job.family !== family || r.status !== 'Verified') continue;
    const values: Record<string, unknown> = {}; const documented = new Set<string>();
    for (const v of r.vals) { values[v.key] = v.value; if (v.from === 'document' || v.from === 'you' || v.from === 'part number') documented.add(v.key); }
    out.push({ name: r.pn, values, documented, where: r.docs.map((x) => x.title).join('; ') || 'Verified model' });
  }
  return out;
}

export function meterSpec(family: string, key: string): MeterSpec | null {
  const p = (active(family)?.params[key] ?? BUNDLED[family]?.params[key]) as { meter?: MeterSpec } | undefined;
  return p?.meter ?? (BUNDLED[family]?.params[key] as { meter?: MeterSpec } | undefined)?.meter ?? null;
}

/** Scale one value from the nearest documented part. null when the family has no such part. */
export function meter(family: string, key: string, target: Record<string, unknown>, refs = references(family)): Metered | null {
  const ms = meterSpec(family, key);
  if (!ms) return null;
  const tBy = num(target[ms.by]);
  if (tBy === null) return null;
  const usable = refs.filter((r) => r.documented.has(key) && r.documented.has(ms.by) && num(r.values[ms.by]) !== null && r.values[key] !== undefined && r.values[key] !== null);
  if (!usable.length) return null;
  usable.sort((a, b) => Math.abs((num(a.values[ms.by]) as number) - tBy) - Math.abs((num(b.values[ms.by]) as number) - tBy));
  const ref = usable[0];
  const rBy = num(ref.values[ms.by]) as number;
  const rv = ref.values[key];
  const ratio = ms.method === 'ratio' ? tBy / rBy : 1;
  const r4 = (x: number) => +x.toFixed(4);
  let value: Val['value'];
  if (ms.method === 'offset') {
    const d = (tBy - rBy) / (ms.half ? 2 : 1);
    value = typeof rv === 'number' ? r4(rv + d) : (rv as Val['value']);
  } else if (Array.isArray(rv)) {
    value = (rv as number[][]).map((pair) => (Array.isArray(pair) ? pair.map((n, i) => (ms.index === undefined || ms.index === i ? r4(n * ratio) : n)) : [r4((pair as unknown as number) * ratio)]));
  } else if (typeof rv === 'number') value = r4(rv * ratio);
  else value = rv as Val['value'];
  const how = ms.method === 'ratio' ? `× ${tBy} / ${rBy} (${ms.by})` : ms.method === 'offset' ? `+ (${tBy} − ${rBy})${ms.half ? ' / 2' : ''} (${ms.by})` : `nearest by ${ms.by} (${rBy})`;
  return { value, ref: ref.name, by: ms.by, refBy: rBy, targetBy: tBy, ratio, refValue: rv, method: ms.method,
    where: `metered from ${ref.name}: ${JSON.stringify(rv)} ${how}; reference from ${ref.where}` };
}

/** Fill every value still empty (or only guessed) with a metered estimate. Values from documents, the part
 *  number or a person are never touched. Returns the keys that had no documented reference (left empty). */
export function meterMissing(family: string, vals: Val[]): string[] {
  const target: Record<string, unknown> = {};
  for (const v of vals) if (v.value !== null && v.from !== 'estimate') target[v.key] = v.value;
  const refs = references(family);
  const none: string[] = [];
  for (const v of vals) {
    if (v.from !== 'estimate' && v.value !== null) continue;
    if (!meterSpec(family, v.key)) continue;             // not metered (optional definition default)
    const m = meter(family, v.key, target, refs);
    if (m) { v.value = m.value; v.from = 'metered'; v.where = m.where; target[v.key] = m.value; }
    else { v.value = null; v.from = 'estimate'; v.where = 'no documented part in this family to scale from: enter the value from a document'; none.push(v.key); }
  }
  return none;
}
