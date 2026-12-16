import * as THREE from 'three';
import type { LoadedModel } from '../models/types';
import { fmtIn } from '../core/units';
import type { Result } from './types';
import { shapeChecks, smoothChecks } from './shape';
import { attachChecks } from './attach';

/**
 * Independent check of a Blender-generated model: measures the exported glTF triangles in the program
 * (not Blender's own numbers) against the published table in the model's manifest, and checks that
 * Blender reported no non-manifold edges. Manifest axes are Blender axes: x->x, y->-z, z->y.
 */
const AX: Record<string, 'x' | 'y' | 'z'> = { x: 'x', y: 'z', z: 'y' };
const I = (m: number) => m / 0.0254;
function bounds(scene: THREE.Object3D, name: string) {
  const n = scene.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(name)); if (!n) return null;
  n.updateWorldMatrix(true, true);
  const b = new THREE.Box3(), v = new THREE.Vector3();
  // a part carried by this one (e.g. hinge screws parented to their leaf) is its own component: not measured with it
  const own = (o: THREE.Object3D) => { let x: THREE.Object3D | null = o; while (x && x !== n) { if (x.userData.obm_component || x.userData.component) return false; x = x.parent; } return true; };
  n.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh || !own(m)) return; const p = m.geometry.getAttribute('position'); for (let i = 0; i < p.count; i++) b.expandByPoint(v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld)); });
  return b.isEmpty() ? null : b;
}

export function validateModel(m: LoadedModel): Result[] {
  const out: Result[] = [];
  const subj = m.manifest.part_number || m.name;
  m.scene.updateMatrixWorld(true);
  for (const p of m.manifest.published ?? []) {
    const ms = p.measure as Record<string, string>; const ax = AX[ms.axis ?? 'x'];
    let v: number | null = null;
    if (ms.kind === 'size') { const b = bounds(m.scene, ms.node); if (b) v = I(b.max[ax] - b.min[ax]); }
    if (ms.kind === 'span') { const a = bounds(m.scene, ms.a), b = bounds(m.scene, ms.b); if (a && b) v = I(Math.max(a.max[ax], b.max[ax]) - Math.min(a.min[ax], b.min[ax])); }
    if (ms.kind === 'dist') { const a = bounds(m.scene, ms.a), b = bounds(m.scene, ms.b); if (a && b) v = I(Math.abs(a.getCenter(new THREE.Vector3())[ax] - b.getCenter(new THREE.Vector3())[ax])); }
    if (ms.kind === 'reach_origin') { const b = bounds(m.scene, ms.node); if (b) v = I(Math.max(Math.abs(b.max[ax]), Math.abs(b.min[ax]))); }
    // extent: one face of a part measured from a fixed Blender coordinate (e.g. lock case back from the 2-3/4 backset line)
    if (ms.kind === 'extent') {
      const b = bounds(m.scene, ms.node);
      if (b) {   // Blender y is three -z, so its max face is three's min face
        const flip = ms.axis === 'y';
        const face = (ms.side === 'min') !== flip ? b.min[ax] : b.max[ax];
        v = Math.abs((flip ? -I(face) : I(face)) - Number(p.measure.from ?? 0));
      }
    }
    // cmp max/min: a fit check (part must not exceed / fall short of the document value)
    const cmp = ms.cmp;
    const ok = v !== null && (cmp === 'max' ? v <= p.value + 1e-6 : cmp === 'min' ? v >= p.value - 1e-6 : Math.abs(v - p.value) <= p.tol + 1e-6);
    const exp = cmp === 'max' ? `≤ ${fmtIn(p.value)}` : cmp === 'min' ? `≥ ${fmtIn(p.value)}` : `${fmtIn(p.value)} ±${p.tol}`;
    out.push({ suite: 'Model', subject: subj, check: p.label, status: v === null ? 'FAIL' : ok ? 'PASS' : 'FAIL', expected: exp, measured: v === null ? 'node missing' : `${fmtIn(v)} (${v.toFixed(4)})`, ref: m.manifest.source });
  }
  const g = m.manifest.geometry ?? {};
  const bad = Object.entries(g).filter(([, x]) => x.non_manifold > 0);
  out.push({ suite: 'Model', subject: subj, check: 'Watertight (0 non-manifold edges, from Blender)', status: bad.length ? 'FAIL' : 'PASS', measured: bad.length ? bad.map(([k, x]) => `${k}: ${x.non_manifold}`).join(', ') : `${Object.keys(g).length} parts clean` });
  const named = Object.values(g).every((x) => x.component);
  out.push({ suite: 'Model', subject: subj, check: 'Every part named for the parts list', status: named ? 'PASS' : 'WARN' });
  const pc = m.manifest.parts_check;
  if (pc) {
    const miss = pc.manual.filter((r) => r.status.startsWith('MISSING'));
    out.push({ suite: 'Model', subject: subj, check: `Parts manual check (${pc.manual.length} items)`, status: miss.length || pc.untagged.length ? 'FAIL' : 'PASS',
      measured: miss.length ? 'missing: ' + miss.map((r) => `${r.item} ${r.description} ${r.part_number}`).join('; ') : `${pc.manual.filter((r) => r.status === 'in model').length} in model, ${pc.manual.filter((r) => r.status.startsWith('not modeled')).length} not modeled (reason given)`,
      note: pc.untagged.length ? 'parts not matched to the manual: ' + pc.untagged.join(', ') : undefined });
  }
  out.push(...shapeChecks(m), ...smoothChecks(m));   // checks 13, 14
  out.push(...attachChecks(m));                       // check 16
  if (m.manifest.estimates?.length) out.push({ suite: 'Model', subject: subj, check: 'Estimated (not published) dimensions', status: 'INFO', note: m.manifest.estimates.join('; ') });
  return out;
}
