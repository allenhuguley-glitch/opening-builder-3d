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

**Status of the internals (person, 12/15): NOT exact.** The person says the Sargent 8200 internals are not correct
("too many to list; the inside parts of a mortise lock are numerous and complex") and will provide **real photos of
mortise locks from any manufacturer**. Until then the internals of every mortise body (Sargent 8200, Corbin Russwin
ML2000, any other) are drawn "similarly for now": present per the parts manual, driving each other per this file, and
labeled `no document gives it:` as not exact. **When the photos arrive, redo the internals of all mortise bodies from
them** (shapes, layers, contact points), then rerun the mechanism check.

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

## 6. How it is built (any maker)

- The lock body script lists its moving parts in `MECH` (part -> mechanism value + rot / slide / spring) and the few
  contact points in `MECH_GEOM`; nothing is keyframed. Springs are built along their own X axis with the origin at the
  fixed seat so the viewer can stretch them.
- `blender/families/mortise_mech.py` solves the contact tables (latch travel per hub angle, the locked lever's free
  play, key cam -> cylinder latch lever -> latch), runs the rule, bakes each part's pose table and runs the check.
- `src/models/mortise.ts` runs the same rule in the viewer; trim levers on a lockset turn with their own hub (so a
  locked outside lever only moves its free play). `scripts/mortise-test.ts` and Inspector check 12 compare the two.
- Inputs in the viewer: Outside lever, Inside lever, Thumbturn, Outside key (negative = locking direction), Inside key
  (8238), Door open (guard bolt out).

## 7. Lessons from the 8205 rebuild (12/15)

- **Check with volume, not vertices.** A vertex test missed a hub lug passing through the locking piece (the overlap
  was a thin layer). The check fills each part with points and needs a point inside both parts, deeper than 0.01" in
  both; ray-parity is voted over three rays because one ray grazing an edge counts a face twice. Always prove a new
  check catches a forced failure (lever forced through the locked piece, guard lever left up).
- **A rotating cam pushes with its tip only.** A long cam bar trails through anything behind the tip on a lever that
  swings toward the cam axis. Put the bar in its own thin layer and let only the tooth reach the lever layer.
- **Stop the key where the latch is fully in.** The cylinder latch lever keeps turning with the cam otherwise and
  runs through the retractor.
- **Lost motion before the latch moves.** The hub finger and the cylinder lever nose start with a small gap; the
  guard (deadlocking) lever is lifted inside that gap, so the latch never drives into it.
- **Use one-way contacts the right way round.** A part moving -X can only push things on its -X side. The guard bolt
  holds the guard lever down when *extended* (patent US 5,678,870 FIG. 6A-7) and lets it spring up behind the latch
  when depressed; the retractor, not the guard bolt, lifts it for a lever or key.
- **Name parts so no name is the start of another moving part's name** (a "Latch Spring Seat" was taken for the
  "Latch Spring"); the mechanism now matches exact names only.
- **Fix the outside geometry the check exposes** even in bought-in parts (the cylinder plug ran through a solid end
  of the cylinder body).
- **Two cylinders need two layers** (8238, phase 3). A straight mirror of the outside cylinder put both plugs in the
  same space (0.205" overlap). Each cam works the same cylinder latch lever, so give each cam its own thin layer
  (outside tooth y 1.084-1.19, inside cam y 1.20-1.225), stop the inside cylinder behind the outside cam, make the
  lever's pad reach both layers, and notch the lever arm where the idle cam's tooth sits over the lever's travel.
  A cam that is not turning is a fixed part for the other key: always run each key on its own in the check.
- **One rule, many functions.** All 8 A4741 p.2 functions build from one body script; the function flags
  (always_locked, lock_by_turn, lock_by_key, key_retracts, cyl_in) pick the parts and the truth table. An
  always-locked function poses the locking piece locked and leaves it fixed.

- **Plan every layer for the double-cylinder function first** (8238). Both cams must meet at the case middle, so the
  cylinder latch lever's pad is a tab in the gap between the cylinders and the rest of the lever stays outside the
  cylinder bore over its whole swing. Check the swing numerically (closest approach to the cylinder axis) before building.
- **Ray parity needs rays off 45 degrees.** From a point on a round part's axis, a ray at 45 deg in an axis plane runs
  along the edges of a 96- or 128-sided cylinder and counts wrong. Boolean thread grooves also left paper-thin slivers that
  a ray enters and "never leaves". The check now votes 5 skew rays; undimensioned threads are not drawn.

## 8. Corbin Russwin ML2000 (ML2051, v02, 12/15)
- Same chains, CR names: hub lever (17) = what the hubs turn; deadlocking lever (12) = guard lever; auxiliary latch
  (14) = guard bolt; toggle (25) = locking piece; toggle-action stop (6) in the front = the locking input (no thumbturn).
  mortise_mech takes `roles` in MECH_GEOM so the truth table reads the maker's part names.
- ML2051 (catalog MDI 1006326 p.6): the key retracts the latch but does not unlock the stop (lock_by_key False).
- The key cam must be a thin arm in its own layer with only the tip tooth in the lever pad's layer (as the 8200 v04
  cam). A full-depth lobe from the cylinder centre always crosses the pad: the centre is above the pad and the tip below.
- The contact solve lets a cam tooth reach 0.012 past the pad line; draw the pad face that much higher or the x-ray
  check sees a 0.012 overlap (TOL is 0.01).
- The latch tail shoulder (blocked by the deadlocking lever) and the cylinder latch lever's down-bar must sit in
  different layers: the shoulder slides under the down-bar when the latch retracts.

## Open questions (record answers here)
- Sargent 8200 installation instructions / handing instructions: do any show the hub, locking piece or guard lever
  positions? `not read yet:` (the MDI could not be read from the cloud container on 12/15).
- Patent US 5,678,870 stops a hub with a locking member entering a slot in the hub's lower portion; the 8205 model
  stops the case hub's lug with the locking piece's face beside it (same job, different shape). Change to the slot
  form if a Sargent 8200 document shows it.
- The guard lever spring and the guard bolt pin are estimates; how the 8200 guard bolt meets the guard lever is not
  drawn in A4741.
- (fixed in v0.44.0, skill v04) 8238 two #41 cylinders: cylinder drawn to catalog 90106 p.7 (1-1/8 under the head),
  cams at the case middle, lever tab between the cylinders. Still estimated: collar thickness (0.325) and the
  #105-vs-standard cam (catalog p.7 lists #105 for 8292/8216 inside only, so 8238's "-105" note needs a 8238 source).
- The case has three catch-screw holes that set the function (A7772-8 p.2: 05/37/38; 04/06/13/31 with the hub at 45
  deg; 36). The model draws one catch screw; place it per function when the case holes are drawn.
