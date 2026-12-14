// Family editor: a family made only from shape operations, checked, saved as versions, and built as products.
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
let store: Record<string, string> = {};
(globalThis as any).localStorage = { getItem: (k: string) => store[k] ?? null, setItem: (k: string, v: string) => { store[k] = v; }, removeItem: (k: string) => { delete store[k]; } };
const D = await import('../src/models/definitions');
const F = await import('../src/family/editor');
const S = await import('../src/sync/library');
const dir = new URL('../blender/definitions/', import.meta.url);
D.registerBundled(Object.fromEntries(readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => [f, JSON.parse(readFileSync(new URL(f, dir), 'utf8'))])));
let fail = 0;
const ok = (c: boolean, msg: string) => { console.log((c ? 'ok   ' : 'FAIL ') + msg); if (!c) fail++; };
const fails = (d: any) => F.checkDefinition(d).filter((n) => n.level === 'FAIL');

// every bundled definition passes the editor's check (no false alarms on proven families)
for (const [fam, d] of Object.entries(D.BUNDLED)) {
  const n = F.checkDefinition(d);
  ok(!n.some((x) => x.level === 'FAIL'), `bundled ${fam}: no FAIL from the editor check${n.length ? ' (' + n.map((x) => x.level + ' ' + x.text).join('; ').slice(0, 160) + ')' : ''}`);
}

// a new family: a test wall stop (test values only)
const d: any = F.newFamily('test_wall_stop', 'Test wall stop (editor test, not a real product)', 'TestMaker', 'WallStop');
ok(fails(d).length === 0, 'a new family starts with no problems');
d.params.dia = { label: 'Diameter', unit: 'in', required: true, find: ['diameter'] };
d.params.P = { label: 'Projection', unit: 'in', required: true, find: ['projection'] };
d.parts = [
  { name: 'Base', component: 'Base plate', item: '1', explode: [0, 0, 0], material: 'body', shape: { op: 'cylinder', r: 'dia/2', z: [0, 0.125], axis: 'Y', center: [0, 0, 0], segments: 64 } },
  { name: 'Bumper', component: 'Rubber bumper', item: '2', explode: [0, -1, 0], material: 'rubber',
    shape: { op: 'difference', base: { op: 'revolve', axis: 'Y', segments: 64, profile: '[(0.0005, -P), (dia/2 - 0.25, -P), (dia/2 - 0.1, -P + 0.2), (dia/2 - 0.1, 0), (0.0005, 0)]' },
             with: [{ op: 'each', each: '[(0.5, 0), (-0.5, 0)]', as: ['hx', 'hz'], shape: { op: 'cylinder', r: 0.08, z: ['-P - 0.1', 0.1], axis: 'Y', center: ['hx', 0, 'hz'] } }] } }];
d.materials.rubber = { name: 'Rubber', color: [0.05, 0.05, 0.05], rough: 0.9, metal: 0 };
delete d.params.W; delete d.params.D; delete d.params.H;
d.published = [{ label: 'Diameter', value: 'dia', tol: 0.01, measure: { kind: 'size', node: 'Base', axis: 'x' } },
               { label: 'Projection', value: 'P', tol: 0.02, measure: { kind: 'size', node: 'Bumper', axis: 'y' } }];
d.specs = { 'TS-1': { dia: 2.5, P: 1.0, source: 'editor test values' } };
d.source = 'editor test values';
ok(fails(d).length === 0, 'the test family checks clean: ' + JSON.stringify(F.checkDefinition(d)));

const bad = JSON.parse(JSON.stringify(d));
bad.parts[0].shape.op = 'sphere';
ok(fails(bad).some((n) => /Unknown operation "sphere"/.test(n.text)), 'unknown operation is a FAIL');
bad.parts[0].shape = { op: 'box' };
ok(fails(bad).some((n) => /box needs "bounds"/.test(n.text)), 'missing operation field is a FAIL');
bad.parts[1].material = 'gold';
ok(fails(bad).some((n) => /Material "gold"/.test(n.text)), 'unknown material is a FAIL');
bad.published[0].measure.node = 'Plate';
ok(fails(bad).some((n) => /"Plate", which is not a part name/.test(n.text)), 'a check measuring a missing part is a FAIL');
const w = JSON.parse(JSON.stringify(d)); w.parts[0].shape.r = 'diam/2';
ok(F.checkDefinition(w).some((n) => n.level === 'WARN' && /Unknown name diam/.test(n.text)), 'a misspelled value in a formula is flagged');
ok(F.formulaNames('[(x * k, y) for x, y in pts if x > 0]').sort().join() === 'k,pts', 'comprehension variables are not reported as unknown');
ok(fails({ ...d, family: 'exit_lib' }).some((n) => /skill script/.test(n.text)), 'a skill-script family name cannot be taken');

// save: new family v1, own history only
const v1 = F.saveFamily(d, 'made in the editor');
ok(v1.version === 1 && v1.new_family === true && D.history('test_wall_stop').length === 1 && D.active('test_wall_stop')!.specs!['TS-1'].dia === 2.5, 'save: version 1 of a new family, no bundled entry before it');
let threw = ''; try { F.saveFamily(d, 'again'); } catch (e) { threw = String(e); }
ok(/Nothing changed/.test(threw), 'saving with no change is refused');
d.specs['TS-1'].P = 1.125; d.specs['TS-2'] = { dia: 3, P: 1, source: 'editor test values' }; d.parts[0].component = 'Base plate (steel)';
const v2 = F.saveFamily(d, 'second test product');
ok(v2.version === 2 && v2.parent === v1.id, 'second save: version 2 made from version 1');
const labels = v2.changes.map((c) => c.label);
ok(labels.includes('TS-1: P') && labels.includes('New product TS-2') && labels.includes('Part changed: Base'), 'version 2 lists every change: ' + labels.join('; '));
const rb = D.rollback('test_wall_stop', 1);
ok(rb.version === 3 && D.active('test_wall_stop')!.specs!['TS-1'].P === 1.0, 'restore version 1 works for an editor family');

// sync numbering for an editor family on another computer
const snap = S.localSnapshot();
store = { 'obm.machine': 'mOther' };
S.storeMerged(S.mergeSnapshots([S.localSnapshot(), snap]));
ok(D.history('test_wall_stop').map((v) => v.version).join() === '1,2,3', 'another computer gets the family with the same numbers 1, 2, 3');

// product job: name, draft definition travels, saved build does not carry it
const job = F.productJob(d, { spec: 'TS-1', finish: 'US26D' });
ok(job.name === 'TestMaker_testwallstop-TS-1_WallStop_NA_v01' && (job.definition as any).family === 'test_wall_stop', 'product job: MFR_Series-Product_Part_Hand_v01 name; preview carries the draft definition');
const saved = F.productJob(d, { spec: 'TS-1' }, false);
ok(!saved.definition && !D.withDefinition(saved).definition, 'a definition family no longer builds (family editor is view only; skill scripts build, 12/14)');
F.recordBuild(job);
ok(F.familyBuilds()[0].name === job.name && !F.familyBuilds()[0].job.definition, 'built product listed for the Library (without the draft)');

writeFileSync('/tmp/obm-family-job.json', JSON.stringify({ ...job, spec: 'TS-1', definition: D.active('test_wall_stop') }));
console.log(fail ? `${fail} FAILED` : 'all family editor checks pass');
process.exit(fail ? 1 : 0);
