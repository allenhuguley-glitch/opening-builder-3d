import { SERIES, enumerate, decode, isComplete, type CatalogItem } from './series';

/** Catalog = seed tables (enumerated) + items imported from manufacturer catalogs / price books. */
const KEY = 'obm.catalog.imported';
let seed: CatalogItem[] | null = null;
/** Listed part numbers: only those that build a complete model today (person 12/14). */
export function seedItems() { return (seed ??= SERIES.flatMap(enumerate).filter(isComplete)); }
export function importedItems(): CatalogItem[] { try { return JSON.parse(localStorage.getItem(KEY) ?? '[]'); } catch { return []; } }
export function addImported(items: CatalogItem[]) {
  const have = new Map(importedItems().map((i) => [i.manufacturer + '|' + i.pn, i]));
  for (const i of items) have.set(i.manufacturer + '|' + i.pn, i);
  localStorage.setItem(KEY, JSON.stringify([...have.values()]));
  return have.size;
}
export function clearImported() { localStorage.removeItem(KEY); }
export function allItems() { return [...seedItems(), ...importedItems()]; }
export function search(q: string, mfr = '', cat = ''): CatalogItem[] {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const found = allItems().filter((i) => (!mfr || i.manufacturer === mfr) && (!cat || i.category === cat) &&
    words.every((w) => hay(i).includes(w)));
  // a typed order number that is not listed (not modeled yet, e.g. "8205 LE1MD 26D") is read with the maker's How To Order codes
  const have = new Set(found.map((i) => i.seriesId + '|' + i.pn));
  const typed = decode(q).filter((i) => (!mfr || i.manufacturer === mfr) && (!cat || i.category === cat) && !have.has(i.seriesId + '|' + i.pn));
  return [...typed, ...found];
}

// search text is built once per item (about 35,000 seed part numbers), not on every keystroke
const hays = new WeakMap<CatalogItem, string>();
function hay(i: CatalogItem) { let t = hays.get(i); if (t === undefined) hays.set(i, (t = (i.pn + ' ' + i.description + ' ' + i.manufacturer).toLowerCase())); return t; }
