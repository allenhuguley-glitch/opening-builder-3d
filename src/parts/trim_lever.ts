import * as THREE from 'three';
import { cyl, extrude, roundRect, group, boxMM } from '../core/geom';
import { inch } from '../core/units';

/**
 * Returned-end lever + round rose ("L" style), shared by mortise and cylindrical locks.
 * Built for one door face. face = +1 (pull side, +z) or -1 (push side, -z). Origin at the hub axis on the door face.
 * Lever points toward -x (toward the hinge edge). Returns a group whose `lever` child rotates about the hub (z axis).
 * Dimensions marked ASSUMPTION in the owning part def.
 */
export interface LeverDims { roseDia: number; roseProj: number; length: number; proj: number; armW: number; armT: number; returnLen: number }
// Sargent L lever + LN rose per the lever-creator skill (8200 cut sheet p.11): 5" long, 2-3/8" projection, rose 2" x 5/16".
export const L_LEVER: LeverDims = { roseDia: 2.0, roseProj: 0.3125, length: 5.0, proj: 2.375, armW: 1.0, armT: 0.47, returnLen: 2.0625 };

export function buildLeverTrim(name: string, face: 1 | -1, d: LeverDims, finish: string) {
  const g = new THREE.Group(); g.name = name;
  const rose = cyl(`${name}_rose`, d.roseDia, d.roseProj, 'z', 0, 0, face * d.roseProj / 2, finish, 48);
  g.add(rose);
  const lever = new THREE.Group(); lever.name = `${name}_lever`;
  // neck from rose to arm
  const zArm = d.proj - d.armT / 2;
  lever.add(cyl(`${name}_neck`, 0.75, zArm - d.roseProj + d.armT / 2, 'z', 0, 0, face * (d.roseProj + (zArm - d.roseProj + d.armT / 2) / 2), finish));
  // arm: rounded bar in XY extruded along z
  const arm = extrude(`${name}_arm`, roundRect(d.length + 0.375, d.armW, d.armW / 2 - 0.01, -(d.length - 0.375) / 2 + 0, 0), d.armT, finish);
  arm.position.z = inch(face > 0 ? zArm - d.armT / 2 : -(zArm + d.armT / 2));
  lever.add(arm);
  // returned end toward the door
  const rz0 = d.proj - d.armT - d.returnLen + d.armT;
  const ret = face > 0
    ? boxMM(`${name}_return`, -d.length - 0.0, -d.length + d.armW * 0.8, -d.armW / 2, d.armW / 2, d.proj - d.returnLen, d.proj - d.armT / 2, finish)
    : boxMM(`${name}_return`, -d.length, -d.length + d.armW * 0.8, -d.armW / 2, d.armW / 2, -(d.proj - d.armT / 2), -(d.proj - d.returnLen), finish);
  void rz0;
  lever.add(ret);
  g.add(lever);
  return { g, lever };
}

export const rotLever = (lever: THREE.Object3D, face: 1 | -1, t: number) => {
  // lever end moves down when operated (both faces)
  lever.rotation.z = face > 0 ? t * (Math.PI / 4) : t * (Math.PI / 4);
};
export { group };
