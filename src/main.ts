import * as THREE from 'three';
import { Viewer } from './ui/viewer';
import { registerBuiltins } from './parts/index';
import { allParts, getPart, defaults, onRegistryChange } from './core/registry';
import type { PartDef, Params, BuiltPart } from './core/types';
import { buildOpening, defaultSpec, PRESETS, RULES, type Assembly, type OpeningSpec, type OpeningType } from './assembly/opening';
import { validatePartScale, measure } from './validate/scale';
import { validatePartMesh } from './validate/mesh';
import { codeCheck } from './validate/code';
import type { Result } from './validate/types';
import { loadManufacturers, addManufacturer } from './data/manufacturers';
import { fetchDoc, listCached, openCached, isDesktop, checkLink } from './io/docs';
import { exportGLB, importGLB, pickFile, download } from './io/files';
import { runScript, EXAMPLE, saveScript, savedScripts, loadSavedScripts, deleteScript } from './scripting/script';
import { fmtIn, inch, toInch } from './core/units';
import { FINISH_NAMES } from './core/geom';
import { FUNCTIONS_8200 } from './parts/lock_sargent_8200';
import { PREBUILT, loadModel, explode, components, applyMotion, poseCloser, findBlender, blenderPath, setBlenderPath, type LoadedModel } from './models/library';
import type { ModelSet } from './assembly/opening';
import { validateModel } from './validate/model';
import { SERIES, modelFor, type CatalogItem } from './catalog/series';
import { search, addImported, importedItems, clearImported, seedItems } from './catalog/store';
import { PATTERNS, pdfText, extract, extractCSV } from './catalog/importer';

registerBuiltins();
loadSavedScripts();

const $ = <T extends HTMLElement>(s: string) => document.querySelector(s) as T;
function h<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, unknown> = {}, ...kids: (Node | string | null | undefined | false)[]) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v as EventListener);
    else if (k === 'class') e.className = String(v);
    else if (v !== undefined && v !== false) e.setAttribute(k, String(v));
  }
  for (const k of kids) if (k) e.append(k);
  return e;
}

const viewer = new Viewer($('#view'));
const toast = h('div', { id: 'toast' }); $('#view').append(toast);
let toastT = 0;
function say(t: string, ms = 2500) { toast.textContent = t; toast.style.display = t ? 'block' : 'none'; clearTimeout(toastT); if (t && ms) toastT = window.setTimeout(() => (toast.style.display = 'none'), ms); }
viewer.onMeasure = (t) => say(t, 0);

// ---------- state ----------
let mode: 'part' | 'assembly' | 'model' = 'part';
let currentModel: LoadedModel | null = null;
const modelState = { explode: 0, motion: {} as Record<string, number> };
let MODELS: ModelSet = {};
const generated: Record<string, LoadedModel> = {};
let currentPart: { def: PartDef; params: Params; built: BuiltPart } | null = null;
let asm: Assembly | null = null;
let spec: OpeningSpec = loadSpec() ?? defaultSpec('Interior office');
let building: THREE.Object3D | null = null;
let lastResults: Result[] = [];
const anim = { door: 0, doorTarget: 0, lever: 0, leverTarget: 0, push: 0, pushTarget: 0, partAct: {} as Record<string, number> };

function loadSpec(): OpeningSpec | null { try { return JSON.parse(localStorage.getItem('obm.spec') ?? 'null'); } catch { return null; } }
const saveSpec = () => localStorage.setItem('obm.spec', JSON.stringify(spec));

// ---------- tabs ----------
const TABS = ['Catalog', 'Library', 'Assembly', 'Validate', 'Manufacturers', 'Script', 'Help'] as const;
type Tab = typeof TABS[number];
let tab: Tab = 'Library';
function renderTabs() {
  const n = $('#tabs'); n.innerHTML = '';
  for (const t of TABS) n.append(h('button', { class: t === tab ? 'on' : '', onclick: () => { tab = t; renderTabs(); renderSide(); } }, t));
}
function renderSide() {
  const s = $('#side'); s.innerHTML = '';
  ({ Catalog: sideCatalog, Library: sideLibrary, Assembly: sideAssembly, Validate: sideValidate, Manufacturers: sideMfr, Script: sideScript, Help: sideHelp } as Record<Tab, (e: HTMLElement) => void>)[tab](s);
}
onRegistryChange(() => { if (tab === 'Library') renderSide(); });

// ---------- Library (single part viewer) ----------
const CAT_ORDER = ['door', 'frame', 'hinge', 'lock', 'trim', 'strike', 'closer', 'exit', 'protection', 'threshold', 'stop', 'custom'];
function sideLibrary(s: HTMLElement) {
  s.append(h('h2', {}, 'Blender models'), h('div', { class: 'muted' }, 'Built in Blender to manufacturer data (your hinge, lever and closer skills). Every piece is separate: use Explode and the motion sliders.'));
  const ml = h('div', { class: 'list' });
  const names = [...new Set([...Object.keys(PREBUILT), ...Object.keys(generated)])];
  for (const n of names) {
    const man = PREBUILT[n]?.manifest ?? generated[n]?.manifest;
    ml.append(h('div', { class: 'item' + (currentModel?.name === n && mode === 'model' ? ' on' : ''), onclick: async () => { showModel(generated[n] ?? await loadModel(n)); renderSide(); } }, h('div', {}, man?.part_number || n), h('div', { class: 'muted' }, n)));
  }
  s.append(ml);
  if (currentModel && mode === 'model') s.append(modelControls(currentModel));
  s.append(h('h2', { style: 'margin-top:18px' }, 'Placeholder parts'), h('div', { class: 'muted' }, 'Simple stand-ins used where no Blender model exists yet (door, frame, lock case, exit device). Not built to manufacturer spec.'));
  const byCat = new Map<string, PartDef[]>();
  for (const p of allParts()) { if (!byCat.has(p.category)) byCat.set(p.category, []); byCat.get(p.category)!.push(p); }
  for (const c of [...byCat.keys()].sort((a, b) => CAT_ORDER.indexOf(a) - CAT_ORDER.indexOf(b))) {
    s.append(h('h3', {}, c));
    const l = h('div', { class: 'list' });
    for (const d of byCat.get(c)!) l.append(h('div', { class: 'item' + (currentPart?.def.id === d.id && mode === 'part' ? ' on' : ''), onclick: () => { showPart(d); renderSide(); } }, h('div', {}, `${d.manufacturer} ${d.series}`), h('div', { class: 'muted' }, d.name)));
    s.append(l);
  }
  if (currentPart && mode === 'part') {
    const { def, params } = currentPart;
    s.append(h('h3', {}, 'Options'));
    s.append(paramForm(def, params, () => showPart(def, params, false)));
    if (currentPart.built.actions?.length) {
      s.append(h('h3', {}, 'Working parts'));
      for (const a of currentPart.built.actions) {
        const r = h('input', { type: 'range', min: 0, max: 1, step: 0.01, value: anim.partAct[a] ?? 0, oninput: (e: Event) => { anim.partAct[a] = Number((e.target as HTMLInputElement).value); currentPart?.built.actuate?.(a, anim.partAct[a]); } });
        s.append(h('label', { class: 'row' }, a, r));
      }
    }
    s.append(h('h3', {}, 'Cut sheet overlay'), cutSheetForm());
    s.append(h('div', { class: 'btns' },
      h('button', { onclick: () => exportGLB(currentPart!.built.root, partFileName(def, params)) }, 'Export .glb'),
      h('button', { onclick: () => { lastResults = [...validatePartScale(def, params), ...validatePartMesh(def, params)]; tab = 'Validate'; renderTabs(); renderSide(); } }, 'Validate this part')));
  }
}
const partFileName = (d: PartDef, p: Params) => `${d.id}${p.hand ? '_' + p.hand : ''}_v01`;

function paramForm(def: PartDef, params: Params, onChange: () => void) {
  const f = h('div');
  for (const sp of def.params) {
    let input: HTMLElement;
    const v = params[sp.key];
    if (sp.type === 'select') {
      input = h('select', { onchange: (e: Event) => { params[sp.key] = (e.target as HTMLSelectElement).value; onChange(); } },
        ...(sp.options ?? []).map((o) => h('option', { value: o, selected: String(v) === o }, def.id.startsWith('SAR_8200') && sp.key === 'function' ? `${o} ${FUNCTIONS_8200[o]?.label ?? ''}` : o)));
    } else if (sp.type === 'bool') {
      input = h('input', { type: 'checkbox', checked: !!v, onchange: (e: Event) => { params[sp.key] = (e.target as HTMLInputElement).checked; onChange(); } });
    } else {
      input = h('input', { type: 'number', value: v, step: sp.step ?? 0.0625, min: sp.min, max: sp.max, onchange: (e: Event) => { params[sp.key] = Number((e.target as HTMLInputElement).value); onChange(); } });
    }
    f.append(h('label', { class: 'row' }, `${sp.label}${sp.unit ? ` (${sp.unit})` : ''}`, input));
  }
  return f;
}

function cutSheetForm() {
  const w = h('input', { type: 'number', value: 8.5, step: 0.0625 }) as HTMLInputElement;
  const pl = h('select', {}, h('option', {}, 'front'), h('option', {}, 'side'), h('option', {}, 'top')) as HTMLSelectElement;
  const op = h('input', { type: 'range', min: 0.1, max: 1, step: 0.05, value: 0.5 }) as HTMLInputElement;
  const nudge = (x: number, y: number, z: number) => viewer.moveCutSheet(x, y, z);
  return h('div', {},
    h('div', { class: 'muted' }, 'Load a cut sheet picture (PNG/JPG). Enter the real width the picture covers so it shows at true scale, then line it up with the part.'),
    h('label', { class: 'row' }, 'Picture covers width (in)', w), h('label', { class: 'row' }, 'Plane', pl), h('label', { class: 'row' }, 'Opacity', op),
    h('div', { class: 'btns' },
      h('button', { onclick: async () => { const f = await pickFile('image/*'); if (f) viewer.addCutSheet(URL.createObjectURL(f), Number(w.value), pl.value as never, Number(op.value)); } }, 'Load picture'),
      h('button', { onclick: () => nudge(-1 / 16, 0, 0) }, '◀'), h('button', { onclick: () => nudge(1 / 16, 0, 0) }, '▶'),
      h('button', { onclick: () => nudge(0, 1 / 16, 0) }, '▲'), h('button', { onclick: () => nudge(0, -1 / 16, 0) }, '▼'),
      h('button', { onclick: () => viewer.clearCutSheet() }, 'Remove')));
}

function showPart(def: PartDef, params?: Params, frame = true) {
  mode = 'part'; asm = null;
  params = params ?? defaults(def);
  const built = def.build(params);
  built.root.userData.partId = def.id;
  built.root.traverse((o) => { o.userData.partId ??= def.id; });
  currentPart = { def, params, built };
  anim.partAct = {};
  const bb = new THREE.Box3().setFromObject(built.root);
  built.root.position.y = -bb.min.y + inch(0.01); // sit the part on the floor
  if (frame) viewer.persp.position.copy(viewer.controls.target).add(new THREE.Vector3(1, 0.6, -1.3));
  viewer.setContent(built.root, frame);
  showInfo(built.root);
}

// ---------- Assembly ----------
function sideAssembly(s: HTMLElement) {
  s.append(h('h2', {}, 'Opening assembly'), h('div', { class: 'muted' }, 'Door, frame and hardware placed by the installation rules below. Change anything and press Build.'));
  const num = (label: string, get: () => number, set: (v: number) => void, step = 0.0625) =>
    h('label', { class: 'row' }, label, h('input', { type: 'number', value: get(), step, onchange: (e: Event) => { set(Number((e.target as HTMLInputElement).value)); } }));
  const chk = (label: string, get: () => boolean, set: (v: boolean) => void) =>
    h('label', { class: 'row' }, label, h('input', { type: 'checkbox', checked: get(), onchange: (e: Event) => set((e.target as HTMLInputElement).checked) }));
  const sel = (label: string, opts: string[], get: () => string, set: (v: string) => void) =>
    h('label', { class: 'row' }, label, h('select', { onchange: (e: Event) => set((e.target as HTMLSelectElement).value) }, ...opts.map((o) => h('option', { selected: o === get() }, o))));

  s.append(sel('Opening type', Object.keys(PRESETS), () => spec.type, (v) => { const keep = { nominalWidth: spec.nominalWidth, nominalHeight: spec.nominalHeight }; spec = { ...defaultSpec(v as OpeningType), ...keep }; renderSide(); rebuild(); }));
  s.append(h('label', { class: 'row' }, 'Name', h('input', { value: spec.name, onchange: (e: Event) => (spec.name = (e.target as HTMLInputElement).value) })));
  s.append(h('h3', {}, 'Door and frame'));
  s.append(num('Frame opening width (in)', () => spec.nominalWidth, (v) => (spec.nominalWidth = v)));
  s.append(num('Frame opening height (in)', () => spec.nominalHeight, (v) => (spec.nominalHeight = v)));
  s.append(num('Door thickness (in)', () => spec.doorThickness, (v) => (spec.doorThickness = v)));
  s.append(sel('Door material', ['Hollow metal', 'Wood'], () => spec.doorMaterial, (v) => (spec.doorMaterial = v as never)));
  s.append(num('Jamb depth (in)', () => spec.jambDepth, (v) => (spec.jambDepth = v)));
  s.append(h('h3', {}, 'Partition'));
  s.append(num('Wall thickness (in)', () => spec.wallThickness, (v) => (spec.wallThickness = v)));
  s.append(chk('Show wall', () => spec.showWall, (v) => (spec.showWall = v)));
  s.append(h('h3', {}, 'Hardware'));
  s.append(sel('Hinge size', ['4-1/2 x 4-1/2', '4-1/2 x 4', '5 x 4-1/2', '4 x 4'], () => String(spec.hingeParams.size), (v) => (spec.hingeParams = { ...spec.hingeParams, size: v })));
  const lockOpts = ['None', ...Object.keys(FUNCTIONS_8200).map((k) => `Sargent 8200 ${k}`), 'Sargent 10X 10G05', 'Sargent 10X 10U15', 'Sargent 10X 10U65'];
  const lockNow = spec.lock ? `${spec.lock.id.startsWith('SAR_8200') ? 'Sargent 8200' : 'Sargent 10X'} ${spec.lock.params.function}` : 'None';
  s.append(sel('Lock', lockOpts, () => lockNow, (v) => {
    if (v === 'None') spec.lock = null;
    else { const [, ser, fn] = v.split(' '); spec.lock = { id: ser === '8200' ? 'SAR_8200_MortiseLock_LNL' : 'SAR_10X_CylLock_LL', params: { function: fn } }; spec.exit = null; renderSide(); }
  }));
  const exitOpts = ['None', '8804 Night latch', '8810 Exit only', '8813 Key retracts', '8815 Passage'];
  s.append(sel('Exit device (Sargent 80)', exitOpts, () => (spec.exit ? String(spec.exit.params.function) : 'None'), (v) => { spec.exit = v === 'None' ? null : { id: 'SAR_80_8800_RimExit', params: { function: v } }; if (spec.exit) { spec.lock = null; renderSide(); } }));
  s.append(chk('Closer (Sargent 351 parallel arm)', () => spec.closer, (v) => (spec.closer = v)));
  s.append(chk('Kick plate (Rockwood K1050)', () => spec.kickPlate, (v) => (spec.kickPlate = v)));
  s.append(chk('Threshold (Pemko 171A)', () => spec.threshold, (v) => (spec.threshold = v)));
  s.append(sel('Finish', FINISH_NAMES, () => spec.finish, (v) => (spec.finish = v)));
  s.append(h('h3', {}, 'Code context'));
  s.append(chk('Panic hardware required (occupancy)', () => spec.occupancy.panicRequired, (v) => (spec.occupancy.panicRequired = v)));
  s.append(chk('Fire-rated opening', () => spec.occupancy.fireRated, (v) => (spec.occupancy.fireRated = v)));
  s.append(chk('On an accessible route', () => spec.occupancy.accessibleRoute, (v) => (spec.occupancy.accessibleRoute = v)));
  s.append(h('div', { class: 'btns' },
    h('button', { class: 'primary', onclick: () => rebuild() }, 'Build'),
    h('button', { onclick: () => { if (!asm) rebuild(); lastResults = codeCheck(asm!); tab = 'Validate'; renderTabs(); renderSide(); } }, 'Check code + install')));
  s.append(h('h3', {}, 'Operate'));
  const ang = h('input', { type: 'range', min: 0, max: 110, step: 1, value: anim.door, oninput: (e: Event) => { anim.doorTarget = anim.door = Number((e.target as HTMLInputElement).value); asm?.setAngle(anim.door); } });
  s.append(h('label', { class: 'row' }, 'Door angle', ang));
  s.append(h('div', { class: 'btns' },
    h('button', { onclick: () => toggleDoor() }, 'Open / close (O)'),
    h('button', { onclick: () => pressLever() }, 'Operate lever / bar (L)')));
  s.append(h('h3', {}, 'Building'));
  s.append(h('div', { class: 'muted' }, 'Load a building model (.glb / .gltf), then click Place and click a spot on the building floor. The opening is exported in meters, Y up.'));
  s.append(h('div', { class: 'btns' },
    h('button', { onclick: loadBuilding }, 'Load building'),
    h('button', { onclick: placeMode }, 'Place opening'),
    h('button', { onclick: () => asm && exportGLB(asm.root, spec.name.replace(/\W+/g, '_')) }, 'Export opening .glb'),
    h('button', { onclick: () => download(`${spec.name.replace(/\W+/g, '_')}.opening.json`, JSON.stringify(spec, null, 2), 'application/json') }, 'Save opening'),
    h('button', { onclick: async () => { const f = await pickFile('.json'); if (f) { spec = JSON.parse(await f.text()); renderSide(); rebuild(); } } }, 'Open opening')));
  s.append(h('h3', {}, 'Installation rules used'));
  const t = h('table'); for (const [k, r] of Object.entries(RULES)) t.append(h('tr', {}, h('td', {}, k), h('td', {}, fmtIn(r.v)), h('td', { class: 'muted' }, r.src)));
  s.append(t);
  if (asm?.notes.length) s.append(h('h3', {}, 'Notes'), ...asm.notes.map((n) => h('div', { class: 'WARN' }, n)));
}

function rebuild(show = true) {
  saveSpec();
  mode = 'assembly'; currentPart = null;
  asm = buildOpening(spec, MODELS);
  anim.door = anim.doorTarget = 0; asm.setAngle(0);
  const holder = new THREE.Group(); holder.name = 'scene_root';
  if (building) holder.add(building);
  holder.add(asm.root);
  viewer.setContent(holder, true);
  const cnt = codeCheck(asm).reduce((a, r) => ((a[r.status] = (a[r.status] ?? 0) + 1), a), {} as Record<string, number>);
  say(`Built ${spec.name}: ${cnt.PASS ?? 0} pass, ${cnt.FAIL ?? 0} fail, ${cnt.WARN ?? 0} warn`, 4000);
  if (tab === 'Assembly') renderSide();
}
function toggleDoor() { if (mode !== 'assembly' || !asm) return; anim.doorTarget = anim.doorTarget > 1 ? 0 : 90; }
function pressLever() {
  if (mode === 'assembly') { anim.leverTarget = 1; anim.pushTarget = 1; setTimeout(() => { anim.leverTarget = 0; anim.pushTarget = 0; }, 900); return; }
  if (currentPart?.built.actions?.length) { const a = currentPart.built.actions[0]; let t = 0; const id = setInterval(() => { t += 0.08; const v = t < 1 ? t : Math.max(0, 2 - t); currentPart?.built.actuate?.(a, v); if (t >= 2) clearInterval(id); }, 30); }
}
async function loadBuilding() {
  const f = await pickFile('.glb,.gltf'); if (!f) return;
  building = await importGLB(f);
  say(`Loaded ${f.name}`);
  if (asm) rebuild();
}
function placeMode() {
  if (!asm) rebuild();
  say('Click a floor point on the building where the hinge-side rabbet of the opening goes', 0);
  viewer.onPick = (hit) => {
    viewer.onPick = null;
    asm!.root.position.copy(hit.point);
    // orient so the door faces the clicked surface normal (horizontal part)
    const n = hit.face?.normal.clone().transformDirection(hit.object.matrixWorld) ?? new THREE.Vector3(0, 0, 1);
    n.y = 0; if (n.lengthSq() > 1e-6) asm!.root.rotation.y = Math.atan2(n.x, n.z);
    say('Placed. Rotate with the R key if needed.');
    return true;
  };
}
window.addEventListener('keydown', (e) => {
  if ((e.target as HTMLElement).closest('input,textarea,select')) return;
  const k = e.key.toLowerCase();
  if (k === 'o') toggleDoor();
  if (k === 'l' || k === 'p') pressLever();
  if (k === 'r' && asm) asm.root.rotation.y += Math.PI / 2;
});
viewer.onOperate = (o) => {
  let x: THREE.Object3D | null = o; let role = '';
  while (x) { if (x.userData.role) { role = String(x.userData.role); break; } x = x.parent; }
  if (mode === 'assembly') { if (role === 'lock' || role === 'exit') pressLever(); else toggleDoor(); } else pressLever();
};

// door/lever animation
setInterval(() => {
  if (mode !== 'assembly' || !asm) return;
  const step = (v: number, t: number, s: number) => (Math.abs(t - v) < s ? t : v + Math.sign(t - v) * s);
  const nd = step(anim.door, anim.doorTarget, 2.5);
  if (nd !== anim.door) { anim.door = nd; asm.setAngle(nd); }
  const nl = step(anim.lever, anim.leverTarget, 0.08);
  if (nl !== anim.lever) { anim.lever = nl; asm.actuate('lever', nl); asm.actuate('push', nl); }
}, 16);

// ---------- info panel ----------
viewer.onSelect = (o, hit) => showInfo(o, hit);
function showInfo(o: THREE.Object3D | null, hit?: THREE.Intersection) {
  const p = $('#info'); p.innerHTML = '';
  if (mode === 'model' && currentModel) { modelInfo(p, currentModel, o); return; }
  if (!o) { p.append(h('div', { class: 'muted' }, 'Click a part to see its details. Double-click to operate it.')); return; }
  let id = ''; let role = ''; let x: THREE.Object3D | null = o;
  while (x) { if (!role && x.userData.role) role = String(x.userData.role); if (!id && x.userData.partId) id = String(x.userData.partId); x = x.parent; }
  const def = getPart(id);
  p.append(h('h2', {}, def ? `${def.manufacturer} ${def.series}` : o.name));
  if (def) p.append(h('div', {}, def.name), h('div', { class: 'muted' }, def.description));
  p.append(h('h3', {}, 'Selected piece'), h('div', {}, o.name || '(unnamed)'), role && h('div', { class: 'muted' }, `Role in opening: ${role}`));
  const b = new THREE.Box3().setFromObject(o).getSize(new THREE.Vector3());
  p.append(h('div', {}, `Size: ${fmtIn(toInch(b.x))} × ${fmtIn(toInch(b.y))} × ${fmtIn(toInch(b.z))}`));
  if (hit) p.append(h('div', { class: 'muted' }, `Point: x ${fmtIn(toInch(hit.point.x))}, y ${fmtIn(toInch(hit.point.y))} AFF, z ${fmtIn(toInch(hit.point.z))}`));
  if (def) {
    const params = mode === 'part' && currentPart ? currentPart.params : asm?.parts.find((q) => q.def === id)?.params ?? defaults(def);
    const pubs = def.published(params);
    if (pubs.length) {
      p.append(h('h3', {}, 'Published dimensions'));
      const root = mode === 'part' ? currentPart!.built.root : def.build(params).root;
      root.updateMatrixWorld(true);
      const t = h('table', {}, h('tr', {}, h('th', {}, 'Dimension'), h('th', {}, 'Spec'), h('th', {}, 'Model'), h('th', {}, '')));
      for (const d of pubs) {
        const m = mode === 'part' ? measure(root, d.measure) : measure(def.build(params).root, d.measure);
        const ok = m !== null && Math.abs(m - d.value) <= d.tol + 1e-6;
        t.append(h('tr', {}, h('td', {}, d.label), h('td', {}, fmtIn(d.value)), h('td', {}, m === null ? '—' : fmtIn(m)), h('td', { class: ok ? (d.status === 'verified' ? 'PASS' : 'WARN') : 'FAIL' }, ok ? (d.status === 'verified' ? '✓' : 'unverified') : '✗')));
      }
      p.append(t);
    }
    if (def.assumptions?.length) { p.append(h('h3', {}, 'Assumptions to verify')); def.assumptions.forEach((a) => p.append(h('div', { class: 'WARN' }, '• ' + a))); }
    if (def.docs.length) {
      p.append(h('h3', {}, 'Manufacturer documents'));
      for (const d of def.docs) p.append(h('div', {}, h('a', { href: '#', onclick: async (e: Event) => { e.preventDefault(); try { const r = await fetchDoc(def.manufacturer, d.title, d.url); if (r) say(`Saved ${r.title} to your library`); } catch (er) { say(`Could not fetch: ${er}`); } } }, `${d.kind}: ${d.title}`)));
    }
  }
}

// ---------- Validate ----------
function sideValidate(s: HTMLElement) {
  s.append(h('h2', {}, 'Validators'), h('div', { class: 'muted' }, 'Independent checks. Scale and mesh checks rebuild each part and measure its actual geometry. Code and install checks measure the built opening.'));
  s.append(h('div', { class: 'btns' },
    h('button', { class: 'primary', onclick: () => { lastResults = allParts().flatMap((d) => [...validatePartScale(d), ...validatePartMesh(d)]); renderSide(); } }, 'Check all parts'),
    h('button', { onclick: async () => { const all: Result[] = []; for (const n of Object.keys(PREBUILT)) all.push(...validateModel(await loadModel(n))); for (const m of Object.values(generated)) all.push(...validateModel(m)); lastResults = all; renderSide(); } }, 'Check Blender models'),
    h('button', { onclick: () => { if (!asm) rebuild(); lastResults = codeCheck(asm!); renderSide(); } }, 'Check current opening'),
    h('button', { onclick: () => { const all: Result[] = []; for (const t of Object.keys(PRESETS)) { if (t !== 'Storefront') all.push(...codeCheck(buildOpening(defaultSpec(t as OpeningType), MODELS))); } lastResults = all; renderSide(); } }, 'Check all opening types'),
    lastResults.length > 0 && h('button', { onclick: exportReport }, 'Save report (CSV)')));
  if (!lastResults.length) return;
  const c = lastResults.reduce((a, r) => ((a[r.status] = (a[r.status] ?? 0) + 1), a), {} as Record<string, number>);
  s.append(h('div', { class: 'summary' }, ...(['PASS', 'FAIL', 'WARN', 'INFO'] as const).map((k) => h('span', { class: k }, `${c[k] ?? 0} ${k}`))));
  s.append(h('div', { class: 'muted' }, 'WARN on a scale check means the model matches the spec table, but nobody has yet confirmed that spec number against the manufacturer document.'));
  const t = h('table', {}, h('tr', {}, h('th', {}, ''), h('th', {}, 'Check'), h('th', {}, 'Result')));
  const order = { FAIL: 0, WARN: 1, INFO: 2, PASS: 3 } as const;
  for (const r of [...lastResults].sort((a, b) => order[a.status] - order[b.status])) {
    t.append(h('tr', {}, h('td', { class: r.status }, r.status),
      h('td', {}, h('div', {}, r.check), h('div', { class: 'muted' }, `${r.suite} · ${r.subject}${r.ref ? ' · ' + r.ref : ''}`)),
      h('td', {}, r.measured ?? '', r.expected ? h('div', { class: 'muted' }, 'need ' + r.expected) : null, r.note ? h('div', { class: 'muted' }, r.note) : null)));
  }
  s.append(t);
}
function exportReport() {
  const esc = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const rows = [['Status', 'Suite', 'Subject', 'Check', 'Expected', 'Measured', 'Reference', 'Note'], ...lastResults.map((r) => [r.status, r.suite, r.subject, r.check, r.expected, r.measured, r.ref, r.note])];
  download(`validation_${new Date().toISOString().slice(0, 10)}.csv`, rows.map((r) => r.map(esc).join(',')).join('\n'), 'text/csv');
}

// ---------- Manufacturers ----------
function sideMfr(s: HTMLElement) {
  s.append(h('h2', {}, 'Manufacturers'), h('div', { class: 'muted' }, isDesktop()
    ? 'Fetch saves a read-only copy of a document into your library so the program works offline.'
    : 'Running in a browser: links open in a new tab. The desktop app saves read-only copies for offline use.'));
  const q = h('input', { placeholder: 'Search maker or product type', style: 'width:100%;margin:6px 0', oninput: () => draw() }) as HTMLInputElement;
  const list = h('div', { class: 'list' });
  s.append(q, list);
  function draw() {
    list.innerHTML = '';
    const term = q.value.toLowerCase();
    for (const m of loadManufacturers().filter((m) => !term || (m.name + m.categories.join(' ') + (m.parent ?? '')).toLowerCase().includes(term))) {
      const status = h('span', { class: 'muted' });
      list.append(h('div', { class: 'item' },
        h('div', {}, h('strong', {}, m.name), m.parent ? h('span', { class: 'muted' }, ` · ${m.parent}`) : null),
        h('div', {}, ...m.categories.map((c) => h('span', { class: 'badge' }, c))),
        m.notes ? h('div', { class: 'muted' }, m.notes) : null,
        h('div', { class: 'btns' },
          h('button', { onclick: () => fetchDoc(m.name, 'Home page', m.website).then((d) => d && say('Saved')).catch((e) => say(String(e))) }, isDesktop() ? 'Fetch site' : 'Open site'),
          m.literature && h('button', { onclick: () => fetchDoc(m.name, 'Literature', m.literature!).then((d) => d && say('Saved')).catch((e) => say(String(e))) }, 'Literature'),
          isDesktop() && h('button', { onclick: async () => { status.textContent = '…'; const c = await checkLink(m.website); status.textContent = c >= 200 && c < 400 ? `link OK (${c})` : `link problem (${c})`; } }, 'Check link'),
          status)));
    }
  }
  draw();
  s.append(h('h3', {}, 'Add a document by link'));
  const mf = h('input', { placeholder: 'Manufacturer' }) as HTMLInputElement, ti = h('input', { placeholder: 'Title, e.g. 8200 template' }) as HTMLInputElement, ur = h('input', { placeholder: 'https://…pdf' }) as HTMLInputElement;
  s.append(mf, ti, ur, h('div', { class: 'btns' }, h('button', { onclick: () => fetchDoc(mf.value, ti.value, ur.value).then((d) => { if (d) { say('Saved'); renderSide(); } }).catch((e) => say(String(e))) }, isDesktop() ? 'Fetch' : 'Open')));
  const cached = listCached();
  if (cached.length) {
    s.append(h('h3', {}, 'My library (offline copies)'));
    for (const d of cached) s.append(h('div', { class: 'item' }, h('a', { href: '#', onclick: (e: Event) => { e.preventDefault(); openCached(d); } }, `${d.manufacturer} · ${d.title}`), h('div', { class: 'muted' }, `${(d.bytes / 1024).toFixed(0)} KB · ${d.savedAt.slice(0, 10)}`)));
  }
  s.append(h('h3', {}, 'Add a manufacturer'));
  const nm = h('input', { placeholder: 'Name' }) as HTMLInputElement, web = h('input', { placeholder: 'https://website' }) as HTMLInputElement, cats = h('input', { placeholder: 'Product types, comma separated' }) as HTMLInputElement;
  s.append(nm, web, cats, h('div', { class: 'btns' }, h('button', { onclick: () => { if (!nm.value) return; addManufacturer({ name: nm.value, website: web.value, categories: cats.value.split(',').map((x) => x.trim()).filter(Boolean) }); renderSide(); } }, 'Add')));
}

// ---------- Script ----------
function sideScript(s: HTMLElement) {
  s.append(h('h2', {}, 'Part scripts'), h('div', { class: 'muted' }, 'Write a new part in JavaScript. It runs on this computer, offline, and is added to the library. Saved scripts load each time the program starts.'));
  const ta = h('textarea', { spellcheck: 'false' }) as HTMLTextAreaElement;
  ta.value = localStorage.getItem('obm.script.draft') ?? EXAMPLE;
  ta.oninput = () => localStorage.setItem('obm.script.draft', ta.value);
  const out = h('div', { class: 'muted' });
  s.append(ta, h('div', { class: 'btns' },
    h('button', { class: 'primary', onclick: () => { try { const d = runScript(ta.value); out.className = 'PASS'; out.textContent = `Built ${d.id}`; showPart(d); } catch (e) { out.className = 'FAIL'; out.textContent = String(e); } } }, 'Run'),
    h('button', { onclick: () => { try { const d = runScript(ta.value); saveScript(d.id, ta.value); out.className = 'PASS'; out.textContent = `Saved ${d.id}`; renderSide(); } catch (e) { out.className = 'FAIL'; out.textContent = String(e); } } }, 'Save to library'),
    h('button', { onclick: () => { ta.value = EXAMPLE; } }, 'Example')), out);
  const saved = Object.keys(savedScripts());
  if (saved.length) {
    s.append(h('h3', {}, 'Saved scripts'));
    for (const id of saved) s.append(h('div', { class: 'item' }, id, ' ', h('button', { onclick: () => { ta.value = savedScripts()[id]; } }, 'Edit'), ' ', h('button', { onclick: () => { deleteScript(id); renderSide(); } }, 'Delete')));
  }
}

// ---------- Help ----------
function sideHelp(s: HTMLElement) {
  s.innerHTML = `<h2>How to use</h2>
  <h3>Mouse</h3><div>Left-drag orbit · right-drag pan · wheel zoom · click to select · double-click to operate (door swings, lever turns, bar pushes)</div>
  <h3>Keyboard</h3><div>W A S D move · Q / E down / up · arrows orbit · + / − zoom · Shift = faster<br>I isometric · X x-ray (see inside door and lock case) · M measure two points · F frame selection<br>O open/close door · L operate lever or exit bar · R rotate placed opening · 1–6 front, back, left, right, top, iso · Esc clear</div>
  <h3>Units</h3><div>All inputs are inches. Models export in meters, Y up (glTF standard).</div>
  <h3>Status words</h3><div><span class="PASS">PASS</span> measured and matches a verified number · <span class="WARN">WARN</span> matches, but the source number still needs checking against the manufacturer document · <span class="FAIL">FAIL</span> does not match or breaks a rule · <span class="INFO">INFO</span> field item.</div>
  <h3>Version</h3><div>Opening Builder 3D 0.1.0</div>`;
}

// ---------- toolbar ----------
const tog = (id: string, f: () => boolean) => { const b = $(`#${id}`); b.onclick = () => { b.classList.toggle('on', f()); }; };
tog('btnIso', () => { viewer.setIso(!viewer.iso); return viewer.iso; });
tog('btnXray', () => { viewer.setXray(!viewer.xray); return viewer.xray; });
tog('btnMeasure', () => { viewer.measuring = !viewer.measuring; say(viewer.measuring ? 'Measure: click two points' : '', viewer.measuring ? 0 : 1); return viewer.measuring; });
$('#btnFrame').onclick = () => viewer.frame(viewer.selected ?? viewer.content);
$('#btnShot').onclick = () => { const a = document.createElement('a'); a.href = viewer.screenshot(); a.download = 'opening-builder.png'; a.click(); };

// ---------- Blender models ----------
function showModel(m: LoadedModel) {
  mode = 'model'; currentModel = m; asm = null; currentPart = null;
  modelState.explode = 0; modelState.motion = {};
  viewer.persp.position.copy(viewer.controls.target).add(new THREE.Vector3(1, 0.7, 1.3));
  const holder = new THREE.Group(); holder.add(m.scene);
  const bb = new THREE.Box3().setFromObject(m.scene); m.scene.position.y = -bb.min.y + inch(0.02);
  viewer.setContent(holder, true);
  showInfo(null);
}
function modelControls(m: LoadedModel) {
  const d = h('div');
  d.append(h('h3', {}, 'Dissect'));
  const ex = h('input', { type: 'range', min: 0, max: 1.5, step: 0.01, value: modelState.explode, oninput: (e: Event) => { modelState.explode = Number((e.target as HTMLInputElement).value); explode(m.scene, modelState.explode); } });
  d.append(h('label', { class: 'row' }, 'Exploded view', ex));
  const mot = m.manifest.motions ?? {};
  if (Object.keys(mot).length || m.manifest.linkage) d.append(h('h3', {}, 'Working parts'));
  for (const [k, v] of Object.entries(mot)) {
    d.append(h('label', { class: 'row' }, k === 'swing' ? 'Door leaf swing (°)' : k === 'lever' ? 'Lever turn (°)' : k, h('input', { type: 'range', min: v.range_deg[0], max: v.range_deg[1], step: 1, value: modelState.motion[k] ?? 0, oninput: (e: Event) => { modelState.motion[k] = Number((e.target as HTMLInputElement).value); explode(m.scene, 0); applyMotion(m.scene, m.manifest, k, modelState.motion[k]); } })));
  }
  if (m.manifest.linkage) {
    d.append(h('label', { class: 'row' }, 'Door angle (°)', h('input', { type: 'range', min: 0, max: m.manifest.linkage.hold_open_deg, step: 0.5, value: 0, oninput: (e: Event) => poseCloser(m.scene, m.manifest, Number((e.target as HTMLInputElement).value)) })));
    d.append(h('div', { class: 'muted' }, `Arms re-solved every step from the data-sheet linkage (hold-open ${m.manifest.linkage.hold_open_deg}°).`));
  }
  d.append(h('div', { class: 'btns' },
    h('button', { onclick: () => { lastResults = validateModel(m); tab = 'Validate'; renderTabs(); renderSide(); } }, 'Validate model'),
    h('button', { onclick: () => exportGLB(m.scene, m.name) }, 'Export .glb')));
  return d;
}
function modelInfo(p: HTMLElement, m: LoadedModel, sel: THREE.Object3D | null) {
  p.append(h('h2', {}, m.manifest.part_number || m.name), h('div', { class: 'muted' }, `${m.name} · ${m.origin === 'prebuilt' ? 'prebuilt' : 'generated by Blender on this computer'}`));
  if (sel) {
    let x: THREE.Object3D | null = sel; while (x && !x.userData.obm_component) x = x.parent;
    if (x) { const b = new THREE.Box3().setFromObject(x).getSize(new THREE.Vector3()); p.append(h('h3', {}, 'Selected'), h('div', {}, `Item ${x.userData.obm_item}: ${x.userData.obm_component}`), h('div', { class: 'muted' }, `${fmtIn(toInch(b.x))} × ${fmtIn(toInch(b.y))} × ${fmtIn(toInch(b.z))}`)); }
  }
  p.append(h('h3', {}, 'Parts list'));
  const t = h('table', {}, h('tr', {}, h('th', {}, 'Item'), h('th', {}, 'Component'), h('th', {}, 'Qty')));
  for (const r of components(m.scene)) t.append(h('tr', {}, h('td', {}, r.item), h('td', {}, r.component), h('td', {}, String(r.names.length))));
  p.append(t);
  p.append(h('h3', {}, 'Source'), h('div', {}, m.manifest.source ?? ''));
  if (m.manifest.estimates?.length) { p.append(h('h3', {}, 'Estimated, not from the manufacturer')); m.manifest.estimates.forEach((e) => p.append(h('div', { class: 'WARN' }, '• ' + e))); }
}

// ---------- Catalog (part numbers) ----------
let catQuery = '', catMfr = '', catCat = '', catSel: CatalogItem | null = null, catPage = 0;
function sideCatalog(s: HTMLElement) {
  const all = seedItems().length + importedItems().length;
  s.append(h('h2', {}, 'Part numbers'), h('div', { class: 'muted' }, `${all.toLocaleString()} part numbers from ${SERIES.length} series plus anything imported. Pick one, then Generate 3D model. Nothing is modeled until you ask.`));
  const mfrs = [...new Set([...SERIES.map((x) => x.manufacturer), ...importedItems().map((i) => i.manufacturer)])].sort();
  const cats = [...new Set([...SERIES.map((x) => x.category), ...importedItems().map((i) => i.category)])].sort();
  const q = h('input', { placeholder: 'Search, e.g. 8205 LNL 26D', value: catQuery, style: 'width:100%;margin:6px 0' }) as HTMLInputElement;
  const mf = h('select', {}, h('option', { value: '' }, 'All manufacturers'), ...mfrs.map((m) => h('option', { selected: m === catMfr }, m))) as HTMLSelectElement;
  const ct = h('select', {}, h('option', { value: '' }, 'All categories'), ...cats.map((m) => h('option', { selected: m === catCat }, m))) as HTMLSelectElement;
  const list = h('div', { class: 'list' });
  const draw = () => {
    catQuery = q.value; catMfr = mf.value; catCat = ct.value;
    const res = search(catQuery, catMfr, catCat);
    list.innerHTML = '';
    const per = 60, pages = Math.max(1, Math.ceil(res.length / per)); catPage = Math.min(catPage, pages - 1);
    list.append(h('div', { class: 'muted' }, `${res.length.toLocaleString()} found. Click one with a green 3D tag to get the Generate 3D model button.`));
    for (const it of res.slice(catPage * per, catPage * per + per)) {
      const j = modelFor(it);
      list.append(h('div', { class: 'item' + (catSel?.pn === it.pn && catSel.manufacturer === it.manufacturer ? ' on' : ''), onclick: () => { catSel = it; renderSide(); } },
        h('div', {}, h('strong', {}, it.pn), ' ', h('span', { class: 'badge' }, it.manufacturer), typeof j !== 'string' ? h('span', { class: 'badge PASS' }, '3D') : null, it.imported ? h('span', { class: 'badge' }, 'imported') : null),
        h('div', { class: 'muted' }, it.description)));
    }
    if (pages > 1) list.append(h('div', { class: 'btns' }, h('button', { onclick: () => { catPage = Math.max(0, catPage - 1); draw(); } }, '◀'), `page ${catPage + 1} of ${pages}`, h('button', { onclick: () => { catPage = Math.min(pages - 1, catPage + 1); draw(); } }, '▶')));
  };
  q.oninput = () => { catPage = 0; draw(); }; mf.onchange = () => { catPage = 0; draw(); }; ct.onchange = () => { catPage = 0; draw(); };
  s.append(q, h('div', { class: 'btns' }, mf, ct));
  if (catSel) s.append(catalogDetail(catSel));
  s.append(list); draw();
  s.append(h('h3', {}, 'Import part numbers'), h('div', { class: 'muted' }, 'Pick a manufacturer catalog (PDF) or price book (CSV). Part numbers are read on this computer and saved with the file name and page they came from.'));
  const im = h('select', {}, ...[...new Set([...Object.keys(PATTERNS), ...mfrs])].sort().map((m) => h('option', {}, m))) as HTMLSelectElement;
  const out = h('div', { class: 'muted' });
  s.append(h('label', { class: 'row' }, 'Manufacturer', im), h('div', { class: 'btns' },
    h('button', { onclick: async () => {
      const f = await pickFile('.pdf,.csv,.txt'); if (!f) return;
      out.textContent = `Reading ${f.name}…`;
      try {
        const items = /\.pdf$/i.test(f.name) ? extract(im.value, await pdfText(await f.arrayBuffer()), f.name) : extractCSV(im.value, await f.text(), f.name);
        const n = addImported(items); out.className = 'PASS'; out.textContent = `Found ${items.length} part numbers in ${f.name}. Imported total: ${n}.`; renderSide();
      } catch (e) { out.className = 'FAIL'; out.textContent = String(e); }
    } }, 'Import file'),
    importedItems().length > 0 && h('button', { onclick: () => { clearImported(); renderSide(); } }, 'Clear imported')), out);
  s.append(h('h3', {}, 'Blender'));
  const bp = h('input', { value: blenderPath(), placeholder: 'Auto-detect', style: 'width:100%' }) as HTMLInputElement;
  const bs = h('div', { class: 'muted' }, isDesktop() ? '' : 'The browser version cannot run Blender; use the desktop app to generate new models.');
  s.append(h('div', { class: 'muted' }, 'Path to Blender (free, blender.org). Leave empty to find it automatically.'), bp, h('div', { class: 'btns' },
    h('button', { onclick: () => { setBlenderPath(bp.value.trim()); say('Saved'); } }, 'Save'),
    h('button', { onclick: async () => { try { bs.textContent = 'Found: ' + await findBlender(); } catch (e) { bs.textContent = String(e); } } }, 'Find Blender')), bs);
}
function catalogDetail(it: CatalogItem) {
  const j = modelFor(it);
  const d = h('div', { style: 'border:1px solid var(--line);border-radius:6px;padding:8px;margin:6px 0;background:#fafbfc' });
  d.append(h('div', {}, h('strong', {}, it.pn), ' · ', it.manufacturer, ' ', it.series), h('div', { class: 'muted' }, it.description));
  d.append(h('div', { class: it.verified ? 'PASS' : 'WARN' }, it.verified ? 'Options verified against catalog' : `Source: ${it.source} (not yet verified)`));
  if (typeof j === 'string') d.append(h('div', { class: 'INFO' }, j));
  else {
    const exists = PREBUILT[j.name] || generated[j.name];
    d.append(h('div', { class: 'btns' }, h('button', { class: 'primary', onclick: async (e: Event) => {
      const b = e.target as HTMLButtonElement; b.disabled = true; b.textContent = exists ? 'Loading…' : 'Blender is building…';
      try { const m = await loadModel(j.name, j); if (m.origin === 'generated') generated[j.name] = m; showModel(m); tab = 'Library'; renderTabs(); renderSide(); }
      catch (er) { say(String(er), 8000); b.disabled = false; b.textContent = 'Generate 3D model'; }
    } }, exists ? 'Show 3D model' : 'Generate 3D model'), h('span', { class: 'muted' }, j.name)));
  }
  return d;
}

async function loadSeedModels() {
  const pick = (re: RegExp) => Object.keys(PREBUILT).find((n) => re.test(n));
  const get = async (re: RegExp) => { const n = pick(re); return n ? loadModel(n) : undefined; };
  MODELS = { hinge: await get(/TA2714-4\.5x4\.5/), lever: await get(/LNL_Lever_RH/), closer: await get(/351-CPS/), kick: await get(/K1050/), threshold: await get(/171A-36/) };
}

renderTabs();
tab = 'Catalog'; renderTabs(); renderSide();
loadSeedModels().then(() => rebuild()).catch((e) => { console.error(e); rebuild(); });
void 0;
void inch;
