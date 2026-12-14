import type { CatalogItem } from '../catalog/series';
import { blenderFinish } from '../catalog/series';
import { BUNDLED, active, type Definition } from '../models/definitions';
import type { LoadedModel, ModelJob } from '../models/types';
import { checkDefinition, productJob, saveFamily, recordBuild, OPS, FUNCS } from '../family/editor';
import { isDesktop } from '../io/docs';
import type { DocRef } from '../research/docindex';
import type { Page } from '../research/read';
import { baseFamilyFor, draftId } from '../research/draftfamily';

/**
 * A new design (no family builds it): Claude builds the family from the manufacturer documents, the program
 * checks what Claude wrote, the person approves, and from then on every product of the family builds offline.
 * (Person's choice 12/13: "Claude builds, program reuses".)
 *   1. Generate gathers the documents (Master Document Index first) and their text, and sends them with the
 *      family format to Claude Code on this computer, or to the Claude API with the user's key.
 *   2. Claude writes one part definition (the same format as every family), from the template, the parts
 *      manual (every item, part number, which parts move) and the installation instructions.
 *   3. The program checks it: the family editor checks, a Blender build, every published dimension measured
 *      on the model, and the parts manual list against the model's parts.
 *   4. Approve saves it as a new family (version 1). Nothing is saved before.
 */
export const NEW_FAMILY_INSTRUCTIONS = `You are building a NEW part family for Opening Builder 3D, a desktop program that builds true-to-scale
manufacturer door-hardware models in Blender from part definitions (JSON data, one builder: blender/obm_define.py).
No family builds this product yet. Write ONE complete part definition for it, at the standard of the program's
existing families (blender/definitions/*.json, e.g. lock_8200, lock_ml2000, exit_80, closer_dc8000).

Sources (real products, real sources only):
- Use the documents listed in request.json first (they come from the person's Master Document Index). Each one is
  in this folder twice: the PDF itself ("file", read it with the Read tool, which shows the drawings page by
  page) and its text as the program read it ("text_file", page by page). Do not fetch these PDFs from the web:
  web fetch returns raw PDF streams. Search the manufacturer's own site only for what is still missing, and
  name it in result.json if you cannot read it. Never invent a dimension.
- Some makers print the template inside the installation instructions (Securitron does this as a rule): read
  installation instructions as template drawings for those.
- STANDING RULE: use the manufacturer's PARTS MANUAL for a full breakdown. Every item in it is either a part of
  the model (tagged with its item number, description and part number through tag_rules) or listed in
  manual_items as not modeled with the reason. Parts that move in the manual move in the model (extra.motions),
  exploded positions follow the manual's exploded view (explode vectors), internal parts are marked internal.
- If the maker publishes no parts manual with item numbers (common for electrified hardware such as Securitron),
  the parts list printed in the installation instructions (kit contents, "parts supplied", exploded views, with
  part numbers where shown) is the parts breakdown: use it the same way, and say in "source" that it is the
  installation instructions' parts list because no parts manual exists. Do not answer need_documents only
  because there is no separate parts manual.
- A value no document gives may only be a metered estimate: scaled from a documented part, saying which part,
  which dimension and the ratio. List every estimate in "estimates".

The definition:
- "family": the id in request.json; "status": "active"; "version": 1; "source": every document used (title, id).
- "params": every ordering option of the product (function, hand, lever, ...) and every dimension, each with
  label, unit, default and required. Dimensions are inches.
- "parts": every part, built only from the builder's shape operations (see OPS in request.json, and
  blender/obm_define.py). Separate objects per manufacturer part, true to the drawings.
- "published": checks the program measures on the built model, one per documented dimension, labelled with the
  document and value (e.g. "Front height (T81166: 8)").
- "naming": {"manufacturer", "series", "part"}; file names are MFR_Series-Product_Part_Hand_v01.
- "reference_jobs": at least the product in request.json, plus one per other function or hand you built.
- Left hand is the mirror of right hand (mirror_x) unless the manual shows different parts.

Before you finish, if you can run Blender (the command is in request.json "blender"), build your definition with
blender/build_part.py and fix it until every published check passes. Then write result.json (format in README.md).
If the documents needed are not available, verdict "need_documents" and name them.`;

export interface NewFamilyRequest {
  id: string; date: string; family: string;
  product: { pn: string; manufacturer: string; series: string; category: string; description: string; options: Record<string, string> };
  example_family: string | null;      // the existing family of the same kind (format and standard to match)
  documents: { title: string; url: string; kind: string; local?: string; from: string; file?: string; text_file?: string }[];
  document_text: { title: string; pages: { n: number; lines: string[] }[] }[];
  attachments?: string[];             // names of the files written beside request.json (the PDFs and their text)
  ops: string[]; funcs: string[]; blender?: string;
}
export interface NewFamilyResult { id: string; summary: string; verdict: 'built' | 'need_documents'; definition?: Definition; sources: string[]; via: string }

const newId = () => 'new-' + new Date().toISOString().slice(0, 10) + '-' + Math.random().toString(36).slice(2, 8);
const MAX_TEXT = 400_000;     // characters of document text sent along (the rest Claude fetches itself)

const MAX_PDF = 40 * 1024 * 1024;   // bytes of PDFs written beside the request
/** The documents' own files, kept beside the request (not in request.json, not in localStorage). */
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
  const id = newId();
  ATTACH.set(id, files);
  return {
    id, date: new Date().toISOString(), family: draftId(item), attachments: Object.keys(files).map((f) => f.replace(/\.b64$/, '')),
    product: { pn: item.pn, manufacturer: item.manufacturer, series: item.series, category: item.category, description: item.description, options: item.options },
    example_family: baseFamilyFor(item),
    documents: docs.map((d) => ({ title: d.title, url: d.url, kind: d.kind, from: d.from, ...(d.local ? { local: d.local } : {}), ...(names.get(d.url) ?? {}) })),
    document_text, ops: OPS.map((o) => `${o.op}: ${o.help}`), funcs: [...FUNCS], ...(blender ? { blender } : {}),
  };
}

/** Check what Claude returned before anything is built or shown. */
export function parseNewFamily(input: unknown, req: NewFamilyRequest, via: string): NewFamilyResult {
  const o = input as Record<string, unknown>;
  if (!o || typeof o.summary !== 'string' || !['built', 'need_documents'].includes(String(o.verdict))) throw new Error('summary and verdict (built | need_documents) are required');
  let definition: Definition | undefined;
  const dj = o.definition_json ?? o.definition;
  if (o.verdict === 'built') {
    if (!dj) throw new Error('verdict built needs definition_json');
    definition = (typeof dj === 'string' ? JSON.parse(dj) : dj) as Definition;
    if (definition.family !== req.family) throw new Error(`definition family must be ${req.family}`);
    if (!Array.isArray(definition.parts) || !definition.parts.length || typeof definition.params !== 'object') throw new Error('definition needs params and parts');
    if (!Array.isArray(definition.published) || !definition.published.length) throw new Error('definition needs published checks (the documented dimensions)');
    if (!definition.source) throw new Error('definition needs its source documents');
    const bad = checkDefinition(definition).filter((n) => n.level === 'FAIL');
    if (bad.length) throw new Error('family editor check: ' + bad.map((n) => `${n.where}: ${n.text}`).join(' | '));
    definition.status = 'active'; definition.version = 1;
  }
  return { id: req.id, summary: o.summary, verdict: o.verdict as NewFamilyResult['verdict'], definition, sources: Array.isArray(o.sources) ? o.sources.map(String) : [], via };
}

export function requestFiles(req: NewFamilyRequest): Record<string, string> {
  const ex = req.example_family ? (active(req.example_family) ?? BUNDLED[req.example_family]) : null;
  const f: Record<string, string> = {
    'request.json': JSON.stringify(req, null, 1),
    'README.md': `# New family: ${req.family} (${req.product.manufacturer} ${req.product.pn})\n\n${NEW_FAMILY_INSTRUCTIONS}\n\n` +
      `To build and measure (if Blender is available): write job.json = {"family": "${req.family}", "name": "test", "part_number": "${req.product.pn}", "definition": <your definition>, ...product codes}, then\n` +
      `  "${req.blender ?? 'blender'}" -b --factory-startup -P <program folder>/blender/build_part.py -- job.json out\n` +
      `out/test.json lists every part's size and each published check.\n\n` +
      `Write result.json in this folder:\n{"summary": "...", "verdict": "built|need_documents", "definition_json": "<the complete definition JSON text>", "sources": ["document title, id, URL", ...]}\n`,
  };
  Object.assign(f, ATTACH.get(req.id) ?? {});
  if (ex) f['example_definition.json'] = JSON.stringify({ ...ex, reference_jobs: (ex.reference_jobs as unknown[] | undefined)?.slice(0, 2) }, null, 1);
  return f;
}

export async function sendNewFamilyClaudeCode(req: NewFamilyRequest): Promise<NewFamilyResult> {
  const { invoke } = await import('@tauri-apps/api/core');
  const prompt = `Read README.md, request.json and example_definition.json in this folder, the manufacturer documents beside them (doc-*.pdf with the Read tool, doc-*.txt), and the program's builder and families in the blender folder you were given (obm_define.py, definitions/*.json). Build the new family as README.md says and write result.json. Do not change any other file.`;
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
    description: 'Return the new part family: the complete definition JSON, built from the manufacturer documents and the parts manual. Call once when done; if it is not accepted, fix what the message says and call again.',
    inputSchema: {
      type: 'object',
      properties: {
        summary: { type: 'string', description: 'What was built, from which documents, and every estimate.' },
        verdict: { type: 'string', enum: ['built', 'need_documents'] },
        definition_json: { type: 'string', description: 'The complete definition JSON text (empty for need_documents).' },
        sources: { type: 'array', items: { type: 'string' } },
      },
      required: ['summary', 'verdict', 'definition_json', 'sources'], additionalProperties: false,
    },
    run: async (input) => {
      try { result = parseNewFamily(input, req, 'Claude API'); return 'Received.'; } catch (e) { lastError = String(e); return [{ type: 'text', text: `Not accepted: ${lastError}. Fix it and call submit_family again.` }]; }
    },
  });
  const files = requestFiles(req);
  const text = `${files['README.md']}\n\nrequest.json:\n${files['request.json']}\n\n${files['example_definition.json'] ? `example_definition.json (an existing family of the same kind: format and standard to match, not its dimensions):\n${files['example_definition.json']}` : ''}\n\nWhen done, call submit_family.`;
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

/** The job for the requested product with Claude's definition (preview before approval). */
export function newFamilyJob(res: NewFamilyResult, item: CatalogItem): ModelJob {
  const d = res.definition!;
  const ref = ((d.reference_jobs as Record<string, unknown>[] | undefined) ?? []).find((j) => String(j.part_number ?? '').startsWith(item.pn.split(' ')[0])) ?? {};
  const job = productJob(d, { part_number: item.pn, hand: String(ref.hand ?? 'RH'), finish: blenderFinish(item.options.finish ?? '') });
  for (const [k, v] of Object.entries(ref)) if (!['family', 'name', 'part_number', 'finish', 'definition'].includes(k)) (job as Record<string, unknown>)[k] = v;
  if (typeof ref.name === 'string') job.name = ref.name;
  return job;
}

/** Approve: the family is saved (version 1) and this product is listed in the Library; later products build offline. */
export function approveNewFamily(res: NewFamilyResult, item: CatalogItem) {
  const v = saveFamily(res.definition!, `New family built by ${res.via} from ${res.sources.slice(0, 3).join('; ') || 'the manufacturer documents'}; checked by the program; approved`);
  recordBuild(newFamilyJob(res, item));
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
