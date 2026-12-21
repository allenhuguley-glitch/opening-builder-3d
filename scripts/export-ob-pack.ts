/**
 * Export for Opening Builder (command line).
 *   npx tsx scripts/export-ob-pack.ts --schedule <project or schedule .json> [--out <file.hwpack>] [--project <name>]
 *   npm run ob-library    (= --library: every exported model, saved as the library the Opening Builder loads by itself)
 * Writes a gzip asset pack the Opening Builder Hardware tab opens with File > Open asset pack.
 * Every hardware line of the schedule that one of our models really is gets mapped; the rest keep the tab's own shapes.
 */
import * as fs from 'node:fs';
import * as zlib from 'node:zlib';
import { loadNode } from './models-node';
import { RULES, buildPack, scheduleLines } from '../src/export/obpack';
import { inspect } from '../src/inspect/inspector';
import { evidenceFor } from '../src/research/evidence';

const arg = (k: string) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : undefined; };
const library = process.argv.includes('--library');
const schedFile = arg('--schedule');
const sched = schedFile ? JSON.parse(fs.readFileSync(schedFile, 'utf8')) : undefined;
const D = sched && (sched.Project ?? sched);
const project = library ? 'model library' : arg('--project') || (sched && (sched.name || [D.ProjectCode, D.Description].filter(Boolean).join(' ') || sched.job)) || 'project';
const out = arg('--out') || (library ? 'reference/opening-builder/library.hwpack' : '') || `${String(project).replace(/[^\w.-]+/g, '_')}.hwpack`;
const models: Record<string, Awaited<ReturnType<typeof loadNode>>> = {};
for (const r of RULES) {
  if (models[r.model]) continue;
  const m = await loadNode(r.model);
  // box 7: export only Verified or Modeled models, never Rejected (release-gate = validators passed in CI)
  if (inspect({ name: r.model, manifest: m.manifest, validators: 'release-gate', ...evidenceFor(r.model) }).status === 'Rejected') { console.warn(`skipped (Rejected by the Inspector): ${r.model}`); continue; }
  models[r.model] = m;
}
const lines = sched ? scheduleLines(sched) : [];
const { pack, report } = buildPack({ project, models, schedule: lines });
const json = JSON.stringify(pack);
fs.writeFileSync(out, zlib.gzipSync(json, { level: 9 }));
report.forEach((l) => console.log(l));
if (!sched && !library) console.log('no --schedule given: the pack holds the models but maps no schedule lines');
console.log(`${lines.length} schedule lines, ${Object.keys(pack.lines).length} mapped, ${pack.unmapped.length} left to the built-in shape (other size)`);
console.log(`wrote ${out}: ${(json.length / 1e6).toFixed(2)} MB json, ${(fs.statSync(out).size / 1e6).toFixed(2)} MB gzip`);
