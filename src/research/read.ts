/**
 * Reading documents without AI: PDF text with its position on the page, grouped into lines, and
 * dimension numbers parsed from it (decimals, fractions, mixed numbers, mm).
 */
export interface Page { n: number; lines: string[] }

export async function readPdf(buf: ArrayBuffer): Promise<Page[]> {
  const pdfjs = await import('pdfjs-dist');
  if (typeof window !== 'undefined') {
    const worker = await import('pdfjs-dist/build/pdf.worker.min.mjs?url');
    pdfjs.GlobalWorkerOptions.workerSrc = worker.default;
  }
  const doc = await pdfjs.getDocument({ data: new Uint8Array(buf) }).promise;
  const pages: Page[] = [];
  for (let i = 1; i <= Math.min(doc.numPages, 400); i++) {
    const p = await doc.getPage(i);
    const t = await p.getTextContent();
    const rows = new Map<number, { x: number; s: string }[]>();
    for (const it of t.items) {
      if (!('str' in it) || !it.str.trim()) continue;
      const y = Math.round(it.transform[5] / 3) * 3;
      (rows.get(y) ?? rows.set(y, []).get(y)!).push({ x: it.transform[4], s: it.str });
    }
    const lines = [...rows.entries()].sort((a, b) => b[0] - a[0]).map(([, r]) => r.sort((a, b) => a.x - b.x).map((q) => q.s).join(' ').replace(/\s+/g, ' ').trim());
    pages.push({ n: i, lines });
  }
  return pages;
}

/** Text pages from an HTML document (cut sheets published as web pages). */
export function readHtml(html: string): Page[] {
  const txt = html.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/gi, ' ').replace(/<(br|p|tr|li|h\d|div)[^>]*>/gi, '\n').replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&');
  return [{ n: 1, lines: txt.split('\n').map((l) => l.replace(/\s+/g, ' ').trim()).filter(Boolean) }];
}

export interface Num { v: number; raw: string; at: number }
/** Numbers in a line, in inches. "4-1/2", "1 29/32", "15/16", ".134", "0.603", "114mm". */
export function nums(line: string): Num[] {
  const out: Num[] = [];
  const re = /(\d+)\s*[- ]\s*(\d+)\/(\d+)|(\d+)\/(\d+)|(\d*\.\d+|\d+)(\s*mm\b)?/g;
  for (const m of line.matchAll(re)) {
    let v: number;
    if (m[1]) v = +m[1] + +m[2] / +m[3];
    else if (m[4]) v = +m[4] / +m[5];
    else v = m[7] ? +m[6] / 25.4 : +m[6];
    if (Number.isFinite(v)) out.push({ v, raw: m[0].trim(), at: m.index! });
  }
  return out;
}

export const near = (a: number, b: number, tol = 0.002) => Math.abs(a - b) <= tol;

/** Lines matching all words (case-insensitive), with page number. */
export function linesWith(pages: Page[], ...words: (string | RegExp)[]) {
  const out: { page: number; line: string }[] = [];
  for (const p of pages) for (const line of p.lines) {
    if (words.every((w) => (typeof w === 'string' ? line.toLowerCase().includes(w.toLowerCase()) : w.test(line)))) out.push({ page: p.n, line });
  }
  return out;
}
