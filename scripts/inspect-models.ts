// RELEASE GATE (box 8): runs the Inspector on every model the program ships, after the validators.
// Fails the build when (a) any shipped model is Rejected, or (b) code outside src/inspect/ sets a status
// (builders can't mark their own work), or (c) a builder script writes a status into a manifest.
// Modeled is allowed; a Rejected model passes only when listed in models/QUARANTINE.json (hidden from the program).
// (d) render gate step 2, no-regression: every model matches models/STATUS-BASELINE.json (scripts/status-baseline.ts).
//     --write-baseline (npm run baseline) rewrites it; --no-baseline skips the comparison (never in CI).
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { allModelNames, loadNode } from './models-node';
import { validateModel } from '../src/validate/model';
import { inspect } from '../src/inspect/inspector';
import { evidenceFor } from '../src/research/evidence';
import { BASELINE_RULE, compare, entryOf, type Baseline, type BaselineEntry } from './status-baseline';

const ROOT = path.resolve(import.meta.dirname, '..');
const verbose = process.argv.includes('-v');
const only = process.argv.find((a) => a.startsWith('--only='))?.slice(7);
// --dir=<folder>: inspect a fresh rebuild (CI rebuilds every model from the skill scripts on each release)
const dir = process.argv.find((a) => a.startsWith('--dir='))?.slice(6);
// Quarantine register (models/QUARANTINE.json): Rejected models the person chose to hide until rebuilt or removed.
const Q: Record<string, unknown> = JSON.parse(fs.readFileSync(path.join(ROOT, 'models', 'QUARANTINE.json'), 'utf8')).models;
const seenQ = new Set<string>();
let bad = 0;
let held = 0;
const tally: Record<string, number> = { Verified: 0, Modeled: 0, Rejected: 0 };
const why: Record<string, number> = {};
const entries: Record<string, BaselineEntry> = {};
const BASE_FILE = path.join(ROOT, 'models', 'STATUS-BASELINE.json');
const writeBase = process.argv.includes('--write-baseline');
for (const n of dir ? allModelNames(dir) : allModelNames()) {
  if (only && !n.includes(only)) continue;
  const m = dir ? await loadNode(n, dir) : await loadNode(n);
  const glbHash = createHash('sha256').update(fs.readFileSync(path.join(dir ?? path.join(ROOT, 'models'), n + '.glb'))).digest('hex');
  const i = inspect({ name: n, manifest: m.manifest, validators: validateModel(m), ...evidenceFor(n), glbHash });
  tally[i.status]++;
  entries[n] = entryOf(i);
  for (const r of i.reasons) why[r.replace(/\d+/g, 'N').replace(/ \(.*\)$/, '')] = (why[r.replace(/\d+/g, 'N').replace(/ \(.*\)$/, '')] ?? 0) + 1;
  if (i.status === 'Rejected' && Q[n]) { held++; seenQ.add(n); if (verbose) console.log(`HIDDEN   ${n} (quarantined) - ${i.reasons.join('; ')}`); }
  else if (i.status === 'Rejected') { bad++; console.log(`REJECTED ${n} (not in models/QUARANTINE.json)\n  ` + i.reasons.join('\n  ')); }
  else if (Q[n]) console.log(`NOTE ${n} now ${i.status}: remove it from models/QUARANTINE.json`);
  else if (verbose) console.log(`${i.status.padEnd(8)} ${n}${i.basis !== 'none' ? ` [${i.basis}]` : ''}${i.reasons.length ? ' - ' + i.reasons.join('; ') : ''}`);
}

// (b) only the Inspector sets a status
// (catalog series carry their own "verified" flag for How To Order tables; that is not a model status)
const STATUS_SET = /\bstatus\s*[:=]\s*['"](Verified|Rejected)['"](?!\s*\|)/;
const walk = (d: string): string[] => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]);
for (const f of walk(path.join(ROOT, 'src')).filter((f) => f.endsWith('.ts') && !f.includes(`${path.sep}inspect${path.sep}`))) {
  fs.readFileSync(f, 'utf8').split('\n').forEach((l, k) => { if (STATUS_SET.test(l) && !/===|!==/.test(l)) { bad++; console.log(`STATUS SET OUTSIDE THE INSPECTOR ${path.relative(ROOT, f)}:${k + 1}: ${l.trim().slice(0, 120)}`); } });
}
// (c) builder scripts never write a status into a manifest
for (const f of walk(path.join(ROOT, 'blender')).filter((f) => f.endsWith('.py'))) {
  fs.readFileSync(f, 'utf8').split('\n').forEach((l, k) => { if (/\[\s*['"](status|verified)['"]\s*\]\s*=\s*['"]?(Verified|Rejected|True)\b|['"](status|verified)['"]\s*:\s*['"]?(Verified|Rejected|True)\b/.test(l)) { bad++; console.log(`BUILDER SETS A STATUS ${path.relative(ROOT, f)}:${k + 1}: ${l.trim().slice(0, 120)}`); } });
}

if (!only && !dir) for (const n of Object.keys(Q)) if (!seenQ.has(n) && !allModelNames().includes(n)) console.log(`NOTE quarantine entry ${n} has no model file (removed?)`);
console.log(`Inspector: ${tally.Verified} Verified, ${tally.Modeled} Modeled, ${tally.Rejected} Rejected (${held} hidden by the quarantine register)`);
for (const [r, c] of Object.entries(why).sort((a, b) => b[1] - a[1])) console.log(`  ${String(c).padStart(3)} x ${r}`);
// (d) no-regression gate
if (writeBase) {
  if (only || dir) { console.log('--write-baseline needs a full run of the shipped models (no --only, no --dir)'); process.exit(1); }
  const sorted = Object.fromEntries(Object.keys(entries).sort().map((n) => [n, entries[n]]));
  fs.writeFileSync(BASE_FILE, JSON.stringify({ rule: BASELINE_RULE, models: sorted } satisfies Baseline, null, 2) + '\n');
  console.log(`NO-REGRESSION: baseline written (${Object.keys(sorted).length} models) to models/STATUS-BASELINE.json; commit it with the change that caused it`);
} else if (!process.argv.includes('--no-baseline')) {
  if (!fs.existsSync(BASE_FILE)) { bad++; console.log('NO-REGRESSION: models/STATUS-BASELINE.json is missing (npm run baseline)'); }
  else {
    const base: Baseline = JSON.parse(fs.readFileSync(BASE_FILE, 'utf8'));
    // A fresh rebuild (--dir) has new file hashes, so its overlay approvals (check 15) can't match: compare the rest.
    const c = compare(base, entries, { ignoreChecks: dir ? [15] : [], partial: !!only || !!dir }); // removals are judged on the shipped run
    for (const r of c.regressions) console.log(`REGRESSION ${r}`);
    for (const g of c.gains) console.log(`BASELINE OUT OF DATE ${g} (lock the gain in: npm run baseline)`);
    bad += c.regressions.length + c.gains.length;
    console.log(c.regressions.length || c.gains.length
      ? `NO-REGRESSION: ${c.regressions.length} drop(s), ${c.gains.length} gain(s) not in models/STATUS-BASELINE.json. If the change is meant, run \`npm run baseline\` and commit the file; the person sees it in the PR.`
      : 'NO-REGRESSION: every model matches models/STATUS-BASELINE.json');
  }
}
console.log(bad ? `RELEASE GATE: ${bad} problem(s), release blocked` : 'RELEASE GATE: pass');
process.exit(bad ? 1 : 0);
