import * as THREE from 'three';
import type { PartDef, Params } from '../core/types';
import { defaults } from '../core/registry';
import type { Result } from './types';

/** Geometry integrity: finite vertices, no degenerate meshes, every mesh named, plausible overall size. */
const SIZE_LIMITS: Record<string, [number, number]> = {
  door: [12, 144], frame: [12, 160], hinge: [2, 8], lock: [2, 12], trim: [1, 12], strike: [1, 10], closer: [6, 30],
  exit: [12, 72], protection: [4, 60], threshold: [3, 96], stop: [1, 10], custom: [0.01, 1000],
};

export function validatePartMesh(def: PartDef, over: Params = {}): Result[] {
  const p = defaults(def, over);
  const out: Result[] = [];
  const root = def.build(p).root; root.updateMatrixWorld(true);
  let meshes = 0, bad = 0, unnamed = 0, tris = 0, flat = 0;
  root.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return; meshes++;
    if (!m.name) unnamed++;
    const pos = m.geometry.getAttribute('position');
    for (let i = 0; i < pos.array.length; i++) if (!Number.isFinite(pos.array[i])) { bad++; break; }
    tris += (m.geometry.index ? m.geometry.index.count : pos.count) / 3;
    m.geometry.computeBoundingBox();
    const s = m.geometry.boundingBox!.getSize(new THREE.Vector3());
    if (s.x * s.y * s.z === 0) flat++;
  });
  const size = new THREE.Box3().setFromObject(root).getSize(new THREE.Vector3()).multiplyScalar(1 / 0.0254);
  const maxDim = Math.max(size.x, size.y, size.z);
  const [lo, hi] = SIZE_LIMITS[def.category] ?? [0, 1e9];
  const S = 'Mesh';
  out.push({ suite: S, subject: def.id, check: 'Finite vertex data', status: bad ? 'FAIL' : 'PASS', measured: `${meshes} meshes, ${Math.round(tris)} triangles` });
  out.push({ suite: S, subject: def.id, check: 'No zero-thickness meshes', status: flat ? 'FAIL' : 'PASS', measured: `${flat} flat` });
  out.push({ suite: S, subject: def.id, check: 'Every sub-part named (separate parts)', status: unnamed ? 'WARN' : 'PASS', measured: `${unnamed} unnamed` });
  out.push({ suite: S, subject: def.id, check: `Overall size plausible for a ${def.category}`, status: maxDim >= lo && maxDim <= hi ? 'PASS' : 'FAIL', expected: `${lo}"–${hi}"`, measured: `${maxDim.toFixed(3)}"` });
  return out;
}
