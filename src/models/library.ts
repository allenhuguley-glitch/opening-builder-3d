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
import { tagXray } from './xray';
const glbs = import.meta.glob('../../models/*.glb', { query: '?url', import: 'default', eager: true }) as Record<string, string>;
const mans = import.meta.glob('../../models/*.json', { import: 'default', eager: true }) as Record<string, Manifest>;
const base = (p: string) => p.split('/').pop()!.replace(/\.(glb|json)$/, '');
export const PREBUILT: Record<string, { url: string; manifest: Manifest }> = {};
for (const [p, url] of Object.entries(glbs)) { const n = base(p); const m = Object.entries(mans).find(([q]) => base(q) === n)?.[1]; if (m) PREBUILT[n] = { url, manifest: m }; }

const cache = new Map<string, LoadedModel>();
/** Forget models built this session (after a definition version is approved or rolled back). */
export const clearModelCache = () => cache.clear();
const loader = new GLTFLoader();

function prepare(scene: THREE.Group, family?: string) {
  tagXray(scene, family);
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

/** A part number made of several products (a lock set: lock body + the trim on each side the function has).
 *  Each piece is its own file (built and cached on its own); the set places them together:
 *  job.components = [{ role, job, mount?, inside?, mirror_x?, note? }]. Trim goes on the body's mounts
 *  (LeverOutside / LeverInside) and only on the sides the body's function has trim (manifest.trim). */
export interface SetPiece { role: 'body' | 'trim'; job?: ModelJob; mount?: string; side?: 'outside' | 'inside'; mirror_x?: boolean; missing?: string }
const IN = 0.0254;
async function loadSet(name: string, job: ModelJob): Promise<LoadedModel> {
  const pieces = job.components as SetPiece[];
  const bodyPiece = pieces.find((p) => p.role === 'body')!;
  const body = await loadModel(bodyPiece.job!.name, bodyPiece.job);
  const root = new THREE.Group(); root.name = name;
  body.scene.name = 'body'; root.add(body.scene);
  const man: Manifest = JSON.parse(JSON.stringify(body.manifest));
  const sides = (man as unknown as { trim?: Record<string, boolean> }).trim ?? { outside: true, inside: true };
  const est = [...(man.estimates ?? [])];
  const files = [{ role: 'body', name: body.name }];
  for (const p of pieces.filter((x) => x.role === 'trim')) {
    const side = p.side ?? 'outside';
    if (!sides[side]) continue;                               // the function has no trim on this side (parts manual)
    if (!p.job) { if (p.missing) est.push(`${side} trim: ${p.missing}`); continue; }
    const t = await loadModel(p.job.name, p.job);
    const at = (man.mounts?.[p.mount ?? (side === 'inside' ? 'LeverInside' : 'LeverOutside')] ?? [0, side === 'inside' ? 1.75 : 0, 0]);
    // Blender (x, y, z) inches -> three (x, z, -y) metres; the inside trim is the outside one mirrored through the door
    const g = new THREE.Group(); g.name = `${side} trim`;
    g.add(t.scene);
    const doorY = side === 'inside' ? at[1] : 0;
    g.scale.set(p.mirror_x ? -1 : 1, 1, side === 'inside' ? -1 : 1);
    g.position.set(at[0] * IN, at[2] * IN, side === 'inside' ? -doorY * IN : 0);
    t.scene.traverse((o) => { o.userData.basePos = o.position.clone(); o.userData.baseQuat = o.quaternion.clone(); if (o.name && (o as THREE.Mesh).isMesh) o.name = `${side[0].toUpperCase() + side.slice(1)} ${o.name}`; });
    root.add(g);
    for (const [k, v] of Object.entries(t.manifest.geometry ?? {})) (man.geometry ??= {})[`${side[0].toUpperCase() + side.slice(1)} ${k}`] = v;
    for (const e of t.manifest.estimates ?? []) est.push(`${side} trim: ${e}`);
    files.push({ role: `${side} trim`, name: t.name });
  }
  man.estimates = [...new Set(est)];
  man.part_number = job.part_number ?? man.part_number;
  man.job = job;
  (man as unknown as { files: unknown }).files = files;
  return { name, scene: root, manifest: man, origin: body.origin };
}

export async function loadModel(name: string, job?: ModelJob): Promise<LoadedModel> {
  if (job?.family === 'set') return loadSet(name, job);
  const key = job?.finish ? `${name}@${job.finish}` : name;
  const c = cache.get(key);
  if (c) return { ...c, scene: cloneModel(c.scene) };
  let lm: LoadedModel;
  if (prebuiltFits(name, job)) {
    const buf = await (await fetch(PREBUILT[name].url)).arrayBuffer();
    const g = await loader.parseAsync(buf, '');
    lm = { name, scene: prepare(g.scene as THREE.Group, PREBUILT[name].manifest.family), manifest: PREBUILT[name].manifest, origin: 'prebuilt', glbHash: await sha256(buf) };
  } else {
    if (!job) throw new Error(`No prebuilt model ${name} and no build job`);
    const { glb, manifest } = await generate(job);
    const g = await loader.parseAsync(glb, '');
    lm = { name, scene: prepare(g.scene as THREE.Group, manifest.family), manifest, origin: 'generated' };
  }
  cache.set(key, lm);
  return { ...lm, scene: cloneModel(lm.scene) };
}

/** sha256 of a file's bytes, hex (the same digest scripts/inspect-models.ts takes in node). */
export async function sha256(buf: ArrayBuffer): Promise<string> {
  const d = await crypto.subtle.digest('SHA-256', buf);
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, '0')).join('');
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

export { b2t, explode, components, applyMotion, elbow, poseCloser, poseAll, addShowcase } from './motion';

/** Build again in Blender even if a cached copy exists (used after the document reader changes values). */
export async function buildFresh(job: ModelJob): Promise<LoadedModel> {
  const { glb, manifest } = await generate(job, true);
  const g = await loader.parseAsync(glb, '');
  const lm: LoadedModel = { name: job.name, scene: prepare(g.scene as THREE.Group, manifest.family), manifest, origin: 'generated' };
  cache.set(job.finish ? `${job.name}@${job.finish}` : job.name, lm);
  return { ...lm, scene: cloneModel(lm.scene) };
}
