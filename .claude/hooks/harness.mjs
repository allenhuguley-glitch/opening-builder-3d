#!/usr/bin/env node
// Claude Code harness for Opening Builder 3D (docs/HARNESS.md). One script, one job per hook event:
//   session  SessionStart      one status line: branch, Inspector counts, phase gate, git hooks on
//   prompt   UserPromptSubmit  "proceed" opens the phase gate (hook 8)
//   pre      PreToolUse        guards (push to main, merge, delete models, person's scripts), phase gate (8), MDI first (6)
//   post     PostToolUse       rebuild reminder after a family script edit (9)
//   pause    (run by /phase-done) closes the phase gate until the person says proceed
//   status   prints "hooks ON" or "hooks OFF" (used by /phase-done and the git pre-commit hook)
// ROOT: HARNESS_ROOT (set by the cloud install, .claude/hooks/install-user-hooks.mjs, because cloud sessions start
// in the folder above the repo) or CLAUDE_PROJECT_DIR (the Mac, where Claude Code opens the repo itself).
// Kept quiet on purpose: it prints only when it blocks or has something new to say, so it costs few tokens.
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';

const ROOT = process.env.HARNESS_ROOT || process.env.CLAUDE_PROJECT_DIR || process.cwd();
const STATE = path.join(ROOT, '.claude', 'state');
const LOCK = path.join(STATE, 'phase-lock.json');
const mode = process.argv[2];
const sh = (c) => { try { return execSync(c, { cwd: ROOT, stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); } catch { return ''; } };
const readIn = () => { try { return JSON.parse(fs.readFileSync(0, 'utf8') || '{}'); } catch { return {}; } };
const mark = (name) => { fs.mkdirSync(STATE, { recursive: true }); fs.writeFileSync(path.join(STATE, name), new Date().toISOString()); };
const has = (name) => fs.existsSync(path.join(STATE, name));
const block = (msg) => { process.stderr.write(msg + '\n'); process.exit(2); };
const context = (event, text) => { process.stdout.write(JSON.stringify({ hookSpecificOutput: { hookEventName: event, additionalContext: text } })); process.exit(0); };
const lock = () => { try { return JSON.parse(fs.readFileSync(LOCK, 'utf8')); } catch { return null; } };
const sid = (i) => String(i.session_id || 'nosession').replace(/[^\w-]/g, '');

// "hooks ON" = a PreToolUse hook ran in the last 30 minutes (every guarded tool call stamps hooks-on).
// A Claude session whose commit is not preceded by a fresh stamp is running without the guards.
const HOOK_FRESH_MS = 30 * 60 * 1000;
const hooksOn = () => { try { return Date.now() - fs.statSync(path.join(STATE, 'hooks-on')).mtimeMs < HOOK_FRESH_MS; } catch { return false; } };
const OFF_MSG = 'hooks OFF: the Claude Code guards in .claude/settings.json are not running in this session. In a cloud session run `npm install` (it installs them for the cloud), then restart the session; see docs/HARNESS.md.';
if (mode === 'status') {
  console.log(hooksOn() ? 'hooks ON' : OFF_MSG);
  process.exit(0);
}

if (mode === 'pause') {
  if (!hooksOn()) console.log(OFF_MSG);
  fs.mkdirSync(STATE, { recursive: true });
  const next = process.argv.slice(3).join(' ') || '(next phase not named)';
  fs.writeFileSync(LOCK, JSON.stringify({ next, at: new Date().toISOString() }));
  console.log(`Phase gate closed. Next phase: ${next}. Edits, commits and builds stay locked until the person says "proceed".`);
  process.exit(0);
}

const input = mode === 'session' ? {} : readIn();

if (mode === 'session') {
  mark('hooks-on');
  const out = [];
  if (sh('git config core.hooksPath') !== '.githooks') { sh('git config core.hooksPath .githooks'); out.push('git hooks turned on (.githooks)'); }
  if (!fs.existsSync(path.join(ROOT, 'node_modules'))) out.push('run npm install first');
  else { const line = sh('npx tsx scripts/inspect-models.ts').split('\n').find((l) => l.startsWith('Inspector:')); if (line) out.push(line); }
  const branch = sh('git rev-parse --abbrev-ref HEAD');
  if (branch) out.push(`branch ${branch}${branch === 'main' ? ' (make a claude/<topic> branch before changing anything)' : ''}`);
  const L = lock();
  if (L) out.push(`PAUSED after a phase, waiting for the person to say "proceed" (next: ${L.next})`);
  console.log('Harness: ' + out.join(' | '));
  process.exit(0);
}

if (mode === 'prompt') {
  const p = String(input.prompt || '');
  // The person's OK to move old copies to _rejected must come in this message (rule: their OK each time).
  if (/\b(approve[sd]?|yes|ok(ay)?|go ahead)\b/i.test(p) && /_rejected|reject/i.test(p)) mark(`reject-ok-${sid(input)}`);
  else fs.rmSync(path.join(STATE, `reject-ok-${sid(input)}`), { force: true });
  if (lock() && /\bproceed\b/i.test(p) && !/\b(don'?t|do not|not|never)\s+proceed\b/i.test(p)) {
    const L = lock(); fs.rmSync(LOCK, { force: true });
    context('UserPromptSubmit', `Phase gate opened by the person. Next phase: ${L.next}`);
  }
  process.exit(0);
}

const tool = String(input.tool_name || '');
const ti = input.tool_input || {};
const file = String(ti.file_path || ti.notebook_path || ti.path || '');
const rel = file ? path.relative(ROOT, path.resolve(ROOT, file)).split(path.sep).join('/') : '';
const cmd = String(ti.command || '');
const EDIT = /^(Edit|Write|MultiEdit|NotebookEdit)$/;
const MDI = /\bnpm run mdi\b|scripts\/mdi-find\.ts|Master Document Index/;

const REMOTE = /^mcp__remote-devices__/;
const DROPBOX = /^mcp__.*dropbox.*__/i;
const strings = (o) => (o && typeof o === 'object' ? Object.values(o).flatMap(strings) : typeof o === 'string' ? [o] : []);
const MODEL_PATH = /Opening Builder Models|(^|\/)models\/[^\s]*\.(glb|json|blend)\b/;

if (mode === 'pre') {
  mark('hooks-on');
  // ---- guards (always on) ----
  // The Mac folder tools (mcp__remote-devices__*) and Dropbox tools reach the same models under other tool names.
  if (REMOTE.test(tool) || DROPBOX.test(tool)) {
    const vals = strings(ti);
    const verb = tool.split('__').pop();
    if (vals.some((v) => /dropbox\/_scripts\/|Opening Builder Models\/_scripts\//.test(v)) && /write|edit|create|put|upload|move|delete|remove|rename/i.test(verb))
      block("Blocked: _scripts/ holds the person's own build scripts. Change the skill script in blender/families/ instead.");
    if (/delete|remove|trash|unlink/i.test(verb) && vals.some((v) => MODEL_PATH.test(v)))
      block("Blocked: models and their Dropbox copies are never deleted. Failing models go to models/QUARANTINE.json; Dropbox copies move to _rejected with the person's OK.");
    if (/move|rename/i.test(verb) && vals.some((v) => MODEL_PATH.test(v))) {
      const toRejected = vals.some((v) => /\/_rejected(\/|$)/.test(v));
      if (!toRejected || !has(`reject-ok-${sid(input)}`))
        block("Blocked: moving a model needs the person's OK each time, and only into _rejected. Ask the person; their message must approve moving it to _rejected.");
    }
  }
  const shellLike = tool === 'Bash' || (REMOTE.test(tool) && typeof ti.command === 'string');
  if (shellLike) {
    if (/\bgit\s+push\b/.test(cmd)) {
      if (/\b(main|master)\b/.test(cmd.replace(/claude\/\S+/g, '')) || (!/\bpush\s+\S+\s+\S+/.test(cmd) && sh('git rev-parse --abbrev-ref HEAD') === 'main'))
        block('Blocked: never push to main. Push a claude/<topic> branch and open a draft PR; only the person merges.');
      if (/\s(--force(?!-with-lease)|-f)(\s|$)/.test(cmd)) block('Blocked: no plain force-push. Use --force-with-lease only on your own branch.');
    }
    if (/\bgit\s+commit\b[^|;&]*(--no-verify|\s-n\b)|REBUILD_NOT_NEEDED=1/.test(cmd)) block('Blocked: the pre-commit release gate (Inspector + rebuild check) may only be skipped by the person.');
    if (/\bgh\s+pr\s+merge\b|\bgh\s+api\b[^|;&]*\/pulls\/\d+\/merge\b/.test(cmd)) block('Blocked: only the person merges pull requests.');
    if (/\b(rm|unlink|trash|git\s+rm)\b[^|;&]*\bmodels\//i.test(cmd) || /\bmv\b[^|;&]*\bmodels\/\S+\.(glb|json|blend)\b/i.test(cmd))
      block("Blocked: never delete or move a model without the person's approval. Add a failing model to models/QUARANTINE.json instead.");
  }
  if (EDIT.test(tool) && rel.startsWith('blender/families/dropbox/_scripts/'))
    block("Blocked: blender/families/dropbox/_scripts/ holds unchanged copies of the person's scripts. Change the skill script in blender/families/ instead.");

  // ---- hook 8: phase gate ----
  const L = lock();
  if (L) {
    const changes = EDIT.test(tool) || (tool === 'Bash' && /\bgit\s+(commit|push|add|merge|rebase|reset|cherry-pick|stash)\b|\bnpm\s+run\s+models\b|build_part\.py|build_seed_models\.py|\bblender\b|(^|[;&|]\s*)(rm|mv|cp)\s/.test(cmd));
    if (changes) block(`Paused after a phase: waiting for the person to say "proceed" (next: ${L.next}). Reading, tests and the Inspector are still allowed. Tell the person what the next phase is and stop.`);
  }

  // ---- hook 6: MDI first ----
  if (/^(WebSearch|WebFetch)$/.test(tool) && !has(`mdi-${sid(input)}`))
    block('MDI first (rule): run `npm run mdi -- <maker> <terms>` before searching or fetching the web. It checks docs/DOCUMENT-NOTES.md and the Master Document Index together. Use the web only when neither has the document, and record which source you used.');
  if (tool === 'Bash' && MDI.test(cmd)) mark(`mdi-${sid(input)}`);
  process.exit(0);
}

if (mode === 'post') {
  mark('hooks-on');
  // hook 9: a family script changed, so its models must be rebuilt (and re-rendered) before the commit
  if (EDIT.test(tool) && /^blender\/.*\.py$/.test(rel) && !rel.includes('/dropbox/_scripts/')) {
    const key = `edit-${sid(input)}-${rel.replace(/\W/g, '_')}`;
    if (!has(key)) {
      mark(key);
      context('PostToolUse', `${rel} changed: rebuild the models it builds (python3 blender/build_part.py, or npm run models), re-render them, run npm run inspect, and stage the rebuilt models/*.glb + *.json with the script. The pre-commit hook blocks a commit that has the script without them.`);
    }
  }
  process.exit(0);
}
process.exit(0);
