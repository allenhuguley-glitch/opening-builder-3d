import * as THREE from 'three';
import { applyMotion } from '../src/models/motion';
export {};
let fails = 0;
const ok = (c: boolean, m: string) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) fails++; };
// a lever handle sitting to one side of the spindle (Blender X), turned about Blender Y (away from the door)
for (const side of [1, -1]) {
  const scene = new THREE.Group();
  const lever = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.01, 0.01));
  lever.position.set(side * 0.06, 0, 0);
  lever.userData = { obm_moving: 'lever', basePos: lever.position.clone(), baseQuat: lever.quaternion.clone() };
  scene.add(lever);
  const man = { motions: { lever: { type: 'rotate', axis: [0, 1, 0], origin: [0, 0, 0], range_deg: [0, 45] } } } as never;
  applyMotion(scene, man, 'lever', 45);
  lever.updateMatrixWorld(true);
  const c = new THREE.Box3().setFromObject(lever).getCenter(new THREE.Vector3());
  ok(c.y < -0.01, `lever pointing ${side > 0 ? '+X' : '-X'} turns down (centre y ${c.y.toFixed(3)})`);
}
if (fails) process.exit(1);
