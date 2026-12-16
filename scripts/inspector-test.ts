import { mortiseRule } from '../src/models/mortise';
// The Inspector is the only place that decides Verified / Modeled / Rejected.
import { inspect, estimateKind } from '../src/inspect/inspector';
let fail = 0;
const ok = (c: boolean, msg: string) => { console.log((c ? 'ok   ' : 'FAIL ') + msg); if (!c) fail++; };
const row = (o: Partial<{ item: string; description: string; part_number: string; qty: number; status: string; objects: string[] }>) =>
  ({ item: '1', description: 'Case', part_number: '68-1', qty: 1, status: 'in model', objects: ['Case'], ...o });
const pc = (manual: ReturnType<typeof row>[], untagged: string[] = []) => ({ manual, not_in_manual: [], untagged });
const pass = [{ suite: 'Model', subject: 'x', check: 'Height', status: 'PASS' as const },
  { suite: 'Shape', subject: 'x', check: 'Outline vs drawing', status: 'PASS' as const }, { suite: 'Shape', subject: 'x', check: 'Surface evenness (every part)', status: 'PASS' as const },
  { suite: 'Attach', subject: 'x', check: 'Fasteners stay on their parts in every pose', status: 'PASS' as const }];
// Check 15: no test may fake the person's overlay approval, so the synthetic model 'x' has none. In the tests of the
// other checks "Verified" means: nothing but that approval stands in the way.
const OVERLAY = 'overlay render not approved by the person yet';
const docVal = [{ label: 'Height', required: true, from: 'document' }];
const base = { family: 'exit_80', published: [{ label: 'h', value: 1, tol: 0.01, measure: {} }] };
const run0 = (man: object, o: object = {}) => inspect({ name: 'x', manifest: man as never, validators: pass, values: docVal, ...o });
const run = (man: object, o: object = {}) => { const i = run0(man, o); return i.status === 'Modeled' && i.reasons.length === 1 && i.reasons[0] === OVERLAY ? { ...i, status: 'Verified' as const, reasons: [] } : i; };

ok(run({ ...base, parts_check: pc([row({})]) }).status === 'Verified', 'parts check passes + document values + validators -> Verified');
ok(run({ ...base }).status === 'Modeled' && run({ ...base }).reasons.includes('parts manual check not run'), 'no parts check -> Modeled, reason given (check 5)');
ok(run({ ...base, family: 'hinge_5k' }).reasons.includes('catalog/template parts check not run'), 'hinge (no parts manual) asks for a catalog/template check');
ok(run({ ...base, family: 'hinge_5k', doc_check: { sources: ['t'], rows: [row({})], untagged: [] } }).status === 'Verified', 'hinge passes on its catalog/template check');
ok(run({ ...base, parts_check: pc([row({ status: 'MISSING' })]) }).status === 'Rejected', 'a MISSING manual row -> Rejected (check 1, 11)');
ok(run({ ...base, parts_check: pc([row({ status: 'not modeled: too hard' })]) }).status === 'Rejected', 'not modeled without an allowed reason -> Rejected');
ok(run({ ...base, parts_check: pc([row({ status: 'not modeled: grease, not a solid part', objects: [] })]) }).status === 'Verified', 'allowed reason passes');
ok(run({ ...base, parts_check: pc([row({})], ['Mystery Block']) }).status === 'Rejected', 'a part not matched to the manual -> Rejected');
ok(run({ ...base, parts_check: pc([row({ description: 'Machine screw #10-24', qty: 4, objects: ['S1', 'S2'] })]) }).status === 'Rejected', 'fastener row 2 of 4 -> Rejected (check 2)');
ok(run({ ...base, parts_check: pc([row({ description: 'Screw pack', qty: 1, objects: ['S1', 'S2', 'S3', 'S4'] })]) }).status === 'Verified', 'a screw pack counts as one row');
ok(run({ ...base, parts_check: pc([row({ description: 'Guard Bolt Assembly', qty: 1, objects: ['a', 'b'] })]) }).status === 'Verified', 'an assembly is not a single fastener');
ok(run({ ...base, parts_check: pc([row({})]), estimates: ['spring wire .040'] }).status === 'Modeled', 'unlabeled estimate blocks Verified (check 10)');
ok(run({ ...base, parts_check: pc([row({})]), estimates: ['not read yet: cover length'] }).status === 'Modeled', '"not read yet" estimate blocks Verified');
ok(run({ ...base, parts_check: pc([row({})]), estimates: ['no document gives it: spring wire, scaled from the manual drawing'] }).status === 'Verified', '"no document gives it" estimate is allowed on Verified');
ok(run({ ...base, parts_check: pc([row({})]) }, { values: [{ label: 'Height', required: true, from: 'estimate' }] }).status === 'Modeled', 'a required value not from a document -> Modeled');
ok(run({ ...base, parts_check: pc([row({})]) }, { validators: [{ suite: 'Model', subject: 'x', check: 'Height', status: 'FAIL', measured: '2' }] }).status === 'Rejected', 'a validator failure -> Rejected');
ok(run({ ...base, parts_check: pc([row({})]) }, { validators: undefined }).status === 'Modeled', 'validators not run -> never Verified');
ok(run({ ...base, parts_check: pc([row({})]), status: 'Verified' }).status === 'Rejected', 'a builder that writes its own status is Rejected');
ok(run({ ...base, parts_check: pc([row({})]), verified: true }).status === 'Rejected', '... also as "verified: true"');
ok(run({ ...base, parts_check: pc([row({})]), edit: { kind: 'alternate', of: 'y', date: '', changes: [] } }).status === 'Modeled', 'an edited copy is never Verified (D15)');
ok(estimateKind('No document gives it: x') === 'no document gives it' && estimateKind('[not read yet] y') === 'not read yet' && estimateKind('z') === 'unlabeled', 'estimate kinds');
// Document parts lists (src/research/doclists.ts): the Inspector matches each row to the model's own parts.
const DL = { models: /x/, basis: 'catalog/template/instructions' as const, sources: ['template 1'], rows: [
  { item: 'L', description: 'Leaf', qty: 1, match: /^Leaf/, source: 't' },
  { item: 'S', description: 'Screw', qty: 2, match: /^Screw/, source: 't' },
  { item: 'B', description: 'Bearing', qty: 0, match: /bearing/i, source: 't', wrongName: { re: /^Ball/, note: 'catalog says oil-impregnated' } },
  { item: 'K', description: 'Hex key', qty: 1, match: /^Key/, source: 't', notModeled: 'ships separately, a tool' }] };
const geo = (...c: string[]) => ({ geometry: Object.fromEntries(c.map((n, k) => [`o${k}`, { component: n }])) });
const hb = { ...base, family: 'hinge_5k' };
ok(run({ ...hb, ...geo('Leaf', 'Screw 1', 'Screw 2', 'Bearing') }, { docList: DL }).status === 'Verified', 'document list: every row matched -> Verified');
ok(run({ ...hb, ...geo('Leaf', 'Screw 1', 'Bearing') }, { docList: DL }).status === 'Rejected', 'document list: 1 of 2 screws -> Rejected');
ok(run({ ...hb, ...geo('Leaf', 'Screw 1', 'Screw 2') }, { docList: DL }).status === 'Rejected', 'document list: qty 0 row with no part -> Rejected');
ok(run({ ...hb, ...geo('Leaf', 'Screw 1', 'Screw 2', 'Bearing', 'Mystery') }, { docList: DL }).status === 'Rejected', 'document list: a part no row covers -> Rejected');
ok(run({ ...hb, ...geo('Leaf', 'Screw 1', 'Screw 2', 'Ball bearing') }, { docList: DL }).status === 'Modeled', 'document list: wrong name keeps it Modeled');
ok(run({ ...hb, ...geo('Leaf', 'Screw 1', 'Screw 2', 'Bearing') }, { docList: { ...DL, deviations: ['edges should be beveled'] } }).status === 'Modeled', 'document list: a documented deviation keeps it Modeled');
ok(run({ ...hb, ...geo('Leaf', 'Screw 1', 'Screw 2', 'Bearing'), estimates: ['pin tip'] }, { docList: DL, estimateKind: () => ({ kind: 'no document gives it', why: '' }) }).status === 'Verified', 'an old unlabeled estimate classified "no document gives it" is allowed');
ok(run({ ...hb, ...geo('Leaf', 'Screw 1', 'Screw 2', 'Bearing'), estimates: ['hole layout'] }, { docList: DL, estimateKind: () => ({ kind: 'not read yet', why: '' }) }).status === 'Modeled', 'an estimate classified "not read yet" blocks Verified');
// checks 3 + 4: the part number decides what is in the model (WARN during rollout, status unchanged)
{
  const g = (...c: string[]) => ({ geometry: Object.fromEntries(c.map((n) => [n, { non_manifold: 0, dims_in: [], component: n, item: '' }])) });
  const f = (man: object, check: number) => run(man).findings.find((x) => x.check === check);
  const body = { ...base, family: 'lock_8200', part_number: '8205 (lock body) 26D', parts_check: pc([row({})]) };
  ok(f({ ...body, ...g('Case', 'Thumbturn (inside trim)') }, 3)?.status === 'WARN', 'check 3: trim part on a body-only number -> WARN');
  ok(f({ ...body, ...g('Case', 'Lever, Auxiliary 678F548') }, 3)?.status === 'PASS', 'check 3: an internal lever is not trim');
  ok(f({ ...body, ...g('Case', '53- latchbolt 68-7417') }, 3)?.status === 'WARN', 'check 3: 53- part when the number has no 53- -> WARN');
  ok(f({ ...body, part_number: '53-8205 (lock body) 26D', ...g('Case', '53- latchbolt 68-7417') }, 3)?.status === 'PASS', 'check 3: 53- part when the number names it');
  ok(f({ ...body, ...g('Machine screw #12-24 x 3/4') }, 3)?.status === 'PASS', 'check 3: a #12-24 screw is not the 12- option');
  const set = { ...body, part_number: '10XG05 LL 26D', family: 'lock_10x' };
  ok(f({ ...set, ...g('Case', 'Lever, L 10-1127') }, 4)?.status === 'WARN', 'check 4: lockset number with a lever but no rose -> WARN');
  ok(f({ ...set, ...g('Case', 'Lever, L 10-1127', 'Rose, L 3-1/2 10-1200') }, 4)?.status === 'PASS', 'check 4: lever and rose present');
  ok(f({ ...body, family: 'lock_ml2000', part_number: 'ML2055 LL 626', ...g('Case') }, 4)?.status === 'PASS', 'check 4: ML2000 LL = lock only, no trim needed');
  ok(run({ ...body, mech: mech(), ...g('Case', 'Thumbturn (inside trim)') }).status === 'Verified', 'checks 3/4 are warnings only for now (status unchanged)');
  // check 12: mortise lock bodies must show their parts driving each other
  ok(run({ ...body, ...g('Case') }).status === 'Modeled', 'check 12: mortise body with no mechanism -> Modeled');
  ok(run({ ...body, mech: mech(), ...g('Case') }).status === 'Verified', 'check 12: mechanism check passed -> Verified');
  const bad = mech(); bad.check = { pass: false, tol_in: 0.01, rows: [{ scenario: 'outside lever is stopped when locked', pass: false, problems: [], collisions: [['Case Hub', 'Locking Piece', 0.02]] }] };
  ok(run({ ...body, mech: bad, ...g('Case') }).status === 'Rejected', 'check 12: a part passing through another -> Rejected');
  const drift = mech(); drift.selftest[0].out.retract = 0.9;
  ok(run({ ...body, mech: drift, ...g('Case') }).status === 'Rejected', 'check 12: viewer rule differs from Blender -> Rejected');
}
function mech() {
  const params = { lever_max: 30, turn_deg: 90, key_lock: 30, key_max: 80, play_deg: 2, trip: 0.04, retract_hub: [[0, 0], [30, 1]], keylever: [[0, 0], [80, 20]],
    retract_key: [[0, 0], [80, 1]], lock_by_turn: true, lock_by_key: true, key_inside: false, always_locked: false };
  const I = { lever: 15 };
  return { kind: 'mortise' as const, params, inputs: {}, parts: {}, check: { pass: true, tol_in: 0.01, rows: [{ scenario: 'x', pass: true, collisions: [] as (string | number)[][] }] } as { pass: boolean; tol_in: number; rows: { scenario: string; pass: boolean; problems?: string[]; collisions: (string | number)[][] }[] },
    selftest: [{ in: I, out: mortiseRule(params, I) }] };
}
// QC gap fix (12/15): checks 13-16 hold for every kind
const okAll = { ...base, parts_check: pc([row({})]) };
ok(run0(okAll).status === 'Modeled' && run0(okAll).reasons.includes(OVERLAY), 'check 15: every kind needs the person\'s overlay approval (none -> Modeled)');
ok(run0({ ...okAll, family: 'hinge_5k' }).reasons.includes(OVERLAY), 'check 15 applies to a hinge too');
ok(run(okAll, { validators: [pass[0]] }).status === 'Modeled' && run(okAll, { validators: [pass[0]] }).reasons.includes('shape checks did not run'), 'checks 13-14 must have run');
const attachFail = [...pass.slice(0, 3), { suite: 'Attach', subject: 'x', check: 'Fasteners stay on their parts in every pose', status: 'FAIL' as const, measured: 'Arm_Screw leaves Main_Arm: floats' }];
ok(run(okAll, { validators: attachFail }).status === 'Modeled', 'check 16: a floating fastener -> Modeled (not Rejected)');
const attachWarn = [...pass, { suite: 'Attach', subject: 'x', check: 'Working parts moving away from a fastener', status: 'WARN' as const, measured: 'piston' }];
ok(run(okAll, { validators: attachWarn }).status === 'Verified', 'check 16: a working part moving away from a fastener is shown, not blocking');
const smoothFail = [pass[0], pass[1], { suite: 'Shape', subject: 'x', check: 'Surface evenness (every part)', status: 'FAIL' as const, measured: 'Cover (5 folds)' }, pass[3]];
ok(run(okAll, { validators: smoothFail }).status === 'Modeled', 'check 14: folds or facets on any part -> Modeled');
if (fail) { console.log(`${fail} inspector checks failed`); process.exit(1); }
console.log('all inspector checks pass');
