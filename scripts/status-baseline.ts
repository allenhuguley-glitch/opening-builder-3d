// Render gate step 2 (12/16): the no-regression gate.
// models/STATUS-BASELINE.json records, for every shipped model, its Inspector status and the checks it does not pass
// (FAIL or WARN findings, by check number and name). CI fails when a model's status drops, a check it passed starts
// failing (an overlay approval lost = check 15), a baselined model disappears, or a model is not in the baseline.
// It also fails when a model got BETTER than the baseline, so the gain is locked in and can't slip back unseen.
// The only way past it is to rewrite the baseline (`npm run baseline`) in the same commit: that change shows in the
// PR diff, and CI prints every lowered entry as a warning for the person.
import type { Inspection } from '../src/inspect/inspector';

export interface BaselineEntry { status: Inspection['status']; failing: string[] }
export interface Baseline { rule: string; models: Record<string, BaselineEntry> }

export const BASELINE_RULE = 'Render gate step 2 (docs/INSPECTOR.md, no-regression gate). Written only by `npm run baseline` '
  + '(scripts/inspect-models.ts --write-baseline). CI fails when a model drops below its entry, starts failing a check, '
  + 'is missing, or is better than its entry. A lowered entry is shown to the person in the PR.';

const RANK: Record<Inspection['status'], number> = { Rejected: 0, Modeled: 1, Verified: 2 };

export function entryOf(i: Inspection): BaselineEntry {
  const failing = [...new Set(i.findings
    .filter((f) => (f.status === 'FAIL' || f.status === 'WARN') && f.check !== 5) // 5 = the Verified summary line
    .map((f) => `${f.check}: ${f.name}`))].sort((a, b) => parseInt(a) - parseInt(b) || a.localeCompare(b));
  return { status: i.status, failing };
}

export interface Compare { regressions: string[]; gains: string[] }
/** Compare one run with the baseline. ignoreChecks: checks not compared (a fresh rebuild never carries the shipped
 *  file's hash, so its overlay approvals, check 15, cannot match; status is then judged by the other checks). */
export function compare(base: Baseline, now: Record<string, BaselineEntry>, opts: { ignoreChecks?: number[]; partial?: boolean } = {}): Compare {
  const ign = new Set(opts.ignoreChecks ?? []);
  const keep = (k: string) => !ign.has(parseInt(k));
  const regressions: string[] = [];
  const gains: string[] = [];
  for (const [n, e] of Object.entries(now)) {
    const b = base.models[n];
    if (!b) { regressions.push(`${n}: new model, not in models/STATUS-BASELINE.json`); continue; }
    const nowF = e.failing.filter(keep);
    const baseF = b.failing.filter(keep);
    const added = nowF.filter((k) => !baseF.includes(k));
    const fixed = baseF.filter((k) => !nowF.includes(k));
    const statusComparable = ign.size === 0;
    if (statusComparable && RANK[e.status] < RANK[b.status]) regressions.push(`${n}: ${b.status} -> ${e.status}`);
    for (const k of added) regressions.push(`${n}: now fails check ${k}`);
    if (statusComparable && RANK[e.status] > RANK[b.status]) gains.push(`${n}: ${b.status} -> ${e.status}`);
    for (const k of fixed) gains.push(`${n}: now passes check ${k}`);
  }
  if (!opts.partial) for (const n of Object.keys(base.models)) if (!now[n]) regressions.push(`${n}: in the baseline but no longer shipped (removal needs the person's approval)`);
  return { regressions, gains };
}

/** Entries the new baseline lowers compared with an older one (for the PR warning). */
export function lowered(older: Baseline, newer: Baseline): string[] {
  return compare(older, newer.models).regressions;
}
