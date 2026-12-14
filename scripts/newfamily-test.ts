/** New design -> Claude builds the family -> the program checks it (no Claude call here: its answer is simulated). */
import { readFileSync, readdirSync } from 'node:fs';
const _store: Record<string, string> = {};
(globalThis as any).localStorage ??= { getItem: (k: string) => _store[k] ?? null, setItem: (k: string, v: string) => { _store[k] = v; }, removeItem: (k: string) => { delete _store[k]; } };
const { registerBundled, history } = await import('../src/models/definitions');
const _dir = new URL('../blender/definitions/', import.meta.url);
registerBundled(Object.fromEntries(readdirSync(_dir).filter((f) => f.endsWith('.json')).map((f) => [f, JSON.parse(readFileSync(new URL(f, _dir), 'utf8'))])));
const { SERIES, enumerate } = await import('../src/catalog/series');
const nf = await import('../src/check/newfamily');

let pass = 0, fail = 0;
const ok = (c: boolean, m: string) => { if (c) pass++; else { fail++; console.log('FAIL ' + m); } };
const item = enumerate(SERIES.find((s) => s.id === 'Best_45H')!).find((x) => x.options.function === 'N')!;
const doc = { mfr: 'Best', title: 'T81166 - 45H and 47H mortise locks dimensional template', url: 'https://dhwsupport.dormakaba.com/hc/article_attachments/111', kind: 'template' as const, from: 'your index' as const };
const req = nf.buildNewFamilyRequest(item, [doc], [{ doc, pages: [{ n: 1, lines: ['line one', 'line two'] }] }], '/Applications/Blender.app/Contents/MacOS/Blender');
ok(req.family === 'best_45h' && req.skill === 'mortise-lockbody-creator' && req.example_script === 'blender/families/lock_ml2000.py', 'request: family id, the matching skill and its script');
ok(req.documents[0].url.includes('111') && req.document_text[0].pages[0].lines.length === 2, 'request carries the MDI documents and their text');
const files = nf.requestFiles(req);
ok(/PARTS MANUAL/.test(files['README.md']) && /build_part\.py/.test(files['README.md']) && /family_script/.test(files['README.md']) && !files['example_definition.json'], 'work folder: skill-script instructions (parts manual rule, Blender build), no definition example');
ok(/no copying another maker/i.test(nf.NEW_FAMILY_INSTRUCTIONS) && /new_skill/.test(nf.NEW_FAMILY_INSTRUCTIONS), 'instructions: skill scripts only, new skill for a new kind');

// a simulated answer: a family script written with the skill
const script = 'from obm_core import tag\n\ndef build(job):\n    return {"family": "best_45h", "published": [], "parts_check": {}}\n';
const refJob = { function: 'N', hand: 'RH', name: 'Best_45H-N_LockBody_RH_v01' };
const res = nf.parseNewFamily({ summary: 's', verdict: 'built', script, reference_job: refJob, sources: ['T81166'] }, req, 'Claude Code');
ok(res.family === 'best_45h' && res.script === script && res.skill === 'mortise-lockbody-creator', 'a skill script is accepted');
const bad = (o: Record<string, unknown>, why: string, r = req) => { try { nf.parseNewFamily(o, r, 'x'); ok(false, 'should refuse: ' + why); } catch { ok(true, why); } };
bad({ summary: 's', verdict: 'built', definition_json: '{}', sources: [] }, 'a definition (no script) is refused');
bad({ summary: 's', verdict: 'built', script: 'print(1)', reference_job: refJob, sources: [] }, 'a script without build(job) is refused');
bad({ summary: 's', verdict: 'built', script: 'def build(job):\n    return {}', reference_job: refJob, sources: [] }, 'a script without published checks and parts_check is refused');
bad({ summary: 's', verdict: 'built', script, sources: [] }, 'no reference job refused');
const fbItem = enumerate(SERIES.find((s) => s.category === 'Flush bolts')!)[0];
const fbReq = nf.buildNewFamilyRequest(fbItem, [], []);
ok(fbReq.skill === null, 'a kind with no skill: request says so');
bad({ summary: 's', verdict: 'built', script, reference_job: refJob, sources: [] }, 'no skill for the kind: the new skill text is required', fbReq);
ok(!!nf.parseNewFamily({ summary: 's', verdict: 'built', script, reference_job: refJob, new_skill: '# flush bolt skill', sources: [] }, fbReq, 'x').new_skill, 'new skill kept for review');
ok(nf.parseNewFamily({ summary: 'need T81602', verdict: 'need_documents', sources: [] }, req, 'x').verdict === 'need_documents', 'need_documents accepted');

const job = nf.newFamilyJob(res, item);
ok(job.family === 'best_45h' && job.name === 'Best_45H-N_LockBody_RH_v01' && (job as any).function === 'N' && job.family_script === script && !job.definition, 'preview job runs the script: ' + job.name);
// the program's check on a built model
const m = { name: job.name, manifest: { family: 'best_45h', geometry: { 'Armor Front': { dims_in: [0.11, 1.25, 8.0] } },
  published: [{ label: 'Front height (T81166: 8)', value: 8, tol: 0.02, measure: { kind: 'size', node: 'Armor Front', axis: 'z' } }, { label: 'Front width', value: 1.25, tol: 0.02, measure: { kind: 'size', node: 'Armor Front', axis: 'y' } }],
  parts_check: { manual: [{ item: '1', description: 'Case', part_number: '40H-1', qty: 1, status: 'in model', objects: ['Case'] }, { item: '9', description: 'Spring', part_number: '40H-9', qty: 1, status: 'MISSING from model', objects: [] }], not_in_manual: [], untagged: [] },
  motions: { lever: { type: 'rotate', axis: [0, 1, 0] } } } } as any;
const v = nf.verifyBuilt(m);
ok(v.pass === 3 && v.fail === 1 && v.lines.some((l) => l.level === 'FAIL' && /Spring/.test(l.text)), 'check: documented dimensions pass, a missing manual item fails: ' + JSON.stringify(v));
const v2 = nf.verifyBuilt({ ...m, manifest: { ...m.manifest, parts_check: undefined } });
ok(v2.lines.some((l) => l.level === 'FAIL' && /parts manual/i.test(l.text)), 'no parts manual check is a FAIL (standing rule)');
nf.keepPending(item, res);
ok(nf.pendingNewFamilies().length === 1, 'kept until approved');
const ver = nf.approveNewFamily(res, item);
ok(ver.version === 1 && history('best_45h').at(-1)?.new_family === true && history('best_45h').at(-1)?.script === script, 'approve saves the new family script, version 1');
const { withDefinition } = await import('../src/models/definitions');
ok(withDefinition({ family: 'best_45h', name: 'x' } as any).family_script === script, 'later products of the family build from the approved script');
ok(!withDefinition({ family: 'lock_8200', name: 'x' } as any).definition, 'bundled families build from their skill script (no definition sent)');
nf.dropPending(item.pn);
// the documents themselves go beside the request: the PDF (Claude Code's Read tool shows the drawings) and its text
const pdf = new TextEncoder().encode('%PDF-1.4 test').buffer as ArrayBuffer;
const req2 = nf.buildNewFamilyRequest(item, [doc], [{ doc, pages: [{ n: 1, lines: ['line one'] }], bytes: pdf }]);
const f2 = nf.requestFiles(req2);
const pdfName = Object.keys(f2).find((n) => n.endsWith('.pdf.b64'));
ok(!!pdfName && atob(f2[pdfName!]).startsWith('%PDF') && req2.documents[0].file === pdfName!.replace(/\.b64$/, ''), 'the PDF is written beside the request: ' + pdfName);
ok(Object.keys(f2).some((n) => n.endsWith('.txt') && /=== page 1 ===/.test(f2[n])) && !!req2.documents[0].text_file, 'its text is written beside it, page by page');
ok(!JSON.stringify(req2).includes(f2[pdfName!]), 'request.json (and the pending list) does not carry the PDF bytes');
ok(/no parts manual/i.test(nf.NEW_FAMILY_INSTRUCTIONS) && /Securitron/.test(nf.NEW_FAMILY_INSTRUCTIONS), 'instructions: installation-instruction parts list when no parts manual; Securitron templates in the installation instructions');
const { seriesTerms } = await import('../src/research/pipeline');
const { rank } = await import('../src/research/docindex');
const m32 = enumerate(SERIES.find((s) => s.manufacturer === 'Securitron')!).find((i) => i.options.model === 'M32')!;
const sdoc = (title: string, kind: 'template' | 'install') => ({ mfr: 'Securitron', title, url: 'https://www.securitron.com/x/' + title.length + '.pdf', kind, from: 'your index' as const });
const got = rank([sdoc('Securitron M62 Electromagnetic Locks Split Strike Template', 'template'), sdoc('Securitron UNL Electric Strike Installation Instructions', 'install'),
  sdoc('Securitron M32,M62,M82B Electromagnetic Locks Operating Manual', 'install'), sdoc('Securitron M32 Electromagnetic Locks Standard Mount Template', 'template')], 'Securitron', seriesTerms(m32), ['parts', 'install', 'template']);
ok(got.length === 2 && got.every((d) => d.title.includes('M32')), 'Securitron M32 finds the M32 documents only (not M62/UNL strike documents): ' + got.map((d) => d.title).join(' | '));
console.log(`new family (Claude builds, program checks): ${pass} pass, ${fail} fail`);
if (fail) process.exit(1);
