import type { PartDef, Params } from './types';

const parts = new Map<string, PartDef>();
const listeners = new Set<() => void>();

export function registerPart(def: PartDef) {
  parts.set(def.id, def);
  listeners.forEach((f) => f());
}
export const getPart = (id: string) => parts.get(id);
export const allParts = () => [...parts.values()];
export const onRegistryChange = (f: () => void) => listeners.add(f);

export function defaults(def: PartDef, over: Params = {}): Params {
  const p: Params = {};
  for (const s of def.params) p[s.key] = s.default;
  return { ...p, ...over };
}
