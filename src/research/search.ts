import { isDesktop } from '../io/docs';
import { kindOf, mfrDomains, type DocRef } from './docindex';

/**
 * Web search for manufacturer documents. The desktop app asks the search engine directly with its own
 * HTTP client (no AI, no browser needed) and keeps only results on the manufacturer's own sites.
 * In a browser, or if the search engine refuses, the user's system browser opens the same search.
 */
export interface Hit { title: string; url: string }

export function parseBingRss(xml: string): Hit[] {
  const out: Hit[] = [];
  for (const m of xml.matchAll(/<item>([\s\S]*?)<\/item>/g)) {
    const title = m[1].match(/<title>([\s\S]*?)<\/title>/)?.[1] ?? '';
    const url = m[1].match(/<link>([\s\S]*?)<\/link>/)?.[1] ?? '';
    if (url) out.push({ title: decode(title), url: decode(url) });
  }
  return out;
}
export function parseDuck(html: string): Hit[] {
  const out: Hit[] = [];
  for (const m of html.matchAll(/<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>([\s\S]*?)<\/a>/g)) {
    let url = decode(m[1]);
    const u = url.match(/[?&]uddg=([^&]+)/); if (u) url = decodeURIComponent(u[1]);
    if (url.startsWith('//')) url = 'https:' + url;
    out.push({ title: decode(m[2].replace(/<[^>]+>/g, '')), url });
  }
  return out;
}
const decode = (s: string) => s.replace(/<!\[CDATA\[|\]\]>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").trim();

async function get(url: string): Promise<string> {
  const { fetch } = await import('@tauri-apps/plugin-http');
  const r = await fetch(url, { method: 'GET', headers: { 'User-Agent': 'Mozilla/5.0 (OpeningBuilder)', Accept: 'text/html,application/xml' } });
  if (!r.ok) throw new Error(`${r.status}`);
  return r.text();
}

export async function webSearch(q: string): Promise<Hit[]> {
  if (!isDesktop()) return [];
  const tries: [string, (t: string) => Hit[]][] = [
    ['https://www.bing.com/search?format=rss&count=30&q=' + encodeURIComponent(q), parseBingRss],
    ['https://html.duckduckgo.com/html/?q=' + encodeURIComponent(q), parseDuck],
  ];
  for (const [url, parse] of tries) {
    try { const hits = parse(await get(url)); if (hits.length) return hits; } catch { /* next engine */ }
  }
  return [];
}

/** Keep manufacturer-site results, PDFs first. */
export function filterHits(hits: Hit[], mfr: string): DocRef[] {
  const doms = mfrDomains(mfr);
  return hits.filter((h) => doms.some((d) => h.url.toLowerCase().includes(d)))
    .map((h) => ({ mfr, title: h.title, url: h.url, kind: kindOf(h.title + ' ' + h.url), from: 'web search' as const }))
    .sort((a, b) => Number(/\.pdf|\/dam\//i.test(b.url)) - Number(/\.pdf|\/dam\//i.test(a.url)));
}

export async function openSearchInBrowser(q: string) {
  const url = 'https://www.bing.com/search?q=' + encodeURIComponent(q);
  if (isDesktop()) { const { openUrl } = await import('@tauri-apps/plugin-opener'); await openUrl(url); }
  else window.open(url, '_blank', 'noopener');
}
