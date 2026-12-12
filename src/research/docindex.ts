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

/** Score documents for a part: manufacturer, series and size words, wanted kinds. */
export function rank(docs: DocRef[], mfr: string, terms: string[], kinds: DocKind[]): DocRef[] {
  const t = terms.map((x) => x.toLowerCase()).filter(Boolean);
  const scored = docs.map((d) => {
    const hay = (d.title + ' ' + d.url).toLowerCase().replace(/\s+/g, ' ');
    let s = 0;
    if (d.mfr && d.mfr.toLowerCase() === mfr.toLowerCase()) s += 3; else if (d.mfr) s -= 5;
    t.forEach((w, i) => { if (hay.includes(w)) s += i === 0 ? 6 : 2; });
    const k = kinds.indexOf(d.kind); if (k >= 0) s += 4 - k;
    if (/\.pdf(\?|$)/i.test(d.url) || d.local) s += 1;
    return { ...d, score: s };
  });
  return scored.filter((d) => d.score! >= 7).sort((a, b) => b.score! - a.score!);
}
