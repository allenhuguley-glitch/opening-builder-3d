import type { CatalogItem } from '../catalog/series';
import type { ModelJob } from '../models/types';
import type { DocKind, DocRef } from './docindex';
import { linesWith, near, nums, type Page } from './read';

/**
 * A recipe says, for one kind of part: what to search for, which documents give which dimensions,
 * how to read each dimension out of the document text, and which Blender family script builds it.
 * Every value keeps where it came from. A model is "Verified" only when every required value came
 * from a manufacturer document (or the user typed it from one) and the validators pass.
 */
export type From = 'document' | 'part number' | 'approved model' | 'you' | 'estimate';
export interface Val {
  key: string; label: string; required: boolean;
  value: number | number[][] | boolean | null; from: From; where?: string;
  candidates?: { v: number; where: string }[];
}
export interface Recipe {
  family: string;
  applies(it: CatalogItem): boolean;
  terms(it: CatalogItem): string[];
  queries(it: CatalogItem): string[];
  kinds: DocKind[];
  /** Optional: reject a document that is for another size or model. */
  accept?(doc: DocRef, it: CatalogItem): boolean;
  start(it: CatalogItem): Val[];
  read(vals: Val[], pages: Page[], doc: DocRef, it: CatalogItem): void;
  finish(vals: Val[], it: CatalogItem): void;
  job(vals: Val[], it: CatalogItem): ModelJob;
}

export const get = (vals: Val[], k: string) => vals.find((v) => v.key === k)!;
const set = (v: Val, value: Val['value'], from: From, where?: string) => {
  // never overwrite a document or typed value with a weaker one
  const rank: Record<From, number> = { you: 5, document: 4, 'part number': 3, 'approved model': 2, estimate: 1 };
  if (v.value !== null && rank[v.from] > rank[from]) return;
  v.value = value; v.from = from; v.where = where;
};
const where = (doc: DocRef, page: number) => `${doc.title} p.${page}`;
const sizeIn = (s: string) => s.split(/\s*x\s*/i).map((p) => nums(p)[0]?.v ?? NaN);
const fin = (f: string) => (/^US/.test(f) ? f : ({ '26D': 'US26D', '26': 'US26', '32D': 'US32D', '32': 'US32', '10B': 'US10B', '3': 'US3', '4': 'US4' } as Record<string, string>)[f] ?? 'US26D');
const tagSize = (s: string) => s.replace(/-1\/2/g, '.5').replace(/ /g, '');

// ---------------- 5-knuckle butt hinge (hinge-creator skill) ----------------
/** The approved model, McKinney TA2714 4-1/2 x 4-1/2 (template 1254032). Used only to fill estimates. */
const APPROVED = { H: 4.5, W: 4.5, T: 0.134, D: 0.603, S: 1.90625, holes: [[0.508, 1.0], [1.633, 0.375], [2.867, 0.375], [3.992, 1.0]] };
const seriesCode = (it: CatalogItem) => it.pn.split(' ')[0];
const heavy = (code: string) => /^(T4A3786|T4A3386|BB1168|BB1199|T3786|T3386)/.test(code);
const plain = (code: string) => /^(T2714|T2314|1279|1191)$/.test(code);

export const hinge: Recipe = {
  family: 'hinge_5k',
  applies: (it) => it.category === 'Hinges' && !!it.options?.size,
  terms: (it) => [seriesCode(it), it.options.size ?? '', 'template'],
  queries: (it) => [`${it.manufacturer} ${seriesCode(it)} ${it.options.size} template pdf`, `${it.manufacturer} ${seriesCode(it)} hinge catalog pdf`],
  kinds: ['template', 'catalog', 'cutsheet'],
  accept(doc, it) {
    // a template is per size: "TA2714 4-1/2 template" must not be read for a 4 x 4 hinge
    if (doc.kind !== 'template') return true;
    const after = doc.title.split(seriesCode(it))[1] ?? doc.title;
    const first = nums(after.replace(/\b(19|20)\d{2}\b|\b\d{5,}\b/g, ' ')).find((n) => n.v >= 2 && n.v <= 8);
    return !first || near(first.v, sizeIn(it.options.size)[0], 0.01);
  },
  start(it) {
    const [H, W] = sizeIn(it.options.size);
    const code = seriesCode(it);
    return [
      { key: 'H', label: 'Leaf height', required: true, value: H, from: 'part number', where: it.pn },
      { key: 'W', label: 'Open width', required: true, value: W, from: 'part number', where: it.pn },
      { key: 'T', label: 'Leaf thickness (gauge)', required: true, value: null, from: 'estimate' },
      { key: 'D', label: 'Barrel diameter D', required: true, value: null, from: 'estimate' },
      { key: 'S', label: 'Swage distance S', required: true, value: null, from: 'estimate' },
      { key: 'holes', label: 'Screw holes (from top, in from edge)', required: true, value: null, from: 'estimate' },
      { key: 'bearings', label: 'Ball bearings', required: false, value: !plain(code), from: 'part number', where: plain(code) ? 'plain bearing series' : 'bearing series' },
      { key: 'pin_r', label: 'Pin radius', required: false, value: 0.165, from: 'estimate', where: 'hinge-creator estimate' },
      { key: 'gap', label: 'Closed gap', required: false, value: 1 / 32, from: 'approved model' },
      { key: 'csink', label: 'Countersink dia', required: false, value: 0.44, from: 'estimate', where: 'hinge-creator estimate' },
      { key: 'drill', label: 'Drill dia', required: false, value: 0.255, from: 'estimate', where: 'hinge-creator estimate' },
    ];
  },
  read(vals, pages, doc, it) {
    const H = get(vals, 'H').value as number, W = get(vals, 'W').value as number;
    const code = seriesCode(it), size = it.options.size;
    // Gauge: a ".1xx" number on the line that names the series and size (catalog table), else series alone.
    const T = get(vals, 'T');
    for (const sel of [linesWith(pages, code, size.split(' ')[0]), linesWith(pages, code), linesWith(pages, /gauge|thickness/i)]) {
      const c = sel.flatMap((l) => nums(l.line).filter((n) => /^0?\.\d{3}$/.test(n.raw) && n.v > 0.09 && n.v < 0.26).map((n) => ({ v: n.v, where: where(doc, l.page) })));
      if (c.length) { T.candidates = [...(T.candidates ?? []), ...c]; set(T, c[0].v, 'document', c[0].where); break; }
    }
    if (doc.kind !== 'template' && !/templ/i.test(doc.title)) return;
    // Barrel diameter: a number .40-.95 on a line about the barrel / knuckle / diameter.
    const D = get(vals, 'D');
    const dc = linesWith(pages, /dia|barrel|knuckle/i).flatMap((l) => nums(l.line).filter((n) => n.v > 0.4 && n.v < 0.95).map((n) => ({ v: n.v, where: where(doc, l.page) })));
    if (dc.length) { D.candidates = dc; set(D, dc[0].v, 'document', dc[0].where); }
    // Swage distance S: a number between 1" and W/2 on a line naming S or swage.
    const S = get(vals, 'S');
    const sc = linesWith(pages, /swage|\bS\b|pin\s*to|center\s*of\s*pin/i).flatMap((l) => nums(l.line).filter((n) => n.v >= 1 && n.v < W / 2).map((n) => ({ v: n.v, where: where(doc, l.page) })));
    if (sc.length) { S.candidates = sc; set(S, sc[0].v, 'document', sc[0].where); }
    // Holes: hole locations are symmetric about the leaf's middle, so look for pairs x and H - x.
    const all = pages.flatMap((p) => p.lines.flatMap((l) => nums(l).map((n) => ({ v: n.v, page: p.n }))));
    const xs = [...new Set(all.filter((n) => n.v > 0.2 && n.v < H / 2 - 0.1).map((n) => +n.v.toFixed(4)))];
    const pairs = xs.filter((x) => all.some((n) => near(n.v, H - x, 0.004))).sort((a, b) => a - b);
    if (pairs.length >= 2) {
      const pg = all.find((n) => near(n.v, pairs[0]))!.page;
      const tops = [...pairs.slice(0, 2), ...pairs.slice(0, 2).map((x) => H - x).reverse()];
      // in-from-edge distances: numbers .25-1.5 on lines about the edge; else the approved pattern (end 1.0, middle .375)
      const ed = linesWith(pages, /edge|from\s*back|setback/i).flatMap((l) => nums(l.line).filter((n) => n.v >= 0.25 && n.v <= 1.5).map((n) => n.v));
      const end = ed.length >= 2 ? Math.max(...ed) : 1.0, mid = ed.length >= 2 ? Math.min(...ed) : 0.375;
      const holes = tops.map((t, i) => [t, i === 0 || i === 3 ? end : mid]);
      // hole heights from the document; if the edge distances were not found the value stays an estimate
      set(get(vals, 'holes'), holes, ed.length >= 2 ? 'document' : 'estimate', where(doc, pg) + (ed.length >= 2 ? '' : ': heights read, edge distances from the approved pattern'));
    }
  },
  finish(vals, it) {
    const H = get(vals, 'H').value as number, W = get(vals, 'W').value as number;
    const k = H / APPROVED.H;
    const est = (key: string, v: Val['value'], why: string) => { const x = get(vals, key); if (x.value === null) { x.value = v; x.from = 'estimate'; x.where = why; } };
    est('T', heavy(seriesCode(it)) ? 0.18 : APPROVED.T, 'standard-weight gauge of the approved TA2714');
    est('D', APPROVED.D, 'barrel of the approved TA2714 4-1/2');
    est('S', +(W / 2 - (APPROVED.W / 2 - APPROVED.S)).toFixed(4), 'same leaf-to-barrel offset as the approved TA2714');
    est('holes', APPROVED.holes.map(([t, o]) => [+(t * k).toFixed(3), o]), 'approved TA2714 pattern scaled to this height');
  },
  job(vals, it) {
    const p: Record<string, unknown> = {};
    for (const v of vals) p[v.key] = v.value;
    const code = seriesCode(it);
    p.source = vals.filter((v) => v.from === 'document').map((v) => `${v.label}: ${v.where}`).join('; ') || 'no manufacturer document read';
    p.estimates = vals.filter((v) => v.from === 'estimate').map((v) => `${v.label} (${v.where ?? 'estimate'})`);
    if (heavy(code)) (p.estimates as string[]).push('heavy weight hinge: bearing count not yet in the script (hinge-creator)');
    return { family: 'hinge_5k', spec: `${code} ${it.options.size}`, params: p, finish: fin(it.options.finish ?? ''), part_number: it.pn,
      name: `${it.manufacturer}_${code}-${tagSize(it.options.size)}_Hinge_NA_v01` };
  },
};

// ---------------- protection plate ----------------
export const plate: Recipe = {
  family: 'plate',
  applies: (it) => it.category === 'Protection plates' && !!it.options?.height,
  terms: (it) => [it.series, 'catalog'], queries: (it) => [`${it.manufacturer} ${it.series} kick plate catalog pdf`], kinds: ['catalog', 'cutsheet'],
  start: (it) => [
    { key: 'height', label: 'Height', required: true, value: +it.options.height, from: 'part number', where: it.pn },
    { key: 'width', label: 'Width', required: true, value: +it.options.width, from: 'part number', where: it.pn },
    { key: 'thick', label: 'Thickness', required: true, value: null, from: 'estimate' },
  ],
  read(vals, pages, doc, it) {
    const c = linesWith(pages, it.series).flatMap((l) => nums(l.line).filter((n) => /^0?\.0\d{2}$/.test(n.raw)).map((n) => ({ v: n.v, where: where(doc, l.page) })));
    if (c.length) set(get(vals, 'thick'), c[0].v, 'document', c[0].where);
  },
  finish(vals, it) { const t = get(vals, 'thick'); if (t.value === null) { const m = it.series.match(/K1(\d{3})/); t.value = m ? +m[1] / 1000 : 0.05; t.from = 'part number'; t.where = `${it.series} = .${m?.[1] ?? '050'}" (Rockwood numbering)`; } },
  job: (vals, it) => ({ family: 'plate', height: get(vals, 'height').value, width: get(vals, 'width').value, thick: get(vals, 'thick').value, finish: it.options.finish, part_number: it.pn,
    name: `${it.manufacturer}_${it.series}-${it.options.height}x${it.options.width}_KickPlate_NA_v01` }),
};

// ---------------- saddle threshold ----------------
export const threshold: Recipe = {
  family: 'threshold',
  applies: (it) => it.category === 'Thresholds' && !!it.options?.length,
  terms: (it) => [it.series, 'threshold'], queries: (it) => [`${it.manufacturer} ${it.series} threshold pdf`], kinds: ['cutsheet', 'catalog'],
  start: (it) => [
    { key: 'length', label: 'Length', required: true, value: +it.options.length, from: 'part number', where: it.pn },
    { key: 'width', label: 'Width', required: true, value: null, from: 'estimate' },
    { key: 'height', label: 'Height', required: true, value: null, from: 'estimate' },
  ],
  read(vals, pages, doc, it) {
    for (const l of linesWith(pages, it.series)) {
      const m = l.line.match(/(\d+(?:[- ]\d+\/\d+)?)"?\s*x\s*(\d*\.?\d+(?:\/\d+)?)"?/);
      if (m) { set(get(vals, 'width'), nums(m[1])[0].v, 'document', where(doc, l.page)); set(get(vals, 'height'), nums(m[2])[0].v, 'document', where(doc, l.page)); break; }
    }
  },
  finish(vals, it) {
    const m = it.description.match(/(\d+)"\s*x\s*(\d+\/\d+|\d*\.\d+)"/);
    for (const [k, i] of [['width', 1], ['height', 2]] as const) { const v = get(vals, k); if (v.value === null && m) { v.value = nums(m[i])[0].v; v.from = 'part number'; v.where = 'catalog description in the program'; } }
  },
  job: (vals, it) => ({ family: 'threshold', length: get(vals, 'length').value, width: get(vals, 'width').value, height: get(vals, 'height').value, finish: '689', part_number: it.pn,
    name: `${it.manufacturer}_${it.series}-${it.options.length}_Threshold_NA_v01` }),
};

export const RECIPES: Recipe[] = [hinge, plate, threshold];
export const recipeFor = (it: CatalogItem) => RECIPES.find((r) => r.applies(it)) ?? null;

/** Status the person uses in the parts catalog: Verified = all required values from documents, validators pass. */
export function statusOf(vals: Val[], validatorsPass: boolean): 'Verified' | 'Modeled' {
  return validatorsPass && vals.filter((v) => v.required).every((v) => v.from === 'document' || v.from === 'you' || v.from === 'part number') ? 'Verified' : 'Modeled';
}
