/**
 * Animate: play each hardware model's working parts, the same way the Opening Builder's Real World
 * "Open doors" toggle eases the doors toward a target (ang += (target - ang) * k each frame).
 *
 * Every model gets one main action built from its manifest (hinge leaf swing, lever turn with latch
 * retract, exit device push with latch retract, closer arm through a door swing). Secondary motions
 * (key, thumbturn, push button) get their own toggles. Values stay in the manifest's own units
 * (degrees, or inches for translate motions), so the motion sliders and the animation agree.
 */
import type { Manifest } from './types';

export interface Channel { motion: string; to: number }
export interface Action { id: string; open: string; close: string; channels: Channel[] }

/** Key under which the 351 parallel-arm door angle is stored (it is a linkage, not a manifest motion). */
export const CLOSER = '__closer';

/**
 * Closer speed through the swing, from the Sargent videos (youtube-learning notes, 12/14): opening is free to
 * about 70 deg, then back check cushions it; closing runs on the sweep valve to about 10 deg from closed, then the
 * latch valve takes the last 10 deg; about 7 s to close from 90 deg. Degrees per second.
 */
export const CLOSER_SPEED = { open: 60, backcheck_from: 70, backcheck: 15, sweep: 16, latch_from: 10, latch: 5 / 1 };
/** Rate (deg/s) of a closer door at angle `deg`, opening or closing. Closing 90->10 at 16/s (5 s) + 10->0 at 5/s (2 s) = 7 s. */
export function closerRate(deg: number, opening: boolean): number {
  const c = CLOSER_SPEED;
  if (opening) return deg < c.backcheck_from ? c.open : c.backcheck;
  return deg > c.latch_from ? c.sweep : c.latch;
}

/** Motions that belong to the main open/close action; anything else gets its own button. */
const MAIN = ['swing', 'door', 'lever', 'latch', 'push'];
/** A door is opened to 90° for the animation (the sliders still reach the full range). */
const DOOR_DEG = 90;

const NAMES: Record<string, [string, string]> = {
  key: ['Turn key', 'Return key'],
  turn: ['Turn thumbturn', 'Return thumbturn'],
  lever_in: ['Turn inside lever', 'Release inside lever'],
  key_in: ['Turn inside key', 'Return inside key'],
  guard: ['Open door (guard bolt out)', 'Close door (guard bolt in)'],
  button: ['Push button', 'Release button'],
};

export function actionsFor(man: Manifest): Action[] {
  const mot = man.motions ?? {};
  const top = (k: string) => { const v = mot[k]; const r = (v.type === 'translate' ? v.range_in : v.range_deg ?? v.range_in) ?? [0, 90]; return r[1]; };
  const acts: Action[] = [];
  const main: Channel[] = [];
  for (const k of MAIN) if (mot[k]) main.push({ motion: k, to: k === 'swing' || k === 'door' ? Math.min(DOOR_DEG, top(k)) : top(k) });
  if (man.linkage) main.push({ motion: CLOSER, to: Math.min(DOOR_DEG, man.linkage.hold_open_deg) });
  if (main.length) {
    const has = (k: string) => main.some((c) => c.motion === k);
    const [open, close] = has('swing') ? ['Open hinge', 'Close hinge']
      : has('door') || has(CLOSER) ? ['Open door', 'Close door']
      : has('push') ? ['Push bar', 'Release bar']
      : ['Turn lever', 'Release lever'];
    acts.push({ id: 'main', open, close, channels: main });
  }
  for (const k of Object.keys(mot)) {
    if (MAIN.includes(k)) continue;
    const [open, close] = NAMES[k] ?? [`Operate ${k}`, `Return ${k}`];
    acts.push({ id: k, open, close, channels: [{ motion: k, to: top(k) }] });
  }
  return acts;
}

/**
 * Eases each action's progress (0 = rest, 1 = operated) toward its target. With `loop` on, the main
 * action keeps cycling: operate, hold, return, hold.
 */
export class Animator {
  p: Record<string, number> = {};
  target: Record<string, number> = {};
  loop = false;
  private hold = 0;
  constructor(public actions: Action[], private apply: (values: Record<string, number>) => void, private onState?: () => void) {
    for (const a of actions) { this.p[a.id] = 0; this.target[a.id] = 0; }
  }
  toggle(id: string) { this.target[id] = this.target[id] > 0.5 ? 0 : 1; this.onState?.(); }
  isOn(id: string) { return this.target[id] > 0.5; }
  setLoop(on: boolean) { this.loop = on; this.hold = 0; if (on && this.actions[0]) this.target[this.actions[0].id] = 1; this.onState?.(); }
  stop() { this.loop = false; for (const a of this.actions) this.target[a.id] = 0; this.onState?.(); }
  get busy() { return this.loop || this.actions.some((a) => Math.abs(this.p[a.id] - this.target[a.id]) > 1e-4); }

  /** Advance by dt seconds. Returns true when something moved. */
  step(dt: number): boolean {
    let moved = false;
    const k = 1 - Math.exp(-dt * 6);   // ~same feel as the Opening Builder's 0.12 per frame at 60 fps
    for (const a of this.actions) {
      const p = this.p[a.id], t = this.target[a.id];
      if (p === t) continue;
      const door = a.channels.find((c) => c.motion === CLOSER);
      if (door && door.to > 0) {        // a closer: real closer speeds instead of easing
        const deg = p * door.to, opening = t > p;
        const step = closerRate(deg, opening) * dt / door.to;
        this.p[a.id] = opening ? Math.min(t, p + step) : Math.max(t, p - step); moved = true;
        continue;
      }
      let n = p + (t - p) * k;
      if (Math.abs(t - n) < 0.002) n = t;
      this.p[a.id] = n; moved = true;
    }
    const m = this.actions[0];
    if (this.loop && m && this.p[m.id] === this.target[m.id]) {
      this.hold += dt;
      if (this.hold > (this.actions[0].channels.some((c) => c.motion === CLOSER) ? 1.5 : 0.8)) { this.hold = 0; this.target[m.id] = this.target[m.id] > 0.5 ? 0 : 1; this.onState?.(); }
    }
    if (moved) this.apply(this.values());
    return moved;
  }

  /** Current value of every motion channel, in manifest units. */
  values(): Record<string, number> {
    const v: Record<string, number> = {};
    for (const a of this.actions) for (const c of a.channels) v[c.motion] = c.to * this.p[a.id];
    return v;
  }
  /** Take slider positions back in, so dragging a slider and then animating starts from there. */
  sync(values: Record<string, number>) {
    for (const a of this.actions) {
      const c = a.channels[0]; if (!c || !c.to) continue;
      const p = Math.max(0, Math.min(1, (values[c.motion] ?? 0) / c.to));
      this.p[a.id] = p; this.target[a.id] = p;
    }
  }
}
