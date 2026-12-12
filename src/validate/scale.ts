import * as THREE from 'three';
import type { PartDef, Params, Measure } from '../core/types';
import { defaults } from '../core/registry';
import { toInch, fmtIn } from '../core/units';
import type { Result } from './types';

/**
 * Scale validator. Independent of the part builders: it rebuilds the part, then measures the real
 * triangle geometry (world-space vertex bounds) of named nodes and compares to the published table.
 */
function boundsOf(root: THREE.Object3D, name: string): THREE.Box3 | null {
  const node = root.getObjectByName(name);
  if (!node) return null;
  const b = new THREE.Box3();
  const v = new THREE.Vector3();
  node.updateWorldMatrix(true, true);
  node.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const pos = m.geometry.getAttribute('position');
    for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld); b.expandByPoint(v); }
  });
  return b.isEmpty() ? null : b;
}

export function measure(root: THREE.Object3D, m: Measure): number | null {
  const ax = (a: 'x' | 'y' | 'z') => a;
  if (m.kind === 'size') { const b = boundsOf(root, m.node); return b ? toInch(b.max[ax(m.axis)] - b.min[m.axis]) : null; }
  if (m.kind === 'diameter') {
    const b = boundsOf(root, m.node); if (!b) return null;
    const s = b.getSize(new THREE.Vector3());
    const [p, q] = m.plane.split('') as ('x' | 'y' | 'z')[];
    return toInch((s[p] + s[q]) / 2);
  }
  if (m.kind === 'dist') {
    const a = boundsOf(root, m.a), b = boundsOf(root, m.b); if (!a || !b) return null;
    const ca = a.getCenter(new THREE.Vector3()), cb = b.getCenter(new THREE.Vector3());
    return toInch(m.axis ? Math.abs(ca[m.axis] - cb[m.axis]) : ca.distanceTo(cb));
  }
  if (m.kind === 'offset') {
    const a = boundsOf(root, m.face), b = boundsOf(root, m.center); if (!a || !b) return null;
    return toInch(Math.abs(a[m.side][m.axis] - b.getCenter(new THREE.Vector3())[m.axis]));
  }
  if (m.kind === 'gap') {
    const a = boundsOf(root, m.a), b = boundsOf(root, m.b); if (!a || !b) return null;
    return toInch(b.min[m.axis] - a.max[m.axis]);
  }
  if (m.kind === 'reach') {
    const a = boundsOf(root, m.from), b = boundsOf(root, m.to); if (!a || !b) return null;
    const c = a.getCenter(new THREE.Vector3())[m.axis];
    // 'front'-style plates: measure from the plate's outer face (max) when the plate is thin along the axis
    const s = a.getSize(new THREE.Vector3())[m.axis];
    const base = s < 0.2 * 0.0254 ? a.max[m.axis] : c;
    return toInch(Math.abs(b[m.side][m.axis] - base));
  }
  return null;
}

export function validatePartScale(def: PartDef, over: Params = {}): Result[] {
  const p = defaults(def, over);
  const out: Result[] = [];
  let root: THREE.Object3D;
  try { root = def.build(p).root; } catch (e) {
    return [{ suite: 'Scale', subject: def.id, check: 'Build', status: 'FAIL', note: String(e) }];
  }
  root.updateMatrixWorld(true);
  for (const d of def.published(p)) {
    const v = measure(root, d.measure);
    if (v === null) { out.push({ suite: 'Scale', subject: def.id, check: d.label, status: 'FAIL', expected: fmtIn(d.value), note: 'Measured node not found in geometry', ref: d.source }); continue; }
    const ok = Math.abs(v - d.value) <= d.tol + 1e-6;
    out.push({
      suite: 'Scale', subject: def.id, check: d.label,
      status: ok ? (d.status === 'verified' ? 'PASS' : 'WARN') : 'FAIL',
      expected: `${fmtIn(d.value)} ±${d.tol.toFixed(3)}`, measured: `${fmtIn(v)} (${v.toFixed(4)})`, ref: d.source,
      note: ok ? (d.status === 'verified' ? '' : 'Geometry matches the spec table, but the spec value is not yet verified against the manufacturer document') : `Off by ${(v - d.value).toFixed(4)}"`,
    });
  }
  return out;
}
