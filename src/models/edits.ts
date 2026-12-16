import type { LoadedModel, Manifest, ModelJob } from './types';
import { allResults } from '../research/results';
import { inspect } from '../inspect/inspector';
import { evidenceFor } from '../research/evidence';
import { shapeChecks, smoothChecks } from '../validate/shape';
import { attachChecks } from '../validate/attach';
import type { Result } from '../validate/types';

/** Checks 13, 14 and 16 measured on a loaded scene, once per scene (the attach check poses the model). */
const measured = new WeakMap<object, Result[]>();
function sceneChecks(m: LoadedModel): Result[] {
  const c = measured.get(m.scene); if (c) return c;
  const r = [...shapeChecks(m), ...smoothChecks(m), ...attachChecks(m)]; measured.set(m.scene, r); return r;
}

/** One value of a model's dimensions table (written by the Blender part builder). */
export interface ModelValue { key: string; label: string; unit: string; required: boolean; value: unknown; from: string; where: string }
export interface ValueChange { key: string; label: string; old: unknown; new: unknown }
/** A person's edit of a model, kept on this computer. */
export interface ModelEdit { name: string; of: string; kind: 'alternate' | 'version'; date: string; changes: ValueChange[]; job: ModelJob; machine?: string }

const KEY = 'obm.edits';
export const allEdits = (): ModelEdit[] => { try { return JSON.parse(localStorage.getItem(KEY) ?? '[]'); } catch { return []; } };
function saveEdit(e: ModelEdit) { localStorage.setItem(KEY, JSON.stringify([...allEdits().filter((x) => x.name !== e.name), e])); }

/** Verified is decided only by the Inspector (src/inspect). A stored Generate result supplies the values it read
 *  and its validator counts; its own status is never trusted. Prebuilt models passed the validators at the release gate. */
export function isVerified(m: LoadedModel | { manifest: Manifest; name: string; origin?: string }): boolean {
  return inspectLoaded(m).status === 'Verified';
}
export function inspectLoaded(m: LoadedModel | { manifest: Manifest; name: string; origin?: string }) {
  const fin = m.manifest.job?.finish;
  const r = allResults().find((x) => x.name === m.name && (!fin || x.job.finish === fin));
  const validators = r ? [{ suite: 'Model', subject: m.name, check: 'Validators at Generate', status: r.checks.fail ? 'FAIL' as const : 'PASS' as const, measured: `${r.checks.pass} pass, ${r.checks.fail} fail` }]
    : (m as { origin?: string }).origin === 'prebuilt'
      // the release gate ran the validators; the shape, smoothness and fastener checks (13, 14, 16) run here too so
      // the app agrees with CI, and the file's hash matches the person's overlay approval (15) to this build
      ? ('scene' in m && m.scene ? sceneChecks(m as LoadedModel) : 'release-gate' as const) : undefined;
  return inspect({ name: m.name, manifest: m.manifest, validators, ...evidenceFor(m.name), glbHash: (m as LoadedModel).glbHash, values: r?.vals.map((v) => ({ label: v.label, required: v.required, from: v.from, where: v.where })) });
}

const baseName = (n: string) => n.replace(/-ALT\d+$/, '');
/** The name an edit is saved under: Verified → <name>-ALT<n> (original untouched); otherwise the next version _v<nn>. */
export function editName(m: LoadedModel, verified: boolean): { name: string; kind: ModelEdit['kind'] } {
  const taken = new Set(allEdits().map((e) => e.name));
  if (verified) {
    const b = baseName(m.name);
    let n = 1; while (taken.has(`${b}-ALT${n}`)) n++;
    return { name: `${b}-ALT${n}`, kind: 'alternate' };
  }
  const mm = /^(.*)_v(\d+)(-ALT\d+)?$/.exec(m.name);
  if (!mm) return { name: m.name + '_v02', kind: 'version' };
  let v = Number(mm[2]) + 1;
  const nm = (k: number) => `${mm[1]}_v${String(k).padStart(2, '0')}${mm[3] ?? ''}`;
  while (taken.has(nm(v))) v++;
  return { name: nm(v), kind: 'version' };
}

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

/** The Blender job for an edited model: the original job, with the person's values on top and marked as theirs. */
export function editJob(m: LoadedModel, newVals: Record<string, unknown>): { job: ModelJob; edit: ModelEdit } | null {
  const vals = (m.manifest.values ?? []) as ModelValue[];
  const changes: ValueChange[] = vals.filter((v) => k(newVals, v.key) && !same(newVals[v.key], v.value)).map((v) => ({ key: v.key, label: v.label, old: v.value, new: newVals[v.key] }));
  if (!changes.length || !m.manifest.job) return null;
  const verified = isVerified(m);
  const { name, kind } = editName(m, verified);
  const date = new Date().toISOString();
  const src = { ...((m.manifest.job.param_sources as Record<string, unknown>) ?? {}) };
  const params = { ...((m.manifest.job.params as Record<string, unknown>) ?? {}) };
  for (const c of changes) { params[c.key] = c.new; src[c.key] = { from: 'person', where: `edited ${date.slice(0, 10)} (was ${JSON.stringify(c.old)})` }; }
  const edit = { of: m.name, kind, changes, date, verified_original: verified };
  const job: ModelJob = { ...m.manifest.job, name, params, param_sources: src, edit, doc_estimates: [...((m.manifest.job.doc_estimates as string[]) ?? []), ...changes.map((c) => `${c.label} set by a person: ${JSON.stringify(c.old)} → ${JSON.stringify(c.new)}`)] };
  return { job, edit: { name, of: m.name, kind, date, changes, job } };
}
const k = (o: Record<string, unknown>, key: string) => Object.prototype.hasOwnProperty.call(o, key);

export function recordEdit(e: ModelEdit) { saveEdit(e); }
