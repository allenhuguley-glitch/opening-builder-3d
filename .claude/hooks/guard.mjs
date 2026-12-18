// Lean guard: one PreToolUse hook. Reads the tool call as JSON on stdin; exit 2 blocks it and
// prints the reason to Claude. Add a rule only after a real mistake. Self-test: scripts/guard-test.mjs
import { readFileSync } from 'node:fs';

export const RULES = [
  [/git\s+push\b[^|;&]*\b(main|master)\b/, 'Never push to main. Push a claude/<topic> branch and open a draft PR.'],
  [/git\s+push\b[^|;&]*(--force\b|\s-f\b)/, 'No force-push. Merge instead.'],
  [/--no-verify|\bgit\s+commit\b[^|;&]*\s-n\b|REBUILD_NOT_NEEDED=/, 'Do not skip the pre-commit gate.'],
  [/gh\s+pr\s+merge|pulls\/\d+\/merge/, 'Never merge. The person merges.'],
  [/\b(rm|mv|git\s+rm)\b[^|;&]*\bmodels\//, 'Never delete or move a model. Add it to models/QUARANTINE.json (the person approves removal).'],
];
export const PROTECTED = /blender\/families\/dropbox\/_scripts\//;

export function check(call) {
  const cmd = call.tool_input?.command ?? '';
  const file = call.tool_input?.file_path ?? '';
  for (const [re, why] of RULES) if (re.test(cmd)) return why;
  if (PROTECTED.test(file) || (PROTECTED.test(cmd) && /\b(rm|mv|cp|sed|tee)\b|>/.test(cmd)))
    return "These are the person's scripts. Edit the skill scripts in blender/families/ instead.";
  return null;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  let call = {};
  try { call = JSON.parse(readFileSync(0, 'utf8')); } catch { process.exit(0); }
  const why = check(call);
  if (why) { console.error(`BLOCKED: ${why}`); process.exit(2); }
}
