import * as THREE from 'three';
import { getPart, defaults } from '../core/registry';
import type { BuiltPart, Params } from '../core/types';
import { inch, toInch } from '../core/units';
import { C351 } from '../parts/closer_sargent_351';
import { frameProfile } from '../parts/frame_hm';
import { boxMM } from '../core/geom';
import { HINGE_SIZES } from '../parts/hinge_mckinney_ta2714';
import type { LoadedModel } from '../models/types';
import { b2t, poseCloser, nn, applyMotion } from '../models/motion';

/** Blender-built models to use in place of the placeholder geometry (loaded by the caller). */
export type ModelSet = Partial<Record<'hinge' | 'lever' | 'closer' | 'kick' | 'threshold' | 'exit' | 'exitPE' | 'exitTrim', LoadedModel>> & {
  /** Blender lock models by function code ('8205', '10G05', ...): lock-body skills, placed in place of the placeholder lock. */
  locks?: Record<string, LoadedModel>;
  /** Blender closer models by catalog choice ('351 CPS', '281 CPS'); `closer` is the 351 CPS fallback. */
  closers?: Record<string, LoadedModel>;
};
/** Closers the assembly can place (Blender models with the parallel-arm linkage in their manifest). */
export const ASSEMBLY_CLOSERS = ['351 CPS', '281 CPS'] as const;
// every node of a Blender model is flagged, so anything left without the flag is a placeholder
const cl = (m: LoadedModel) => { const c = m.scene.clone(true); c.getObjectByName('__showcase')?.removeFromParent(); c.position.set(0, 0, 0); c.traverse((o) => { o.userData = { ...o.userData, basePos: o.position.clone(), baseQuat: o.quaternion.clone(), blender: true }; }); return c; };

/** Look of a product that has no Blender model yet: translucent, so it never reads as a real part. */
const PLACEHOLDER_MAT = new THREE.MeshStandardMaterial({ color: 0x8fb3d9, roughness: 0.7, metalness: 0, transparent: true, opacity: 0.35, depthWrite: false });
PLACEHOLDER_MAT.name = 'PLACEHOLDER (no Blender model)';
const ROLE_NAMES: Record<string, string> = { frame: 'Frame', door: 'Door', lock: 'Lock', strike: 'Strike', exit: 'Exit device', 'exit trim': 'Exit trim', 'rim strike': 'Exit device strike', closer: 'Closer', 'kick plate': 'Kick plate', threshold: 'Threshold' };
const roleName = (r: string) => (r.startsWith('hinge') ? 'Hinges' : ROLE_NAMES[r] ?? r);
function placeholderLabel(text: string): THREE.Object3D | null {
  if (typeof document === 'undefined') return null;   // headless checks: no canvas
  const c = document.createElement('canvas');
  let x = c.getContext('2d'); if (!x) return null;
  const font = 'bold 28px sans-serif'; x.font = font;
  c.width = Math.ceil(x.measureText(text).width) + 32; c.height = 64; x = c.getContext('2d')!;
  x.fillStyle = 'rgba(18,28,44,0.85)'; x.fillRect(0, 0, c.width, 64);
  x.fillStyle = '#ffd27a'; x.font = font; x.textBaseline = 'middle'; x.fillText(text, 16, 33);
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), depthTest: false, transparent: true }));
  sp.scale.set(0.05 * c.width / 64, 0.05, 1); sp.renderOrder = 999; sp.name = `label ${text}`; sp.userData.placeholderLabel = true; sp.raycast = () => {};
  return sp;
}
function tagPart(o: THREE.Object3D, id: string, role: string) { o.userData.partId = id; o.userData.role = role; o.traverse((c) => { c.userData.partId ??= id; }); }

export type OpeningType = 'Exterior' | 'Interior office' | 'Stairwell' | 'Restroom' | 'Passage' | 'Storefront';

export interface OpeningSpec {
  name: string;
  type: OpeningType;
  nominalWidth: number;      // frame opening (rabbet to rabbet), inches
  nominalHeight: number;     // floor to head rabbet, inches
  doorThickness: number;
  doorMaterial: 'Hollow metal' | 'Wood';
  jambDepth: number;
  wallThickness: number;     // partition thickness the frame wraps
  showWall: boolean;
  hingeId: string; hingeParams: Params;
  lock: { id: string; params: Params } | null;
  exit: { id: string; params: Params } | null;
  closer: boolean;
  kickPlate: boolean;
  threshold: boolean;
  finish: string;
  /** Which Blender closer to place (ASSEMBLY_CLOSERS); default 351 CPS. */
  closerModel?: string;
  occupancy: { panicRequired: boolean; fireRated: boolean; accessibleRoute: boolean };
}

/** Installation rules. Each one cites where it came from so it can be checked and changed. */
export const RULES = {
  edgeGap: { v: 0.125, src: 'SDI-100 / ANSI A250.8: 1/8" clearance at jambs and head' },
  topGap: { v: 0.125, src: 'SDI-100: 1/8" at head' },
  undercutNoThreshold: { v: 0.75, src: 'SDI-100: 3/4" maximum to floor without threshold' },
  clearAboveThreshold: { v: 0.25, src: 'ASSUMPTION: 1/4" clearance above threshold' },
  topHingeFromRabbet: { v: 5, src: 'DHI Recommended Locations: 5" from head rabbet to top of top hinge' },
  bottomHingeFromFloor: { v: 10, src: 'DHI Recommended Locations: 10" from finished floor to bottom of bottom hinge' },
  strikeCL: { v: 40.3125, src: 'DHI Recommended Locations: 40-5/16" finished floor to strike centerline' },
  exitCL: { v: 40.3125, src: 'ASSUMPTION: exit device centerline at strike height pending 80 Series template' },
  hingeBackset: { v: 0.25, src: 'ASSUMPTION: 1/4" hinge backset from stop face of door' },
  closerShoeX: { v: 4.5, src: 'ASSUMPTION: P9 shoe 4-1/2" from hinge-jamb rabbet pending 351 template' },
  closerPinionX: { v: 10, src: 'ASSUMPTION: pinion 10" from hinge edge pending 351 template' },
  kickWidthLess: { v: 2, src: 'Rockwood: push-side kick plate 2" less than door width' },
};

export function hingeCount(doorH: number) {
  // BHMA/DHI: 2 hinges up to 60", 3 up to 90", one more for each additional 30"
  if (doorH <= 60) return 2;
  return 3 + Math.max(0, Math.ceil((doorH - 90) / 30));
}

export const PRESETS: Record<OpeningType, Partial<OpeningSpec>> = {
  Exterior: { lock: null, exit: { id: 'SAR_80_8800_RimExit', params: { function: '8804 Night latch' } }, closer: true, kickPlate: true, threshold: true, occupancy: { panicRequired: true, fireRated: false, accessibleRoute: true } },
  'Interior office': { lock: { id: 'SAR_8200_MortiseLock_LNL', params: { function: '8205' } }, exit: null, closer: false, kickPlate: false, threshold: false, occupancy: { panicRequired: false, fireRated: false, accessibleRoute: true } },
  Stairwell: { lock: null, exit: { id: 'SAR_80_8800_RimExit', params: { function: '8810 Exit only' } }, closer: true, kickPlate: true, threshold: false, occupancy: { panicRequired: false, fireRated: true, accessibleRoute: true } },
  Restroom: { lock: { id: 'SAR_8200_MortiseLock_LNL', params: { function: '8265' } }, exit: null, closer: true, kickPlate: true, threshold: false, occupancy: { panicRequired: false, fireRated: false, accessibleRoute: true } },
  Passage: { lock: { id: 'SAR_10X_CylLock_LL', params: { function: '10U15' } }, exit: null, closer: false, kickPlate: false, threshold: false, occupancy: { panicRequired: false, fireRated: false, accessibleRoute: true } },
  Storefront: {},
};

export function defaultSpec(type: OpeningType = 'Interior office'): OpeningSpec {
  return {
    name: `${type} opening`, type, nominalWidth: 36, nominalHeight: 84, doorThickness: 1.75, doorMaterial: 'Hollow metal',
    jambDepth: 5.75, wallThickness: 4.875, showWall: true,
    hingeId: 'MCK_TA2714_Hinge', hingeParams: { size: '4-1/2 x 4-1/2' },
    lock: null, exit: null, closer: false, kickPlate: false, threshold: false, finish: 'US26D / 626 Satin Chrome',
    occupancy: { panicRequired: false, fireRated: false, accessibleRoute: true },
    ...PRESETS[type],
  } as OpeningSpec;
}

export interface Assembly {
  spec: OpeningSpec;
  root: THREE.Group;          // world: x=0 hinge rabbet, y=0 floor, z=0 stop face
  frame: THREE.Object3D;
  doorPivot: THREE.Group;     // rotates about the hinge pin
  doorSlab: THREE.Object3D;
  parts: { def: string; built: BuiltPart; params: Params; role: string }[];
  dims: { Wo: number; Ho: number; W: number; H: number; T: number; undercut: number; pinX: number; pinZ: number; strikeCL: number };
  setAngle: (deg: number) => void;
  angle: number;
  actuate: (action: 'lever' | 'push' | 'deadbolt', t: number) => void;
  notes: string[];
  /** Products shown as placeholders because no Blender model exists for them yet. */
  placeholders: string[];
}

function build(id: string, over: Params) {
  const def = getPart(id);
  if (!def) throw new Error(`Part ${id} is not in the library`);
  const params = defaults(def, over);
  const built = def.build(params);
  built.root.userData.partId = id;
  built.root.traverse((o) => { if (!o.userData.partId) o.userData.partId = id; });
  return { def, params, built };
}

export function buildOpening(spec: OpeningSpec, models: ModelSet = {}): Assembly {
  const notes: string[] = [];
  if (spec.type === 'Storefront') notes.push('Storefront (aluminum) framing is not in the library yet; showing a hollow metal frame.');
  const Wo = spec.nominalWidth, Ho = spec.nominalHeight, T = spec.doorThickness;
  const g = RULES.edgeGap.v;
  const thr = spec.threshold ? 0.5 : 0;
  const undercut = spec.threshold ? thr + RULES.clearAboveThreshold.v : RULES.undercutNoThreshold.v;
  const W = Wo - 2 * g, H = Ho - RULES.topGap.v - undercut;
  const root = new THREE.Group(); root.name = spec.name;
  const parts: Assembly['parts'] = [];
  const add = (id: string, over: Params, role: string) => { const r = build(id, { finish: spec.finish, ...over }); parts.push({ def: id, built: r.built, params: r.params, role }); r.built.root.userData.role = role; return r; };

  // frame
  const fr = add('GEN_HM_Frame_DoubleRabbet', { width: Wo, height: Ho, depth: spec.jambDepth }, 'frame');
  const frame = fr.built.root; root.add(frame);

  // door + pivot at the hinge pin
  const hDef = getPart(spec.hingeId)!;
  const hParams = defaults(hDef, spec.hingeParams);
  const hSize = String(hParams.size);
  const hs = HINGE_SIZES[hSize] ?? { h: 4.5, w: 4.5 };
  const hw = hs.w, hh = hs.h;
  const pinX = g / 2, pinZ = RULES.hingeBackset.v + hw / 2;
  const doorPivot = new THREE.Group(); doorPivot.name = 'door_pivot';
  doorPivot.position.set(inch(pinX), 0, inch(pinZ));
  root.add(doorPivot);
  const doorLocal = new THREE.Group(); doorLocal.name = 'door_local';
  doorLocal.position.set(inch(g - pinX), inch(undercut), inch(T / 2 - pinZ));
  doorPivot.add(doorLocal);
  const dr = add('GEN_Flush_Door', { width: W, height: H, thickness: T, material: spec.doorMaterial }, 'door');
  doorLocal.add(dr.built.root);

  // hinges
  const n = hingeCount(H);
  const top = Ho - RULES.topHingeFromRabbet.v - hh / 2;
  const bot = RULES.bottomHingeFromFloor.v + hh / 2;
  for (let i = 0; i < n; i++) {
    const yc = n === 1 ? top : top - ((top - bot) * i) / (n - 1);
    const hr = add(spec.hingeId, spec.hingeParams, `hinge${i + 1}`);
    let hRoot = hr.built.root;
    let leafName = 'leaf_door';
    if (models.hinge && hs.w === 4.5 && hs.h === 4.5) {
      // Blender hinge (hinge-creator): modeled open 180°, pin = local Y. Fold the door leaf onto the frame leaf.
      const m = cl(models.hinge); m.name = `hinge${i + 1}_blender`;
      tagPart(m, models.hinge.manifest.job?.part_number ? 'MCK_TA2714_Hinge' : spec.hingeId, `hinge${i + 1}`);
      m.userData.manifest = models.hinge.manifest;
      m.userData.noClash = true; // mortised into door and frame by design; leaves checked by the model validator
      m.rotation.y = Math.PI / 2;
      const dl = m.getObjectByName(nn('Door Leaf'))!;
      const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI);
      dl.quaternion.premultiply(q); dl.position.applyQuaternion(q); dl.userData.noClash = true;
      hr.built.root = m; parts[parts.length - 1].built = { root: m, anchors: {} };
      hRoot = m; leafName = nn('Door Leaf');
    }
    hRoot.position.set(inch(pinX), inch(yc), inch(pinZ));
    root.add(hRoot);
    hRoot.updateMatrixWorld(true);
    const leaf = hRoot.getObjectByName(leafName);
    if (leaf) { doorPivot.updateMatrixWorld(true); doorPivot.attach(leaf); leaf.userData.partId = spec.hingeId; leaf.userData.role = `hinge${i + 1}`; }
  }

  const strikeCL = RULES.strikeCL.v;
  // lock + strike
  if (spec.lock) {
    const lr = add(spec.lock.id, { ...spec.lock.params, doorT: T }, 'lock');
    lr.built.root.position.set(inch(W), inch(strikeCL - undercut), 0);
    doorLocal.add(lr.built.root);
    if (models.lever && String(spec.lock.params.lever ?? 'L') === 'L') swapLeverTrim(lr.built.root, models.lever);
    const lm = models.locks?.[String(spec.lock.params.function ?? '')];
    if (lm) {
      const strike = placeLockModel(lr, lm, T, strikeCL - undercut);
      root.updateMatrixWorld(true);
      const sg = new THREE.Group(); sg.name = 'strike_blender'; tagPart(sg, spec.lock.id, 'strike'); sg.userData.manifest = lm.manifest; sg.userData.noClash = true;
      root.add(sg); for (const o of strike) sg.attach(o);
      parts.push({ def: spec.lock.id, built: { root: sg, anchors: {} }, params: {}, role: 'strike' });
      notes.push(`Lock shown from the Blender ${lm.manifest.part_number || lm.name} model (${lm.manifest.family === 'lock_10x' ? 'cylindrical' : 'mortise'}-lockbody-creator), strike centerline at ${fmt(strikeCL)} AFF; parts checked against ${lm.manifest.family === 'lock_10x' ? 'A8287' : 'A4741'}.`);
    } else {
      if (spec.lock.id.startsWith('SAR_')) notes.push(`Lock ${String(spec.lock.params.function ?? '')} is the placeholder shape: no Blender model for this function yet.`);
      const sr = add('GEN_ASA_Strike_4-7-8', {}, 'strike');
      sr.built.root.position.set(inch(Wo), inch(strikeCL), 0);
      sr.built.root.scale.x = -1;
      root.add(sr.built.root);
    }
  }
  // exit device + rim strike
  if (spec.exit) {
    const er = add(spec.exit.id, { ...spec.exit.params, doorW: W }, 'exit');
    er.built.root.position.set(inch(W), inch(RULES.exitCL.v - undercut), inch(-T / 2));
    doorLocal.add(er.built.root);
    // PE80 functions ("PE8804 ...") use the PE8800 device + P704 WE trim; 80 Series functions use the 8800 device
    const isPE = String(spec.exit.params.function ?? '').startsWith('PE');
    const exitModel = isPE ? models.exitPE : models.exit;
    const trimModel = isPE ? models.exitTrim : undefined;
    if (exitModel) {
      // Blender exit device (exit-device-creator). Built RHR; this door is hinged at x=0 with the push side at -z,
      // which is the mirror hand, so the model is mirrored in z. x=0 = chassis centreline (backset from lock edge),
      // z=0 = latch centreline, device projects from the inside face.
      const man = exitModel.manifest as { model?: string } & typeof exitModel.manifest;
      const model = String(man.model ?? '');
      const backset = /89|83|87|86|84/.test(model) ? 2.75 : /85/.test(model) ? 1.0 : 2.25;
      const latchAFF = model.startsWith('PE') || model.startsWith('NB-PE') ? 39.625 : 41.0;
      const m = cl(exitModel); tagPart(m, spec.exit.id, 'exit');
      m.userData.manifest = exitModel.manifest; m.userData.noClash = true;
      m.scale.z = -1; m.position.set(inch(W - backset), inch(latchAFF - undercut), inch(-T / 2));
      doorLocal.remove(er.built.root); doorLocal.add(m);
      const em = exitModel.manifest;
      parts[parts.length - 1].built = { root: m, anchors: {}, actuate: (a: string, t: number) => { if (a === 'push') { applyMotion(m, em, 'push', t * 0.5); applyMotion(m, em, 'latch', t * 0.75); } } } as BuiltPart;
      notes.push(`Exit device shown from the Blender ${model} model (exit-device-creator), mirrored for this hand. Latch centreline ${latchAFF}" AFF (${model.startsWith('PE') ? 'PE80 catalog AADSS1234160 p.15, 39-5/8' : 'ASSUMPTION for 80 Series rim'}).`);
      const fnCode = String(spec.exit.params.function ?? '');
      if (trimModel && /^\d{2}10\b/.test(fnCode)) notes.push(`${fnCode.split(' ')[0]} is exit only: no outside trim.`);
      if (!trimModel && !/^\d{2}10\b/.test(fnCode)) notes.push(isPE ? 'Outside trim not shown: the P704 WE trim model did not load.' : 'Outside trim not shown: 80 Series outside trim (ETL) is not modeled yet; the P704 WE trim is for the PE80 device.');
      if (trimModel && !/^\d{2}10\b/.test(fnCode)) {
        const t = cl(trimModel); tagPart(t, 'SAR_P704_WE', 'exit trim'); t.userData.manifest = trimModel.manifest; t.userData.noClash = true;
        t.scale.z = -1; t.position.set(inch(W - backset), inch(latchAFF - undercut), inch(T / 2));
        doorLocal.add(t);
        const tm = trimModel.manifest;
        parts.push({ def: 'SAR_P704_WE', built: { root: t, anchors: {}, actuate: (a: string, k: number) => { if (a === 'lever') applyMotion(t, tm, 'lever', k * 45); } } as BuiltPart, params: {}, role: 'exit trim' });
      }
    }
    if (!(isPE && exitModel)) {          // the PE8800 v02 model carries its own 649 strike (template MEDT38)
      const S = 0.625;
      const rs = add('SAR_80_RimStrike', {}, 'rim strike');
      rs.built.root.position.set(inch(Wo - S), inch(RULES.exitCL.v), 0);
      root.add(rs.built.root);
    }
  }
  // kick plate
  if (spec.kickPlate) {
    const kr = add('ROC_K1050_KickPlate', { width: W - RULES.kickWidthLess.v }, 'kick plate');
    kr.built.root.position.set(inch(W / 2), 0, inch(-T / 2));
    doorLocal.add(kr.built.root);
    if (models.kick) {
      // Blender plate is built at its ordered size; scale only the width to this door (plate is uniform)
      const m = cl(models.kick); tagPart(m, 'ROC_K1050_KickPlate', 'kick plate');
      const w0 = Number(models.kick.manifest.job?.width ?? W - 2);
      m.scale.x = (W - RULES.kickWidthLess.v) / w0;
      m.rotation.y = Math.PI; m.position.copy(kr.built.root.position);
      doorLocal.remove(kr.built.root); doorLocal.add(m); parts[parts.length - 1].built = { root: m, anchors: {} };
      notes.push(`Kick plate shown from the Blender ${models.kick.manifest.part_number} model, sized to this door.`);
    }
  }
  // threshold
  if (spec.threshold) {
    const tr = add('PEM_171A_Threshold', { length: Wo }, 'threshold');
    tr.built.root.position.set(inch(Wo / 2), 0, inch(T / 2));
    root.add(tr.built.root);
    if (models.threshold) {
      // the threshold is a straight extrusion: the Blender model is cut to this opening's length
      const m = cl(models.threshold); tagPart(m, 'PEM_171A_Threshold', 'threshold');
      const l0 = Number(models.threshold.manifest.job?.length ?? Wo);
      m.scale.x = Wo / l0;
      m.userData.bevelSlope = models.threshold.manifest.bevel_slope ?? 0.5;
      m.position.copy(tr.built.root.position); root.remove(tr.built.root); root.add(m); parts[parts.length - 1].built = { root: m, anchors: {} };
      if (l0 !== Wo) notes.push(`Threshold shown from the Blender ${models.threshold.manifest.part_number} model, cut to ${fmt(Wo)}.`);
    }
  }
  // closer (parallel arm on push side, top rail)
  let solveCloser: ((a: number) => void) | null = null;
  const closerPick = spec.closerModel ?? '351 CPS';
  const closerModel = models.closers?.[closerPick] ?? (closerPick === '351 CPS' ? models.closer : undefined);
  if (spec.closer && closerModel) {
    // Blender closer (351 / 281 CPS, closer skills). Origin = hinge centerline, top of door, push face.
    const man = closerModel.manifest;
    const door = cl(closerModel); door.name = 'closer_door'; tagPart(door, 'SAR_351_Closer_PA', 'closer');
    notes.push(`Closer shown from the Blender ${man.part_number || closerModel.name} model.`);
    door.position.set(inch(pinX - g), inch(H), inch(-T / 2));
    doorLocal.add(door);
    const frameSide = cl(closerModel); frameSide.name = 'closer_linkage'; tagPart(frameSide, 'SAR_351_Closer_PA', 'closer');
    const L = man.linkage!;
    const keep = new Set([L.main, L.fore, ...L.frame_parts].map(nn));
    for (const o of [...door.children]) if (keep.has(o.name)) door.remove(o);
    for (const o of [...frameSide.children]) if (!keep.has(o.name)) frameSide.remove(o);
    root.add(frameSide);
    parts.push({ def: 'SAR_351_Closer_PA', built: { root: door, anchors: {} }, params: {}, role: 'closer' });
    door.userData.manifest = man;
    const pose0 = new THREE.Matrix4();
    solveCloser = () => {
      root.updateMatrixWorld(true);
      if (!frameSide.userData.placed) { door.updateMatrixWorld(true); pose0.copy(root.matrixWorld).invert().multiply(door.matrixWorld); frameSide.matrix.copy(pose0); frameSide.matrix.decompose(frameSide.position, frameSide.quaternion, frameSide.scale); frameSide.userData.placed = true; root.updateMatrixWorld(true); }
      const sW = door.localToWorld(b2t([L.S[0], L.S[1], 0]));
      const sL = frameSide.worldToLocal(sW);
      poseCloser(frameSide, man, 0, [0, 0], [sL.x / 0.0254, -sL.z / 0.0254]);
    };
  } else if (spec.closer) {
    const cr = add('SAR_351_Closer_PA', {}, 'closer');
    const S = 0.625;
    const soffitY = Ho - S;
    const pinionY = soffitY - 0.95;
    const croot = cr.built.root;
    croot.position.set(inch(RULES.closerPinionX.v), inch(pinionY - undercut), inch(-T / 2));
    doorLocal.add(croot);
    // move linkage to world so it can be solved between door and frame
    const main = croot.getObjectByName('main_arm')!, fore = croot.getObjectByName('forearm')!, shoe = croot.getObjectByName('shoe')!;
    const link = new THREE.Group(); link.name = 'closer_linkage'; link.userData.partId = cr.def.id; link.userData.role = 'closer';
    root.add(link);
    [main, fore, shoe].forEach((o) => { link.add(o); o.userData.partId = cr.def.id; o.userData.role = 'closer'; });
    const shoeW = new THREE.Vector3(inch(RULES.closerShoeX.v), inch(pinionY), inch(-1.0));
    shoe.position.copy(shoeW);
    const pinionLocal = new THREE.Vector3(0, 0, inch(-C351.bodyD / 2));
    solveCloser = () => {
      root.updateMatrixWorld(true);
      const Pw = croot.localToWorld(pinionLocal.clone());
      const P = root.worldToLocal(Pw);
      const a = inch(C351.mainArm), b = inch(C351.foreArm);
      const dx = shoeW.x - P.x, dz = shoeW.z - P.z;
      let d = Math.hypot(dx, dz);
      const dd = Math.min(Math.max(d, Math.abs(a - b) + 1e-6), a + b - 1e-6);
      const ex = dx / d, ez = dz / d; d = dd;
      const l = (a * a - b * b + d * d) / (2 * d);
      const hgt = Math.sqrt(Math.max(0, a * a - l * l));
      const mx = P.x + ex * l, mz = P.z + ez * l;
      const c1 = new THREE.Vector3(mx - ez * hgt, 0, mz + ex * hgt);
      const c2 = new THREE.Vector3(mx + ez * hgt, 0, mz - ex * hgt);
      const E = c1.z < c2.z ? c1 : c2; // elbow away from the door (push side, -z)
      main.position.set(P.x, inch(pinionY + C351.armDrop), P.z);
      main.rotation.y = Math.atan2(-(E.z - P.z), E.x - P.x);
      fore.position.set(E.x, inch(pinionY + C351.armDrop), E.z);
      fore.rotation.y = Math.atan2(-(shoeW.z - E.z), shoeW.x - E.x);
    };
  }

  // partition (wall) the frame wraps
  if (spec.showWall) {
    const prof = frameProfile({ gauge: 0.053, face: 2, stop: 0.625, rabbet: 1.9375, depth: spec.jambDepth, backbend: 0.5 });
    void prof;
    const R = 1.9375, D = spec.jambDepth;
    const zc = R - D / 2; // wall centered in jamb depth
    const wt = spec.wallThickness, z0 = zc - wt / 2, z1 = zc + wt / 2;
    const ext = 24, F = 2;
    const wall = new THREE.Group(); wall.name = 'partition'; wall.userData.role = 'partition';
    wall.add(boxMM('wall_hinge_side', -F + 0.6 - ext, -F + 0.6, 0, Ho + F + 12, z0, z1, 'gyp'));
    wall.add(boxMM('wall_strike_side', Wo + F - 0.6, Wo + F - 0.6 + ext, 0, Ho + F + 12, z0, z1, 'gyp'));
    wall.add(boxMM('wall_header', -F + 0.6, Wo + F - 0.6, Ho + F - 0.6, Ho + F + 12, z0, z1, 'gyp'));
    wall.traverse((o) => { o.userData.partition = true; });
    root.add(wall);
  }

  // Blender models only: anything that is not from a Blender model is a placeholder (translucent + labelled)
  const placeholders = markPlaceholders(root);
  if (placeholders.length) notes.unshift(`PLACEHOLDER (no Blender model yet): ${placeholders.join(', ')}. Shown translucent; not built to manufacturer data.`);

  const asm: Assembly = {
    spec, root, frame, doorPivot, doorSlab: dr.built.root.getObjectByName('slab')!, parts, placeholders,
    dims: { Wo, Ho, W, H, T, undercut, pinX, pinZ, strikeCL }, angle: 0, notes,
    setAngle: (deg) => {
      asm.angle = deg;
      doorPivot.rotation.y = -THREE.MathUtils.degToRad(deg);
      solveCloser?.(deg);
      root.updateMatrixWorld(true);
    },
    actuate: (action, t) => {
      for (const p of parts) {
        if (action === 'lever' && p.role === 'lock') p.built.actuate?.('lever', t);
        if (action === 'deadbolt' && p.role === 'lock') p.built.actuate?.('deadbolt', t);
        if (action === 'push' && p.role === 'exit') p.built.actuate?.('push', t);
        if (action === 'lever' && p.role === 'exit trim') p.built.actuate?.('lever', t);
      }
    },
  };
  asm.setAngle(0);
  return asm;
}

export const inchesOf = toInch;

/** Every mesh not from a Blender model gets the placeholder look; one label per product. Returns the products. */
function markPlaceholders(root: THREE.Object3D): string[] {
  root.updateMatrixWorld(true);
  const byRole = new Map<string, { top: THREE.Object3D; box: THREE.Box3 }>();
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || m.userData.blender || m.userData.partition) return;
    let top: THREE.Object3D | null = null; let x: THREE.Object3D | null = m;
    while (x) { if (x.userData.role) { top = x; break; } x = x.parent; }
    const role = String(top?.userData.role ?? 'part');
    m.material = PLACEHOLDER_MAT; m.userData.placeholder = true;
    const key = roleName(role);
    const e = byRole.get(key) ?? { top: top ?? root, box: new THREE.Box3() };
    e.box.expandByObject(m); byRole.set(key, e);
  });
  for (const [name, e] of byRole) {
    const lb = placeholderLabel(`PLACEHOLDER: ${name} (no Blender model)`); if (!lb) continue;
    const c = e.box.getCenter(new THREE.Vector3()); if (name !== 'Door') c.y = e.box.max.y + 0.03;   // door label mid-door, clear of the frame's
    e.top.add(lb); lb.position.copy(e.top.worldToLocal(c));
  }
  return [...byRole.keys()];
}

const fmt = (v: number) => `${Math.round(v * 1000) / 1000}"`;
/** Placeholder lock pieces that the Blender lock model replaces (the trim stays unless the model has its own). */
const LOCK_BODY_PIECES = ['front', 'case', 'latch_assy', 'aux_deadlatch', 'hub', 'spindle', 'cylinder_assy', 'thumbturn', 'deadbolt', 'faceplate', 'chassis', 'latch_tube', 'cylinder_face', 'privacy_button'];

/**
 * Put a lock-body skill model (Blender, RH: lock edge -X, outside face y=0, spindle at the origin) into a placeholder
 * lock's frame (lock edge face x=0, +x toward the strike, spindle at x=-backset, outside = push side -z): a half turn
 * about the vertical axis, so the hand is unchanged. The lock is raised so the model's strike centreline sits at
 * `strikeY` (DHI 40-5/16" AFF to strike centreline). Returns the strike parts, which belong on the frame.
 */
function placeLockModel(lr: { built: BuiltPart }, lm: LoadedModel, T: number, strikeY: number): THREE.Object3D[] {
  const lockRoot = lr.built.root;
  const man = lm.manifest as typeof lm.manifest & { trim?: { outside: boolean; inside: boolean }; kind?: string };
  for (const n of LOCK_BODY_PIECES) { const o = lockRoot.getObjectByName(n); o?.parent?.remove(o); }
  const ownTrim = man.family === 'lock_10x' && man.kind === 'set';
  if (ownTrim || man.trim?.outside === false) { const o = lockRoot.getObjectByName('trim_push'); o?.parent?.remove(o); }
  if (ownTrim || man.trim?.inside === false) { const o = lockRoot.getObjectByName('trim_pull'); o?.parent?.remove(o); }
  const m = cl(lm); m.name = `${lm.name}_blender`; tagPart(m, String(lockRoot.userData.partId ?? ''), 'lock');
  m.userData.manifest = lm.manifest; m.userData.noClash = true;
  const holder = new THREE.Group(); holder.name = 'lock_blender';
  holder.rotation.y = Math.PI; holder.position.set(inch(-2.75), 0, inch(-T / 2));
  holder.add(m); lockRoot.add(holder);
  const strike: THREE.Object3D[] = [];
  m.traverse((o) => { if (/^Strike_(Plate|Screw)/.test(o.name)) strike.push(o); });
  const sp = m.getObjectByName('Strike_Plate');
  const sy = sp ? new THREE.Box3().setFromObject(sp).getCenter(new THREE.Vector3()).y : 0;   // strike centreline above the spindle
  lockRoot.position.y = inch(strikeY) - sy;
  const prev = lr.built.actuate;
  const rng = (k: string, d: number) => { const mo = man.motions?.[k]; return (mo?.range_deg ?? mo?.range_in ?? [0, d])[1]; };
  lr.built.actuate = (a: string, t: number) => {
    prev?.(a as never, t);
    if (a === 'lever') { applyMotion(m, man, 'lever', t * rng('lever', 30)); applyMotion(m, man, 'latch', t * rng('latch', 0.75)); }
  };
  return strike;
}

/** Replace the placeholder rose + lever of a lock with the Blender L lever / LN rose (lever-creator). */
function swapLeverTrim(lockRoot: THREE.Object3D, lever: LoadedModel) {
  for (const side of ['trim_pull', 'trim_push'] as const) {
    const g = lockRoot.getObjectByName(side); if (!g) continue;
    const lv = g.getObjectByName(`${side}_lever`)!;
    const rose = g.getObjectByName(`${side}_rose`)!;
    const mir = side === 'trim_push' ? -1 : 1;
    const m = cl(lever);
    const R = m.getObjectByName('Rose')!, Lv = m.getObjectByName('Lever')!, Sp = m.getObjectByName('Spindle')!;
    const roseHolder = new THREE.Group(); roseHolder.scale.z = mir; R.name = `${side}_rose`; roseHolder.add(R);
    const levHolder = new THREE.Group(); levHolder.scale.z = mir; Lv.name = `${side}_lever_blender`; levHolder.add(Lv); if (mir > 0) levHolder.add(Sp);
    g.remove(rose); lv.clear(); lv.add(levHolder); g.add(roseHolder);
    g.userData.manifest = lever.manifest;
  }
}
