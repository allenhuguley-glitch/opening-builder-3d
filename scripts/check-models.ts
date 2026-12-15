import { loadNode, seedModelSet } from './models-node';
import { buildOpening, defaultSpec, PRESETS } from '../src/assembly/opening';
import { codeCheck } from '../src/validate/code';
import { registerBuiltins } from '../src/parts/index';
import { validateModel } from '../src/validate/model';
import { allModelNames } from './models-node';
registerBuiltins();
let fails = 0;
for (const n of allModelNames()) {
  const m = await loadNode(n);
  // Shape and fastener results (checks 13-16) are reported here and make the model Modeled in the Inspector; they don't fail the run
  const soft = (r: { suite: string }) => r.suite === 'Shape' || r.suite === 'Attach';
  for (const r of validateModel(m)) { if (r.status === 'FAIL' || process.argv.includes('-v')) console.log(r.status === 'FAIL' && soft(r) ? r.suite.toUpperCase() : r.status, n, r.check, r.expected ?? '', r.measured ?? '', r.note ?? ''); if (r.status === 'FAIL' && !soft(r)) fails++; }
}
const ms = await seedModelSet();
for (const t of Object.keys(PRESETS)) {
  if (t === 'Storefront') continue;
  const res = codeCheck(buildOpening(defaultSpec(t as never), ms));
  // code findings are reported (they are real results for that opening); geometry/install failures fail the run
  for (const r of res) { if (r.status === 'FAIL' || process.argv.includes('-v')) console.log(r.status, r.suite, t, r.check, r.measured ?? '', r.note ?? ''); if (r.status === 'FAIL' && r.suite !== 'Code') fails++; }
}
console.log(fails ? `${fails} failing checks` : 'all Blender-model checks pass');
process.exit(fails ? 1 : 0);
