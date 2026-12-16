import * as THREE from 'three';
import type { Manifest } from './types';
import { applyMortise } from './mortise';
/** glTF loader turns spaces into underscores in node names. */
export const nn = (s: string) => THREE.PropertyBinding.sanitizeNodeName(s);

// ---------- exploded view & motions ----------
const IN = 0.0254;
/** Blender inch vector -> three meters */
export const b2t = (v: number[]) => new THREE.Vector3(v[0] * IN, v[2] * IN, -v[1] * IN);

export function explode(scene: THREE.Object3D, t: number) {
  const show = scene.getObjectByName('__showcase'); if (show) show.visible = t <= 0.001;   // exploded: hardware only
  scene.traverse((o) => {
    const e = o.userData.obm_explode as number[] | undefined;
    if (!e || !o.userData.basePos) return;
    o.position.copy(o.userData.basePos).addScaledVector(b2t(e), t);
  });
}

export function components(scene: THREE.Object3D) {
  const rows = new Map<string, { item: string; component: string; names: string[] }>();
  scene.traverse((o) => {
    const c = o.userData.obm_component as string | undefined; if (!c) return;
    const k = `${o.userData.obm_item}|${c}`;
    if (!rows.has(k)) rows.set(k, { item: String(o.userData.obm_item ?? ''), component: c, names: [] });
    rows.get(k)!.names.push(o.name);
  });
  return [...rows.values()].sort((a, b) => a.item.localeCompare(b.item, undefined, { numeric: true }));
}

/** Put every working part where `values` says (motion name -> manifest units; CLOSER key = closer door angle).
 *  Explode is reset first: moving parts pose from their base. The viewer and the Inspector's animation check
 *  (src/validate/attach.ts, check 16) both pose models through this one function. */
export function poseAll(scene: THREE.Object3D, manifest: Manifest, values: Record<string, number>, closerKey = '__closer') {
  explode(scene, 0);
  for (const [k, v] of Object.entries(values)) {
    if (k === closerKey) poseCloser(scene, manifest, v); else applyMotion(scene, manifest, k, v);
  }
}

/** Rotate all nodes tagged with a motion (hinge swing, lever) about the manifest axis. */
export function applyMotion(scene: THREE.Object3D, manifest: Manifest, motion: string, deg: number) {
  const m = manifest.motions?.[motion]; if (!m) return;
  if (m.type === 'mech' && manifest.mech) { applyMortise(scene, manifest.mech, motion, deg); return; }   // mortise lock: one rule moves every part
  const axis = b2t(m.axis).normalize();
  if (m.type === 'pose' && manifest.poses) {   // interpolate the skill's solved placements
    const P = manifest.poses; const d = P.deg;
    let i = 0; while (i < d.length - 2 && d[i + 1] <= deg) i++;
    const f = d.length > 1 ? Math.max(0, Math.min(1, (deg - d[i]) / (d[i + 1] - d[i]))) : 0;
    const byName = new Map(Object.entries(P.parts).map(([k, v]) => [nn(k), v]));
    scene.traverse((o) => {
      const t = byName.get(o.name); if (!t || !o.userData.basePos) return;
      const a = t[i], b = t[Math.min(i + 1, t.length - 1)];
      const L = a.map((x, k) => x + (b[k] - x) * f);
      o.position.copy(b2t([L[0], L[1], L[2]]));
      o.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), L[3]);
    });
    return;
  }
  if (m.type === 'translate') {   // deg is inches of travel here (push pad stroke, latch retraction)
    scene.traverse((o) => {
      if (o.userData.obm_moving !== motion || !o.userData.basePos) return;
      o.position.copy(o.userData.basePos as THREE.Vector3).addScaledVector(axis, deg * IN);
    });
    return;
  }
  const origin = b2t(m.origin ?? [0, 0, 0]);
  let sign = 1;
  if (motion === 'swing') sign = -1;
  if (motion === 'lever') sign = leverSign(scene, origin, axis);   // levers always turn DOWN (person, 12/14)
  const q = new THREE.Quaternion().setFromAxisAngle(axis, THREE.MathUtils.degToRad(deg) * sign);
  scene.traverse((o) => {
    if (o.userData.obm_moving !== motion || !o.userData.basePos) return;
    const p = (o.userData.basePos as THREE.Vector3).clone().sub(origin).applyQuaternion(q).add(origin);
    o.position.copy(p);
    o.quaternion.copy(q).multiply(o.userData.baseQuat);
  });
}

const leverSigns = new WeakMap<THREE.Object3D, number>();
/** +1 or -1 so a positive lever angle moves the lever's handle down, whichever hand it points to.
 * Measured once per scene from the lever parts at rest (basePos/baseQuat). */
export function leverSign(scene: THREE.Object3D, origin: THREE.Vector3, axis: THREE.Vector3): number {
  const known = leverSigns.get(scene); if (known !== undefined) return known;
  const c = new THREE.Vector3(); let n = 0;
  scene.traverse((o) => {
    if (o.userData.obm_moving !== 'lever' || !o.userData.basePos) return;
    const mesh = o as THREE.Mesh; const pos = new THREE.Vector3();
    if (mesh.geometry) {
      mesh.geometry.computeBoundingBox();
      mesh.geometry.boundingBox!.getCenter(pos);
      pos.applyQuaternion(o.userData.baseQuat ?? new THREE.Quaternion()).add(o.userData.basePos);
    } else pos.copy(o.userData.basePos);
    c.add(pos); n++;
  });
  if (!n) return 1;
  const tip = c.divideScalar(n).sub(origin);
  const after = tip.clone().applyAxisAngle(axis, 0.1);
  const s = after.y <= tip.y ? 1 : -1;            // three.js Y is up
  leverSigns.set(scene, s);
  return s;
}

/** Parallel-arm linkage (build-closer-model skill): solve the elbow by two-circle intersection in Blender XY. */
export function elbow(S: [number, number], F: [number, number], L1: number, L2: number, sign: number): [number, number] {
  const dx = F[0] - S[0], dy = F[1] - S[1]; const d0 = Math.hypot(dx, dy);
  const d = Math.min(Math.max(d0, Math.abs(L1 - L2) + 1e-4), L1 + L2 - 0.02);
  const a = (L1 * L1 - L2 * L2 + d * d) / (2 * d), h = Math.sqrt(Math.max(0, L1 * L1 - a * a));
  const ex = dx / d0, ey = dy / d0, mx = S[0] + ex * a, my = S[1] + ey * a;
  return [mx - sign * ey * h, my + sign * ex * h];
}

/**
 * Pose the closer for a door angle. Standalone (the Library view): the frame side stays put and the door, with
 * the closer body on it and the generic showcase door (addShowcase), swings about the hinge pin H (Blender XY);
 * the arms are re-solved. Inside an opening the door is posed by the assembly: pass the spindle position already
 * transformed (sOverride) and only the arms move.
 */
export function poseCloser(scene: THREE.Object3D, man: Manifest, deg: number, H: [number, number] = SHOWCASE_PIN, sOverride?: [number, number]) {
  const L = man.linkage; if (!L) return;
  const th = THREE.MathUtils.degToRad(deg);
  // the door opens away from the frame stop: -th about +Z in Blender (the frame side's relative motion was +th)
  const rot = (p: [number, number]): [number, number] => { const x = p[0] - H[0], y = p[1] - H[1]; return [H[0] + x * Math.cos(-th) - y * Math.sin(-th), H[1] + x * Math.sin(-th) + y * Math.cos(-th)]; };
  const S = sOverride ?? rot(L.S);
  const Fp = L.F;
  const E = elbow(S, Fp, L.L1, L.L2, L.sign);
  const qDoor = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -th);
  const Ht = b2t([H[0], H[1], 0]);
  const arms = new Set([nn(L.main), nn(L.fore)]);
  // Hidden parts of the closer body (x-ray): the spindle and pinion turn with the main arm relative to the body,
  // the piston (rack) slides toward the spring end by pitch radius x spindle turn and the spring shortens by the
  // same amount. Pitch radius 0.3": ASSUMPTION (Sargent does not publish the casting; the pinion is modeled 0.34").
  const E0 = elbow(L.S, Fp, L.L1, L.L2, L.sign);
  const rel0 = Math.atan2(E0[1] - L.S[1], E0[0] - L.S[0]);
  const turn = Math.atan2(E[1] - S[1], E[0] - S[0]) + th - rel0;
  const wrap = Math.atan2(Math.sin(turn), Math.cos(turn));
  const travel = PINION_PITCH_R * Math.abs(wrap) * IN;
  const S0 = b2t([L.S[0], L.S[1], 0]);
  const qTurn = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), wrap);
  const inner = (o: THREE.Object3D): boolean => {        // door-local pose of the hidden body parts
    const base = o.userData.basePos as THREE.Vector3, bq = (o.userData.baseQuat as THREE.Quaternion) ?? new THREE.Quaternion();
    // a part carried by another (the arm screw is a child of the main arm) already moves with it: posing it again in
    // body coordinates made it float off the arm (person 12/15; Inspector check 16 now catches this)
    if (o.parent?.userData.obm_component) return false;
    if (CLOSER_TURNS.has(o.name)) {
      o.position.copy(base).sub(S0).applyQuaternion(qTurn).add(S0).setY(base.y);
      o.quaternion.copy(qTurn).multiply(bq);
    } else if (o.name === 'Piston') {
      o.position.copy(base); o.position.x -= travel; o.quaternion.copy(bq);
    } else if (o.name === 'Spring' && (o as THREE.Mesh).isMesh) {
      const g = (o as THREE.Mesh).geometry; if (!g.boundingBox) g.computeBoundingBox();
      const len = g.boundingBox!.max.x - g.boundingBox!.min.x;
      const sc = len > 0 ? Math.max(0.3, (len - travel) / len) : 1;
      o.scale.set(sc, 1, 1); o.position.copy(base); o.position.x += g.boundingBox!.min.x * (1 - sc); o.quaternion.copy(bq);
    } else return false;
    return true;
  };
  scene.traverse((o) => {
    if (!o.userData.basePos) return;
    const mv = o.userData.obm_moving;
    if (o.name === nn(L.main)) {
      o.position.copy(b2t([S[0], S[1], 0])).setY(o.userData.basePos.y);
      o.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(E[1] - S[1], E[0] - S[0]));
    } else if (o.name === nn(L.fore)) {
      o.position.copy(b2t([E[0], E[1], 0])).setY(o.userData.basePos.y);
      o.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(Fp[1] - E[1], Fp[0] - E[0]));
    } else if (inner(o)) {
      if (!sOverride) { o.position.sub(Ht).applyQuaternion(qDoor).add(Ht); o.quaternion.premultiply(qDoor); }
    } else if (!sOverride && mv !== 'frame' && (o.userData.obm_showcase === 'door' || (o.userData.obm_component && !o.parent?.userData.obm_component && !arms.has(o.name)))) {
      o.position.copy((o.userData.basePos as THREE.Vector3).clone().sub(Ht).applyQuaternion(qDoor).add(Ht));
      o.quaternion.copy(qDoor).multiply(o.userData.baseQuat ?? new THREE.Quaternion());
    }
  });
}
/** Pitch radius of the closer pinion (inches): ASSUMPTION, see poseCloser. */
export const PINION_PITCH_R = 0.3;
/** Closer body parts that turn with the spindle (names as loaded). */
const CLOSER_TURNS = new Set(['Spindle', 'Pinion', 'Arm_Screw', 'Pinion_Neck']);

/** Hinge pin of the showcase door: on the hinge centerline, behind the pull face (Blender inches). */
export const SHOWCASE_PIN: [number, number] = [0, -2.5];
/** Generic door and frame, only to showcase the closer's movement (person, 12/14). Not a product: no part
 * metadata, so it is never listed, exploded, exported or checked. Door 36" wide x 1-3/4", top 30" shown;
 * frame head, hinge and strike jambs, and the stop on the push side (its edge at the top of the frame-side parts). */
export function addShowcase(scene: THREE.Object3D, man: Manifest): THREE.Group | null {
  if (!man.linkage) return null;
  scene.getObjectByName('__showcase')?.removeFromParent();
  const frame = new Set(man.linkage.frame_parts.map(nn));
  let stopZ = -0.5;                                  // stop edge: just above the highest frame-side part
  const bb = new THREE.Box3();
  scene.updateMatrixWorld(true);
  scene.traverse((o) => { if (frame.has(o.name)) bb.expandByObject(o); });
  if (!bb.isEmpty()) stopZ = Math.min(-0.25, scene.worldToLocal(bb.max.clone()).y / IN);
  const g = new THREE.Group(); g.name = '__showcase';
  const doorMat = new THREE.MeshStandardMaterial({ color: 0xb9b2a6, roughness: 0.8, metalness: 0.0, transparent: true, opacity: 0.55 });
  const frameMat = new THREE.MeshStandardMaterial({ color: 0x6d7378, roughness: 0.6, metalness: 0.3 });
  const block = (name: string, x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, m: THREE.Material, door = false) => {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry((x1 - x0) * IN, (z1 - z0) * IN, (y1 - y0) * IN), m);
    mesh.name = name; mesh.position.copy(b2t([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]));
    mesh.userData = { obm_showcase: door ? 'door' : 'frame', basePos: mesh.position.clone(), baseQuat: mesh.quaternion.clone() };
    g.add(mesh); return mesh;
  };
  const W = 36, T = 1.75, SHOWN = 30;
  block('Showcase door', 0.0625, W - 0.0625, -T, 0, -SHOWN, 0, doorMat, true);
  block('Showcase frame head', -2.125, W + 2.125, -T - 0.5, 0.625, 0.125, 2.125, frameMat);
  block('Showcase stop', -2.125, W + 2.125, 0, 0.625, stopZ, 0.125, frameMat);
  block('Showcase hinge jamb', -2.125, -0.125, -T - 0.5, 0.625, -SHOWN, 2.125, frameMat);
  block('Showcase strike jamb', W + 0.125, W + 2.125, -T - 0.5, 0.625, -SHOWN, 2.125, frameMat);
  scene.add(g);
  return g;
}
