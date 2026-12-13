// Proposals from documents → approval → new definition version → rollback (history kept).
import { readFileSync, readdirSync } from 'node:fs';
const store: Record<string, string> = {};
(globalThis as any).localStorage = { getItem: (k: string) => store[k] ?? null, setItem: (k: string, v: string) => { store[k] = v; }, removeItem: (k: string) => { delete store[k]; } };
const D = await import('../src/models/definitions');
const dir = new URL('../blender/definitions/', import.meta.url);
D.registerBundled(Object.fromEntries(readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => [f, JSON.parse(readFileSync(new URL(f, dir), 'utf8'))])));
let fail = 0;
const ok = (c: boolean, msg: string) => { console.log((c ? 'ok   ' : 'FAIL ') + msg); if (!c) fail++; };
const spec = 'TA2714 4-1/2 x 4-1/2';
const job = { family: 'hinge_5k', spec, name: 'McKinney_TA2714-4.5x4.5_Hinge_NA_v01', part_number: 'TA2714 4-1/2 x 4-1/2 US26D' };

ok(D.history('hinge_5k').length === 1 && D.active('hinge_5k')!.version === 1, 'bundled hinge definition is version 1');
ok(D.withDefinition(job).definition === undefined, 'no approved version: Blender uses its bundled file');
ok(D.propose(job, [{ key: 'D', label: 'Barrel', value: 0.603, from: 'document', where: 'template p.1' }]).length === 0, 'same value as the definition: nothing proposed');
ok(D.propose(job, [{ key: 'D', label: 'Barrel', value: 0.61, from: 'estimate' }]).length === 0, 'estimates are never proposed');
const p1 = D.propose(job, [{ key: 'D', label: 'Barrel', value: 0.605, from: 'document', where: 'McKinney template 1254032 p.1' }]);
ok(p1.length === 1 && p1[0].old === 0.603 && p1[0].new === 0.605 && p1[0].where.includes('p.1'), 'different document value: one proposal with old, new and the page');
ok(D.propose(job, [{ key: 'D', label: 'Barrel', value: 0.605, from: 'document', where: 'again' }]).length === 0, 'the same pending change is not proposed twice');
ok(D.active('hinge_5k')!.specs![spec].D === 0.603, 'nothing changes before approval');
const v2 = D.approve([p1[0].id]);
ok(v2.length === 1 && v2[0].version === 2 && D.active('hinge_5k')!.specs![spec].D === 0.605, 'approve: version 2 has the new value');
ok(D.history('hinge_5k')[0].definition!.specs![spec].D === 0.603, 'version 1 untouched');
ok((D.withDefinition(job).definition as any)?.version === 2 && !(D.withDefinition(job).definition as any).reference_jobs, 'builds send version 2 to Blender');
ok(D.allProposals()[0].status === 'approved', 'proposal marked approved');

const p2 = D.propose({ ...job, spec: 'TA2714 5 x 4-1/2', part_number: 'TA2714 5 x 4-1/2 US26D' }, [
  { key: 'H', label: 'Leaf height', value: 5, from: 'document', where: 'catalog p.36' },
  { key: 'T', label: 'Gauge', value: 0.146, from: 'document', where: 'catalog p.36' },
  { key: 'pin_r', label: 'Pin radius', value: 0.165, from: 'estimate', where: 'hinge-creator estimate' }]);
ok(p2.length === 1 && p2[0].kind === 'new_spec' && p2[0].estimated_keys!.includes('pin_r'), 'unknown product: one new-product proposal, estimates marked');
D.reject([p2[0].id]);
ok(!D.active('hinge_5k')!.specs!['TA2714 5 x 4-1/2'] && D.allProposals().find((p) => p.id === p2[0].id)!.status === 'rejected', 'reject: definition unchanged');

const p3 = D.propose({ family: 'plate', name: 'x', part_number: 'K1050 10 x 34' }, [{ key: 'thick', label: 'Thickness', value: 0.06, from: 'document', where: 'Rockwood catalog p.5' }]);
ok(p3.length === 1 && p3[0].old === 0.05, 'family without specs: proposes a new default');
D.approve([p3[0].id]);
ok(D.active('plate')!.params.thick.default === 0.06 && D.history('plate').length === 2, 'plate version 2');

const r = D.rollback('hinge_5k', 1);
ok(r.version === 3 && D.active('hinge_5k')!.specs![spec].D === 0.603 && D.history('hinge_5k').length === 3, 'rollback: version 3 equals version 1, history kept');
let threw = false; try { D.rollback('hinge_5k', 9); } catch { threw = true; }
ok(threw, 'rollback to a missing version is refused');
if (fail) { console.log(`${fail} definition checks failed`); process.exit(1); }
console.log('all definition checks pass');
export {};
