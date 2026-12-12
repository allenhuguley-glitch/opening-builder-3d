import * as THREE from 'three';
import type { PartDef } from '../core/types';
import { boxMM, cyl, internal, noClash, anchor } from '../core/geom';
import { inch, getN } from '../core/units';
import { buildLeverTrim, L_LEVER } from './trim_lever';

/** Sargent 10X Line cylindrical lock. Same local frame as the 8200 (origin at lock edge on lever centerline). */
const FN: Record<string, { cyl: boolean; button: boolean }> = {
  '10G05': { cyl: true, button: false }, '10G04': { cyl: true, button: false },
  '10U15': { cyl: false, button: false }, '10U65': { cyl: false, button: true }, '10G37': { cyl: true, button: false },
};
const D = { backset: 2.75, bore: 2.125, edgeBore: 1.0, faceW: 1.125, faceH: 2.25, throw: 0.5 };

export const Sargent10X: PartDef = {
  id: 'SAR_10X_CylLock_LL',
  name: '10X Line cylindrical lock, L lever',
  category: 'lock', manufacturer: 'Sargent', series: '10X Line',
  description: 'ANSI A156.2 Series 4000 Grade 1 cylindrical lock for 2-1/8" bore (ANSI A115.2 prep).',
  params: [
    { key: 'function', label: 'Function', type: 'select', default: '10G05', options: Object.keys(FN) },
    { key: 'doorT', label: 'Door thickness', type: 'number', default: 1.75, unit: 'in', step: 0.0625 },
    { key: 'finish', label: 'Finish', type: 'select', default: 'US26D / 626 Satin Chrome', options: [] },
  ],
  published: () => [
    { key: 'bs', label: 'Backset', value: D.backset, tol: 0.01, measure: { kind: 'offset', face: 'faceplate', side: 'max', center: 'chassis', axis: 'x' }, source: 'Sargent 10X template', status: 'unverified' },
    { key: 'bore', label: 'Cross bore (chassis)', value: D.bore, tol: 0.02, measure: { kind: 'diameter', node: 'chassis', plane: 'xy' }, source: 'ANSI A115.2 door prep', status: 'unverified' },
    { key: 'throw', label: 'Latch throw', value: D.throw, tol: 0.01, measure: { kind: 'reach', from: 'faceplate', to: 'latchbolt', axis: 'x', side: 'max' }, source: 'Sargent 10X catalog', status: 'unverified' },
  ],
  docs: [{ kind: 'catalog', title: 'Sargent 10X Line', url: 'https://www.sargentlock.com/en/products/bored-locks/10-line' }],
  assumptions: ['Chassis drawn at bore diameter; rose and lever use the same L-lever estimates as the 8200.'],
  build: (p) => {
    const f = FN[String(p.function)] ?? FN['10G05'];
    const T = getN(p, 'doorT');
    const fin = String(p.finish || 'US26D / 626 Satin Chrome');
    const root = new THREE.Group(); root.name = 'SAR_10X';
    root.add(boxMM('faceplate', -0.06, 0, -D.faceH / 2, D.faceH / 2, -D.faceW / 2, D.faceW / 2, fin));
    root.add(internal(cyl('chassis', D.bore - 0.02, T - 0.02, 'z', -D.backset, 0, 0, 'steel', 40)));
    root.add(internal(cyl('latch_tube', 0.95, D.backset - 0.06, 'x', -D.backset / 2 - 0.03, 0, 0, 'internal')));
    const lb = new THREE.Group(); lb.name = 'latch_assy';
    lb.add(noClash(boxMM('latchbolt', -0.5, D.throw, -0.45, 0.45, -0.3, 0.3, 'internal')));
    root.add(lb);
    const tp = buildLeverTrim('trim_pull', 1, L_LEVER, fin); tp.g.position.set(inch(-D.backset), 0, inch(T / 2));
    const tq = buildLeverTrim('trim_push', -1, L_LEVER, fin); tq.g.position.set(inch(-D.backset), 0, inch(-T / 2));
    root.add(tp.g, tq.g);
    if (f.cyl) root.add(cyl('cylinder_face', 0.6, 0.08, 'z', -D.backset - 0.0, 0, -T / 2 - L_LEVER.proj + 0.04, 'black', 20));
    if (f.button) root.add(cyl('privacy_button', 0.3, 0.2, 'z', -D.backset, 0, T / 2 + L_LEVER.roseProj + 0.6, fin, 16));
    const anchors = { hub: anchor('hub_axis', -D.backset, 0, 0), latch: anchor('latch_cl', 0, 0, 0) };
    Object.values(anchors).forEach((a) => root.add(a));
    return {
      root, anchors, actions: ['lever'],
      actuate: (n, t) => { if (n === 'lever') { tp.lever.rotation.z = t * Math.PI / 4; tq.lever.rotation.z = t * Math.PI / 4; lb.position.x = -inch(D.throw) * t; } },
    };
  },
};
