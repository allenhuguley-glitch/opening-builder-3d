/** Export for Opening Builder: line mapping and the tab's anchor conventions (hwmesh layout) */
import * as fs from 'node:fs';
import * as zlib from 'node:zlib';
import { loadNode } from './models-node';
import { RULES, buildPack, sizePair } from '../src/export/obpack';
let fails = 0; const ok = (c: boolean, m: string) => { if (!c) { fails++; console.log('FAIL', m); } };
const models: Record<string, Awaited<ReturnType<typeof loadNode>>> = {};
for (const r of RULES) models[r.model] ??= await loadNode(r.model);
const sched = [
  { mfr: 'MCK', cat: 'TA2714 4-1/2 X 4-1/2' }, { mfr: 'MCK', cat: 'TA2714 5 X 4-1/2 NRP' }, { mfr: 'SAR', cat: '12-8813 ETL' },
  { mfr: 'SAR', cat: 'PE8813 ETL' }, { mfr: 'SAR', cat: 'HC8810' }, { mfr: 'SAR', cat: '351 CPS' }, { mfr: 'ROC', cat: 'K1050 10 X 34' }, { mfr: 'PEM', cat: '171A 36' },
  { mfr: 'MCK', cat: 'TA2714 4-1/2" X 4-1/2" QC12' }, { mfr: 'MCK', cat: 'T4A3786 5 X 4-1/2' }, { mfr: 'MCK', cat: 'TA2772 4-1/2 X 4-1/2' },
  { mfr: 'MCK', cat: 'MPB68' }, { mfr: 'PEM', cat: 'CFM83HD1' }, { mfr: 'PEM', cat: 'CFM83SLF-HD1' },
  { mfr: 'SAR', cat: '281 CPS EN' }, { mfr: 'SAR', cat: '351 CPSH' }, { mfr: 'CR', cat: 'DC8210 689' }, { mfr: 'CR', cat: 'DC8210 688F77' }];
const { pack } = buildPack({ project: 't', models, schedule: sched });
const L = pack.lines as Record<string, string>;
ok(L['MCK|TA2714 4-1/2 X 4-1/2'] === 'MCK-TA2714-450x450', 'hinge 4-1/2 mapped');
ok(L['MCK|TA2714 5 X 4-1/2 NRP'] === 'MCK-TA2714-500x450', '5 x 4-1/2 hinge mapped');
ok(L['MCK|TA2714 4-1/2" X 4-1/2" QC12'] === 'MCK-TA2714QC12-450x450' && L['MCK|T4A3786 5 X 4-1/2'] === 'MCK-T4A3786-500x450', 'electric and heavy weight hinges mapped');
ok(!L['MCK|TA2772 4-1/2 X 4-1/2'] && !L['MCK|MPB68'], 'half surface hinge and unsized 5 in hinge keep the built-in shape');
ok(L['PEM|CFM83HD1'] === 'PEM-CFM83HD1' && !L['PEM|CFM83SLF-HD1'], 'continuous hinge: HD1 only');
ok(L['SAR|12-8813 ETL'] === 'SAR-8800' && !L['SAR|PE8813 ETL'], 'exit devices mapped (PE8800 removed for remodeling)');
ok(!L['SAR|HC8810'], 'HC8810 not mapped');
ok(L['SAR|351 CPS'] === 'SAR-351CPS' && L['SAR|281 CPS EN'] === 'SAR-281CPS' && L['CR|DC8210 689'] === 'CR-DC8210', 'closers mapped');
ok(!L['SAR|351 CPSH'] && !L['CR|DC8210 688F77'], 'closer with another arm keeps the built-in shape');
for (const id of ['SAR-351CPS', 'SAR-281CPS', 'CR-DC8210']) {
  const c = (pack.products as Record<string, { set: Record<string, object> & { ref: { P: number; btd: number; pivot: number[]; elbow: number[] } } }>)[id].set, f = c.ref;
  ok(['body', 'arm', 'fore', 'shoe'].every((g) => Object.keys(c[g]).length > 0), `${id} has body, arm, forearm and shoe`);
  ok(f.elbow[0] > 8 && f.pivot[0] < 0 && f.pivot[1] > f.elbow[1] && f.elbow[1] > 0 && f.btd > 0.5 && f.btd < 2.2 && f.P > 2 && f.P < 2.4, `${id} linkage: elbow toward the lock, shoe pivot out past it, bracket above the cover ${JSON.stringify(f)}`);
}
ok(L['ROC|K1050 10 X 34'] === 'ROC-K1050' && L['PEM|171A 36'] === 'PEM-171A', 'plate and threshold mapped');
ok(JSON.stringify(sizePair('TA2714 4-1/2 X 4-1/2')) === '[4.5,4.5]' && JSON.stringify(sizePair('5 x 4.5')) === '[5,4.5]', 'sizePair');
const man = Object.fromEntries((pack.manifest as { id: string; bbox: { min: number[]; max: number[] } }[]).map((r) => [r.id, r.bbox]));
const near = (a: number, b: number, t: number) => Math.abs(a - b) <= t;
const th = man['PEM-171A']; ok(near(th.min[2], -2.5, 0.01) && near(th.max[2], 2.5, 0.01) && th.min[1] > -0.01, 'fit box of the threshold is the whole extrusion, screws left out');
const h = man['MCK-TA2714-450x450']; ok(near(h.max[0], 2.25, 0.02) && h.min[0] > -0.4 && near(h.max[1] - h.min[1], 4.77, 0.05), 'hinge folded toward +x, pin at x=0');
const k = man['ROC-K1050']; ok(near(k.min[1], 0, 1e-3) && near(k.max[1], 10, 0.01) && near(k.max[0], 17, 0.01) && near(k.min[2], 0, 1e-3), 'kick plate bottom edge centred, back face z=0');
for (const id of ['SAR-8800']) { const e = man[id]; ok(e.min[0] < -30 && e.max[0] > 1.5 && e.max[0] < 3.1 && near(e.min[2], 0, 0.01), `${id} rail toward -x, latch +x (8800 includes its 649 strike to x 2.95), door face z=0`); }
// the committed library is what the Opening Builder downloads: it must hold today's models
const lib = JSON.parse(zlib.gunzipSync(fs.readFileSync('reference/opening-builder/library.hwpack')).toString());
const fresh = buildPack({ project: 'model library', models }).pack;
for (const k of ['rules', 'manifest', 'products'] as const) ok(JSON.stringify(lib[k]) === JSON.stringify(JSON.parse(JSON.stringify(fresh[k]))), `library.hwpack ${k} out of date: run npm run ob-library`);
console.log(fails ? `${fails} failing pack checks` : 'all Opening Builder pack checks pass'); process.exit(fails ? 1 : 0);
