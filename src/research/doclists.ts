/**
 * DOCUMENT PARTS LISTS (box 1, Documents) for models whose builder carries no parts-manual check.
 *
 * Each list is read from the manufacturer's documents (MDI ids given) and names every part the product ships
 * with. The Inspector (src/inspect) matches the rows against the parts the model actually contains; it does not
 * take the builder's word for it. qty 0 = the documents show the part but give no count (at least one).
 * Read 12/14 from: McKinney full line catalog MDI 1010289 and 21 McKinney templates; Hager commercial hinge
 * catalog (not in MDI: hagerco.com 2016_hager_catalog_commhinges p.17); Pemko catalog MDI 1015059 and FM
 * instructions MDI 1051132; Rockwood catalog MDI 1014778 and fastener prep MDI 1183595; Corbin Russwin ML2000
 * parts manual MDI 1048101 (lever x rose p.55) and sectional trim instructions FM475 MDI 1060532; SARGENT 7800/8200 instructions MDI
 * 1055246 and trim mounting kit A5759B MDI 1055239; Corbin Russwin DC8210 instructions MDI 1053878.
 */

export interface DocRow {
  item: string; description: string;
  /** count the documents give; 0 = shown but no count given (at least one) */
  qty: number;
  /** which model parts (component names) this row covers */
  match: RegExp;
  source: string;
  /** the documents name this part, but it ships separately or is an option the number does not name */
  notModeled?: string;
  /** a matched part whose name contradicts the documents (e.g. "Ball bearing" on an oil-impregnated TA hinge) */
  wrongName?: { re: RegExp; note: string };
}
export interface DocList {
  models: RegExp;
  basis: 'parts manual' | 'catalog/template/instructions';
  sources: string[];
  rows: DocRow[];
  /** documented features the model does not show (keep it from Verified) */
  deviations?: string[];
  /** documented features checked against the model's manifest: the note blocks Verified when `missing` is true */
  features?: { note: string; missing: (manifest: Record<string, any>) => boolean }[];
}

const CAT = 'McKinney catalog MDI 1010289';
const TA_BEARING = { re: /ball/i, note: `named "Ball bearing", but ${CAT} p.10: TA/T4A hinges are furnished with oil-impregnated bearings (TB/T4B = ball bearing)` };
const MP_BEARING = { re: /ball/i, note: `named "Ball bearing"; ${CAT} p.45-46 says only "Bearing" for MacPro MPB (type not stated)` };

/** A five-knuckle McKinney/Hager butt hinge, from its template and catalog page. */
function hinge(o: {
  models: RegExp; template: string; page: string;
  bearings: { qty: number; label: string; wrongName?: DocRow['wrongName'] } | null;
  jamb: { qty: number; desc: string; match: RegExp };
  door: { qty: number; desc: string; match: RegExp; nuts?: boolean };
  nrp?: boolean; spring?: boolean; qc?: number; extraSources?: string[];
}): DocList {
  const src = `${o.template}; ${o.page}`;
  const rows: DocRow[] = [
    { item: 'J', description: 'Jamb (frame) leaf', qty: 1, match: /^Frame leaf/, source: src },
    { item: 'D', description: 'Door leaf', qty: 1, match: /^Door leaf/, source: src },
  ];
  if (o.bearings) rows.push({ item: 'B', description: o.bearings.label, qty: o.bearings.qty, match: /bearing/i, source: `${CAT} p.9-10; ${o.page}`, wrongName: o.bearings.wrongName });
  if (o.spring) {
    rows.push({ item: 'B', description: 'Concealed bearings (template title: "Concealed Bearing Adjustable Spring Hinge")', qty: 0, match: /bearing/i, source: src });
    rows.push({ item: 'SP', description: 'Adjustable spring', qty: 1, match: /^Spring core/, source: src });
    rows.push({ item: 'SC', description: 'Spring tension adjustment cap', qty: 1, match: /^Spring adjustment cap/, source: src });
    rows.push({ item: 'K', description: 'Hex key for tension adjustment', qty: 1, match: /hex key/i, source: `${CAT} p.60`, notModeled: 'ships separately (tool provided with the hinge)' });
  } else {
    rows.push({ item: 'P', description: 'Pin with button tip (non-rising)', qty: 1, match: /^Pin/, source: `${CAT} p.10-11` });
  }
  rows.push({ item: 'T', description: 'Button tip plug', qty: 1, match: /plug/i, source: `${CAT} p.11 (button tips and plugs standard on five knuckle hinges)` });
  if (o.nrp) rows.push({ item: 'N', description: 'NRP set screw (pin held by an NRP set screw)', qty: 1, match: /NRP set screw/, source: o.page });
  rows.push({ item: 'SJ', description: o.jamb.desc, qty: o.jamb.qty, match: o.jamb.match, source: src });
  rows.push({ item: 'SD', description: o.door.desc, qty: o.door.qty, match: o.door.match, source: src });
  if (o.door.nuts) rows.push({ item: 'GN', description: 'Grommet nut for door-leaf thru-bolt', qty: o.door.qty, match: /grommet/i, source: src });
  if (o.qc) {
    rows.push({ item: 'Q1', description: 'Wire eyelet (door and frame side)', qty: 2, match: /^Eyelet/, source: src });
    rows.push({ item: 'Q2', description: 'Lead (cable jacket), door and frame side', qty: 2, match: /^Lead \(cable/, source: src });
    rows.push({ item: 'Q3', description: 'ElectroLynx connector', qty: 0, match: /^Connector/, source: src });
    rows.push({ item: 'Q4', description: `Lead wires, ${o.qc} each side`, qty: 2 * o.qc, match: /^Lead wire/, source: src });
  }
  return { models: o.models, basis: 'catalog/template/instructions', sources: [o.template, o.page, ...(o.extraSources ?? [])], rows };
}
const FM8 = { qty: 4, desc: 'Screw 1/2 x 12-24 FH machine, frame leaf', match: /^Hinge screw, frame leaf.*12-24/ };
const DM8 = { qty: 4, desc: 'Screw 1/2 x 12-24 FH machine, door leaf', match: /^Hinge screw, door leaf.*12-24/ };
const bolts = (n: number) => ({ qty: n, desc: 'Thru-bolt 2 x 1/4-20 OH, door leaf (applied full surface)', match: /thru.?bolt|1\/4-20/i, nuts: true });
const TA2 = { qty: 0, label: 'Oil-impregnated bearings (TA standard)', wrongName: TA_BEARING };
const T4A = { qty: 4, label: 'Oil-impregnated bearings (T4A: four; p.40 note: the digit gives the bearing count, e.g. T6B = six)', wrongName: TA_BEARING };

export const DOC_LISTS: DocList[] = [
  // ---- full mortise, five knuckle, 8 holes 1/2 x 12-24 FH ----
  hinge({ models: /^McKinney_TA2[73]14-4\.5x4\.5_Hinge/, template: 'template 55319 (MDI 1254032)', page: `${CAT} p.37`, bearings: TA2, jamb: FM8, door: DM8 }),
  hinge({ models: /^McKinney_TA2714-5x4\.5_Hinge/, template: 'template 55320 (MDI 1253258)', page: `${CAT} p.37`, bearings: TA2, jamb: FM8, door: DM8 }),
  hinge({ models: /^McKinney_TA2714QC4-/, template: 'template 55438 QC 2-12 wires (MDI 1253376)', page: `${CAT} p.37`, extraSources: ['QC install instructions 51536 (MDI 1010839) p.1', `${CAT} p.69 (EH-1)`], bearings: TA2, jamb: FM8, door: DM8, qc: 4 }),
  hinge({ models: /^McKinney_TA2714QC8-/, template: 'template 55438 QC 2-12 wires (MDI 1253376)', page: `${CAT} p.37`, extraSources: ['QC install instructions 51536 (MDI 1010839) p.1', `${CAT} p.69 (EH-1)`], bearings: TA2, jamb: FM8, door: DM8, qc: 8 }),
  hinge({ models: /^McKinney_TA2714QC12-/, template: 'template 55438 QC 2-12 wires (MDI 1253376)', page: `${CAT} p.37`, extraSources: ['QC install instructions 51536 (MDI 1010839) p.1', `${CAT} p.69 (EH-1)`], bearings: TA2, jamb: FM8, door: DM8, qc: 12 }),
  hinge({ models: /^McKinney_T4A3786-4\.5x4\.5/, template: 'template 55331 (MDI 1253264)', page: `${CAT} p.40`, bearings: T4A, jamb: FM8, door: DM8 }),
  hinge({ models: /^McKinney_T4A3786-5x4\.5/, template: 'template 55332 (MDI 1253265)', page: `${CAT} p.40`, bearings: T4A, jamb: FM8, door: DM8 }),
  hinge({ models: /^McKinney_MPB(68|99)-5x4\.5/, template: 'template 55434 (MDI 1253365)', page: `${CAT} p.46`, bearings: { qty: 0, label: 'Bearings (MacPro heavy weight bearing hinge)', wrongName: MP_BEARING }, jamb: FM8, door: DM8 }),
  hinge({ models: /^McKinney_MPB79-4\.5x4\.5/, template: 'template 55432 (MDI 1253363)', page: `${CAT} p.45`, bearings: { qty: 0, label: 'Bearings (MacPro standard weight bearing hinge)', wrongName: MP_BEARING }, jamb: FM8, door: DM8 }),
  hinge({ models: /^Hager_BB1279-4\.5x4\.5/, template: 'Hager template T311 Rev. 96 (person\'s Dropbox copy, Claude Master/T-311.pdf; not in MDI); Hager commercial hinge catalog p.17 (hagerco.com 2016_hager_catalog_commhinges_rev5)', page: 'Hager catalog p.17', bearings: { qty: 2, label: 'Ball bearings ("Two ball bearings")' }, jamb: FM8, door: DM8 }),
  // ---- swing clear full mortise (NRP set screw standard) ----
  hinge({ models: /^McKinney_TA2895-4\.5x4\.5/, template: 'template 55353 (MDI 1253270)', page: `${CAT} p.43`, bearings: TA2, jamb: FM8, door: DM8, nrp: true }),
  hinge({ models: /^McKinney_TA2895-5x4\.5/, template: 'template 55354 (MDI 1253271)', page: `${CAT} p.43`, bearings: TA2, jamb: FM8, door: DM8, nrp: true }),
  hinge({ models: /^McKinney_T4A3795-4\.5x4\.5/, template: 'T4A3795 4-1/2 template not in MDI; T4B3795 template 55359 (MDI 1253310) used', page: `${CAT} p.44`, bearings: T4A, jamb: FM8, door: DM8, nrp: true }),
  hinge({ models: /^McKinney_T4A3795-5x4\.5/, template: 'template 55358 (MDI 1253272)', page: `${CAT} p.44`, bearings: T4A, jamb: FM8, door: DM8, nrp: true }),
  // ---- half mortise: jamb leaf on the jamb surface (4-1/2": 3 holes, 5": 4), door leaf mortised; NRP ----
  hinge({ models: /^McKinney_TA2774-4\.5x4\.5/, template: 'template 55361 (MDI 1253273)', page: `${CAT} p.51 (7 holes)`, bearings: TA2, jamb: { ...FM8, qty: 3 }, door: DM8, nrp: true }),
  hinge({ models: /^McKinney_TA2774-5x4\.5/, template: 'template 55362 (MDI 1253274)', page: `${CAT} p.51 (8 holes)`, bearings: TA2, jamb: FM8, door: DM8, nrp: true }),
  hinge({ models: /^McKinney_T4A3784-4\.5x4\.5/, template: 'template 55365 (MDI 1253285)', page: `${CAT} p.52 (7 holes)`, bearings: T4A, jamb: { ...FM8, qty: 3 }, door: DM8, nrp: true }),
  // ---- half surface: jamb leaf mortised (12-24), door leaf full surface with thru-bolts + grommet nuts; NRP ----
  hinge({ models: /^McKinney_TA2772-4\.5x4\.5/, template: 'template 55369 (MDI 1253281)', page: `${CAT} p.54 (7 holes; packed with machine screws, thru bolts and grommet nuts)`, bearings: TA2, jamb: FM8, door: bolts(3), nrp: true }),
  hinge({ models: /^McKinney_TA2772-5x4\.5/, template: 'template 55370 (MDI 1253282)', page: `${CAT} p.54 (8 holes)`, bearings: TA2, jamb: FM8, door: bolts(4), nrp: true }),
  hinge({ models: /^McKinney_T4A3782-4\.5x4\.5/, template: 'template 55373 (MDI 1253286)', page: `${CAT} p.55 (7 holes)`, bearings: T4A, jamb: FM8, door: bolts(3), nrp: true }),
  hinge({ models: /^McKinney_T4A3782-5x4\.5/, template: 'template 55374 (MDI 1253287)', page: `${CAT} p.55 (8 holes)`, bearings: T4A, jamb: FM8, door: bolts(4), nrp: true }),
  hinge({ models: /^McKinney_T4A3796-5x4\.5/, template: 'template 55379 (MDI 1253292)', page: `${CAT} p.56 (9 holes)`, bearings: T4A, jamb: FM8, door: bolts(5), nrp: true }),
  // ---- swing clear half mortise: jamb leaf on the surface with 1/2 x 1/4-20 FH machine screws ----
  hinge({ models: /^McKinney_T4A3789-5x4\.5/, template: 'template 210-15 (MDI 1010620)', page: `${CAT} p.53 (8 holes: jamb 1/2 x 1/4-20, door 1/2 x 12-24)`, bearings: T4A,
    jamb: { qty: 4, desc: 'Screw 1/2 x 1/4-20 FH machine, jamb leaf', match: /^Hinge screw, frame leaf.*1\/4-20/ }, door: DM8, nrp: true }),
  // ---- spring hinge ----
  hinge({ models: /^McKinney_1502-4\.5x4\.5/, template: 'template 540-98 (MDI 1010578)', page: `${CAT} p.60 (8 holes)`, bearings: null, jamb: FM8, door: DM8, spring: true }),

  // ---- Pemko FM_HD1 continuous geared hinge ----
  { models: /^Pemko_FM\d+HD1_ContHinge/, basis: 'catalog/template/instructions', sources: ['Pemko catalog MDI 1015059 p.68-69', 'FM, FM_HD instructions 81139 (MDI 1051132)'], rows: [
    { item: '1', description: 'Frame leaf (geared)', qty: 1, match: /^Frame leaf/, source: 'MDI 1051132 p.1' },
    { item: '2', description: 'Door leaf (geared)', qty: 1, match: /^Door leaf/, source: 'MDI 1051132 p.1' },
    { item: '3', description: 'Full-length channel cap', qty: 1, match: /cap/i, source: 'MDI 1015059 p.68 ("held together by a full-length channel cap")' },
    { item: '4', description: 'Polymer blended bearings', qty: 0, match: /bearing/i, source: 'MDI 1015059 p.68 ("riding on proprietary polymer blended bearings")' },
    { item: '5', description: 'Screws #12-24 x 7/16 FH undercut, Type C thread-forming, #3 Phillips (instructions; the catalog says 11/16)', qty: 0, match: /12-24/, source: 'MDI 1051132 p.2 step 5; MDI 1015059 p.68' },
    { item: '6', description: 'FirePins', qty: 0, match: /firepin/i, source: 'MDI 1051132 p.3', notModeled: 'optional: 3-hour doors only, ordered with the hinge (not named in the part number)' },
  ] },
  // ---- Pemko 171A saddle threshold ----
  { models: /^Pemko_171A-/, basis: 'catalog/template/instructions', sources: ['Pemko catalog MDI 1015059 p.89 (171_ saddle)'], rows: [
    { item: '1', description: 'Saddle threshold 171A (aluminum)', qty: 1, match: /^Threshold$/, source: 'MDI 1015059 p.89' },
    { item: '2', description: 'Threshold fasteners (type and count not stated in the catalog)', qty: 0, match: /screw/i, source: 'MDI 1015059 (no fastener statement found)' },
  ] },
  // ---- Rockwood K1050 protection plate ----
  { models: /^Rockwood_K1050-/, basis: 'catalog/template/instructions', sources: ['Rockwood catalog MDI 1014778 p.75 (C1)', 'Kick/Armor Plate Fastener Prep MDI 1183595'], rows: [
    { item: '1', description: 'Metal door plate K1050, .050"', qty: 1, match: /^Protection plate/, source: 'MDI 1014778 p.75' },
    { item: '2', description: 'Screw #6 x 5/8 OH sheet metal (type AB)', qty: 0, match: /^Plate screw #6 x 5\/8/, source: 'MDI 1014778 p.75; MDI 1183595' },
  ], features: [{ note: 'Rockwood catalog MDI 1014778 p.75: "All edges come beveled"; the model\'s edges are square', missing: (m) => !(Number(m.bevel?.width) > 0) }] },

  // ---- Corbin Russwin ML2000 lever x rose trim (MDI parts manual 1048101 p.55 "Lever or Knob x Rose"): outside and inside are separate files ----
  { models: /^CorbinRusswin_ML2000-(Armstrong|Citation|Lustra|Newport|Regis)_Lever/, basis: 'parts manual', sources: ['Corbin Russwin ML2000 Mortise Lock Parts Manual 45556-11/26, locks made after Jan 2016 (MDI 1048101) p.55, p.57-58, p.69, p.71, p.74-76', 'Sectional trim installation instructions FM475 (MDI 1060532) p.3-4'], rows: [
    { item: 'L', description: 'Outside lever & spindle assembly (lever)', qty: 1, match: /^Lever.*outside lever/, source: 'MDI 1048101 p.55, p.58' },
    { item: 'S', description: 'Spindle of the outside lever & spindle assembly', qty: 1, match: /^Spindle/, source: 'MDI 1048101 p.55, p.58' },
    { item: 'R', description: 'Rose (rose packet 487F08: 2 x A rose 2-1/4, one each side)', qty: 1, match: /^A rose/, source: 'MDI 1048101 p.55, p.69 item 2' },
    { item: 'A', description: 'Outside adapter plate with its posts (adapter packet 466F41)', qty: 1, match: /^Adapter plate/i, source: 'MDI 1048101 p.55, p.71 item 1' },
    { item: 'NB', description: 'Nylon bushing 698F229 (one each side)', qty: 1, match: /bushing/i, source: 'MDI 1048101 p.55, p.76 item 6' },
    { item: 'AB', description: 'Adjusting bolt 483F35-8 (holds the outside lever)', qty: 1, match: /adjusting bolt/i, source: 'MDI 1048101 p.74 item 1; FM475 p.3 step 7' },
    { item: 'IN', description: 'Inside lever, inside rose, inside adapter plate, inside bushing, 2 #8-32 FH undercut screws, dowel screw 483F30', qty: 0, match: /^$/, source: 'MDI 1048101 p.55, p.57, p.71, p.75', notModeled: 'separate file: the inside trim (CorbinRusswin_ML2000-<design>Inside_Lever)' },
    { item: 'SP', description: 'Inside spindle 680F35-8, spindle assembly 499F83-8, roll pin 228F54-8 (p.74 spares)', qty: 0, match: /^$/, source: 'MDI 1048101 p.74', notModeled: 'alternate of a modeled item: the lever x rose set uses the spindle of the outside lever & spindle assembly (p.55)' },
    { item: 'HW', description: 'Hex wrench (tool)', qty: 0, match: /hex wrench/i, source: 'MDI 1048101 p.55, p.76 item 4', notModeled: 'a tool, ships separately in the packet; not part of the installed product' },
    { item: 'C', description: 'Cylinder and collar', qty: 0, match: /cylinder|collar/i, source: 'MDI 1048101 p.54', notModeled: 'not in this part number (lever trim without cylinder)' },
  ] },
  { models: /^CorbinRusswin_ML2000-(Armstrong|Citation|Lustra|Newport|Regis)Inside_Lever/, basis: 'parts manual', sources: ['Corbin Russwin ML2000 Mortise Lock Parts Manual 45556-11/26, locks made after Jan 2016 (MDI 1048101) p.55, p.57-58, p.69, p.71, p.74-76', 'Sectional trim installation instructions FM475 (MDI 1060532) p.3-4'], rows: [
    { item: 'L', description: 'Inside lever', qty: 1, match: /^Lever.*inside lever/, source: 'MDI 1048101 p.55, p.58' },
    { item: 'R', description: 'Rose (rose packet 487F08: 2 x A rose 2-1/4, one each side)', qty: 1, match: /^A rose/, source: 'MDI 1048101 p.55, p.69 item 2' },
    { item: 'A', description: 'Inside adapter plate (adapter packet 466F41)', qty: 1, match: /^Adapter plate/i, source: 'MDI 1048101 p.55, p.71 item 1' },
    { item: 'G', description: 'Machine screws #8-32 Phillips flat head undercut (adapter packet 466F41)', qty: 2, match: /#8-32/, source: 'MDI 1048101 p.71 item 1; FM475 fig 10' },
    { item: 'NB', description: 'Nylon bushing 698F229 (one each side)', qty: 1, match: /bushing/i, source: 'MDI 1048101 p.55, p.76 item 6' },
    { item: 'DS', description: 'Dowel screw 483F30', qty: 1, match: /dowel screw/i, source: 'MDI 1048101 p.55, p.57, p.75 item 3; FM475 p.4 step 8' },
    { item: 'OUT', description: 'Outside lever & spindle assembly, outside rose, outside adapter plate, outside bushing, adjusting bolt 483F35-8', qty: 0, match: /^$/, source: 'MDI 1048101 p.55, p.58, p.74', notModeled: 'separate file: the outside trim (CorbinRusswin_ML2000-<design>_Lever)' },
    { item: 'HW', description: 'Hex wrench (tool)', qty: 0, match: /hex wrench/i, source: 'MDI 1048101 p.55, p.76 item 4', notModeled: 'a tool, ships separately in the packet; not part of the installed product' },
    { item: 'C', description: 'Cylinder and collar', qty: 0, match: /cylinder|collar/i, source: 'MDI 1048101 p.54', notModeled: 'not in this part number (lever trim without cylinder)' },
  ] },
  // ---- SARGENT LN rose, L lever (outside lever and rose assembly) ----
  { models: /^Sargent_LN[ABEFJLPW]_Lever/, basis: 'parts manual', sources: ['SARGENT 7800/8200 installation instructions parts list (MDI 1055246)', 'Trim Mounting Kit A5759B (MDI 1055239)', 'SARGENT 8200 catalog 90115 (MDI 1004639) p.11 (lever sizes)'], rows: [
    { item: '10', description: 'Outside lever handle (A, B, E, F, J, L, P or W)', qty: 1, match: /^Lever/, source: 'MDI 1055246 p.1 item 10; MDI 1004639 p.11' },
    { item: '3', description: 'Rose (LN)', qty: 1, match: /^Rose$/, source: 'MDI 1055246 p.1 item 3' },
    { item: '8', description: 'Adapter and plate assembly', qty: 1, match: /adapter and plate|adapter plate$|mounting plate/i, source: 'MDI 1055246 item 8; A5759B B.10' },
    { item: 'G', description: 'Machine screws #8-32 x 5/8', qty: 2, match: /#8-32/, source: 'MDI 1055246 step 8; A5759B A.3' },
    { item: '5', description: 'Spindle 82-0368', qty: 1, match: /^Spindle 82-0368/, source: 'MDI 1055246 item 5' },
    { item: '6', description: 'Cap nut 82-0184', qty: 1, match: /cap nut/i, source: 'MDI 1055246 item 6; A5759B B.8' },
    { item: '7', description: 'Washers 01-0079', qty: 2, match: /washer/i, source: 'MDI 1055246 item 7; A5759B B.9' },
    { item: 'B12', description: 'Spindle springs', qty: 2, match: /spindle spring/i, source: 'A5759B B.12 ("insert (2) springs, large end first, into spindle hole in levers")' },
    { item: '9', description: 'Mounting posts 81-0723', qty: 2, match: /mounting post/i, source: 'MDI 1055246 item 9; A5759B B.11' },
  ] },
  // ---- Corbin Russwin DC8210 with parallel arm ----
  { models: /^CorbinRusswin_DC8210-/, basis: 'parts manual', sources: ['DC8210 heavy duty parallel arm installation instructions 80-9380-8001-152 (MDI 1053878)', 'Template T31052 DC8210 x A2, A4, A5 parallel arm mounting (MDI 1058811)'], rows: [
    { item: 'B', description: 'Closer body (cylinder, piston, spring, pinion) under the cover', qty: 1, match: /body/i, source: 'MDI 1053878 p.1-4 (standing rule: show the body under the cover)' },
    { item: 'V1', description: 'Closing speed valve', qty: 1, match: /^Closing speed valve/i, source: 'MDI 1053878 p.4' },
    { item: 'V2', description: 'Latching speed valve', qty: 1, match: /^Latching speed valve/i, source: 'MDI 1053878 p.4' },
    { item: 'V3', description: 'Backcheck intensity valve', qty: 1, match: /^Backcheck intensity valve/i, source: 'MDI 1053878 p.4' },
    { item: 'V4', description: 'Spring power adjuster (1/4" Allen)', qty: 1, match: /^Spring power adjuster/i, source: 'MDI 1053878 p.4' },
    { item: 'M71', description: 'Delayed action valve', qty: 0, match: /delayed action/i, source: 'MDI 1053878 p.4', notModeled: 'not in this part number (option M71)' },
    { item: 'P', description: 'Pinion (closer body)', qty: 1, match: /^Pinion/, source: 'MDI 1053878 p.3' },
    { item: 'C', description: 'Cover', qty: 1, match: /^Cover( \(|$)/, source: 'MDI 1053878 p.4; template MDI 1058811' },
    { item: 'CS', description: 'Cover screws 6-32 x 1/4 PBHMS, one each side', qty: 2, match: /^Cover screw/i, source: 'MDI 1053878 p.4 "Installing Cover"' },
    { item: 'Q', description: 'QUIK-INSTALL bracket 754F18', qty: 1, match: /^QUIK-INSTALL bracket 754F18/i, source: 'MDI 1053878 p.2-3' },
    { item: 'QB', description: 'QUIK-INSTALL bracket screws #12-14 x 1-1/2 FH self-drilling', qty: 4, match: /^QUIK-INSTALL bracket screw/i, source: 'MDI 1053878 p.3 step B' },
    { item: 'SN', description: 'Sex nuts 1/4-20 (with 1/4-20 x 3/4 FHMS)', qty: 0, match: /sex nut/i, source: 'MDI 1053878 p.2-3', notModeled: 'optional (furnished when ordered; alternate of the #12-14 screws)' },
    { item: 'QS', description: 'Closer mounting screws #12-24 x 5/8 FHMS (closer to QUIK-INSTALL bracket)', qty: 4, match: /^Closer mounting screw/i, source: 'MDI 1053878 p.3 step C ("four (4) mounting screws")' },
    { item: 'M', description: 'Main arm', qty: 1, match: /^Main arm/, source: 'MDI 1053878' },
    { item: 'AS', description: '5/16 hex head arm washer and screw assembly', qty: 1, match: /^Arm screw assembly/i, source: 'MDI 1053878 p.3 step F' },
    { item: 'F', description: 'Forearm', qty: 1, match: /^Forearm/, source: 'MDI 1053878' },
    { item: 'S', description: 'Arm shoe', qty: 1, match: /^Arm shoe/, source: 'MDI 1053878' },
    { item: 'PB', description: 'Parallel arm (soffit) bracket', qty: 1, match: /^Parallel arm bracket/, source: 'MDI 1053878 p.3' },
    { item: 'SB', description: 'Soffit bracket screws #12-14 x 1-1/2 FH self-drilling', qty: 6, match: /^Soffit bracket screw/i, source: 'MDI 1053878 p.3 step E' },
    { item: 'DP', description: 'Drop plate 754F25 / M85 angle support bracket 447F14', qty: 0, match: /drop plate|447F14/i, source: 'MDI 1053878 p.2', notModeled: 'not in this part number' },
  ] },
];

export const docListFor = (name: string) => DOC_LISTS.find((l) => l.models.test(name));
