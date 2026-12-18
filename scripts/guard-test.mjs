// Guard self-test: known-bad calls are blocked, known-good calls pass.
import { check } from '../.claude/hooks/guard.mjs';
const bash = (command) => ({ tool_name: 'Bash', tool_input: { command } });
const edit = (file_path) => ({ tool_name: 'Edit', tool_input: { file_path } });
const cases = [
  ['push to main', bash('git push origin main'), true],
  ['push own branch', bash('git push -u origin claude/x'), false],
  ['force push', bash('git push --force origin claude/x'), true],
  ['--no-verify', bash('git commit --no-verify -m x'), true],
  ['commit -n', bash('git commit -n -m x'), true],
  ['normal commit', bash('git commit -m "fix main menu"'), false],
  ['gh pr merge', bash('gh pr merge 3'), true],
  ['api merge', bash('gh api -X PUT repos/o/r/pulls/3/merge'), true],
  ['rm model', bash('rm models/Sargent_X_v01.glb'), true],
  ['ls models', bash('ls models/'), false],
  ['npm test', bash('npm test'), false],
  ['edit person scripts', edit('/r/blender/families/dropbox/_scripts/a.py'), true],
  ['edit family script', edit('/r/blender/families/hinge.py'), false],
];
let fails = 0;
for (const [name, call, blocked] of cases) {
  const got = check(call) !== null;
  if (got !== blocked) { fails++; console.log(`FAIL ${name}: blocked=${got}, want ${blocked}`); } else console.log(`ok   ${name}`);
}
process.exit(fails ? 1 : 0);
