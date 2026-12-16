#!/usr/bin/env node
// Claude Code harness for Opening Builder 3D (docs/HARNESS.md). One script, one job per hook event:
//   session  SessionStart      turns the git pre-commit gate on; one line: branch (warns on main)
//   prompt   UserPromptSubmit  notes the person's OK to move a model copy into _rejected (lasts one message)
//   pre      PreToolUse        guards: push to main, force-push, merge, skip the pre-commit gate, delete/move models,
//                              the person's _scripts/; MDI before the web (hook 6)
//   post     PostToolUse       rebuild reminder after a family script edit (hook 9)
//   status   prints "hooks ON" or "hooks OFF" (used by the git pre-commit hook)
// Shell commands are parsed into words first, so text inside a commit message, an echo or a heredoc never trips a
// guard; only the command's real program and arguments are checked.
// ROOT: HARNESS_ROOT (set by .claude/hooks/install-user-hooks.mjs for cloud sessions) or CLAUDE_PROJECT_DIR (the Mac).
// Kept quiet on purpose: it prints only when it blocks or has something to say.
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';

const ROOT = process.env.HARNESS_ROOT || process.env.CLAUDE_PROJECT_DIR || process.cwd();
const STATE = path.join(ROOT, '.claude', 'state');
const mode = process.argv[2];
const sh = (c) => { try { return execSync(c, { cwd: ROOT, stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); } catch { return ''; } };
const readIn = () => { try { return JSON.parse(fs.readFileSync(0, 'utf8') || '{}'); } catch { return {}; } };
const mark = (name) => { fs.mkdirSync(STATE, { recursive: true }); fs.writeFileSync(path.join(STATE, name), new Date().toISOString()); };
const has = (name) => fs.existsSync(path.join(STATE, name));
const block = (msg) => { process.stderr.write(msg + '\n'); process.exit(2); };
const context = (event, text) => { process.stdout.write(JSON.stringify({ hookSpecificOutput: { hookEventName: event, additionalContext: text } })); process.exit(0); };
const sid = (i) => String(i.session_id || 'nosession').replace(/[^\w-]/g, '');

// "hooks ON" = a hook ran in the last 30 minutes (every guarded tool call stamps hooks-on).
const HOOK_FRESH_MS = 30 * 60 * 1000;
const hooksOn = () => { try { return Date.now() - fs.statSync(path.join(STATE, 'hooks-on')).mtimeMs < HOOK_FRESH_MS; } catch { return false; } };
const OFF_MSG = 'hooks OFF: the Claude Code guards in .claude/settings.json are not running in this session. Open Claude Code in the repo folder (Mac), or in a cloud session run `npm install` and start a new session; see docs/HARNESS.md.';
if (mode === 'status') {
  console.log(hooksOn() ? 'hooks ON' : OFF_MSG);
  process.exit(0);
}

const input = mode === 'session' ? {} : readIn();

if (mode === 'session') {
  mark('hooks-on');
  const out = [];
  if (sh('git config core.hooksPath') !== '.githooks') { sh('git config core.hooksPath .githooks'); out.push('git hooks turned on (.githooks)'); }
  if (!fs.existsSync(path.join(ROOT, 'node_modules'))) out.push('run npm install first');
  const branch = sh('git rev-parse --abbrev-ref HEAD');
  if (branch) out.push(`branch ${branch}${branch === 'main' ? ' (make a claude/<topic> branch before changing anything)' : ''}`);
  console.log('Harness: ' + out.join(' | '));
  process.exit(0);
}

if (mode === 'prompt') {
  const p = String(input.prompt || '');
  // The person's OK to move old copies to _rejected must come in this message (rule: their OK each time).
  if (/\b(approve[sd]?|yes|ok(ay)?|go ahead)\b/i.test(p) && /_rejected|reject/i.test(p)) mark(`reject-ok-${sid(input)}`);
  else fs.rmSync(path.join(STATE, `reject-ok-${sid(input)}`), { force: true });
  process.exit(0);
}

// ---- shell parsing: a command line -> simple commands, each a list of words (quotes removed, heredoc bodies and
// comments dropped). Not a full shell; enough to tell a program and its arguments from text it carries.
export function parseShell(src) {
  const cmds = []; let words = []; let w = ''; let inWord = false; const heredocs = [];
  const endWord = () => { if (inWord) { words.push(w); w = ''; inWord = false; } };
  const endCmd = () => { endWord(); if (words.length) cmds.push(words); words = []; };
  for (let i = 0; i < src.length; i++) {
    const c = src[i];
    if (c === '\\' && i + 1 < src.length) { if (src[i + 1] !== '\n') { w += src[i + 1]; inWord = true; } i++; continue; }
    if (c === "'") { const j = src.indexOf("'", i + 1); const e = j < 0 ? src.length : j; w += src.slice(i + 1, e); inWord = true; i = e; continue; }
    if (c === '"') {
      let j = i + 1; let s = '';
      while (j < src.length && src[j] !== '"') { if (src[j] === '\\' && j + 1 < src.length) { s += src[j + 1]; j += 2; } else s += src[j++]; }
      w += s; inWord = true; i = j; continue;
    }
    if (c === '#' && !inWord) { while (i < src.length && src[i] !== '\n') i++; i--; continue; }
    if (c === '<' && src[i + 1] === '<' && src[i + 2] !== '<') {
      endWord(); let j = i + 2; if (src[j] === '-') j++;
      while (src[j] === ' ') j++;
      const m = /^(['"]?)([A-Za-z_][\w-]*)\1/.exec(src.slice(j));
      if (m) { heredocs.push(m[2]); i = j + m[0].length - 1; continue; }
    }
    if (c === '\n') {
      endCmd();
      while (heredocs.length) {             // skip each pending heredoc body up to its end word
        const tag = heredocs.shift(); let k = i + 1;
        for (;;) { const nl = src.indexOf('\n', k); const line = src.slice(k, nl < 0 ? src.length : nl);
          if (line.trim() === tag || nl < 0) { i = nl < 0 ? src.length : nl; break; } k = nl + 1; }
      }
      continue;
    }
    if (c === ';' || c === '&' || c === '|' || c === '(' || c === ')' || c === '`') { endCmd(); continue; }
    if (c === '$' && src[i + 1] === '(') { endCmd(); i++; continue; }
    if (c === ' ' || c === '\t') { endWord(); continue; }
    w += c; inWord = true;
  }
  endCmd();
  return cmds;
}
// Strip what runs in front of the real program: VAR=value, env, sudo, command, time, nohup, xargs; and look inside
// `bash -c "..."`. Returns { env: [...assignments], argv: [...] } per simple command.
export function commands(src, depth = 0) {
  const out = [];
  for (let argv of parseShell(src)) {
    const env = [];
    for (;;) {
      if (/^[A-Za-z_]\w*=/.test(argv[0] || '')) { env.push(argv.shift()); continue; }
      if (['env', 'sudo', 'command', 'time', 'nohup', 'exec', 'xargs'].includes(argv[0])) { argv.shift(); while (/^-/.test(argv[0] || '')) argv.shift(); continue; }
      break;
    }
    if (!argv.length) { if (env.length) out.push({ env, argv }); continue; }
    if (['bash', 'sh', 'zsh'].includes(path.basename(argv[0])) && argv.includes('-c') && depth < 3) {
      const s = argv[argv.indexOf('-c') + 1]; if (s) out.push(...commands(s, depth + 1)); continue;
    }
    if (argv[0] === 'export') { out.push({ env: argv.slice(1), argv: [] }); continue; }
    out.push({ env, argv });
  }
  return out;
}

const MODEL_FILE = /(^|\/)models\/\S+\.(glb|json|blend)$/;
const MODEL_PATH = /Opening Builder Models|(^|\/)models\/[^\s]*\.(glb|json|blend)\b/;
const MODELS_ANY = /(^|\/)models\/|^(\.\/)?models\/?$|Opening Builder Models/i;
const isMainRef = (r) => /^(\+?)(refs\/heads\/)?(main|master)$/.test(r) || /:(refs\/heads\/)?(main|master)$/.test(r);

// One simple command -> a block message, or ''.
function shellGuard({ env, argv }) {
  if (env.some((e) => /^REBUILD_NOT_NEEDED=/.test(e))) return 'Blocked: the pre-commit release gate (Inspector + rebuild check) may only be skipped by the person.';
  if (!argv.length) return '';
  const prog = path.basename(argv[0]);
  if (prog === 'git') {
    let i = 1; let cwd = ROOT;
    while (i < argv.length && argv[i].startsWith('-')) { if (argv[i] === '-C') cwd = path.resolve(ROOT, argv[i + 1] || '.'); if (['-C', '-c', '--git-dir', '--work-tree'].includes(argv[i])) i++; i++; }
    const sub = argv[i]; const rest = argv.slice(i + 1);
    if (sub === 'commit') {
      const SKIP = 'Blocked: the pre-commit release gate (Inspector + rebuild check) may only be skipped by the person.';
      const VALUE = new Set(['-m', '-F', '-c', '-C', '-t', '--message', '--file', '--author', '--date', '--template', '--reuse-message', '--reedit-message', '--fixup', '--squash', '--trailer']);
      for (let k = 0; k < rest.length; k++) {
        const a = rest[k];
        if (a === '--') break;
        if (a === '--no-verify') return SKIP;
        if (VALUE.has(a)) { k++; continue; }
        if (/^-[^-]/.test(a)) {                 // a cluster of short flags, e.g. -am or -nm: stop at a flag that takes a value
          for (const ch of a.slice(1)) { if (ch === 'n') return SKIP; if ('mFcCt'.includes(ch)) { if (a.endsWith(ch)) k++; break; } }
        }
      }
    }
    if (sub === 'push') {
      const pos = []; let force = false;
      for (let k = 0; k < rest.length; k++) {
        const a = rest[k];
        if (a === '--force' || /^-[a-zA-Z]*f[a-zA-Z]*$/.test(a)) force = true;
        else if (['-o', '--push-option', '--repo', '--receive-pack', '--exec'].includes(a)) k++;
        else if (!a.startsWith('-')) pos.push(a);
      }
      const refs = pos.slice(1);
      let branch = ''; try { branch = execSync('git rev-parse --abbrev-ref HEAD', { cwd, stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); } catch { /* not a repo */ }
      if (refs.some(isMainRef) || (!refs.length && /^(main|master)$/.test(branch)) || refs.some((r) => /^(HEAD)?$/.test(r) && /^(main|master)$/.test(branch)))
        return 'Blocked: never push to main. Push a claude/<topic> branch and open a draft PR; only the person merges.';
      if (force || refs.some((r) => r.startsWith('+'))) return 'Blocked: no plain force-push. Use --force-with-lease only on your own branch.';
    }
    if (sub === 'rm' && rest.some((a) => MODELS_ANY.test(a))) return "Blocked: never delete or move a model without the person's approval. Add a failing model to models/QUARANTINE.json instead.";
    if (sub === 'mv' && rest.some((a) => MODEL_FILE.test(a))) return "Blocked: never delete or move a model without the person's approval. Add a failing model to models/QUARANTINE.json instead.";
    return '';
  }
  if (prog === 'gh') {
    if (argv[1] === 'pr' && argv[2] === 'merge') return 'Blocked: only the person merges pull requests.';
    if (argv[1] === 'api' && argv.slice(2).some((a) => /(^|\/)pulls\/\d+\/merge$/.test(a))) return 'Blocked: only the person merges pull requests.';
    return '';
  }
  if (['rm', 'unlink', 'trash', 'shred', 'rmdir'].includes(prog) && argv.slice(1).some((a) => !a.startsWith('-') && MODELS_ANY.test(a)))
    return "Blocked: never delete or move a model without the person's approval. Add a failing model to models/QUARANTINE.json instead.";
  if (prog === 'mv' && argv.slice(1).some((a) => !a.startsWith('-') && (MODEL_PATH.test(a) || MODELS_ANY.test(a) && /\.(glb|json|blend)$/i.test(a))))
    return "Blocked: never delete or move a model without the person's approval. Add a failing model to models/QUARANTINE.json instead.";
  if (prog === 'find' && argv.includes('-delete') && argv.slice(1).some((a) => MODELS_ANY.test(a)))
    return "Blocked: never delete a model without the person's approval.";
  return '';
}

const tool = String(input.tool_name || '');
const ti = input.tool_input || {};
const file = String(ti.file_path || ti.notebook_path || ti.path || '');
const rel = file ? path.relative(ROOT, path.resolve(ROOT, file)).split(path.sep).join('/') : '';
const cmd = String(ti.command || '');
const EDIT = /^(Edit|Write|MultiEdit|NotebookEdit)$/;
const REMOTE = /^mcp__remote-devices__/;
const DROPBOX = /^mcp__.*dropbox.*__/i;
const strings = (o) => (o && typeof o === 'object' ? Object.values(o).flatMap(strings) : typeof o === 'string' ? [o] : []);

if (mode === 'pre') {
  mark('hooks-on');
  // The Mac folder tools (mcp__remote-devices__*) and Dropbox tools reach the same models under other tool names.
  if ((REMOTE.test(tool) || DROPBOX.test(tool)) && typeof ti.command !== 'string') {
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
    for (const c of commands(cmd)) { const msg = shellGuard(c); if (msg) block(msg); }
    if (commands(cmd).some((c) => c.argv.some((a) => /dropbox\/_scripts\/|Opening Builder Models\/_scripts\//.test(a))
      && ['rm', 'mv', 'cp', 'tee', 'sed', 'unlink', 'truncate'].includes(path.basename(c.argv[0] || ''))))
      block("Blocked: _scripts/ holds the person's own build scripts. Change the skill script in blender/families/ instead.");
  }
  if (EDIT.test(tool) && rel.startsWith('blender/families/dropbox/_scripts/'))
    block("Blocked: blender/families/dropbox/_scripts/ holds unchanged copies of the person's scripts. Change the skill script in blender/families/ instead.");

  // ---- hook 6: MDI first ----
  if (/^(WebSearch|WebFetch)$/.test(tool) && !has(`mdi-${sid(input)}`))
    block('MDI first (rule): run `npm run mdi -- <maker> <terms>` before searching or fetching the web. It checks docs/DOCUMENT-NOTES.md and the Master Document Index together. Use the web only when neither has the document, and record which source you used.');
  if (tool === 'Bash' && commands(cmd).some((c) => (c.argv[0] === 'npm' && c.argv[1] === 'run' && c.argv[2] === 'mdi') || c.argv.some((a) => /scripts\/mdi-find\.ts$/.test(a)))) mark(`mdi-${sid(input)}`);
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
