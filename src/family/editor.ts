import { BUNDLED, history, createFamily, addVersion, type Definition, type DefChange, type DefVersion } from '../models/definitions';
import type { ModelJob } from '../models/types';

/** Family editor (step 8): make a part family for a product category nothing covers yet, as a definition built
 *  from the fixed shape operations (blender/obm_define.py), never Python. Saving makes a version (synced through
 *  Dropbox like every other definition version). */

export interface OpInfo { op: string; label: string; help: string; example: Record<string, unknown>; needs: string[] }
/** Every shape operation the one Blender builder knows, with a ready-to-edit example. Sizes are inches;
 *  any value may be a formula of the family's values (e.g. "W/2 - 0.125"). */
export const OPS: OpInfo[] = [
  { op: 'box', label: 'Box', needs: ['bounds'], help: 'A block between x0..x1, y0..y1, z0..z1.', example: { op: 'box', bounds: ['-W/2', 'W/2', 0, 'D', 0, 'H'] } },
  { op: 'prism', label: 'Extrude a profile', needs: ['outline', 'z'], help: 'A closed plan outline [(x, y), ...] extruded from z0 to z1. axis Y: outline is (x, z) extruded along y; X: (y, z) along x; Zm: along z, built in metres like the lock skills.', example: { op: 'prism', outline: 'rounded_rect(-W/2, W/2, 0, D, 0.125)', z: [0, 'H'] } },
  { op: 'cylinder', label: 'Cylinder', needs: ['r', 'z'], help: 'Radius r from z0 to z1 along an axis (Z, Y or X) through center.', example: { op: 'cylinder', r: 'dia/2', z: [0, 'H'], axis: 'Z', center: [0, 0, 0], segments: 64 } },
  { op: 'revolve', label: 'Revolve a profile', needs: ['profile'], help: 'A closed (radius, height) profile turned about an axis through center.', example: { op: 'revolve', profile: '[(0.0005, 0), (dia/2, 0), (dia/2, H), (0.0005, H)]', axis: 'Z', segments: 96 } },
  { op: 'loft', label: 'Loft sections', needs: ['sections'], help: 'Closed sections (same point count) joined in order; ends capped. prism_secs(outline, z0, z1) makes two.', example: { op: 'loft', sections: 'prism_secs(circle(0, 0, dia/2, 64), 0, H)', bevel: 0.02 } },
  { op: 'sweep', label: 'Sweep along a path', needs: ['path', 'stations', 'section', 'point'], help: 'Sections placed along a plan path (lever grips). See the lever_trim family for a full example.', example: { op: 'sweep', path: '[(0, 0), (L, 0)]', stations: '[i * total / 20 for i in range(21)]', section: 'rounded_rect(0, 0.5, -0.25, 0.25, 0.1, 8)', point: '(u + nx * a, v + ny * a, z)' } },
  { op: 'union', label: 'Join solids (boolean)', needs: ['base', 'with'], help: 'The base shape merged with each shape in "with".', example: { op: 'union', base: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] }, with: [{ op: 'box', bounds: [0.5, 1.5, 0, 1, 0, 1] }] } },
  { op: 'difference', label: 'Cut away (holes, slots)', needs: ['base', 'with'], help: 'The base shape with each shape in "with" removed.', example: { op: 'difference', base: { op: 'box', bounds: ['-W/2', 'W/2', 0, 'D', 0, 'H'] }, with: [{ op: 'cylinder', r: 0.1, z: [-0.1, 'H + 0.1'], center: [0, 'D/2', 0] }] } },
  { op: 'intersect', label: 'Keep the overlap', needs: ['base', 'with'], help: 'Only the volume both shapes share.', example: { op: 'intersect', base: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] }, with: [{ op: 'cylinder', r: 0.6, z: [0, 1], center: [0.5, 0.5, 0] }] } },
  { op: 'each', label: 'Repeat (pattern)', needs: ['each'], help: 'The shape once per item of a list; "as" names the item. E.g. screw holes.', example: { op: 'each', each: '[(-1, 0), (1, 0)]', as: ['hx', 'hy'], shape: { op: 'cylinder', r: 0.08, z: [0, 'H'], center: ['hx', 'hy', 0] } } },
  { op: 'use', label: 'Use a template', needs: ['template'], help: 'A named shape from the family\'s templates, with its own "let" values.', example: { op: 'use', template: 'screw', let: { sx: 0, sz: 1 } } },
  { op: 'rotate', label: 'Rotate (and apply)', needs: ['shape', 'deg'], help: 'Turn a shape about the origin by X, Y, Z degrees.', example: { op: 'rotate', deg: [90, 0, 0], shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
  { op: 'bevel', label: 'Round the edges', needs: ['shape', 'width'], help: 'Bevel edges sharper than the angle.', example: { op: 'bevel', width: 0.03, segments: 3, angle: 40, shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
  { op: 'finish', label: 'Bevel + smooth shading', needs: ['shape'], help: 'Bevel (optional) and smooth shading with sharp edges by angle.', example: { op: 'finish', bevel: 0.02, sharp: 35, shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
  { op: 'mirror_z', label: 'Mirror top to bottom', needs: ['shape'], help: 'Flip the mesh in Z when "when" is true.', example: { op: 'mirror_z', when: 'flip', shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
  { op: 'join', label: 'One mesh from several', needs: ['shapes'], help: 'Several solids in one part without a boolean (keep_materials keeps each one\'s material).', example: { op: 'join', keep_materials: true, shapes: [{ op: 'box', bounds: [0, 1, 0, 1, 0, 1] }] } },
  { op: 'remesh', label: 'Fuse (voxel remesh)', needs: ['shape', 'voxel'], help: 'Fuse overlapping solids into one surface (voxel size in inches).', example: { op: 'remesh', voxel: 0.005, shape: { op: 'join', shapes: [] } } },
  { op: 'smooth', label: 'Smooth', needs: ['shape', 'factor', 'iterations'], help: 'Smooth the surface; "weight" (formula of x, y, z) limits it to a region.', example: { op: 'smooth', factor: 0.5, iterations: 6, shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
  { op: 'decimate', label: 'Fewer triangles', needs: ['shape', 'ratio'], help: 'Lighter mesh for the viewer (ratio 1 = unchanged).', example: { op: 'decimate', ratio: 0.2, shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
  { op: 'faces', label: 'Materials by face', needs: ['shape', 'materials', 'index'], help: 'Pick a material per face by a rule of its centre (cx, cy, cz) and normal (nx, ny, nz).', example: { op: 'faces', materials: ['body', 'dark'], index: '1 if cz > H - 0.05 else 0', shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 'H'] } } },
  { op: 'helix', label: 'Coil spring', needs: ['p0', 'p1', 'r', 'wire', 'turns'], help: 'A wire of radius "wire" wound "turns" times at radius r, from point p0 to point p1.', example: { op: 'helix', p0: [0, 0, 0], p1: [1, 0, 0], r: 0.15, wire: 0.02, turns: 8 } },
  { op: 'move', label: 'Move', needs: ['shape', 'by'], help: 'Translate a shape by (x, y, z) inches.', example: { op: 'move', by: [0, 0.5, 0], shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
  { op: 'family_part', label: 'Part of another family', needs: ['family', 'job', 'pick'], help: 'Build another family for a job and keep one part (e.g. the program\'s own lever on an exit trim).', example: { op: 'family_part', family: 'lever_trim', pick: 'Lever', job: { lever: "'L'", rose: "'LN'", hand: "'RH'", finish: 'finish' } } },
  { op: 'tube', label: 'Wire along points', needs: ['points', 'wire'], help: 'A round wire of radius "wire" along a list of 3D points (a wound return spring).', example: { op: 'tube', points: '[(cos(t / 10), 0, sin(t / 10)) for t in range(60)]', wire: 0.016 } },
  { op: 'warp', label: 'Move points by a rule', needs: ['shape'], help: 'Each point moved by formulas of x, y, z (a raked lock front: x - (y - 0.875) * 0.0625).', example: { op: 'warp', x: 'x - (y - 0.875) * 0.0625', y: 'y', z: 'z', shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
  { op: 'mirror', label: 'Mirror through a plane', needs: ['shape'], help: 'Flip the mesh through the plane axis = at (an inside copy of an outside part).', example: { op: 'mirror', axis: 'y', at: 'door / 2', shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
  { op: 'weighted_normal', label: 'Crisp shading', needs: ['shape'], help: 'Weighted normals for hard-edged parts.', example: { op: 'weighted_normal', shape: { op: 'box', bounds: [0, 1, 0, 1, 0, 1] } } },
];
const OP_NAMES = new Set(OPS.map((o) => o.op));
/** Functions formulas may call (must match FUNCS in blender/obm_define.py). */
export const FUNCS = ['min', 'max', 'abs', 'round', 'int', 'float', 'len', 'sum', 'range', 'zip', 'list', 'tuple', 'enumerate', 'sqrt', 'sin', 'cos', 'tan', 'atan2',
  'radians', 'degrees', 'pi', 'floor', 'ceil', 'str', 'dict', 'set', 'sorted', 'hypot', 'asin', 'acos', 'atan', 'circle', 'hull', 'prism_secs', 'swing_linkage', 'swing_pose',
  'rounded_rect', 'strap_outline', 'elbow', 'bezier', 'stack_down', 'True', 'False', 'None', 'and', 'or', 'not', 'in', 'if', 'else', 'for', 'is', 'lambda', 'join', 'track_euler', 'interp', 'smooth_interp', 'xd_rings', 'cyl_rings', 'crowned_rings', 'narrow_rings', 'section', 'rod_case_rings', 'rod_guide_rings', 'rounded_pad_rings', 'escutcheon_rings', 'escutcheon_corners', 'faces', 'finish'];

export const FAMILY_ID = /^[a-z][a-z0-9_]{2,40}$/;
/** Families still built by their skill scripts (blender/families): an editor family cannot take their names. */
export const SCRIPT_FAMILIES = ['exit_80_manual', 'closer_lib', 'exit_lib', 'lockbody_common', 'trim_parts'];

/** A new family to start from: one value table, one part, one check. Every value is required, with no default:
 *  the product's documents give them (nothing is guessed). */
export function newFamily(id: string, description: string, maker = '', category = ''): Definition {
  return {
    family: id, version: 1, status: 'active', description, source: '', estimates: [],
    naming: { manufacturer: maker, series: '', part: category || 'Part' },
    params: {
      W: { label: 'Width', unit: 'in', required: true, find: ['width'] },
      D: { label: 'Depth (projection)', unit: 'in', required: true, find: ['projection', 'depth'] },
      H: { label: 'Height', unit: 'in', required: true, find: ['height'] },
    },
    specs: {},
    derived: {},
    materials: { body: { finish: true, default: 'US26D' } },
    parts: [{ name: 'Body', component: 'Body', item: '1', explode: [0, -1, 0], material: 'body', shape: { op: 'box', bounds: ['-W/2', 'W/2', '-D', 0, 0, 'H'] } }],
    published: [
      { label: 'Width', value: 'W', tol: 0.01, measure: { kind: 'size', node: 'Body', axis: 'x' } },
      { label: 'Height', value: 'H', tol: 0.01, measure: { kind: 'size', node: 'Body', axis: 'z' } }],
  };
}

/** A copy of an existing family to start from (its parts and values), under a new id. */
export function copyFamily(from: Definition, id: string, description: string): Definition {
  const d = JSON.parse(JSON.stringify(from)) as Definition;
  d.family = id; d.version = 1; d.status = 'active'; d.description = description; d.specs = {};
  delete d.reference_jobs; delete d.converted_from;
  return d;
}

export interface Note { level: 'FAIL' | 'WARN' | 'INFO'; where: string; text: string }

/** Names a formula uses (identifiers outside quotes), minus the ones it defines itself (comprehension variables). */
export function formulaNames(f: string): string[] {
  const noStr = f.replace(/'[^']*'|"[^"]*"/g, '');
  const local = new Set<string>();
  for (const m of noStr.matchAll(/for\s+\(?([\w\s,]+?)\)?\s+in\b/g)) for (const n of m[1].split(',')) local.add(n.trim());
  const names = [...noStr.matchAll(/(?<![\w.])([A-Za-z_]\w*)/g)].map((m) => m[1]);
  const KW = new Set(['for', 'in', 'if', 'else', 'and', 'or', 'not', 'is', 'lambda', 'True', 'False', 'None']);
  return [...new Set(names)].filter((n) => !local.has(n) && !KW.has(n));
}

const isFormula = (v: unknown): v is string => typeof v === 'string';

/** Check a definition offline before building it: structure, operations, materials, names in formulas,
 *  checks that point at real parts. FAIL stops a build; WARN is worth a look. */
export function checkDefinition(d: Definition): Note[] {
  const out: Note[] = [];
  const fail = (where: string, text: string) => out.push({ level: 'FAIL', where, text });
  const warn = (where: string, text: string) => out.push({ level: 'WARN', where, text });
  if (!d.family || !FAMILY_ID.test(d.family)) fail('family', 'Family id: lowercase letters, digits and _ (3-41 characters), starting with a letter.');
  if (SCRIPT_FAMILIES.includes(d.family) && !history(d.family).some((v) => v.definition)) fail('family', `${d.family} is built by its skill script; pick another id.`);
  if (!d.params || !Object.keys(d.params).length) fail('params', 'The family needs at least one value.');
  const parts = (d.parts as Record<string, unknown>[] | undefined) ?? [];
  if (!parts.length) fail('parts', 'The family needs at least one part.');
  const mats = (d.materials as Record<string, unknown> | undefined) ?? {};
  const known = new Set<string>([...FUNCS, ...Object.keys(d.params ?? {}), ...Object.keys((d.derived as object) ?? {}), ...Object.keys((d.data as object) ?? {}),
    'part_number', 'spec', 'total', 'sv', 'u', 'v', 'nx', 'ny', 'nz', 'a', 'z', 'x', 'y', 'cx', 'cy', 'cz', 'deg', 'poses', 'max_deg']);
  for (const s of Object.values(d.specs ?? {})) for (const k of Object.keys(s)) known.add(k);
  for (const t of Object.values((d.specs_by as Record<string, Record<string, Record<string, unknown>>>) ?? {})) for (const s of Object.values(t)) for (const k of Object.keys(s)) known.add(k);
  const names = (f: string, where: string, local: Set<string>) => {
    const bad = formulaNames(f).filter((n) => !known.has(n) && !local.has(n));
    if (bad.length) warn(where, `Unknown name${bad.length > 1 ? 's' : ''} ${bad.join(', ')} in "${f.length > 60 ? f.slice(0, 57) + '...' : f}"`);
  };
  const walkVals = (v: unknown, where: string, local: Set<string>) => {
    if (isFormula(v)) names(v, where, local);
    else if (Array.isArray(v)) v.forEach((x) => walkVals(x, where, local));
  };
  const loopNames = (o: Record<string, unknown>, local: Set<string>) => {
    const l = new Set(local);
    if (o.as) for (const n of ([] as string[]).concat(o.as as string | string[])) l.add(n);
    if (o.let) for (const n of Object.keys(o.let as object)) l.add(n);
    return l;
  };
  const shape = (s: unknown, where: string, local: Set<string>) => {
    if (!s || typeof s !== 'object') { fail(where, 'A shape must be an operation, e.g. {"op": "box", ...}.'); return; }
    const o = s as Record<string, unknown>;
    if (!OP_NAMES.has(o.op as string)) { fail(where, `Unknown operation "${o.op}". Known: ${[...OP_NAMES].join(', ')}.`); return; }
    const info = OPS.find((x) => x.op === o.op)!;
    for (const n of info.needs) if (!(n in o) && !(n === 'shape' && 'shapes' in o)) fail(where, `${o.op} needs "${n}".`);
    if (o.material !== undefined && typeof o.material === 'string' && !(o.material in mats) && !formulaNames(o.material).some((n) => known.has(n) || local.has(n))) fail(where, `Material "${o.material}" is not in the family's materials.`);
    const l = loopNames(o, local);
    if (o.each !== undefined) walkVals(o.each, where, local);
    if (o.let) for (const f of Object.values(o.let as object)) walkVals(f, where, l);
    for (const [k, v] of Object.entries(o)) {
      if (['op', 'material', 'as', 'let', 'each', 'template', 'materials', 'axis', 'keep_materials', 'finish', 'caps'].includes(k)) continue;
      if (k === 'shape' || k === 'base') shape(v, `${where} > ${k}`, l);
      else if (k === 'with' || k === 'shapes') (v as unknown[]).forEach((x, i) => shape(x, `${where} > ${k} ${i + 1}`, l));
      else if (k === 'template') continue;
      else walkVals(v, `${where} > ${k}`, ['section', 'point'].includes(k) ? new Set([...l, 'a', 'z']) : l);
    }
    if (o.op === 'use' && !((d.templates as Record<string, unknown> | undefined) ?? {})[o.template as string]) fail(where, `Template "${o.template}" is not in the family's templates.`);
    if (o.op === 'faces') for (const m of (o.materials as string[]) ?? []) if (!(m in mats)) fail(where, `Material "${m}" is not in the family's materials.`);
  };
  const partNames: string[] = [];
  parts.forEach((p, i) => {
    const where = `part ${i + 1} (${p.name ?? '?'})`;
    if (!p.name) fail(where, 'Every part needs a name.');
    else partNames.push(String(p.name));
    if (!p.material || !(String(p.material) in mats)) fail(where, `Material "${p.material ?? ''}" is not in the family's materials.`);
    if (!p.component) warn(where, 'No component text (the parts-manual description shown in the parts table).');
    const l = loopNames(p, new Set());
    if (p.each !== undefined) walkVals(p.each, where, new Set());
    if (p.let) for (const f of Object.values(p.let as object)) walkVals(f, where, l);
    for (const k of ['explode', 'location', 'rotation', 'scale', 'if']) if (p[k] !== undefined) walkVals(p[k], `${where} > ${k}`, l);
    shape(p.shape, where, l);
  });
  for (const [k, f] of Object.entries((d.derived as Record<string, unknown>) ?? {})) walkVals(f, `derived ${k}`, new Set());
  const pub = (d.published as Record<string, unknown>[] | undefined) ?? [];
  if (!pub.length) warn('published', 'No published checks: the validators have nothing to measure against the documents.');
  const matches = (node: string) => partNames.some((n) => n === node || (n.includes('{') && new RegExp('^' + n.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace(/\{[^}]+\}/g, '.+') + '$').test(node)));
  pub.forEach((c, i) => {
    const m = (c.measure as Record<string, string>) ?? {};
    for (const k of ['node', 'a', 'b']) if (m[k] && !matches(m[k])) fail(`check ${i + 1} (${c.label})`, `Measures "${m[k]}", which is not a part name.`);
    walkVals(c.value, `check ${i + 1} (${c.label})`, new Set());
  });
  for (const [k, p] of Object.entries(d.params ?? {})) if (!p.label) warn(`value ${k}`, 'No label.');
  for (const [sp, vals] of Object.entries(d.specs ?? {})) {
    const miss = Object.entries(d.params).filter(([k, p]) => p.required && (p.default === undefined || p.default === null) && (vals[k] === undefined || vals[k] === null)).map(([k]) => k);
    if (miss.length) warn(`product ${sp}`, `No value yet for ${miss.join(', ')} (required; it cannot be built until the document's value is entered).`);
    if (!vals.source) warn(`product ${sp}`, 'No source document named.');
  }
  if (!d.source) warn('source', 'No source: name the catalog, template or parts manual the values come from.');
  return out;
}

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);
/** What changed between two versions of a definition, for the version history. */
export function diffDefinitions(a: Definition | undefined, b: Definition): DefChange[] {
  const ch: DefChange[] = [];
  const W = 'family editor';
  if (!a) return [{ kind: 'value', label: 'New family made in the family editor', where: W }];
  for (const [k, p] of Object.entries(b.params)) {
    const o = a.params[k];
    if (!o) ch.push({ kind: 'value', key: k, label: `Value added: ${p.label} (${k})`, where: W });
    else if (!same(o.default, p.default)) ch.push({ kind: 'value', key: k, label: `${p.label} (default)`, old: o.default, new: p.default, where: W });
    else if (!same(o, p)) ch.push({ kind: 'value', key: k, label: `${p.label}: settings changed`, where: W });
  }
  for (const k of Object.keys(a.params)) if (!(k in b.params)) ch.push({ kind: 'value', key: k, label: `Value removed: ${a.params[k].label} (${k})`, where: W });
  const sa = a.specs ?? {}, sb = b.specs ?? {};
  for (const [s, vals] of Object.entries(sb)) {
    if (!sa[s]) { ch.push({ kind: 'new_spec', spec: s, label: `New product ${s}`, new: vals, where: String(vals.source ?? W) }); continue; }
    for (const [k, v] of Object.entries(vals)) if (!same(sa[s][k], v)) ch.push({ kind: 'value', spec: s, key: k, label: `${s}: ${k}`, old: sa[s][k], new: v, where: String(vals.source ?? W) });
  }
  for (const s of Object.keys(sa)) if (!(s in sb)) ch.push({ kind: 'value', spec: s, label: `Product removed: ${s}`, where: W });
  const pa = new Map(((a.parts as { name: string }[]) ?? []).map((p) => [p.name, p])), pb = new Map(((b.parts as { name: string }[]) ?? []).map((p) => [p.name, p]));
  for (const [n, p] of pb) if (!pa.has(n)) ch.push({ kind: 'value', label: `Part added: ${n}`, where: W }); else if (!same(pa.get(n), p)) ch.push({ kind: 'value', label: `Part changed: ${n}`, where: W });
  for (const n of pa.keys()) if (!pb.has(n)) ch.push({ kind: 'value', label: `Part removed: ${n}`, where: W });
  for (const k of ['derived', 'data', 'materials', 'templates', 'published', 'motions', 'naming', 'source', 'estimates', 'description'])
    if (!same(a[k], b[k])) ch.push({ kind: 'value', label: `${k[0].toUpperCase() + k.slice(1)} changed`, where: W });
  return ch;
}

/** Save the editor's definition: a new family's version 1, or the next version of an existing one. */
export function saveFamily(d: Definition, note: string): DefVersion {
  const bad = checkDefinition(d).filter((n) => n.level === 'FAIL');
  if (bad.length) throw new Error(`Fix first: ${bad.map((n) => `${n.where}: ${n.text}`).join(' | ')}`);
  const h = history(d.family);
  const exists = !!BUNDLED[d.family] || h.some((v) => v.date);
  if (!exists) return createFamily(d, note || 'New family');
  const last = h.at(-1)!.definition;
  const changes = diffDefinitions(last, d);
  if (!changes.length) throw new Error('Nothing changed since the version in use.');
  return addVersion(d.family, { note: note || `${changes.length} change${changes.length === 1 ? '' : 's'} in the family editor`, changes, definition: d as unknown as Record<string, unknown> });
}

const clean = (s: string) => s.replace(/[^A-Za-z0-9.-]+/g, '');
/** The Blender job for one product of the family (naming MFR_Series-Product_Part_Hand_v01). The draft definition
 *  travels in the job, so a preview never changes the saved family. */
export function productJob(d: Definition, product: { spec?: string; values?: Record<string, unknown>; finish?: string; hand?: string; part_number?: string }, draft = true): ModelJob {
  const n = (d.naming as { manufacturer?: string; series?: string; part?: string }) ?? {};
  const id = product.spec ?? 'custom';
  const name = [clean(n.manufacturer || 'Maker'), `${clean(n.series || d.family)}-${clean(id)}`, clean(n.part || 'Part'), product.hand || 'NA', 'v01'].join('_');
  const job: ModelJob = { family: d.family, name, part_number: product.part_number ?? `${n.series ?? ''} ${id}`.trim(), finish: product.finish };
  if (product.spec) job.spec = product.spec;
  if (product.values && Object.keys(product.values).length) job.params = product.values;
  if (product.hand) job.hand = product.hand;
  if (draft) job.definition = { ...JSON.parse(JSON.stringify(d)), status: 'active' };
  return job;
}

/** Products built from editor families (listed in the Library; models are cached by the desktop app). */
export interface FamilyBuild { name: string; family: string; date: string; job: ModelJob }
const BKEY = 'obm.family.builds';
export const familyBuilds = (): FamilyBuild[] => { try { return JSON.parse(localStorage.getItem(BKEY) ?? '[]'); } catch { return []; } };
export function recordBuild(job: ModelJob) {
  const j = { ...job }; delete j.definition;   // rebuilt from the saved family version
  localStorage.setItem(BKEY, JSON.stringify([...familyBuilds().filter((b) => b.name !== job.name), { name: job.name, family: job.family, date: new Date().toISOString(), job: j }]));
}
