import * as THREE from 'three';
import { Animator, actionsFor, CLOSER } from '../src/models/animate';
import { addShowcase, poseCloser } from '../src/models/motion';
export {};
let fails = 0;
const ok = (c: boolean, m: string) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) fails++; };
const man = { linkage: { S: [11.5, 1.2], F: [9, 4.77], L1: 10.1, L2: 12.2, sign: -1, main: 'Main Arm', fore: 'Forearm', frame_parts: ['Foot Bracket'], hold_open_deg: 105 } } as never;
// timing: close from 90 deg takes about 7 s, open reaches 90 with back check after 70
const A = new Animator(actionsFor(man), () => {});
A.p.main = 1; A.target.main = 0;
let t = 0; while (A.p.main > 0 && t < 30) { A.step(1 / 60); t += 1 / 60; }
ok(Math.abs(t - 7) < 0.2, `closes from 90 deg in ${t.toFixed(2)} s (videos: about 7 s)`);
A.target.main = 1; t = 0; let t70 = 0;
while (A.p.main < 1 && t < 30) { A.step(1 / 60); t += 1 / 60; if (!t70 && A.values()[CLOSER] >= 70) t70 = t; }
ok(t70 > 0 && t - t70 > 1.2, `opening slows after 70 deg (back check): 0-70 in ${t70.toFixed(2)} s, 70-90 in ${(t - t70).toFixed(2)} s`);
// showcase: door swings to the pull side, frame stays, nothing tagged as a part
const scene = new THREE.Group();
const body = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.1, 0.05)); body.name = 'Cover';
body.position.set(0.18, -0.05, 0.03); body.userData = { obm_component: 'Cover', basePos: body.position.clone(), baseQuat: body.quaternion.clone() };
scene.add(body);
const g = addShowcase(scene, man)!;
ok(!!g && g.children.every((c) => !c.userData.obm_component), 'showcase door and frame carry no part data');
const door = g.getObjectByName('Showcase door')!, head = g.getObjectByName('Showcase frame head')!;
const h0 = head.position.clone();
poseCloser(scene, man, 90);
ok(door.position.z > 0.3, `door swings to the pull side (door centre z ${door.position.z.toFixed(2)} m)`);
ok(head.position.equals(h0), 'frame stays put');
ok(body.position.z > 0.1, 'closer body rides on the door');
// person 12/15: the arm screw (a child of the main arm) floated off the arms while the door swung (check 16)
{
  const { loadNode } = await import('./models-node');
  const { attachChecks } = await import('../src/validate/attach');
  for (const n of ['Sargent_351-CPS_Closer_NA_v01', 'Sargent_281-CPS_Closer_NA_v01', 'CorbinRusswin_DC8210-688F95_Closer_NA_v01']) {
    const r = attachChecks(await loadNode(n)).find((x) => x.check === 'Fasteners stay on their parts in every pose');
    ok(!!r && r.status === 'PASS', `${n}: no fastener floats through the door swing (${r?.measured})`);
  }
  // and the check catches it: an elbow pivot screw that stays behind (not carried by the forearm) must fail
  const bad = await loadNode('Sargent_351-CPS_Closer_NA_v01');
  const scr = bad.scene.getObjectByName('Pivot_Screw')!; bad.scene.updateMatrixWorld(true); bad.scene.attach(scr);
  scr.userData.basePos = scr.position.clone(); scr.userData.baseQuat = scr.quaternion.clone();
  const rb = attachChecks(bad).find((x) => x.check === 'Fasteners stay on their parts in every pose');
  ok(!!rb && rb.status === 'FAIL' && /Pivot_Screw/.test(rb.measured ?? ''), `check 16 catches a pivot screw left behind (${rb?.measured?.slice(0, 80)})`);
}
if (fails) process.exit(1);
