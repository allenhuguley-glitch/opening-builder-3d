import * as THREE from 'three';
import * as G from '../core/geom';
import { inch } from '../core/units';
import { registerPart } from '../core/registry';
import type { PartDef } from '../core/types';

/**
 * Part scripting: write new parts in JavaScript inside the app, with no AI and no internet.
 * The script receives `api` and must return a PartDef. Saved scripts load at startup.
 */
export const API = { THREE, inch, ...G };
const KEY = 'obm.scripts';

export const EXAMPLE = `// New part: Rockwood-style wall stop (example). All dimensions in inches.
// Available: api.box, api.boxMM, api.cyl, api.extrude, api.roundRect, api.group, api.anchor, api.inch, api.THREE
return {
  id: 'USER_WallStop_Example',
  name: 'Wall stop, concave, 2-1/2" dia (example script)',
  category: 'stop', manufacturer: 'User script', series: 'Example',
  description: 'Built from a script in the Script tab.',
  params: [
    { key: 'dia', label: 'Diameter', type: 'number', default: 2.5, unit: 'in', step: 0.125 },
    { key: 'proj', label: 'Projection', type: 'number', default: 1.0, unit: 'in', step: 0.125 },
  ],
  published: (p) => [
    { key: 'd', label: 'Diameter', value: p.dia, tol: 0.01, measure: { kind: 'diameter', node: 'base', plane: 'xy' }, source: 'Script', status: 'unverified' },
  ],
  docs: [],
  build: (p) => {
    const root = new api.THREE.Group(); root.name = 'wall_stop';
    root.add(api.cyl('base', p.dia, 0.25, 'z', 0, 0, 0.125, 'US26D / 626 Satin Chrome'));
    root.add(api.cyl('body', p.dia * 0.7, p.proj - 0.25, 'z', 0, 0, 0.25 + (p.proj - 0.25) / 2, 'US26D / 626 Satin Chrome'));
    root.add(api.cyl('bumper', p.dia * 0.6, 0.15, 'z', 0, 0, p.proj, 'black'));
    return { root, anchors: {} };
  },
};`;

export function runScript(src: string): PartDef {
  // eslint-disable-next-line no-new-func
  const def = new Function('api', src)(API) as PartDef;
  if (!def || !def.id || typeof def.build !== 'function') throw new Error('Script must return a part definition with id and build()');
  def.params ??= []; def.docs ??= []; def.published ??= () => [];
  registerPart(def);
  return def;
}

export const savedScripts = (): Record<string, string> => JSON.parse(localStorage.getItem(KEY) ?? '{}');
export function saveScript(id: string, src: string) { const s = savedScripts(); s[id] = src; localStorage.setItem(KEY, JSON.stringify(s)); }
export function deleteScript(id: string) { const s = savedScripts(); delete s[id]; localStorage.setItem(KEY, JSON.stringify(s)); }
export function loadSavedScripts() { for (const src of Object.values(savedScripts())) { try { runScript(src); } catch (e) { console.warn('script failed', e); } } }
