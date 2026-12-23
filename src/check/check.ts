import type { LoadedModel, ModelJob } from '../models/types';
import { active, BUNDLED, addVersion } from '../models/definitions';
import { allResults } from '../research/results';
import { isVerified, recordEdit, editName } from '../models/edits';
import { isDesktop } from '../io/docs';
import type { Result } from '../validate/types';

/** "Check this part": a person says a model or one part doesn't look right. The program checks it offline first
 *  (validators, parts manual, where each value came from). If that doesn't settle it, a check request goes to
 *  Claude (Claude Code on this computer, else the Claude API with the user's key, else the shared library folder for a
 *  Claude chat). Claude's fix comes back as a proposal: rebuilt, shown before and after, applied only on approval. */

export interface Finding { level: 'FAIL' | 'WARN' | 'INFO'; text: string }
export interface CheckRequest {
  id: string; date: string; note: string; model: string; part_number: string; family: string; part?: string;
  verified: boolean; built_from: string; source: string; estimates: string[];
  values: unknown[]; published: unknown[]; parts_check: unknown; geometry: unknown; job: ModelJob;
  documents: { title: string; url: string }[];
  offline_findings: Finding[];
  definition?: unknown;          // definition families: the definition in use
  script_family?: string;        // script families: blender/families/<name>.py (Claude Code has the repo / bundled scripts)
}
export interface CheckResult {
  id: string; summary: string; verdict: 'fixed' | 'already_correct' | 'need_documents';
  changes: { key: string; label: string; old: string; new: string; where: string }[];
  definition?: Record<string, unknown>; script?: string; sources: string[]; via: string;
}
export interface Fix { request: CheckRequest; result: CheckResult; status: 'pending' | 'approved' | 'rejected'; date: string }

export const INSTRUCTIONS = `You are checking one manufacturer door-hardware model in Opening Builder 3D (Blender builds every model).
A person flagged it with the note in the request. Rules:
- Real products, real sources only. Find the manufacturer's own catalog, template, parts manual or installation instructions (web search / fetch, plus the documents listed). Never invent a dimension.
- Standing rule: use the manufacturer's parts manual for a full breakdown (every item and part number) and check the model's parts against it.
- A value no document gives is never estimated or scaled: verdict need_documents, naming the document.
- Change only what the documents prove wrong. Keep every other value, name, item number and motion.
- Every family is built by its skill script (blender/families/<family>.py, from the hinge/lever/closer/exit/lock skills). Return the COMPLETE fixed script with the same build(job) entry point, following the skill.
- List every changed value with old, new and the document, page and URL.
- If the model is already right, verdict "already_correct" with the evidence. If you cannot find the documents, verdict "need_documents" and say which document is needed.`;

const FKEY = 'obm.fixes';
export const allFixes = (): Fix[] => { try { return JSON.parse(localStorage.getItem(FKEY) ?? '[]'); } catch { return []; } };
const saveFixes = (f: Fix[]) => localStorage.setItem(FKEY, JSON.stringify(f));
export function storeFix(request: CheckRequest, result: CheckResult): Fix {
  const f: Fix = { request, result, status: 'pending', date: new Date().toISOString() };
  saveFixes([...allFixes().filter((x) => x.request.id !== request.id), f]);
  return f;
}
const newId = () => 'chk-' + new Date().toISOString().slice(0, 10) + '-' + Math.random().toString(36).slice(2, 8);

const words = (s: string) => s.toLowerCase().split(/[^a-z0-9]+/).filter((w) => w.length > 2);

/** Step 1, offline: what the program can already see wrong. */
export function offlineCheck(m: LoadedModel, note: string, part: string | undefined, validator: Result[]): Finding[] {
  const out: Finding[] = [];
  const nw = new Set([...words(note), ...words(part ?? '')]);
  for (const r of validator) if (r.status === 'FAIL' || r.status === 'WARN') out.push({ level: r.status as 'FAIL' | 'WARN', text: `Validator (${r.suite}): ${r.check}${r.measured ? `, measured ${r.measured}` : ''}${r.expected ? `, expected ${r.expected}` : ''}${r.note ? `. ${r.note}` : ''}` });
  const pc = m.manifest.parts_check;
  if (pc) {
    for (const r of pc.manual) if (r.status !== 'in model') out.push({ level: r.status.startsWith('MISSING') ? 'FAIL' : 'WARN', text: `Parts manual item ${r.item} ${r.part_number} ${r.description}: ${r.status}` });
    if (pc.untagged.length) out.push({ level: 'WARN', text: `Parts not tied to a parts-manual item: ${pc.untagged.join(', ')}` });
  } else out.push({ level: 'WARN', text: 'No parts-manual check for this model yet (standing rule: every model is checked against the parts manual).' });
  for (const v of m.manifest.values ?? []) {
    if (v.from === 'document' || v.from === 'ordered') continue;
    const related = words(v.label).some((w) => nw.has(w)) || nw.has(v.key.toLowerCase());
    out.push({ level: related ? 'FAIL' : 'INFO', text: `${v.label} = ${JSON.stringify(v.value)} is ${v.from === 'estimate' ? 'an estimate' : v.from === 'default' ? 'a definition default' : v.from === 'person' ? 'set by a person' : v.from}${v.where ? ' (' + v.where + ')' : ''}${related ? ': matches your note' : ''}` });
  }
  for (const e of m.manifest.estimates ?? []) if (words(e).some((w) => nw.has(w))) out.push({ level: 'FAIL', text: `Estimated, not from the manufacturer, and matches your note: ${e}` });
  if (part) {
    const g = m.manifest.geometry?.[part];
    if (g) out.push({ level: 'INFO', text: `${part}: ${g.dims_in.map((d) => d.toFixed(4)).join(' x ')} in (Blender x, y, z)${g.non_manifold ? `, ${g.non_manifold} open edges` : ''}` });
    for (const c of m.manifest.published ?? []) if (Object.values(c.measure).includes(part)) out.push({ level: 'INFO', text: `Published check on ${part}: ${c.label} ${c.value} in` });
  }
  if (!out.some((f) => f.level === 'FAIL')) out.push({ level: 'INFO', text: 'Nothing the program can prove wrong offline. Send it to Claude to check against the manufacturer documents.' });
  return out;
}

export function buildRequest(m: LoadedModel, note: string, part: string | undefined, findings: Finding[]): CheckRequest {
  const fam = m.manifest.family;
  const gen = allResults().find((r) => r.name === m.name);
  return {
    id: newId(), date: new Date().toISOString(), note, model: m.name, part_number: m.manifest.part_number ?? '', family: fam, part,
    verified: isVerified(m), built_from: m.manifest.built_from ?? '', source: m.manifest.source ?? '', estimates: m.manifest.estimates ?? [],
    values: m.manifest.values ?? [], published: m.manifest.published ?? [], parts_check: m.manifest.parts_check ?? null,
    geometry: m.manifest.geometry ?? {}, job: m.manifest.job ?? { family: fam, name: m.name },
    documents: (gen?.docs ?? []).map((d) => ({ title: d.title, url: d.url })),
    offline_findings: findings,
    script_family: fam,
  };
}
const stripRefs = (d: unknown) => { const c = JSON.parse(JSON.stringify(d ?? {})); delete c.reference_jobs; return c; };

/** Validate what Claude returned (API tool input, Claude Code result.json, or a shared-folder result.json). */
export function parseResult(input: unknown, req: CheckRequest, via = 'Claude API'): CheckResult {
  const o = input as Record<string, unknown>;
  if (!o || typeof o.summary !== 'string' || !['fixed', 'already_correct', 'need_documents'].includes(String(o.verdict))) throw new Error('summary and verdict are required');
  const changes = Array.isArray(o.changes) ? o.changes.map((c) => ({ key: String(c.key ?? ''), label: String(c.label ?? c.key ?? ''), old: String(c.old ?? ''), new: String(c.new ?? ''), where: String(c.where ?? '') })) : [];
  if (o.verdict === 'fixed' && changes.some((c) => !c.where)) throw new Error('every change needs the document it came from (where)');
  let definition: Record<string, unknown> | undefined;
  const dj = o.definition_json ?? o.definition;
  if (dj && (typeof dj !== 'string' || dj.trim())) {
    definition = typeof dj === 'string' ? JSON.parse(dj) : (dj as Record<string, unknown>);
    if (definition!.family !== req.family || !Array.isArray(definition!.parts) || typeof definition!.params !== 'object') throw new Error(`definition must be the complete ${req.family} definition (family, params, parts)`);
  }
  const script = typeof o.script === 'string' && o.script.trim() ? o.script : undefined;
  if (script && !/def\s+build\s*\(\s*job/.test(script)) throw new Error('script must keep the build(job) entry point');
  if (o.verdict === 'fixed' && !script) throw new Error('verdict fixed needs the complete fixed skill script (script)');
  definition = undefined;   // definitions no longer build anything (skill scripts are the source)
  return { id: req.id, summary: o.summary, verdict: o.verdict as CheckResult['verdict'], changes, definition, script, sources: Array.isArray(o.sources) ? o.sources.map(String) : [], via };
}

/** The job that builds the fixed model (preview, alternate or the new version). */
export function fixedJob(fix: Fix, name: string): ModelJob {
  const j: ModelJob = { ...fix.request.job, name };
  delete (j as Record<string, unknown>).definition;
  delete (j as Record<string, unknown>).family_script;
  if (fix.result.definition) j.definition = { ...fix.result.definition, status: 'active' };
  if (fix.result.script) j.family_script = fix.result.script;
  return j;
}

/** Approve: a Verified model keeps its original and gets an alternate; otherwise the family gets a new version. */
export function approveFix(fix: Fix): { kind: 'alternate' | 'version'; job?: ModelJob; version?: number } {
  const all = allFixes();
  const changes = fix.result.changes.map((c) => ({ key: c.key, label: c.label, old: c.old, new: c.new }));
  let out: { kind: 'alternate' | 'version'; job?: ModelJob; version?: number };
  if (fix.request.verified) {
    const m = { name: fix.request.model, manifest: { family: fix.request.family, job: fix.request.job } } as unknown as LoadedModel;
    const { name } = editName(m, true);
    const job = fixedJob(fix, name);
    job.edit = { of: fix.request.model, kind: 'alternate', date: new Date().toISOString(), verified_original: true, changes };
    job.doc_estimates = [...((fix.request.job.doc_estimates as string[]) ?? []), `Checked by ${fix.result.via}: ${fix.result.summary}`];
    recordEdit({ name, of: fix.request.model, kind: 'alternate', date: new Date().toISOString(), changes, job });
    out = { kind: 'alternate', job };
  } else {
    const v = addVersion(fix.request.family, {
      note: `Check this part (${fix.result.via}): ${fix.result.summary}`,
      changes: fix.result.changes.map((c) => ({ kind: 'value' as const, key: c.key, label: c.label, old: c.old, new: c.new, where: c.where })),
      definition: fix.result.definition, script: fix.result.script,
    });
    out = { kind: 'version', version: v.version };
  }
  saveFixes(all.map((f) => (f.request.id === fix.request.id ? { ...f, status: 'approved' } : f)));
  return out;
}
export function rejectFix(fix: Fix) { saveFixes(allFixes().map((f) => (f.request.id === fix.request.id ? { ...f, status: 'rejected' } : f))); }

// ---------------------------------------------------------------- routes to Claude
export interface Route { name: 'claude_code' | 'api' | 'folder' | 'none'; detail: string }
export async function pickRoute(hasKey: boolean): Promise<Route> {
  if (isDesktop()) {
    const { invoke } = await import('@tauri-apps/api/core');
    const cc = await invoke<string>('find_claude_code').catch(() => '');
    if (cc) return { name: 'claude_code', detail: cc };
  }
  if (hasKey) return { name: 'api', detail: 'Claude API (claude-opus-5-5) with your key' };
  if (isDesktop()) {
    const { invoke } = await import('@tauri-apps/api/core');
    const d = await invoke<string>('check_folder', { id: 'probe' }).catch(() => '');
    if (d) return { name: 'folder', detail: d.replace(/[\\/]probe$/, '') };
  }
  return { name: 'none', detail: 'No Claude Code, no API key and no shared models folder (iCloud Drive or Dropbox) found on this computer.' };
}

/** The files a check request is made of (Claude Code work folder or the shared checks folder). */
export function requestFiles(req: CheckRequest, screenshotPng?: string): Record<string, string> {
  const f: Record<string, string> = {
    'request.json': JSON.stringify(req, null, 1),
    'README.md': `# Check this part: ${req.model}\n\nNote from the person: ${req.note}\n\n${INSTRUCTIONS}\n\nWrite result.json in this folder:\n{"summary": "...", "verdict": "fixed|already_correct|need_documents", "changes": [{"key","label","old","new","where"}], "definition_json": "<complete fixed definition JSON text, or empty>", "script": "<complete fixed family script, or empty>", "sources": ["..."]}\n`,
  };
  if (req.definition) f['definition.json'] = JSON.stringify(req.definition, null, 1);
  if (screenshotPng) f['screenshot.png.b64'] = screenshotPng;
  return f;
}

export async function sendClaudeCode(req: CheckRequest, screenshotPng?: string): Promise<CheckResult> {
  const { invoke } = await import('@tauri-apps/api/core');
  const prompt = `Read README.md and request.json in this folder${screenshotPng ? ' (screenshot.png is what the person saw)' : ''}. ${req.script_family ? `The current script is blender/families/${req.script_family}.py in the Opening Builder 3D program folder given in request.json built_from; if you cannot find it, ask for it via need_documents.` : 'definition.json is the part definition in use.'} Check the part against the manufacturer documents and write result.json as README.md describes. Do not change any other file.`;
  const out = await invoke<string>('run_claude_code', { id: req.id, files: requestFiles(req, screenshotPng), prompt });
  return parseResult(JSON.parse(out), req, 'Claude Code');
}

export async function sendFolder(req: CheckRequest, screenshotPng?: string): Promise<string> {
  const { invoke } = await import('@tauri-apps/api/core');
  return invoke<string>('save_check_request', { id: req.id, files: requestFiles(req, screenshotPng) });
}
/** Pick up a result a Claude chat (or Claude Code elsewhere) left in the shared checks folder. */
export async function readFolderResult(req: CheckRequest): Promise<CheckResult | null> {
  const { invoke } = await import('@tauri-apps/api/core');
  const t = await invoke<string>('read_check_result', { id: req.id }).catch(() => '');
  return t ? parseResult(JSON.parse(t), req, 'Claude chat (shared folder)') : null;
}
const PKEY = 'obm.checks.waiting';
export const waitingChecks = (): CheckRequest[] => { try { return JSON.parse(localStorage.getItem(PKEY) ?? '[]'); } catch { return []; } };
export function setWaiting(reqs: CheckRequest[]) { localStorage.setItem(PKEY, JSON.stringify(reqs)); }
