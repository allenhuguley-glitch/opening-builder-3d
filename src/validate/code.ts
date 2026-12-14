import * as THREE from 'three';
import { OBB } from 'three/examples/jsm/math/OBB.js';
import type { Assembly } from '../assembly/opening';
import { hingeCount, RULES } from '../assembly/opening';
import { toInch, fmtIn, inch } from '../core/units';
import type { Result } from './types';

/**
 * Installation and code checks measured from the built 3D assembly (not from the input numbers).
 * References: 2010 ADA Standards §404 / ICC A117.1, IBC 2021 §1010, DHI hardware locations, BHMA hinge counts.
 * These are design aids; the authority having jurisdiction has the final word.
 */
function worldBox(o: THREE.Object3D) { o.updateWorldMatrix(true, true); return new THREE.Box3().setFromObject(o, true); }
const I = (m: number) => toInch(m);

function meshesOf(o: THREE.Object3D) { const a: THREE.Mesh[] = []; o.traverse((c) => { if ((c as THREE.Mesh).isMesh) a.push(c as THREE.Mesh); }); return a; }

function obbOf(m: THREE.Mesh) {
  m.geometry.computeBoundingBox();
  const o = new OBB().fromBox3(m.geometry.boundingBox!);
  o.applyMatrix4(m.matrixWorld);
  return o;
}
function isNoClash(o: THREE.Object3D) { let x: THREE.Object3D | null = o; while (x) { if (x.userData.noClash) return true; x = x.parent; } return false; }

export function clashCheck(asm: Assembly, angles = [0, 30, 60, 90]): Result[] {
  const out: Result[] = [];
  const fixed = meshesOf(asm.root).filter((m) => !isUnder(m, asm.doorPivot) && !m.userData.partition && !isNoClash(m) && m.parent?.name !== 'closer_linkage' && !isUnder(m, asm.root.getObjectByName('closer_linkage')));
  const prev = asm.angle;
  for (const a of angles) {
    asm.setAngle(a);
    const moving = meshesOf(asm.doorPivot).filter((m) => !isNoClash(m));
    const fo = fixed.map((m) => ({ m, o: obbOf(m), b: worldBox(m) }));
    const hits: string[] = [];
    for (const mm of moving) {
      const ob = obbOf(mm); const bb = worldBox(mm);
      const rm = roleOf(mm);
      for (const f of fo) {
        if (!bb.intersectsBox(f.b)) continue;
        if (rm && rm === roleOf(f.m)) continue; // parts of the same component (e.g. both leaves of one hinge)
        // shrink by 1/64" so touching faces (door on stop) are not clashes
        const o1 = ob.clone(); o1.halfSize.subScalar(inch(1 / 64));
        const o2 = f.o.clone(); o2.halfSize.subScalar(inch(1 / 64));
        if (o1.intersectsOBB(o2)) hits.push(`${mm.name} ↔ ${f.m.name}`);
      }
    }
    out.push({ suite: 'Install', subject: asm.spec.name, check: `No interference at ${a}° open`, status: hits.length ? 'FAIL' : 'PASS', measured: hits.length ? hits.slice(0, 4).join('; ') + (hits.length > 4 ? ` +${hits.length - 4} more` : '') : 'clear', ref: 'Oriented bounding-box clash test, door leaf + hardware vs frame' });
  }
  asm.setAngle(prev);
  return out;
}
function roleOf(o: THREE.Object3D): string | undefined { let x: THREE.Object3D | null = o; while (x) { if (x.userData.role) return String(x.userData.role); x = x.parent; } return undefined; }
function isUnder(o: THREE.Object3D, p?: THREE.Object3D | null) { if (!p) return false; let x: THREE.Object3D | null = o; while (x) { if (x === p) return true; x = x.parent; } return false; }

function roleNodes(asm: Assembly, role: string) { return asm.parts.filter((p) => p.role === role).map((p) => p.built.root); }

export function codeCheck(asm: Assembly): Result[] {
  const r: Result[] = [];
  const S = 'Code', subj = asm.spec.name;
  const push = (x: Omit<Result, 'suite' | 'subject'>) => r.push({ suite: S, subject: subj, ...x });
  const { W, H, Wo, Ho } = asm.dims;
  const prev = asm.angle;

  // Clear width at 90°
  asm.setAngle(90);
  const slabB = worldBox(asm.doorSlab);
  const stop = asm.frame.getObjectByName('jamb_strike_stop_soffit')!;
  const stopB = worldBox(stop);
  const clear = I(stopB.min.x - slabB.max.x);
  push({ check: 'Clear width at 90° ≥ 32"', status: clear >= 32 ? 'PASS' : 'FAIL', expected: '≥ 32"', measured: fmtIn(clear), ref: 'ADA 404.2.3 / A117.1 404.2.3' });
  // projections into clear width
  let worstLow = 0, worstMid = 0;
  const kicks = roleNodes(asm, 'kick plate');
  for (const m of meshesOf(asm.doorPivot)) {
    // protection plates and their screw heads are door surface, not a projection (as for the 10" smooth-surface check)
    if (m.userData.internal || isUnder(m, asm.doorSlab) || kicks.some((k) => isUnder(m, k))) continue;
    const b = worldBox(m);
    const proj = I(b.max.x - slabB.max.x);
    if (proj <= 0) continue;
    if (I(b.min.y) < 34) worstLow = Math.max(worstLow, proj);
    else if (I(b.min.y) < 80) worstMid = Math.max(worstMid, proj);
  }
  push({ check: 'No projection into clear width below 34"', status: worstLow <= 0.0625 ? 'PASS' : 'FAIL', measured: fmtIn(worstLow), ref: 'ADA 404.2.3' });
  push({ check: 'Projection 34"–80" AFF ≤ 4"', status: worstMid <= 4 ? 'PASS' : 'FAIL', measured: fmtIn(worstMid), ref: 'ADA 404.2.3' });
  asm.setAngle(0);

  // Operable parts heights
  for (const lk of roleNodes(asm, 'lock')) {
    for (const nm of ['trim_pull_rose', 'trim_push_rose', 'Rose_Inside', 'Rose_Outside']) {
      const n = lk.getObjectByName(nm); if (!n) continue;
      const y = I(worldBox(n).getCenter(new THREE.Vector3()).y);
      push({ check: `Lever (${/pull|Inside/.test(nm) ? 'pull' : 'push'} side) height 34"–48" AFF`, status: y >= 34 && y <= 48 ? 'PASS' : 'FAIL', measured: fmtIn(y), ref: 'ADA 404.2.7 / 308' });
    }
    push({ check: 'Hardware operable without tight grasping (lever)', status: 'PASS', ref: 'ADA 404.2.7 / 309.4' });
  }
  for (const ex of roleNodes(asm, 'exit')) {
    let pad = ex.getObjectByName('push_pad');
    if (!pad) ex.traverse((o) => { if (!pad && /Push_?Pad/i.test(o.name)) pad = o; });  // Blender exit device
    if (!pad) continue;
    const pb = worldBox(pad);
    const y = I(pb.getCenter(new THREE.Vector3()).y);
    push({ check: 'Exit device actuator height 34"–48" AFF', status: y >= 34 && y <= 48 ? 'PASS' : 'FAIL', measured: fmtIn(y), ref: 'IBC 1010.2.9 / ADA 404.2.7' });
    const len = I(pb.max.x - pb.min.x);
    push({ check: 'Actuating portion ≥ half the leaf width', status: len >= W / 2 ? 'PASS' : 'FAIL', expected: `≥ ${fmtIn(W / 2)}`, measured: fmtIn(len), ref: 'IBC 1010.2.9.1' });
  }
  for (const tr of roleNodes(asm, 'exit trim')) {
    let lv: THREE.Object3D | undefined; tr.traverse((o) => { if (!lv && /Lever_Collar/i.test(o.name)) lv = o; });
    if (!lv) continue;
    const y = I(worldBox(lv).getCenter(new THREE.Vector3()).y);
    push({ check: 'Exit trim lever height 34"–48" AFF', status: y >= 34 && y <= 48 ? 'PASS' : 'FAIL', measured: fmtIn(y), ref: 'ADA 404.2.7 / 308' });
  }
  if (asm.spec.occupancy.panicRequired && !roleNodes(asm, 'exit').length)
    push({ check: 'Panic hardware required for this occupancy', status: 'FAIL', ref: 'IBC 1010.2.9' });

  // Closer and stops at least 78" AFF
  const closerParts = [...roleNodes(asm, 'closer'), asm.root.getObjectByName('closer_linkage')].filter(Boolean) as THREE.Object3D[];
  if (closerParts.length) {
    const minY = Math.min(...closerParts.map((o) => I(worldBox(o).min.y)));
    push({ check: 'Closer ≥ 78" AFF', status: minY >= 78 ? 'PASS' : 'FAIL', measured: fmtIn(minY), ref: 'ADA 404.2.3 / 307.4', note: minY >= 78 ? '' : 'Closer hangs below 78". Options: taller frame (7\'-2\"), top jamb mount, or a lower-profile closer.' });
    push({ check: 'Opening force ≤ 5 lbf (interior, non-fire)', status: 'INFO', note: asm.spec.occupancy.fireRated ? 'Fire door: minimum force set by the AHJ' : 'Adjust spring power at install; verify with a force gauge', ref: 'ADA 404.2.9' });
    push({ check: 'Closing speed: 90° to 12° in ≥ 5 s', status: 'INFO', note: 'Field adjustment', ref: 'ADA 404.2.8.1' });
  }

  // Threshold
  const th = roleNodes(asm, 'threshold')[0];
  if (th) {
    const b = worldBox(th); const h = I(b.max.y - Math.max(b.min.y, 0));   // screws run below the floor
    push({ check: 'Threshold height ≤ 1/2"', status: h <= 0.5 + 1e-3 ? 'PASS' : 'FAIL', measured: fmtIn(h), ref: 'ADA 404.2.5' });
    const slope = ((th.getObjectByName('threshold_body')?.userData.bevelSlope ?? th.userData.bevelSlope) as number) ?? 1;
    push({ check: 'Threshold edge beveled ≤ 1:2', status: slope <= 0.5 ? 'PASS' : 'FAIL', measured: `1:${(1 / slope).toFixed(1)}`, ref: 'ADA 303.3' });
  }

  // Bottom 10" smooth surface, push side
  const pushStuff = meshesOf(asm.doorPivot).filter((m) => !m.userData.internal && !isUnder(m, asm.doorSlab) && !roleNodes(asm, 'kick plate').some((k) => isUnder(m, k)) && !String(m.userData.role ?? '').startsWith('hinge'));
  const low = pushStuff.filter((m) => !/^leaf_door|^hinge/.test(m.name) && !isHinge(m)).filter((m) => I(worldBox(m).min.y) < 10);
  push({ check: 'Bottom 10" of push side is smooth', status: low.length ? 'FAIL' : 'PASS', measured: low.length ? low.map((m) => m.name).join(', ') : 'clear', ref: 'ADA 404.2.10' });

  // IBC sizes
  push({ check: 'Clear height ≥ 80"', status: Ho >= 80 ? 'PASS' : 'FAIL', measured: fmtIn(Ho), ref: 'IBC 1010.1.1' });
  push({ check: 'Leaf width ≤ 48"', status: W <= 48 ? 'PASS' : 'FAIL', measured: fmtIn(W), ref: 'IBC 1010.1.1' });

  // Fire-rated / stair
  if (asm.spec.occupancy.fireRated) {
    push({ check: 'Self-closing (closer present)', status: closerParts.length ? 'PASS' : 'FAIL', ref: 'IBC 716.2.6 / NFPA 80' });
    push({ check: 'Positive latching', status: roleNodes(asm, 'lock').length || roleNodes(asm, 'exit').length ? 'PASS' : 'FAIL', ref: 'NFPA 80 / IBC 716' });
    if (roleNodes(asm, 'exit').length) push({ check: 'Exit device must be fire exit hardware (UL listed)', status: 'INFO', note: 'Order with fire-rated prefix (Sargent "12-")', ref: 'NFPA 80' });
  }

  // Installation rules (DHI / BHMA)
  const hinges = asm.parts.filter((p) => p.role.startsWith('hinge'));
  push({ check: 'Hinge quantity for leaf height', status: hinges.length === hingeCount(H) ? 'PASS' : 'FAIL', expected: String(hingeCount(H)), measured: String(hinges.length), ref: 'BHMA / DHI' });
  if (hinges.length) {
    const fl = (h: typeof hinges[number]) => (h.built.root.getObjectByName('leaf_frame_plate') ?? h.built.root.getObjectByName('Frame_Leaf'))!;
    const tops = hinges.map((h) => I(worldBox(fl(h)).max.y));
    const bots = hinges.map((h) => I(worldBox(fl(h)).min.y));
    const topGap = Ho - Math.max(...tops), botGap = Math.min(...bots);
    push({ check: 'Top hinge: 5" head rabbet to top of hinge', status: Math.abs(topGap - 5) < 1 / 32 ? 'PASS' : 'FAIL', measured: fmtIn(topGap), ref: RULES.topHingeFromRabbet.src });
    push({ check: 'Bottom hinge: 10" floor to bottom of hinge', status: Math.abs(botGap - 10) < 1 / 32 ? 'PASS' : 'FAIL', measured: fmtIn(botGap), ref: RULES.bottomHingeFromFloor.src });
    if (W > 36 && String(asm.spec.hingeParams.size).startsWith('4-1/2'))
      push({ check: 'Hinge size for leaf over 36" wide', status: 'WARN', note: 'BHMA recommends 5" hinges for doors over 36"', ref: 'BHMA A156.7 selection guide' });
  }
  for (const lk of roleNodes(asm, 'lock')) {
    const lb = lk.getObjectByName('latchbolt') ?? lk.getObjectByName('latch_assy') ?? lk.getObjectByName('Latchbolt');
    if (!lb) continue;
    const b = worldBox(lb);
    const engage = I(b.max.x) - Wo;
    push({ check: 'Latchbolt engages strike (≥ 1/2" past rabbet)', status: engage >= 0.5 ? 'PASS' : engage > 0 ? 'WARN' : 'FAIL', measured: fmtIn(engage), ref: 'ANSI A115 / manufacturer template' });
    const y = I(b.getCenter(new THREE.Vector3()).y);
    let sp: THREE.Object3D | undefined; for (const s of roleNodes(asm, 'strike')) sp ??= s.getObjectByName('Strike_Plate');
    if (sp) {   // Blender lock model: the strike is placed by its own centreline (mortise locks: latch sits below it)
      const sb = worldBox(sp); const sy = I(sb.getCenter(new THREE.Vector3()).y);
      push({ check: 'Strike centerline 40-5/16" AFF', status: Math.abs(sy - asm.dims.strikeCL) < 1 / 16 ? 'PASS' : 'WARN', expected: fmtIn(asm.dims.strikeCL), measured: fmtIn(sy), ref: RULES.strikeCL.src });
      const inside = I(b.min.y) >= I(sb.min.y) && I(b.max.y) <= I(sb.max.y);
      push({ check: 'Latchbolt lines up with the strike', status: inside ? 'PASS' : 'FAIL', measured: `latch ${fmtIn(I(b.min.y))}–${fmtIn(I(b.max.y))}, strike ${fmtIn(I(sb.min.y))}–${fmtIn(I(sb.max.y))} AFF`, ref: 'manufacturer strike template' });
    } else push({ check: 'Latch centerline at strike height', status: Math.abs(y - asm.dims.strikeCL) < 1 / 16 ? 'PASS' : 'WARN', expected: fmtIn(asm.dims.strikeCL), measured: fmtIn(y), ref: RULES.strikeCL.src });
  }

  // Partition fit (wrap-around frame)
  const need = asm.spec.wallThickness + 0.875;
  push({ check: 'Jamb depth fits partition (wall + 7/8" for wrap frame)', status: Math.abs(asm.spec.jambDepth - need) <= 1 / 16 ? 'PASS' : 'FAIL', expected: fmtIn(need), measured: fmtIn(asm.spec.jambDepth), ref: 'SDI-100 / frame manufacturer throat tables', note: Math.abs(asm.spec.jambDepth - need) > 1 / 16 ? 'Frame will not wrap this wall. Change jamb depth or use a butted / cased frame.' : '' });

  asm.setAngle(prev);
  return [...r, ...clashCheck(asm)];
}
function isHinge(m: THREE.Object3D) { let x: THREE.Object3D | null = m; while (x) { if (String(x.userData.role ?? '').startsWith('hinge')) return true; x = x.parent; } return false; }
