import * as THREE from 'three';
import type { PartDef, Params } from '../core/types';
import { extrude, cyl, group, anchor, noClash, roundRect } from '../core/geom';
import { inch, getN } from '../core/units';

/**
 * McKinney TA2714 — 5-knuckle, 2 ball bearing, standard weight, full mortise template butt hinge.
 * Local frame: pin axis = Y through origin (origin at hinge mid-height). Closed (folded) position:
 * door leaf in x ∈ [0, gauge], frame leaf in x ∈ [-gauge, 0], both extend from the pin toward -Z.
 * Door leaf swings about +Y. Leaves are separate parts (leaf_door, leaf_frame, pin, bearings, screws).
 */
export const HINGE_SIZES: Record<string, { h: number; w: number; g: number; k: number; holes: number }> = {
  // h = leaf height, w = open width, g = leaf gauge, k = knuckle diameter (assumption), holes per leaf
  '4-1/2 x 4-1/2': { h: 4.5, w: 4.5, g: 0.134, k: 0.53, holes: 4 },
  '4-1/2 x 4': { h: 4.5, w: 4.0, g: 0.134, k: 0.53, holes: 4 },
  '5 x 4-1/2': { h: 5.0, w: 4.5, g: 0.146, k: 0.56, holes: 4 },
  '4 x 4': { h: 4.0, w: 4.0, g: 0.130, k: 0.50, holes: 4 },
};

function leaf(name: string, s: typeof HINGE_SIZES[string], side: 1 | -1, knuckles: number[], finish: string, square: boolean) {
  const g = new THREE.Group(); g.name = name;
  const half = s.w / 2;
  const u0 = s.k / 2 - 0.02; // plate starts just inside the knuckle
  const plateW = half - u0;
  // plate outline in (u, v): u along leaf width from pin, v along height
  const r = square ? 0.001 : 0.25;
  const outline = roundRect(plateW, s.h, r, u0 + plateW / 2, 0);
  // template hole pattern (ASSUMPTION: staggered 4-hole pattern per ANSI A156.7 template, verify against template)
  const holeU = [u0 + plateW * 0.38, u0 + plateW * 0.72, u0 + plateW * 0.38, u0 + plateW * 0.72];
  const holeV = [s.h * 0.39, s.h * 0.13, -s.h * 0.13, -s.h * 0.39];
  const holes = holeU.slice(0, s.holes).map((u, i) => ({ x: u, y: holeV[i], d: 0.25 }));
  const plate = extrude(`${name}_plate`, outline, s.g, finish, holes);
  // map (u, v, t) -> (x = t, y = v, z = -u)
  plate.geometry.rotateY(Math.PI / 2);
  if (side < 0) plate.position.x = -inch(s.g);
  g.add(plate);
  const kl = s.h / 5;
  for (const i of knuckles) {
    const yc = s.h / 2 - kl * (i + 0.5);
    g.add(cyl(`${name}_knuckle${i + 1}`, s.k, kl - 0.01, 'y', 0, yc, 0, finish));
  }
  // flat-head machine screws #12 x 1/2 (heads only, seated in countersinks)
  holes.forEach((h, i) => {
    const sc = cyl(`${name}_screw${i + 1}`, 0.43, 0.06, 'x', 0, h.y, -h.x, finish, 16);
    sc.position.x = inch(side > 0 ? s.g - 0.03 : -s.g + 0.03);
    g.add(noClash(sc));
  });
  return { g, holes };
}

export const McKinneyTA2714: PartDef = {
  id: 'MCK_TA2714_Hinge',
  name: 'TA2714 Full Mortise Butt Hinge, 5 knuckle, 2 ball bearing',
  category: 'hinge',
  manufacturer: 'McKinney',
  series: 'TA2714',
  description: 'Standard weight, 5 knuckle, ball bearing template hinge for medium frequency doors.',
  params: [
    { key: 'size', label: 'Size (H x W)', type: 'select', default: '4-1/2 x 4-1/2', options: Object.keys(HINGE_SIZES) },
    { key: 'nrp', label: 'Non-removable pin (NRP)', type: 'bool', default: false },
    { key: 'square', label: 'Square corners', type: 'bool', default: true },
    { key: 'finish', label: 'Finish', type: 'select', default: 'US26D / 626 Satin Chrome', options: [] },
  ],
  published: (p: Params) => {
    const s = HINGE_SIZES[String(p.size)];
    const src = 'McKinney catalog, TA2714 page (size table)';
    return [
      { key: 'h', label: 'Leaf height', value: s.h, tol: 0.01, measure: { kind: 'size', node: 'leaf_door_plate', axis: 'y' }, source: src, status: 'unverified' },
      { key: 'w', label: 'Open width (2 x pin to leaf edge)', value: s.w / 2, tol: 0.01, measure: { kind: 'reach', from: 'pin', to: 'leaf_door_plate', axis: 'z', side: 'min' }, source: src + ' (half width)', status: 'unverified' },
      { key: 'g', label: 'Leaf gauge', value: s.g, tol: 0.003, measure: { kind: 'size', node: 'leaf_door_plate', axis: 'x' }, source: src, status: 'unverified' },
      { key: 'k', label: 'Knuckle diameter', value: s.k, tol: 0.01, measure: { kind: 'diameter', node: 'leaf_frame_knuckle1', plane: 'xz' }, source: 'ASSUMPTION — confirm on template', status: 'unverified' },
    ];
  },
  docs: [
    { kind: 'catalog', title: 'McKinney hinge catalog', url: 'https://www.assaabloydss.com/en/local/dss/brands/mckinney' },
    { kind: 'template', title: 'ANSI A156.7 template hinge dimensions', url: 'https://www.buildershardware.com/' },
  ],
  assumptions: [
    'Knuckle diameter and screw-hole pattern are estimates until checked against the McKinney template.',
    'Bearings placed at the joints between knuckles 1-2 and 3-4.',
  ],
  build: (p) => {
    const s = HINGE_SIZES[String(p.size)];
    const fin = String(p.finish || 'US26D / 626 Satin Chrome');
    const root = new THREE.Group(); root.name = 'MCK_TA2714';
    const fl = leaf('leaf_frame', s, -1, [0, 2, 4], fin, !!p.square).g;
    const dl = leaf('leaf_door', s, 1, [1, 3], fin, !!p.square).g;
    const pin = noClash(cyl('pin', s.k * 0.45, s.h + 0.02, 'y', 0, 0, 0, 'steel', 16));
    const tips = group('tips',
      cyl('tip_top', s.k, 0.12, 'y', 0, s.h / 2 + 0.06, 0, fin),
      cyl('tip_bottom', s.k, 0.12, 'y', 0, -s.h / 2 - 0.06, 0, fin));
    const kl = s.h / 5;
    const bearings = group('bearings',
      noClash(cyl('bearing1', s.k * 0.9, 0.02, 'y', 0, s.h / 2 - kl, 0, 'internal', 20)),
      noClash(cyl('bearing2', s.k * 0.9, 0.02, 'y', 0, s.h / 2 - 3 * kl, 0, 'internal', 20)));
    bearings.userData.internal = true;
    root.add(fl, dl, pin, tips, bearings);
    if (p.nrp) fl.add(noClash(cyl('nrp_set_screw', 0.1, 0.2, 'z', 0, s.h / 2 - kl * 2.5, -s.k / 2, 'steel', 8)));
    const anchors = { pin_axis: anchor('pin_axis', 0, 0, 0) };
    root.add(anchors.pin_axis);
    return {
      root, anchors, actions: ['swing'],
      actuate: (name, t) => { if (name === 'swing') dl.rotation.y = -t * Math.PI * 0.5; },
    };
  },
};
