/**
 * Export for Opening Builder: writes an asset pack (format ob-hw-pack, version 1) that the Opening Builder
 * Hardware tab opens with File > Open asset pack. See docs/OPENING-BUILDER-HARDWARE.md.
 *
 * Two kinds of product in a pack:
 *  - fit products (threshold, sweep, continuous hinge): `parts` + manifest `bbox`; the tab stretches them to the box it
 *    would have drawn. This is what pack version 1 already does.
 *  - slot products (hinge, kick plate, exit device): `slot` + `set` in exactly the layout of the tab's own built-in
 *    meshes (hwmesh.<slot>), re-anchored to the same conventions. A tab with the slot loader (pack v1 + slot, see
 *    reference/opening-builder/pack-slot-patch.js) draws them in place of its built-in mesh; an older tab ignores them.
 *
 * Mesh encoding = the tab's: base64 Int16 positions (x ps inches), Int8 normals (/127), Uint16 indices, grouped by
 * material class (fin = the selected finish, steel, dark). Units inches, y up.
 */
import * as THREE from 'three';
import type { LoadedModel } from '../models/types';

const M2IN = 1 / 0.0254;
export type Slot = 'hinge' | 'plate' | 'exit' | 'closer';
export interface Packed { p: string; n: string; i: string; ps?: number }
export type ClassSet = Record<string, Packed>;
export interface ScheduleLine { mfr: string; cat: string; desc?: string }
export interface Rule {
  /** model file name (models/<name>.glb) */
  model: string;
  /** product id in the pack */
  id: string;
  mfr: RegExp;
  cat: RegExp;
  /** a line that matches cat but also matches this is another product line: not this model */
  not?: RegExp;
  /** a line that gives a size must give this one */
  size?: [number, number];
  kind: 'fit' | Slot;
  /** closers: the arm the model has (the tab's arm key), and the elbow [x, z] in model inches when no part marks it */
  arm?: string;
  elbow?: [number, number];
  /** closers: template position of the spindle from the hinge edge, when the tab has no template for this closer */
  spindle?: number;
  note?: string;
}

/** '4-1/2 X 4-1/2', '4.5x4.5', '5 X 4 1/2' -> [4.5, 4.5]; null when the catalog number gives no size */
export function sizePair(cat: string): [number, number] | null {
  const n = '(\\d+(?:\\.\\d+)?(?:[- ]\\d+\\/\\d+)?)', m = new RegExp(n + '\\s*X\\s*' + n, 'i').exec(cat.replace(/["”]/g, '')); if (!m) return null;
  const v = (t: string) => { const q = /^(\d+(?:\.\d+)?)(?:[- ](\d+)\/(\d+))?$/.exec(t.trim()); return q ? +q[1] + (q[2] ? +q[2] / +q[3] : 0) : NaN; };
  return [v(m[1]), v(m[2])];
}

/** a butt hinge: an electric option (QC, CC, ETW, MM) is another model unless the rule's cat asks for it */
function butt(model: string, id: string, cat: RegExp, size: [number, number], mfr = /MCK|MCKINNEY/): Rule {
  return { model, id, mfr, cat, size, kind: 'hinge', not: /QC/.test(cat.source) ? undefined : /QC\s?\d|\b(CC|ETW|MM)\s?\d*\b/, note: 'no model of this size or option: built-in hinge' };
}

/** Which schedule lines each exported model stands for. Only lines the model really is are mapped. */
export const RULES: Rule[] = [
  // full mortise butt hinges only: half mortise, half surface and swing clear types sit differently from the tab's placement
  butt('McKinney_TA2714QC4-4.5x4.5_Hinge_NA_v02', 'MCK-TA2714QC4-450x450', /\bTA\s?2714\b.*QC\s?4(?!\d)/, [4.5, 4.5]),
  butt('McKinney_TA2714QC8-4.5x4.5_Hinge_NA_v02', 'MCK-TA2714QC8-450x450', /\bTA\s?2714\b.*QC\s?8(?!\d)/, [4.5, 4.5]),
  butt('McKinney_TA2714QC12-4.5x4.5_Hinge_NA_v02', 'MCK-TA2714QC12-450x450', /\bTA\s?2714\b.*QC\s?12(?!\d)/, [4.5, 4.5]),
  ...([['TA2714', '4.5x4.5'], ['TA2714', '5x4.5'], ['TA2314', '4.5x4.5'], ['T4A3786', '4.5x4.5'], ['T4A3786', '5x4.5'], ['MPB79', '4.5x4.5'], ['MPB68', '5x4.5'], ['MPB99', '5x4.5'], ['1502', '4.5x4.5']] as const)
    .map(([series, size]) => butt(`McKinney_${series}-${size}_Hinge_NA_v01`, `MCK-${series}-${size === '5x4.5' ? '500x450' : '450x450'}`,
      new RegExp(`\\b${series.replace(/^(TA|T4A|MPB)/, '$1\\s?')}\\b`), size === '5x4.5' ? [5, 4.5] : [4.5, 4.5])),
  butt('Hager_BB1279-4.5x4.5_Hinge_NA_v01', 'HAG-BB1279-450x450', /\bBB\s?1279\b/, [4.5, 4.5], /HAG|HAGER/),
  ...[83, 85, 95, 107, 119].map((n): Rule => ({ model: `Pemko_FM${n}HD1_ContHinge_NA_v01`, id: `PEM-CFM${n}HD1`, mfr: /PEM|PEMKO/, cat: new RegExp(`\\bCFM\\s?${n}\\s?-?HD1\\b`), kind: 'fit' })),
  { model: 'Rockwood_K1050-10x34_KickPlate_NA_v02', id: 'ROC-K1050', mfr: /ROC|ROCKWOOD/, cat: /\bK\s?1050\b/, kind: 'plate',
    note: 'flat plate: the tab sizes it to the scheduled width and height' },
  { model: 'Pemko_171A-36_Threshold_NA_v01', id: 'PEM-171A', mfr: /PEM|PEMKO/, cat: /\b171A\b/, kind: 'fit',
    note: 'profile from the 171A model, length from the schedule' },
  { model: 'Sargent_8800-F_ExitDevice_RHR_v02', id: 'SAR-8800', mfr: /SAR|SARGENT/, cat: /(^|[^A-Z])(?:\d{2}-)?88(?:0\d|1\d)\b/, not: /(PE|HC|WS|NB|LP|LS|LR)88/, kind: 'exit',
    note: '80 Series rim device; rail cut to the schedule length' },
  // surface closers with the parallel arm they were modeled with; any other arm keeps the tab's own shape
  ...[351, 281].map((n): Rule => ({ model: `Sargent_${n}-CPS_Closer_NA_v01`, id: `SAR-${n}CPS`, mfr: /SAR|SARGENT/, cat: new RegExp(`(?=.*\\b${n}(?!\\d))(?=.*CPS(?![A-Z]))`), kind: 'closer', arm: 'CPS', note: 'CPS arm only: built-in closer' })),
  // ASSUMPTION: a DC8210 line with no arm number has the standard arm 688F95. Elbow: closer_lib.py MOUNTS['parallel'] E.
  // Spindle from the hinge edge: template T31052 (MDI 1058811), 110 deg column (A 4-7/8 to the first of the 10 in hole span).
  { model: 'CorbinRusswin_DC8210-688F95_Closer_NA_v01', id: 'CR-DC8210', spindle: 11.815, mfr: /^CR$|CORBIN/, cat: /\bDC\s?8210(?!\d)/, not: /688F(?!95)|HOLD.?OPEN/, kind: 'closer', elbow: [13.62, 2.4],
    note: 'standard arm 688F95 only: built-in closer' },
];

/** false for a line the rule's cat matches but the model is not (patch-opening-builder-pack-slots.cjs does the same in the tab) */
export function fits(r: Rule, cat: string): boolean {
  if (r.not?.test(cat)) return false;
  if (!r.size) return true;
  const d = sizePair(cat);
  if (!d) return r.size[0] === 4.5; // no size in the line: only the standard 4-1/2 model stands for it
  return Math.abs(d[0] - r.size[0]) < 0.01 && Math.abs(d[1] - r.size[1]) < 0.01;
}

/** material name -> class */
export function classOf(material: string): string {
  const m = material.toLowerCase();
  if (/shadow|lexan|touchpad|rubber|black|dark/.test(m)) return 'dark';
  if (/bearing|latch bolt|steel|screw/.test(m)) return 'steel';
  return 'fin';
}

interface Piece { name: string; cls: string; pos: number[]; nrm: number[]; idx: number[] }

/** every visible mesh of the model, in inches, world transforms baked, with an optional extra matrix */
function pieces(m: LoadedModel, pick: (name: string) => boolean = () => true, extra?: THREE.Matrix4): Piece[] {
  m.scene.updateMatrixWorld(true);
  const out: Piece[] = [];
  m.scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh || o.userData.internal || o.userData.obm_showcase || !pick(o.name)) return;
    const g = mesh.geometry as THREE.BufferGeometry, P = g.attributes.position, N = g.attributes.normal;
    const W = new THREE.Matrix4().makeScale(M2IN, M2IN, M2IN).multiply(mesh.matrixWorld);
    if (extra) W.premultiply(extra);
    const nm = new THREE.Matrix3().getNormalMatrix(W), v = new THREE.Vector3(), pos: number[] = [], nrm: number[] = [];
    for (let i = 0; i < P.count; i++) {
      v.fromBufferAttribute(P, i).applyMatrix4(W); pos.push(v.x, v.y, v.z);
      if (N) { v.fromBufferAttribute(N, i).applyMatrix3(nm).normalize(); nrm.push(v.x, v.y, v.z); } else nrm.push(0, 0, 1);
    }
    let idx: number[] = g.index ? Array.from(g.index.array as ArrayLike<number>) : [...Array(P.count).keys()];
    if (W.determinant() < 0) for (let t = 0; t < idx.length; t += 3) [idx[t + 1], idx[t + 2]] = [idx[t + 2], idx[t + 1]];
    const mat = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material;
    // a part with two materials loads as a group of meshes (Cover001, Cover001_1): those carry the part's name
    const par = o.parent?.name, part = par && o.name.startsWith(par) && /^(\d{3})?(_\d+)?$/.test(o.name.slice(par.length)) ? par : o.name;
    out.push({ name: part, cls: classOf(mat?.name || ''), pos, nrm, idx });
  });
  return out;
}

const b64 = (u: Uint8Array) => {
  if (typeof Buffer !== 'undefined') return Buffer.from(u.buffer, u.byteOffset, u.byteLength).toString('base64');
  let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode(...u.subarray(i, i + 0x8000)); return btoa(s);
};

/** the position scale: 1/1000 in unless the part reaches past +-32.7 in */
export function scaleFor(ps: Piece[]): number {
  let mx = 0; ps.forEach((p) => p.pos.forEach((v) => { mx = Math.max(mx, Math.abs(v)); }));
  return mx * 1000 < 32000 ? 0.001 : Math.ceil((mx / 32000) * 1e6) / 1e6;
}

/** pieces -> {class: packed}, one entry per class (class2, class3 ... when a class passes 65535 vertices) */
export function encode(ps: Piece[], scale: number): ClassSet {
  const by = new Map<string, Piece[]>();
  ps.forEach((p) => { if (!by.has(p.cls)) by.set(p.cls, []); by.get(p.cls)!.push(p); });
  const out: ClassSet = {};
  for (const [cls, list] of by) {
    let chunk: Piece[] = [], nv = 0, k = 1;
    const flush = () => {
      if (!chunk.length) return;
      const P = new Int16Array(nv * 3), N = new Int8Array(nv * 3), I: number[] = []; let base = 0;
      chunk.forEach((p) => {
        p.pos.forEach((v, j) => { P[base * 3 + j] = Math.round(v / scale); });
        p.nrm.forEach((v, j) => { N[base * 3 + j] = Math.round(Math.max(-1, Math.min(1, v)) * 127); });
        p.idx.forEach((i) => I.push(i + base)); base += p.pos.length / 3;
      });
      const e: Packed = { p: b64(new Uint8Array(P.buffer)), n: b64(new Uint8Array(N.buffer)), i: b64(new Uint8Array(new Uint16Array(I).buffer)) };
      if (scale !== 0.001) e.ps = scale;
      out[k === 1 ? cls : cls + k] = e; k++; chunk = []; nv = 0;
    };
    list.forEach((p) => { const n = p.pos.length / 3; if (n > 65535) throw new Error(`${p.name}: ${n} vertices, more than one Uint16 block`); if (nv + n > 65535) flush(); chunk.push(p); nv += n; });
    flush();
  }
  return out;
}

function bbox(ps: Piece[], behind = false) {
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  // fastener shanks run into the door (z < 0, behind the mounting face); they do not move the anchor box
  ps.forEach((p) => {
    for (let i = 0; i + 2 < p.pos.length; i += 3) {
      if (!behind && p.pos[i + 2] < -0.001) continue;
      for (let k = 0; k < 3; k++) { min[k] = Math.min(min[k], p.pos[i + k]); max[k] = Math.max(max[k], p.pos[i + k]); }
    }
  });
  const r = (v: number) => Math.round(v * 10000) / 10000;
  return { min: min.map(r), max: max.map(r) };
}

/** built-in slot layout of the tab (hwmesh.<slot>), from one of our models */
export function slotSet(slot: Slot, m: LoadedModel, rule?: Pick<Rule, 'arm' | 'elbow' | 'spindle'>): { set: Record<string, unknown>; bbox: ReturnType<typeof bbox> } {
  if (slot === 'closer') return closerSet(m, rule);
  if (slot === 'hinge') {
    // Ours: open flat, pin on y at x=0, frame leaf toward +x, door leaf toward -x, leaf plates on z<0.
    // Tab (hwmesh.hinge): closed, both leaves toward +x, frame leaf z<0, door leaf z>0; f = frame leaf + pin + plug + bearings, d = door leaf.
    const f = pieces(m, (n) => !/^Door_/.test(n));
    const d = pieces(m, (n) => /^Door_/.test(n), new THREE.Matrix4().makeRotationY(Math.PI));
    const all = [...f, ...d], sc = scaleFor(all), sz = sizePair(String(m.manifest.job?.spec ?? m.manifest.part_number ?? '')) ?? [4.5, 4.5];
    const pin = bbox(all.filter((p) => /^Pin$|_Plug|_Cap/.test(p.name)), true);
    return { set: { ref: { h: sz[0], w: sz[1], r: Number.isFinite(pin.max[0]) ? pin.max[0] : undefined, pin: 'x=0, mid-height', frameLeaf: 'z<0' }, f: encode(f, sc), d: encode(d, sc) }, bbox: bbox(all) };
  }
  if (slot === 'plate') {
    // Ours and the tab's: bottom edge centred, back face z=0, y up.
    const ps = pieces(m), b = bbox(ps), sc = scaleFor(ps);
    const r = (v: number) => Math.round(v * 1000) / 1000;
    return { set: { ref: { h: r(b.max[1] - b.min[1]), w: r(b.max[0] - b.min[0]), t: r(b.max[2] - b.min[2]), anchor: 'bottom edge, centred, back face z=0' }, ...encode(ps, sc) }, bbox: b };
  }
  // exit: ours and the tab's: chassis at the latch side, rail toward -x, latch toward +x, door face z=0, y up.
  const grp = (n: string) => /Dogging/i.test(n) ? 'dog' : /Push_Pad|Touchpad|Pad_Nose|Pad_Gap/i.test(n) ? 'pad' : /Rail|End_Cap/i.test(n) ? 'rail' : 'case';
  const all = pieces(m), sc = scaleFor(all), set: Record<string, unknown> = {};
  for (const g of ['case', 'rail', 'pad', 'dog']) { const ps = all.filter((p) => grp(p.name) === g); if (ps.length) set[g] = encode(ps, sc); }
  const rail = bbox(all.filter((p) => /_Rail$/i.test(p.name))), latch = bbox(all.filter((p) => /Latch_Bolt/i.test(p.name)));
  const push = m.manifest.motions?.push?.range_in, r = (v: number) => Math.round(v * 1000) / 1000;
  set.ref = { railFrom: r(rail.min[0]), railTo: r(rail.max[0]), latchTip: r(latch.max[0]), padTravel: push ? push[1] - push[0] : 0.5,
    anchor: 'chassis centre at the latch bolt height, door face z=0, rail toward -x, latch toward +x' };
  return { set, bbox: bbox(all) };
}

/**
 * A parallel arm closer in the layout of the tab's own 351 closer: origin on the spindle axis at the cover top and mid
 * projection, x along the door toward the lock, y up, z out from the door (door face at z = -P/2), door closed.
 * body and arm ride the door, shoe is on the frame, the forearm spans elbow to shoe pivot. ref.pivot / ref.elbow are
 * [x, distance out from the door face]; ref.btd is the top of the soffit bracket above the cover top.
 */
function closerSet(m: LoadedModel, rule?: Pick<Rule, 'arm' | 'elbow' | 'spindle'>): { set: Record<string, unknown>; bbox: ReturnType<typeof bbox> } {
  const plain = (ps: Piece[]) => ps.map((p) => ({ ...p, name: p.name.replace(/_/g, ' ') })); // the glTF loader writes spaces as _
  const raw = plain(pieces(m)), one = (re: RegExp) => { const ps = raw.filter((p) => re.test(p.name)); if (!ps.length) throw new Error(`${m.name}: no part ${re}`); return bbox(ps, true); };
  const cover = one(/^Cover$/), spin = one(/^(Spindle|Pinion Neck)$/), plate = one(/^(Foot Bracket|188F41 PA Bracket)$/);
  const mid = (b: ReturnType<typeof bbox>, k: number) => (b.min[k] + b.max[k]) / 2;
  const out = Math.sign(mid(cover, 2)) || 1, sx = mid(spin, 0), top = cover.max[1], P = cover.max[2] - cover.min[2];
  // our models measure the door face at z=0; the projection direction differs between the families
  const M = new THREE.Matrix4().makeScale(1, 1, out).premultiply(new THREE.Matrix4().makeTranslation(-sx, -top, -P / 2));
  const all = plain(pieces(m, () => true, M));
  const shoe = /^(Foot Bracket|Bracket Screw|Bracket Pivot|Bumper|Spacer|188F41|688F95 Arm Shoe|Soffit Bracket)/;
  const arm = /^(688F95 Main Arm|Main Arm|Arm Screw|Arm Washer|Elbow Pivot|Pivot Screw|Spindle)/;
  const grp = (n: string) => shoe.test(n) ? 'shoe' : arm.test(n) ? 'arm' : /Forearm$/.test(n) ? 'fore' : 'body';
  const r = (v: number) => Math.round(v * 10000) / 10000, at = (x: number, z: number) => [r(x - sx), r(out * z)];
  const sc = scaleFor(all), set: Record<string, unknown> = {};
  for (const g of ['body', 'arm', 'fore', 'shoe']) set[g] = encode(all.filter((p) => grp(p.name) === g), sc);
  let pivot: number[], elbow: number[];
  if (rule?.elbow) { // the shoe's origin is its pivot
    let o: THREE.Object3D | undefined; m.scene.traverse((c) => { if (!o && /Arm_?Shoe$/.test(c.name)) o = c; });
    if (!o) throw new Error(`${m.name}: no arm shoe node`);
    const v = o.getWorldPosition(new THREE.Vector3()).multiplyScalar(M2IN);
    pivot = at(v.x, v.z); elbow = at(rule.elbow[0], rule.elbow[1]);
  } else { const p = one(/^Bracket Pivot$/), e = one(/^Elbow Pivot$/); pivot = at(mid(p, 0), mid(p, 2)); elbow = at(mid(e, 0), mid(e, 2)); }
  set.ref = { arm: rule?.arm, spindle: rule?.spindle, P: r(P), btd: r(plate.max[1] - top), pivot, elbow, anchor: 'spindle axis, cover top, mid projection; door face z=-P/2; parallel arm, door closed' };
  return { set, bbox: bbox(all, true) };
}

export interface PackInput { project: string; models: Record<string, LoadedModel>; schedule?: ScheduleLine[]; rules?: Rule[] }

const NRM = (s: unknown) => String(s == null ? '' : s).trim().toUpperCase().replace(/\s+/g, ' ');

/** schedule lines from a wt-schedule or wt-project file: every hardware set item with a manufacturer and catalog number */
export function scheduleLines(file: unknown): ScheduleLine[] {
  const out: ScheduleLine[] = [], seen = new Set<string>();
  const add = (x: Record<string, unknown>) => {
    const mfr = String(x.mfr ?? x.manufacturer ?? x.ManufacturerCode ?? ''), cat = String(x.cat ?? x.catalog ?? x.CatalogNumber ?? '');
    if (!cat) return; const k = NRM(mfr) + '|' + NRM(cat); if (seen.has(k)) return; seen.add(k);
    out.push({ mfr, cat, desc: String(x.desc ?? x.ShortDescription ?? '') });
  };
  const walk = (o: unknown, d: number) => {
    if (!o || typeof o !== 'object' || d > 8) return;
    if (Array.isArray(o)) { o.forEach((v) => walk(v, d + 1)); return; }
    const r = o as Record<string, unknown>;
    if (('cat' in r || 'catalog' in r || 'CatalogNumber' in r) && ('mfr' in r || 'manufacturer' in r || 'ManufacturerCode' in r)) add(r);
    Object.values(r).forEach((v) => walk(v, d + 1));
  };
  walk(file, 0);
  return out;
}

/** builds the pack object (JSON-ready). Without a schedule, lines map each rule's own catalog number only (byCat). */
export function buildPack(inp: PackInput) {
  const rules = inp.rules ?? RULES, manifest: Record<string, unknown>[] = [], products: Record<string, unknown> = {};
  const lines: Record<string, string> = {}, byCat: Record<string, string> = {}, unmapped: { key: string; why: string }[] = [], report: string[] = [];
  for (const r of rules) {
    const m = inp.models[r.model]; if (!m) { report.push(`skip ${r.id}: model ${r.model} not loaded`); continue; }
    let bb, prod: Record<string, unknown>;
    if (r.kind === 'fit') { const ps = pieces(m); bb = bbox(ps.filter((p) => !/Screw/i.test(p.name)), true); prod = { ps: scaleFor(ps), parts: encode(ps, scaleFor(ps)) }; }
    else { const s = slotSet(r.kind, m, r); bb = s.bbox; prod = { parts: {}, slot: r.kind, set: s.set }; }
    products[r.id] = prod;
    manifest.push({ id: r.id, model: r.model, part_number: m.manifest.part_number || '', family: m.manifest.family, slot: r.kind === 'fit' ? undefined : r.kind,
      generic: false, draw: 'pack', class: 'showcase', bbox: bb, source: m.manifest.source || '', estimates: m.manifest.estimates || [], note: r.note || '',
      made_by: 'Opening Builder Models (opening-builder-3d)' });
  }
  const have = new Set(Object.keys(products));
  for (const s of inp.schedule ?? []) {
    const M = NRM(s.mfr), C = NRM(s.cat), k = M + '|' + C;
    const named = rules.filter((x) => have.has(x.id) && x.mfr.test(M) && x.cat.test(C)), r = named.find((x) => fits(x, C));
    if (r) { lines[k] = r.id; report.push(`map ${k} -> ${r.id}`); }
    else if (named.length) unmapped.push({ key: k, why: named[0].note || 'not this model' });
  }
  // the rules travel with the pack, so the tab can also match lines the export never saw (the model library)
  const tabRules = rules.filter((r) => have.has(r.id)).map((r) => ({ id: r.id, mfr: r.mfr.source, cat: r.cat.source, not: r.not?.source, size: r.size }));
  return { pack: { rules: tabRules, format: 'ob-hw-pack', version: 1, project: inp.project, created: new Date().toISOString(), maker: 'Opening Builder Models', manifest, lines, byCat, unmapped, products }, report };
}
