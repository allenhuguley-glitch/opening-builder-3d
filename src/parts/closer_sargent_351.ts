import * as THREE from 'three';
import type { PartDef } from '../core/types';
import { boxMM, cyl, anchor, roundRect, extrude } from '../core/geom';
import { inch } from '../core/units';

/**
 * Sargent 351 surface closer, parallel arm (P9 / CPS style). Mounted on the push side, top rail.
 * Local frame: origin at the PINION axis, y up, body on the door face; +x toward the lock edge, -z away from the door.
 * main_arm pivots at the pinion; forearm pivots at the elbow; shoe is fixed to the frame head stop.
 * The assembly solves the linkage (two-circle intersection) for each door angle.
 */
export const C351 = { bodyL: 12.25, bodyH: 2.5, bodyD: 2.25, mainArm: 10, foreArm: 8, pinionFromEnd: 1.5, armDrop: 0.4 };

export const Sargent351: PartDef = {
  id: 'SAR_351_Closer_PA', name: '351 Series surface closer, parallel arm', category: 'closer', manufacturer: 'Sargent', series: '351',
  description: 'Grade 1 cast iron surface closer, adjustable spring size 1-6, parallel arm (push side) mounting.',
  params: [
    { key: 'arm', label: 'Arm', type: 'select', default: 'P9 parallel arm', options: ['P9 parallel arm', 'CPS cush stop'] },
    { key: 'size', label: 'Spring size', type: 'select', default: '3', options: ['1', '2', '3', '4', '5', '6'] },
    { key: 'finish', label: 'Finish', type: 'select', default: 'Aluminum 689', options: [] },
  ],
  published: () => [
    { key: 'L', label: 'Body length', value: C351.bodyL, tol: 0.03, measure: { kind: 'size', node: 'closer_body', axis: 'x' }, source: 'ASSUMPTION — confirm on 351 cut sheet', status: 'unverified' },
    { key: 'H', label: 'Body height', value: C351.bodyH, tol: 0.03, measure: { kind: 'size', node: 'closer_body', axis: 'y' }, source: 'ASSUMPTION — confirm on 351 cut sheet', status: 'unverified' },
    { key: 'D', label: 'Body projection', value: C351.bodyD, tol: 0.03, measure: { kind: 'size', node: 'closer_body', axis: 'z' }, source: 'ASSUMPTION — confirm on 351 cut sheet', status: 'unverified' },
  ],
  docs: [
    { kind: 'catalog', title: 'Sargent 351 Series closers', url: 'https://www.sargentlock.com/en/products/door-closers/351-series' },
    { kind: 'install', title: 'Sargent 351 installation instructions', url: 'https://www.sargentlock.com/en/support/installation-instructions' },
  ],
  assumptions: ['Body 12-1/4" x 2-1/2" x 2-1/4", main arm 10", forearm 8", pinion 1-1/2" from body end: estimates until the 351 template is loaded.'],
  build: (p) => {
    const fin = String(p.finish || 'Aluminum 689');
    const c = C351;
    const root = new THREE.Group(); root.name = 'SAR_351';
    const x0 = -c.pinionFromEnd, x1 = c.bodyL - c.pinionFromEnd;
    const body = extrude('closer_body', roundRect(c.bodyL, c.bodyH, 0.35, (x0 + x1) / 2, -c.bodyH / 2), c.bodyD, fin);
    body.geometry.translate(0, 0, -inch(c.bodyD));
    root.add(body);
    root.add(cyl('pinion', 0.6, 0.35, 'y', 0, 0.17, -c.bodyD / 2, 'steel'));
    root.add(boxMM('valve_cover', x1 - 1.2, x1 - 0.2, -c.bodyH + 0.3, -0.3, -c.bodyD - 0.05, -c.bodyD, 'black'));
    // arms are built pointing +x from their pivot; assembly rotates them about y
    const main = new THREE.Group(); main.name = 'main_arm';
    main.add(boxMM('main_arm_bar', 0, c.mainArm, 0.0, 0.25, -0.375, 0.375, 'black'));
    main.position.set(0, inch(c.armDrop), inch(-c.bodyD / 2));
    const fore = new THREE.Group(); fore.name = 'forearm';
    fore.add(boxMM('forearm_bar', 0, c.foreArm, 0.25, 0.45, -0.3, 0.3, 'black'));
    fore.add(cyl('elbow_pin', 0.4, 0.5, 'y', 0, 0.25, 0, 'steel'));
    const shoe = new THREE.Group(); shoe.name = 'shoe';
    shoe.add(boxMM('shoe_bracket', -1.25, 1.25, 0.45, 0.95, -0.75, 0.75, 'black'));
    root.add(main, fore, shoe);
    return { root, anchors: { pinion: anchor('pinion_axis', 0, 0, -c.bodyD / 2) } };
  },
};
