import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { isDesktop } from '../io/docs';

/**
 * Blender-generated models. Prebuilt models ship inside the program (models/*.glb + manifest .json).
 * Anything else is generated on request by Blender on the user's computer (desktop app), then cached in
 * <AppData>/models/<name>/. Blender coordinates (inches, Z up) are exported to glTF (meters, Y up):
 * Blender (x, y, z)  ->  three (x, z, -y).
 */
import type { ModelJob, Manifest, LoadedModel } from './types';
export type { ModelJob, Manifest, LoadedModel } from './types';
import { hasApproved, withDefinition } from './definitions';
const glbs = import.meta.glob('../../models/*.glb', { query: '?url', import: 'default', eager: true }) as Record<string, string>;
const mans = import.meta.glob('../../models/*.json', { import: 'default', eager: true }) as Record<string, Manifest>;
const base = (p: string) => p.split('/').pop()!.replace(/\.(glb|json)$/, '');
export const PREBUILT: Record<string, { url: string; manifest: Manifest }> = {};
for (const [p, url] of Object.entries(glbs)) { const n = base(p); const m = Object.entries(mans).find(([q]) => base(q) === n)?.[1]; if (m) PREBUILT[n] = { url, manifest: m }; }

const cache = new Map<string, LoadedModel>();
/** Forget models built this session (after a definition version is approved or rolled back). */
export const clearModelCache = () => cache.clear();
const loader = new GLTFLoader();

function prepare(scene: THREE.Group) {
  scene.traverse((o) => {
    const ud = o.userData;
    if (ud.obm_component) ud.component = ud.obm_component;
    o.userData.basePos = o.position.clone();
    o.userData.baseQuat = o.quaternion.clone();
    const m = o as THREE.Mesh;
    if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; if (ud.obm_internal) ud.internal = true; }
  });
  return scene;
}

/** A prebuilt model is used only when it was built in the finish asked for (finishes are materials, so a
 *  different finish is rebuilt by Blender on the desktop; the browser version falls back to the prebuilt one). */
// a prebuilt model is used only if it matches the finish and was built from the definition still in use
const prebuiltFits = (name: string, job?: ModelJob) =>
  !!PREBUILT[name] && (!isDesktop() || ((!job?.finish || PREBUILT[name].manifest.finish === job.finish) && !hasApproved(PREBUILT[name].manifest.family)));

export async function loadModel(name: string, job?: ModelJob): Promise<LoadedModel> {
  const key = job?.finish ? `${name}@${job.finish}` : name;
  const c = cache.get(key);
  if (c) return { ...c, scene: cloneModel(c.scene) };
  let lm: LoadedModel;
  if (prebuiltFits(name, job)) {
    const g = await loader.loadAsync(PREBUILT[name].url);
    lm = { name, scene: prepare(g.scene as THREE.Group), manifest: PREBUILT[name].manifest, origin: 'prebuilt' };
  } else {
    if (!job) throw new Error(`No prebuilt model ${name} and no build job`);
    const { glb, manifest } = await generate(job);
    const g = await loader.parseAsync(glb, '');
    lm = { name, scene: prepare(g.scene as THREE.Group), manifest, origin: 'generated' };
  }
  cache.set(key, lm);
  return { ...lm, scene: cloneModel(lm.scene) };
}

export function cloneModel(s: THREE.Group): THREE.Group {
  const c = s.clone(true) as THREE.Group;
  c.traverse((o) => { o.userData = { ...o.userData, basePos: o.position.clone(), baseQuat: o.quaternion.clone() }; });
  return c;
}

export const blenderPath = () => localStorage.getItem('obm.blender') ?? '';
export const setBlenderPath = (p: string) => localStorage.setItem('obm.blender', p);

/** Desktop: run Blender in the background with the bundled build scripts. */
export async function generate(job: ModelJob, force = false): Promise<{ glb: ArrayBuffer; manifest: Manifest }> {
  if (!isDesktop()) throw new Error('Generating new models needs the desktop app (it runs Blender on this computer). The browser version shows prebuilt models only.');
  const { invoke } = await import('@tauri-apps/api/core');
  job = withDefinition(job);
  const r = await invoke<{ glb_path: string; manifest: string }>('generate_model', { job: JSON.stringify(job), name: job.name, blender: blenderPath() || null, force });
  const { readFile } = await import('@tauri-apps/plugin-fs');
  const bytes = await readFile(r.glb_path);
  return { glb: bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer, manifest: JSON.parse(r.manifest) };
}

export async function findBlender(): Promise<string> {
  if (!isDesktop()) return '';
  const { invoke } = await import('@tauri-apps/api/core');
  return invoke<string>('find_blender', { blender: blenderPath() || null });
}

export { b2t, explode, components, applyMotion, elbow, poseCloser } from './motion';

/** Build again in Blender even if a cached copy exists (used after the document reader changes values). */
export async function buildFresh(job: ModelJob): Promise<LoadedModel> {
  const { glb, manifest } = await generate(job, true);
  const g = await loader.parseAsync(glb, '');
  const lm: LoadedModel = { name: job.name, scene: prepare(g.scene as THREE.Group), manifest, origin: 'generated' };
  cache.set(job.finish ? `${job.name}@${job.finish}` : job.name, lm);
  return { ...lm, scene: cloneModel(lm.scene) };
}
