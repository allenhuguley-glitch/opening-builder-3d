import type { CatalogItem } from '../catalog/series';
import { blenderFinish } from '../catalog/series';
import { BUNDLED, createScriptFamily, history } from '../models/definitions';
import type { LoadedModel, ModelJob } from '../models/types';
import { recordBuild } from '../family/editor';
import { isDesktop } from '../io/docs';
import type { DocRef } from '../research/docindex';
import type { Page } from '../research/read';

/**
 * A new product no family builds (person's choices 12/13 and 12/14): Claude builds it ONCE with the matching
 * SKILL (mortise-lockbody-creator, cylindrical-lockbody-creator, exit-device-creator, surface-closer-creator,
 * build-closer-model, hinge-creator, lever-creator): it writes or extends that skill's Blender script from the
 * manufacturer documents and the parts manual. A kind with no skill yet gets a new skill, written for the
 * person's review. The program builds the script in Blender, checks every documented dimension and the parts
 * manual list, the person approves, and every product of the family then builds from that script offline.
 * No drafting, no shapes copied from another maker, no metered estimates (rollback 12/14).
 */
/** Which skill (and which bundled script of it) a kind of product is built with; first match wins. */
const SKILLS: [RegExp, RegExp, string, string][] = [
  [/^Locks$/, /mortise/i, 'mortise-lockbody-creator', 'lock_ml2000'],
  [/^Locks$/, /cylindrical|bored|tubular/i, 'cylindrical-lockbody-creator', 'lock_10x'],
  [/^Exit devices$/, /trim/i, 'lever-creator', 'lever_trim'],
  [/^Exit devices$/, /./, 'exit-device-creator', 'exit_80'],
  [/^Closers$/, /surface|parallel|closer/i, 'surface-closer-creator', 'closer_dc8000'],
  [/^Hinges$/, /butt|5 knuckle|knuckle/i, 'hinge-creator', 'hinge_5k'],
  [/^(Trim|Levers?)$/, /./, 'lever-creator', 'lever_trim'],
];
export function skillFor(item: CatalogItem): { skill: string; example: string } | null {
  for (const [cat, desc, skill, example] of SKILLS) if (cat.test(item.category) && desc.test(item.description)) return { skill, example };
  return null;
}
const slugId = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
export const familyId = (item: CatalogItem) => {
  const id = slugId(`${item.manufacturer}_${item.series && /\d/.test(item.series) ? item.series : item.pn.split(' ')[0]}`);
  return /^[a-z]/.test(id) ? id.slice(0, 40) : ('f_' + id).slice(0, 40);
};

// the skills and their scripts travel with the program (blender/skills, blender/families)
let SKILL_TEXT: Record<string, string> = {}, SCRIPT_TEXT: Record<string, string> = {};
try {
  SKILL_TEXT = import.meta.glob('../../blender/skills/*.md', { query: '?raw', import: 'default', eager: true }) as Record<string, string>;
  SCRIPT_TEXT = import.meta.glob('../../blender/families/*.py', { query: '?raw', import: 'default', eager: true }) as Record<string, string>;
} catch { /* outside Vite (tests) */ }
const fileText = (all: Record<string, string>, name: string) => Object.entries(all).find(([k]) => k.endsWith('/' + name))?.[1];

export const NEW_FAMILY_INSTRUCTIONS = `You are building a NEW product family for Opening Builder 3D, a desktop program that builds true-to-scale
manufacturer door-hardware models in Blender. Every product is built by a SKILL's Blender script (blender/families/*.py,
one build(job) function returning the manifest, using blender/obm_core.py), written from the manufacturer's documents
and parts manual. The skill scripts are the only source of truth: no copying another maker's shapes, no generic
templates, no estimates passed off as dimensions.

What to do:
- request.json names the skill for this kind ("skill") and the program's existing script of that skill ("example_script",
  in the blender/families folder you were given, with its helpers). Read the skill (skill-<name>.md here) and follow it
  exactly, at the standard of the existing script. Write ONE new family script for this product (and the rest of its
  family: every function, hand and option the documents give), as family_script.py in this folder.
- If request.json "skill" is null, no skill exists for this kind: write the new skill first (new_skill.md, in the same
  form as the other skills: when to use, sources, method, parts and dimensions, checks), then the script that follows it.
  The person reviews the new skill before anything is kept.

Sources (real products, real sources only):
- The documents in request.json come from the person's Master Document Index. Each is in this folder as the PDF
  ("file", read it with the Read tool: it shows the drawings) and as page-by-page text ("text_file"). Do not fetch
  these PDFs from the web (raw streams). Search the manufacturer's own site only for what is still missing. Never
  invent a dimension: a value no document gives means verdict need_documents, naming the document needed.
- Some makers print the template inside the installation instructions (Securitron as a rule): read those as templates.
- STANDING RULE: the manufacturer's PARTS MANUAL gives the full breakdown. Every item is a separate part of the model
  (named, tagged with item number, description and part number) or listed in parts_check as not modeled with the
  reason. Parts that move in the manual move in the model (manifest motions); exploded positions follow the manual.
  If the maker publishes no parts manual (common for electrified hardware such as Securitron), the parts list in the
  installation instructions is the breakdown; say so in the manifest source.

The script's manifest must carry, like the existing scripts: "family", "part_number", "source" (every document used),
"published" (one check per documented dimension, labelled with the document and value), "parts_check" (manual items
vs model parts), "motions". File names: MFR_Series-Product_Part_Hand_v01.

If you can run Blender (request.json "blender"), build your script for the requested product and fix it until every
published check passes and parts_check has no MISSING item. Then write result.json (format in README.md).`;

export interface NewFamilyRequest {
  id: string; date: string; family: string;
  product: { pn: string; manufacturer: string; series: string; category: string; description: string; options: Record<string, string> };
  skill: string | null;               // the skill this kind is built with (null: none yet, Claude writes one)
  example_script: string | null;      // the program's script of that skill (blender/families/<name>.py)
  documents: { title: string; url: string; kind: string; local?: string; from: string; file?: string; text_file?: string }[];
  document_text: { title: string; pages: { n: number; lines: string[] }[] }[];
  attachments?: string[];
  blender?: string;
}
export interface NewFamilyResult {
  id: string; family: string; summary: string; verdict: 'built' | 'need_documents'; via: string; sources: string[];
  script?: string; reference_job?: Record<string, unknown>; skill?: string | null; new_skill?: string;
}

const newId = () => 'new-' + new Date().toISOString().slice(0, 10) + '-' + Math.random().toString(36).slice(2, 8);
const MAX_TEXT = 400_000;
const MAX_PDF = 40 * 1024 * 1024;
const ATTACH = new Map<string, Record<string, string>>();
const slug = (t: string) => t.replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60);
function b64(buf: ArrayBuffer): string {
  const u = new Uint8Array(buf); let s = '';
  for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode(...u.subarray(i, i + 0x8000));
  return btoa(s);
}

export function buildNewFamilyRequest(item: CatalogItem, docs: DocRef[], texts: { doc: DocRef; pages: Page[]; bytes?: ArrayBuffer }[], blender = ''): NewFamilyRequest {
  const files: Record<string, string> = {};
  const names = new Map<string, { file?: string; text_file?: string }>();
  let pdfLeft = MAX_PDF;
  texts.forEach(({ doc, pages, bytes }, i) => {
    const base = `doc-${String(i + 1).padStart(2, '0')}-${slug(doc.title)}`;
    const n: { file?: string; text_file?: string } = {};
    if (pages.length) { files[base + '.txt'] = pages.map((p) => `=== page ${p.n} ===\n${p.lines.join('\n')}`).join('\n\n'); n.text_file = base + '.txt'; }
    if (bytes && bytes.byteLength <= pdfLeft) { pdfLeft -= bytes.byteLength; files[base + '.pdf.b64'] = b64(bytes); n.file = base + '.pdf'; }
    names.set(doc.url, n);
  });
  let left = MAX_TEXT;
  const document_text = texts.map(({ doc, pages }) => {
    const ps: { n: number; lines: string[] }[] = [];
    for (const p of pages) { const n = p.lines.join('\n').length; if (n > left) break; left -= n; ps.push(p); }
    return { title: doc.title, pages: ps };
  });
  const sk = skillFor(item);
  const id = newId();
  const skillText = sk && fileText(SKILL_TEXT, sk.skill + '.md');
  if (skillText) files[`skill-${sk!.skill}.md`] = skillText;
  const scriptText = sk && fileText(SCRIPT_TEXT, sk.example + '.py');
  if (scriptText) files[`example_script-${sk!.example}.py`] = scriptText;
  ATTACH.set(id, files);
  return {
    id, date: new Date().toISOString(), family: familyId(item), attachments: Object.keys(files).map((f) => f.replace(/\.b64$/, '')),
    product: { pn: item.pn, manufacturer: item.manufacturer, series: item.series, category: item.category, description: item.description, options: item.options },
    skill: sk?.skill ?? null, example_script: sk ? `blender/families/${sk.example}.py` : null,
    documents: docs.map((d) => ({ title: d.title, url: d.url, kind: d.kind, from: d.from, ...(d.local ? { local: d.local } : {}), ...(names.get(d.url) ?? {}) })),
    document_text, ...(blender ? { blender } : {}),
  };
}

/** Check what Claude returned before anything is built or shown. */
export function parseNewFamily(input: unknown, req: NewFamilyRequest, via: string): NewFamilyResult {
  const o = input as Record<string, unknown>;
  if (!o || typeof o.summary !== 'string' || !['built', 'need_documents'].includes(String(o.verdict))) throw new Error('summary and verdict (built | need_documents) are required');
  const res: NewFamilyResult = { id: req.id, family: req.family, summary: o.summary, verdict: o.verdict as NewFamilyResult['verdict'], via, skill: req.skill,
    sources: Array.isArray(o.sources) ? o.sources.map(String) : [] };
  if (o.verdict === 'built') {
    const script = String(o.script ?? '');
    if (!/^def build\(job/m.test(script)) throw new Error('verdict built needs the family script (a build(job) function, like the skill scripts)');
    if (!/published/.test(script) || !/parts_check/.test(script)) throw new Error('the script must return published checks (documented dimensions) and parts_check (parts manual list)');
    const ref = o.reference_job;
    if (!ref || typeof ref !== 'object') throw new Error('reference_job is required: the job (codes, hand, name) for the requested product');
    if (!req.skill && typeof o.new_skill !== 'string') throw new Error('no skill exists for this kind: new_skill (the skill text) is required for review');
    res.script = script; res.reference_job = ref as Record<string, unknown>;
    if (typeof o.new_skill === 'string' && o.new_skill.trim()) res.new_skill = o.new_skill;
  }
  return res;
}

export function requestFiles(req: NewFamilyRequest): Record<string, string> {
  const f: Record<string, string> = {
    'request.json': JSON.stringify(req, null, 1),
    'README.md': `# New family: ${req.family} (${req.product.manufacturer} ${req.product.pn})\n\n${NEW_FAMILY_INSTRUCTIONS}\n\n` +
      `To build and measure (if Blender is available): write job.json = {"family": "${req.family}", "name": "test", "part_number": "${req.product.pn}", "family_script": <the text of family_script.py>, ...product codes}, then\n` +
      `  "${req.blender ?? 'blender'}" -b --factory-startup -P <program folder>/blender/build_part.py -- job.json out\n` +
      `out/test.json is the manifest: every part's size, each published check and the parts check.\n\n` +
      `Write result.json in this folder:\n{"summary": "...", "verdict": "built|need_documents", "script": "<the complete text of family_script.py>", "reference_job": {"name": "MFR_Series-Product_Part_Hand_v01", "hand": "RH", ...codes}, "new_skill": "<only when request.json skill is null>", "sources": ["document title, id, URL", ...]}\n`,
  };
  Object.assign(f, ATTACH.get(req.id) ?? {});
  return f;
}

export async function sendNewFamilyClaudeCode(req: NewFamilyRequest): Promise<NewFamilyResult> {
  const { invoke } = await import('@tauri-apps/api/core');
  const prompt = `Read README.md, request.json, the skill (skill-*.md) and the example script (example_script-*.py) in this folder, the manufacturer documents beside them (doc-*.pdf with the Read tool, doc-*.txt), and the program's scripts in the blender folder you were given (obm_core.py, families/). Build the new family as README.md says and write result.json. Do not change any other file.`;
  const out = await invoke<string>('run_claude_code', { id: req.id, files: requestFiles(req), prompt, allowBlender: true });
  return parseNewFamily(JSON.parse(out), req, 'Claude Code');
}

/** The documents' PDFs as document blocks for the API (drawings included), up to about 20 MB. */
function pdfBlocks(files: Record<string, string>) {
  let left = 27_000_000;   // base64 characters
  return Object.entries(files).filter(([n]) => n.endsWith('.pdf.b64')).flatMap(([n, data]) => {
    if (data.length > left) return [];
    left -= data.length;
    return [{ type: 'document' as const, title: n.replace(/\.b64$/, ''), source: { type: 'base64' as const, media_type: 'application/pdf' as const, data } }];
  });
}

export async function askNewFamilyApi(req: NewFamilyRequest): Promise<NewFamilyResult> {
  const { apiKey } = await import('./claude-api');
  const key = apiKey();
  if (!key) throw new Error('No Claude API key set (Changes tab > Claude settings).');
  const Anthropic = (await import('@anthropic-ai/sdk')).default;
  const { betaTool } = await import('@anthropic-ai/sdk/helpers/beta/json-schema');
  let fetchImpl: typeof fetch | undefined;
  try { fetchImpl = (await import('@tauri-apps/plugin-http')).fetch as unknown as typeof fetch; } catch { fetchImpl = undefined; }
  const client = new Anthropic({ apiKey: key, dangerouslyAllowBrowser: true, ...(fetchImpl ? { fetch: fetchImpl } : {}) });
  let result: NewFamilyResult | null = null, lastError = '';
  const submit = betaTool({
    name: 'submit_family',
    description: 'Return the new family: the complete Blender script written with the matching skill from the manufacturer documents and the parts manual. Call once when done; if it is not accepted, fix what the message says and call again.',
    inputSchema: {
      type: 'object',
      properties: {
        summary: { type: 'string', description: 'What was built, from which documents, and every estimate.' },
        verdict: { type: 'string', enum: ['built', 'need_documents'] },
        script: { type: 'string', description: 'The complete family script (build(job) returning the manifest); empty for need_documents.' },
        reference_job: { type: 'object', description: 'The job for the requested product: name, hand and codes.' },
        new_skill: { type: 'string', description: 'Only when no skill exists for this kind: the new skill text for the person to review.' },
        sources: { type: 'array', items: { type: 'string' } },
      },
      required: ['summary', 'verdict', 'script', 'reference_job', 'sources'],
    },
    run: async (input) => {
      try { result = parseNewFamily(input, req, 'Claude API'); return 'Received.'; } catch (e) { lastError = String(e); return [{ type: 'text', text: `Not accepted: ${lastError}. Fix it and call submit_family again.` }]; }
    },
  });
  const files = requestFiles(req);
  const extra = Object.entries(files).filter(([n]) => n.endsWith('.md') && n.startsWith('skill-') || n.startsWith('example_script-')).map(([n, t]) => `${n}:\n${t}`).join('\n\n');
  const text = `${files['README.md']}\n\nrequest.json:\n${files['request.json']}\n\n${extra}\n\nThe documents are attached above. When done, call submit_family.`;
  const runner = client.beta.messages.toolRunner({
    model: 'claude-opus-5-5', max_tokens: 128000, stream: true, max_iterations: 40,
    thinking: { type: 'adaptive' }, output_config: { effort: 'high' },
    betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default',
    tools: [submit, { type: 'web_search_20260318', name: 'web_search', max_uses: 15 }, { type: 'web_fetch_20260318', name: 'web_fetch', max_uses: 30 }],
    messages: [{ role: 'user', content: [...pdfBlocks(files), { type: 'text', text }] }],
  });
  for await (const stream of runner) {
    const m = await stream.finalMessage();
    if (m.stop_reason === 'refusal') throw new Error('Claude declined this request.');
    if (result) break;
  }
  if (!result) throw new Error(lastError || 'Claude finished without returning the family.');
  return result;
}

/** The program's own check of the built model: every published dimension and the parts manual list. */
export interface Verdict { pass: number; fail: number; lines: { level: 'PASS' | 'FAIL' | 'WARN'; text: string }[] }
export function verifyBuilt(m: LoadedModel): Verdict {
  const lines: Verdict['lines'] = [];
  const geo = m.manifest.geometry ?? {};
  for (const c of m.manifest.published ?? []) {
    const ms = c.measure as Record<string, unknown>;
    if (ms.kind !== 'size' || !geo[String(ms.node)]) { lines.push({ level: 'WARN', text: `${c.label}: measured by the program's validators` }); continue; }
    const got = geo[String(ms.node)].dims_in['xyz'.indexOf(String(ms.axis))];
    const tol = Number(c.tol ?? 0.02);
    const ok = ms.cmp === 'max' ? got <= c.value + tol : Math.abs(got - c.value) <= tol;
    lines.push({ level: ok ? 'PASS' : 'FAIL', text: `${c.label}: model ${got.toFixed(4)} in, document ${c.value}` });
  }
  const pc = m.manifest.parts_check;
  if (!pc) lines.push({ level: 'FAIL', text: 'No parts manual check: every family must list the manual items (standing rule).' });
  else {
    for (const r of pc.manual) lines.push({ level: r.status === 'in model' ? 'PASS' : r.status.startsWith('MISSING') ? 'FAIL' : 'WARN', text: `Parts manual item ${r.item} ${r.part_number} ${r.description}: ${r.status}` });
    if (pc.untagged.length) lines.push({ level: 'WARN', text: `Parts not tied to a parts-manual item: ${pc.untagged.join(', ')}` });
  }
  if (!m.manifest.motions || !Object.keys(m.manifest.motions).length) lines.push({ level: 'WARN', text: 'No moving parts declared.' });
  return { pass: lines.filter((l) => l.level === 'PASS').length, fail: lines.filter((l) => l.level === 'FAIL').length, lines };
}

/** The job for the requested product with Claude's script (preview before approval). */
export function newFamilyJob(res: NewFamilyResult, item: CatalogItem): ModelJob {
  const ref = res.reference_job ?? {};
  const job: ModelJob = { ...ref, family: res.family, family_script: res.script, part_number: item.pn, finish: blenderFinish(item.options.finish ?? ''),
    name: typeof ref.name === 'string' ? ref.name : `${item.manufacturer.replace(/\W+/g, '')}_${item.pn.split(' ')[0]}_Part_RH_v01` } as ModelJob;
  return job;
}

/** Approve: the script is saved as the family's version 1 (with its new skill, if one was written); later products
 *  of the family build from it offline. */
export function approveNewFamily(res: NewFamilyResult, item: CatalogItem) {
  if (BUNDLED[res.family] || history(res.family).some((v) => v.date)) throw new Error(`${res.family} already exists`);
  const v = createScriptFamily(res.family, res.script!, `New family written by ${res.via} with the ${res.skill ?? 'new'} skill from ${res.sources.slice(0, 3).join('; ') || 'the manufacturer documents'}; checked by the program; approved`,
    res.new_skill ? { name: `${res.family} (new skill)`, text: res.new_skill } : undefined);
  const j = newFamilyJob(res, item); delete j.family_script;
  recordBuild(j);
  return v;
}

// pending results (shown again after a restart until approved or rejected)
const KEY = 'obm.newfamilies';
export const pendingNewFamilies = (): { item: CatalogItem; result: NewFamilyResult; date: string }[] => { try { return JSON.parse(localStorage.getItem(KEY) ?? '[]'); } catch { return []; } };
export function keepPending(item: CatalogItem, result: NewFamilyResult) {
  localStorage.setItem(KEY, JSON.stringify([...pendingNewFamilies().filter((p) => p.item.pn !== item.pn), { item, result, date: new Date().toISOString() }]));
}
export function dropPending(pn: string) { localStorage.setItem(KEY, JSON.stringify(pendingNewFamilies().filter((p) => p.item.pn !== pn))); }
export const canUseClaude = () => isDesktop();
