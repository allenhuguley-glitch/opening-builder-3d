/** Load the prebuilt Blender models from disk for headless validation (node has no import.meta.glob). */
import * as fs from 'node:fs';
import * as path from 'node:path';
import { createHash } from 'node:crypto';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { LoadedModel, Manifest } from '../src/models/types';
import type { ModelSet } from '../src/assembly/opening';

const DIR = path.join(import.meta.dirname, '..', 'models');
export async function loadNode(name: string, dir = DIR): Promise<LoadedModel> {
  const buf = fs.readFileSync(path.join(dir, name + '.glb'));
  const manifest = JSON.parse(fs.readFileSync(path.join(dir, name + '.json'), 'utf8')) as Manifest;
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const g = await new GLTFLoader().parseAsync(ab as ArrayBuffer, '');
  const scene = g.scene as THREE.Group;
  scene.traverse((o) => { o.userData.basePos = o.position.clone(); o.userData.baseQuat = o.quaternion.clone(); if (o.userData.obm_internal) o.userData.internal = true; });
  return { name, scene, manifest, origin: 'prebuilt', glbHash: createHash('sha256').update(buf).digest('hex') };
}
export const allModelNames = (dir = DIR) => fs.readdirSync(dir).filter((f) => f.endsWith('.glb')).map((f) => f.slice(0, -4));
export async function seedModelSet(): Promise<ModelSet> {
  return {
    hinge: await loadNode('McKinney_TA2714-4.5x4.5_Hinge_NA_v01'),
    lever: await loadNode('Sargent_LNL_Lever_RH_v02'),
    closer: await loadNode('Sargent_351-CPS_Closer_NA_v01'),
    kick: await loadNode('Rockwood_K1050-10x34_KickPlate_NA_v02'),
    threshold: await loadNode('Pemko_171A-36_Threshold_NA_v01'),
    exit: await loadNode('Sargent_8800-F_ExitDevice_RHR_v02'),
    exitPE: await loadNode('Sargent_PE8800-F_ExitDevice_RHR_v02'),
    exitTrim: await loadNode('Sargent_P704WE-L_Trim_RHR_v02'),
    locks: await lockModels(),
    closers: { '351 CPS': await loadNode('Sargent_351-CPS_Closer_NA_v01'), '281 CPS': await loadNode('Sargent_281-CPS_Closer_NA_v01') },
  };
}

/** Prebuilt lock-body skill models by function code. */
export async function lockModels(): Promise<Record<string, LoadedModel>> {
  const out: Record<string, LoadedModel> = {};
  for (const n of allModelNames()) {
    let m = /^Sargent_8200-(\d{4})_LockBody_RH/.exec(n);
    if (m) out[m[1]] = await loadNode(n);
    m = /^Sargent_10XG05-LL_Lockset_RH/.exec(n);
    if (m) out['10G05'] = await loadNode(n);
  }
  return out;
}
