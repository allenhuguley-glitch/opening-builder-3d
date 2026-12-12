import * as THREE from 'three';
import type { PartDef } from '../core/types';
import { boxMM, anchor } from '../core/geom';
import { getN } from '../core/units';

/**
 * Hollow metal double-rabbet wrap-around frame, knock-down or welded (visual identical).
 * Local frame: x = 0 at hinge-jamb door rabbet, x = Wo at strike-jamb rabbet, y = 0 finished floor,
 * y = Ho at head rabbet, z = 0 at the stop face the door closes against; door rabbet toward +z (pull side).
 * Each member is built from sheet-steel faces (gauge thickness), not a solid block.
 */
type Rect = [number, number, number, number, string]; // u0,u1,z0,z1,name

export function frameProfile(p: Record<string, unknown>): Rect[] {
  const t = getN(p, 'gauge'), F = getN(p, 'face'), S = getN(p, 'stop'), R = getN(p, 'rabbet'), D = getN(p, 'depth'), Bb = getN(p, 'backbend');
  const stopW = D - 2 * R;
  return [
    [-t, 0, 0, R, 'soffit_pull'],
    [-F, 0, R - t, R, 'face_pull'],
    [-F, -F + t, R - Bb, R, 'backbend_pull'],
    [-t, S, -t, 0, 'stop_face_door'],
    [S - t, S, -stopW, 0, 'stop_soffit'],
    [-t, S, -stopW, -stopW + t, 'stop_face_push'],
    [-t, 0, R - D, -stopW, 'soffit_push'],
    [-F, 0, R - D, R - D + t, 'face_push'],
    [-F, -F + t, R - D, R - D + Bb, 'backbend_push'],
  ];
}

export const HMFrame: PartDef = {
  id: 'GEN_HM_Frame_DoubleRabbet',
  name: 'Hollow metal frame, double rabbet, wrap-around',
  category: 'frame',
  manufacturer: 'Generic (SDI-100 / HMMA)',
  series: 'Double rabbet',
  description: 'Three-sided frame (2 jambs + head) built from 16 gauge faces with a 5/8" stop.',
  params: [
    { key: 'width', label: 'Opening width (rabbet to rabbet)', type: 'number', default: 36, unit: 'in', step: 0.0625 },
    { key: 'height', label: 'Opening height (floor to head rabbet)', type: 'number', default: 84, unit: 'in', step: 0.0625 },
    { key: 'depth', label: 'Jamb depth', type: 'number', default: 5.75, unit: 'in', step: 0.0625 },
    { key: 'face', label: 'Face', type: 'number', default: 2, unit: 'in', step: 0.0625 },
    { key: 'stop', label: 'Stop height', type: 'number', default: 0.625, unit: 'in', step: 0.0625 },
    { key: 'rabbet', label: 'Door rabbet', type: 'number', default: 1.9375, unit: 'in', step: 0.0625 },
    { key: 'backbend', label: 'Backbend', type: 'number', default: 0.5, unit: 'in', step: 0.0625 },
    { key: 'gauge', label: 'Steel thickness (16 ga = 0.053)', type: 'number', default: 0.053, unit: 'in', step: 0.001 },
  ],
  published: (p) => [
    { key: 'D', label: 'Jamb depth', value: getN(p, 'depth'), tol: 1 / 32, measure: { kind: 'size', node: 'jamb_hinge', axis: 'z' }, source: 'Frame schedule / SDI-100', status: 'verified' },
    { key: 'F', label: 'Face', value: getN(p, 'face') + getN(p, 'stop'), tol: 1 / 32, measure: { kind: 'size', node: 'jamb_hinge', axis: 'x' }, source: 'Face + stop (SDI-100 typical 2" face, 5/8" stop)', status: 'unverified' },
    { key: 'Wo', label: 'Opening width at rabbets', value: getN(p, 'width'), tol: 1 / 32, measure: { kind: 'gap', a: 'jamb_hinge_soffit_pull', b: 'jamb_strike_soffit_pull', axis: 'x' }, source: 'Frame schedule', status: 'verified', },
  ],
  docs: [{ kind: 'catalog', title: 'SDI-100 / ANSI A250.8', url: 'https://www.steeldoor.org/' }],
  assumptions: ['Push-side rabbet equals door rabbet (stop width = depth - 2 x rabbet).', 'Corners shown as butted members, not mitered.'],
  build: (p) => {
    const Wo = getN(p, 'width'), Ho = getN(p, 'height'), F = getN(p, 'face'), t = getN(p, 'gauge');
    const prof = frameProfile(p);
    const root = new THREE.Group(); root.name = 'frame';
    const top = Ho + F;
    const mk = (member: 'hinge' | 'strike' | 'head') => {
      const g = new THREE.Group(); g.name = `jamb_${member}`;
      if (member === 'head') g.name = 'head';
      for (const [u0, u1, z0, z1, n] of prof) {
        const nm = `${g.name}_${n}`;
        if (member === 'hinge') g.add(boxMM(nm, u0, u1, 0, top, z0, z1, 'frame-paint'));
        if (member === 'strike') g.add(boxMM(nm, Wo - u1, Wo - u0, 0, top, z0, z1, 'frame-paint'));
        if (member === 'head') g.add(boxMM(nm, 0 + t, Wo - t, Ho - u1, Ho - u0, z0, z1, 'frame-paint'));
      }
      return g;
    };
    root.add(mk('hinge'), mk('strike'), mk('head'));
    const anchors = { origin: anchor('origin', 0, 0, 0) };
    root.add(anchors.origin);
    return { root, anchors };
  },
};
