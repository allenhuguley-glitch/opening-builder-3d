import { registerPart } from '../core/registry';
import { FINISH_NAMES } from '../core/geom';
import { McKinneyTA2714 } from './hinge_mckinney_ta2714';
import { FlushDoor } from './door_flush';
import { HMFrame } from './frame_hm';
import { Sargent8200 } from './lock_sargent_8200';
import { Sargent10X } from './lock_sargent_10x';
import { Sargent351 } from './closer_sargent_351';
import { Sargent80, Sargent80RimStrike } from './exit_sargent_80';
import { ASAStrike, RockwoodK1050, Pemko171A } from './misc';

export const BUILTIN = [FlushDoor, HMFrame, McKinneyTA2714, Sargent8200, Sargent10X, ASAStrike, Sargent351, Sargent80, Sargent80RimStrike, RockwoodK1050, Pemko171A];

export function registerBuiltins() {
  for (const d of BUILTIN) {
    for (const s of d.params) if (s.key === 'finish') s.options = FINISH_NAMES;
    registerPart(d);
  }
}
