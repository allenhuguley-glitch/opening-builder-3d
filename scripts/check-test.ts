// Check this part: offline findings, validation of what Claude returns, approval paths.
import { readFileSync, readdirSync } from 'node:fs';
const store: Record<string, string> = {};
(globalThis as any).localStorage = { getItem: (k: string) => store[k] ?? null, setItem: (k: string, v: string) => { store[k] = v; }, removeItem: (k: string) => { delete store[k]; } };
const D = await import('../src/models/definitions');
const dir = new URL('../blender/definitions/', import.meta.url);
D.registerBundled(Object.fromEntries(readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => [f, JSON.parse(readFileSync(new URL(f, dir), 'utf8'))])));
const C = await import('../src/check/check');
const { saveResult } = await import('../src/research/results');
let fail = 0;
const ok = (c: boolean, msg: string) => { console.log((c ? 'ok   ' : 'FAIL ') + msg); if (!c) fail++; };
const throws = (f: () => unknown) => { try { f(); return false; } catch { return true; } };

const job = { family: 'hinge_5k', spec: 'TA2714 4-1/2 x 4-1/2', name: 'McKinney_TA2714-4.5x4.5_Hinge_NA_v01', finish: 'US26D', part_number: 'TA2714 4-1/2 x 4-1/2 US26D' };
const m: any = { name: job.name, origin: 'prebuilt', scene: null, manifest: { family: 'hinge_5k', part_number: job.part_number, job, built_from: 'definition hinge_5k v1',
  values: [{ key: 'pin_r', label: 'Pin radius', unit: 'in', required: false, value: 0.165, from: 'estimate', where: 'spec' }, { key: 'D', label: 'Barrel diameter D', unit: 'in', required: true, value: 0.603, from: 'document', where: 'template' }],
  estimates: ['tip shape and height'], published: [{ label: 'Leaf height', value: 4.5, tol: 0.005, measure: { kind: 'size', node: 'Door Leaf', axis: 'z' } }],
  geometry: { 'Pin': { non_manifold: 0, dims_in: [0.33, 0.33, 4.66], component: 'Pin', item: '4' } } } };

const f1 = C.offlineCheck(m, 'the pin looks too thin', 'Pin', [{ suite: 'Scale', subject: 'x', check: 'Leaf height', status: 'FAIL', measured: '4.4', expected: '4.5' }]);
ok(f1.some((f) => f.level === 'FAIL' && f.text.includes('Leaf height')), 'validator failures are listed');
ok(f1.some((f) => f.level === 'FAIL' && f.text.includes('Pin radius') && f.text.includes('estimate')), 'an estimated value that matches the note is flagged');
ok(!f1.some((f) => f.text.includes('Barrel diameter')), 'document values are not flagged');
ok(f1.some((f) => f.text.includes('parts-manual check')), 'missing parts-manual check is reported (standing rule)');
ok(f1.some((f) => f.text.startsWith('Pin: 0.3300')), 'selected part dimensions are shown');
const f2 = C.offlineCheck({ ...m, manifest: { ...m.manifest, values: [], estimates: [], parts_check: { manual: [], not_in_manual: [], untagged: [] } } }, 'looks off', undefined, []);
ok(f2.some((f) => f.text.includes('Nothing the program can prove wrong offline')), 'nothing provable offline says to send it to Claude');

const req = C.buildRequest(m, 'the pin looks too thin', 'Pin', f1);
ok(req.family === 'hinge_5k' && req.script_family === 'hinge_5k' && !req.definition && !req.verified, 'request names the skill script in use (no definition)');
const fixedScript = 'def build(job):\n    return {"family": "hinge_5k"}\n';
ok(throws(() => C.parseResult({ summary: 'x', verdict: 'fixed', changes: [{ key: 'pin_r', label: 'Pin', old: '.165', new: '.17', where: '' }], script: fixedScript, sources: [] }, req)), 'a change without its document is refused');
ok(throws(() => C.parseResult({ summary: 'x', verdict: 'fixed', changes: [], script: '', sources: [] }, req)), 'fixed without a fix is refused');
ok(throws(() => C.parseResult({ summary: 'x', verdict: 'fixed', changes: [], definition_json: JSON.stringify({ family: 'hinge_5k', params: {}, parts: [] }), script: '', sources: [] }, req)), 'a definition instead of the script is refused');
ok(throws(() => C.parseResult({ summary: 'x', verdict: 'fixed', changes: [], script: 'print(1)', sources: [] }, req)), 'a script without build(job) is refused');
const res = C.parseResult({ summary: 'Pin is .34 per template', verdict: 'fixed', changes: [{ key: 'pin_r', label: 'Pin radius', old: '0.165', new: '0.17', where: 'McKinney template p.1 https://example' }], script: fixedScript, sources: ['https://example'] }, req, 'Claude Code');
ok(res.script === fixedScript && !res.definition && res.via === 'Claude Code', 'a good result (fixed skill script) is accepted');

const fx = C.storeFix(req, res);
const pj = C.fixedJob(fx, job.name + '-CHECK');
ok(pj.family_script === fixedScript && !pj.definition && pj.name.endsWith('-CHECK'), 'preview job runs the fixed script');
ok(!D.withDefinition({ family: 'hinge_5k', name: 'x' } as any).family_script, 'nothing changes before approval');
const a = C.approveFix(fx);
ok(a.kind === 'version' && a.version === 2 && D.withDefinition({ family: 'hinge_5k', name: 'x' } as any).family_script === fixedScript, 'approve (not Verified): script version 2 builds');
ok(C.allFixes()[0].status === 'approved', 'fix marked approved');

// Verified model -> alternate, family untouched
saveResult({ pn: job.part_number, manufacturer: 'McKinney', name: job.name, status: 'Verified', date: '', job, docs: [], vals: [{ key: 'T', label: 'Leaf thickness', required: true, value: 0.134, from: 'document', where: 'template' }], checks: { pass: 3, fail: 0, warn: 0 } });
// Verified needs the Inspector's evidence: a catalog/template parts check and only labeled estimates
const mv: any = { ...m, manifest: { ...m.manifest, estimates: ['no document gives it: tip shape and height'],
  doc_check: { sources: ['McKinney template 55319'], rows: [{ item: '1', description: 'Leaf', part_number: '', qty: 2, status: 'in model', objects: ['Leaf 1', 'Leaf 2'] }], untagged: [] } } };
const req0 = C.buildRequest(mv, 'pin', 'Pin', []);
ok(!req0.verified, 'without the person\'s overlay approval (check 15) the model is not Verified in the request');
// the alternate path for a Verified model (the test may not fake an approval, so the request is marked by hand)
const req2 = { ...req0, verified: true };
const fx2 = C.storeFix(req2, res);
const a2 = C.approveFix(fx2);
ok(a2.kind === 'alternate' && a2.job!.name.endsWith('-ALT1') && a2.job!.family_script === fixedScript && D.history('hinge_5k').length === 2, 'approve (Verified): alternate model, family unchanged');

// a family still built by a script (none of the bundled ones are now; an approved script fix creates one) -> script version carried to Blender
const m3: any = { name: 'Maker_Custom_Part_NA_v01', manifest: { family: 'custom_script', job: { family: 'custom_script', name: 'Maker_Custom_Part_NA_v01' } } };
const req3 = C.buildRequest(m3, 'arm too long', undefined, []);
ok(req3.script_family === 'custom_script' && !req3.definition, 'script family: request names the script');
const res3 = C.parseResult({ summary: 'arm 11-1/4', verdict: 'fixed', changes: [{ key: 'main_arm', label: 'Main arm', old: '11.5', new: '11.25', where: 'Sargent 281 catalog p.3' }], definition_json: '', script: 'def build(job):\n    return {}\n', sources: [] }, req3);
C.approveFix(C.storeFix(req3, res3));
ok(D.withDefinition({ family: 'custom_script', name: 'x' }).family_script === 'def build(job):\n    return {}\n', 'approved script goes to Blender with the job');
D.rollback('custom_script', 1);
ok(D.withDefinition({ family: 'custom_script', name: 'x' }).family_script === undefined, 'rollback to version 1 uses the bundled script again');
if (fail) { console.log(`${fail} check-this-part checks failed`); process.exit(1); }
console.log('all check-this-part checks pass');
export {};
