import { BUNDLED, localVersions, storeVersions, allProposals, storeProposals, machineId, type DefVersion, type Proposal } from '../models/definitions';
import type { ModelEdit } from '../models/edits';
import type { GenResult } from '../research/results';
import type { Fix } from '../check/check';
import type { FamilyBuild } from '../family/editor';
import { isDesktop } from '../io/docs';

/** Shared library sync.
 *
 *  Folder: iCloud Drive/Claude/Opening Builder Models/_library/, or <Dropbox>/Claude Master/Opening Builder Models/_library/
 *  until the library has been copied to iCloud (src-tauri/src/folders.rs picks it).
 *    machines/<machine>.json      each computer's whole library (definition versions, proposals, fixes, edits,
 *                                 Generate results). Only that computer ever writes its own file, so there are never
 *                                 two writers on one file and nothing is overwritten by another computer.
 *    definitions/<family>/v<NN>-<id>.json   readable copy of every approved definition version (written once)
 *    models/<name>/<finish>/      built models (.glb, .json, job.json), so the other computer needn't rebuild
 *
 *  A sync reads every computer's file, merges (nothing is ever dropped), stores the result here and writes this
 *  computer's file. Two computers that changed the same thing are listed as conflicts in the Changes tab. */

export interface Snapshot {
  format: 'obm-library-1'; machine: string; label: string; date: string;
  defs: Record<string, DefVersion[]>; proposals: Proposal[]; fixes: Fix[]; edits: ModelEdit[]; results: Record<string, GenResult>;
  builds?: FamilyBuild[];
}
export interface Conflict { kind: 'definition' | 'proposal' | 'fix' | 'edit'; key: string; text: string; date: string }
export interface Merged { snap: Omit<Snapshot, 'format' | 'machine' | 'label' | 'date' | 'builds'> & { builds: FamilyBuild[] }; conflicts: Conflict[]; added: number }

const rank = (s: string) => (s === 'pending' ? 0 : 1);
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

/** Merge definition versions of one family: every version kept (by id), ordered by date, numbers recounted from
 *  the bundled version so every computer shows the same numbers. Two versions made from the same parent on
 *  different computers are a conflict: the later one is active, the earlier one can be restored. */
export function mergeVersions(family: string, lists: DefVersion[][]): { versions: DefVersion[]; conflicts: Conflict[] } {
  const byId = new Map<string, DefVersion>();
  for (const l of lists) for (const v of l) if (v.id && !byId.has(v.id)) byId.set(v.id, JSON.parse(JSON.stringify(v)));
  // same date (two saves in one millisecond): a version made from the other comes after it, then its own number, then id
  const vs = [...byId.values()].sort((a, b) => a.date.localeCompare(b.date) || (b.parent === a.id ? -1 : a.parent === b.id ? 1 : 0)
    || (a.version ?? 0) - (b.version ?? 0) || a.id!.localeCompare(b.id!));
  const base = BUNDLED[family]?.version ?? (vs[0]?.new_family ? 0 : 1);   // a family made in the editor starts at 1
  const num = new Map<string, number>([['bundled', base]]);
  vs.forEach((v, i) => { v.version = base + i + 1; if (v.definition) v.definition.version = v.version; num.set(v.id!, v.version); });
  for (const v of vs) for (const c of v.changes) if (c.kind === 'rollback' && c.to && num.has(c.to)) {
    const n = num.get(c.to)!; c.label = `Same as version ${n}`; v.note = `rolled back to version ${n}`;
  }
  const conflicts: Conflict[] = [];
  const kids = new Map<string, DefVersion[]>();
  for (const v of vs) kids.set(v.parent ?? 'bundled', [...(kids.get(v.parent ?? 'bundled') ?? []), v]);
  for (const [parent, k] of kids) {
    if (k.length < 2 || new Set(k.map((v) => v.machine)).size < 2) continue;
    conflicts.push({ kind: 'definition', key: `${family}:${parent}`, date: k.at(-1)!.date,
      text: `${family}: versions ${k.map((v) => v.version).join(' and ')} were both made from version ${num.get(parent) ?? '?'} on different computers. Version ${vs.at(-1)!.version} is active; use Restore to pick another.` });
  }
  return { versions: vs, conflicts };
}

/** Records with a status: kept by id; a decision (approved or rejected) beats pending; two different decisions conflict. */
function mergeStatus<T extends { status: string }>(lists: T[][], idOf: (x: T) => string, kind: Conflict['kind'], label: (x: T) => string): { items: T[]; conflicts: Conflict[] } {
  const m = new Map<string, T>(); const conflicts: Conflict[] = [];
  for (const l of lists) for (const x of l) {
    const id = idOf(x), cur = m.get(id);
    if (!cur || rank(x.status) > rank(cur.status)) m.set(id, x);
    else if (rank(x.status) === 1 && rank(cur.status) === 1 && x.status !== cur.status) {
      if (x.status === 'approved') m.set(id, x);       // an approved change is already in a version: keep it
      conflicts.push({ kind, key: id, date: new Date().toISOString(), text: `${label(x)} was approved on one computer and rejected on another; kept as approved.` });
    }
  }
  return { items: [...m.values()], conflicts };
}

/** Edits are kept by name. Two computers that made different edits under the same name both keep theirs: the
 *  earlier one keeps the name, the later one is renamed <name>-<its computer> (its job too) on every computer,
 *  and it is listed as a conflict. */
export function mergeEdits(lists: { machine: string; edits: ModelEdit[] }[]): { items: ModelEdit[]; conflicts: Conflict[] } {
  const all = lists.flatMap(({ machine, edits }) => edits.map((e) => ({ ...e, machine: e.machine ?? machine })))
    .sort((a, b) => a.date.localeCompare(b.date) || a.machine.localeCompare(b.machine));
  const m = new Map<string, ModelEdit>(); const conflicts: Conflict[] = [];
  for (const e of all) {
    const cur = m.get(e.name);
    if (!cur) { m.set(e.name, e); continue; }
    if (cur.date === e.date && same(cur.changes, e.changes)) continue;
    const name = `${e.name}-${e.machine}`;
    if (!m.has(name)) m.set(name, { ...e, name, job: { ...e.job, name } });
    conflicts.push({ kind: 'edit', key: e.name, date: e.date, text: `Two computers saved different edits named ${e.name}; the later one is kept as ${name}.` });
  }
  return { items: [...m.values()], conflicts };
}

/** Generate results: the newest result for each part number. */
export function mergeResults(lists: Record<string, GenResult>[]): Record<string, GenResult> {
  const out: Record<string, GenResult> = {};
  for (const l of lists) for (const [k, r] of Object.entries(l)) if (!out[k] || r.date > out[k].date) out[k] = r;
  return out;
}

/** Merge any number of computers' libraries (this one included). Pure: no storage, no files. */
export function mergeSnapshots(snaps: Snapshot[]): Merged {
  const conflicts: Conflict[] = [];
  const defs: Record<string, DefVersion[]> = {};
  for (const fam of [...new Set(snaps.flatMap((s) => Object.keys(s.defs ?? {})))].sort()) {
    const r = mergeVersions(fam, snaps.map((s) => s.defs?.[fam] ?? []));
    defs[fam] = r.versions; conflicts.push(...r.conflicts);
  }
  const p = mergeStatus(snaps.map((s) => s.proposals ?? []), (x) => x.id, 'proposal', (x) => `Proposal "${x.label}" (${x.family})`);
  const f = mergeStatus(snaps.map((s) => s.fixes ?? []), (x) => x.request.id, 'fix', (x) => `Fix for ${x.request.model}`);
  const e = mergeEdits(snaps.map((s) => ({ machine: s.machine, edits: s.edits ?? [] })));
  conflicts.push(...p.conflicts, ...f.conflicts, ...e.conflicts);
  const bm = new Map<string, FamilyBuild>();
  for (const s of snaps) for (const b of s.builds ?? []) if (!bm.has(b.name) || b.date > bm.get(b.name)!.date) bm.set(b.name, b);
  const snap = { defs, proposals: p.items, fixes: f.items, edits: e.items, results: mergeResults(snaps.map((s) => s.results ?? {})), builds: [...bm.values()] };
  const count = (s: Merged['snap']) => Object.values(s.defs).reduce((n, v) => n + v.length, 0) + s.proposals.length + s.fixes.length + s.edits.length + Object.keys(s.results).length + s.builds.length;
  const mine = snaps[0] ? count({ defs: snaps[0].defs ?? {}, proposals: snaps[0].proposals ?? [], fixes: snaps[0].fixes ?? [], edits: snaps[0].edits ?? [], results: snaps[0].results ?? {}, builds: snaps[0].builds ?? [] }) : 0;
  return { snap, conflicts, added: Math.max(0, count(snap) - mine) };
}

// ---------------------------------------------------------------- this computer's storage
const get = <T>(k: string, empty: T): T => { try { return JSON.parse(localStorage.getItem(k) ?? '') as T; } catch { return empty; } };
export const machineLabel = () => localStorage.getItem('obm.machine.label') || machineId();

/** This computer's library as a snapshot. */
export function localSnapshot(): Snapshot {
  return { format: 'obm-library-1', machine: machineId(), label: machineLabel(), date: new Date().toISOString(),
    defs: localVersions(), proposals: allProposals(), fixes: get<Fix[]>('obm.fixes', []), edits: get<ModelEdit[]>('obm.edits', []), results: get<Record<string, GenResult>>('obm.results', {}), builds: get<FamilyBuild[]>('obm.family.builds', []) };
}
/** Store a merged library here. Conflicts already dismissed stay dismissed. */
export function storeMerged(m: Merged) {
  quiet = true;
  try {
    storeVersions(m.snap.defs); storeProposals(m.snap.proposals);
    localStorage.setItem('obm.fixes', JSON.stringify(m.snap.fixes));
    localStorage.setItem('obm.edits', JSON.stringify(m.snap.edits));
    localStorage.setItem('obm.results', JSON.stringify(m.snap.results));
    localStorage.setItem('obm.family.builds', JSON.stringify(m.snap.builds));
    const dismissed = new Set(get<string[]>('obm.sync.dismissed', []));
    const known = new Map(conflicts().map((c) => [c.kind + c.key, c]));
    for (const c of m.conflicts) if (!dismissed.has(c.kind + c.key)) known.set(c.kind + c.key, c);
    localStorage.setItem('obm.sync.conflicts', JSON.stringify([...known.values()]));
  } finally { quiet = false; }
}
export const conflicts = (): Conflict[] => get<Conflict[]>('obm.sync.conflicts', []);
export function dismissConflict(c: Conflict) {
  localStorage.setItem('obm.sync.dismissed', JSON.stringify([...get<string[]>('obm.sync.dismissed', []), c.kind + c.key]));
  localStorage.setItem('obm.sync.conflicts', JSON.stringify(conflicts().filter((x) => x.kind + x.key !== c.kind + c.key)));
}

// ---------------------------------------------------------------- shared folder (desktop app)
export interface SyncStatus { date: string; ok: boolean; text: string; library?: string; computers?: string[] }
export const lastSync = (): SyncStatus | null => get<SyncStatus | null>('obm.sync.status', null);
const setStatus = (s: SyncStatus) => localStorage.setItem('obm.sync.status', JSON.stringify(s));
const listeners: ((s: SyncStatus) => void)[] = [];
export const onSync = (f: (s: SyncStatus) => void) => listeners.push(f);

let running: Promise<SyncStatus> | null = null;
/** Sync with the shared library now: read every computer's file, merge, store here, write this computer's file,
 *  write readable copies of new definition versions, and copy built models both ways. */
export function syncNow(): Promise<SyncStatus> {
  if (!isDesktop()) return Promise.resolve({ date: new Date().toISOString(), ok: false, text: 'Sync works in the desktop app (it uses the iCloud Drive or Dropbox folder on this computer).' });
  if (running) return running;
  running = (async () => {
    const { invoke } = await import('@tauri-apps/api/core');
    try {
      const info = await invoke<{ library: string; label: string }>('sync_info');
      if (info.label) localStorage.setItem('obm.machine.label', info.label);
      const files = await invoke<Record<string, string>>('sync_read_machines');
      const me = localSnapshot();
      const others: Snapshot[] = [];
      for (const [f, t] of Object.entries(files)) {
        if (f === `${me.machine}.json`) continue;
        try { const s = JSON.parse(t) as Snapshot; if (s.format === 'obm-library-1') others.push(s); } catch { /* a file still being synced: next time */ }
      }
      const m = mergeSnapshots([me, ...others]);
      storeMerged(m);
      const out = localSnapshot();
      await invoke('sync_write_machine', { machine: out.machine, content: JSON.stringify(out) });
      let copies = 0;
      for (const [fam, vs] of Object.entries(out.defs)) for (const v of vs) {
        if (!v.definition && !v.script) continue;
        const body = v.definition ? JSON.stringify(v.definition, null, 2) : v.script!;
        const r = await invoke<string>('sync_write_once', { rel: `definitions/${fam}/${v.id}.${v.definition ? 'json' : 'py'}`, content: body });
        if (r === 'written') copies++;
      }
      const mc = await invoke<{ pushed: number; pulled: number }>('sync_models');
      const n = m.conflicts.length;
      const s: SyncStatus = { date: new Date().toISOString(), ok: true, library: info.library, computers: [me.label, ...others.map((o) => o.label)],
        text: `Synced with ${others.length} other computer${others.length === 1 ? '' : 's'}: ${m.added} new record${m.added === 1 ? '' : 's'} here, ${copies} definition cop${copies === 1 ? 'y' : 'ies'} saved, models ${mc.pushed} up / ${mc.pulled} down${n ? `, ${n} conflict${n === 1 ? '' : 's'}` : ''}.` };
      setStatus(s); listeners.forEach((f) => f(s));
      return s;
    } catch (e) {
      const s: SyncStatus = { date: new Date().toISOString(), ok: false, text: `Sync failed: ${String(e)}` };
      setStatus(s); listeners.forEach((f) => f(s));
      return s;
    } finally { running = null; }
  })();
  return running;
}

// sync shortly after anything synced changes here (approvals, edits, fixes, Generate results)
const SYNCED = new Set(['obm.defs', 'obm.proposals', 'obm.fixes', 'obm.edits', 'obm.results', 'obm.family.builds']);
let quiet = false, timer: ReturnType<typeof setTimeout> | undefined;
/** Desktop: sync at start, then a few seconds after each change. */
export function startAutoSync(delayMs = 4000) {
  if (!isDesktop()) return;
  const orig = Storage.prototype.setItem;
  Storage.prototype.setItem = function (this: Storage, k: string, v: string) {
    orig.call(this, k, v);
    if (this === localStorage && !quiet && SYNCED.has(k)) { clearTimeout(timer); timer = setTimeout(() => void syncNow(), delayMs); }
  };
  void syncNow();
}
