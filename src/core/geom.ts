import * as THREE from 'three';
import { inch } from './units';

/** Shared PBR materials. Finishes are materials only (per project convention), never separate models. */
export const FINISHES: Record<string, { color: number; metalness: number; roughness: number }> = {
  'US26D / 626 Satin Chrome': { color: 0xb8bcc0, metalness: 0.9, roughness: 0.35 },
  'US32D / 630 Satin Stainless': { color: 0xc4c6c8, metalness: 0.9, roughness: 0.3 },
  'US10B / 613 Oil Rubbed Bronze': { color: 0x3a2a1e, metalness: 0.7, roughness: 0.45 },
  'US3 / 605 Bright Brass': { color: 0xd6b45a, metalness: 1, roughness: 0.2 },
  'Black 622': { color: 0x1a1a1a, metalness: 0.4, roughness: 0.6 },
  'Aluminum 689': { color: 0xa9adb1, metalness: 0.8, roughness: 0.4 },
};
export const FINISH_NAMES = Object.keys(FINISHES);

const cache = new Map<string, THREE.MeshStandardMaterial>();
export function mat(name: string): THREE.MeshStandardMaterial {
  let m = cache.get(name);
  if (m) return m;
  const f = FINISHES[name];
  if (f) m = new THREE.MeshStandardMaterial({ color: f.color, metalness: f.metalness, roughness: f.roughness });
  else if (name === 'door-paint') m = new THREE.MeshStandardMaterial({ color: 0x7c8a96, roughness: 0.6 });
  else if (name === 'wood') m = new THREE.MeshStandardMaterial({ color: 0xb08856, roughness: 0.55 });
  else if (name === 'frame-paint') m = new THREE.MeshStandardMaterial({ color: 0x5a6570, roughness: 0.5, metalness: 0.2 });
  else if (name === 'steel') m = new THREE.MeshStandardMaterial({ color: 0x9a9ea3, metalness: 0.8, roughness: 0.4 });
  else if (name === 'internal') m = new THREE.MeshStandardMaterial({ color: 0xc9a24a, metalness: 0.7, roughness: 0.4 });
  else if (name === 'gyp') m = new THREE.MeshStandardMaterial({ color: 0xcfcac0, roughness: 0.9 });
  else if (name === 'black') m = new THREE.MeshStandardMaterial({ color: 0x1b1b1b, roughness: 0.6 });
  else m = new THREE.MeshStandardMaterial({ color: 0xaaaaaa });
  cache.set(name, m);
  return m;
}

function named<T extends THREE.Object3D>(o: T, name: string): T { o.name = name; return o; }

/** Box by inches: size and center (in inches). */
export function box(name: string, sx: number, sy: number, sz: number, cx = 0, cy = 0, cz = 0, material = 'steel') {
  const m = new THREE.Mesh(new THREE.BoxGeometry(inch(sx), inch(sy), inch(sz)), mat(material));
  m.position.set(inch(cx), inch(cy), inch(cz));
  return named(m, name);
}
/** Box from min/max corners in inches. */
export function boxMM(name: string, x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, material = 'steel') {
  return box(name, x1 - x0, y1 - y0, z1 - z0, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, material);
}
/** Cylinder along an axis, diameter/length in inches. */
export function cyl(name: string, dia: number, len: number, axis: 'x' | 'y' | 'z', cx = 0, cy = 0, cz = 0, material = 'steel', seg = 32) {
  const g = new THREE.CylinderGeometry(inch(dia / 2), inch(dia / 2), inch(len), seg);
  if (axis === 'x') g.rotateZ(Math.PI / 2);
  if (axis === 'z') g.rotateX(Math.PI / 2);
  const m = new THREE.Mesh(g, mat(material));
  m.position.set(inch(cx), inch(cy), inch(cz));
  return named(m, name);
}
/** Extrude a 2D outline (inches, in XY) by depth along +Z (inches), with optional round holes. */
export function extrude(name: string, pts: [number, number][], depth: number, material = 'steel',
  holes: { x: number; y: number; d: number }[] = [], bevel = 0) {
  const s = new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(inch(x), inch(y))));
  for (const h of holes) {
    const p = new THREE.Path();
    p.absarc(inch(h.x), inch(h.y), inch(h.d / 2), 0, Math.PI * 2, true);
    s.holes.push(p);
  }
  const g = new THREE.ExtrudeGeometry(s, {
    depth: inch(depth), curveSegments: 24,
    bevelEnabled: bevel > 0, bevelThickness: inch(bevel), bevelSize: inch(bevel), bevelSegments: 2,
  });
  return named(new THREE.Mesh(g, mat(material)), name);
}
/** Rounded rectangle outline helper (inches). */
export function roundRect(w: number, h: number, r: number, cx = 0, cy = 0): [number, number][] {
  const pts: [number, number][] = [];
  const q = 6;
  const corners: [number, number, number][] = [
    [cx + w / 2 - r, cy + h / 2 - r, 0], [cx - w / 2 + r, cy + h / 2 - r, 90],
    [cx - w / 2 + r, cy - h / 2 + r, 180], [cx + w / 2 - r, cy - h / 2 + r, 270],
  ];
  for (const [x, y, a0] of corners)
    for (let i = 0; i <= q; i++) {
      const a = ((a0 + (90 * i) / q) * Math.PI) / 180;
      pts.push([x + r * Math.cos(a), y + r * Math.sin(a)]);
    }
  return pts;
}
export function group(name: string, ...kids: THREE.Object3D[]) {
  const g = new THREE.Group(); g.name = name; kids.forEach((k) => g.add(k)); return g;
}
export function anchor(name: string, x: number, y: number, z: number) {
  const o = new THREE.Object3D(); o.name = name; o.position.set(inch(x), inch(y), inch(z)); return o;
}
/** Mark a node as allowed to intersect fixed geometry (bolts into strikes, mortised parts). */
export function noClash<T extends THREE.Object3D>(o: T): T { o.userData.noClash = true; return o; }
export function internal<T extends THREE.Object3D>(o: T): T { o.userData.internal = true; return o; }
