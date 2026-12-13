import { meterMissing } from './meter';
import { modelFor, type CatalogItem } from '../catalog/series';
import { fetchDoc, isDesktop } from '../io/docs';
import { BUILTIN, addToIndex, fromLocal, loadIndex, rank, type DocRef } from './docindex';
import { readHtml, readPdf, type Page } from './read';
import { recipeFor, type Recipe, type Val } from './recipes';
import { filterHits, webSearch } from './search';

/**
 * "Generate 3D model" for a part that has no model yet:
 *   1 find documents  2 download them  3 read dimensions  4 review  5 Blender  6 validators  7 status
 * Steps 1-3 are here; the UI shows step 4 and runs 5-7 (it owns the viewer).
 */
export interface Step { name: string; state: 'wait' | 'run' | 'ok' | 'warn' | 'fail'; note?: string }
export interface Research { item: CatalogItem; recipe: Recipe | null; docs: DocRef[]; read: { doc: DocRef; pages: number; error?: string }[]; vals: Val[]; log: string[] }

// ---- user settings: their Master Document Index file and saved-copies folder (desktop)
export const settings = {
  get indexFile() { return localStorage.getItem('obm.mdi') ?? ''; },
  set indexFile(v: string) { localStorage.setItem('obm.mdi', v); },
  get localFolder() { return localStorage.getItem('obm.localdocs') ?? ''; },
  set localFolder(v: string) { localStorage.setItem('obm.localdocs', v); },
  get webSearch() { return localStorage.getItem('obm.websearch') !== 'off'; },
  set webSearch(v: boolean) { localStorage.setItem('obm.websearch', v ? 'on' : 'off'); },
};

async function invoke<T>(cmd: string, args: Record<string, unknown>): Promise<T> {
  const { invoke } = await import('@tauri-apps/api/core');
  return invoke<T>(cmd, args);
}
/** Look in the local Dropbox "Claude Master" folder for the Master Document Index and saved copies, and use
 *  whatever is found for any setting still empty. Runs once per session on its own (and from the settings button). */
let autoTried = false;
export async function autoFindDocuments(force = false): Promise<{ found: string[]; looked: string[] }> {
  if (!isDesktop() || (autoTried && !force)) return { found: [], looked: [] };
  autoTried = true;
  const r = await invoke<{ index: string | null; local: string | null; looked: string[] }>('find_documents', {});
  const found: string[] = [];
  if (r.index && (force || !settings.indexFile)) { settings.indexFile = r.index; found.push(r.index); }
  if (r.local && (force || !settings.localFolder)) { settings.localFolder = r.local; found.push(r.local); }
  if (found.length) await refreshSources();
  return { found, looked: r.looked };
}

/** Re-read the user's index file and saved-copies folder into the document index. */
export async function refreshSources(): Promise<string> {
  if (!isDesktop()) return 'In the browser version, add documents with "Add a document" instead.';
  const notes: string[] = [];
  const { parseIndex } = await import('./docindex');
  if (settings.indexFile) {
    const buf = await invoke<ArrayBuffer>('read_doc', { path: settings.indexFile });
    const refs = parseIndex(new TextDecoder().decode(buf));
    await addToIndex(refs, 'your index');
    notes.push(`${refs.length.toLocaleString()} links from your index`);
  }
  if (settings.localFolder) {
    const files = await invoke<{ path: string; name: string }[]>('scan_pdfs', { dir: settings.localFolder });
    const refs = fromLocal(files);
    await addToIndex(refs, 'saved copy');
    notes.push(`${refs.length.toLocaleString()} saved PDFs`);
  }
  return notes.join(', ') || 'Nothing set yet.';
}

/** Documents the user hands over (file picker), read in place. */
const handed: { doc: DocRef; buf: ArrayBuffer }[] = [];
export function addHandedDoc(item: CatalogItem, name: string, buf: ArrayBuffer) {
  handed.push({ doc: { mfr: item.manufacturer, title: name.replace(/\.pdf$/i, ''), url: 'local:' + name, kind: /templ/i.test(name) ? 'template' : /catalog/i.test(name) ? 'catalog' : 'other', from: 'added by you' }, buf });
}

async function bytesOf(d: DocRef): Promise<ArrayBuffer> {
  const h = handed.find((x) => x.doc.url === d.url); if (h) return h.buf;
  if (d.local) return invoke<ArrayBuffer>('read_doc', { path: d.local });
  if (!isDesktop()) throw new Error('the browser version cannot download; use Add a document');
  const saved = await fetchDoc(d.mfr || 'Other', d.title.slice(0, 70), d.url);
  const fs = await import('@tauri-apps/plugin-fs');
  const b = await fs.readFile(saved!.file, { baseDir: fs.BaseDirectory.AppData });
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer;
}
async function pagesOf(buf: ArrayBuffer): Promise<Page[]> {
  const head = new TextDecoder().decode(new Uint8Array(buf.slice(0, 5)));
  return head === '%PDF-' ? readPdf(buf) : readHtml(new TextDecoder().decode(buf));
}

export async function research(item: CatalogItem, onStep: (steps: Step[]) => void): Promise<Research> {
  const recipe = recipeFor(item);
  const steps: Step[] = [
    { name: 'Find documents (your index, saved copies, known links)', state: 'run' },
    { name: 'Search the web for anything missing', state: 'wait' },
    { name: 'Download and read the documents', state: 'wait' },
    { name: 'Pull out the dimensions', state: 'wait' },
  ];
  const tick = () => onStep(steps.map((s) => ({ ...s })));
  tick();
  const log: string[] = [];
  let mdiNote = '';
  if (isDesktop() && !settings.indexFile) {
    try { const a = await autoFindDocuments(); if (a.found.length) log.push(`Found in your Dropbox: ${a.found.join(', ')}`); } catch (e) { log.push(`Dropbox search failed: ${e}`); }
  }
  if (!settings.indexFile) mdiNote = isDesktop()
    ? ' · Master Document Index NOT SET and not found in Dropbox/Claude Master. Set it under Manufacturers > Where to find documents'
    : ' · the browser version cannot read your Master Document Index; use the desktop app';
  const terms = recipe?.terms(item) ?? [item.series || item.pn.split(' ')[0]];
  const kinds = recipe?.kinds ?? ['parts', 'template', 'install', 'cutsheet', 'catalog'];
  const pool = [...BUILTIN, ...(await loadIndex()), ...handed.filter((x) => x.doc.mfr === item.manufacturer).map((x) => x.doc)];
  let docs = rank(pool, item.manufacturer, terms, kinds).filter((d) => !recipe?.accept || recipe.accept(d, item));
  handed.forEach((x) => { if (!docs.some((d) => d.url === x.doc.url)) docs.unshift(x.doc); });
  steps[0].state = docs.length ? 'ok' : 'warn'; steps[0].note = `${docs.length} found` + mdiNote;
  steps[1].state = 'run'; tick();

  const haveTemplate = docs.some((d) => d.kind === kinds[0]);
  if (!haveTemplate && settings.webSearch && isDesktop()) {
    const qs = recipe?.queries(item) ?? [`${item.manufacturer} ${terms[0]} parts manual pdf`, `${item.manufacturer} ${terms[0]} template pdf`];
    for (const q of qs) {
      const hits = filterHits(await webSearch(q), item.manufacturer);
      log.push(`Web search "${q}": ${hits.length} manufacturer results`);
      for (const hRef of hits.filter((d) => !recipe?.accept || recipe.accept(d, item)).slice(0, 4)) if (!docs.some((d) => d.url === hRef.url)) docs.push(hRef);
    }
    await addToIndex(docs.filter((d) => d.from === 'web search'));
    steps[1].state = docs.some((d) => d.from === 'web search') ? 'ok' : 'warn';
    steps[1].note = docs.some((d) => d.from === 'web search') ? 'found more on the manufacturer site' : 'nothing usable came back';
  } else { steps[1].state = 'ok'; steps[1].note = haveTemplate ? 'not needed' : isDesktop() ? 'web search is off' : 'desktop app only'; }
  docs = docs.slice(0, 6);
  steps[2].state = 'run'; tick();

  const vals = recipe?.start(item) ?? [];
  const read: Research['read'] = [];
  for (const d of docs) {
    try {
      const pages = await pagesOf(await bytesOf(d));
      read.push({ doc: d, pages: pages.length });
      recipe?.read(vals, pages, d, item);
      if (!recipe) log.push(`${d.title}: ${pages.length} pages saved for the ${item.category.toLowerCase()} script`);
    } catch (e) { read.push({ doc: d, pages: 0, error: String(e) }); }
  }
  steps[2].state = read.some((r) => r.pages) ? 'ok' : 'warn';
  steps[2].note = `${read.filter((r) => r.pages).length} of ${read.length} read`;
  steps[3].state = 'run'; tick();
  recipe?.finish(vals, item);
  if (recipe) meterMissing(recipe.family, vals);        // any value still empty: metered from a documented part, or left empty
  const missing = vals.filter((v) => v.required && v.value === null);
  const metered = vals.filter((v) => v.from === 'metered');
  steps[3].state = !recipe ? 'warn' : missing.length || metered.length ? 'warn' : 'ok';
  steps[3].note = !recipe ? notBuilt(item) : missing.length ? `${missing.length} value(s) have no document and no documented part to scale from: enter them to build` : metered.length ? `${metered.length} value(s) metered from a documented part (not Verified)` : 'all found';
  tick();
  return { item, recipe, docs, read, vals, log };
}

/** Why this exact part number cannot be built yet: the series' own reason (e.g. which lock functions the
 *  Blender script covers so far), or that the category has no document reader yet. */
export function notBuilt(item: CatalogItem): string {
  const j = modelFor(item);
  if (typeof j === 'string' && j !== 'No 3D builder for this series yet.') return j + ' The documents found are saved for that work.';
  return `no Blender script for ${item.category.toLowerCase()} yet; the documents found are saved for that work`;
}
