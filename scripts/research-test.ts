/** Offline tests for the document reader: index parsing, search parsing, dimension reading. */
import { parseIndex, rank, BUILTIN } from '../src/research/docindex';
import { parseBingRss, parseDuck, filterHits } from '../src/research/search';
import { nums } from '../src/research/read';
import { hinge, get } from '../src/research/recipes';
import { inspect } from '../src/inspect/inspector';
// the Verified test lives in the Inspector; a hinge is checked against its catalog/template parts list (doc_check)
const docCheck = { sources: ['template'], rows: [{ item: '1', description: 'Leaf', part_number: '', qty: 2, status: 'in model', objects: ['Leaf 1', 'Leaf 2'] }], untagged: [] };
// Since the QC gap fix (checks 13-16, 12/15) a synthetic model with no scene can't be Verified (no shape checks, no
// overlay approval); this test is about the values, so 'Verified' here means nothing but those checks stands in the way.
const SHAPE_ONLY = /^(shape checks did not run|overlay render not approved)/;
const statusOf = (vals: { label: string; required: boolean; from: string }[], pass: boolean) => {
  const i = inspect({ name: 't', manifest: { family: 'hinge_5k', doc_check: docCheck } as never, validators: [{ suite: 'Model', subject: 't', check: 'v', status: pass ? 'PASS' : 'FAIL' }], values: vals });
  return i.status === 'Modeled' && i.reasons.every((r) => SHAPE_ONLY.test(r)) ? 'Verified' : i.status;
};
import type { CatalogItem } from '../src/catalog/series';
import { registerBundled } from '../src/models/definitions';
import { readFileSync, readdirSync } from 'node:fs';
const _store: Record<string, string> = {};
(globalThis as any).localStorage ??= { getItem: (k: string) => _store[k] ?? null, setItem: (k: string, v: string) => { _store[k] = v; }, removeItem: (k: string) => { delete _store[k]; } };
const _dir = new URL('../blender/definitions/', import.meta.url);
registerBundled(Object.fromEntries(readdirSync(_dir).filter((f) => f.endsWith('.json')).map((f) => [f, JSON.parse(readFileSync(new URL(f, _dir), 'utf8'))])));

let pass = 0, fail = 0;
const ok = (c: boolean, msg: string) => { if (c) pass++; else { fail++; console.log('FAIL ' + msg); } };
const close = (a: unknown, b: number, t = 1e-3) => typeof a === 'number' && Math.abs(a - b) < t;

// numbers
ok(close(nums('4-1/2 x 4-1/2')[0].v, 4.5), 'mixed fraction');
ok(close(nums('1 29/32')[0].v, 1.90625), 'space fraction');
ok(close(nums('.134 gauge')[0].v, 0.134), 'decimal');
ok(close(nums('114mm')[0].v, 4.488, 0.01), 'mm');

// index: anchors and links inside page scripts
const html = `<script>const DOCS=[{brand:"McKinney",title:"TA2714 4-1/2 Template",url:"https://storage.googleapis.com/aa-americas/dam/AADSS9999"},
{brand:"Sargent",title:"8200 Series Parts Manual",url:"https://example.sargentlock.com/8200-parts.pdf"}];</script>
<a href="https://www.hagerco.com/catalog.pdf">Hager Catalog 2024 - Commercial Hinges</a>`;
const idx = parseIndex(html);
ok(idx.length === 3, 'index finds 3 links, got ' + idx.length);
const mk = idx.find((d) => d.url.includes('AADSS9999'));
ok(mk?.mfr === 'McKinney' && mk.kind === 'template', 'McKinney template from script data: ' + JSON.stringify(mk));
ok(idx.find((d) => d.url.includes('8200'))?.kind === 'parts', 'parts manual kind');
ok(idx.find((d) => d.url.includes('hager'))?.title.includes('Hager Catalog') ?? false, 'anchor title');
const r = rank([...BUILTIN, ...idx], 'McKinney', ['TA2714', '4-1/2 x 4-1/2', 'template'], ['template', 'catalog']);
ok(r.length >= 1 && r[0].from === 'built-in', 'rank picks built-in TA2714 template first');
ok(!r.some((d) => d.mfr === 'Sargent'), 'rank drops other makers');

// search result parsing
const rss = '<rss><channel><item><title>TA2714 Template</title><link>https://storage.googleapis.com/aa-americas/dam/AADSS1</link></item><item><title>x</title><link>https://other.com/a</link></item></channel></rss>';
const hits = parseBingRss(rss); ok(hits.length === 2, 'bing rss');
ok(filterHits(hits, 'McKinney').length === 1, 'manufacturer filter');
const duck = '<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.hagerco.com%2Fx.pdf&amp;rut=1">Hager <b>BB1279</b></a>';
ok(parseDuck(duck)[0]?.url === 'https://www.hagerco.com/x.pdf', 'duck redirect decode');

// hinge reading from synthetic catalog + template text (shape of McKinney tables; real files to confirm)
const it: CatalogItem = { pn: 'TA2714 4 x 4 US26D', manufacturer: 'McKinney', series: 'TA2714', category: 'Hinges', description: '', options: { size: '4 x 4', finish: 'US26D' }, seriesId: 'McKinney_TA2714', source: '', verified: false };
const vals = hinge.start(it);
const doc = { mfr: 'McKinney', title: 'TA2714 4" template', url: 'u', kind: 'template' as const, from: 'built-in' as const };
hinge.read(vals, [
  { n: 1, lines: ['TA2714 4 x 4 .134 8 holes', 'TA2714 4-1/2 x 4-1/2 .134'] },
  { n: 2, lines: ['KNUCKLE DIA .603', 'S = 1-21/32', '.500 1.500 2.500 3.500', 'HOLES 1.000 FROM EDGE  .375 FROM EDGE'] },
], doc, it);
hinge.finish(vals, it);
ok(close(get(vals, 'T').value, 0.134) && get(vals, 'T').from === 'document', 'gauge from catalog line');
ok(close(get(vals, 'D').value, 0.603) && get(vals, 'D').from === 'document', 'barrel dia from template');
ok(close(get(vals, 'S').value, 1.65625), 'S from template');
const holes = get(vals, 'holes').value as number[][];
ok(holes?.length === 4 && close(holes[0][0], 0.5) && close(holes[3][0], 3.5) && get(vals, 'holes').from === 'document', 'hole pattern by symmetry ' + JSON.stringify(holes));
ok(statusOf(vals, true) === 'Verified', 'all from documents -> Verified');
const job = hinge.job(vals, it);
ok(job.name === 'McKinney_TA2714-4x4_Hinge_NA_v01' && (job.params as Record<string, unknown>).H === 4, 'job name and params');

// nothing read -> no metering (rollback 12/14): document values stay empty, the review asks; never Verified
const v2 = hinge.start(it); hinge.finish(v2, it);
ok(get(v2, 'D').value === null && get(v2, 'T').value === null && get(v2, 'S').value === null, 'unread values stay empty (nothing metered or scaled)');
ok(statusOf(v2, true) !== 'Verified', 'not Verified without documents');
ok(get(v2, 'H').from === 'part number' && close(get(v2, 'H').value, 4), 'ordered size untouched');

console.log(`research: ${pass} pass, ${fail} fail`);
if (fail) process.exit(1);
const tpl = (title: string) => ({ mfr: 'McKinney', title, url: 'u', kind: 'template' as const, from: 'built-in' as const });
const it45: CatalogItem = { ...it, pn: 'TA2714 4-1/2 x 4-1/2 US26D', options: { size: '4-1/2 x 4-1/2', finish: 'US26D' } };
ok(!hinge.accept!(BUILTIN[0], it), '4-1/2 template refused for 4 x 4');
ok(hinge.accept!(BUILTIN[0], it45), '4-1/2 template accepted for 4-1/2');
ok(hinge.accept!(tpl('TA2714 4" template 1254040'), it), '4" template accepted for 4 x 4');
console.log(`research (size check): ${pass} pass, ${fail} fail`);
if (fail) process.exit(1);

// ---- Master Document Index records (v0.21): most records have no url; the page builds the link from brand + id.
{
  const { readIndexFile } = await import('../src/research/docindex');
  const { skillFor } = await import('../src/check/newfamily');
  const { notBuilt } = await import('../src/research/pipeline');
  const { seriesTerms } = await import('../src/research/pipeline');
  const { SERIES, enumerate } = await import('../src/catalog/series');
  // a cut-down copy of the index's layout (made-up ids)
  const mdi = `<script>var DOCS = [{"i": "111", "k": "Template", "t": "T81166 - 45H and 47H mortise locks dimensional template", "n": "", "b": "BST", "dn": "T81166"},
{"i": "112", "k": "Template", "t": "G12 T81623 - 45HZ electronic mortise locks template", "n": "", "b": "BST", "dn": "T81623"},
{"i": "113", "k": "Manual", "t": "T81602 - 40H series service manual", "n": "", "b": "BST", "dn": "T81602"},
{"i": "1014667", "k": "Parts Manual", "t": "8200 Series Mortise Lock Parts Manual", "n": "", "b": "SAR"},
{"i": "PH-1", "k": "Catalog", "t": "Precision 2000 Catalog", "n": "", "b": "PRC", "url": "https://www.bestaccess.com/x/PH-1.pdf"}];
var BASES = {CR:"https://www.corbinrusswin.com/en/view-pdf?id=AADSS", SAR:"https://www.sargentlock.com/en/view-pdf?id=AADSS"};
var BRANDNAME = {CR:"Corbin Russwin", SAR:"SARGENT", PRC:"Precision", BST:"BEST"};
var LOCAL = {"PRC|PH-1": "_MDI%20Local%20Copies/Precision/PH-1%20Catalog.pdf"};</script>`;
  const docs = readIndexFile(mdi, '/Users/me/Dropbox/Claude Master/Master Document Index.html');
  ok(docs.length === 5, 'MDI: 5 records read, got ' + docs.length);
  const t81166 = docs.find((d) => d.title.startsWith('T81166'));
  ok(t81166?.mfr === 'Best' && t81166.kind === 'template' && t81166.url === 'https://dhwsupport.dormakaba.com/hc/article_attachments/111', 'MDI: Best template link built from the id: ' + JSON.stringify(t81166));
  ok(docs.find((d) => d.mfr === 'Sargent')?.url === 'https://www.sargentlock.com/en/view-pdf?id=AADSS1014667', 'MDI: Sargent link from BASES');
  ok(docs.find((d) => d.mfr === 'Precision')?.local === '/Users/me/Dropbox/Claude Master/_MDI Local Copies/Precision/PH-1 Catalog.pdf', 'MDI: local copy resolved next to the index');
  const best45 = enumerate(SERIES.find((s) => s.id === 'Best_45H')!).find((x) => x.options.function === 'N')!;
  const terms = seriesTerms(best45);
  ok(terms.join() === '45H,40H,mortise', 'series terms 45H, 40H, mortise: ' + terms);
  const found = rank(docs, 'Best', terms, ['parts', 'template', 'install', 'cutsheet', 'catalog']);
  ok(found[0]?.title.startsWith('T81166') || found[0]?.title.startsWith('T81602'), 'Best 45H: its template / 40H service manual first: ' + found.map((d) => d.title).join(' | '));
  ok(found.findIndex((d) => d.title.includes('45HZ')) > found.findIndex((d) => d.title.startsWith('T81166')), '45HZ (another product) ranks below 45H');
  ok(!found.some((d) => d.mfr === 'Sargent'), 'no other maker');

  // ---- no skill script builds Best 45H: nothing is drafted; Claude builds it with the mortise lock skill (rollback 12/14)
  ok(skillFor(best45)?.skill === 'mortise-lockbody-creator', 'Best 45H is built with the mortise-lockbody-creator skill');
  ok(/Build with Claude/.test(notBuilt(best45)), 'Best 45H: not built, Build with Claude named: ' + notBuilt(best45));
  const fb = enumerate(SERIES.find((s) => s.category === 'Flush bolts')!)[0];
  ok(skillFor(fb) === null, 'flush bolt: no skill yet (Claude writes a new skill for review)');
  console.log(`research (MDI): ${pass} pass, ${fail} fail`);
  if (fail) process.exit(1);
}
