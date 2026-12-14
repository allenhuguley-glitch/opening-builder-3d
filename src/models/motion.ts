import * as THREE from 'three';
import type { Manifest } from './types';
/** glTF loader turns spaces into underscores in node names. */
export const nn = (s: string) => THREE.PropertyBinding.sanitizeNodeName(s);

// ---------- exploded view & motions ----------
const IN = 0.0254;
/** Blender inch vector -> three meters */
export const b2t = (v: number[]) => new THREE.Vector3(v[0] * IN, v[2] * IN, -v[1] * IN);

export function explode(scene: THREE.Object3D, t: number) {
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

/** Rotate all nodes tagged with a motion (hinge swing, lever) about the manifest axis. */
export function applyMotion(scene: THREE.Object3D, manifest: Manifest, motion: string, deg: number) {
  const m = manifest.motions?.[motion]; if (!m) return;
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
 * Pose the closer for a door angle. `doorParts` rotate with the door about the hinge pin H (Blender XY);
 * arms are re-solved; frame parts stay put. Works on a standalone model (H given) or inside an opening
 * (pass the spindle position already transformed, via sOverride).
 */
export function poseCloser(scene: THREE.Object3D, man: Manifest, deg: number, H: [number, number] = [0, -2.5], sOverride?: [number, number]) {
  const L = man.linkage; if (!L) return;
  const th = THREE.MathUtils.degToRad(deg);
  const rot = (p: [number, number]): [number, number] => { const x = p[0] - H[0], y = p[1] - H[1]; return [H[0] + x * Math.cos(-th) - y * Math.sin(-th), H[1] + x * Math.sin(-th) + y * Math.cos(-th)]; };
  // Standalone: keep the closer still and swing the frame bracket the opposite way (same relative motion).
  const rotF = (p: [number, number]): [number, number] => { const x = p[0] - H[0], y = p[1] - H[1]; return [H[0] + x * Math.cos(th) - y * Math.sin(th), H[1] + x * Math.sin(th) + y * Math.cos(th)]; };
  void rot;
  const S = sOverride ?? L.S;
  const Fp = sOverride ? L.F : rotF(L.F);
  const E = elbow(S, Fp, L.L1, L.L2, L.sign);
  const qDoor = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), th);
  const Ht = b2t([H[0], H[1], 0]);
  scene.traverse((o) => {
    if (!o.userData.basePos) return;
    const mv = o.userData.obm_moving;
    if (o.name === nn(L.main)) {
      o.position.copy(b2t([S[0], S[1], 0])).setY(o.userData.basePos.y);
      o.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(E[1] - S[1], E[0] - S[0]));
    } else if (o.name === nn(L.fore)) {
      o.position.copy(b2t([E[0], E[1], 0])).setY(o.userData.basePos.y);
      o.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(Fp[1] - E[1], Fp[0] - E[0]));
    } else if (mv === 'frame' && o.userData.obm_component && !sOverride) {
      o.position.copy((o.userData.basePos as THREE.Vector3).clone().sub(Ht).applyQuaternion(qDoor).add(Ht));
      o.quaternion.copy(qDoor).multiply(o.userData.baseQuat);
    }
  });
}
