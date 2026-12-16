#!/usr/bin/env node
// Render gate step 1 (12/16): turn the repo's Claude Code guards on in cloud sessions.
//
// Why: a cloud (claude.ai project) session starts Claude Code in the folder ABOVE the repo (/home/claude), so the
// repo's .claude/settings.json is never loaded and none of the hooks run. On the Mac, Claude Code opens the repo
// itself and loads them, so this does nothing there (it would run every hook twice).
//
// What: copies the hooks and the deny rules of .claude/settings.json into the user settings (~/.claude/settings.json),
// with absolute paths and HARNESS_ROOT set to this repo. Safe to run again: earlier copies are replaced.
// Runs from `npm install` (package.json "prepare"), which first turns on the git hooks on every machine. Hooks load when a session starts, so a session that ran
// `npm install` itself sees them from its next start; the environment's setup script can run `npm install` first.
//
//   node .claude/hooks/install-user-hooks.mjs            cloud only (CLAUDE_CODE_REMOTE set)
//   node .claude/hooks/install-user-hooks.mjs --force    any machine
//   node .claude/hooks/install-user-hooks.mjs --dry-run  print the merged settings, write nothing
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execSync } from 'node:child_process';

process.on('uncaughtException', (e) => { console.warn(`install-user-hooks: skipped (${e.message})`); process.exit(0); });
const args = new Set(process.argv.slice(2));
const ROOT = path.resolve(import.meta.dirname, '..', '..');
// Every machine: the git pre-commit release gate (.githooks) on. A failure never stops npm install.
try { execSync('git config core.hooksPath .githooks', { cwd: ROOT, stdio: 'ignore' }); } catch { /* not a git checkout */ }
const cloud = !!process.env.CLAUDE_CODE_REMOTE && process.env.CLAUDE_CODE_REMOTE !== 'false';
if (!cloud && !args.has('--force') && !args.has('--dry-run')) process.exit(0);

const home = process.env.CLAUDE_CONFIG_DIR || path.join(os.homedir(), '.claude');
const userFile = path.join(home, 'settings.json');
// The repo opened directly as the project: its own settings already load, nothing to do.
if (path.resolve(home, '..') === ROOT) process.exit(0);

const repo = JSON.parse(fs.readFileSync(path.join(ROOT, '.claude', 'settings.json'), 'utf8'));
let user = {};
try { user = JSON.parse(fs.readFileSync(userFile, 'utf8')); } catch { /* no user settings yet */ }

const TAG = 'opening-builder-3d harness';
const harness = path.join(ROOT, '.claude', 'hooks', 'harness.mjs');
const abs = (cmd) => cmd.replace(/node\s+"\$CLAUDE_PROJECT_DIR\/\.claude\/hooks\/harness\.mjs"/g,
  `HARNESS_ROOT=${JSON.stringify(ROOT)} node ${JSON.stringify(harness)}`) + ` # ${TAG}`;
const ours = (h) => String(h?.command || '').includes(TAG);

user.hooks ??= {};
for (const [event, groups] of Object.entries(repo.hooks || {})) {
  const kept = (user.hooks[event] || [])
    .map((g) => ({ ...g, hooks: (g.hooks || []).filter((h) => !ours(h)) }))
    .filter((g) => g.hooks.length);
  const added = groups.map((g) => ({ ...g, hooks: g.hooks.map((h) => ({ ...h, command: abs(h.command) })) }));
  user.hooks[event] = [...kept, ...added];
}

// Deny rules: Bash rules as they are; file rules made absolute ("//abs/path" in settings syntax).
const deny = (repo.permissions?.deny || []).map((r) =>
  r.replace(/^(Edit|Write|Read)\((?!\/)(.*)\)$/, (_, t, p) => `${t}(/${path.join(ROOT, p)})`));
user.permissions ??= {};
user.permissions.deny = [...new Set([...(user.permissions.deny || []), ...deny])];

const out = JSON.stringify(user, null, 2) + '\n';
if (args.has('--dry-run')) { process.stdout.write(out); process.exit(0); }
fs.mkdirSync(home, { recursive: true });
fs.writeFileSync(userFile, out);
console.log(`Claude Code guards installed for this cloud session in ${userFile} (repo ${ROOT}). They load when the next session starts.`);
