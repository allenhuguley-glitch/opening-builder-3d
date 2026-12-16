// User edits: Verified models become alternates (original untouched), others become new versions.
const store: Record<string, string> = {};
(globalThis as any).localStorage = { getItem: (k: string) => store[k] ?? null, setItem: (k: string, v: string) => { store[k] = v; }, removeItem: (k: string) => { delete store[k]; } };
const { editJob, recordEdit, isVerified } = await import('../src/models/edits');
const { saveResult } = await import('../src/research/results');
let fail = 0;
const ok = (c: boolean, msg: string) => { console.log((c ? 'ok   ' : 'FAIL ') + msg); if (!c) fail++; };
const job = { family: 'hinge_5k', spec: 'TA2714 4-1/2 x 4-1/2', name: 'McKinney_TA2714-4.5x4.5_Hinge_NA_v01', finish: 'US26D', part_number: 'TA2714 4-1/2 x 4-1/2 US26D' };
const values = [{ key: 'T', label: 'Leaf thickness (gauge)', unit: 'in', required: true, value: 0.134, from: 'document', where: 'template' },
  { key: 'holes', label: 'Screw holes', unit: 'in', required: true, value: [[0.508, 1], [1.633, 0.375]], from: 'document', where: 'template' }];
const m: any = { name: job.name, origin: 'prebuilt', scene: null, manifest: { family: 'hinge_5k', part_number: job.part_number, job, values } };

ok(editJob(m, { T: 0.134 }) === null, 'no change, no edit');
let r = editJob(m, { T: 0.15 })!;
ok(!isVerified(m) && r.edit.kind === 'version' && r.job.name === 'McKinney_TA2714-4.5x4.5_Hinge_NA_v02', 'Modeled model: edit is a new version (v02)');
ok((r.job.params as any).T === 0.15 && (r.job.param_sources as any).T.from === 'person', 'edited value is marked as set by a person');
ok(r.edit.changes.length === 1 && r.edit.changes[0].old === 0.134, 'change records old and new value');
ok(m.manifest.job.name.endsWith('_v01') && !(m.manifest.job as any).params, 'original job untouched');
recordEdit(r.edit);
ok(editJob(m, { T: 0.16 })!.job.name.endsWith('_v03'), 'next version skips one already saved');

saveResult({ pn: job.part_number, manufacturer: 'McKinney', name: job.name, status: 'Verified', date: '', job, docs: [], vals: [{ key: 'T', label: 'Leaf thickness', required: true, value: 0.134, from: 'document', where: 'template' }], checks: { pass: 3, fail: 0, warn: 0 } });
ok(!isVerified(m), 'a Generate result alone does not make it Verified (Inspector: no parts check)');
m.manifest.doc_check = { sources: ['McKinney template 55319'], rows: [{ item: '1', description: 'Leaf', part_number: '', qty: 2, status: 'in model', objects: ['Leaf 1', 'Leaf 2'] }], untagged: [] };
ok(!isVerified(m), 'parts check alone is not enough: Verified also needs the person\'s overlay approval (check 15)');
// alternates are named by editName (editJob asks the Inspector; nothing here may fake the person's approval)
const { editName } = await import('../src/models/edits');
const a1 = editName(m, true);
ok(a1.kind === 'alternate' && a1.name === 'McKinney_TA2714-4.5x4.5_Hinge_NA_v01-ALT1', 'Verified model: edit is an alternate (-ALT1)');
r = editJob(m, { holes: [[0.5, 1], [1.633, 0.375]] })!;
r = { job: { ...r.job, name: a1.name, edit: { ...(r.job.edit as object), kind: 'alternate' } }, edit: { ...r.edit, name: a1.name, kind: 'alternate' } } as typeof r;
recordEdit(r.edit);
ok(editName(m, true).name.endsWith('-ALT2'), 'second alternate is -ALT2');
const alt: any = { ...m, name: r.job.name, manifest: { ...m.manifest, edit: r.job.edit, job: r.job } };
ok(!isVerified(alt), 'an alternate is never Verified');
if (fail) { console.log(`${fail} edit checks failed`); process.exit(1); }
console.log('all edit checks pass');
export {};
