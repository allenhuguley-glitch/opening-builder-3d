/** Proves the validators catch mistakes: each case must FAIL the named check. */
import { registerBuiltins } from '../src/parts/index';
import { buildOpening, defaultSpec } from '../src/assembly/opening';
import { codeCheck } from '../src/validate/code';
import { validatePartScale } from '../src/validate/scale';
import { McKinneyTA2714 } from '../src/parts/hinge_mckinney_ta2714';
import { inch } from '../src/core/units';

registerBuiltins();
let bad = 0;
function expectFail(name: string, results: { check: string; status: string }[], match: RegExp) {
  const hit = results.find((r) => match.test(r.check) && r.status === 'FAIL');
  console.log(`${hit ? 'ok  ' : 'MISS'} ${name}`);
  if (!hit) bad++;
}
{ const s = defaultSpec('Interior office'); s.nominalWidth = 32; expectFail('32" opening fails clear width', codeCheck(buildOpening(s)), /Clear width/); }
{ const s = defaultSpec('Interior office'); s.wallThickness = 6; expectFail('6" wall fails 5-3/4" jamb', codeCheck(buildOpening(s)), /Jamb depth/); }
{ const s = defaultSpec('Interior office'); s.nominalHeight = 78; expectFail('78" frame fails clear height', codeCheck(buildOpening(s)), /Clear height/); }
{ const s = defaultSpec('Exterior'); s.exit = null; expectFail('missing panic hardware', codeCheck(buildOpening(s)), /Panic hardware/); }
{ const s = defaultSpec('Stairwell'); s.closer = false; expectFail('fire door without closer', codeCheck(buildOpening(s)), /Self-closing/); }
{
  const a = buildOpening(defaultSpec('Interior office'));
  const lock = a.parts.find((p) => p.role === 'lock')!.built.root; lock.position.y += inch(10);
  expectFail('lever moved 10" up fails height', codeCheck(a), /Lever .* height/);
}
{
  const a = buildOpening(defaultSpec('Interior office'));
  const lock = a.parts.find((p) => p.role === 'lock')!.built.root; lock.position.z -= inch(0.5);
  expectFail('lock set 1/2" toward push face hits the stop', codeCheck(a), /interference/);
}
{
  const broken = { ...McKinneyTA2714, build: (p: never) => { const b = McKinneyTA2714.build(p); b.root.getObjectByName('leaf_door_plate')!.scale.y = 1.02; return b; } };
  expectFail('hinge leaf 2% oversize fails scale', validatePartScale(broken as never), /Leaf height/);
}
console.log(bad ? `${bad} validator self-tests missed` : 'all validator self-tests caught the error');
process.exit(bad ? 1 : 0);
