import * as THREE from 'three';
import type { PartDef } from '../core/types';
import { boxMM, extrude, anchor, noClash } from '../core/geom';
import { inch, getN } from '../core/units';

/**
 * ASA strike (ANSI A115 frame prep), 4-7/8" x 1-1/4" with curved lip.
 * Local frame: origin at strike center on the frame rabbet face; +x points into the opening (toward the door edge);
 * z = 0 at the frame stop face, plate spans z ∈ [0, 1.25] toward the pull face. Plate is mortised: x ∈ [-t, 0].
 */
export const ASAStrike: PartDef = {
  id: 'GEN_ASA_Strike_4-7-8', name: 'ASA strike 4-7/8" x 1-1/4", curved lip', category: 'strike',
  manufacturer: 'Generic (ANSI A115)', series: 'ASA',
  description: 'Standard strike for mortise and cylindrical locks in steel frames.',
  params: [
    { key: 'lip', label: 'Lip length from stop face', type: 'number', default: 1.25, unit: 'in', step: 0.0625 },
    { key: 'finish', label: 'Finish', type: 'select', default: 'US26D / 626 Satin Chrome', options: [] },
  ],
  published: () => [
    { key: 'h', label: 'Strike height', value: 4.875, tol: 0.01, measure: { kind: 'size', node: 'strike_plate', axis: 'y' }, source: 'ANSI A115.1 / A115.2 strike prep', status: 'unverified' },
    { key: 'w', label: 'Strike width', value: 1.25, tol: 0.01, measure: { kind: 'size', node: 'strike_plate', axis: 'z' }, source: 'ANSI A115 strike prep', status: 'unverified' },
  ],
  docs: [{ kind: 'template', title: 'ANSI/BHMA A115 frame prep', url: 'https://www.buildershardware.com/' }],
  assumptions: ['Latch opening 1-1/8" x 2-1/8" and lip curve are estimates.'],
  build: (p) => {
    const fin = String(p.finish || 'US26D / 626 Satin Chrome');
    const t = 0.078, H = 4.875, W = 1.25;
    const root = new THREE.Group(); root.name = 'strike';
    // plate with latch opening: build as 4 bars around the opening
    const g = new THREE.Group(); g.name = 'strike_plate';
    const oz0 = 0.06, oz1 = 0.06 + 0.9, oy = 1.0625;
    g.add(boxMM('strike_top', -t, 0, oy, H / 2, 0, W, fin));
    g.add(boxMM('strike_bot', -t, 0, -H / 2, -oy, 0, W, fin));
    g.add(boxMM('strike_left', -t, 0, -oy, oy, 0, oz0, fin));
    g.add(boxMM('strike_right', -t, 0, -oy, oy, oz1, W, fin));
    root.add(g);
    // curved lip beyond the plate toward the pull face (extends past frame rabbet edge)
    // curved lip toward the pull face (simplified as a flat lip; ASSUMPTION)
    root.add(noClash(boxMM('strike_lip', -t, 0.25, -0.55, 0.55, W, W + Number(p.lip ?? 1.25) - 1.25 + 0.4, fin)));
    root.add(noClash(boxMM('strike_box', -0.9, -t, -oy, oy, oz0, oz1, 'steel')));
    root.add(anchor('strike_center', 0, 0, 0));
    return { root, anchors: {} };
  },
};

/** Rockwood K1050 kick plate, 0.050" stainless, beveled 3 sides. Local: origin at plate bottom-center on door face; plate toward -z (push side face). */
export const RockwoodK1050: PartDef = {
  id: 'ROC_K1050_KickPlate', name: 'K1050 kick plate', category: 'protection', manufacturer: 'Rockwood', series: 'K1050',
  description: '.050" thick protection plate, beveled 3 sides, countersunk screw holes.',
  params: [
    { key: 'height', label: 'Height', type: 'number', default: 10, unit: 'in', step: 0.5 },
    { key: 'width', label: 'Width (door width less 2")', type: 'number', default: 33.75, unit: 'in', step: 0.0625 },
    { key: 'finish', label: 'Finish', type: 'select', default: 'US32D / 630 Satin Stainless', options: [] },
  ],
  published: (p) => [
    { key: 't', label: 'Thickness', value: 0.05, tol: 0.002, measure: { kind: 'size', node: 'kick_plate', axis: 'z' }, source: 'Rockwood protection plate catalog', status: 'unverified' },
    { key: 'h', label: 'Height', value: getN(p, 'height'), tol: 0.01, measure: { kind: 'size', node: 'kick_plate', axis: 'y' }, source: 'Ordered size', status: 'verified' },
  ],
  docs: [{ kind: 'catalog', title: 'Rockwood protection plates', url: 'https://www.rockwoodmfg.com/' }],
  build: (p) => {
    const H = getN(p, 'height'), W = getN(p, 'width');
    const root = new THREE.Group(); root.name = 'kick';
    root.add(boxMM('kick_plate', -W / 2, W / 2, 0, H, -0.05, 0, String(p.finish || 'US32D / 630 Satin Stainless')));
    return { root, anchors: {} };
  },
};

/** Pemko 171A saddle threshold. Local: origin at floor, center of opening, threshold centered on z = 0, length along x. */
export const Pemko171A: PartDef = {
  id: 'PEM_171A_Threshold', name: '171A saddle threshold 5" x 1/2"', category: 'threshold', manufacturer: 'Pemko', series: '171A',
  description: 'Aluminum saddle threshold, fluted top, 1:2 beveled edges.',
  params: [
    { key: 'length', label: 'Length', type: 'number', default: 36, unit: 'in', step: 0.0625 },
    { key: 'width', label: 'Width', type: 'number', default: 5, unit: 'in', step: 0.5 },
  ],
  published: () => [
    { key: 'h', label: 'Height', value: 0.5, tol: 0.01, measure: { kind: 'size', node: 'threshold_body', axis: 'y' }, source: 'Pemko catalog 171A', status: 'unverified' },
    { key: 'w', label: 'Width', value: 5, tol: 0.01, measure: { kind: 'size', node: 'threshold_body', axis: 'z' }, source: 'Pemko catalog 171A', status: 'unverified' },
  ],
  docs: [{ kind: 'catalog', title: 'Pemko thresholds', url: 'https://www.pemko.com/' }],
  build: (p) => {
    const L = getN(p, 'length'), W = getN(p, 'width'), h = 0.5;
    const bev = h * 2; // 1:2 bevel
    const m = extrude('threshold_body', [[-W / 2, 0], [W / 2, 0], [W / 2 - bev, h], [-W / 2 + bev, h]], L, 'Aluminum 689');
    m.geometry.rotateY(Math.PI / 2); // shape x -> -z? ; extrude z -> x
    m.geometry.translate(-inch(L / 2), 0, 0);
    m.userData.bevelSlope = 0.5;
    const root = new THREE.Group(); root.name = 'threshold';
    root.add(m);
    return { root, anchors: {} };
  },
};
