import * as THREE from 'three';
import { Viewer } from './ui/viewer';
import { registerBuiltins } from './parts/index';
import { allParts, getPart, defaults, onRegistryChange } from './core/registry';
import type { PartDef, Params, BuiltPart } from './core/types';
import { buildOpening, defaultSpec, PRESETS, RULES, ASSEMBLY_CLOSERS, type Assembly, type OpeningSpec, type OpeningType } from './assembly/opening';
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
import { PREBUILT, loadModel, explode, components, applyMotion, poseCloser, poseAll, addShowcase, findBlender, blenderPath, setBlenderPath, type LoadedModel } from './models/library';
import type { ModelSet } from './assembly/opening';
import { validateModel } from './validate/model';
import { RULES as PACK_RULES, buildPack, scheduleLines } from './export/obpack';
import { SERIES, modelFor, type CatalogItem } from './catalog/series';
import { search, addImported, importedItems, clearImported, seedItems } from './catalog/store';
import { PATTERNS, pdfText, extract, extractCSV } from './catalog/importer';
import type { ModelJob } from './models/types';
import { buildFresh, clearModelCache } from './models/library';
import { rollback, history, versionedFamilies, BUNDLED } from './models/definitions';
import { allEdits, editJob, isVerified, inspectLoaded, recordEdit } from './models/edits';
import { offlineCheck, buildRequest, pickRoute, sendClaudeCode, sendFolder, readFolderResult, storeFix, allFixes, approveFix, rejectFix, fixedJob, waitingChecks, setWaiting, type Fix, type Finding } from './check/check';
import { apiKey, setApiKey, askClaudeApi } from './check/claude-api';
import { Animator, actionsFor, CLOSER } from './models/animate';
import { research, refreshSources, autoFindDocuments, settings, addHandedDoc, notBuilt, type Research, type Step } from './research/pipeline';
import { recipeFor } from './research/recipes';
import { inspect, type Inspection } from './inspect/inspector';
import { evidenceFor } from './research/evidence';
import { skillFor, buildNewFamilyRequest, sendNewFamilyClaudeCode, askNewFamilyApi, verifyBuilt, newFamilyJob, approveNewFamily, keepPending, pendingNewFamilies, dropPending, type NewFamilyResult, type Verdict } from './check/newfamily';
import { resultFor, saveResult } from './research/results';
import { openSearchInBrowser } from './research/search';
import { familyBuilds } from './family/editor';
import { syncNow, startAutoSync, onSync, lastSync, conflicts, dismissConflict } from './sync/library';
import { nums } from './research/read';
const parseIn = (t: string) => nums(t)[0]?.v ?? NaN;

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
type UiAnimator = Animator & { onUi?: () => void; model?: LoadedModel; sliders?: Record<string, HTMLInputElement> };
let modelAnim: UiAnimator | null = null;
const asmCycle = { on: false, phase: 0, t: 0 };
let partCycle: ReturnType<typeof setInterval> | null = null;
const anim = { door: 0, doorTarget: 0, lever: 0, leverTarget: 0, push: 0, pushTarget: 0, partAct: {} as Record<string, number> };

function loadSpec(): OpeningSpec | null { try { return JSON.parse(localStorage.getItem('obm.spec') ?? 'null'); } catch { return null; } }
const saveSpec = () => localStorage.setItem('obm.spec', JSON.stringify(spec));

// ---------- tabs ----------
const TABS = ['Catalog', 'Library', 'Assembly', 'Validate', 'Changes', 'Manufacturers', 'Script', 'Help'] as const;
type Tab = typeof TABS[number];
let tab: Tab = 'Library';
function renderTabs() {
  const n = $('#tabs'); n.innerHTML = '';
  for (const t of TABS) n.append(h('button', { class: t === tab ? 'on' : '', onclick: () => { tab = t; renderTabs(); renderSide(); } }, t));
}
function renderSide() {
  const s = $('#side'); s.innerHTML = '';
  ({ Catalog: sideCatalog, Library: sideLibrary, Assembly: sideAssembly, Validate: sideValidate, Changes: sideChanges, Manufacturers: sideMfr, Script: sideScript, Help: sideHelp } as Record<Tab, (e: HTMLElement) => void>)[tab](s);
}
onRegistryChange(() => { if (tab === 'Library') renderSide(); });

// ---------- Library (single part viewer) ----------
const CAT_ORDER = ['door', 'frame', 'hinge', 'lock', 'trim', 'strike', 'closer', 'exit', 'protection', 'threshold', 'stop', 'custom'];
function sideLibrary(s: HTMLElement) {
  s.append(h('h2', {}, 'Blender models'), h('div', { class: 'muted' }, 'Built in Blender to manufacturer data (your hinge, lever and closer skills). Every piece is separate: use Explode and the motion sliders. Exit devices and the DC8000 closer come from your exit device and surface closer skills.'));
  const ml = h('div', { class: 'list' });
  const edited: Record<string, { job: ModelJob; kind?: string }> = Object.fromEntries([...familyBuilds().map((b) => [b.name, { job: b.job, kind: 'family' }]), ...allEdits().map((e) => [e.name, e])]);
  const names = [...new Set([...Object.keys(PREBUILT), ...Object.keys(generated), ...Object.keys(edited)])];
  const rejected: [string, Inspection][] = [];
  for (const n of names) {
    const man = PREBUILT[n]?.manifest ?? generated[n]?.manifest;
    const e = edited[n];
    const ins = man ? inspectLoaded({ name: n, manifest: man, origin: PREBUILT[n] ? 'prebuilt' : 'generated' }) : null;
    if (ins?.status === 'Rejected') { rejected.push([n, ins]); continue; }   // check 11: quarantined, listed below
    ml.append(h('div', { class: 'item' + (currentModel?.name === n && mode === 'model' ? ' on' : ''), onclick: async () => {
      try { showModel(generated[n] ?? await loadModel(n, e?.job)); } catch (er) { say(String(er), 6000); } renderSide();
    } }, h('div', {}, (man?.part_number || e?.job.part_number || n) + (e ? (e.kind === 'alternate' ? ' (alternate)' : e.kind === 'family' ? ' (family editor)' : ' (edited)') : ''), ins ? h('span', { class: 'badge ' + (ins.status === 'Verified' ? 'PASS' : 'WARN'), style: 'margin-left:6px', title: ins.reasons.join('; ') }, ins.status) : ''), h('div', { class: 'muted' }, n)));
  }
  s.append(ml);
  if (rejected.length) {
    s.append(h('h3', { class: 'FAIL' }, `Rejected (${rejected.length})`), h('div', { class: 'muted' }, 'Failed the Inspector. Hidden from the Catalog and Assembly until rebuilt or removed (your decision).'));
    for (const [n, i] of rejected) s.append(h('div', { class: 'item' }, h('div', {}, n), h('div', { class: 'muted' }, i.reasons.join('; '))));
  }
  if (currentModel && mode === 'model') s.append(modelControls(currentModel));
  s.append(h('h2', { style: 'margin-top:18px' }, 'Placeholder parts'), h('div', { class: 'muted' }, 'Simple stand-ins used where no Blender model exists yet (door, frame, lock case). Not built to manufacturer spec.'));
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
  s.append(h('h2', {}, 'Opening assembly'), h('div', { class: 'muted' }, 'Door, frame and hardware placed by the installation rules below. Change anything and press Build. Hardware is shown only from Blender models; anything without one yet is a translucent, labelled PLACEHOLDER.'));
  if (asm?.placeholders.length) s.append(h('div', { class: 'WARN' }, `Placeholders (no Blender model yet): ${asm.placeholders.join(', ')}`));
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
  const exitOpts = ['None', '8804 Night latch', '8810 Exit only', '8813 Key retracts', '8815 Passage', 'PE8804 Night latch (P704 WE L trim)'];
  s.append(sel('Exit device (Sargent 80)', exitOpts, () => (spec.exit ? String(spec.exit.params.function) : 'None'), (v) => { spec.exit = v === 'None' ? null : { id: 'SAR_80_8800_RimExit', params: { function: v } }; if (spec.exit) { spec.lock = null; renderSide(); } }));
  s.append(sel('Closer (Blender model)', ['None', ...ASSEMBLY_CLOSERS.map((c) => `Sargent ${c}`)], () => (spec.closer ? `Sargent ${spec.closerModel ?? '351 CPS'}` : 'None'), (v) => { spec.closer = v !== 'None'; if (spec.closer) spec.closerModel = v.replace('Sargent ', ''); }));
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
    h('button', { onclick: () => pressLever() }, 'Operate lever / bar (L)'),
    h('button', { onclick: () => animToggle() }, 'Animate cycle (N)')));
  s.append(h('h3', {}, 'Building'));
  s.append(h('div', { class: 'muted' }, 'Load a building model (.glb / .gltf), then click Place and click a spot on the building floor. The opening is exported in meters, Y up.'));
  s.append(h('div', { class: 'btns' },
    h('button', { onclick: loadBuilding }, 'Load building'),
    h('button', { onclick: placeMode }, 'Place opening'),
    h('button', { onclick: () => asm && exportGLB(asm.root, spec.name.replace(/\W+/g, '_')) }, 'Export opening .glb'),
    h('button', { onclick: () => download(`${spec.name.replace(/\W+/g, '_')}.opening.json`, JSON.stringify(spec, null, 2), 'application/json') }, 'Save opening'),
    h('button', { onclick: async () => { const f = await pickFile('.json'); if (f) { spec = JSON.parse(await f.text()); renderSide(); rebuild(); } } }, 'Open opening')));
  s.append(h('h3', {}, 'Opening Builder'));
  s.append(h('div', { class: 'muted' }, 'Pick the project or Comsense schedule (.json). Every hardware line that one of these models really is gets mapped; the file it saves (.hwpack) opens in the Opening Builder Hardware tab with File > Open asset pack.'));
  s.append(h('div', { class: 'btns' }, h('button', { onclick: exportObPack }, 'Export for Opening Builder')));
  s.append(h('h3', {}, 'Installation rules used'));
  const t = h('table'); for (const [k, r] of Object.entries(RULES)) t.append(h('tr', {}, h('td', {}, k), h('td', {}, fmtIn(r.v)), h('td', { class: 'muted' }, r.src)));
  s.append(t);
  if (asm?.notes.length) s.append(h('h3', {}, 'Notes'), ...asm.notes.map((n) => h('div', { class: 'WARN' }, n)));
}

function rebuild(show = true) {
  saveSpec(); animStop();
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
  if (k === 'n') animToggle();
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

// ---------- Animate (toolbar): plays the current view's hardware in a loop ----------
// Model: the main action cycles (operate, hold, return). Assembly: lever/bar, door opens, holds, closes
// and latches, like the Opening Builder's Open doors toggle. Placeholder part: its first action repeats.
function animOn() { return mode === 'model' ? !!modelAnim?.loop : mode === 'assembly' ? asmCycle.on : !!partCycle; }
function syncAnimBar() { const b = document.querySelector('#btnAnim'); if (b) { const on = animOn(); b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Stop' : 'Animate'; } }
function animStop() {
  if (modelAnim?.loop) modelAnim.stop();
  if (asmCycle.on) { asmCycle.on = false; anim.doorTarget = 0; anim.leverTarget = anim.pushTarget = 0; }
  if (partCycle) { clearInterval(partCycle); partCycle = null; }
  syncAnimBar();
}
function animToggle() {
  if (animOn()) { animStop(); if (mode === 'model' && tab === 'Library') renderSide(); return; }
  if (mode === 'model' && currentModel) {
    const A = modelAnimator(currentModel);
    if (!A.actions.length) { say('This model has no moving parts.'); return; }
    A.sync(modelState.motion); A.setLoop(true);
  } else if (mode === 'assembly' && asm) { Object.assign(asmCycle, { on: true, phase: 0, t: 0 }); }
  else if (currentPart?.built.actions?.length) { pressLever(); partCycle = setInterval(pressLever, 2600); }
  else { say('Nothing to animate here.'); return; }
  syncAnimBar();
}
let lastT = performance.now();
function animFrame(now: number) {
  const dt = Math.min(0.1, (now - lastT) / 1000); lastT = now;
  if (mode === 'model' && modelAnim && modelAnim.model === currentModel && modelAnim.busy) {
    if (modelAnim.step(dt) && modelAnim.sliders) for (const [k, v] of Object.entries(modelState.motion)) { const el = modelAnim.sliders[k]; if (el && el.isConnected) el.value = String(v); }
  }
  if (mode === 'assembly' && asm && asmCycle.on) {
    asmCycle.t += dt;
    const P = asmCycle;
    if (P.phase === 0) { anim.leverTarget = anim.pushTarget = 1; if (P.t > 0.45) { anim.doorTarget = 90; P.phase = 1; P.t = 0; } }
    else if (P.phase === 1) { if (P.t > 0.3) anim.leverTarget = anim.pushTarget = 0; if (anim.door >= 89.9 && P.t > 1.2) { anim.doorTarget = 0; P.phase = 2; P.t = 0; } }
    else if (P.phase === 2) { if (anim.door <= 0.01 && P.t > 1.0) { P.phase = 0; P.t = 0; } }
  }
  requestAnimationFrame(animFrame);
}
requestAnimationFrame(animFrame);
$('#btnAnim').onclick = animToggle;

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
/** Part families, view only (rollback 12/14): each family is built by its skill script; nothing is edited here.
 *  A new product is built with Claude and the matching skill (Catalog > Generate), a fix through Check this part. */
const SKILL_OF: Record<string, string> = { hinge_5k: 'hinge-creator', lever_trim: 'lever-creator', closer_351: 'build-closer-model', closer_281: 'build-closer-model',
  closer_dc8000: 'surface-closer-creator', exit_80: 'exit-device-creator', lock_8200: 'mortise-lockbody-creator', lock_ml2000: 'mortise-lockbody-creator',
  lock_10x: 'cylindrical-lockbody-creator', plate: '(catalog sizes)', threshold: '(catalog sizes)' };
let viewFam = '';
function familyViewer(s: HTMLElement) {
  s.append(h('h2', {}, 'Part families (view only)'), h('div', { class: 'muted' }, 'Every product is built by its skill script from the manufacturer documents and parts manual. Nothing is edited here: a new product is built with Claude and the matching skill (Catalog > Generate 3D model), a correction goes through Check this part, and your own dimension changes are saved as an alternate or a new version from the model\'s Dimensions table.'));
  const fams = versionedFamilies();
  const pick = h('select', { onchange: (e: Event) => { viewFam = (e.target as HTMLSelectElement).value; renderSide(); } }, h('option', { value: '' }, 'Pick a family'), ...fams.map((f) => h('option', { selected: f === viewFam, value: f }, f))) as HTMLSelectElement;
  s.append(h('div', { class: 'btns' }, pick));
  if (!viewFam) return;
  const hv = history(viewFam), cur = hv.at(-1)!;
  const script = [...hv].reverse().find((v) => v.script);
  s.append(h('div', {}, h('strong', {}, 'Built by: '), script ? `approved script version ${script.version} (${script.note})` : `skill script blender/families/${viewFam}.py`),
    h('div', { class: 'muted' }, `Skill: ${SKILL_OF[viewFam] ?? (cur.skill ? cur.skill.name : 'written by Claude for this family')}`));
  if (cur.skill) s.append(h('h3', {}, 'New skill (for your review)'), h('pre', { style: 'white-space:pre-wrap;font-size:11px;max-height:300px;overflow:auto' }, cur.skill.text));
  if (script?.script) s.append(h('h3', {}, 'Script'), h('pre', { style: 'white-space:pre-wrap;font-size:11px;max-height:400px;overflow:auto' }, script.script));
  const d = BUNDLED[viewFam];
  if (d) s.append(h('h3', {}, 'Dimensions the script was written from'), h('div', { class: 'muted' }, `Source: ${d.source ?? '—'}`),
    h('pre', { style: 'white-space:pre-wrap;font-size:11px;max-height:300px;overflow:auto' }, Object.entries(d.params).filter(([, p]) => p.unit === 'in').map(([k, p]) => `${p.label} (${k}): ${JSON.stringify(p.default)}`).join('\n') || '—'));
}
function sideScript(s: HTMLElement) {
  familyViewer(s);
  s.append(h('h2', { style: 'margin-top:22px' }, 'Quick parts (JavaScript, viewer only)'), h('div', { class: 'muted' }, 'Simple stand-in parts drawn in the viewer, not in Blender and not to manufacturer data. Use a part family above for real products.'));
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
  <h3>Generate 3D model</h3><div>Pick a part number in Catalog and press Generate 3D model. The program (1) looks in your Master Document Index, your saved PDFs and its known template links, (2) searches the manufacturer's site on the web if the template is missing, (3) downloads and reads the documents on this computer, no AI, (4) shows every dimension with the document and page it came from, (5) builds the model in Blender, (6) runs the validators. <b>Verified</b> is decided only by the Inspector: the parts check (parts manual, or catalog/template for products with none) passes, every required dimension came from a document, no estimate is waiting to be read, and all checks pass. <b>Rejected</b> models are hidden and listed for your decision. <b>Modeled</b> = built, but some values are estimates (shown in orange; type the value from the template to replace one). If nothing is found, use Add a document or Search in browser.</div>
  <h3>Units</h3><div>All inputs are inches. Models export in meters, Y up (glTF standard).</div>
  <h3>Status words</h3><div><span class="PASS">PASS</span> measured and matches a verified number · <span class="WARN">WARN</span> matches, but the source number still needs checking against the manufacturer document · <span class="FAIL">FAIL</span> does not match or breaks a rule · <span class="INFO">INFO</span> field item.</div>
  <h3>Version</h3><div>Opening Builder 3D 0.39.0</div>`;
}

// ---------- toolbar ----------
const tog = (id: string, f: () => boolean) => { const b = $(`#${id}`); b.onclick = () => { b.classList.toggle('on', f()); }; };
tog('btnIso', () => { viewer.setIso(!viewer.iso); return viewer.iso; });
tog('btnXray', () => { setXray(!viewer.xray); return viewer.xray; });
/** One x-ray state for the toolbar button, the X key and the Animate panel's button. */
function setXray(on: boolean) { viewer.setXray(on); }
viewer.onXray = (on) => {
  $('#btnXray').classList.toggle('on', on);
  document.querySelectorAll<HTMLButtonElement>('button.xray').forEach((b) => { b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); });
}
function xrayButton() {
  return h('button', { class: `xray${viewer.xray ? ' on' : ''}`, 'aria-pressed': String(viewer.xray), title: 'See inside: covers, cases and hinge leaves turn see-through (X)', onclick: () => setXray(!viewer.xray) }, 'X-ray');
}
const hasXray = (o: THREE.Object3D) => { let f = false; o.traverse((c) => { if (c.userData.xray) f = true; }); return f; };
tog('btnMeasure', () => { viewer.measuring = !viewer.measuring; say(viewer.measuring ? 'Measure: click two points' : '', viewer.measuring ? 0 : 1); return viewer.measuring; });
$('#btnFrame').onclick = () => viewer.frame(viewer.selected ?? viewer.content);
$('#btnShot').onclick = () => { const a = document.createElement('a'); a.href = viewer.screenshot(); a.download = 'opening-builder.png'; a.click(); };

// ---------- Blender models ----------
function showModel(m: LoadedModel) {
  mode = 'model'; currentModel = m; asm = null; currentPart = null;
  modelState.explode = 0; modelState.motion = {}; modelAnim = null; animStop();
  viewer.persp.position.copy(viewer.controls.target).add(new THREE.Vector3(1, 0.7, 1.3));
  const holder = new THREE.Group(); holder.add(m.scene);
  m.scene.position.set(0, 0, 0);
  addShowcase(m.scene, m.manifest);          // closers: a generic door and frame to show the arm working
  const bb = new THREE.Box3().setFromObject(m.scene); m.scene.position.y = -bb.min.y + inch(0.02);
  viewer.setContent(holder, true);
  showInfo(null);
}
/** Put every working part where modelState says (explode is reset: moving parts pose from their base). */
function poseModel(m: LoadedModel) {
  modelState.explode = 0;
  poseAll(m.scene, m.manifest, modelState.motion, CLOSER);
}
function modelAnimator(m: LoadedModel): UiAnimator {
  if (modelAnim?.model === m) return modelAnim;
  const A: UiAnimator = new Animator(actionsFor(m.manifest), (vals) => { Object.assign(modelState.motion, vals); poseModel(m); }, () => { A.onUi?.(); syncAnimBar(); });
  A.model = m; modelAnim = A; return A;
}
function syncAnimator(A: Animator) { A.sync(modelState.motion); }
function stopLoop(A: Animator) { if (A.loop) { A.loop = false; (A as UiAnimator).onUi?.(); syncAnimBar(); } }
function modelControls(m: LoadedModel) {
  const d = h('div');
  d.append(h('h3', {}, 'Dissect'));
  const ex = h('input', { type: 'range', min: 0, max: 1.5, step: 0.01, value: modelState.explode, oninput: (e: Event) => { modelState.explode = Number((e.target as HTMLInputElement).value); explode(m.scene, modelState.explode); } });
  d.append(h('label', { class: 'row' }, 'Exploded view', ex));
  const mot = m.manifest.motions ?? {};
  const A = modelAnimator(m);
  const sliders: Record<string, HTMLInputElement> = {}; A.sliders = sliders;
  if (A.actions.length) {
    d.append(h('h3', {}, 'Animate'));
    const btns = h('div', { class: 'btns' });
    const draw = () => {
      btns.innerHTML = '';
      for (const a of A.actions) {
        const on = A.isOn(a.id);
        btns.append(h('button', { class: a.id === 'main' ? 'primary' : '', 'aria-pressed': String(on), onclick: () => { stopLoop(A); syncAnimator(A); A.toggle(a.id); } }, on ? a.close : a.open));
      }
      btns.append(h('button', { class: A.loop ? 'on' : '', 'aria-pressed': String(A.loop), onclick: () => { syncAnimator(A); A.loop ? A.stop() : A.setLoop(true); syncAnimBar(); } }, A.loop ? 'Stop' : 'Play cycle'));
    };
    A.onUi = draw;
    draw();
    const hasX = hasXray(m.scene);
    if (hasX) btns.append(xrayButton());
    d.append(btns, h('div', { class: 'muted' }, 'Moves the working parts the way the hardware operates. Play cycle repeats it; the toolbar Animate button does the same.' + (hasX ? ' X-ray (X) makes the covers, cases and leaves see-through so the parts inside can be watched while it moves.' : '')));
  } else d.append(h('h3', {}, 'Animate'), h('div', { class: 'muted' }, 'No moving parts in this model.'));
  if (Object.keys(mot).length || m.manifest.linkage) d.append(h('h3', {}, 'Working parts'));
  for (const [k, v] of Object.entries(mot)) {
    const tr = v.type === 'translate' || (!v.range_deg && !!v.range_in); const rng = (tr ? v.range_in : v.range_deg) ?? [0, 90];
    const label = m.manifest.mech?.inputs?.[k]?.label ?? (k === 'door' ? 'Door angle (°)' : k === 'swing' ? 'Door leaf swing (°)' : k === 'lever' ? 'Lever turn (°)' : k === 'push' ? 'Push bar (in)' : k === 'latch' ? 'Latch retract (in)' : k === 'turn' ? 'Thumbturn (°)' : k === 'key' ? 'Key turn (°)' : k === 'button' ? 'Push button (in)' : k + (tr ? ' (in)' : ' (°)'));
    const inp = h('input', { type: 'range', min: rng[0], max: rng[1], step: tr ? 0.01 : 1, value: modelState.motion[k] ?? 0, oninput: (e: Event) => {
      stopLoop(A); modelState.motion[k] = Number((e.target as HTMLInputElement).value); poseModel(m);
    } }) as HTMLInputElement;
    sliders[k] = inp;
    d.append(h('label', { class: 'row' }, label, inp));
  }
  if (m.manifest.linkage) {
    const inp = h('input', { type: 'range', min: 0, max: m.manifest.linkage.hold_open_deg, step: 0.5, value: modelState.motion[CLOSER] ?? 0, oninput: (e: Event) => { stopLoop(A); modelState.motion[CLOSER] = Number((e.target as HTMLInputElement).value); poseModel(m); } }) as HTMLInputElement;
    sliders[CLOSER] = inp;
    d.append(h('label', { class: 'row' }, 'Door angle (°)', inp));
    d.append(h('div', { class: 'muted' }, `Arms re-solved every step from the data-sheet linkage (hold-open ${m.manifest.linkage.hold_open_deg}°).`));
  }
  d.append(h('div', { class: 'btns' },
    h('button', { onclick: () => { lastResults = validateModel(m); tab = 'Validate'; renderTabs(); renderSide(); } }, 'Validate model'),
    h('button', { onclick: () => exportGLB(m.scene, m.name) }, 'Export .glb')));
  return d;
}
function modelInfo(p: HTMLElement, m: LoadedModel, sel: THREE.Object3D | null) {
  if (compareFix && compareFix.after === m.name) fixPanel(p, compareFix.fix);
  p.append(h('h2', {}, m.manifest.part_number || m.name), h('div', { class: 'muted' }, `${m.name} · ${m.origin === 'prebuilt' ? 'prebuilt' : 'generated by Blender on this computer'}`));
  if (sel) {
    let x: THREE.Object3D | null = sel; while (x && !x.userData.obm_component) x = x.parent;
    if (x) { const b = new THREE.Box3().setFromObject(x).getSize(new THREE.Vector3()); p.append(h('h3', {}, 'Selected'), h('div', {}, `Item ${x.userData.obm_item}: ${x.userData.obm_component}`), h('div', { class: 'muted' }, `${fmtIn(toInch(b.x))} × ${fmtIn(toInch(b.y))} × ${fmtIn(toInch(b.z))}`)); }
  }
  p.append(h('h3', {}, 'Parts list'));
  const t = h('table', {}, h('tr', {}, h('th', {}, 'Item'), h('th', {}, 'Component'), h('th', {}, 'Qty')));
  for (const r of components(m.scene)) t.append(h('tr', {}, h('td', {}, r.item), h('td', {}, r.component), h('td', {}, String(r.names.length))));
  p.append(t);
  inspectorPanel(p, m);
  dimensionsTable(p, m);
  const pc = m.manifest.parts_check;
  if (pc) {
    p.append(h('h3', {}, 'Parts manual check'));
    const pt = h('table', {}, h('tr', {}, h('th', {}, 'Item'), h('th', {}, 'Part no.'), h('th', {}, 'Description'), h('th', {}, 'Qty'), h('th', {}, 'Model')));
    for (const r of pc.manual) pt.append(h('tr', {}, h('td', {}, r.item), h('td', {}, r.part_number), h('td', {}, r.description), h('td', {}, String(r.qty)),
      h('td', { class: r.status === 'in model' ? 'PASS' : r.status.startsWith('MISSING') ? 'FAIL' : 'WARN' }, r.status)));
    p.append(pt);
    if (pc.not_in_manual.length) {
      p.append(h('div', { class: 'muted' }, 'Also in the model, outside this parts manual page:'));
      pc.not_in_manual.forEach((r) => p.append(h('div', { class: 'muted' }, `• ${r.item} ${r.description}${r.part_number ? ' ' + r.part_number : ''} (${r.source})`)));
    }
  }
  checkPanel(p, m, sel);
  p.append(h('h3', {}, 'Source'), h('div', {}, m.manifest.source ?? ''));
  if (m.manifest.built_from) p.append(h('div', { class: 'muted' }, 'Built from ' + m.manifest.built_from));
  if (m.manifest.estimates?.length) { p.append(h('h3', {}, 'Estimated, not from the manufacturer')); m.manifest.estimates.forEach((e) => p.append(h('div', { class: 'WARN' }, '• ' + e))); }
}

// ---------- Dimensions table and user edits ----------
const VAL_CLASS: Record<string, string> = { document: 'PASS', ordered: 'PASS', approved: 'PASS', person: 'INFO', metered: 'WARN', estimate: 'WARN', default: 'WARN' };
const VAL_FROM: Record<string, string> = { document: 'manufacturer document', ordered: 'ordered size', approved: 'approved change', person: 'edited by a person', estimate: 'estimate in the skill script', default: 'skill script value' };
function fmtVal(v: unknown): string {
  if (typeof v === 'boolean') return v ? 'yes' : 'no';
  if (typeof v === 'number') return String(+v.toFixed(5));
  if (Array.isArray(v)) return v.map((x) => (Array.isArray(x) ? x.map((n) => +Number(n).toFixed(5)).join(', ') : String(x))).join('; ');
  return String(v ?? '');
}
function parseVal(t: string, like: unknown): unknown {
  if (typeof like === 'boolean') return /^(y|yes|true|1)$/i.test(t.trim());
  if (Array.isArray(like)) return t.split(';').map((pr) => pr.split(',').map((n) => parseIn(n.trim()))).filter((pr) => pr.every(Number.isFinite));
  return parseIn(t);
}
function inspectorPanel(p: HTMLElement, m: LoadedModel) {
  const i = inspectLoaded(m);
  p.append(h('h3', {}, 'Inspector'), h('div', { class: i.status === 'Verified' ? 'PASS' : i.status === 'Rejected' ? 'FAIL' : 'WARN' },
    `${i.status}${i.basis !== 'none' ? ` (checked against the ${i.basis})` : ''}${i.reasons.length ? ': ' + i.reasons.join('; ') : ''}`));
  const t = h('table', {}, h('tr', {}, h('th', {}, 'Check'), h('th', {}, ''), h('th', {}, 'Note')));
  for (const f of i.findings) t.append(h('tr', {}, h('td', {}, `${f.check}. ${f.name}`), h('td', { class: f.status }, f.status), h('td', { style: 'font-size:11px' }, f.note)));
  p.append(t);
}
function dimensionsTable(p: HTMLElement, m: LoadedModel) {
  const vals = m.manifest.values;
  p.append(h('h3', {}, 'Dimensions'));
  if (!vals?.length) { p.append(h('div', { class: 'muted' }, `${m.manifest.built_from ?? 'This model'} has no dimensions table.`)); return; }
  const verified = isVerified(m);
  if (m.manifest.edit) p.append(h('div', { class: 'INFO' }, `${m.manifest.edit.kind === 'alternate' ? 'Alternate' : 'New version'} of ${m.manifest.edit.of}, edited ${m.manifest.edit.date.slice(0, 10)}: ` + m.manifest.edit.changes.map((c) => `${c.label} ${fmtVal(c.old)} → ${fmtVal(c.new)}`).join('; ')));
  const edits: Record<string, unknown> = {};
  const t = h('table', {}, h('tr', {}, h('th', {}, 'Value'), h('th', {}, 'Inches'), h('th', {}, 'From')));
  for (const v of vals) {
    const inp = h('input', { value: fmtVal(v.value), style: `width:${Array.isArray(v.value) ? '150px' : '70px'};box-sizing:border-box`, title: Array.isArray(v.value) ? 'pairs separated by ;' : '' }) as HTMLInputElement;
    inp.onchange = () => { const x = parseVal(inp.value, v.value); if (typeof x === 'number' && !Number.isFinite(x)) { inp.value = fmtVal(v.value); return; } edits[v.key] = x; inp.style.background = '#fff4c2'; btn.disabled = false; };
    t.append(h('tr', {}, h('td', {}, v.label + (v.required ? ' *' : '')), h('td', {}, inp),
      h('td', { class: VAL_CLASS[v.from] ?? 'muted', style: 'font-size:11px' }, (VAL_FROM[v.from] ?? v.from) + (v.where ? ': ' + v.where : ''))));
  }
  p.append(t);
  if (verified) p.append(h('div', { class: 'WARN' }, 'This model is Verified from manufacturer documents. It stays locked: an edit is flagged and saved as an alternate model (…-ALT1).'));
  else p.append(h('div', { class: 'muted' }, 'An edit is saved as a new version of this model; this version stays in its history.'));
  const out = h('div', {});
  const btn = h('button', { disabled: true, onclick: async () => {
    const r = editJob(m, edits);
    if (!r) { out.textContent = 'Nothing changed.'; return; }
    if (!isDesktop()) { out.className = 'FAIL'; out.textContent = 'Building an edited model needs the desktop app (it runs Blender on this computer).'; return; }
    btn.disabled = true; btn.textContent = 'Blender is building…';
    try {
      const nm = await buildFresh(r.job); generated[r.job.name] = nm; recordEdit(r.edit);
      lastResults = validateModel(nm); showModel(nm); renderSide();
      say(`${r.edit.kind === 'alternate' ? 'Alternate' : 'New version'} saved: ${r.job.name}`, 6000);
    } catch (e) { out.className = 'FAIL'; out.textContent = String(e); btn.disabled = false; btn.textContent = verified ? 'Build alternate model' : 'Build new version'; }
  } }, verified ? 'Build alternate model' : 'Build new version') as HTMLButtonElement;
  p.append(h('div', { class: 'btns' }, btn), out);
}

// ---------- Check this part ----------
let compareFix: { fix: Fix; after: string } | null = null;
const FIND_CLASS: Record<string, string> = { FAIL: 'FAIL', WARN: 'WARN', INFO: 'muted' };
function partOf(sel: THREE.Object3D | null): string | undefined {
  let x: THREE.Object3D | null = sel; while (x && !x.userData.obm_component) x = x.parent;
  return x?.name || undefined;
}
function checkPanel(p: HTMLElement, m: LoadedModel, sel: THREE.Object3D | null) {
  const part = partOf(sel);
  p.append(h('h3', {}, 'Check this part'));
  p.append(h('div', { class: 'muted' }, part ? `Selected: ${part}. Click empty space to check the whole model.` : 'Whole model. Click a part first to check only that part.'));
  const note = h('textarea', { rows: 3, placeholder: "What doesn't look right? e.g. pad link is too long, cover sits too low", style: 'width:100%;box-sizing:border-box' }) as HTMLTextAreaElement;
  const out = h('div', {});
  const go = h('button', { class: 'primary', onclick: async () => {
    if (!note.value.trim()) return say('Say what does not look right first');
    out.innerHTML = '';
    const findings = offlineCheck(m, note.value.trim(), part, validateModel(m));
    out.append(h('div', { style: 'font-weight:600;margin-top:6px' }, '1. Offline check'));
    findings.forEach((f: Finding) => out.append(h('div', { class: FIND_CLASS[f.level], style: 'font-size:12px' }, '• ' + f.text)));
    const route = await pickRoute(!!apiKey());
    const req = buildRequest(m, note.value.trim(), part, findings);
    const shot = viewer.screenshot().replace(/^data:image\/png;base64,/, '');
    out.append(h('div', { style: 'font-weight:600;margin-top:8px' }, '2. Check against the manufacturer documents'));
    if (route.name === 'none') { out.append(h('div', { class: 'WARN' }, route.detail + ' Add a Claude API key in Changes > Claude settings, or install Claude Code.')); return; }
    const status = h('div', { class: 'muted' }, `Will use ${route.name === 'claude_code' ? 'Claude Code on this computer' : route.name === 'api' ? route.detail : 'a Claude chat, through the shared folder: ' + route.detail}.`);
    const send = h('button', { onclick: async () => {
      send.disabled = true; send.textContent = 'Claude is checking… (can take several minutes)';
      try {
        if (route.name === 'folder') {
          const dir = await sendFolder(req, shot); setWaiting([...waitingChecks(), req]);
          status.className = 'INFO'; status.textContent = `Saved to ${dir}. Ask a Claude chat to read request.json there and write result.json, then press Look for results in the Changes tab.`;
          send.textContent = 'Sent'; return;
        }
        const res = route.name === 'claude_code' ? await sendClaudeCode(req, shot) : await askClaudeApi(req, shot);
        const fix = storeFix(req, res);
        status.className = res.verdict === 'fixed' ? 'PASS' : 'INFO';
        status.textContent = res.verdict === 'fixed' ? `Claude found a fix: ${res.summary}` : res.verdict === 'already_correct' ? `Claude says the model is right: ${res.summary}` : `Claude needs documents: ${res.summary}`;
        send.textContent = 'Done';
        if (res.verdict === 'fixed') await previewFix(fix);
      } catch (e) { status.className = 'FAIL'; status.textContent = String(e); send.disabled = false; send.textContent = 'Try again'; }
    } }, 'Send to Claude') as HTMLButtonElement;
    out.append(status, h('div', { class: 'btns' }, send));
  } }, 'Check');
  p.append(note, h('div', { class: 'btns' }, go), out);
}
/** Build the fixed model and show it beside the current one. */
async function previewFix(fix: Fix) {
  say('Blender is building the fixed model…', 0);
  const before = generated[fix.request.model] ?? await loadModel(fix.request.model, fix.request.job);
  const after = await buildFresh(fixedJob(fix, fix.request.model + '-CHECK'));
  generated[after.name] = after;
  compareFix = { fix, after: after.name };
  mode = 'model'; currentModel = after; asm = null; currentPart = null;
  const holder = new THREE.Group();
  const bA = new THREE.Box3().setFromObject(before.scene), w = bA.getSize(new THREE.Vector3()).x;
  before.scene.position.set(-w * 0.75, -bA.min.y + inch(0.02), 0);
  const bB = new THREE.Box3().setFromObject(after.scene);
  after.scene.position.set(w * 0.75, -bB.min.y + inch(0.02), 0);
  holder.add(before.scene, after.scene);
  viewer.setContent(holder, true);
  lastResults = validateModel(after);
  say('Left: as it is now. Right: Claude\'s fix. Approve or reject in the panel.', 8000);
  tab = 'Library'; renderTabs(); renderSide(); showInfo(null);
}
function fixPanel(p: HTMLElement, fix: Fix) {
  const r = fix.result;
  p.append(h('h2', {}, 'Fix from Check this part'), h('div', { class: 'muted' }, `Left: as it is now. Right: fixed by ${r.via}. Note: "${fix.request.note}"`), h('div', {}, r.summary));
  const t = h('table', {}, h('tr', {}, h('th', {}, 'Value'), h('th', {}, 'Was'), h('th', {}, 'Now'), h('th', {}, 'Document')));
  r.changes.forEach((c) => t.append(h('tr', {}, h('td', {}, c.label), h('td', {}, c.old), h('td', {}, c.new), h('td', { style: 'font-size:11px' }, c.where))));
  p.append(t);
  if (r.sources.length) p.append(h('div', { class: 'muted', style: 'font-size:11px' }, 'Sources: ' + r.sources.join('; ')));
  const checks = lastResults.filter((x) => x.status === 'FAIL').length;
  p.append(h('div', { class: checks ? 'FAIL' : 'PASS' }, checks ? `${checks} checks fail on the fixed model` : 'All checks pass on the fixed model'));
  p.append(h('div', { class: 'muted' }, fix.request.verified ? 'The original is Verified, so approving saves the fix as an alternate model.' : `Approving makes a new version of ${fix.request.family}; older versions stay in the Changes tab.`));
  if (fix.status === 'pending') p.append(h('div', { class: 'btns' },
    h('button', { class: 'primary', onclick: async () => {
      const r2 = approveFix(fix); clearModelCache(); compareFix = null;
      if (r2.kind === 'alternate' && r2.job) { const nm = await buildFresh(r2.job); generated[nm.name] = nm; showModel(nm); say(`Saved as alternate ${nm.name}`, 6000); }
      else { say(`${fix.request.family} is now version ${r2.version}`, 6000); const j = { ...fix.request.job }; delete j.definition; delete j.family_script; const nm = await buildFresh(j); generated[nm.name] = nm; showModel(nm); }
      renderSide();
    } }, 'Approve fix'),
    h('button', { onclick: () => { rejectFix(fix); compareFix = null; say('Fix rejected; nothing changed', 4000); showInfo(null); renderSide(); } }, 'Reject')));
}

// ---------- Changes: proposals from documents, approval, versions, rollback ----------
const changePick = new Set<string>();
function sideSync(s: HTMLElement) {
  s.append(h('h2', {}, 'Shared library'), h('div', { class: 'muted' }, 'Approved script versions, new families, fixes, edits, Generate results and built models are shared through the Opening Builder Models/_library folder: iCloud Drive (Claude) once the library is there, else Dropbox (Claude Master). Each computer writes only its own file there; nothing from another computer overwrites anything. Sync runs when the program starts and a few seconds after each change.'));
  const st = lastSync();
  s.append(h('div', { class: st && !st.ok ? 'FAIL' : 'muted', style: 'margin:6px 0;font-size:12px' },
    !isDesktop() ? 'Sync works in the desktop app (it uses the iCloud Drive or Dropbox folder on this computer).' : st ? `${st.date.slice(0, 16).replace('T', ' ')} · ${st.text}${st.computers?.length ? ' Computers: ' + st.computers.join(', ') + '.' : ''}${st.library ? ' Folder: ' + st.library : ''}` : 'Not synced yet.'));
  if (isDesktop()) s.append(h('div', { class: 'btns' }, h('button', { onclick: async () => { say('Syncing…'); const r = await syncNow(); say(r.text, 6000); renderSide(); } }, 'Sync now')));
  const cs = conflicts();
  if (cs.length) {
    s.append(h('h3', {}, `Conflicts (${cs.length})`));
    for (const c of cs) s.append(h('div', { class: 'item' }, h('div', { class: 'WARN' }, c.text), h('div', { class: 'btns' }, h('button', { onclick: () => { dismissConflict(c); renderSide(); } }, 'Understood'))));
  }
}

function sideChanges(s: HTMLElement) {
  sideSync(s);
  s.append(h('h2', { style: 'margin-top:18px' }, 'Approved script versions'));
  const fams = versionedFamilies().filter((f) => history(f).some((v) => v.script));
  if (!fams.length) s.append(h('div', { class: 'muted' }, 'None yet: every family is built by the skill script bundled with the program.'));
  for (const fam of fams) {
    const hv = history(fam).filter((v) => v.script || v.id === 'bundled');
    const cur = hv.at(-1)!;
    s.append(h('h3', {}, `${fam} · version ${cur.version}`));
    const l = h('div', { class: 'list' });
    for (const v of [...hv].reverse()) {
      const box = h('div', { class: 'item' + (v === cur ? ' on' : '') }, h('div', {}, `Version ${v.version}${v === cur ? ' (in use)' : ''}${v.date ? ' · ' + v.date.slice(0, 10) : ''}`), h('div', { class: 'muted' }, v.note));
      if (v !== cur) box.append(h('div', { class: 'btns' }, h('button', { onclick: (e: Event) => { e.stopPropagation(); const r = rollback(fam, v.version); clearModelCache(); say(`${fam} is now version ${r.version}, the same as version ${v.version}`, 6000); renderSide(); } }, `Restore version ${v.version}`)));
      l.append(box);
    }
    s.append(l);
  }
  s.append(h('h2', { style: 'margin-top:18px' }, 'Fixes from Check this part'));
  const fixes = allFixes().filter((f) => f.status === 'pending' && f.result.verdict === 'fixed');
  if (!fixes.length) s.append(h('div', { class: 'muted' }, 'No fixes waiting.'));
  for (const f of fixes) s.append(h('div', { class: 'item' }, h('div', {}, `${f.request.model}${f.request.part ? ' · ' + f.request.part : ''}`), h('div', { class: 'muted' }, f.result.summary),
    h('div', { class: 'btns' }, h('button', { onclick: () => previewFix(f).catch((e) => say(String(e), 8000)) }, 'Show before and after'), h('button', { onclick: () => { rejectFix(f); renderSide(); } }, 'Reject'))));
  const waiting = waitingChecks();
  if (waiting.length) {
    s.append(h('div', { class: 'muted', style: 'margin-top:6px' }, `${waiting.length} check${waiting.length === 1 ? '' : 's'} waiting for a Claude chat in the shared folder.`),
      h('div', { class: 'btns' }, h('button', { onclick: async () => {
        let got = 0; const still = [];
        for (const r of waiting) { const res = await readFolderResult(r).catch(() => null); if (res) { storeFix(r, res); got++; } else still.push(r); }
        setWaiting(still); say(got ? `${got} result${got === 1 ? '' : 's'} picked up` : 'No results yet', 5000); renderSide();
      } }, 'Look for results')));
  }
  s.append(h('h3', {}, 'Claude settings'), h('div', { class: 'muted' }, 'Check this part uses Claude Code on this computer when it is installed, otherwise the Claude API with your key (kept only on this computer; model claude-opus-5-5, with automatic fallback to another model if a request is declined), otherwise the shared library folder for a Claude chat.'));
  const key = h('input', { type: 'password', placeholder: apiKey() ? 'API key saved (type to replace)' : 'Claude API key (sk-ant-…)', style: 'width:100%;box-sizing:border-box' }) as HTMLInputElement;
  s.append(key, h('div', { class: 'btns' }, h('button', { onclick: () => { setApiKey(key.value); say(key.value ? 'Key saved on this computer' : 'Key removed'); renderSide(); } }, key.value || !apiKey() ? 'Save key' : 'Remove key')));
  const rt = h('div', { class: 'muted' }, '…'); s.append(rt);
  pickRoute(!!apiKey()).then((r) => { rt.textContent = `Now: ${r.name === 'claude_code' ? 'Claude Code at ' + r.detail : r.name === 'api' ? r.detail : r.name === 'folder' ? 'shared folder ' + r.detail : r.detail}`; });
}

// ---------- Catalog (part numbers) ----------
function badgeFor(it: CatalogItem, j: ModelJob | string) {
  const r = resultFor(it.manufacturer, it.pn);
  if (r) return h('span', { class: 'badge ' + (r.status === 'Verified' ? 'PASS' : r.status === 'Rejected' ? 'FAIL' : 'WARN') }, r.status === 'Rejected' ? 'Rejected' : '3D');
  if (typeof j !== 'string') return h('span', { class: 'badge ' + (j.family === 'set' && (j.components as { missing?: string }[]).some((c) => c.missing) ? 'WARN' : 'PASS') }, '3D');
  if (recipeFor(it)) return h('span', { class: 'badge INFO' }, 'can build');
  return null;
}
let catQuery = '', catMfr = '', catCat = '', catSel: CatalogItem | null = null, catPage = 0;
function sideCatalog(s: HTMLElement) {
  const all = seedItems().length + importedItems().length;
  s.append(h('h2', {}, 'Part numbers'), h('div', { class: 'muted' }, `${all.toLocaleString()} part numbers that build a complete model (from the skill scripts), plus anything imported. Type any other number to decode it: it shows what it is and that it is not modeled yet, and Generate 3D model can build it with Claude and the matching skill.`));
  const mfrs = [...new Set([...seedItems().map((x) => x.manufacturer), ...importedItems().map((i) => i.manufacturer)])].sort();
  const cats = [...new Set([...seedItems().map((x) => x.category), ...importedItems().map((i) => i.category)])].sort();
  const q = h('input', { placeholder: 'Search, e.g. 8205 LNL 26D', value: catQuery, style: 'width:100%;margin:6px 0' }) as HTMLInputElement;
  const mf = h('select', {}, h('option', { value: '' }, 'All manufacturers'), ...mfrs.map((m) => h('option', { selected: m === catMfr }, m))) as HTMLSelectElement;
  const ct = h('select', {}, h('option', { value: '' }, 'All categories'), ...cats.map((m) => h('option', { selected: m === catCat }, m))) as HTMLSelectElement;
  const list = h('div', { class: 'list' });
  const draw = () => {
    catQuery = q.value; catMfr = mf.value; catCat = ct.value;
    const res = search(catQuery, catMfr, catCat);
    list.innerHTML = '';
    const per = 60, pages = Math.max(1, Math.ceil(res.length / per)); catPage = Math.min(catPage, pages - 1);
    list.append(h('div', { class: 'muted' }, `${res.length.toLocaleString()} found. Green 3D = model ready or Verified. Orange 3D = built with estimates. "can build" = Generate finds the documents and builds it. No tag = documents only for now.`));
    for (const it of res.slice(catPage * per, catPage * per + per)) {
      const j = modelFor(it);
      list.append(h('div', { class: 'item' + (catSel?.pn === it.pn && catSel.manufacturer === it.manufacturer ? ' on' : ''), onclick: () => { catSel = it; renderSide(); } },
        h('div', {}, h('strong', {}, it.pn), ' ', h('span', { class: 'badge' }, it.manufacturer), badgeFor(it, j), it.imported ? h('span', { class: 'badge' }, 'imported') : null),
        h('div', { class: 'muted' }, it.description)));
    }
    if (pages > 1) list.append(h('div', { class: 'btns' }, h('button', { onclick: () => { catPage = Math.max(0, catPage - 1); draw(); } }, '◀'), `page ${catPage + 1} of ${pages}`, h('button', { onclick: () => { catPage = Math.min(pages - 1, catPage + 1); draw(); } }, '▶')));
  };
  q.oninput = () => { catPage = 0; draw(); }; mf.onchange = () => { catPage = 0; draw(); }; ct.onchange = () => { catPage = 0; draw(); };
  // Reset: clears the search text, both filters, the page and the picked part number
  const reset = h('button', { title: 'Clear the search, filters and selection', onclick: () => { catQuery = ''; catMfr = ''; catCat = ''; catSel = null; catPage = 0; renderSide(); } }, 'Reset');
  s.append(q, h('div', { class: 'btns' }, mf, ct, reset));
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
  documentSettings(s);
  s.append(h('h3', {}, 'Blender'));
  const bp = h('input', { value: blenderPath(), placeholder: 'Auto-detect', style: 'width:100%' }) as HTMLInputElement;
  const bs = h('div', { class: 'muted' }, isDesktop() ? '' : 'The browser version cannot run Blender; use the desktop app to generate new models.');
  s.append(h('div', { class: 'muted' }, 'Path to Blender (free, blender.org). Leave empty to find it automatically.'), bp, h('div', { class: 'btns' },
    h('button', { onclick: () => { setBlenderPath(bp.value.trim()); say('Saved'); } }, 'Save'),
    h('button', { onclick: async () => { try { bs.textContent = 'Found: ' + await findBlender(); } catch (e) { bs.textContent = String(e); } } }, 'Find Blender')), bs);
}
function catalogDetail(it: CatalogItem) {
  const j = modelFor(it);
  const done = resultFor(it.manufacturer, it.pn);
  const d = h('div', { style: 'border:1px solid var(--line);border-radius:6px;padding:8px;margin:6px 0;background:#fafbfc' });
  d.append(h('div', {}, h('strong', {}, it.pn), ' · ', it.manufacturer, ' ', it.series), h('div', { class: 'muted' }, it.description));
  d.append(h('div', { class: it.verified ? 'PASS' : 'WARN' }, it.verified ? 'Options verified against catalog' : `Source: ${it.source} (not yet verified)`));
  const showJob = async (job: ModelJob, b: HTMLButtonElement) => {
    b.disabled = true; b.textContent = 'Loading…';
    try { const m = await loadModel(job.name, job); if (m.origin === 'generated') generated[job.name] = m; showModel(m); tab = 'Library'; renderTabs(); renderSide(); }
    catch (er) { say(String(er), 8000); b.disabled = false; b.textContent = 'Show 3D model'; }
  };
  if (typeof j !== 'string' && !done) {
    const exists = PREBUILT[j.name] || generated[j.name] || (j.family === 'set' && (j.components as { job?: ModelJob }[]).every((c) => !c.job || PREBUILT[c.job.name]));
    d.append(h('div', { class: 'btns' }, h('button', { class: 'primary', onclick: async (e: Event) => {
      const b = e.target as HTMLButtonElement; b.disabled = true; b.textContent = exists ? 'Loading…' : 'Blender is building…';
      try { const m = await loadModel(j.name, j); if (m.origin === 'generated') generated[j.name] = m; showModel(m); tab = 'Library'; renderTabs(); renderSide(); }
      catch (er) { say(String(er), 8000); b.disabled = false; b.textContent = 'Generate 3D model'; }
    } }, exists ? 'Show 3D model' : 'Generate 3D model'), h('span', { class: 'muted' }, j.name)));
    return d;
  }
  if (done) {
    d.append(h('div', { class: done.status === 'Verified' ? 'PASS' : 'WARN' }, `${done.status}: built ${new Date(done.date).toLocaleString()} · checks ${done.checks.pass} pass, ${done.checks.fail} fail`),
      h('div', { class: 'btns' }, h('button', { class: 'primary', onclick: (e: Event) => showJob(done.job, e.target as HTMLButtonElement) }, 'Show 3D model'),
        h('button', { onclick: () => startResearch(it) }, 'Find documents again')));
  } else {
    if (!(rs && rs.pn === it.pn)) d.append(h('div', { class: 'btns' }, h('button', { class: 'primary', disabled: rs?.busy, onclick: () => startResearch(it) }, 'Generate 3D model'),
      h('span', { class: 'muted' }, recipeFor(it) ? 'finds the documents, reads the dimensions, then builds in Blender'
        : 'finds the documents (your Master Document Index first); Claude then builds the family once from them, the program checks it, and you approve')));
  }
  if (rs && rs.pn === it.pn) d.append(researchPanel(it));
  return d;
}

// ---------- Generate 3D model: find documents, read dimensions, review, build, validate ----------
let rs: { pn: string; steps: Step[]; res?: Research; busy: boolean; built?: string; error?: string } | null = null;
async function startResearch(it: CatalogItem) {
  rs = { pn: it.pn, steps: [], busy: true }; renderSide();
  try { rs.res = await research(it, (st) => { if (rs) { rs.steps = st; renderSide(); } }); }
  catch (e) { rs.error = String(e); }
  rs.busy = false; renderSide();
}
const FROM_CLASS: Record<string, string> = { document: 'PASS', you: 'PASS', 'part number': 'PASS', 'approved model': 'INFO', metered: 'WARN', estimate: 'FAIL' };
function researchPanel(it: CatalogItem) {
  const p = h('div', { style: 'margin-top:8px' });
  const icon: Record<Step['state'], string> = { wait: '○', run: '…', ok: '✓', warn: '!', fail: '✗' };
  for (const st of rs!.steps) p.append(h('div', { class: st.state === 'ok' ? 'PASS' : st.state === 'warn' ? 'WARN' : st.state === 'fail' ? 'FAIL' : 'muted' }, `${icon[st.state]} ${st.name}${st.note ? ' · ' + st.note : ''}`));
  if (rs!.error) p.append(h('div', { class: 'FAIL' }, rs!.error));
  const r = rs!.res; if (!r) return p;
  p.append(h('h3', {}, 'Documents'));
  if (!r.docs.length) p.append(h('div', { class: 'WARN' }, 'No documents found yet. Set your Master Document Index or saved-copies folder below, turn on web search, or add a PDF you have.'));
  for (const x of r.read) p.append(h('div', {}, h('span', { class: x.pages ? 'PASS' : 'FAIL' }, x.pages ? '✓ ' : '✗ '), h('a', { href: x.doc.url.startsWith('http') ? x.doc.url : '#', target: '_blank', rel: 'noopener' }, x.doc.title.slice(0, 90)),
    h('span', { class: 'muted' }, ` · ${x.doc.kind} · ${x.doc.from}${x.pages ? ` · ${x.pages} pages` : ''}${x.error ? ' · ' + x.error.slice(0, 120) : ''}`)));
  r.log.forEach((l) => p.append(h('div', { class: 'muted' }, l)));
  const q = r.recipe?.queries(it)[0] ?? `${it.manufacturer} ${it.pn.split(' ')[0]} parts manual pdf`;
  p.append(h('div', { class: 'btns' },
    h('button', { onclick: async () => { const f = await pickFile('.pdf,.html,.htm'); if (!f) return; addHandedDoc(it, f.name, await f.arrayBuffer()); startResearch(it); } }, 'Add a document'),
    h('button', { onclick: () => openSearchInBrowser(q) }, 'Search in browser')));
  if (!r.recipe) p.append(claudeBuildPanel(it, r));
  if (!r.recipe) { p.append(h('div', { class: 'WARN' }, notBuilt(it))); return p; }
  p.append(h('h3', {}, 'Dimensions'), h('div', { class: 'muted' }, 'Green came from a document or the part number. Orange is the value the skill script was written from (its approved table), not read from this product\'s document. Red is empty: no document gives it, so type it from a document. Nothing is estimated or scaled. A model is Verified only when every required value comes from a document.'));
  const t = h('div', {});
  for (const v of r.vals) {
    if (typeof v.value === 'boolean') { t.append(h('div', { style: 'margin:4px 0' }, h('strong', {}, v.label + ': '), v.value ? 'yes' : 'no', h('div', { class: 'muted', style: 'font-size:11px' }, v.where ?? v.from))); continue; }
    const txt = Array.isArray(v.value) ? v.value.map((x) => x.map((n) => +n.toFixed(4)).join(', ')).join(';  ') : v.value === null ? '' : String(+(+v.value).toFixed(4));
    const inp = h('input', { value: txt, style: `width:${Array.isArray(v.value) ? '100%' : '90px'};box-sizing:border-box` }) as HTMLInputElement;
    inp.onchange = () => {
      if (Array.isArray(v.value)) v.value = inp.value.split(';').map((pr) => pr.split(',').map((n) => parseIn(n.trim()))).filter((pr) => pr.length === 2 && pr.every(Number.isFinite));
      else { const n = parseIn(inp.value); if (Number.isFinite(n)) v.value = n; }
      v.from = 'you'; v.where = 'typed from the document'; renderSide();
    };
    const cands = v.candidates && v.candidates.length > 1 ? ` (also seen: ${[...new Set(v.candidates.slice(1, 4).map((c) => +c.v.toFixed(4)))].join(', ')})` : '';
    t.append(h('div', { style: 'margin:6px 0' }, h('div', {}, h('strong', {}, v.label + (v.required ? ' *' : '')), Array.isArray(v.value) ? h('span', { class: 'muted' }, ' (top, edge; …)') : ' (in)'), inp,
      h('div', { class: FROM_CLASS[v.from], style: 'font-size:11px;font-weight:400' }, `${v.from}${v.where ? ': ' + v.where : ''}${cands}`)));
  }
  p.append(t);
  const out = h('div', {});
  const empty = r.vals.filter((v) => v.required && v.value === null);
  if (empty.length) p.append(h('div', { class: 'FAIL' }, `Cannot build yet: ${empty.map((v) => v.label).join(', ')} ${empty.length === 1 ? 'has' : 'have'} no document value. Add the document or type the value from it.`));
  p.append(h('div', { class: 'btns' }, h('button', { class: 'primary', disabled: rs!.busy || empty.length > 0, onclick: async (e: Event) => {
    const b = e.target as HTMLButtonElement; b.disabled = true; b.textContent = 'Blender is building…';
    try {
      const job = r.recipe!.job(r.vals, it);
      job.doc_source = r.vals.filter((v) => v.from === 'document' || v.from === 'you').map((v) => `${v.label}: ${v.where}`).join('; ') || 'no manufacturer document read';
      job.doc_estimates = r.vals.filter((v) => v.from === 'estimate' || v.from === 'metered').map((v) => `${v.label}: ${v.where ?? 'estimate'}`);
      job.param_sources = Object.fromEntries(r.vals.map((v) => [v.key, { from: v.from === 'you' ? 'person' : v.from === 'part number' ? 'ordered' : v.from === 'approved model' ? 'estimate' : v.from, where: v.where ?? '' }]));
      const m = await buildFresh(job); generated[job.name] = m;
      const checks = validateModel(m);
      const c = { pass: checks.filter((x) => x.status === 'PASS').length, fail: checks.filter((x) => x.status === 'FAIL').length, warn: checks.filter((x) => x.status === 'WARN').length };
      const status = inspect({ name: job.name, manifest: m.manifest, validators: checks, values: r.vals, ...evidenceFor(job.name) }).status as 'Verified' | 'Modeled' | 'Rejected';
      saveResult({ pn: it.pn, manufacturer: it.manufacturer, name: job.name, status, date: new Date().toISOString(), job, docs: r.read.filter((x) => x.pages).map((x) => ({ title: x.doc.title, url: x.doc.url, from: x.doc.from })), vals: r.vals, checks: c });
      lastResults = checks; rs = null; showModel(m); tab = 'Library'; renderTabs(); renderSide();
      say(`${status}: ${c.pass} checks pass, ${c.fail} fail`, 8000);
    } catch (er) { out.className = 'FAIL'; out.textContent = String(er); b.disabled = false; b.textContent = 'Build in Blender'; }
  } }, 'Build in Blender'), out));
  return p;
}
// ---------- a new design: Claude builds the family from the documents, the program checks it, the person approves
let nf: { pn: string; busy: boolean; note: string; result?: NewFamilyResult; verdict?: Verdict; model?: string; error?: string } | null = null;
function claudeBuildPanel(it: CatalogItem, r: Research) {
  const box = h('div', { class: 'item', style: 'margin:8px 0' });
  box.append(h('h3', {}, 'Build this design with Claude'), h('div', { class: 'muted' },
    `No skill script builds ${it.manufacturer} ${it.pn.split(' ')[0]} yet. Claude writes it once with the matching skill (${skillFor(it)?.skill ?? 'none exists for this kind yet: Claude writes a new skill for your review'}) from the documents above (template, parts manual: every item, part number and moving part; installation instructions). The program builds it in Blender and checks every documented dimension and the parts manual list, and you approve. After that every product of the family builds from that script here without Claude.`));
  const pend = pendingNewFamilies().find((x) => x.item.pn === it.pn);
  if (pend && !(nf && nf.pn === it.pn)) nf = { pn: it.pn, busy: false, note: `Waiting for your approval (from ${new Date(pend.date).toLocaleString()})`, result: pend.result };
  const st = nf && nf.pn === it.pn ? nf : null;
  if (st?.note) box.append(h('div', { class: st.error ? 'FAIL' : 'INFO' }, st.note));
  if (st?.error) box.append(h('div', { class: 'FAIL', style: 'white-space:pre-wrap;font-size:12px' }, st.error));
  const run = async (via: 'code' | 'api') => {
    nf = { pn: it.pn, busy: true, note: via === 'code' ? 'Claude Code is building the family on this computer (this can take a while)…' : 'Claude is building the family (Claude API)…' }; renderSide();
    try {
      const { invoke } = await import('@tauri-apps/api/core');
      const blender = await invoke<string>('find_blender', {}).catch(() => '');
      const req = buildNewFamilyRequest(it, r.docs, r.texts ?? [], blender);
      const res = via === 'code' ? await sendNewFamilyClaudeCode(req) : await askNewFamilyApi(req);
      keepPending(it, res);
      nf = { pn: it.pn, busy: false, note: res.verdict === 'built' ? `${res.via} returned the ${res.family} script. Building it to check…` : `${res.via}: documents needed. ${res.summary}`, result: res };
      renderSide();
      if (res.verdict === 'built') await checkNewFamily(it);
    } catch (e) { nf = { pn: it.pn, busy: false, note: 'Claude could not build it:', error: String(e) }; renderSide(); }
  };
  if (!st?.result) box.append(h('div', { class: 'btns' },
    h('button', { class: 'primary', disabled: !!st?.busy || !isDesktop(), onclick: () => run('code') }, 'Build with Claude Code (this computer)'),
    h('button', { disabled: !!st?.busy || !isDesktop() || !apiKey(), onclick: () => run('api') }, apiKey() ? 'Build with the Claude API' : 'Claude API (set a key in Changes)')));
  if (st?.result?.verdict === 'built') {
    box.append(h('div', {}, h('strong', {}, 'What Claude did: '), st.result.summary), h('div', { class: 'muted', style: 'font-size:12px' }, 'Sources: ' + st.result.sources.join('; ')));
    if (st.result.new_skill) box.append(h('h3', {}, 'New skill written for this kind (review it)'), h('pre', { style: 'white-space:pre-wrap;font-size:11px;max-height:260px;overflow:auto' }, st.result.new_skill));
    if (st.result.script) box.append(h('details', {}, h('summary', {}, 'Script'), h('pre', { style: 'white-space:pre-wrap;font-size:11px;max-height:300px;overflow:auto' }, st.result.script)));
    if (st.verdict) {
      box.append(h('div', { class: st.verdict.fail ? 'FAIL' : 'PASS' }, `Program check: ${st.verdict.pass} pass, ${st.verdict.fail} fail`));
      for (const l of st.verdict.lines) box.append(h('div', { class: l.level, style: 'font-size:12px' }, l.text));
    }
    box.append(h('div', { class: 'btns' },
      h('button', { disabled: st.busy, onclick: () => checkNewFamily(it) }, st.verdict ? 'Build and check again' : 'Build and check'),
      h('button', { class: 'primary', disabled: st.busy || !st.verdict || st.verdict.fail > 0, onclick: () => {
        try { const v = approveNewFamily(st.result!, it); dropPending(it.pn); nf = null; say(`${st.result!.family} saved as a new family (version ${v.version}). Every product of it now builds from this script offline.`, 9000); renderSide(); }
        catch (e) { say(String(e), 9000); }
      } }, st.verdict?.fail ? 'Approve (fix the failed checks first)' : 'Approve: save the family'),
      h('button', { onclick: () => { dropPending(it.pn); nf = null; renderSide(); } }, 'Reject')));
  }
  return box;
}
async function checkNewFamily(it: CatalogItem) {
  const res = nf?.result; if (!res?.script) return;
  nf = { ...nf!, busy: true, note: 'Blender is building Claude\'s family…', error: undefined }; renderSide();
  try {
    const job = newFamilyJob(res, it);
    const m = await buildFresh(job); generated[job.name] = m;
    const verdict = verifyBuilt(m);
    nf = { pn: it.pn, busy: false, result: res, verdict, model: job.name, note: `Built ${job.name}${verdict.fail ? '. Some checks failed: Build with Claude again.' : '. Every documented dimension and parts manual item checks out. Approve to keep it.'}` };
    showModel(m);
  } catch (e) { nf = { pn: it.pn, busy: false, result: res, note: 'The build failed:', error: String(e) }; }
  renderSide();
}

function documentSettings(s: HTMLElement) {
  s.append(h('h3', {}, 'Where to find documents'), h('div', { class: 'muted' }, 'Generate 3D model looks here first, then on the manufacturer sites. Paths are on this computer, e.g. your Dropbox "Claude Master" folder.'));
  const mi = h('input', { value: settings.indexFile, placeholder: 'Master Document Index.html (full path)', style: 'width:100%' }) as HTMLInputElement;
  const lf = h('input', { value: settings.localFolder, placeholder: 'Folder of saved PDFs, e.g. _MDI Local Copies', style: 'width:100%' }) as HTMLInputElement;
  const ws = h('input', { type: 'checkbox' }) as HTMLInputElement; ws.checked = settings.webSearch;
  const st = h('div', { class: 'muted' });
  s.append(h('div', {}, 'Your document index'), mi, h('div', {}, 'Your saved copies'), lf, h('label', { class: 'row' }, ws, ' Search manufacturer sites on the web when nothing is saved'),
    h('div', { class: 'btns' }, h('button', { onclick: async () => {
      settings.indexFile = mi.value.trim(); settings.localFolder = lf.value.trim(); settings.webSearch = ws.checked;
      st.textContent = 'Reading…'; try { st.className = 'PASS'; st.textContent = await refreshSources(); } catch (e) { st.className = 'FAIL'; st.textContent = String(e); }
    } }, 'Save and read'),
    h('button', { onclick: async () => {
      st.textContent = 'Looking in your Dropbox…';
      try { const a = await autoFindDocuments(true); mi.value = settings.indexFile; lf.value = settings.localFolder;
        st.className = a.found.length ? 'PASS' : 'WARN';
        st.textContent = a.found.length ? `Found: ${a.found.join(' and ')}` : `Not found. Looked in: ${a.looked.join('; ')}`;
      } catch (e) { st.className = 'FAIL'; st.textContent = String(e); }
    } }, 'Find in Dropbox')), st,
    h('div', { class: settings.indexFile ? 'PASS' : 'WARN' }, settings.indexFile ? `Using: ${settings.indexFile}` : 'No Master Document Index set. Generate 3D model will look for it in Dropbox/Claude Master the first time it runs.'));
}

// check 11: a model the Inspector rejects never goes into an opening or an asset pack
const usable = (n: string) => !!PREBUILT[n] && inspectLoaded({ name: n, manifest: PREBUILT[n].manifest, origin: 'prebuilt' }).status !== 'Rejected';
async function loadSeedModels() {
  const pick = (re: RegExp) => Object.keys(PREBUILT).find((n) => re.test(n) && usable(n));
  const get = async (re: RegExp) => { const n = pick(re); return n ? loadModel(n) : undefined; };
  MODELS = { hinge: await get(/TA2714-4\.5x4\.5/), lever: await get(/LNL_Lever_RH/), closer: await get(/351-CPS/), kick: await get(/K1050/), threshold: await get(/171A-36/), exit: await get(/^Sargent_8800-F_ExitDevice/), exitPE: await get(/^Sargent_PE8800-F_ExitDevice_RHR_v02/), exitTrim: await get(/^Sargent_P704WE-L_Trim_RHR_v02/) };
  const locks: Record<string, LoadedModel> = {};
  for (const n of Object.keys(PREBUILT)) {
    const f = /^Sargent_8200-(\d{4})_LockBody_RH/.exec(n)?.[1] ?? (/^Sargent_10XG05-LL_Lockset_RH/.test(n) ? '10G05' : '');
    if (f && usable(n)) { try { locks[f] = await loadModel(n); } catch { /* fall back to the placeholder lock */ } }
  }
  MODELS.locks = locks;
  MODELS.closers = { '351 CPS': MODELS.closer!, '281 CPS': (await get(/^Sargent_281-CPS/))! };
  for (const k of Object.keys(MODELS.closers)) if (!MODELS.closers[k]) delete MODELS.closers[k];
}

renderTabs();
tab = 'Catalog'; renderTabs(); renderSide();
onSync(() => { if (tab === 'Changes') renderSide(); });
startAutoSync();
loadSeedModels().then(() => rebuild()).catch((e) => { console.error(e); rebuild(); });
void 0;
void inch;

/** Export for Opening Builder: schedule .json -> gzip asset pack (src/export/obpack.ts) */
async function exportObPack() {
  const f = await pickFile('.json'); if (!f) return;
  try {
    const sched = JSON.parse(await f.text()), D = sched.Project ?? sched;
    const project = String(sched.name || [D.ProjectCode, D.Description].filter(Boolean).join(' ') || f.name.replace(/\.json$/i, ''));
    const models: Record<string, LoadedModel> = {};
    for (const r of PACK_RULES) if (!models[r.model] && usable(r.model)) models[r.model] = await loadModel(r.model);
    const lines = scheduleLines(sched), { pack } = buildPack({ project, models, schedule: lines });
    const gz = await new Response(new Blob([JSON.stringify(pack)]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer();
    download(`${project.replace(/[^\w.-]+/g, '_')}.hwpack`, gz, 'application/gzip');
    alert(`${lines.length} hardware lines read, ${Object.keys(pack.lines).length} mapped to a model, ${pack.unmapped.length} kept on the built-in shape (other size).`);
  } catch (e) { alert('Export for Opening Builder failed: ' + (e as Error).message); }
}
