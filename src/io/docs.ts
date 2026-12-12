/**
 * Manufacturer document library (read-only). In the desktop app, documents are fetched with the native
 * HTTP client (no browser CORS limits) and saved to the app's data folder:
 *   <AppData>/OpeningBuilder/library/<Manufacturer>/<file>
 * In a browser, links open in a new tab instead.
 */
export const isDesktop = () => typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window;

export interface CachedDoc { manufacturer: string; title: string; url: string; file: string; savedAt: string; bytes: number }

const KEY = 'obm.doclib';
export const listCached = (): CachedDoc[] => JSON.parse(localStorage.getItem(KEY) ?? '[]');
const saveList = (l: CachedDoc[]) => localStorage.setItem(KEY, JSON.stringify(l));
const safe = (s: string) => s.replace(/[^\w.-]+/g, '_').slice(0, 80);

export async function fetchDoc(manufacturer: string, title: string, url: string): Promise<CachedDoc | null> {
  if (!isDesktop()) { window.open(url, '_blank', 'noopener'); return null; }
  const { fetch } = await import('@tauri-apps/plugin-http');
  const fs = await import('@tauri-apps/plugin-fs');
  const r = await fetch(url, { method: 'GET', headers: { 'User-Agent': 'OpeningBuilder/0.1' } });
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  const buf = new Uint8Array(await r.arrayBuffer());
  const ct = r.headers.get('content-type') ?? '';
  const ext = ct.includes('pdf') ? '.pdf' : ct.includes('html') ? '.html' : (url.match(/\.(\w{2,4})(\?|$)/)?.[0].replace('?', '') ?? '');
  const dir = `library/${safe(manufacturer)}`;
  await fs.mkdir(dir, { baseDir: fs.BaseDirectory.AppData, recursive: true });
  const file = `${dir}/${safe(title)}${ext}`;
  await fs.writeFile(file, buf, { baseDir: fs.BaseDirectory.AppData });
  const doc: CachedDoc = { manufacturer, title, url, file, savedAt: new Date().toISOString(), bytes: buf.length };
  saveList([...listCached().filter((d) => d.file !== file), doc]);
  return doc;
}

export async function openCached(doc: CachedDoc) {
  if (!isDesktop()) return window.open(doc.url, '_blank', 'noopener');
  const { appDataDir, join } = await import('@tauri-apps/api/path');
  const { openPath } = await import('@tauri-apps/plugin-opener');
  await openPath(await join(await appDataDir(), doc.file));
}

/** Checks each link still answers. Desktop only (browsers block cross-site checks). */
export async function checkLink(url: string): Promise<number> {
  if (!isDesktop()) return -1;
  const { fetch } = await import('@tauri-apps/plugin-http');
  try { const r = await fetch(url, { method: 'GET' }); return r.status; } catch { return 0; }
}
