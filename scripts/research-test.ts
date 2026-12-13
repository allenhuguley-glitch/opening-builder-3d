/** Offline tests for the document reader: index parsing, search parsing, dimension reading. */
import { parseIndex, rank, BUILTIN } from '../src/research/docindex';
import { parseBingRss, parseDuck, filterHits } from '../src/research/search';
import { nums } from '../src/research/read';
import { hinge, get, statusOf } from '../src/research/recipes';
import type { CatalogItem } from '../src/catalog/series';
import { registerBundled } from '../src/models/definitions';
import { meter, meterMissing, references } from '../src/research/meter';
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

// nothing read -> metered from the nearest documented hinge (TA2714 4-1/2 spec), never Verified
const v2 = hinge.start(it); hinge.finish(v2, it);
ok(get(v2, 'D').from === 'metered' && statusOf(v2, true) === 'Modeled', 'metered values stay Modeled');
ok(close(get(v2, 'D').value, +(0.603 * 4 / 4.5).toFixed(4)), 'barrel metered by height ratio');
ok(close(get(v2, 'T').value, 0.134), 'gauge: nearest documented hinge, unscaled');
ok(close(get(v2, 'S').value, 1.90625 + (4 - 4.5) / 2), 'S metered by width offset');
const h2 = get(v2, 'holes').value as number[][];
ok(close(h2[0][0], +(0.508 * 4 / 4.5).toFixed(4)) && h2[0][1] === 1.0 && h2[1][1] === 0.375, 'holes: heights scaled, edge distances kept');
ok(String(get(v2, 'D').where).includes('TA2714 4-1/2 x 4-1/2') && String(get(v2, 'D').where).includes('4 / 4.5'), 'metered value names its reference and ratio');
ok(get(v2, 'H').from === 'part number' && close(get(v2, 'H').value, 4), 'ordered size untouched');
ok(get(v2, 'pin_r').from === 'estimate' && close(get(v2, 'pin_r').value, 0.165), 'optional value without meter rule keeps its default, marked estimate');
// a reference must be documented: an estimated spec value is never used to meter
ok(!references('hinge_5k')[0].documented.has('pin_r'), 'estimated spec values are not references');
// no documented part in the family -> stays empty, review asks
const v3 = [{ key: 'width', label: 'Width', required: true, value: null, from: 'estimate' as const }, { key: 'length', label: 'Length', required: true, value: 36, from: 'part number' as const }];
ok(meterMissing('threshold', v3 as any).length === 0, 'no meter rule: nothing metered');
ok(meter('hinge_5k', 'D', {}) === null, 'no target dimension: no estimate');
ok(meter('hinge_5k', 'D', { H: 4 }, []) === null, 'no documented reference part: no estimate (value stays empty, review asks)');

console.log(`research: ${pass} pass, ${fail} fail`);
if (fail) process.exit(1);
const tpl = (title: string) => ({ mfr: 'McKinney', title, url: 'u', kind: 'template' as const, from: 'built-in' as const });
const it45: CatalogItem = { ...it, pn: 'TA2714 4-1/2 x 4-1/2 US26D', options: { size: '4-1/2 x 4-1/2', finish: 'US26D' } };
ok(!hinge.accept!(BUILTIN[0], it), '4-1/2 template refused for 4 x 4');
ok(hinge.accept!(BUILTIN[0], it45), '4-1/2 template accepted for 4-1/2');
ok(hinge.accept!(tpl('TA2714 4" template 1254040'), it), '4" template accepted for 4 x 4');
console.log(`research (size check): ${pass} pass, ${fail} fail`);
if (fail) process.exit(1);
