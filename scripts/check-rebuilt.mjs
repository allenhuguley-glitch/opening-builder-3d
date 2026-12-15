// Hook 9 (git pre-commit): a commit that changes a family skill script must also carry the models that script
// builds, rebuilt (models/<name>.glb + .json). Helper scripts count for every family that imports them.
// Shared core (blender/obm_core.py, fasteners.py, ...) changes every model: CI rebuilds them all, so only a note here.
// The person can skip it for a comment-only change: REBUILD_NOT_NEEDED=1 git commit ...
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';

const ROOT = path.resolve(import.meta.dirname, '..');
const staged = execSync('git diff --cached --name-only --diff-filter=ACMR', { cwd: ROOT }).toString().split('\n').filter(Boolean);
const FAM = path.join(ROOT, 'blender', 'families');
const scripts = staged.filter((f) => /^blender\/families\/[^/]+\.py$/.test(f)).map((f) => path.basename(f, '.py')).filter((f) => f !== '__init__');
const core = staged.filter((f) => /^blender\/[^/]+\.py$/.test(f));
if (core.length) console.log(`pre-commit: ${core.join(', ')} changed (shared by every family): rebuild the models you touched; CI rebuilds all of them.`);
if (!scripts.length || process.env.REBUILD_NOT_NEEDED === '1') process.exit(0);

// which families use which helper scripts (from families import X / from families.X import ... / exec of _scripts stays with its family)
const fams = fs.readdirSync(FAM).filter((f) => f.endsWith('.py')).map((f) => f.slice(0, -3));
const uses = Object.fromEntries(fams.map((f) => {
  const src = fs.readFileSync(path.join(FAM, f + '.py'), 'utf8');
  return [f, fams.filter((g) => g !== f && new RegExp(`from\\s+families(\\.${g}\\b|\\s+import\\s+[^\\n]*\\b${g}\\b)`).test(src))];
}));
const affected = new Set(scripts);
for (let grew = true; grew;) { grew = false; for (const f of fams) if (!affected.has(f) && uses[f].some((g) => affected.has(g))) { affected.add(f); grew = true; } }

const MODELS = path.join(ROOT, 'models');
// A rebuild that comes out byte-identical leaves nothing to stage (person 12/15): accept the file when it was written
// after the newest staged family script and still equals the committed copy.
const newestScript = Math.max(...scripts.map((s) => fs.statSync(path.join(FAM, s + '.py')).mtimeMs));
function rebuiltUnchanged(f) {
  try {
    if (fs.statSync(path.join(ROOT, f)).mtimeMs <= newestScript) return false;
    execSync(`git diff --quiet HEAD -- "${f}"`, { cwd: ROOT });
    return true;
  } catch { return false; }
}
const missing = [];
for (const j of fs.readdirSync(MODELS).filter((f) => f.endsWith('.json') && f !== 'QUARANTINE.json')) {
  let fam; try { fam = JSON.parse(fs.readFileSync(path.join(MODELS, j), 'utf8')).family; } catch { continue; }
  if (!affected.has(fam)) continue;
  const n = j.slice(0, -5);
  for (const ext of ['.glb', '.json']) {
    const f = `models/${n}${ext}`;
    if (staged.includes(f) || rebuiltUnchanged(f)) continue;
    missing.push(f);
  }
}
if (missing.length) {
  console.log(`pre-commit (hook 9): ${scripts.join(', ')} changed, but these models it builds are not rebuilt in this commit:\n  ${missing.join('\n  ')}\n` +
    'Rebuild them (python3 blender/build_part.py <job.json> models, or npm run models), re-render, run npm run inspect, then stage them.');
  process.exit(1);
}
