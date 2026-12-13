import { BUNDLED, history, versionedFamilies, type Definition } from '../models/definitions';
import { OPS, newFamily, copyFamily, checkDefinition, saveFamily, productJob, recordBuild, FAMILY_ID, SCRIPT_FAMILIES, type Note } from './editor';
import type { LoadedModel } from '../models/library';
import { isDesktop } from '../io/docs';

/** The family editor screen (Script tab). */
export interface Ctx {
  h: <K extends keyof HTMLElementTagNameMap>(tag: K, attrs?: Record<string, unknown>, ...kids: (Node | string | null | undefined | false)[]) => HTMLElementTagNameMap[K];
  say: (t: string, ms?: number) => void;
  render: () => void;
  build: (job: import('../models/types').ModelJob) => Promise<LoadedModel>;
  show: (m: LoadedModel) => void;
}

const DKEY = 'obm.family.draft';
const loadDraft = (): Definition | null => { try { return JSON.parse(localStorage.getItem(DKEY) ?? 'null'); } catch { return null; } };
const saveDraft = (d: Definition | null) => (d ? localStorage.setItem(DKEY, JSON.stringify(d)) : localStorage.removeItem(DKEY));
const UNITS = ['in', 'deg', 'ratio', 'bool', 'code', 'setting'];
let notes: Note[] = [];
let open = new Set<string>(['values', 'products', 'parts']);

/** Definition families the editor can open (bundled, and made or changed on this computer). */
export function editableFamilies(): string[] {
  return versionedFamilies().filter((f) => !!history(f).at(-1)?.definition);
}
const fmt = (v: unknown) => (v === undefined || v === null ? '' : typeof v === 'string' ? v : JSON.stringify(v));
const parse = (t: string): unknown => { const s = t.trim(); if (s === '') return undefined; try { return JSON.parse(s); } catch { return isNaN(Number(s)) ? s : Number(s); } };

export function familyEditor(s: HTMLElement, c: Ctx) {
  const { h } = c;
  s.append(h('h2', {}, 'Part families'), h('div', { class: 'muted' }, 'A family is one kind of product (for example a floor closer or a wall stop): its values, its parts built from fixed shape operations, and the checks the validators measure. A new product of the family is just new values from its documents. Nothing here is Python, and saving makes a version you can restore.'));
  let d = loadDraft();
  const fams = editableFamilies();
  const pick = h('select', {}, h('option', { value: '' }, d ? `Editing: ${d.family}` : 'Open a family…'), ...fams.map((f) => h('option', { value: f }, `${f} (v${history(f).at(-1)!.version})`))) as HTMLSelectElement;
  pick.onchange = () => { if (!pick.value) return; saveDraft(JSON.parse(JSON.stringify(history(pick.value).at(-1)!.definition))); notes = []; c.render(); };
  s.append(h('div', { class: 'btns' }, pick, h('button', { onclick: () => { newBox.style.display = newBox.style.display === 'none' ? 'block' : 'none'; } }, 'New family…'),
    d ? h('button', { onclick: () => { if (confirmDiscard()) { saveDraft(null); notes = []; c.render(); } } }, 'Close') : null));

  // ---- new family form
  const id = h('input', { placeholder: 'family id, e.g. floor_closer_bts' }) as HTMLInputElement;
  const desc = h('input', { placeholder: 'what it is, e.g. dormakaba BTS80 floor closer' }) as HTMLInputElement;
  const maker = h('input', { placeholder: 'manufacturer (file name), e.g. dormakaba' }) as HTMLInputElement;
  const part = h('input', { placeholder: 'part word (file name), e.g. FloorCloser' }) as HTMLInputElement;
  const from = h('select', {}, h('option', { value: '' }, 'Start empty (one box)'), ...fams.map((f) => h('option', { value: f }, `Start from ${f}`))) as HTMLSelectElement;
  const newBox = h('div', { class: 'item', style: 'display:none' }, id, desc, maker, part, from, h('div', { class: 'btns' }, h('button', { class: 'primary', onclick: () => {
    const fid = id.value.trim();
    if (!FAMILY_ID.test(fid)) return c.say('Family id: lowercase letters, digits and _, starting with a letter', 5000);
    if (BUNDLED[fid] || history(fid).some((v) => v.date) || SCRIPT_FAMILIES.includes(fid)) return c.say(`${fid} already exists`, 5000);
    const base = from.value ? history(from.value).at(-1)!.definition! : null;
    const nd = base ? copyFamily(base, fid, desc.value) : newFamily(fid, desc.value, maker.value, part.value);
    nd.naming = { manufacturer: maker.value, series: (nd.naming as { series?: string })?.series ?? '', part: part.value || (nd.naming as { part?: string })?.part || 'Part' };
    saveDraft(nd); notes = []; c.render();
  } }, 'Create draft')));
  for (const i of [id, desc, maker, part]) i.style.cssText = 'width:100%;box-sizing:border-box;margin:2px 0';
  s.append(newBox);
  if (!d) { s.append(opGuide(c)); return; }
  const D: Definition = d;
  const isNew = !BUNDLED[D.family] && !history(D.family).some((v) => v.date);
  const change = () => { saveDraft(D); };
  const sec = (key: string, title: string, body: () => (Node | string)[]) => {
    const det = h('details', open.has(key) ? { open: '' } : {}, h('summary', {}, title), ...body());
    det.addEventListener('toggle', () => { (det as HTMLDetailsElement).open ? open.add(key) : open.delete(key); });
    return det;
  };
  s.append(h('div', { class: 'muted', style: 'margin:6px 0' }, `${D.family}: ${isNew ? 'new family, not saved yet' : `draft of version ${history(D.family).at(-1)!.version}`}. Drafts stay on this computer until saved.`));

  // ---- general
  const txt = (label: string, get: () => string, set: (v: string) => void, area = false) => {
    const el = (area ? h('textarea', { style: 'height:60px' }) : h('input', { style: 'width:100%;box-sizing:border-box' })) as HTMLInputElement;
    el.value = get(); el.onchange = () => { set(el.value); change(); };
    return h('label', { style: 'display:block;margin:3px 0' }, h('div', { class: 'muted', style: 'font-size:11px' }, label), el);
  };
  const naming = (D.naming ?? (D.naming = {})) as Record<string, string>;
  s.append(sec('general', 'General', () => [
    txt('Description', () => String(D.description ?? ''), (v) => { D.description = v; }),
    txt('Source (catalog, template, parts manual)', () => String(D.source ?? ''), (v) => { D.source = v; }),
    txt('File name: manufacturer', () => naming.manufacturer ?? '', (v) => { naming.manufacturer = v; }),
    txt('File name: series', () => naming.series ?? '', (v) => { naming.series = v; }),
    txt('File name: part word', () => naming.part ?? '', (v) => { naming.part = v; }),
    txt('Estimates (one per line: anything not from a document)', () => ((D.estimates as string[]) ?? []).join('\n'), (v) => { D.estimates = v.split('\n').map((x) => x.trim()).filter(Boolean); }, true)]));

  // ---- values
  s.append(sec('values', `Values (${Object.keys(D.params).length})`, () => {
    const t = h('table', {}, h('tr', {}, ...['Key', 'Label', 'Unit', 'Req.', 'Default', 'Words to find it', ''].map((x) => h('th', {}, x))));
    for (const [k, p] of Object.entries(D.params)) {
      const inp = (v: unknown, w: number, set: (v: string) => void) => { const e = h('input', { style: `width:${w}px` }) as HTMLInputElement; e.value = fmt(v); e.onchange = () => { set(e.value); change(); }; return e; };
      const unit = h('select', {}, ...UNITS.map((u) => h('option', { selected: u === p.unit }, u))) as HTMLSelectElement;
      unit.onchange = () => { p.unit = unit.value; change(); };
      const req = h('input', { type: 'checkbox', checked: !!p.required }) as HTMLInputElement;
      req.onchange = () => { p.required = req.checked; change(); };
      t.append(h('tr', {}, h('td', {}, k), h('td', {}, inp(p.label, 110, (v) => { p.label = v; })), h('td', {}, unit), h('td', {}, req),
        h('td', {}, inp(p.default, 60, (v) => { p.default = parse(v); })), h('td', {}, inp((p.find ?? []).join(', '), 110, (v) => { p.find = v.split(',').map((x) => x.trim()).filter(Boolean); })),
        h('td', {}, h('button', { onclick: () => { delete D.params[k]; change(); c.render(); } }, '×'))));
    }
    const nk = h('input', { placeholder: 'new key, e.g. backset', style: 'width:140px' }) as HTMLInputElement;
    return [h('div', { style: 'overflow-x:auto' }, t), h('div', { class: 'btns' }, nk, h('button', { onclick: () => {
      const k = nk.value.trim(); if (!/^[A-Za-z_]\w*$/.test(k) || k in D.params) return c.say('Key: letters, digits, _ (not used yet)');
      D.params[k] = { label: k, unit: 'in', required: true, find: [] }; change(); c.render();
    } }, 'Add value'))];
  }));

  // ---- products
  const specs = (D.specs ?? (D.specs = {})) as Record<string, Record<string, unknown>>;
  const keys = Object.keys(D.params).filter((k) => ['in', 'deg', 'ratio', 'bool', 'code'].includes(D.params[k].unit));
  const fin = h('input', { placeholder: 'finish, e.g. US26D', style: 'width:90px' }) as HTMLInputElement;
  fin.value = localStorage.getItem('obm.family.finish') ?? '';
  fin.onchange = () => localStorage.setItem('obm.family.finish', fin.value);
  const buildProduct = async (spec: string) => {
    const bad = checkDefinition(D).filter((n) => n.level === 'FAIL');
    if (bad.length) { notes = checkDefinition(D); c.render(); return c.say('Fix the problems listed under Check first', 5000); }
    if (!isDesktop()) return c.say('Building needs the desktop app (Blender on this computer).', 5000);
    c.say(`Building ${spec} in Blender…`, 0);
    try { const job = productJob(D, { spec, finish: fin.value || undefined }); const m = await c.build(job); c.show(m); c.say(`Built ${m.name} from this draft (preview)`, 6000); }
    catch (e) { c.say(String(e), 12000); }
  };
  s.append(sec('products', `Products (${Object.keys(specs).length})`, () => {
    const t = h('table', {}, h('tr', {}, h('th', {}, 'Product'), ...keys.map((k) => h('th', { title: D.params[k].label }, k)), h('th', {}, 'Source'), h('th', {}, '')));
    for (const [sp, vals] of Object.entries(specs)) {
      const cell = (k: string) => { const e = h('input', { style: 'width:52px' }) as HTMLInputElement; e.value = fmt(vals[k]); e.onchange = () => { const v = parse(e.value); if (v === undefined) delete vals[k]; else vals[k] = v; change(); }; return e; };
      const src = h('input', { style: 'width:120px', placeholder: 'document, page' }) as HTMLInputElement; src.value = fmt(vals.source);
      src.onchange = () => { vals.source = src.value; change(); };
      t.append(h('tr', {}, h('td', {}, sp), ...keys.map((k) => h('td', {}, cell(k))), h('td', {}, src),
        h('td', {}, h('button', { onclick: () => buildProduct(sp) }, 'Build'), h('button', { onclick: () => { delete specs[sp]; change(); c.render(); } }, '×'))));
    }
    const ns = h('input', { placeholder: 'product, e.g. BTS80 EN3', style: 'width:160px' }) as HTMLInputElement;
    return [h('div', { class: 'muted', style: 'font-size:11px' }, 'One row per product, values from its documents. Empty = the value\'s default.'), h('div', { style: 'overflow-x:auto' }, t),
      h('div', { class: 'btns' }, ns, h('button', { onclick: () => { const n = ns.value.trim(); if (!n || specs[n]) return; specs[n] = { source: '' }; change(); c.render(); } }, 'Add product'), fin)];
  }));

  // ---- parts
  const parts = D.parts as Record<string, unknown>[];
  const matKeys = Object.keys((D.materials as object) ?? {});
  s.append(sec('parts', `Parts (${parts.length})`, () => {
    const out: Node[] = [];
    parts.forEach((p, i) => {
      const f = (k: string, w = 120) => { const e = h('input', { style: `width:${w}px`, placeholder: k }) as HTMLInputElement; e.value = fmt(p[k]); e.onchange = () => { const v = e.value; if (k === 'explode') p[k] = parse(v); else p[k] = v; change(); }; return e; };
      const mat = h('select', {}, ...matKeys.map((m) => h('option', { selected: m === p.material }, m))) as HTMLSelectElement;
      mat.onchange = () => { p.material = mat.value; change(); };
      const ta = h('textarea', { spellcheck: 'false', style: 'height:120px' }) as HTMLTextAreaElement;
      ta.value = JSON.stringify(p.shape, null, 1);
      const err = h('div', { class: 'FAIL', style: 'font-size:11px' });
      ta.onchange = () => { try { p.shape = JSON.parse(ta.value); err.textContent = ''; change(); } catch (e) { err.textContent = 'Not valid JSON: ' + String(e).slice(0, 80); } };
      const ins = h('select', {}, h('option', { value: '' }, 'Replace shape with…'), ...OPS.map((o) => h('option', { value: o.op }, o.label))) as HTMLSelectElement;
      ins.onchange = () => { const o = OPS.find((x) => x.op === ins.value); if (!o) return; p.shape = JSON.parse(JSON.stringify(o.example)); change(); c.render(); };
      const wrap = h('select', {}, h('option', { value: '' }, 'Wrap shape in…'), ...OPS.filter((o) => 'shape' in o.example || 'base' in o.example).map((o) => h('option', { value: o.op }, o.label))) as HTMLSelectElement;
      wrap.onchange = () => { const o = OPS.find((x) => x.op === wrap.value); if (!o) return; const w = JSON.parse(JSON.stringify(o.example)); if ('base' in w) w.base = p.shape; else w.shape = p.shape; p.shape = w; change(); c.render(); };
      out.push(h('div', { class: 'item' }, h('div', { class: 'btns' }, f('name', 130), f('component', 160), f('item', 34), mat, f('moving', 70), f('explode', 90),
        h('button', { onclick: () => { parts.splice(i, 1); change(); c.render(); } }, '×')), ta, err, h('div', { class: 'btns' }, ins, wrap)));
    });
    out.push(h('div', { class: 'btns' }, h('button', { onclick: () => { parts.push({ name: `Part ${parts.length + 1}`, component: '', item: String(parts.length + 1), explode: [0, -1, 0], material: matKeys[0] ?? '', shape: JSON.parse(JSON.stringify(OPS[0].example)) }); change(); c.render(); } }, 'Add part')));
    return out;
  }));

  // ---- other sections as JSON
  const jsonSec = (key: string, title: string, help: string, empty: unknown) => sec(key, title, () => {
    const ta = h('textarea', { spellcheck: 'false', style: 'height:110px' }) as HTMLTextAreaElement;
    ta.value = JSON.stringify(D[key] ?? empty, null, 1);
    const err = h('div', { class: 'FAIL', style: 'font-size:11px' });
    ta.onchange = () => { try { D[key] = JSON.parse(ta.value); err.textContent = ''; change(); } catch (e) { err.textContent = 'Not valid JSON: ' + String(e).slice(0, 80); } };
    return [h('div', { class: 'muted', style: 'font-size:11px' }, help), ta, err];
  });
  s.append(
    jsonSec('materials', 'Materials', '{"key": {"finish": true, "default": "US26D"}} takes the ordered finish; {"name": "Steel", "color": [r, g, b], "rough": 0.4, "metal": 1} is fixed.', {}),
    jsonSec('derived', 'Derived values', 'Named formulas worked out in order, e.g. {"x0": "-W/2"}.', {}),
    jsonSec('data', 'Tables', 'Fixed tables from the documents (e.g. template rows), used by formulas as they are.', {}),
    jsonSec('templates', 'Templates', 'Named shapes used with {"op": "use", "template": name}.', {}),
    jsonSec('published', 'Checks (published dimensions)', '{"label", "value" (formula), "tol", "measure": {"kind": "size", "node": part, "axis": "x"} or {"kind": "dist", "a", "b", "axis"}}.', []),
    jsonSec('motions', 'Motions', 'How parts move, e.g. {"lever": {"type": "rotate", "axis": [0, 1, 0], "origin": [0, 0, 0], "range_deg": [0, 45]}}.', {}));
  s.append(sec('json', 'Whole definition (JSON)', () => {
    const ta = h('textarea', { spellcheck: 'false' }) as HTMLTextAreaElement;
    ta.value = JSON.stringify(D, null, 1);
    return [ta, h('div', { class: 'btns' }, h('button', { onclick: () => { try { const nd = JSON.parse(ta.value); if (nd.family !== D.family) throw new Error('The family id cannot change here'); saveDraft(nd); c.render(); } catch (e) { c.say(String(e), 6000); } } }, 'Apply'))];
  }));

  // ---- check, preview, save
  const note = h('input', { placeholder: 'what changed and from which document', style: 'width:100%;box-sizing:border-box' }) as HTMLInputElement;
  s.append(h('div', { class: 'btns', style: 'margin-top:8px' },
    h('button', { onclick: () => { notes = checkDefinition(D); if (!notes.length) notes = [{ level: 'INFO', where: D.family, text: 'No problems found.' }]; c.render(); } }, 'Check'),
    h('button', { onclick: () => { const sp = Object.keys(specs)[0]; if (!sp) return c.say('Add a product with its values first', 5000); buildProduct(sp); } }, 'Build first product')),
    note, h('div', { class: 'btns' }, h('button', { class: 'primary', onclick: () => {
      try { const v = saveFamily(D, note.value); saveDraft(JSON.parse(JSON.stringify(v.definition))); notes = [{ level: 'INFO', where: D.family, text: `Saved as version ${v.version}. Products now build from it (and it syncs through Dropbox).` }]; c.render(); }
      catch (e) { notes = [{ level: 'FAIL', where: 'save', text: String(e) }]; c.render(); }
    } }, isNew ? 'Save new family' : 'Save as new version')));
  for (const n of notes) s.append(h('div', { class: n.level, style: 'font-size:12px' }, `${n.level} ${n.where}: ${n.text}`));
  if (!isNew && Object.keys(specs).length) {
    s.append(h('h3', {}, 'Build a product (saved version)'), ...Object.keys(specs).map((sp) => h('div', { class: 'btns' }, h('span', {}, sp), h('button', { onclick: async () => {
      if (!isDesktop()) return c.say('Building needs the desktop app (Blender on this computer).', 5000);
      try { const job = productJob(D, { spec: sp, finish: fin.value || undefined }, false); c.say(`Building ${job.name}…`, 0); const m = await c.build(job); recordBuild(job); c.show(m); c.say(`Built ${m.name}; it is listed in the Library`, 6000); }
      catch (e) { c.say(String(e), 12000); }
    } }, 'Build and add to Library'))));
  }
  s.append(opGuide(c));
}

function confirmDiscard() { return true; }

function opGuide(c: Ctx) {
  const { h } = c;
  return h('details', {}, h('summary', {}, 'Shape operations'), ...OPS.map((o) => h('div', { style: 'margin:4px 0' }, h('strong', {}, `${o.op}`), ` ${o.label}: ${o.help}`)),
    h('div', { class: 'muted', style: 'margin-top:6px' }, 'Formula functions: circle, rounded_rect, hull, prism_secs, bezier, strap_outline, elbow, swing_linkage, swing_pose, stack_down, and sin, cos, sqrt, radians, min, max, range, zip.'));
}
