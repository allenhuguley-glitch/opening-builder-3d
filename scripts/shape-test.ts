// Checks 13 and 14 must catch the lever problems of 12/15: the old L lever (v01, outline off the catalog p.11
// drawing, 174° fold) fails both; the rebuilt L (v02) passes both. Guardrail: fix the model, never this test.
import path from 'node:path';
import { loadNode } from './models-node';
import { shapeChecks } from '../src/validate/shape';
let pass = 0, fail = 0;
const ok = (c: boolean, m: string) => { if (c) pass++; else fail++; console.log(`${c ? 'ok  ' : 'FAIL'} ${m}`); };
const REJ = path.join(import.meta.dirname, 'fixtures'); // the old v01, kept only as this test's bad example
const old = shapeChecks(await loadNode('Sargent_LNL_Lever_RH_v01', REJ));
ok(old.some((r) => r.check === 'Plan outline vs drawing' && r.status === 'FAIL'), 'L v01: outline off the p.11 drawing is caught');
ok(old.some((r) => /^Surface evenness/.test(r.check) && r.status === 'FAIL'), 'L v01: fold is caught');
const nw = shapeChecks(await loadNode('Sargent_LNL_Lever_RH_v02'));
ok(nw.length === 2 && nw.every((r) => r.status === 'PASS'), 'L v02: outline and surface pass');
console.log(`shape checks: ${pass} pass, ${fail} fail`);
if (fail) process.exit(1);
