import * as THREE from 'three';
import type { LoadedModel } from '../models/types';
import type { Result } from './types';
import { actionsFor, CLOSER } from '../models/animate';
import { poseAll } from '../models/motion';

/**
 * Check 16: fasteners stay on their parts in every pose (person 12/15: "the screw that connects the two closer arms
 * floats during the animation"). Every screw, bolt, nut, washer, pin and rivet is found touching one or more parts at
 * rest (door closed, lever up, bar out). The model is then posed through every animation the viewer plays, the way
 * the viewer plays it (src/models/motion.ts poseAll), and the fastener must still touch each of those parts: the gap
 * may not open by more than ATTACH_TOL. A pivot screw may turn in its arm; it may not leave it. A fastener that
 * touches no part even at rest is floating already.
 *
 * Measured on the exported triangles, never on the builder's numbers. Applies to every kind of model.
 *
 * GUARDRAIL (person 12/15): never loosen ATTACH_TOL, TOUCH_TOL, FASTENER or the pose list to make a model pass.
 */
export const TOUCH_TOL = 0.015;   // in: a fastener touches a part at rest when it is this close (thread clearance)
export const ATTACH_TOL = 0.01;   // in: how far that gap may open in any pose
/** What counts as a fastener (the part's component label or node name). */
export const FASTENER = /\b(screws?|bolts?|nuts?|washers?|pins?|rivets?|studs?)\b/i;
/** Named like a fastener but a working part of the product (a lock's latch bolt or deadbolt, a strike). */
export const NOT_FASTENER = /\b(latch|dead|guard|aux\w*|auxiliary)[ _-]?bolts?\b|\b(latchbolt|deadbolt)\b/i;
/** Poses sampled for each animation (fraction of its full travel); then every animation fully operated at once. */
const STEPS = [0.25, 0.5, 0.75, 1];

const IN = 0.0254;
interface Part { node: THREE.Object3D; label: string; fastener: boolean }

function parts(scene: THREE.Object3D): Part[] {
  const out: Part[] = [];
  scene.traverse((o) => {
    const c = o.userData.obm_component as string | undefined; if (!c) return;
    // the part's own name (label before any "(note)", node name); "(screw pack 63-3482)" does not make a bumper a screw
    const own = [c.replace(/\(.*$/, ''), o.name.replace(/_/g, ' ')];
    out.push({ node: o, label: c, fastener: own.some((t) => FASTENER.test(t)) && !own.some((t) => NOT_FASTENER.test(t)) });
  });
  return out;
}
/** Meshes of one part, not of the parts it carries. */
function ownMeshes(n: THREE.Object3D): THREE.Mesh[] {
  const own = (o: THREE.Object3D) => { let x: THREE.Object3D | null = o; while (x && x !== n) { if (x.userData.obm_component) return false; x = x.parent; } return true; };
  const out: THREE.Mesh[] = [];
  n.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && own(m)) out.push(m); });
  return out;
}
/** World points of a fastener (at most ~400, spread over its vertices), in inches. */
function points(ms: THREE.Mesh[]): THREE.Vector3[] {
  const all: THREE.Vector3[] = [];
  for (const m of ms) { const p = m.geometry.getAttribute('position'); for (let i = 0; i < p.count; i++) all.push(new THREE.Vector3().fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld).divideScalar(IN)); }
  const step = Math.max(1, Math.ceil(all.length / (process.env.ATTACH_ALL ? 1e9 : 400)));
  return all.filter((_, i) => i % step === 0);
}
/** World triangles of a part (inches) with their boxes. */
function tris(ms: THREE.Mesh[]): { t: THREE.Triangle; b: THREE.Box3 }[] {
  const out: { t: THREE.Triangle; b: THREE.Box3 }[] = [];
  for (const m of ms) {
    const p = m.geometry.getAttribute('position'), idx = m.geometry.index; const n = idx ? idx.count : p.count;
    const v = (i: number) => new THREE.Vector3().fromBufferAttribute(p, idx ? idx.getX(i) : i).applyMatrix4(m.matrixWorld).divideScalar(IN);
    for (let i = 0; i + 2 < n; i += 3) { const t = new THREE.Triangle(v(i), v(i + 1), v(i + 2)); out.push({ t, b: new THREE.Box3().setFromPoints([t.a, t.b, t.c]) }); }
  }
  return out;
}
const box = (pts: THREE.Vector3[]) => new THREE.Box3().setFromPoints(pts);
/** Smallest distance (inches) from any of the points to the part's surface; Infinity beyond `limit`. */
function gap1(pts: THREE.Vector3[], T: { t: THREE.Triangle; b: THREE.Box3 }[], limit: number): number {
  const pb = box(pts).expandByScalar(limit);
  const near = T.filter((x) => x.b.intersectsBox(pb)); if (!near.length) return Infinity;
  let best = Infinity; const c = new THREE.Vector3();
  for (const p of pts) for (const x of near) {
    if (x.b.distanceToPoint(p) >= best) continue;
    x.t.closestPointToPoint(p, c); const d = c.distanceTo(p); if (d < best) { best = d; if (best === 0) return 0; }
  }
  return best;
}

/** The poses the viewer can show: each animation at 1/4, 1/2, 3/4 and full travel, then all of them at once. */
/** Surface-to-surface gap between a fastener and a part, measured both ways (each one's corners against the other's
 *  faces), so an edge of the part touching the middle of a screw face counts as touching. */
function gap(fp: THREE.Vector3[], fT: { t: THREE.Triangle; b: THREE.Box3 }[], hT: { t: THREE.Triangle; b: THREE.Box3 }[], limit: number): number {
  const a = gap1(fp, hT, limit); if (a === 0) return 0;
  const fb = box(fp).expandByScalar(limit); const hp: THREE.Vector3[] = [];
  for (const x of hT) if (x.b.intersectsBox(fb)) for (const v of [x.t.a, x.t.b, x.t.c]) if (fb.containsPoint(v)) hp.push(v);
  return hp.length ? Math.min(a, gap1(hp, fT, limit)) : a;
}

export function posesOf(m: LoadedModel): { label: string; values: Record<string, number> }[] {
  const acts = actionsFor(m.manifest); const out: { label: string; values: Record<string, number> }[] = [];
  for (const a of acts) for (const f of STEPS) {
    const v: Record<string, number> = {}; for (const c of a.channels) v[c.motion] = c.to * f;
    out.push({ label: `${a.open} ${Math.round(f * 100)}%`, values: v });
  }
  if (acts.length > 1) { const v: Record<string, number> = {}; for (const a of acts) for (const c of a.channels) v[c.motion] = c.to; out.push({ label: 'every animation fully operated', values: v }); }
  return out;
}

export function attachChecks(m: LoadedModel): Result[] {
  const subj = m.manifest.part_number || m.name;
  const P = parts(m.scene); const F = P.filter((p) => p.fastener); if (!F.length) return [];
  const others = (f: Part) => P.filter((p) => p !== f);
  const rest: Record<string, number> = {};   // the viewer's rest pose: every animation at 0
  for (const a of actionsFor(m.manifest)) for (const c of a.channels) rest[c.motion] = 0;
  poseAll(m.scene, m.manifest, rest, CLOSER); m.scene.updateMatrixWorld(true);
  const meshes = new Map(P.map((p) => [p, ownMeshes(p.node)]));
  // at rest: which parts each fastener touches
  const hosts = new Map<Part, { p: Part; d0: number }[]>();
  const loose: string[] = [];
  for (const f of F) {
    const fm = meshes.get(f)!; if (!fm.length) continue;
    const pts = points(fm), fT = tris(fm); const hs: { p: Part; d0: number }[] = [];
    for (const o of others(f)) { const om = meshes.get(o)!; if (!om.length) continue; const d = gap(pts, fT, tris(om), TOUCH_TOL); if (d <= TOUCH_TOL) hs.push({ p: o, d0: d }); }
    if (!hs.length) loose.push(f.node.name); else hosts.set(f, hs);
  }
  const out: Result[] = [];
  out.push({ suite: 'Attach', subject: subj, check: 'Fasteners touch a part at rest', status: loose.length ? 'FAIL' : 'PASS', expected: `every fastener within ${TOUCH_TOL}" of a part`,
    measured: loose.length ? `${loose.length} touch nothing: ${loose.slice(0, 6).join(', ')}${loose.length > 6 ? ', …' : ''}` : `${F.length} fasteners on their parts` });
  // through every pose. FAIL: the fastener comes off every part it touched at rest (it floats), or comes off the part
  // that carries it in the file (its parent). WARN: a working part moves away from a fastener that stays on another
  // part (a piston sliding past a valve screw): listed for the person's review, it does not block Verified.
  const poses = posesOf(m); const off: string[] = [], away: string[] = []; let worst = 0;
  for (const ps of poses) {
    poseAll(m.scene, m.manifest, ps.values, CLOSER); m.scene.updateMatrixWorld(true);
    const cache = new Map<Part, ReturnType<typeof tris>>();
    const T = (p: Part) => cache.get(p) ?? cache.set(p, tris(meshes.get(p)!)).get(p)!;
    for (const [f, hs] of hosts) {
      const pts = points(meshes.get(f)!), fT = T(f);
      const left = hs.map((h) => { const d = gap(pts, fT, T(h.p), h.d0 + ATTACH_TOL + 0.5); return { h, open: d - h.d0, d }; }).filter((x) => x.open > ATTACH_TOL);
      const say = (x: (typeof left)[number]) => `${f.node.name} leaves ${x.h.p.node.name} by ${Number.isFinite(x.d) ? x.open.toFixed(3) + '"' : 'over 0.5"'} (${ps.label})`;
      for (const x of left) worst = Math.max(worst, Math.min(x.open, 99));
      if (left.length === hs.length) off.push(`${say(left[0])}${hs.length > 1 ? ` and ${hs.length - 1} other part${hs.length > 2 ? 's' : ''}: floats` : ': floats'}`);
      else for (const x of left) (x.h.p.node === f.node.parent ? off : away).push(say(x));
    }
  }
  poseAll(m.scene, m.manifest, rest, CLOSER); m.scene.updateMatrixWorld(true);
  const list = (a: string[]) => `${a.length} times: ${a.slice(0, 4).join('; ')}${a.length > 4 ? '; …' : ''}`;
  if (poses.length) {
    out.push({ suite: 'Attach', subject: subj, check: 'Fasteners stay on their parts in every pose', status: off.length ? 'FAIL' : 'PASS', expected: `no fastener floats (gap opens ≤ ${ATTACH_TOL}") in ${poses.length} poses`,
      measured: off.length ? list(off) : `largest opening ${worst.toFixed(3)}"` });
    if (away.length) out.push({ suite: 'Attach', subject: subj, check: 'Working parts moving away from a fastener', status: 'WARN', measured: list(away), note: 'the fastener stays on another part; shown for review' });
  }
  return out;
}
