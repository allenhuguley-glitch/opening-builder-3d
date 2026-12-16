import * as THREE from 'three';
import type { LoadedModel } from '../models/types';
import type { Result } from './types';
import sargentLevers from '../data/sargent-lever-outlines.json';

/**
 * Shape checks (Inspector checks 13 and 14, docs/INSPECTOR.md). Matching the printed sizes is not enough (lesson of
 * 12/15: the Sargent L lever was Verified on its length and projection while its outline missed the catalog drawing,
 * and the first A-W levers had creases the person could see). These checks measure the exported triangles, never the
 * builder's own numbers.
 *
 *  13 Plan outline vs the document drawing: the lever handle seen from above (u along the lever from the back of the
 *     shank, v off the door) against the drawing's outline, scaled to the printed sizes (where the drawing and the
 *     printed numbers disagree the numbers win; how far that moved the drawing is reported, and shown on the overlay).
 *  14 Surface evenness: no crease or fold on the handle's surface (two neighbouring faces turning more than 60°).
 *
 * Limits (reviewer 12/15): the builder and check 13 use the same traced outline, so a bad trace is caught only by the
 * person's overlay approval (check 15); elevation (heights) is not compared with a document here.
 *
 * GUARDRAIL (person 12/15): never loosen OUTLINE_TOL, CREASE_DEG, the reference outlines or the node lists to make a
 * model pass. A model that fails is reported and drops to Modeled; fix the model, or ask the person.
 */
export const OUTLINE_TOL = 0.06;      // in: largest gap between the model's plan outline and the drawing's
export const OUTLINE_SKIP_V = 0.6;    // in: next to the rose (v below this) the drawing shows the shank, not the handle
export const CREASE_DEG = 60;         // a smooth cast/forged handle never turns this much between two faces
export const CREASE_SKIP_V = 0.35;    // in: the end of the neck inside the rose (a flat cut, hidden)

interface OutlineRef { hub_u: number; outline: [number, number][]; print_over_drawing?: number }
interface RefRule { re: RegExp; node: string; doc: string; ref: (m: RegExpMatchArray) => OutlineRef | undefined }

/** Lever handles that have a recorded drawing outline. Add a row when a drawing is traced (scripts/trace-*.py). */
export const OUTLINE_REFS: RefRule[] = [
  { re: /^Sargent_LN([ABEFJLPW])_Lever_(RH|LH)_v\d+$/, node: 'Lever', doc: 'SARGENT 8200 catalog 90115 (MDI 1004639) p.11 plan drawing',
    ref: (m) => (sargentLevers.levers as unknown as Record<string, OutlineRef>)[m[1]] },
];

/** Which parts of which families are lever handles (checks 13-15 apply to every model that has one). */
export const HANDLE_NODES: Record<string, RegExp> = {
  lever_trim: /^Lever$/,
  lever_cr_ml2000: /^\w+ Lever$/,
  lock_10x: /^Lever (Outside|Inside)\b/,
};

/** Families whose files may have no handle at all (a cylindrical lock body ordered body only). */
export const HANDLE_OPTIONAL = new Set(['lock_10x']);

const IN = 0.0254;
function handleNodes(m: LoadedModel): THREE.Object3D[] {
  const re = HANDLE_NODES[m.manifest.family]; if (!re) return [];
  const out: THREE.Object3D[] = [];
  m.scene.traverse((o) => { if (re.test(o.name.replace(/_/g, ' '))) out.push(o); });
  return out;
}
/** World triangles of one part (not of parts it carries), in Blender inches: [x, y, z] per vertex. */
function triangles(n: THREE.Object3D): number[][][] {
  n.updateWorldMatrix(true, true);
  const own = (o: THREE.Object3D) => { let x: THREE.Object3D | null = o; while (x && x !== n) { if (x.userData.obm_component || x.userData.component) return false; x = x.parent; } return true; };
  const tris: number[][][] = []; const v = new THREE.Vector3();
  n.traverse((o) => {
    const mesh = o as THREE.Mesh; if (!mesh.isMesh || !own(mesh)) return;
    const p = mesh.geometry.getAttribute('position'); const idx = mesh.geometry.index;
    const get = (i: number) => { v.fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld); return [v.x / IN, -v.z / IN, v.y / IN]; };   // three -> Blender axes
    const n3 = idx ? idx.count : p.count;
    for (let i = 0; i < n3; i += 3) tris.push([0, 1, 2].map((k) => get(idx ? idx.getX(i + k) : i + k)));
  });
  return tris;
}

// ---- plan raster (0.01" grid) ----
const G = 0.01, U0 = -1.5, V0 = -0.5, W = 900, H = 500;
function fillTri(mask: Uint8Array, a: number[], b: number[], c: number[]) {
  const xs = [a[0], b[0], c[0]].map((x) => (x - U0) / G), ys = [a[1], b[1], c[1]].map((y) => (y - V0) / G);
  const x0 = Math.max(0, Math.floor(Math.min(...xs))), x1 = Math.min(W - 1, Math.ceil(Math.max(...xs)));
  const y0 = Math.max(0, Math.floor(Math.min(...ys))), y1 = Math.min(H - 1, Math.ceil(Math.max(...ys)));
  const d = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0]); if (Math.abs(d) < 1e-12) return;
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    const px = x + 0.5, py = y + 0.5;
    const l1 = ((xs[1] - px) * (ys[2] - py) - (xs[2] - px) * (ys[1] - py)) / d;
    const l2 = ((xs[2] - px) * (ys[0] - py) - (xs[0] - px) * (ys[2] - py)) / d;
    if (l1 >= -1e-9 && l2 >= -1e-9 && 1 - l1 - l2 >= -1e-9) mask[y * W + x] = 1;
  }
}
function fillPoly(mask: Uint8Array, poly: [number, number][]) {
  for (let y = 0; y < H; y++) {
    const py = V0 + (y + 0.5) * G; const xs: number[] = [];
    for (let i = 0; i < poly.length; i++) {
      const [ax, ay] = poly[i], [bx, by] = poly[(i + 1) % poly.length];
      if ((ay > py) !== (by > py)) xs.push(ax + (py - ay) * (bx - ax) / (by - ay));
    }
    xs.sort((p, q) => p - q);
    for (let k = 0; k + 1 < xs.length; k += 2) for (let x = Math.max(0, Math.ceil((xs[k] - U0) / G - 0.5)); x <= Math.min(W - 1, Math.floor((xs[k + 1] - U0) / G - 0.5)); x++) mask[y * W + x] = 1;
  }
}
function edgePix(mask: Uint8Array): [number, number][] {
  const out: [number, number][] = [];
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) {
    const i = y * W + x; if (!mask[i]) continue;
    if (!mask[i - 1] || !mask[i + 1] || !mask[i - W] || !mask[i + W]) out.push([x, y]);
  }
  return out;
}
function gaps(from: [number, number][], to: [number, number][]): number[] {
  const cell = new Map<number, [number, number][]>(); const C = 8;
  for (const p of to) { const k = Math.floor(p[0] / C) * 10000 + Math.floor(p[1] / C); (cell.get(k) ?? cell.set(k, []).get(k)!).push(p); }
  return from.map(([x, y]) => {
    let best = Infinity;
    for (let r = 0; r < 60 && best > (r - 1) * C; r++) {
      for (let cx = Math.floor(x / C) - r; cx <= Math.floor(x / C) + r; cx++) for (let cy = Math.floor(y / C) - r; cy <= Math.floor(y / C) + r; cy++) {
        if (Math.max(Math.abs(cx - Math.floor(x / C)), Math.abs(cy - Math.floor(y / C))) !== r) continue;
        for (const [qx, qy] of cell.get(cx * 10000 + cy) ?? []) best = Math.min(best, Math.hypot(qx - x, qy - y));
      }
    }
    return best * G;
  });
}

export interface OutlineGap { max: number; p95: number; n: number }
/** Largest gap (both ways) between a plan triangle set and an outline polygon, beyond v = OUTLINE_SKIP_V. */
export function outlineGap(tris: number[][][], poly: [number, number][]): OutlineGap {
  const a = new Uint8Array(W * H), b = new Uint8Array(W * H);
  for (const t of tris) fillTri(a, t[0], t[1], t[2]);
  fillPoly(b, poly);
  const keep = (p: [number, number]) => V0 + (p[1] + 0.5) * G >= OUTLINE_SKIP_V;
  const ea = edgePix(a).filter(keep), eb = edgePix(b).filter(keep);
  const d = [...gaps(ea, edgePix(b)), ...gaps(eb, edgePix(a))].sort((p, q) => p - q);
  return { max: d.length ? d[d.length - 1] : Infinity, p95: d.length ? d[Math.floor(d.length * 0.95)] : Infinity, n: d.length };
}

/** Largest turn between neighbouring faces (degrees) and how many edges turn more than CREASE_DEG. */
export function creases(tris: number[][][], skip: (p: number[]) => boolean) {
  const key = (p: number[]) => p.map((x) => Math.round(x * 2000)).join(',');   // weld at 0.0005"
  const nrm = tris.map(([a, b, c]) => {
    const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; const l = Math.hypot(...n);
    return l > 1e-12 ? n.map((x) => x / l) : null;
  });
  const edges = new Map<string, number[]>();
  tris.forEach((t, i) => {
    if (!nrm[i]) return;
    for (let k = 0; k < 3; k++) {
      const p = t[k], q = t[(k + 1) % 3]; if (skip(p) && skip(q)) continue;
      const a = key(p), b = key(q); if (a === b) continue;
      const e = a < b ? a + '|' + b : b + '|' + a; (edges.get(e) ?? edges.set(e, []).get(e)!).push(i);
    }
  });
  let worst = 0, over = 0, open = 0; let at: number[] = [];
  for (const fs of edges.values()) {
    if (fs.length !== 2) { open++; continue; }    // a seam or a gap: not a closed, smooth surface
    const [n1, n2] = [nrm[fs[0]]!, nrm[fs[1]]!];
    const ang = Math.acos(Math.max(-1, Math.min(1, n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2]))) * 180 / Math.PI;
    if (ang > CREASE_DEG) over++;
    if (ang > worst) { worst = ang; at = tris[fs[0]][0]; }
  }
  return { worst, over, open, at };
}

export function shapeChecks(m: LoadedModel): Result[] {
  const fam = m.manifest.family; const nodes = handleNodes(m);
  // a lever family the checks don't know, or a handle family whose handle part isn't found, is never passed silently
  if (!nodes.length) {
    if ((HANDLE_NODES[fam] && !HANDLE_OPTIONAL.has(fam)) || (!HANDLE_NODES[fam] && /lever/i.test(fam))) return [{ suite: 'Shape', subject: m.manifest.part_number || m.name, check: 'Plan outline vs drawing', status: 'FAIL',
      measured: HANDLE_NODES[fam] ? 'no handle part found under the names this family uses' : `family ${fam} is not in the handle list (src/validate/shape.ts HANDLE_NODES)` }];
    return [];
  }
  m.scene.updateMatrixWorld(true);
  const subj = m.manifest.part_number || m.name; const out: Result[] = [];
  const lh = /_LH_/.test(m.name);
  const rule = OUTLINE_REFS.find((r) => r.re.test(m.name));
  for (const n of nodes) {
    const tris = triangles(n);
    // plan coordinates: u along the lever from the hub side, v off the door (Blender -y)
    if (rule && n.name === rule.node) {
      const ref = rule.ref(m.name.match(rule.re)!);
      if (!ref) { out.push({ suite: 'Shape', subject: subj, check: 'Plan outline vs drawing', status: 'FAIL', measured: 'reference outline missing', ref: rule.doc }); continue; }
      const plan = tris.map((t) => t.map((p) => [lh ? ref.hub_u + p[0] : ref.hub_u - p[0], -p[1]]));
      const g = outlineGap(plan, ref.outline);
      out.push({ suite: 'Shape', subject: subj, check: 'Plan outline vs drawing', status: g.max <= OUTLINE_TOL ? 'PASS' : 'FAIL',
        expected: `≤ ${OUTLINE_TOL}" from the drawing outline (scaled to the printed sizes)`, measured: `largest gap ${g.max.toFixed(3)}", 95% within ${g.p95.toFixed(3)}"`, ref: rule.doc,
        note: ref.print_over_drawing !== undefined ? `printed sizes moved the drawing's outline up to ${ref.print_over_drawing}" (numbers win; shown on the overlay)` : undefined });
    } else {
      out.push({ suite: 'Shape', subject: subj, check: `Plan outline vs drawing (${n.name})`, status: 'WARN', measured: 'no drawing outline recorded for this handle yet: shape not compared with a document' });
    }
    const c = creases(tris, (p) => -p[1] < CREASE_SKIP_V);
    out.push({ suite: 'Shape', subject: subj, check: `Surface evenness (${n.name})`, status: c.over || c.open ? 'FAIL' : 'PASS', expected: `no two neighbouring faces turn more than ${CREASE_DEG}°`,
      measured: (c.over ? `${c.over} creased edges, worst ${c.worst.toFixed(0)}° at (${c.at.map((x) => x.toFixed(2)).join(', ')})"` : `largest turn ${c.worst.toFixed(0)}°`) + (c.open ? `; ${c.open} open or seam edges (not one closed surface)` : '') });
  }
  return out;
}
