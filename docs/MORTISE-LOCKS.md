# Mortise lock bodies: how the inside works (any maker, any function)

Started 12/15 from the Sargent 8205 x-ray check (project files `opening-builder-3d/reports/8205-xray-check/`).
The person asked (12/15) that what is learned fixing the 8205 be written so it applies to **every mortise lock body
and function, any manufacturer**. This file is that record. Add to it whenever a mortise lock teaches something new.

**Why it exists.** The 8205 passed "every part is there" (all 22 items of A4741 p.2 tagged) and still failed the
person's x-ray test: the parts did not drive each other. A parts check proves presence; it does not prove a working
lock. Every mortise lock body must also pass the **mechanism check** below.

Sources: what a part *is* comes from the parts manual (names, items, part numbers); what a function *does* comes
from the catalog function description. How the parts touch each other is almost never drawn with dimensions, so
contact points are `no document gives it:` estimates, shaped from the manual's exploded view and sized so the
motion works. Videos may confirm motion (MODELING-RULES "Videos"), never set a dimension.

## 1. Roles: the jobs inside every mortise lock body

Every maker names these parts differently. Tag each modeled part with its **role** as well as its manual item, so
one mechanism and one check work for all makers.

| Role | Job | Sargent 8200 (A4741 p.2) | Other names to expect |
|---|---|---|---|
| `latch` | Latchbolt, slides in and out | 16 Latchbolt Assembly | latch bolt, latch |
| `latch_spring` | Pushes the latch out | (in 16) | latch spring |
| `retractor` | Link a hub (or cylinder lever) pulls to draw the latch in | latch tail (in 16) | retractor, yoke, slide |
| `hub_out` | Turned by the outside lever spindle | 13 Case Hub | outside hub, lever hub, hub (case side) |
| `hub_in` | Turned by the inside lever spindle | 12 Cap Hub | inside hub, hub (cover side) |
| `hub_return` | Returns the levers to level | 20 Spring Cartridge Assembly | lever return spring, hub spring |
| `aux_bolt` | Auxiliary (guard) bolt, held in by the strike when the door is closed | 11 Guard Bolt Assembly, 22 spring | deadlocking latch, trigger, auxiliary latch |
| `deadlock_lever` | Driven by the aux bolt; blocks the latch from being pushed in (anti-shim) | 21 Guard Lever, 6 spring | deadlocking lever, latch stop |
| `lock_control` | Turned by thumbturn or key cam; sets locked/unlocked | 10 Control Hub | locking cam, toggle, stopworks |
| `lock_stop` | Engages one hub so its lever cannot turn | 15 Locking Piece Assembly | locking slide, hub stop, locking dog |
| `lock_detent` | Snaps the stop fully to locked or unlocked | 5 Toggle Spring | toggle, detent spring |
| `cyl_lever` | Cylinder cam pushes this to retract the latch by key | 7 Cylinder Latch Lever | key retractor, cylinder lever |
| `deadbolt` | Thrown/retracted by turn or key (sash, entry with deadbolt) | not in 8205 | deadbolt, bolt |
| `case`, `cover` | Housing; never moves | 1 Case, 2 Cap | case, cover, cap |

## 2. What drives what (the chains)

Write these as a chain in the model, not as separate keyframes. One input moves the first part; every other part
moves because the part before it pushed it.

1. **Outside lever** -> `hub_out` turns -> its arm pushes `retractor` -> `latch` in, `latch_spring` compresses,
   `hub_return` winds. **Unless locked**: `lock_stop` sits in `hub_out`'s notch; the lever moves only its free play.
2. **Inside lever** -> `hub_in` -> same `retractor` -> `latch` in. `hub_out` does **not** move (hubs are split; that
   is what lets one side be locked and the other free).
3. **Thumbturn** -> `lock_control` turns -> pushes `lock_stop` into (lock) or out of (unlock) `hub_out`'s notch;
   `lock_detent` passes its dead point and snaps it the rest of the way.
4. **Key (outside cylinder)** -> cam -> `lock_control` (lock/unlock, same as the turn), and turned further ->
   `cyl_lever` -> `retractor` -> `latch` in. The key works whether or not the trim is locked.
5. **Door closing** -> strike lip pushes `aux_bolt` in -> `deadlock_lever` swings behind the `latch` (or retractor), so
   the latch cannot be pushed in from the edge. Turning either hub (or the key) lifts `deadlock_lever` clear first,
   so the levers still retract the latch.
6. Releasing any input: springs return the parts (latch out, hubs level, aux bolt out if the door is open).

## 3. Functions are a truth table on the same chains

A function changes which links exist (trim on one side, no turn, key on both sides, locked always). Record each
function as a table of **input -> what must move -> what must not move**, from the catalog description. The 8200
table (catalog AADSS1004639 functions p.18-27, already in `blender/families/lock_8200.py` FUNCTIONS) reads:

| Function | Outside lever | Inside lever | Turn | Key |
|---|---|---|---|---|
| 8204 Storeroom | always locked | retracts | none | retracts |
| 8205 Office/Entry | retracts unless locked | retracts | locks/unlocks outside | locks/unlocks outside + retracts |
| 8206 Storeroom/Service | no trim | retracts | none | retracts |
| 8213 Exit latch | no trim | retracts | none | none |
| 8231 Utility | always locked | no trim | none | retracts |
| 8236 Closet | locked/unlocked by key | no trim | none | locks/unlocks |
| 8237 Classroom | retracts unless locked | retracts | none | locks/unlocks outside + retracts |
| 8238 Classroom Security | retracts unless locked | retracts | none | either side locks/unlocks + retracts |

"Always locked" = the `lock_stop` (or a fixed stop) is permanently in `hub_out`'s notch.

## 4. Geometry rules learned from the 8205 (apply to any maker)

- **Hub direction.** Both hubs turn so the arm pulls the retractor *away* from the lock front. The "levers animate
  down" rule is met by the lever on the spindle, not by guessing from the hub; the lock body manifest states the
  sign. (8205 v01: the viewer guessed -30 deg from the hub shape and drove the arm through the guard lever.)
- **Arm contact stays on the retractor all stroke.** Put the arm's pushing face near the vertical through the hub
  center, at radius r = throw / sin(lever angle) (3/4 throw at 30 deg -> r about 1.5"). A contact far off that line
  rises or drops along the arc and slides off the tail (8205 v01 rose about 0.3").
- **Two hubs, two motions.** Never one group or one motion for both hubs.
- **The stop must stand in the hub's path.** In the locked position the `lock_stop` must overlap the swept path of
  `hub_out`'s notch or lug by a real margin, and clear `hub_in`'s path entirely; in the unlocked position it must
  clear both. (8205 v01 dropped onto the top of the lug, which then moved away from it.)
- **Nothing overlaps at rest.** Moving parts may touch but not intersect at rest (8205 v01 control hub tab sat about
  0.14" into the locking piece).
- **Springs sit between a fixed seat and the part they push**, and shorten or wind when that part moves. A spring that
  touches nothing moving is drawn in the wrong place (8205 v01 toggle spring was at the bottom of the case).
- **Every part on a chain has a motion.** If a manual part is on a chain in section 2 it must move when the chain
  runs; a part with no motion must be the case, cover, a fastener or a fixed seat.

## 5. The mechanism check (Inspector; any mortise lock)

Built in Blender from the solved poses, recorded in the manifest, judged by the Inspector:
1. every role the function needs is tagged;
2. for each input in the function's truth table, the parts listed as moving move by at least their required amount
   (latch: full throw) and the parts listed as not moving stay put;
3. no moving part passes through another moving or fixed part at any sampled step (small contact allowed);
4. locked state: `hub_out` is stopped within its free play;
5. springs change length or angle with the part they serve.
A body that fails is not Verified, whatever its parts count.

## Open questions (record answers here)
- Sargent 8200 installation instructions / handing instructions: do any show the hub, locking piece or guard lever
  positions? `not read yet:` (the MDI could not be read from the cloud container on 12/15).
