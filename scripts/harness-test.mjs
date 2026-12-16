// Render gate step 1 self-test: the Claude Code guards in .claude/hooks/harness.mjs block what they must and let
// ordinary work through, under every tool name that reaches the models (Bash, Edit, the Mac folder tools, Dropbox).
// Runs the hook the way Claude Code does (JSON on stdin, exit 2 = blocked) against a scratch repo, so no real state.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync, execSync } from 'node:child_process';

const ROOT = path.resolve(import.meta.dirname, '..');
const HARNESS = path.join(ROOT, '.claude', 'hooks', 'harness.mjs');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'harness-test-'));
execSync('git init -q -b claude/test && git commit -q --allow-empty -m init', { cwd: tmp, env: { ...process.env, GIT_AUTHOR_NAME: 't', GIT_AUTHOR_EMAIL: 't@t', GIT_COMMITTER_NAME: 't', GIT_COMMITTER_EMAIL: 't@t' } });

const run = (mode, input = {}) => spawnSync('node', [HARNESS, mode], {
  input: JSON.stringify({ session_id: 'test', ...input }), encoding: 'utf8',
  env: { ...process.env, HARNESS_ROOT: tmp, CLAUDE_PROJECT_DIR: '' },
});
let fails = 0;
const expect = (name, mode, input, code) => {
  const r = run(mode, input);
  const ok = r.status === code;
  if (!ok) fails++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}: exit ${r.status} (want ${code})${ok ? '' : ' ' + (r.stderr || r.stdout).trim()}`);
};
const pre = (tool_name, tool_input) => ({ tool_name, tool_input });
const MAC = '/Users/x/Library/CloudStorage/Dropbox/Claude Master/Opening Builder Models';

// hooks OFF before any hook ran, ON after
const off = run('status').stdout.trim();
if (!off.startsWith('hooks OFF')) { fails++; console.log(`FAIL status before any hook: ${off}`); } else console.log('ok   status before any hook: hooks OFF');

expect('ordinary command', 'pre', pre('Bash', { command: 'npm test' }), 0);
const on = run('status').stdout.trim();
if (on !== 'hooks ON') { fails++; console.log(`FAIL status after a hook: ${on}`); } else console.log('ok   status after a hook: hooks ON');

expect('skip the gate', 'pre', pre('Bash', { command: 'git commit --no-verify -m x' }), 2);
expect('push to main', 'pre', pre('Bash', { command: 'git push origin main' }), 2);
expect('push own branch', 'pre', pre('Bash', { command: 'git push -u origin claude/topic' }), 0);
expect('merge a PR', 'pre', pre('Bash', { command: 'gh api -X PUT repos/o/r/pulls/3/merge' }), 2);
expect('delete a model', 'pre', pre('Bash', { command: 'rm models/Sargent_X_v01.glb' }), 2);
expect('edit person\'s script', 'pre', pre('Edit', { file_path: path.join(tmp, 'blender/families/dropbox/_scripts/a.py') }), 2);
expect('web before MDI', 'pre', pre('WebSearch', { query: 'sargent 8200' }), 2);

// Text a command only carries (a commit message, an echo, a heredoc) must not trip a guard (fixed 12/16)
expect('commit message names main and rm models/', 'pre', pre('Bash', { command: 'git commit -m "Never push to main; rm models/x.glb is blocked; skip -n"' }), 0);
expect('echo mentions --no-verify', 'pre', pre('Bash', { command: 'echo "do not use git commit --no-verify" && git status' }), 0);
expect('heredoc commit message', 'pre', pre('Bash', { command: "git commit -F - <<'EOF'\nRemove the phase gate; never git push origin main\nrm models/a.glb\nEOF\ngit log -1" }), 0);
expect('grep for a guard word', 'pre', pre('Bash', { command: "grep -rn 'gh pr merge' docs/ | head" }), 0);
expect('push own branch with -u and set-upstream text', 'pre', pre('Bash', { command: 'git -C /tmp/x push -u origin claude/main-cleanup' }), 0);
expect('commit -am still allowed', 'pre', pre('Bash', { command: 'git commit -am "notes"' }), 0);
// ...while the real thing is still blocked, however it is written
expect('commit -n cluster', 'pre', pre('Bash', { command: 'git commit -nm "x"' }), 2);
expect('push HEAD:main', 'pre', pre('Bash', { command: 'cd repo && git push origin HEAD:main' }), 2);
expect('force push', 'pre', pre('Bash', { command: 'git push -f origin claude/topic' }), 2);
expect('skip gate by env', 'pre', pre('Bash', { command: 'REBUILD_NOT_NEEDED=1 git commit -m x' }), 2);
expect('delete inside bash -c', 'pre', pre('Bash', { command: 'bash -c "rm -f models/Sargent_X_v01.glb"' }), 2);
expect('git rm a model', 'pre', pre('Bash', { command: 'git rm models/Sargent_X_v01.json' }), 2);
expect('mv a model', 'pre', pre('Bash', { command: 'mv models/Sargent_X_v01.glb /tmp/' }), 2);
expect('gh pr merge', 'pre', pre('Bash', { command: 'gh pr merge 12 --squash' }), 2);

// Mac folder tools (Remote Control / device tools)
expect('Mac shell: push to main', 'pre', pre('mcp__remote-devices__device_run_command', { command: 'git push origin main' }), 2);
expect('Mac shell: delete Dropbox model', 'pre', pre('mcp__remote-devices__device_run_command', { command: `rm "${MAC}/Sargent_X_v01.glb"` }), 2);
expect('Mac: delete model file', 'pre', pre('mcp__remote-devices__device_delete_file', { path: `${MAC}/Sargent_X_v01.glb` }), 2);
expect('Mac: write person\'s script', 'pre', pre('mcp__remote-devices__device_write_file', { path: `${MAC}/_scripts/a.py`, content: 'x' }), 2);
expect('Mac: read a model', 'pre', pre('mcp__remote-devices__device_read_file', { path: `${MAC}/Sargent_X_v01.json` }), 0);

// Dropbox connector
expect('Dropbox: delete model', 'pre', pre('mcp__Dropbox__delete', { path: '/Claude Master/Opening Builder Models/Sargent_X_v01.glb' }), 2);
const mv = pre('mcp__Dropbox__move', { from_path: '/Claude Master/Opening Builder Models/Sargent_X_v01.glb', to_path: '/Claude Master/Opening Builder Models/_rejected/Sargent_X_v01.glb' });
expect('Dropbox: move to _rejected without OK', 'pre', mv, 2);
run('prompt', { prompt: 'Yes, move the v01 copies to _rejected' });
expect('Dropbox: move to _rejected after OK', 'pre', mv, 0);
expect('Dropbox: move elsewhere after OK', 'pre', pre('mcp__Dropbox__move', { from_path: '/Claude Master/Opening Builder Models/Sargent_X_v01.glb', to_path: '/Claude Master/old/Sargent_X_v01.glb' }), 2);
run('prompt', { prompt: 'what next?' });
expect('Dropbox: OK lasts one message', 'pre', mv, 2);
expect('Dropbox: upload finished model', 'pre', pre('mcp__Dropbox__put_file', { path: '/Claude Master/Opening Builder Models/Sargent_X_v02.glb' }), 0);

// The matcher must route those tool names to the hook at all
const settings = JSON.parse(fs.readFileSync(path.join(ROOT, '.claude', 'settings.json'), 'utf8'));
const matcher = new RegExp(`^(${settings.hooks.PreToolUse[0].matcher})$`);
for (const t of ['Bash', 'Edit', 'WebFetch', 'mcp__remote-devices__device_delete_file', 'mcp__Dropbox__move']) {
  if (!matcher.test(t)) { fails++; console.log(`FAIL matcher misses ${t}`); }
}

fs.rmSync(tmp, { recursive: true, force: true });
console.log(fails ? `harness-test: ${fails} FAILED` : 'harness-test: all guards behave');
process.exit(fails ? 1 : 0);
