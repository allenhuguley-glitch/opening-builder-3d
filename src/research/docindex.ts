import { MANUFACTURERS } from '../data/manufacturers';
import { isDesktop } from '../io/docs';

/**
 * Document index: where the program looks first for a part's catalog, template, parts manual and
 * installation instructions. Sources, in order:
 *   1. Built-in links (known template addresses).
 *   2. The user's own Master Document Index (an HTML file on their PC). Its links are read straight out
 *      of the file text, so it works whatever the page layout is.
 *   3. The user's folder of saved copies (PDFs on their PC).
 *   4. Web search (see search.ts), used only when 1-3 have nothing.
 */
export type DocKind = 'template' | 'catalog' | 'parts' | 'install' | 'cutsheet' | 'other';
export type DocFrom = 'built-in' | 'your index' | 'saved copy' | 'web search' | 'added by you';
export interface DocRef { mfr: string; title: string; url: string; kind: DocKind; from: DocFrom; local?: string; score?: number }

export const BUILTIN: DocRef[] = [
  { mfr: 'McKinney', title: 'TA2714 4-1/2" template 1254032 (sheet 55319)', url: 'https://storage.googleapis.com/aa-americas/dam/AADSS1254032', kind: 'template', from: 'built-in' },
];

const KIND_WORDS: [DocKind, RegExp][] = [
  ['template', /\btemplates?\b|\btmpl\b/i],
  ['parts', /parts?\s*(manual|list|breakdown|book)|exploded|service\s*parts|repair\s*parts/i],
  ['install', /install|instruction|\bII\b|mounting/i],
  ['cutsheet', /cut\s*sheet|data\s*sheet|spec(ification)?\s*sheet|sell\s*sheet|submittal/i],
  ['catalog', /catalog|price\s*(book|list)|full\s*line/i],
];
export const kindOf = (t: string): DocKind => KIND_WORDS.find(([, re]) => re.test(t))?.[0] ?? 'other';

const MFR_DOMAINS: Record<string, string[]> = {
  McKinney: ['assaabloydss', 'aa-americas', 'mckinney'], Sargent: ['sargentlock', 'aa-americas'], 'Corbin Russwin': ['corbinrusswin', 'aa-americas'],
  Rockwood: ['rockwoodmfg', 'aa-americas'], Pemko: ['pemko', 'aa-americas'], Hager: ['hagerco'], LCN: ['lcnclosers', 'allegion'],
  'Von Duprin': ['vonduprin', 'allegion'], Schlage: ['schlage', 'allegion'], Norton: ['nortonrixson', 'aa-americas'],
  Best: ['bestaccess', 'dormakaba'], Precision: ['dormakaba', 'bestaccess'], dormakaba: ['dormakaba'], Accentra: ['accentra-assaabloy', 'aa-americas'],
};
export const mfrDomains = (m: string) => MFR_DOMAINS[m] ?? [m.toLowerCase().replace(/[^a-z]/g, '')];

function mfrOf(context: string, url: string): string {
  const lc = (context + ' ' + url).toLowerCase();
  let best = '', at = -1;  // the maker named closest before the link wins
  for (const m of MANUFACTURERS) {
    const n = m.name.replace(/\s*\(.*\)/, '');
    const i = lc.lastIndexOf(n.toLowerCase());
    if (i > at) { at = i; best = n; }
  }
  if (best) return best;
  for (const [m, ds] of Object.entries(MFR_DOMAINS)) if (ds.some((d) => d !== 'aa-americas' && url.toLowerCase().includes(d))) return m;
  return '';
}

const clean = (s: string) => s.replace(/<[^>]*>/g, ' ').replace(/\\[nrt]/g, ' ').replace(/&amp;/g, '&').replace(/&quot;|&#39;/g, '"')
  .replace(/["'{}[\],:;=]+/g, ' ').replace(/\b(title|url|href|name|link|kind|type|brand|mfr)\b/gi, ' ').replace(/\s+/g, ' ').trim();

/** Pull every document link out of an index file (HTML or text), with the words around it as its title. */
export function parseIndex(text: string): DocRef[] {
  const out = new Map<string, DocRef>();
  // anchors first: their text is the best title
  for (const m of text.matchAll(/<a\b[^>]*href\s*=\s*["']([^"']+)["'][^>]*>([\s\S]{0,300}?)<\/a>/gi)) {
    const url = m[1]; if (!/^https?:/i.test(url)) continue;
    const before = clean(text.slice(Math.max(0, m.index! - 200), m.index!)).slice(-120);
    const title = clean(m[2]) || before;
    out.set(url, { mfr: mfrOf(before + ' ' + title, url), title, url, kind: kindOf(title + ' ' + url), from: 'your index' });
  }
  // links held in page scripts or data
  let prevEnd = 0;
  for (const m of text.matchAll(/https?:\/\/[^\s"'<>\\)]+/g)) {
    const url = m[0].replace(/[.,]+$/, '');
    const startAt = Math.max(prevEnd, m.index! - 220); prevEnd = m.index! + m[0].length;
    if (out.has(url) || /\.(js|css|png|jpe?g|gif|svg|woff2?)(\?|$)/i.test(url)) continue;
    // words between the previous link and this one belong to this record; after it, only up to the record end
    const after = text.slice(prevEnd, prevEnd + 80).split(/[}\n]|https?:/)[0];
    const ctx = clean(text.slice(startAt, m.index!) + ' ' + after);
    const title = ctx.slice(-160);
    out.set(url, { mfr: mfrOf(ctx, url), title, url, kind: kindOf(ctx + ' ' + url), from: 'your index' });
  }
  return [...out.values()];
}

// ---- The Master Document Index (MDI): its documents are records in the page's scripts, one per document:
//   {"i": id, "k": kind, "t": title, "n": note, "b": brand code, "url"?: link, "u"?: asset id, "dn"?: doc number, "p"?: product}
// Most records carry NO url: the page builds the link from the brand code and id (its linkFor function), and
// some point to a local copy (_MDI Local Copies/...) next to the index. Read here the same way the page does.
// (Until v0.21 only plain links were read, so about 7,000 of the 9,851 records, e.g. every Best template and
// every Sargent / Corbin Russwin document, were never seen.)
const MDI_KIND: Record<string, DocKind> = {
  Template: 'template', Installation: 'install', Catalog: 'catalog', 'Price list': 'catalog', 'Price book': 'catalog', 'Price item': 'catalog',
  'Parts Manual': 'parts', Manual: 'parts', 'Cut sheet': 'cutsheet', 'Sell Sheet': 'cutsheet', 'Spec Sheet': 'cutsheet', 'Technical Information': 'cutsheet',
  'Product Literature': 'catalog', Brochure: 'catalog', 'Selection Guide': 'catalog', 'Wiring diagram': 'install',
};
/** The index's brand names, mapped to the program's manufacturer names (SARGENT = Sargent, BEST = Best, ...). */
const BRAND_ALIAS: Record<string, string> = { 'norton rixson': 'Norton', 'ngp (national guard products)': 'National Guard Products', 'ceco door': 'Ceco Door', accentra: 'Accentra' };
export function canonMaker(name: string): string {
  const lc = name.toLowerCase().trim();
  if (BRAND_ALIAS[lc]) return BRAND_ALIAS[lc];
  const m = MANUFACTURERS.find((x) => x.name.replace(/\s*\(.*\)/, '').toLowerCase() === lc || x.name.toLowerCase() === lc);
  return m ? m.name.replace(/\s*\(.*\)/, '') : name;
}
/** A `var NAME = {KEY:"value", ...}` table (keys may be unquoted). */
function jsTable(text: string, name: string): Record<string, string> {
  const m = new RegExp(`var\\s+${name}\\s*=\\s*\\{([^}]*)\\}`).exec(text);
  const out: Record<string, string> = {};
  if (m) for (const p of m[1].matchAll(/(?:^|,)\s*"?([\w|. -]+?)"?\s*:\s*"([^"]*)"/g)) out[p[1].trim()] = p[2];
  return out;
}
/** A `var NAME = {...}` JSON object (the local-copy maps). */
function jsonTable(text: string, name: string): Record<string, string> {
  const at = text.search(new RegExp(`var\\s+${name}\\s*=\\s*\\{`));
  if (at < 0) return {};
  const start = text.indexOf('{', at);
  let depth = 0;
  for (let i = start; i < text.length; i++) {
    if (text[i] === '{') depth++;
    else if (text[i] === '}' && --depth === 0) { try { return JSON.parse(text.slice(start, i + 1)); } catch { return {}; } }
  }
  return {};
}
interface MdiRec { i: string; k: string; t: string; n?: string; b: string; url?: string; u?: string; dn?: string; p?: string }
const AEM: Record<string, string> = { SEC: 'https://www.securitron.com', AR: 'https://www.adamsrite.com', HES: 'https://www.hesinnovations.com' };
const VD_DIR: Record<string, string> = { a: 'von-duprin-/information-documents', b: 'von-duprin-/installation-documents', c: 'von-duprin-/price-book', d: 'schlage/installation-documents',
  e: 'allegion/information-documents', f: 'von-duprin-/technical-documents', g: 'schlage/technical-documents' };
/** The web link of a record, as the index page's linkFor builds it. */
function mdiLink(d: MdiRec, bases: Record<string, string>): string {
  const aa = 'https://storage.googleapis.com/aa-americas/dam/AADSS' + d.i;
  if (d.b === 'ALC') return d.u ? `https://www.alarmcontrols.com/adobe/assets/urn:aaid:aem:${d.u}/original/as/AADSS${d.i}.pdf` : `https://assets.assaabloyamericas.com/is/content/assaabloyinc/AADSS${d.i}pdf`;
  if (d.b === 'MED' || d.b === 'PEM' || d.b === 'ARW') return aa;
  if (d.url) return d.url;
  if (d.b === 'LCN') return 'https://us.allegion.com/content/dam/allegion-us-2/web-files/' + encodeURI(d.i);
  if (d.b === 'VD' && d.u && VD_DIR[d.u]) return `https://us.allegion.com/content/dam/allegion-us-2/web-files/${VD_DIR[d.u]}/${encodeURIComponent(d.i)}`;
  if (d.b === 'MCK' || d.b === 'RWD') return aa;
  if (d.b === 'PRC' || d.b === 'BST') return 'https://dhwsupport.dormakaba.com/hc/article_attachments/' + d.i;
  if (AEM[d.b] && d.u) return `${AEM[d.b]}/adobe/assets/urn:aaid:aem:${d.u}/original/as/AADSS${d.i}.pdf`;
  return bases[d.b] ? bases[d.b] + d.i : '';
}
const dirOf = (p: string) => p.replace(/[\\/][^\\/]*$/, '');
/** Every document record in the Master Document Index, with its maker, kind, link and local copy (if any).
 *  indexPath (the index file on this computer) resolves the local copies; they are read first when present. */
export function parseMdi(text: string, indexPath = ''): DocRef[] {
  const brand = jsTable(text, 'BRANDNAME'), bases = jsTable(text, 'BASES');
  const local = { ...jsonTable(text, 'LOCAL') }, byId = jsonTable(text, 'LOCAL_BY_ID');
  const recs: MdiRec[] = [];
  for (const m of text.matchAll(/\{\s*"i"\s*:\s*"[^"]*"\s*,[^{}]*?\}/g)) {
    try { const r = JSON.parse(m[0]) as MdiRec; if (r.i && r.t && r.b && r.k) recs.push(r); } catch { /* not a record */ }
  }
  // Schlage rows are kept as short arrays: [kind, id, title, I|C, file]
  const sr = /var\s+SCHLAGE_RAW\s*=\s*(\[[\s\S]*?\]);/.exec(text);
  if (sr) try {
    for (const r of JSON.parse(sr[1]) as string[][]) recs.push({ k: r[0], i: r[1], t: r[2], b: 'SC',
      url: `https://commercial.schlage.com/content/dam/allegion-us-2/web-files/schlage/${r[3] === 'C' ? 'information-documents/' : 'installation-documents/'}${r[4]}` });
  } catch { /* layout changed: those rows are skipped */ }
  const base = indexPath ? dirOf(indexPath) : '';
  const out = new Map<string, DocRef>();
  for (const d of recs) {
    const url = mdiLink(d, bases);
    if (!url) continue;
    const rel = local[`${d.b}|${d.i}`] ?? (/^(Catalog|Price book|Price list)$/.test(d.k) ? byId[d.i] : undefined);
    const title = [d.t, d.dn && !d.t.includes(d.dn) ? `(${d.dn})` : ''].filter(Boolean).join(' ');
    const ref: DocRef = { mfr: canonMaker(brand[d.b] ?? d.b), title, url, kind: MDI_KIND[d.k] ?? kindOf(d.t), from: 'your index' };
    if (rel && base) ref.local = `${base}/${decodeURIComponent(rel)}`;
    if (!out.has(url + '|' + title)) out.set(url + '|' + title, ref);
  }
  return [...out.values()];
}
/** Read an index file: the MDI's records when it has them, plus any other plain links in it. */
export function readIndexFile(text: string, indexPath = ''): DocRef[] {
  const recs = parseMdi(text, indexPath);
  const seen = new Set(recs.map((r) => r.url));
  return [...recs, ...parseIndex(text).filter((r) => !seen.has(r.url) && !/(AADSS|[=/])$/.test(r.url))];   // not the page's link prefixes
}
export const INDEX_READER_VERSION = 2;

/** Saved copies are named by the user; the file name is the title. */
export function fromLocal(files: { path: string; name: string }[]): DocRef[] {
  return files.filter((f) => /\.pdf$/i.test(f.name)).map((f) => {
    const parts = f.path.split(/[\\/]/);
    const ctx = parts.slice(-3).join(' ');
    return { mfr: mfrOf(ctx, ''), title: f.name.replace(/\.pdf$/i, ''), url: 'file:' + f.path, local: f.path, kind: kindOf(ctx), from: 'saved copy' as const };
  });
}

// ---- storage: desktop keeps the index in AppData (it can be large); browser keeps a capped copy.
const KEY = 'obm.docindex';
let cache: DocRef[] | null = null;
export async function loadIndex(): Promise<DocRef[]> {
  if (cache) return cache;
  try {
    if (isDesktop()) {
      const fs = await import('@tauri-apps/plugin-fs');
      const txt = new TextDecoder().decode(await fs.readFile('docindex.json', { baseDir: fs.BaseDirectory.AppData }));
      cache = JSON.parse(txt);
    } else cache = JSON.parse(localStorage.getItem(KEY) ?? '[]');
  } catch { cache = []; }
  return cache!;
}
export async function saveIndex(list: DocRef[]) {
  cache = list;
  if (isDesktop()) {
    const fs = await import('@tauri-apps/plugin-fs');
    await fs.mkdir('', { baseDir: fs.BaseDirectory.AppData, recursive: true }).catch(() => {});
    await fs.writeFile('docindex.json', new TextEncoder().encode(JSON.stringify(list)), { baseDir: fs.BaseDirectory.AppData });
  } else {
    try { localStorage.setItem(KEY, JSON.stringify(list.slice(0, 8000))); } catch { /* quota: keep in memory */ }
  }
}
export async function addToIndex(refs: DocRef[], replaceFrom?: DocFrom) {
  const cur = (await loadIndex()).filter((d) => !replaceFrom || d.from !== replaceFrom);
  const seen = new Set(cur.map((d) => d.url));
  await saveIndex([...cur, ...refs.filter((r) => !seen.has(r.url))]);
}

/** The parent company of a maker (Best -> dormakaba): its documents also cover the maker's products. */
const parentOf = (m: string) => MANUFACTURERS.find((x) => x.name.replace(/\s*\(.*\)/, '').toLowerCase() === m.toLowerCase())?.parent ?? '';
const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
/** A term must stand on its own: "45H" matches "45H and 47H" and "45H7", not "145H". */
export const hasTerm = (hay: string, w: string) => new RegExp(`(^|[^a-z0-9])${esc(w)}`).test(hay);
/** ...and not as the start of a longer name ("45H" in "45HZ" is another product). */
const exact = (hay: string, w: string) => new RegExp(`(^|[^a-z0-9])${esc(w)}($|[^a-z])`).test(hay);

/** Score documents for a part: manufacturer, series and size words, wanted kinds. */
export function rank(docs: DocRef[], mfr: string, terms: string[], kinds: DocKind[]): DocRef[] {
  const t = terms.map((x) => x.toLowerCase().trim()).filter(Boolean);
  const parent = parentOf(mfr).toLowerCase();
  const scored = docs.map((d) => {
    const hay = (d.title + ' ' + d.url).toLowerCase().replace(/\s+/g, ' ');
    let s = 0;
    const dm = d.mfr.toLowerCase();
    if (dm && dm === mfr.toLowerCase()) s += 3; else if (dm && parent && dm === parent) s += 0; else if (dm) s -= 5;
    t.forEach((w, i) => { if (hasTerm(hay, w)) s += (i === 0 ? 6 : 2) + (exact(hay, w) ? 1 : 0); });
    const k = kinds.indexOf(d.kind); if (k >= 0) s += 4 - k;
    if (/\.pdf(\?|#|$)/i.test(d.url) || d.local) s += 1;
    return { ...d, score: s };
  });
  const ranked = scored.filter((d) => d.score! >= 7).sort((a, b) => b.score! - a.score!);
  // documents that name the product (or its series or family) beat documents that only share the kind word: once any
  // names it, the rest (other models' strike templates, ...) are not this product's documents
  const product = t.filter((w) => /\d/.test(w));
  const names = (d: DocRef) => product.some((w) => hasTerm((d.title + ' ' + d.url).toLowerCase(), w));
  return product.length && ranked.some(names) ? ranked.filter(names) : ranked;
}

/** How many documents the index holds for a maker (shown when nothing matched, so the reason is visible). */
export const countFor = (docs: DocRef[], mfr: string) => docs.filter((d) => d.mfr.toLowerCase() === mfr.toLowerCase()).length;
