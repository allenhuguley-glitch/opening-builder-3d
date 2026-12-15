import type { Manifest } from '../models/types';
import type { Finding } from './inspector';

/**
 * Checks 3 and 4 (hooks draft; person's rules 12/13):
 *  3  only what the part number names: a body-only number carries no trim parts, and option parts (53-, WS-, ...)
 *     appear only when the number names them
 *  4  locksets include trim unless the number is body only: a lockset number that names trim must have a
 *     lever (or knob) and a rose (or escutcheon)
 * Both are WARN while they roll out (as checks 1 and 2 were); they turn into failures once the current models pass.
 */
export const LOCK_FAMILY = /^lock_|lockset/i;
/** Trim parts: levers, knobs, roses, escutcheons, thumbturns, and anything the builder says comes "with ... trim". */
export const isTrimPart = (c: string) => /\((with )?(lever |inside |outside )?trim\b/i.test(c)
  || (/^(lever|knob)\b|\brose\b|escutcheon|thumbturn/i.test(c) && !/auxiliary|deadlocking|\bhub\b|latch|guard|lift|pivot|\bcam\b/i.test(c));
const LEVER = /^(lever|knob)\b|\blever\b.*\btrim\b|\bknob\b/i;
const ROSE = /\brose\b|escutcheon/i;
/** Option prefixes that change the parts (Sargent 53- latchbolt, WS- wood door, 12- fire rated, 16- ...). */
const OPTION = /(^|[\s(])(53|WS|12|16|59)-(?=[A-Za-z\s]|$)/;

/** Is the number a lock body with no trim? "(lock body)" or "body only"; Corbin Russwin ML2000 trim code LL = lock only (catalog p.78). */
export function bodyOnly(m: Manifest): boolean {
  const pn = m.part_number ?? '';
  return /\(lock body\)|\bbody only\b/i.test(pn) || (m.family === 'lock_ml2000' && /\bLL\b/.test(pn));
}

export function partNumberChecks(m: Manifest): Finding[] {
  const F: Finding[] = [];
  const pn = m.part_number ?? '';
  const comps = [...new Set(Object.entries(m.geometry ?? {}).map(([o, g]) => g.component || o))];
  if (!pn || !comps.length) return F;
  const lock = LOCK_FAMILY.test(m.family);
  const body = lock && bodyOnly(m);
  const out: string[] = [];
  if (body) {
    const trim = comps.filter(isTrimPart);
    if (trim.length) out.push(`body-only number carries trim parts: ${trim.join(', ')}`);
  }
  for (const c of comps) {
    const o = OPTION.exec(c);
    if (o && !new RegExp(`(^|[\\s(])${o[2]}-`).test(pn)) out.push(`${c}: option ${o[2]}- is not in the number`);
  }
  F.push(out.length ? { check: 3, name: 'Only what the number names', status: 'WARN', note: out.join('; ') }
    : { check: 3, name: 'Only what the number names', status: 'PASS', note: `${comps.length} parts, none outside "${pn}"` });
  if (lock) {
    if (body) F.push({ check: 4, name: 'Lockset trim', status: 'PASS', note: 'body-only number: no trim required' });
    else {
      const miss = [!comps.some((c) => LEVER.test(c) && isTrimPart(c)) && 'lever or knob', !comps.some((c) => ROSE.test(c) && isTrimPart(c)) && 'rose or escutcheon'].filter(Boolean);
      F.push(miss.length ? { check: 4, name: 'Lockset trim', status: 'WARN', note: `"${pn}" names trim but the model has no ${miss.join(' and no ')}` }
        : { check: 4, name: 'Lockset trim', status: 'PASS', note: 'lever and rose present' });
    }
  }
  return F;
}
