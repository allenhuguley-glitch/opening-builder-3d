import type { ModelJob } from './types';

/** Part definitions (blender/definitions/*.json), their approved versions, and proposed changes from documents.
 *  The bundled file is version 1 (or whatever it says). Approved changes make new versions kept on this
 *  computer; a build sends the newest approved version to Blender inside the job. Nothing is ever overwritten:
 *  a rollback is a new version equal to an older one. */
export interface Definition {
  family: string; version: number; status?: string; description?: string; source?: string;
  params: Record<string, { label: string; unit: string; required?: boolean; default?: unknown; find?: string[] }>;
  specs?: Record<string, Record<string, unknown>>;
  [k: string]: unknown;
}
export interface DefChange { kind: 'value' | 'new_spec' | 'rollback'; spec?: string; key?: string; label: string; old?: unknown; new?: unknown; where: string; to?: string }
/** One version of a family. Definition families carry `definition`; families still built by a script carry
 *  `script` (a fix from Check this part) or neither (= the script bundled with the program). */
export interface DefVersion {
  version: number; date: string; note: string; changes: DefChange[]; definition?: Definition; script?: string; proposals?: string[];
  /** Sync (Dropbox): a version's id never changes; parent = the version it was made from ('bundled' for the first);
   *  machine = the computer that made it. Version numbers are recounted by date after a sync so every computer agrees. */
  id?: string; parent?: string; machine?: string;
  /** The first version of a family made in the family editor (nothing bundled before it). */
  new_family?: boolean;
  /** A new kind's skill, written by Claude for the person's review (kept with the family's first version). */
  skill?: { name: string; text: string };
}
export interface Proposal {
  id: string; family: string; part_number: string; date: string; status: 'pending' | 'approved' | 'rejected';
  kind: 'value' | 'new_spec'; spec?: string; key?: string; label: string; old?: unknown; new?: unknown;
  /** new_spec: every value for the new product, and which of them are estimates */
  values?: Record<string, unknown>; estimated_keys?: string[];
  where: string;
}
/** A value read by Generate 3D model (research recipes use the same shape). */
export interface ReadValue { key: string; label: string; value: unknown; from: string; where?: string }

let raw: Record<string, Definition> = {};
try { raw = import.meta.glob('../../blender/definitions/*.json', { import: 'default', eager: true }) as Record<string, Definition>; } catch { /* outside Vite (tests): registerBundled */ }
export const BUNDLED: Record<string, Definition> = {};
/** Add bundled definitions (Vite does this from blender/definitions; tests call it directly). */
export function registerBundled(files: Record<string, Definition>) { for (const [p, d] of Object.entries(files)) if (!p.split('/').pop()!.startsWith('_') && d.family) BUNDLED[d.family] = d; }
registerBundled(raw);

const VKEY = 'obm.defs', PKEY = 'obm.proposals';
const load = <T>(k: string, empty: T): T => { try { return JSON.parse(localStorage.getItem(k) ?? '') as T; } catch { return empty; } };
const versions = (): Record<string, DefVersion[]> => migrate(load(VKEY, {}));
export const allProposals = (): Proposal[] => load(PKEY, []);
const saveProposals = (p: Proposal[]) => localStorage.setItem(PKEY, JSON.stringify(p));
const clone = <T>(x: T): T => JSON.parse(JSON.stringify(x));

/** This computer's sync id (made once, kept in this computer's storage). */
export function machineId(): string {
  let m = localStorage.getItem('obm.machine');
  if (!m) { m = 'm' + Math.random().toString(36).slice(2, 8); localStorage.setItem('obm.machine', m); }
  return m;
}
const rnd = () => Math.random().toString(36).slice(2, 7);
/** Id, parent and machine for a new version of a family. */
function meta(family: string): Pick<DefVersion, 'id' | 'parent' | 'machine'> {
  const last = history(family).at(-1)!;
  return { id: `${new Date().toISOString().replace(/[-:.]/g, '').slice(0, 15)}-${machineId()}-${rnd()}`, parent: last.id ?? 'bundled', machine: machineId() };
}
/** Versions made before sync existed get an id and parent once. */
function migrate(all: Record<string, DefVersion[]>): Record<string, DefVersion[]> {
  let changed = false;
  for (const vs of Object.values(all)) {
    let prev = 'bundled';
    for (const v of vs) {
      if (!v.id) { v.id = `${v.date.replace(/[-:.]/g, '').slice(0, 15)}-${machineId()}-${rnd()}`; v.machine = machineId(); changed = true; }
      if (!v.parent) { v.parent = prev; changed = true; }
      prev = v.id;
    }
  }
  if (changed) localStorage.setItem(VKEY, JSON.stringify(all));
  return all;
}

/** Every version of a family: the bundled one first, then the approved ones on this computer. */
export function history(family: string): DefVersion[] {
  const b = BUNDLED[family];
  const first: DefVersion[] = b ? [{ id: 'bundled', version: b.version ?? 1, date: '', note: 'bundled with the program (proven against its script)', changes: [], definition: b }]
    : [{ id: 'bundled', version: 1, date: '', note: `family script bundled with the program (blender/families/${family}.py)`, changes: [] }];
  const mine = versions()[family] ?? [];
  if (!b && mine[0]?.new_family) return mine;          // a family made in the family editor: its own versions only
  return [...first, ...mine];
}
export const active = (family: string): Definition | undefined => history(family).at(-1)?.definition;
export const hasApproved = (family: string) => (versions()[family]?.length ?? 0) > 0;
/** Families with versions on this computer (definition families and script families fixed by Check this part). */
export const versionedFamilies = () => [...new Set([...Object.keys(BUNDLED), ...Object.keys(versions())])].sort();

/** Start a new family (family editor): version 1 is the definition as made. */
export function createFamily(definition: Definition, note: string): DefVersion {
  const family = definition.family;
  if (BUNDLED[family] || versions()[family]?.length) throw new Error(`${family} already exists`);
  const v: DefVersion = { id: `${new Date().toISOString().replace(/[-:.]/g, '').slice(0, 15)}-${machineId()}-${rnd()}`, parent: 'none', machine: machineId(),
    version: 1, date: new Date().toISOString(), note, changes: [{ kind: 'value', label: 'New family made in the family editor', where: 'person' }],
    definition: { ...clone(definition), version: 1, status: 'active' }, new_family: true };
  const all = versions(); all[family] = [v]; localStorage.setItem(VKEY, JSON.stringify(all));
  return v;
}

/** Add a version (used by Check this part): a complete fixed definition or family script, with its changes. */
export function addVersion(family: string, v: { note: string; changes: DefChange[]; definition?: Record<string, unknown>; script?: string }): DefVersion {
  const h = history(family);
  const nv: DefVersion = { version: h.at(-1)!.version + 1, date: new Date().toISOString(), note: v.note, changes: v.changes, ...meta(family) };
  if (v.definition) nv.definition = { ...(clone(v.definition) as Definition), version: nv.version, status: 'active' };
  else if (h.at(-1)!.definition && !v.script) nv.definition = { ...clone(h.at(-1)!.definition!), version: nv.version };
  if (v.script) nv.script = v.script;
  const all = versions();
  all[family] = [...(all[family] ?? []), nv];
  localStorage.setItem(VKEY, JSON.stringify(all));
  return nv;
}

/** The job Blender gets. The skill scripts are the source (person 12/14): the bundled script builds it, or the
 *  newest approved script version of the family (a fix from Check this part, or a family Claude wrote with the
 *  matching skill and the person approved). Definition versions are no longer used to build. */
export function withDefinition(job: ModelJob): ModelJob {
  if (!hasApproved(job.family) || job.family_script) return job;
  const last = history(job.family).at(-1);       // a version without a script (bundled, or a rollback to it) = the bundled script
  return last?.script ? { ...job, family_script: last.script } : job;
}

/** A new family Claude wrote with the matching skill (or a new skill), approved by the person: version 1 is its script. */
export function createScriptFamily(family: string, script: string, note: string, skill?: { name: string; text: string }): DefVersion {
  if (BUNDLED[family] || versions()[family]?.length) throw new Error(`${family} already exists`);
  const v: DefVersion = { id: `${new Date().toISOString().replace(/[-:.]/g, '').slice(0, 15)}-${machineId()}-${rnd()}`, parent: 'none', machine: machineId(),
    version: 1, date: new Date().toISOString(), note, changes: [{ kind: 'value', label: 'New family script written with the ' + (skill?.name ?? 'matching') + ' skill', where: 'person approved' }],
    script, new_family: true, ...(skill ? { skill } : {}) };
  const all = versions(); all[family] = [v]; localStorage.setItem(VKEY, JSON.stringify(all));
  return v;
}

// ---------------------------------------------------------------- proposals from documents
const differs = (a: unknown, b: unknown) => {
  if (typeof a === 'number' && typeof b === 'number') return Math.abs(a - b) > 0.0005;
  return JSON.stringify(a) !== JSON.stringify(b);
};
const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

/** Compare what Generate 3D model read from documents with the family's definition. A value that differs, or a
 *  product the definition has no spec for, becomes a proposal. Nothing changes until it is approved. */
export function propose(job: ModelJob, vals: ReadValue[]): Proposal[] {
  const d = active(job.family);
  if (!d) return [];
  const docVals = vals.filter((v) => v.from === 'document' && v.key in d.params);
  if (!docVals.length) return [];
  const pn = job.part_number ?? '';
  const date = new Date().toISOString();
  const spec = typeof job.spec === 'string' ? job.spec : undefined;
  const out: Proposal[] = [];
  if (d.specs && spec && !d.specs[spec]) {
    const values: Record<string, unknown> = {};
    for (const v of vals) if (v.key in d.params && v.value !== null && v.value !== undefined) values[v.key] = v.value;
    out.push({ id: newId(), family: d.family, part_number: pn, date, status: 'pending', kind: 'new_spec', spec, label: `New product ${spec}`, values,
      estimated_keys: vals.filter((v) => v.key in d.params && v.from !== 'document').map((v) => v.key),
      where: [...new Set(docVals.map((v) => v.where ?? ''))].filter(Boolean).join('; ') });
  } else {
    const base: Record<string, unknown> = d.specs && spec ? d.specs[spec] : Object.fromEntries(Object.entries(d.params).map(([k, p]) => [k, p.default]));
    for (const v of docVals) {
      if (!(v.key in base) || base[v.key] === undefined || !differs(base[v.key], v.value)) continue;
      out.push({ id: newId(), family: d.family, part_number: pn, date, status: 'pending', kind: 'value', spec: d.specs && spec ? spec : undefined,
        key: v.key, label: d.params[v.key]?.label ?? v.label, old: base[v.key], new: v.value, where: v.where ?? '' });
    }
  }
  // the same change already waiting is not proposed twice
  const pending = allProposals().filter((p) => p.status === 'pending');
  const fresh = out.filter((p) => !pending.some((q) => q.family === p.family && q.kind === p.kind && q.spec === p.spec && q.key === p.key && !differs(q.new ?? q.values, p.new ?? p.values)));
  if (fresh.length) saveProposals([...allProposals(), ...fresh]);
  return fresh;
}

/** Approve proposals: one new definition version per family, listing every change and its document. */
export function approve(ids: string[]): DefVersion[] {
  const ps = allProposals();
  const chosen = ps.filter((p) => ids.includes(p.id) && p.status === 'pending');
  const made: DefVersion[] = [];
  const all = versions();
  for (const family of [...new Set(chosen.map((p) => p.family))]) {
    const d = clone(active(family)!);
    const changes: DefChange[] = [];
    for (const p of chosen.filter((x) => x.family === family)) {
      if (p.kind === 'new_spec') {
        d.specs = d.specs ?? {};
        d.specs[p.spec!] = { ...p.values, source: p.where, estimated_keys: p.estimated_keys ?? [] };
        changes.push({ kind: 'new_spec', spec: p.spec, label: p.label, new: p.values, where: p.where });
      } else if (p.spec) {
        d.specs![p.spec][p.key!] = p.new;
        const ek = (d.specs![p.spec].estimated_keys as string[] | undefined) ?? [];
        d.specs![p.spec].estimated_keys = ek.filter((k) => k !== p.key);   // now from a document
        changes.push({ kind: 'value', spec: p.spec, key: p.key, label: p.label, old: p.old, new: p.new, where: p.where });
      } else {
        d.params[p.key!].default = p.new;
        changes.push({ kind: 'value', key: p.key, label: p.label + ' (default)', old: p.old, new: p.new, where: p.where });
      }
    }
    const v: DefVersion = { ...meta(family), version: history(family).at(-1)!.version + 1, date: new Date().toISOString(), note: `${changes.length} approved change${changes.length === 1 ? '' : 's'} from documents`, changes, definition: d, proposals: chosen.filter((x) => x.family === family).map((x) => x.id) };
    v.definition!.version = v.version;
    all[family] = [...(all[family] ?? []), v];
    made.push(v);
  }
  localStorage.setItem(VKEY, JSON.stringify(all));
  saveProposals(ps.map((p) => (ids.includes(p.id) && p.status === 'pending' ? { ...p, status: 'approved' } : p)));
  return made;
}
export function reject(ids: string[]) { saveProposals(allProposals().map((p) => (ids.includes(p.id) && p.status === 'pending' ? { ...p, status: 'rejected' } : p))); }

/** Roll back: a new version with an older version's content. History is kept. */
export function rollback(family: string, toVersion: number): DefVersion {
  const h = history(family);
  const target = h.find((v) => v.version === toVersion);
  if (!target) throw new Error(`${family} has no version ${toVersion}`);
  const v: DefVersion = { ...meta(family), version: h.at(-1)!.version + 1, date: new Date().toISOString(), note: `rolled back to version ${toVersion}`, changes: [{ kind: 'rollback', label: `Same as version ${toVersion}`, where: 'person', to: target.id }] };
  if (target.definition) { v.definition = clone(target.definition); v.definition.version = v.version; }
  if (target.script) v.script = target.script;
  const all = versions();
  all[family] = [...(all[family] ?? []), v];
  localStorage.setItem(VKEY, JSON.stringify(all));
  return v;
}

// ---------------------------------------------------------------- sync (src/sync/library.ts)
/** Every computer-made version, by family (for sync). */
export const localVersions = (): Record<string, DefVersion[]> => versions();
/** Replace the stored versions with a merged set (sync only). */
export function storeVersions(all: Record<string, DefVersion[]>) { localStorage.setItem(VKEY, JSON.stringify(all)); }
export const storeProposals = (p: Proposal[]) => saveProposals(p);
