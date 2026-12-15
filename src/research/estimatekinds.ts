import type { EstimateKind } from '../inspect/inspector';

/**
 * Kinds of the estimates the shipped models carry (check 10), decided 12/14 after reading the documents
 * listed in doclists.ts and the parts manuals the models cite. A model's own label ("no document gives it:",
 * "not read yet:", "note:") wins; these cover the estimates written before labels existed.
 *  - no document gives it: the documents were read and do not give the value (allowed on Verified)
 *  - not read yet: a document gives or may give it, and the model does not use it yet (blocks Verified)
 *  - note: not a value (mirror hand, display remark, or a value since confirmed from a document)
 */
const K: [RegExp, EstimateKind, string][] = [
  // butt hinges (McKinney templates and catalog 1010289, Hager catalog p.17): templates give D, S, gauge and holes only
  [/^knuckle and bearing heights scaled from catalog photo/, 'no document gives it', 'templates give barrel D, swage S, gauge and holes; no knuckle or bearing heights'],
  [/^pin diameter/, 'no document gives it', 'templates give the barrel diameter only'],
  [/^tip shape and height/, 'no document gives it', 'catalog p.11 shows button tips, no sizes'],
  [/^countersink .44/, 'no document gives it', 'templates give screw size only'],
  [/^swage curve/, 'no document gives it', 'templates give swage distance S only'],
  [/^4-bearing stack/, 'no document gives it', 'catalog gives the bearing count, not heights'],
  [/^Swing clear and spring are built open 180/, 'no document gives it', 'templates give offsets and holes, not neck or bevel shapes'],
  [/^Axes as v01\. Bend radius/, 'no document gives it', 'templates give offsets and holes, not bend radius or neck shape'],
  [/^hinge screws #12-24 x 1\/2 FH \(standard furnished; catalog check pending\)/, 'note', 'checked 12/14: catalog 1010289 gives 1/2 x 12-24 FH (the parts list check covers each leaf)'],
  [/^screws: #12-24 x 1\/2 FH machine screws, the standard furnished/, 'note', 'checked 12/14: catalog 1010289 / Hager catalog p.17 give 1/2 x 12-24 FH'],
  [/^hole layout taken from the McKinney TA2714 template/, 'note', 'checked 12/15: Hager template T311 Rev. 96 (person\'s Dropbox copy, not in MDI) gives the same layout: .508 / 1.125 / 1.234 / 1.125 / .508, holes 1.000 and .375 from the leaf edge; E 39/64, F 1-7/8 match the model'],
  [/^eyelet position and size, lead routing and length, connector sizes/, 'not read yet', 'template 55438 (MDI 1253376) gives the wire (eyelet) location E 1.125 / F .688; v01 uses 1.15 / 1.25 from the pin, so the position is not from the document yet. Eyelet size: no document gives it'],
  // Pemko FM
  [/^cross section trace and screw sizes/, 'not read yet', 'catalog MDI 1015059 p.68 gives the screws (12-24 thread-forming)'],
  [/^hinge screws #12 x 3\/4 FH: size from the countersink/, 'not read yet', 'instructions MDI 1051132 give #12-24 x 7/16 thread-forming'],
  [/^bearings and FirePins not modeled/, 'note', 'missing bearings are reported by the parts list check'],
  [/^leaf meshes have zero-length edges/, 'note', 'mesh remark'],
  // threshold, kick plate
  [/^flute pitch 1\/8/, 'no document gives it', 'catalog p.89 drawing shows flutes without pitch'],
  [/^screw length 1-1\/2 and anchors/, 'no document gives it', 'Pemko catalog states no threshold fasteners'],
  [/^edge bevel not modeled/, 'not read yet', 'Rockwood catalog p.75: all edges come beveled (v02 models the bevel)'],
  [/^screw hole layout \(10 holes/, 'no document gives it', 'Rockwood catalog and fastener prep give no hole layout'],
  // levers and trim
  [/^blade depth, shank and tube diameter, radii and rose profile/, 'no document gives it', 'catalog 45300 gives lever length and projection only'],
  [/^blade outline from Design Lab/, 'no document gives it', 'outline from the maker\'s Design Lab view; catalog gives overall sizes'],
  [/^rose mounting \(rose liner, screws\)/, 'note', 'missing parts are reported by the parts list check'],
  [/^shank and bar thickness measured off the plan drawing/, 'no document gives it', 'cut sheet drawing, no dimension'],
  [/^0\.14" edge radius/, 'no document gives it', 'lever-creator skill'],
  [/^spindle size$/, 'not read yet', 'A5759B (MDI 1055239) gives the spindle .3135-.3155 square'],
  [/^rose screw spacing 1-1\/4/, 'no document gives it', 'spacing not in the instructions'],
  [/^L lever per catalog p\.6/, 'note', 'value from the catalog, confirmed by the person'],
  // lock bodies (parts manuals give no dimensions; templates give the door prep)
  [/^internal part shapes have no published sizes/, 'no document gives it', 'person 12/14: drawn from the manual, scaled to work'],
  [/^internal part shapes and places: from the parts manual/, 'no document gives it', 'person 12/14 rule'],
  [/^inner parts from the parts manual/, 'no document gives it', 'person 12/14 rule'],
  [/^internal shapes, lock body size and lever cross-section have no published sizes/, 'no document gives it', 'person 12/14 rule'],
  [/^case 4-3\/32 deep/, 'no document gives it', 'template A8399 gives the mortise, not the case'],
  [/^case 4-1\/8 deep/, 'no document gives it', 'template T30600 gives the mortise, not the case'],
  [/^armor front screws 6-3\/8 apart/, 'no document gives it', 'not on template 7057'],
  [/^latchbolt 15\/16 high/, 'no document gives it', 'template drawing, no dimension'],
  [/^cylinder spacer 10-1278/, 'no document gives it', 'manual gives no size'],
  [/^cylinder 1-1\/4 dia with 1-1\/2 collar/, 'not read yet', 'cylinder and turnpiece templates not read'],
  [/^one-side trim: the catalog says a Trim One Side Kit/, 'not read yet', 'kit 82-3208 is listed in instructions MDI 1055246 p.2'],
  [/^one-side trim: the Trim One Side Kit is chosen by the trim/, 'note', 'read 12/15: A7772-8 (MDI 1055246) p.2 lists the kit by rose/escutcheon type, so it goes with the trim'],
  [/^inside cylinder drawn as the skill's outside cylinder mirrored/, 'not read yet', 'the -105 cam is in the catalog'],
  [/^parts list is the ML2051 table/, 'note', 'scope remark'],
  [/^guard bolt is shown held in by the strike|^deadlock plunger is shown held in/, 'note', 'display position'],
  // closers
  [/^closer body casting inside the cover/, 'no document gives it', 'Sargent publishes the cover only'],
  [/^cover centred on the mounting holes/, 'no document gives it', 'template gives holes, not the cover position'],
  [/^bumper, spacer and stop placement/, 'no document gives it', 'manual shows them without dimensions'],
  [/^which bracket holes the bumper screws use/, 'no document gives it', 'manual does not say'],
  [/^mounting bracket thickness and body-to-bracket screws/, 'no document gives it', 'manual gives no sizes'],
  [/^sizes the catalog does not give are estimated \(no templates used\)/, 'not read yet', 'DC8000 templates and instructions MDI 1053878 not used'],
  [/^lettering on arms omitted/, 'note', 'display remark'],
  // exit devices
  [/^push pad stroke 1\/2"/, 'not read yet', 'stroke not yet looked for in the 80 Series instructions'],
  [/^80 Series push pad 45 degree ends/, 'not read yet', 'from photos; catalog drawing not read for it'],
  [/^649 strike: catch shape proportioned from template/, 'no document gives it', 'template 4004K gives holes and outline only'],
  [/^end cap mounting plate screw spacing/, 'no document gives it', 'holes not dimensioned on the template'],
  [/^stop edge 1\/2" below the top of the door/, 'no document gives it', 'assembly display position'],
  [/^spindle 1\.2" off the door face/, 'no document gives it', 'assembly display position'],
  // display remarks
  [/^(LH|LH hand) is a mirror|^LH is a mirror/, 'note', 'mirror hand'],
  [/^visual model: do not take clearances/, 'note', 'display remark'],
];

export function knownEstimateKind(e: string): { kind: EstimateKind; why: string } | null {
  for (const [re, kind, why] of K) if (re.test(e.trim())) return { kind, why };
  return null;
}
