import { registerBuiltins } from '../src/parts/index';
import { allParts } from '../src/core/registry';
import { validatePartScale } from '../src/validate/scale';
import { validatePartMesh } from '../src/validate/mesh';
import { buildOpening, defaultSpec, PRESETS } from '../src/assembly/opening';
import { codeCheck } from '../src/validate/code';
import type { Result } from '../src/validate/types';

registerBuiltins();
const all: Result[] = [];
for (const d of allParts()) all.push(...validatePartScale(d), ...validatePartMesh(d));
for (const t of Object.keys(PRESETS)) {
  if (t === 'Storefront') continue;
  const asm = buildOpening(defaultSpec(t as never));
  all.push(...codeCheck(asm));
}
const fails = all.filter((r) => r.status === 'FAIL');
const counts = all.reduce((a, r) => ((a[r.status] = (a[r.status] ?? 0) + 1), a), {} as Record<string, number>);
for (const r of all) if (r.status === 'FAIL' || process.argv.includes('-v')) console.log(`${r.status.padEnd(4)} ${r.suite.padEnd(7)} ${r.subject.padEnd(32)} ${r.check} | exp ${r.expected ?? ''} | got ${r.measured ?? ''} ${r.note ?? ''}`);
console.log(counts);
process.exit(fails.length ? 1 : 0);
