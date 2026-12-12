import * as THREE from 'three';
import type { PartDef } from '../core/types';
import { boxMM, cyl, extrude, internal, noClash, anchor } from '../core/geom';
import { inch, getN } from '../core/units';
import { buildLeverTrim, L_LEVER } from './trim_lever';

/**
 * Sargent 8200 mortise lock with LNL lever (L rose).
 * Local frame: origin at the lock edge face at the lever hub centerline, mid-thickness.
 * +x points out of the door edge toward the strike (door interior is x < 0); +z = pull side.
 */
export const FUNCTIONS_8200: Record<string, { label: string; cyl: boolean; deadbolt: boolean; turn: boolean }> = {
  '8205': { label: 'Office / entry', cyl: true, deadbolt: false, turn: false },
  '8204': { label: 'Storeroom', cyl: true, deadbolt: false, turn: false },
  '8215': { label: 'Passage', cyl: false, deadbolt: false, turn: false },
  '8265': { label: 'Privacy (deadbolt + thumbturn)', cyl: false, deadbolt: true, turn: true },
  '8225': { label: 'Dormitory / exit (deadbolt)', cyl: true, deadbolt: true, turn: true },
  '8237': { label: 'Classroom', cyl: true, deadbolt: false, turn: false },
};

const D = {
  backset: 2.75, frontW: 1.25, frontH: 8, frontT: 0.125, caseDepth: 4.0, caseH: 6.0, caseT: 0.875,
  latchThrow: 0.75, latchH: 1.125, latchW: 0.625, deadThrow: 1.0, cylOffset: -2.25, latchOffset: 0, cylDia: 1.125,
};

export const Sargent8200: PartDef = {
  id: 'SAR_8200_MortiseLock_LNL',
  name: '8200 Series mortise lock, LNL lever',
  category: 'lock',
  manufacturer: 'Sargent',
  series: '8200',
  description: 'ANSI A156.13 Grade 1 mortise lock with L rose and returned-end lever. Case, front, bolts, hubs and cylinder are separate parts.',
  params: [
    { key: 'function', label: 'Function', type: 'select', default: '8205', options: Object.keys(FUNCTIONS_8200) },
    { key: 'doorT', label: 'Door thickness', type: 'number', default: 1.75, unit: 'in', step: 0.0625 },
    { key: 'finish', label: 'Finish', type: 'select', default: 'US26D / 626 Satin Chrome', options: [] },
  ],
  published: () => {
    const cat = 'Sargent 8200 catalog / template';
    return [
      { key: 'bs', label: 'Backset', value: D.backset, tol: 0.01, measure: { kind: 'offset', face: 'front', side: 'max', center: 'trim_pull_rose', axis: 'x' }, source: cat, status: 'unverified' },
      { key: 'fw', label: 'Armored front width', value: D.frontW, tol: 0.01, measure: { kind: 'size', node: 'front', axis: 'z' }, source: cat, status: 'unverified' },
      { key: 'fh', label: 'Armored front height', value: D.frontH, tol: 0.01, measure: { kind: 'size', node: 'front', axis: 'y' }, source: cat, status: 'unverified' },
      { key: 'lt', label: 'Latchbolt throw', value: D.latchThrow, tol: 0.01, measure: { kind: 'reach', from: 'front', to: 'latchbolt', axis: 'x', side: 'max' }, source: cat, status: 'unverified' },
      { key: 'rd', label: 'Rose diameter', value: L_LEVER.roseDia, tol: 0.02, measure: { kind: 'diameter', node: 'trim_pull_rose', plane: 'xy' }, source: 'Sargent LN rose 2" x 5/16" (lever-creator skill)', status: 'unverified' },
    ];
  },
  docs: [
    { kind: 'catalog', title: 'Sargent 8200 Series mortise locks', url: 'https://www.sargentlock.com/en/products/mortise-locks/8200-series' },
    { kind: 'template', title: 'Sargent templates', url: 'https://www.sargentlock.com/en/support/templates' },
  ],
  assumptions: [
    'Case 6" x 4" x 7/8", lever hub level with latchbolt, cylinder 2-1/4" below hub: estimates pending the 8200 template.',
    'Lock case, front, bolts and cylinder are placeholders until the 8200 template and parts manual are loaded. The L lever and LN rose follow the lever-creator skill.',
  ],
  build: (p) => {
    const fn = FUNCTIONS_8200[String(p.function)] ?? FUNCTIONS_8200['8205'];
    const T = getN(p, 'doorT');
    const fin = String(p.finish || 'US26D / 626 Satin Chrome');
    const root = new THREE.Group(); root.name = 'SAR_8200';
    const front = boxMM('front', -D.frontT, 0, -D.frontH / 2, D.frontH / 2, -D.frontW / 2, D.frontW / 2, fin);
    const lockCase = internal(boxMM('case', -D.caseDepth, -D.frontT, -D.caseH / 2, D.caseH / 2, -D.caseT / 2, D.caseT / 2, 'steel'));
    // latchbolt with bevel facing push side (-z) so it rides the strike lip on closing
    const lb = new THREE.Group(); lb.name = 'latch_assy';
    const latchShape = extrude('latchbolt', [[-0.6, -D.latchW / 2], [D.latchThrow - 0.3, -D.latchW / 2], [D.latchThrow, D.latchW / 2 - 0.05], [D.latchThrow, D.latchW / 2], [-0.6, D.latchW / 2]], D.latchH, 'internal');
    // shape in (x, z) extruded along +y: rotate so extrude axis -> y
    latchShape.geometry.rotateX(-Math.PI / 2); // (x,y,z)->(x, z, -y): shape-y -> -z ; flip below
    latchShape.geometry.scale(1, 1, -1);
    latchShape.geometry.translate(0, inch(D.latchOffset - D.latchH / 2), 0);
    lb.add(noClash(latchShape));
    const aux = noClash(boxMM('aux_deadlatch', -0.5, 0.375, D.latchOffset + D.latchH / 2 + 0.25, D.latchOffset + D.latchH / 2 + 0.75, -0.2, 0.2, 'internal'));
    root.add(front, lockCase, lb, aux);
    const hub = internal(boxMM('hub', -D.backset - 0.35, -D.backset + 0.35, -0.35, 0.35, -D.caseT / 2, D.caseT / 2, 'internal'));
    const spindle = internal(boxMM('spindle', -D.backset - 0.16, -D.backset + 0.16, -0.16, 0.16, -T / 2 - 0.5, T / 2 + 0.5, 'steel'));
    root.add(hub, spindle);
    let dbolt: THREE.Object3D | null = null;
    if (fn.deadbolt) {
      dbolt = noClash(boxMM('deadbolt', -1.0, D.deadThrow, D.cylOffset - 0.5, D.cylOffset + 0.5, -0.25, 0.25, 'internal'));
      root.add(dbolt);
    }
    const tp = buildLeverTrim('trim_pull', 1, L_LEVER, fin);
    tp.g.position.set(inch(-D.backset), 0, inch(T / 2));
    const tq = buildLeverTrim('trim_push', -1, L_LEVER, fin);
    tq.g.position.set(inch(-D.backset), 0, inch(-T / 2));
    root.add(tp.g, tq.g);
    if (fn.cyl) {
      // cylinder on the outside (push side, keyed side for office function)
      const c = new THREE.Group(); c.name = 'cylinder_assy';
      c.add(cyl('cylinder_collar', 1.375, 0.3125, 'z', -D.backset, D.cylOffset, -T / 2 - 0.156, fin, 40));
      c.add(cyl('cylinder_face', D.cylDia, 0.06, 'z', -D.backset, D.cylOffset, -T / 2 - 0.34, fin, 40));
      c.add(boxMM('keyway', -D.backset - 0.04, -D.backset + 0.04, D.cylOffset - 0.25, D.cylOffset + 0.25, -T / 2 - 0.375, -T / 2 - 0.36, 'black'));
      c.add(internal(cyl('cylinder_body', D.cylDia, 1.25, 'z', -D.backset, D.cylOffset, -T / 2 + 0.3, 'internal', 32)));
      root.add(c);
    }
    if (fn.turn) {
      const tt = new THREE.Group(); tt.name = 'thumbturn';
      tt.add(cyl('turn_rose', 1.75, 0.25, 'z', -D.backset, D.cylOffset, T / 2 + 0.125, fin));
      tt.add(boxMM('turn_wing', -D.backset - 0.2, -D.backset + 0.2, D.cylOffset - 0.6, D.cylOffset + 0.6, T / 2 + 0.25, T / 2 + 0.75, fin));
      root.add(tt);
    }
    const anchors = { hub: anchor('hub_axis', -D.backset, 0, 0), latch: anchor('latch_cl', 0, D.latchOffset, 0) };
    Object.values(anchors).forEach((a) => root.add(a));
    return {
      root, anchors,
      actions: ['lever', ...(fn.deadbolt ? ['deadbolt'] : [])],
      actuate: (name, t) => {
        if (name === 'lever') {
          tp.lever.rotation.z = t * Math.PI / 4;
          tq.lever.rotation.z = t * Math.PI / 4;
          lb.position.x = -inch(D.latchThrow) * t;
        }
        if (name === 'deadbolt' && dbolt) dbolt.position.x = -inch(D.deadThrow) * (1 - t);
      },
    };
  },
};
export const LOCK_8200_DIMS = D;
