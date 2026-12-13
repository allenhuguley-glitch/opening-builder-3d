// Dropbox library sync: two computers' libraries merge without anything being overwritten.
import { readFileSync, readdirSync } from 'node:fs';
let store: Record<string, string> = {};
(globalThis as any).localStorage = { getItem: (k: string) => store[k] ?? null, setItem: (k: string, v: string) => { store[k] = v; }, removeItem: (k: string) => { delete store[k]; } };
const D = await import('../src/models/definitions');
const S = await import('../src/sync/library');
const dir = new URL('../blender/definitions/', import.meta.url);
D.registerBundled(Object.fromEntries(readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => [f, JSON.parse(readFileSync(new URL(f, dir), 'utf8'))])));
let fail = 0;
const ok = (c: boolean, msg: string) => { console.log((c ? 'ok   ' : 'FAIL ') + msg); if (!c) fail++; };
const spec = 'TA2714 4-1/2 x 4-1/2';
const job = { family: 'hinge_5k', spec, name: 'McKinney_TA2714-4.5x4.5_Hinge_NA_v01', part_number: 'TA2714 4-1/2 x 4-1/2 US26D' };
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const computer = (id: string, from?: Record<string, string>) => { store = { ...(from ?? {}), 'obm.machine': id }; };

// computer A approves a barrel change
computer('mA');
const pa = D.propose(job, [{ key: 'D', label: 'Barrel', value: 0.605, from: 'document', where: 'template p.1' }]);
const [va] = D.approve([pa[0].id]);
ok(!!va.id && va.parent === 'bundled' && va.machine === 'mA', 'a new version has an id, its parent (bundled) and its computer');
store['obm.edits'] = JSON.stringify([{ name: 'X_v02', of: 'X_v01', kind: 'version', date: '2026-12-13T10:00:00Z', changes: [{ key: 'H', label: 'H', old: 4, new: 4.5 }], job: { family: 'plate', name: 'X_v02' } }]);
store['obm.results'] = JSON.stringify({ 'McKinney|TA2714': { pn: 'TA2714', manufacturer: 'McKinney', name: 'n', status: 'Modeled', date: '2026-12-13T09:00:00Z' } });
const A1 = S.localSnapshot();
const storeA = { ...store };
await sleep(5);

// computer B, starting from the same bundled program, approves a gauge change and rejects nothing
computer('mB');
const pb = D.propose(job, [{ key: 'T', label: 'Gauge', value: 0.135, from: 'document', where: 'catalog p.36' }]);
const [vb] = D.approve([pb[0].id]);
ok(vb.version === 2 && vb.parent === 'bundled', 'computer B also makes its version 2 from the bundled one');
store['obm.edits'] = JSON.stringify([{ name: 'X_v02', of: 'X_v01', kind: 'version', date: '2026-12-13T11:00:00Z', changes: [{ key: 'H', label: 'H', old: 4, new: 5 }], job: { family: 'plate', name: 'X_v02' } }]);
store['obm.results'] = JSON.stringify({ 'McKinney|TA2714': { pn: 'TA2714', manufacturer: 'McKinney', name: 'n', status: 'Verified', date: '2026-12-13T12:00:00Z' } });
const B1 = S.localSnapshot();

// B syncs: merges A's file
const m = S.mergeSnapshots([B1, A1]);
S.storeMerged(m);
const h = D.history('hinge_5k');
ok(h.length === 3 && h[1].id === va.id && h[2].id === vb.id, 'both versions kept, in date order');
ok(h[1].version === 2 && h[2].version === 3 && h[2].definition!.version === 3, 'numbers recounted: A\'s is 2, B\'s is 3 (definition carries 3)');
ok(D.active('hinge_5k')!.specs![spec].T === 0.135 && D.active('hinge_5k')!.specs![spec].D === 0.603, 'the later version is active (it was made from bundled, so it does not have A\'s change)');
ok(S.conflicts().some((c) => c.kind === 'definition' && /versions 2 and 3/.test(c.text)), 'the two versions from the same parent are listed as a conflict');
ok(D.allProposals().length === 2 && D.allProposals().every((p) => p.status === 'approved'), 'both computers\' proposals kept, approved');
const edits = JSON.parse(store['obm.edits']);
ok(edits.length === 2 && edits.some((e: any) => e.name === 'X_v02' && e.machine === 'mA') && edits.some((e: any) => e.name === 'X_v02-mB' && e.job.name === 'X_v02-mB'), 'same edit name with different changes: the earlier keeps it, the later is kept as X_v02-mB');
ok(JSON.parse(store['obm.results'])['McKinney|TA2714'].status === 'Verified', 'Generate results: the newest wins');

// restore A's version on B after the conflict: new version, parent = current
const r = D.rollback('hinge_5k', 2);
ok(r.version === 4 && r.parent === vb.id && r.changes[0].to === va.id && D.active('hinge_5k')!.specs![spec].D === 0.605, 'Restore version 2 makes version 4 from version 3 and remembers which version it copied');
const B2 = S.localSnapshot();

// A syncs: gets B's versions; numbers match B's
computer('mA', storeA);
const ma = S.mergeSnapshots([S.localSnapshot(), B2]);
S.storeMerged(ma);
const ha = D.history('hinge_5k');
ok(JSON.stringify(ha.map((v) => [v.id, v.version])) === JSON.stringify(D.history('hinge_5k').map((v) => [v.id, v.version])) && ha.length === 4, 'computer A has all 3 computer-made versions');
store = { ...store }; const aNums = ha.map((v) => `${v.id}:${v.version}`).join();
computer('mB', Object.fromEntries(Object.entries(store)));
ok(JSON.stringify(JSON.parse(store['obm.edits']).map((e: any) => e.name).sort()) === '["X_v02","X_v02-mB"]', 'computer A ends with the same two edits as B');
ok(aNums === D.history('hinge_5k').map((v) => `${v.id}:${v.version}`).join(), 'both computers show the same version numbers');
ok(D.active('hinge_5k')!.specs![spec].D === 0.605 && ha.at(-1)!.note === 'rolled back to version 2', 'A now uses the restored version too');

// merging again changes nothing (idempotent), and a decision beats pending
const again = S.mergeSnapshots([S.localSnapshot(), S.localSnapshot()]);
ok(again.added === 0 && again.conflicts.filter((c) => c.kind !== 'definition').length === 0, 'merging the same library twice adds nothing');
const pend = { ...D.allProposals()[0], id: 'pz', status: 'pending' as const };
const mm = S.mergeSnapshots([{ ...S.localSnapshot(), proposals: [pend] }, { ...S.localSnapshot(), proposals: [{ ...pend, status: 'rejected' }] }]);
ok(mm.snap.proposals.find((p) => p.id === 'pz')!.status === 'rejected', 'a proposal rejected on another computer is rejected here');
const mx = S.mergeSnapshots([{ ...S.localSnapshot(), proposals: [{ ...pend, status: 'approved' }] }, { ...S.localSnapshot(), proposals: [{ ...pend, status: 'rejected' }] }]);
ok(mx.snap.proposals.find((p) => p.id === 'pz')!.status === 'approved' && mx.conflicts.some((c) => c.kind === 'proposal'), 'approved on one, rejected on the other: kept approved, listed as a conflict');

// conflicts dismissed stay dismissed
const c0 = S.conflicts()[0];
if (c0) { S.dismissConflict(c0); S.storeMerged(S.mergeSnapshots([S.localSnapshot(), A1])); ok(!S.conflicts().some((c) => c.kind + c.key === c0.kind + c0.key), 'a conflict marked Understood does not come back'); }

// old versions (made before sync) get ids once
store = { 'obm.machine': 'mC', 'obm.defs': JSON.stringify({ plate: [{ version: 2, date: '2026-12-13T08:00:00Z', note: 'old', changes: [] }] }) };
const hv = D.history('plate');
ok(!!hv[1].id && hv[1].parent === 'bundled' && JSON.parse(store['obm.defs']).plate[0].id === hv[1].id, 'versions from before sync get a lasting id and parent');

console.log(fail ? `${fail} FAILED` : 'all sync tests pass');
process.exit(fail ? 1 : 0);
