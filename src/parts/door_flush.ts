import * as THREE from 'three';
import type { PartDef } from '../core/types';
import { mat, anchor } from '../core/geom';
import { inch, getN } from '../core/units';

/**
 * Flush door leaf. Local frame: origin at bottom of hinge edge, mid-thickness.
 * x ∈ [0, W] (hinge edge to lock edge), y ∈ [0, H], z ∈ [-T/2, T/2]; +z = pull side (door swings toward +z).
 * Lock edge is beveled 1/8" in 2" (push-side corner relieved), hinge edge square (ASSUMPTION: square hinge edge).
 */
export const FlushDoor: PartDef = {
  id: 'GEN_Flush_Door',
  name: 'Flush door leaf (hollow metal or wood)',
  category: 'door',
  manufacturer: 'Generic (SDI-100 / WDMA I.S.1A)',
  series: 'Flush',
  description: 'Parametric flush door. Size is the actual leaf size, not the nominal opening size.',
  params: [
    { key: 'width', label: 'Leaf width', type: 'number', default: 35.75, unit: 'in', min: 18, max: 60, step: 0.0625 },
    { key: 'height', label: 'Leaf height', type: 'number', default: 83.125, unit: 'in', min: 60, max: 120, step: 0.0625 },
    { key: 'thickness', label: 'Thickness', type: 'number', default: 1.75, unit: 'in', min: 1.375, max: 2.25, step: 0.0625 },
    { key: 'material', label: 'Material', type: 'select', default: 'Hollow metal', options: ['Hollow metal', 'Wood'] },
    { key: 'bevel', label: 'Lock edge bevel 1/8" in 2"', type: 'bool', default: true },
  ],
  published: (p) => [
    { key: 'w', label: 'Leaf width', value: getN(p, 'width'), tol: 1 / 64, measure: { kind: 'size', node: 'slab', axis: 'x' }, source: 'Ordered size', status: 'verified' },
    { key: 'h', label: 'Leaf height', value: getN(p, 'height'), tol: 1 / 64, measure: { kind: 'size', node: 'slab', axis: 'y' }, source: 'Ordered size', status: 'verified' },
    { key: 't', label: 'Thickness', value: getN(p, 'thickness'), tol: 1 / 64, measure: { kind: 'size', node: 'slab', axis: 'z' }, source: 'Ordered size', status: 'verified' },
  ],
  docs: [{ kind: 'catalog', title: 'SDI-100 Recommended Specifications for Standard Steel Doors and Frames', url: 'https://www.steeldoor.org/' }],
  build: (p) => {
    const W = getN(p, 'width'), H = getN(p, 'height'), T = getN(p, 'thickness');
    const b = p.bevel ? (T * 0.125) / 2 : 0;
    // profile in XZ (inches): push face z=-T/2 narrower by bevel
    const s = new THREE.Shape([
      new THREE.Vector2(0, -T / 2), new THREE.Vector2(W - b, -T / 2),
      new THREE.Vector2(W, T / 2), new THREE.Vector2(0, T / 2),
    ].map((v) => v.multiplyScalar(inch(1))));
    const g = new THREE.ExtrudeGeometry(s, { depth: inch(H), bevelEnabled: false });
    // extrude axis is +Z; shape plane XY (x, z). Map: shapeY -> z, extrude -> y
    g.rotateX(Math.PI / 2); // (x, y, z) -> (x, -z?, y)
    // after rotateX(+90): y' = -z, z' = y  => shape-y (our z) becomes z', extrude (+z) becomes -y
    g.translate(0, inch(H), 0);
    const slab = new THREE.Mesh(g, mat(p.material === 'Wood' ? 'wood' : 'door-paint'));
    slab.name = 'slab';
    const root = new THREE.Group(); root.name = 'door';
    root.add(slab);
    const anchors = {
      hinge_edge_bottom: anchor('hinge_edge_bottom', 0, 0, 0),
      lock_edge_bottom: anchor('lock_edge_bottom', W, 0, 0),
    };
    Object.values(anchors).forEach((a) => root.add(a));
    return { root, anchors };
  },
};
