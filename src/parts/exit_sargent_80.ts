import * as THREE from 'three';
import type { PartDef } from '../core/types';
import { boxMM, noClash, internal, anchor } from '../core/geom';
import { inch, getN } from '../core/units';

/**
 * Sargent 80 Series rim exit device (8800). Mounted on the push (egress) side.
 * Local frame: origin at the lock edge on the push face, at device centerline; x < 0 into the door; -z away from the door.
 */
export const EXIT80 = { railH: 2.25, railD: 2.5, padH: 1.5, padTravel: 0.5, caseL: 7.0, endGap: 1.5, hingeEnd: 3.5, latchThrow: 0.75 };

export const Sargent80: PartDef = {
  id: 'SAR_80_8800_RimExit', name: '80 Series 8800 rim exit device', category: 'exit', manufacturer: 'Sargent', series: '80 (8800)',
  description: 'Grade 1 rim exit device with push pad, rim latch and rim strike.',
  params: [
    { key: 'doorW', label: 'Door width', type: 'number', default: 35.75, unit: 'in', step: 0.0625 },
    { key: 'function', label: 'Function', type: 'select', default: '8804 Night latch', options: ['8804 Night latch', '8810 Exit only', '8813 Key retracts', '8815 Passage'] },
    { key: 'finish', label: 'Finish', type: 'select', default: 'US32D / 630 Satin Stainless', options: [] },
  ],
  published: (p) => [
    { key: 'pad', label: 'Push pad actuating length', value: getN(p, 'doorW') - EXIT80.hingeEnd - EXIT80.caseL - EXIT80.endGap - 0.5, tol: 0.05, measure: { kind: 'size', node: 'push_pad', axis: 'x' }, source: 'Derived from cut length rule (ASSUMPTION)', status: 'unverified' },
    { key: 'proj', label: 'Projection from door', value: EXIT80.railD, tol: 0.03, measure: { kind: 'size', node: 'mech_case', axis: 'z' }, source: 'ASSUMPTION — confirm on 80 Series cut sheet', status: 'unverified' },
  ],
  docs: [
    { kind: 'catalog', title: 'Sargent 80 Series exit devices', url: 'https://www.sargentlock.com/en/products/exit-devices/80-series' },
    { kind: 'install', title: 'Sargent 80 Series installation instructions', url: 'https://www.sargentlock.com/en/support/installation-instructions' },
  ],
  assumptions: ['Rail 2-1/4" x 2-1/2", mechanism case 7" long, pad travel 1/2", hinge-end bracket 3-1/2" from hinge edge: estimates pending the 80 Series template.'],
  build: (p) => {
    const W = getN(p, 'doorW');
    const fin = String(p.finish || 'US32D / 630 Satin Stainless');
    const e = EXIT80;
    const root = new THREE.Group(); root.name = 'SAR_80';
    const xH = -(W - e.hingeEnd), xC = -e.endGap - e.caseL, xE = -e.endGap;
    root.add(boxMM('rail', xH, xC, -e.railH / 2, e.railH / 2, -e.railD + 0.5, 0, fin));
    root.add(boxMM('end_cap', xH - 0.75, xH, -e.railH / 2 - 0.25, e.railH / 2 + 0.25, -e.railD + 0.4, 0, 'black'));
    root.add(boxMM('mech_case', xC, xE, -e.railH / 2 - 0.4, e.railH / 2 + 0.4, -e.railD, 0, fin));
    const pad = new THREE.Group(); pad.name = 'push_pad_assy';
    pad.add(boxMM('push_pad', xH + 0.25, xC - 0.25, -e.padH / 2, e.padH / 2, -e.railD - 0.05, -e.railD + 0.55, 'black'));
    root.add(pad);
    const latch = new THREE.Group(); latch.name = 'rim_latch';
    latch.add(noClash(boxMM('rim_latchbolt', xE - 1.0, xE + e.latchThrow, -0.5, 0.5, -1.6, -0.6, 'internal')));
    root.add(latch);
    root.add(internal(boxMM('mech_internal', xC + 0.5, xE - 0.5, -0.6, 0.6, -e.railD + 0.4, -0.3, 'internal')));
    root.add(anchor('device_cl', 0, 0, 0));
    return {
      root, anchors: {}, actions: ['push'],
      actuate: (n, t) => { if (n === 'push') { pad.position.z = inch(e.padTravel) * t; latch.position.x = -inch(e.latchThrow + 0.1) * t; } },
    };
  },
};

/** Sargent rim strike for 80 Series. Local frame: origin at the strike jamb stop soffit, device CL; -x into the opening; z = 0 at stop face, -z push side. */
export const Sargent80RimStrike: PartDef = {
  id: 'SAR_80_RimStrike', name: '80 Series rim strike', category: 'strike', manufacturer: 'Sargent', series: '80 (8800)',
  description: 'Surface rim strike mounted on the frame stop.',
  params: [{ key: 'finish', label: 'Finish', type: 'select', default: 'US32D / 630 Satin Stainless', options: [] }],
  published: () => [],
  docs: [],
  assumptions: ['Rim strike 2-1/2" tall, 7/8" projection: estimate.'],
  build: (p) => {
    const root = new THREE.Group(); root.name = 'rim_strike';
    root.add(boxMM('rim_strike_body', -0.875, 0, -1.25, 1.25, -1.75, -0.1, String(p.finish || 'US32D / 630 Satin Stainless')));
    return { root, anchors: {} };
  },
};
