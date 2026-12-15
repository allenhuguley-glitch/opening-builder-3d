/** Mortise lock mechanism (src/models/mortise.ts) against the Blender rule (blender/families/mortise_mech.py):
 *  every model with a `mech` block: the manifest's selftest rows give the same mechanism values here, and posing a
 *  stand-in scene moves the latch in for a lever, keeps it out for a locked outside lever, and turns trim levers down. */
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { mortiseRule } from '../src/models/mortise';
import { applyMotion } from '../src/models/motion';
import type { Manifest } from '../src/models/types';
let fails = 0, n = 0;
const ok = (c: boolean, m: string) => { if (!c) { console.log('FAIL ' + m); fails++; } };
const dir = path.join(import.meta.dirname, '..', 'models');
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.json') && x !== 'QUARANTINE.json')) {
  const man = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')) as Manifest;
  const M = man.mech; if (!M) continue;
  n++;
  for (const row of M.selftest) {
    const out = mortiseRule(M.params, row.in);
    for (const [k, v] of Object.entries(row.out)) ok(Math.abs((out[k] ?? 0) - v) < 1e-3, `${f} ${JSON.stringify(row.in)} ${k}: viewer ${out[k]} vs Blender ${v}`);
  }
  // stand-in scene: one node per moving part at its rest pose (first table row at the rest value)
  const scene = new THREE.Group();
  const nodes: Record<string, THREE.Object3D> = {};
  for (const [name, t] of Object.entries(M.parts)) {
    const o = new THREE.Object3D(); o.name = THREE.PropertyBinding.sanitizeNodeName(name);
    o.userData = { basePos: new THREE.Vector3(), baseQuat: new THREE.Quaternion() }; scene.add(o); nodes[name] = o;
    void t;
  }
  const x = (name: string) => nodes[name]?.position.x ?? NaN;
  const pose = (I: Record<string, number>) => { scene.userData.mechInputs = {}; for (const [k, v] of Object.entries({ lever: 0, lever_in: 0, turn: 0, key: 0, guard: 0, ...I })) if (man.motions?.[k]) applyMotion(scene, man, k, v); };
  const hand = String(man.job?.hand ?? 'RH').startsWith('L') ? -1 : 1;
  if (nodes['Latchbolt']) {
    pose({}); const x0 = x('Latchbolt');
    if (man.motions?.lever && !M.params.always_locked) { pose({ lever: M.params.lever_max }); ok(hand * (x('Latchbolt') - x0) > 0.017, `${f}: outside lever pulls the latch in`); }
    if (man.motions?.lever_in) { pose({ lever_in: M.params.lever_max }); ok(hand * (x('Latchbolt') - x0) > 0.017, `${f}: inside lever pulls the latch in`); }
    if (man.motions?.lever && (M.params.lock_by_turn || M.params.always_locked)) {
      pose({ turn: M.params.turn_deg, lever: M.params.lever_max }); ok(Math.abs(x('Latchbolt') - x0) < 0.0003, `${f}: locked outside lever leaves the latch out`);
    }
  }
}
// trim lever on a locked set: stays nearly level; unlocked: turns down
{
  const man = JSON.parse(fs.readFileSync(path.join(dir, fs.readdirSync(dir).find((x) => x.includes('8205') && x.endsWith('.json') && JSON.parse(fs.readFileSync(path.join(dir, x), 'utf8')).mech)!), 'utf8')) as Manifest;
  const scene = new THREE.Group();
  const lever = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.01, 0.01)); lever.name = 'Outside L Lever'; lever.position.set(0.06, 0, 0);
  lever.userData = { obm_moving: 'lever', basePos: lever.position.clone(), baseQuat: lever.quaternion.clone() }; scene.add(lever);
  const c = () => { lever.updateMatrixWorld(true); return new THREE.Box3().setFromObject(lever).getCenter(new THREE.Vector3()).y; };
  scene.userData.mechInputs = {}; applyMotion(scene, man, 'lever', 30); ok(c() < -0.01, 'trim lever turns down with the outside hub');
  applyMotion(scene, man, 'turn', 90); ok(c() > -0.005, 'trim lever stops (free play only) when the thumbturn locks the outside hub');
}
console.log(`mortise-test: ${n} mortise lock models, ${fails ? fails + ' FAILED' : 'all ok'}`);
if (fails) process.exit(1);
