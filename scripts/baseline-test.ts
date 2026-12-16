// Self-test for the no-regression gate (scripts/status-baseline.ts): it must catch every kind of drop, flag gains,
// and leave an unchanged run alone. Runs in milliseconds, so it is part of npm test.
import { compare, entryOf, lowered, type Baseline } from './status-baseline';
import type { Inspection, Finding } from '../src/inspect/inspector';

const F = (check: number, name: string, status: Finding['status']): Finding => ({ check, name, status, note: '' });
const insp = (status: Inspection['status'], findings: Finding[]): Inspection => ({ name: 'x', status, reasons: [], findings, basis: 'parts manual' });
const verified = entryOf(insp('Verified', [F(13, 'Outline vs drawing', 'PASS'), F(15, 'Overlay approved by the person', 'PASS'), F(5, 'Verified gate', 'PASS')]));
const lostApproval = entryOf(insp('Modeled', [F(13, 'Outline vs drawing', 'PASS'), F(15, 'Overlay approved by the person', 'WARN'), F(5, 'Verified gate', 'INFO')]));
const newFold = entryOf(insp('Modeled', [F(14, 'Surface evenness (every part)', 'WARN'), F(15, 'Overlay approved by the person', 'PASS')]));
const base: Baseline = { rule: '', models: { A: verified, B: lostApproval, C: verified } };

let fails = 0;
const expect = (name: string, got: string[], want: RegExp[]) => {
  const ok = got.length === want.length && want.every((w) => got.some((g) => w.test(g)));
  if (!ok) fails++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${ok ? '' : ': got ' + JSON.stringify(got)}`);
};

expect('unchanged run passes', compare(base, { ...base.models }).regressions, []);
expect('check 5 summary is not a failing check', verified.failing, []);
const r1 = compare(base, { A: lostApproval, B: lostApproval, C: verified });
expect('Verified -> Modeled and lost approval caught', r1.regressions, [/^A: Verified -> Modeled$/, /^A: now fails check 15:/]);
expect('new failing check caught', compare(base, { A: verified, B: newFold, C: verified }).regressions, [/^B: now fails check 14:/]);
expect('removed model caught', compare(base, { A: verified, B: lostApproval }).regressions, [/^C: in the baseline but no longer shipped/]);
expect('new model must be added', compare(base, { ...base.models, D: verified }).regressions, [/^D: new model/]);
expect('--only run ignores the others', compare(base, { A: verified }, { partial: true }).regressions, []);
expect('gain flagged so it is locked in', compare(base, { A: verified, B: verified, C: verified }).gains, [/^B: Modeled -> Verified$/, /^B: now passes check 15:/]);
expect('rebuild ignores check 15 (new file hash)', compare(base, { A: lostApproval, B: lostApproval, C: verified }, { ignoreChecks: [15] }).regressions, []);
expect('rebuild still catches a new fold', compare(base, { A: verified, B: newFold, C: verified }, { ignoreChecks: [15] }).regressions, [/^B: now fails check 14:/]);
expect('lowered baseline listed for the PR', lowered(base, { rule: '', models: { A: lostApproval, B: lostApproval, C: verified } }), [/^A: Verified -> Modeled$/, /^A: now fails check 15:/]);

console.log(fails ? `baseline-test: ${fails} FAILED` : 'baseline-test: the no-regression gate catches every drop');
process.exit(fails ? 1 : 0);
