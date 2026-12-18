/**
 * Mortise lock mechanism in the viewer (any maker; docs/MORTISE-LOCKS.md). The same rule as
 * blender/families/mortise_mech.py `rule()`: inputs (outside / inside lever, thumbturn, key, door) become mechanism
 * values (hub angles, latch travel, locked, guard lever), and every moving part takes its pose from the table the
 * Blender family baked for that value. Nothing here decides how parts touch: that is in the tables, checked in Blender.
 * The manifest's `selftest` rows are run against this rule by scripts/mortise-test.ts.
 */
import * as THREE from 'three';
import type { MortiseMech } from './types';
const nn = (s: string) => THREE.PropertyBinding.sanitizeNodeName(s);

const IN = 0.0254;
const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export function interp(t: number[][], x: number): number {
  if (!t.length) return 0;
  if (x <= t[0][0]) return t[0][1];
  for (let i = 0; i < t.length - 1; i++) {
    const [x0, y0] = t[i], [x1, y1] = t[i + 1];
    if (x <= x1) return x1 > x0 ? y0 + (y1 - y0) * (x - x0) / (x1 - x0) : y1;
  }
  return t[t.length - 1][1];
}

/** Inputs -> mechanism values. Keep equal to mortise_mech.rule (RULE_VERSION 1). */
export function mortiseRule(P: MortiseMech['params'], I: Record<string, number>): Record<string, number> {
  const g = (k: string) => Number(I[k] ?? 0) || 0;
  const lever = g('lever'), lever_in = g('lever_in'), turn = g('turn'), key = g('key');
  const key_in = P.key_inside ? g('key_in') : 0, door = clamp(g('guard'));
  let L = 0;
  if (P.always_locked) L = 1;
  else {
    if (P.lock_by_turn) L = clamp(turn / P.turn_deg);
    if (P.lock_by_key) {
      L = Math.max(L, clamp(Math.max(-key, -key_in, 0) / P.key_lock));
      L *= 1 - clamp(Math.max(key, key_in, 0) / P.key_lock);
    }
  }
  const locked = L >= 0.5;
  const hub_out = locked ? Math.min(lever, P.play_deg) : lever;
  const hub_in = lever_in;
  const kk = Math.max(key, key_in, 0);
  const keylever = interp(P.keylever, kk);
  const retract = Math.max(interp(P.retract_hub, hub_out), interp(P.retract_hub, hub_in), interp(P.retract_key, kk));
  const kmax = Math.max(...P.keylever.map((r) => r[1]), 0) || 1;
  const drive = Math.max(hub_out / P.lever_max, hub_in / P.lever_max, keylever / kmax);
  const deadlock = (1 - door) * (1 - clamp(drive / P.trip));
  return { hub_out, hub_in, hub_max: Math.max(hub_out, hub_in), retract: clamp(retract), lock: L, key, key_in, keylever, door, deadlock };
}

const bq = (r: number[], i: number) => new THREE.Quaternion(r[i + 1], r[i + 3], -r[i + 2], r[i]);   // Blender (w,x,y,z) -> three

/** Pose the lock's moving parts (and any lever trim on the set) for the inputs stored on the scene. */
export function applyMortise(scene: THREE.Object3D, mech: MortiseMech, motion: string, value: number) {
  const inputs: Record<string, number> = (scene.userData.mechInputs ??= {});
  inputs[motion] = value;
  const vals = mortiseRule(mech.params, inputs);
  const byName = new Map(Object.entries(mech.parts).map(([k, v]) => [nn(k), v]));
  const trim: THREE.Object3D[] = [];
  scene.traverse((o) => {
    if (!o.userData.basePos) return;
    o.userData.baseScale ??= o.scale.clone();
    const t = byName.get(o.name);
    if (!t) { if (o.userData.obm_moving === 'lever') trim.push(o); return; }
    const v = vals[t.var] ?? 0, vs = t.v;
    let i = 0; while (i < vs.length - 2 && vs[i + 1] <= v) i++;
    const f = vs.length > 1 && vs[i + 1] !== vs[i] ? clamp((v - vs[i]) / (vs[i + 1] - vs[i])) : 0;
    const a = t.T[i], b = t.T[Math.min(i + 1, vs.length - 1)];
    const L = [0, 1, 2].map((k) => a[k] + (b[k] - a[k]) * f);
    o.position.set(L[0] * IN, L[2] * IN, -L[1] * IN);
    o.quaternion.copy(bq(a, 3)).slerp(bq(b, 3), f);
    const S = [7, 8, 9].map((k) => a[k] + (b[k] - a[k]) * f);
    o.scale.set(S[0], S[2], S[1]);
  });
  // lever trim of a lockset: each lever turns with its own hub (outside stops with the case hub when locked), handle down
  for (const side of ['Outside', 'Inside']) {
    const parts = trim.filter((o) => (side === 'Inside') === o.name.startsWith('Inside'));
    if (!parts.length) continue;
    const deg = side === 'Inside' ? vals.hub_in : vals.hub_out;
    const axis = new THREE.Vector3(0, 0, -1);
    const sign = trimSign(parts, axis);
    const q = new THREE.Quaternion().setFromAxisAngle(axis, THREE.MathUtils.degToRad(deg) * sign);
    for (const o of parts) {
      o.position.copy(o.userData.basePos as THREE.Vector3).applyQuaternion(q);
      o.quaternion.copy(q).multiply(o.userData.baseQuat);
    }
  }
}

/** +1 or -1 so a positive angle moves these lever parts' handle down (measured at rest, cached on the first part). */
function trimSign(parts: THREE.Object3D[], axis: THREE.Vector3): number {
  const k = parts[0].userData.leverSign as number | undefined; if (k !== undefined) return k;
  const c = new THREE.Vector3();
  for (const o of parts) {
    const m = o as THREE.Mesh; const p = new THREE.Vector3();
    if (m.geometry) { m.geometry.computeBoundingBox(); m.geometry.boundingBox!.getCenter(p); p.applyQuaternion(o.userData.baseQuat ?? new THREE.Quaternion()).add(o.userData.basePos); }
    else p.copy(o.userData.basePos);
    c.add(p);
  }
  c.divideScalar(parts.length);
  const after = c.clone().applyAxisAngle(axis, 0.1);
  const s = after.y <= c.y ? 1 : -1;
  for (const o of parts) o.userData.leverSign = s;
  return s;
}
