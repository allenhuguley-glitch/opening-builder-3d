import type { ModelJob } from '../models/types';
import type { Val } from './recipes';

/** What "Generate 3D model" produced for each part number, kept on this computer. status is the Inspector's
 *  verdict at build time, for display only; isVerified() always asks the Inspector again. */
export interface GenResult {
  pn: string; manufacturer: string; name: string; status: 'Verified' | 'Modeled' | 'Rejected'; date: string;
  job: ModelJob; docs: { title: string; url: string; from: string }[]; vals: Val[]; checks: { pass: number; fail: number; warn: number };
}
const KEY = 'obm.results';
const all = (): Record<string, GenResult> => { try { return JSON.parse(localStorage.getItem(KEY) ?? '{}'); } catch { return {}; } };
const id = (mfr: string, pn: string) => `${mfr}|${pn}`;
export const resultFor = (mfr: string, pn: string): GenResult | undefined => all()[id(mfr, pn)];
export function saveResult(r: GenResult) { const a = all(); a[id(r.manufacturer, r.pn)] = r; localStorage.setItem(KEY, JSON.stringify(a)); }
export const allResults = () => Object.values(all());
