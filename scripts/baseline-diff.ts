// Render gate step 2: list what a branch's models/STATUS-BASELINE.json lowers compared with the base branch, so a
// baseline rewritten to let a drop through is shown to the person on the PR (warnings + the job summary).
//   npx tsx scripts/baseline-diff.ts <git ref of the base, e.g. FETCH_HEAD or origin/main>
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';
import { lowered, type Baseline } from './status-baseline';

const ROOT = path.resolve(import.meta.dirname, '..');
const ref = process.argv[2] || 'origin/main';
let older: Baseline;
try { older = JSON.parse(execSync(`git show ${ref}:models/STATUS-BASELINE.json`, { cwd: ROOT, stdio: ['ignore', 'pipe', 'ignore'] }).toString()); }
catch { console.log(`baseline-diff: ${ref} has no models/STATUS-BASELINE.json yet; nothing to compare`); process.exit(0); }
const newer: Baseline = JSON.parse(fs.readFileSync(path.join(ROOT, 'models', 'STATUS-BASELINE.json'), 'utf8'));
const low = lowered(older, newer);
const lines = low.length
  ? [`### No-regression baseline LOWERED in this PR (${low.length})`, '', 'These drops pass CI only because the baseline was rewritten. The person should see and accept each one:', '', ...low.map((l) => `- ${l}`)]
  : ['### No-regression baseline: nothing lowered in this PR'];
for (const l of low) console.log(`::warning title=Baseline lowered::${l}`);
console.log(lines.join('\n'));
if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, lines.join('\n') + '\n');
