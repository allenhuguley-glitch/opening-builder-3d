import * as THREE from 'three';
import { loadNode, allModelNames } from './models-node';
import { tagXray, XRAY_RULES } from '../src/models/xray';
import { poseCloser } from '../src/models/motion';
/** X-ray views: every family with something inside has see-through parts, and something solid is inside them;
 *  the closer's hidden parts move with the door. */
let fails = 0;
const ok = (c: boolean, m: string) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) fails++; };
const seen = new Set<string>();
for (const n of allModelNames()) {
  const m = await loadNode(n);
  const fam = m.manifest.family ?? '';
  tagXray(m.scene, fam);
  if (!XRAY_RULES[fam]) { ok(['plate', 'threshold', 'lever_cr_ml2000'].includes(fam), `${n}: no x-ray rules (${fam}: nothing modeled inside)`); continue; }
  seen.add(fam);
  m.scene.updateMatrixWorld(true);
  const shells: THREE.Mesh[] = [], solids: THREE.Mesh[] = [];
  m.scene.traverse((o) => { const me = o as THREE.Mesh; if (!me.isMesh) return; (o.userData.xray ? shells : solids).push(me); });
  const box = new THREE.Box3(); shells.forEach((s) => box.expandByObject(s));
  const inside = solids.filter((s) => box.containsPoint(new THREE.Box3().setFromObject(s).getCenter(new THREE.Vector3())));
  // geared continuous hinge: the cap covers the leaves' gear knuckles (parts that reach under it, not centred in it)
  if (!inside.length && fam === 'hinge_pemko_fm') inside.push(...solids.filter((s) => /Leaf$/.test(s.name) && new THREE.Box3().setFromObject(s).intersectsBox(box)));
  ok(shells.length > 0 && inside.length > 0, `${n}: ${shells.length} see-through, ${inside.length} solid parts inside them`);
}
// Families whose only model was removed (person's 12/16 review rejected it; removed from main 12/18). Their rules stay for the remodel;
// once a new model of the family is on main, take it off this list.
const NO_MODEL_NOW = new Set(['lock_ml2000']);
for (const f of Object.keys(XRAY_RULES)) ok(seen.has(f) !== NO_MODEL_NOW.has(f), NO_MODEL_NOW.has(f) ? `${f}: no model on main yet (remove it from NO_MODEL_NOW once one is)` : `rules for ${f} used by a seed model`);
// closer: spindle turns, piston slides toward the spring end, spring shortens
for (const n of ['Sargent_351-CPS_Closer_NA_v01', 'Sargent_281-CPS_Closer_NA_v01']) {
  const m = await loadNode(n);
  const get = (k: string) => m.scene.getObjectByName(k)!;
  const pis = get('Piston'), spr = get('Spring'), spi = get('Spindle');
  poseCloser(m.scene, m.manifest, 0);
  const p0 = pis.position.clone(), q0 = spi.quaternion.clone(), s0 = spr.scale.x;
  poseCloser(m.scene, m.manifest, 90);
  // compare in the door's frame: undo the door swing by measuring the piston against the closer body
  const body = get('Closer_Body');
  const rel = (o: THREE.Object3D) => o.position.clone().sub(body.position).applyQuaternion(body.quaternion.clone().invert());
  const d = rel(pis).x - p0.clone().sub((body.userData.basePos as THREE.Vector3)).x;
  ok(d < -0.005, `${n}: piston slides ${(d / 0.0254).toFixed(2)}" toward the spring at 90 deg`);
  ok(spr.scale.x < s0 - 0.02, `${n}: spring compresses to ${(spr.scale.x * 100).toFixed(0)}% length`);
  ok(spi.quaternion.angleTo(q0) > 0.3, `${n}: spindle turns ${THREE.MathUtils.radToDeg(spi.quaternion.angleTo(q0)).toFixed(0)} deg (with the door's own swing)`);
  poseCloser(m.scene, m.manifest, 0);
  ok(pis.position.distanceTo(p0) < 1e-6 && Math.abs(spr.scale.x - 1) < 1e-6, `${n}: back to rest when closed`);
}
if (fails) process.exit(1);
console.log('x-ray checks pass');
