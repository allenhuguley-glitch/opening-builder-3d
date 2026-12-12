import type { CatalogItem } from './series';

/**
 * Pulls part numbers out of manufacturer catalogs (PDF) and price books (CSV), offline.
 * Patterns are per manufacturer and editable; each hit keeps the file name and page so it can be checked.
 */
export const PATTERNS: Record<string, { category: string; re: RegExp; note: string }[]> = {
  Sargent: [
    { category: 'Locks', re: /\b(?:\d{1,2}-)?82\d{2}\s+LN[ABEFJLPW]\b(?:\s+\d{1,2}[A-Z]?D?)?/g, note: '8200 mortise' },
    { category: 'Locks', re: /\b(?:\d{1,2}-)?10[GU]\d{2}\s+L[ABEFJLPW]\b/g, note: '10X cylindrical' },
    { category: 'Exit devices', re: /\b(?:12-)?(?:AL-|NB-|LD-)?8[3-9]\d{2}\s+[A-Z]{2,4}\b/g, note: '80 Series' },
    { category: 'Closers', re: /\b(?:281|351|1431)\s+(?:O|P9|P10|CPS|CPSH|UO|H|PS)\b/g, note: 'closers' },
  ],
  'Corbin Russwin': [
    { category: 'Locks', re: /\bML20\d{2}\s+[A-Z]{3}\b/g, note: 'ML2000 mortise' },
    { category: 'Locks', re: /\bCL3[3-8]\d{2}\s+[A-Z]{3}\b/g, note: 'CL3300 cylindrical' },
    { category: 'Exit devices', re: /\b(?:P)?ED5[0-9]00[A-Z]*\b/g, note: 'ED5000' },
  ],
  McKinney: [{ category: 'Hinges', re: /\b(?:T4A|TA|T|TCA|TB)\d{4}\s+\d(?:-1\/2)?\s*[x×]\s*\d(?:-1\/2)?\b/g, note: 'butt hinges' }],
  Hager: [{ category: 'Hinges', re: /\b(?:BB|CB)?1[0-9]{3}\s+\d(?:-1\/2)?\s*[x×]\s*\d(?:-1\/2)?\b/g, note: 'butt hinges' }],
  LCN: [{ category: 'Closers', re: /\b(?:1[0-9]{3}|4[0-9]{3})(?:XP|T)?[-\s](?:RW\/PA|Rw\/PA|EDA|CUSH|SCUSH|HCUSH|STD|LONG)\b/g, note: 'closers' }],
  'Von Duprin': [{ category: 'Exit devices', re: /\b(?:98|99|33A|35A|22)(?:EO|NL|L|K|DT|TP)?(?:-F)?\b/g, note: 'exit devices' }],
  Schlage: [{ category: 'Locks', re: /\bL9\d{3}\s+\d{2}[A-Z]\b/g, note: 'L9000 mortise' }, { category: 'Locks', re: /\bND\d{2}[A-Z]{2,3}\s+[A-Z]{3}\b/g, note: 'ND cylindrical' }],
  Rockwood: [{ category: 'Protection plates', re: /\bK10[45]0\b/g, note: 'kick plates' }, { category: 'Stops', re: /\b4(?:09|06|41|71)\b/g, note: 'wall stops' }],
  Pemko: [{ category: 'Thresholds', re: /\b\d{3}[A-Z]{1,3}\b(?=.*threshold)/gi, note: 'thresholds' }],
};

export async function pdfText(file: ArrayBuffer): Promise<string[]> {
  const pdfjs = await import('pdfjs-dist');
  const worker = await import('pdfjs-dist/build/pdf.worker.min.mjs?url');
  pdfjs.GlobalWorkerOptions.workerSrc = worker.default;
  const doc = await pdfjs.getDocument({ data: new Uint8Array(file) }).promise;
  const pages: string[] = [];
  for (let i = 1; i <= doc.numPages; i++) {
    const p = await doc.getPage(i);
    const t = await p.getTextContent();
    pages.push(t.items.map((x) => ('str' in x ? x.str : '')).join(' '));
  }
  return pages;
}

export function extract(manufacturer: string, pages: string[], file: string): CatalogItem[] {
  const pats = PATTERNS[manufacturer] ?? [];
  const out = new Map<string, CatalogItem>();
  pages.forEach((txt, idx) => {
    for (const p of pats) {
      for (const m of txt.matchAll(p.re)) {
        const pn = m[0].replace(/\s+/g, ' ').trim();
        if (!out.has(pn)) out.set(pn, { pn, manufacturer, series: p.note, category: p.category, description: `Found in ${file}, page ${idx + 1}`, options: {}, seriesId: '', source: `${file} p.${idx + 1}`, verified: false, imported: true, page: idx + 1 });
      }
    }
  });
  return [...out.values()];
}

/** Price book / list: first column part number; optional description and list price columns. */
export function extractCSV(manufacturer: string, text: string, file: string): CatalogItem[] {
  const rows = text.split(/\r?\n/).map((l) => l.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).map((c) => c.replace(/^"|"$/g, '').trim()));
  const head = rows[0].map((h) => h.toLowerCase());
  const ci = Math.max(0, head.findIndex((h) => /part|model|catalog|number|sku/.test(h)));
  const di = head.findIndex((h) => /desc/.test(h));
  const cat = head.findIndex((h) => /categ|type|product/.test(h));
  return rows.slice(1).filter((r) => r[ci]).map((r) => ({
    pn: r[ci], manufacturer, series: '', category: cat >= 0 ? r[cat] : 'Imported', description: di >= 0 ? r[di] : `From ${file}`,
    options: {}, seriesId: '', source: file, verified: false, imported: true,
  }));
}
