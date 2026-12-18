import type { ModelJob } from '../models/library';
import { MORE_SERIES } from './makers';

/**
 * Part-number catalog. Each series is a "how to order" table: the program multiplies its option lists
 * to list every orderable part number. No 3D model is made until the user asks for one.
 *
 * `verified` = the option lists were checked against the named catalog page. Seed lists that have not
 * been checked are flagged so the person can confirm them (or import the catalog to replace them).
 */
/** values are listed in the catalog; more are codes the catalog's How To Order page also accepts, decoded from a typed
 *  part number (search) but not listed one by one (the full cross product would be millions of numbers). */
export interface Option { key: string; label: string; values: { code: string; label?: string }[]; optional?: boolean; more?: { code: string; label?: string }[] }
export interface Series {
  id: string;
  manufacturer: string;
  series: string;
  category: string;
  description: string;
  format: string;                 // template, e.g. "{function} {trim} {finish}"
  options: Option[];
  source: string;
  verified: boolean;
  /** Combinations the maker's How To Order page allows (e.g. a lever only with a rose; trim key = body only). */
  valid?: (o: Record<string, string>) => boolean;
  /** Blender job for a chosen set of options, or a reason the model is not available yet. */
  model?: (o: Record<string, string>) => ModelJob | string;
}
export interface CatalogItem {
  pn: string; manufacturer: string; series: string; category: string; description: string;
  options: Record<string, string>; seriesId: string; source: string; verified: boolean; imported?: boolean; page?: number;
}

const F = (codes: string[]) => codes.map((code) => ({ code }));
const SARGENT_FIN = F(['3', '4', '9', '10', '10B', '10BE', '14', '15', '26', '26D', '32', '32D', 'BSP', 'WSP']);
const HINGE_STEEL_FIN = F(['US3', 'US4', 'US10', 'US10B', 'US15', 'US26', 'US26D', 'USP']);
const HINGE_SS_FIN = F(['US32', 'US32D']);
const finMap: Record<string, string> = { '26D': 'US26D', '26': 'US26', '32D': 'US32D', '32': 'US32', '10B': 'US10B', '3': 'US3', '4': 'US4', US26D: 'US26D', US26: 'US26', US32D: 'US32D', US32: 'US32', US10B: 'US10B', US3: 'US3', US4: 'US4', USP: 'USP', EN: 'EN', '689': '689', '690': '690', '691': '691', '693': '693', '695': '695', '696': '696', BSP: 'BSP', WSP: 'WSP', '9': 'US9', '10': 'US10', '10BE': '10BE', '14': 'US14', '15': 'US15', US9: 'US9', US10: 'US10', US14: 'US14', US15: 'US15', BRZ: 'BRZ', BLK: 'BLK', WHT: 'WHT', '605': 'US3', '606': 'US4', '611': 'US9', '612': 'US10', '613': 'US10B', '613E': '10BE', '618': 'US14', '619': 'US15', '625': 'US26', '626': 'US26D', '629': 'US32', '630': 'US32D' };
export const blenderFinish = (f: string) => finMap[f] ?? 'US26D';
const sizeTag = (s: string) => s.replace(/-1\/2/g, '.5').replace(/ /g, '');

const HINGE_SIZES = F(['3-1/2 x 3-1/2', '4 x 4', '4-1/2 x 4', '4-1/2 x 4-1/2', '4-1/2 x 5', '5 x 4-1/2', '5 x 5', '6 x 4-1/2']);
// hinge_5k specs: TA2714 4-1/2 (hinge-creator) + the person's approved Dropbox models (brought in 12/14, each matched to its
// Dropbox file within 0.0001")
const MODELED_HINGE_SPECS = new Set(['TA2714 4-1/2 x 4-1/2', 'TA2714 5 x 4-1/2', 'TA2314 4-1/2 x 4-1/2', 'BB1279 4-1/2 x 4-1/2', 'MPB79 4-1/2 x 4-1/2',
  'MPB68 5 x 4-1/2', 'MPB99 5 x 4-1/2', 'T4A3786 4-1/2 x 4-1/2', 'T4A3786 5 x 4-1/2']);
const NRP_HINGE_SPECS = new Set(['MPB79 4-1/2 x 4-1/2', 'MPB68 5 x 4-1/2', 'MPB99 5 x 4-1/2']);
// hinge_mck_types: swing clear, half mortise, half surface and spring hinges, from the person's Dropbox scripts (12/14).
// Swing clear types are built with their NRP set screw (as the person's models).
const MCK_TYPE_SPECS = new Set(['TA2895 4-1/2 x 4-1/2', 'TA2895 5 x 4-1/2', 'T4A3795 4-1/2 x 4-1/2', 'T4A3795 5 x 4-1/2', 'TA2774 4-1/2 x 4-1/2',
  'TA2774 5 x 4-1/2', 'T4A3784 4-1/2 x 4-1/2', 'TA2772 4-1/2 x 4-1/2', 'TA2772 5 x 4-1/2', 'T4A3782 4-1/2 x 4-1/2', 'T4A3782 5 x 4-1/2',
  'T4A3789 5 x 4-1/2', 'T4A3796 5 x 4-1/2', '1502 4-1/2 x 4-1/2']);
const MCK_SWING_CLEAR = /^(TA2895|T4A3795|T4A3789|T4A3796) /;

function hingeSeries(mfr: string, series: string, ansi: string, desc: string, fins: { code: string }[], modelAs?: string): Series {
  return {
    id: `${mfr}_${series}`.replace(/\W+/g, '_'), manufacturer: mfr, series, category: 'Hinges', description: ansi ? `${desc} (ANSI ${ansi})` : desc,
    format: mfr === 'McKinney' ? `${series} {size}{qc} {finish}{nrp}` : `${series} {size} {finish}{nrp}`,
    options: [
      { key: 'size', label: 'Size (H x W)', values: HINGE_SIZES },
      // McKinney electrified QC (Quick Connect) wires; placement after the size is an ASSUMPTION (McKinney Electrified Hinges catalog).
      ...(mfr === 'McKinney' ? [{ key: 'qc', label: 'Electrified (QC wires)', values: [{ code: '', label: 'None' }, { code: ' QC4', label: 'QC4 (4 wires)' }, { code: ' QC8', label: 'QC8 (8 wires)' }, { code: ' QC12', label: 'QC12 (12 wires)' }] , optional: true }] : []),
      { key: 'finish', label: 'Finish', values: fins },
      { key: 'nrp', label: 'Non-removable pin', values: [{ code: '', label: 'No' }, { code: ' NRP', label: 'NRP' }], optional: true },
    ],
    source: mfr === 'McKinney' ? 'McKinney Full Line Catalog 1010289 p.36-43 (sizes per series to confirm)' : 'Hager Catalog 2024 - Commercial Hinges (cross reference by ANSI number)',
    verified: false,
    model: (o) => {
      const spec = `${modelAs ?? series} ${o.size}`;
      if (o.qc) {
        if (spec !== 'TA2714 4-1/2 x 4-1/2') return `Electrified QC is modeled only for TA2714 4-1/2 x 4-1/2 (the person's Dropbox QC models).`;
        if (o.nrp) return 'QC with NRP is not modeled yet.';
        const q = Number(o.qc.replace(/\D/g, ''));
        return { family: 'hinge_qc', qc: q, finish: blenderFinish(o.finish), name: `${mfr}_${series}QC${q}-${sizeTag(o.size)}_Hinge_NA_v01`, part_number: '' };
      }
      if (MCK_TYPE_SPECS.has(spec)) {
        if (o.nrp && !MCK_SWING_CLEAR.test(spec)) return `NRP is not modeled for ${series} (the person's Dropbox model has none).`;
        return { family: 'hinge_mck_types', spec, finish: blenderFinish(o.finish), name: `${mfr}_${series}-${sizeTag(o.size)}${o.nrp ? 'NRP' : ''}_Hinge_NA_v01`, part_number: '' };
      }
      if (!MODELED_HINGE_SPECS.has(spec)) return `No template data yet for ${spec}. Load the McKinney template for this size (hinge-creator skill) to enable the model.`;
      if (o.nrp && !NRP_HINGE_SPECS.has(spec)) return `NRP is modeled only for ${[...NRP_HINGE_SPECS].join(', ')} (hinge_mp5_v01.py).`;
      return { family: 'hinge_5k', spec, ...(o.nrp ? { nrp: true } : {}), finish: blenderFinish(o.finish), name: `${mfr}_${series}-${sizeTag(o.size)}${o.nrp ? 'NRP' : ''}_Hinge_NA_v01`, part_number: '' };
    },
  };
}

// Read from the SARGENT 7800/8200 catalog (90115 11/26) Functions & Descriptions p.18-27 (12/13).
const S8200_FN = [
  ['8203', 'Classroom Deadlock'], ['8204', 'Storeroom or Closet (F07)'], ['8205', 'Office or Entry (F04)'], ['8206', 'Storeroom or Service'], ['8212', 'Passage with Indicator'],
  ['8213', 'Exit Latch'], ['8215', 'Passage or Closet'], ['8216', 'Apartment, Exit or Public Restroom (F09)'], ['8217', 'Asylum or Institutional'], ['8220', 'Deadlock'],
  ['8221', 'Deadlock'], ['8222', 'Deadlock'], ['8223', 'Classroom Deadlock'], ['8224', 'Room Door (F21)'], ['8225', 'Dormitory or Exit (F13)'], ['8226', 'Store Door (F14)'],
  ['8227', 'Closet or Storeroom'], ['8228', 'Dummy Trim Deadlock'], ['8229', 'Dummy Trim Deadlock'], ['8230', 'Dummy Trim Deadlock'], ['8231', 'Utility'], ['8235', 'Storeroom'],
  ['8236', 'Closet'], ['8237', 'Classroom (F05)'], ['8238', 'Classroom Security Intruder Latchbolt (F32)'], ['8239', 'Classroom Security Intruder Deadbolt (F33)'],
  ['8240', 'Classroom Security Intruder Deadbolt (F34)'], ['8241', 'Classroom Security Intruder Deadbolt'], ['8242', 'Classroom Security Intruder Latchbolt'],
  ['8243', 'Apartment Corridor Door'], ['8245', 'Dormitory or Exit'], ['8246', 'Dormitory or Exit'], ['8247', 'Front Door or Apartment Corridor Door'], ['8248', 'Store Door'],
  ['8249', 'Security Deadbolt'], ['8250', 'Hotel Guest (F15)'], ['8251', 'Storeroom Deadbolt'], ['8252', 'Institutional Deadbolt'], ['8255', 'Office or Entry'],
  ['8256', 'Office & Inner Entry'], ['8257', 'Institutional Privacy'], ['8258', 'Institutional Privacy'], ['8259', 'Double Locking'], ['8265', 'Privacy Bath/Bedroom (F22)'],
  ['8266', 'Privacy Bath/Bedroom (F19)'], ['8267', 'Institutional Privacy'], ['8268', 'Privacy Bath/Bedroom'], ['8289', 'Holdback'], ['8290', 'Classroom Security Holdback'],
  ['8291', 'All Purpose Holdback'], ['8292', 'All Purpose Holdback'], ['8293', 'Trim Dummy'], ['8294', 'Trim Dummy'], ['8295', 'Single Trim Dummy'], ['8296', 'Double Trim Dummy'],
  ['8297', 'Active Trim Dummy'],
].map(([code, label]) => ({ code, label }));
/** 8200 functions built from the mortise-lockbody-creator script (same lock body, A4741 p.2). */
export const LOCK_8200_BUILT = ['8204', '8205', '8206', '8213', '8231', '8236', '8237', '8238'];
const S10X_FN = [
  ['10G04', 'Storeroom'], ['10G05', 'Entry / office'], ['10G16', 'Classroom security'], ['10G37', 'Classroom'], ['10G38', 'Classroom security'], ['10U15', 'Passage'], ['10U65', 'Privacy'],
].map(([code, label]) => ({ code, label }));
const LEVERS = ['A', 'B', 'E', 'F', 'J', 'L', 'P', 'W'].map((code) => ({ code, label: `${code} lever` }));
const P2 = (l: string[][]) => l.map(([code, label]) => ({ code, label }));
// SARGENT 7800/8200 catalog How To Order p.51 (12/13): {options-}82 {function} {rose/escutcheon}{lever} {finish} {hand};
// e.g. "8205 LNA 3" = function 05, LN rose, A lever, finish 3; "8225 FEL"; "8205 x WTL". No rose/escutcheon code = lock body only.
const S8200_STD_LEVERS = ['A', 'B', 'E', 'F', 'J', 'L', 'P', 'W'];
const S8200_TRIM = P2([['', 'body only (no trim)'], ['LN', 'LN rose'], ['L', 'L rose'], ['E', 'E rose'], ['O', 'O rose']]);
const S8200_TRIM_MORE = P2([['CO', 'CO rose (Studio)'], ['CR', 'CR rose'], ['TO', 'TO rose (Studio)'], ['TR', 'TR rose'], ['E2', 'E2 rose (Studio)'], ['E3', 'E3 rose (Studio)'],
  ['E4', 'E4 rose (Studio)'], ['CE', 'CE escutcheon'], ['TE', 'TE escutcheon'], ['LE1', 'LE1 escutcheon'], ['LE2', 'LE2 escutcheon'], ['LE3', 'LE3 escutcheon (concealed cylinder)'],
  ['LE4', 'LE4 escutcheon (concealed cylinder)'], ['LW1', 'LW1 escutcheon'], ['LS', 'LS security escutcheon'], ['WT', 'WT escutcheon'], ['VN1', 'VN1 escutcheon (indicator)'],
  ['FE', 'FE freewheeling trim']]);
// Standard levers built as LN rose trim files (catalog 90115 p.11; L since v0.41.0, the rest since v0.49.0)
const SARGENT_STD_LEVERS = ['A', 'B', 'E', 'F', 'J', 'L', 'P', 'W'];
const S8200_LEVER = [{ code: '', label: '' }, ...LEVERS];
const S8200_LEVER_MORE = [
  ...P2([['G', 'Gulfport lever (Coastal)'], ['R', 'Rockport lever (Coastal)'], ['S', 'Sanibel lever (Coastal)'], ['Y', 'Yarmouth lever (Coastal)']]),
  ...['MB', 'MC', 'MD', 'ME', 'MF', 'MG', 'MH', 'MI', 'MJ', 'MN', 'MO', 'MP', 'MS', 'MT', 'MU', 'MW', 'MZ', 'ND', 'NF', 'NJ', 'NU', 'GT', 'WG',
    'H001', 'H002', 'H003', 'H004', 'H005', 'H006', 'H008', 'H011', 'H015', 'H016', 'H017', 'H018'].map((code) => ({ code, label: `${code} lever (Studio)` })),
  ...['RAG', 'RAL', 'RAM', 'RAS', 'RCM', 'REM', 'RGM'].map((code) => ({ code, label: `${code} lever (Gramercy)` })),
];
const S8200_FIN_MORE = F(['10BL', '20D', '26DSG', '26DCP', '32DSG', '32DCP']);
/** Combinations from catalog p.7-13 and 52: a lever only with a rose/escutcheon and none without; LE2-LE4, LW1, LS, WT and
 *  FE take the standard levers only; Coastal levers not with CO/TO; Gramercy roses/escutcheons as p.52 lists. */
function s8200Valid(o: Record<string, string>) {
  if (!o.trim !== !o.lever) return false;
  if (!o.trim) return true;
  const std = S8200_STD_LEVERS.includes(o.lever);
  if (['LE2', 'LE3', 'LE4', 'LW1', 'LS', 'WT', 'FE'].includes(o.trim) && !std) return false;
  if (['G', 'R', 'S', 'Y'].includes(o.lever) && ['CO', 'TO'].includes(o.trim)) return false;
  if (o.lever.startsWith('R') && o.lever.length === 3 && !['E2', 'E3', 'E4', 'O', 'CO', 'TO', 'LN', 'CR', 'TR', 'CE', 'TE', 'LE1', 'VN1'].includes(o.trim)) return false;
  return true;
}


// ---- SARGENT 80 / PE80 exit devices (exit-device-creator skill). One series per device family.
// Function digits and the rail-size letter after them follow the skill's sample "PE8813F"; seed list, confirm.
const EXIT_FAMILIES: [string, string, string, string[]][] = [
  ['PE88', 'PE8800', 'PE80 rim, wide stile', ['04', '10', '13', '15', '16']],
  ['PE85', 'PE8500', 'PE80 rim, narrow stile', ['04', '10', '13', '15', '16']],
  ['88', '8800', '80 Series rim, wide stile', ['04', '10', '13', '15', '16']],
  ['85', '8500', '80 Series rim, narrow stile', ['04', '10', '13', '15', '16']],
  ['PE89', 'PE8900', 'PE80 mortise', ['04', '10', '13', '15', '16']],
  ['PE83', 'PE8300', 'PE80 mortise, narrow stile', ['04', '10', '13', '15', '16']],
  ['89', '8900', '80 Series mortise', ['04', '10', '13', '15', '16']],
  ['83', '8300', '80 Series mortise, narrow stile', ['04', '10', '13', '15', '16']],
  ['PE87', 'PE8700', 'PE80 surface vertical rod', ['04', '10', '13', '15', '16']],
  ['NB-PE87', 'NB-PE8700', 'PE80 surface vertical rod, less bottom rod', ['04', '10', '13', '15', '16']],
  ['87', '8700', '80 Series surface vertical rod', ['04', '10', '13', '15', '16']],
  ['NB-87', 'NB-8700', '80 Series surface vertical rod, less bottom rod', ['04', '10', '13', '15', '16']],
  ['PE86', 'PE8600', 'PE80 concealed vertical rod', ['04', '10', '13', '15', '16']],
  ['NB-PE86', 'NB-PE8600', 'PE80 concealed vertical rod, less bottom rod', ['04', '10', '13', '15', '16']],
  ['PE84', 'PE8400', 'PE80 concealed vertical rod, narrow stile', ['04', '10', '13', '15', '16']],
  ['NB-PE84', 'NB-PE8400', 'PE80 concealed vertical rod, narrow stile, less bottom rod', ['04', '10', '13', '15', '16']],
  ['86', '8600', '80 Series concealed vertical rod', ['04', '10', '13', '15', '16']],
  ['NB-86', 'NB-8600', '80 Series concealed vertical rod, less bottom rod', ['04', '10', '13', '15', '16']],
  ['84', '8400', '80 Series concealed vertical rod, narrow stile', ['04', '10', '13', '15', '16']],
  ['NB-84', 'NB-8400', '80 Series concealed vertical rod, narrow stile, less bottom rod', ['04', '10', '13', '15', '16']],
];
const EXIT_FN: Record<string, string> = { '04': 'Night latch', '10': 'Exit only', '13': 'Key retracts / locks trim', '15': 'Passage', '16': 'Key outside unlocks' };
const RAIL_SIZES = [{ code: 'E', label: 'E (32" door)' }, { code: 'F', label: 'F (36" door)' }, { code: 'J', label: 'J (42" door)' }, { code: 'G', label: 'G (48" door)' }];
const EXIT_SERIES: Series[] = EXIT_FAMILIES.map(([prefix, model, desc, fns]) => ({
  id: `Sargent_${model}`.replace(/\W+/g, '_'), manufacturer: 'Sargent', series: model, category: 'Exit devices', description: `${desc} exit device (device only; trim is its own part)`,
  format: '{fire}' + prefix + '{function}{rail} {finish}',
  options: [
    { key: 'fire', label: 'Fire rated', values: [{ code: '', label: 'No' }, { code: '12-', label: 'Fire exit hardware (12-)' }], optional: true },
    { key: 'function', label: 'Function', values: fns.map((code) => ({ code, label: EXIT_FN[code] })) },
    { key: 'rail', label: 'Rail size', values: RAIL_SIZES },
    { key: 'finish', label: 'Finish', values: F(['10B', '26D', '32D', 'BSP']) },
  ],
  source: 'Sargent PE80 / 80 Series catalog (rail sizes p.73); models from the exit-device-creator skill. Function list is a seed list, confirm.', verified: false,
  model: (o) => model === 'PE8800'
    ? (o.function === '04' && o.rail === 'F' && !o.fire
      ? { family: 'exit_80', kind: 'device', model, rail: 'F', hand: 'RHR', finish: blenderFinish(o.finish), name: 'Sargent_PE8800-F_ExitDevice_RHR_v02', part_number: `PE8804 F ${o.finish} RHR 649` }
      : PE8800_ONLY)
    : ({ family: 'exit_80', kind: 'device', model, rail: o.rail, hand: 'RHR', finish: blenderFinish(o.finish),
    name: `Sargent_${model}-${o.rail}_ExitDevice_RHR_v01`, part_number: '' }),
}));
/** Removed 12/14 (person's decision) so they can be remodeled to the parts-manual standard; copies are in git history (models/_rejected, removed 12/18). */
const PE8800_ONLY = 'Only PE8804 F (standard, 36" door) is modeled to the PE80 parts manual (AADSS1234154) so far; other PE8800 functions and rails are not modeled yet.';
// P704 WE trim with the L lever, remodeled 12/15 to the PE80 parts manual p.127 (AADSS1234154) and P700 install A8312-1 (AADSS1234558).
// Catalog AADSS1234160 p.15/p.16: trim code WE + lever design letter (e.g. PE8804 F WEL 32D RHR 649); P704 = trim for function 04.
const P704_ONLY = 'Only the P704 WE trim with the L lever is modeled to the PE80 parts manual so far; other levers and P700 functions are not modeled yet.';
const EXIT_TRIM: Series = {
  id: 'Sargent_P700_WE', manufacturer: 'Sargent', series: 'P700 WE trim', category: 'Exit devices', description: 'Exit device lever trim, P700 wide escutcheon (outside trim, its own part)',
  format: 'P704 WE{lever} {finish}',
  options: [{ key: 'lever', label: 'Lever', values: LEVERS }, { key: 'finish', label: 'Finish', values: F(['10B', '26D', '32D', 'BSP']) }],
  source: 'Sargent PE80 parts manual AADSS1234154 p.127; catalog AADSS1234160 p.16, p.74, p.78; install A8312-1 AADSS1234558', verified: false,
  model: (o) => o.lever === 'L'
    ? { family: 'exit_80', kind: 'trim', trim: 'P704', lever: 'L', hand: 'RHR', finish: blenderFinish(o.finish), name: 'Sargent_P704WE-L_Trim_RHR_v02', part_number: `P704 WEL ${o.finish}` }
    : P704_ONLY,
};


// ---- Corbin Russwin DC8000 surface closer (surface-closer-creator skill, catalog 45528 06/26). Seed list, confirm.
const DC8000: Series = {
  id: 'CR_DC8000', manufacturer: 'Corbin Russwin', series: 'DC8000', category: 'Closers', description: 'Surface closer, regular / parallel / top jamb mounting',
  format: '{model} {arm} {finish}',
  options: [
    { key: 'model', label: 'Mounting', values: [{ code: 'DC8200', label: 'Regular arm' }, { code: 'DC8210', label: 'Parallel arm' }, { code: 'DC8220', label: 'Top jamb' }] },
    { key: 'arm', label: 'Arm', values: [{ code: '688F95', label: 'Standard arm' }, { code: '688F77', label: 'Hold-open arm' }] },
    { key: 'finish', label: 'Finish', values: F(['689', '690', '691', '693', '695', '696']) },
  ],
  source: 'Corbin Russwin DC8000 catalog 45528 06/26 (surface-closer-creator skill)', verified: false,
  model: (o) => {
    const mount = ({ DC8200: 'regular', DC8210: 'parallel', DC8220: 'topjamb' } as Record<string, string>)[o.model];
    return { family: 'closer_dc8000', mount, arm: o.arm, finish: blenderFinish(o.finish), name: `CorbinRusswin_${o.model}-${o.arm}_Closer_NA_v01`, part_number: '' };
  },
};

export const SERIES: Series[] = [
  hingeSeries('McKinney', 'TA2714', 'A8112', 'Steel, 5 knuckle, 2 ball bearing, standard weight, full mortise', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'T2714', 'A8133', 'Steel, 5 knuckle, plain bearing, standard weight, full mortise', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'T4A3786', 'A8111', 'Steel, 5 knuckle, 4 ball bearing, heavy weight, full mortise', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'TA2314', 'A5112', 'Stainless, 5 knuckle, 2 ball bearing, standard weight, full mortise', HINGE_SS_FIN),
  hingeSeries('McKinney', 'T2314', 'A5133', 'Stainless, 5 knuckle, plain bearing, standard weight, full mortise', HINGE_SS_FIN),
  hingeSeries('McKinney', 'T4A3386', 'A5111', 'Stainless, 5 knuckle, 4 ball bearing, heavy weight, full mortise', HINGE_SS_FIN),
  hingeSeries('Hager', 'BB1279', 'A8112', 'Steel, 5 knuckle, ball bearing, standard weight', HINGE_STEEL_FIN),
  hingeSeries('Hager', '1279', 'A8133', 'Steel, 5 knuckle, plain bearing, standard weight', HINGE_STEEL_FIN),
  hingeSeries('Hager', 'BB1168', 'A8111', 'Steel, 5 knuckle, ball bearing, heavy weight', HINGE_STEEL_FIN),
  hingeSeries('Hager', 'BB1191', 'A5112', 'Stainless, 5 knuckle, ball bearing, standard weight', HINGE_SS_FIN),
  hingeSeries('Hager', '1191', 'A5133', 'Stainless, 5 knuckle, plain bearing, standard weight', HINGE_SS_FIN),
  hingeSeries('Hager', 'BB1199', 'A5111', 'Stainless, 5 knuckle, ball bearing, heavy weight', HINGE_SS_FIN),
  // Stanley (Best Hinges) and McKinney MacPro: ASSUMPTION series numbers from general knowledge, confirm against their catalogs.
  hingeSeries('Stanley', 'FBB179', 'A8112', 'Steel, 5 knuckle, ball bearing, standard weight (ASSUMPTION)', HINGE_STEEL_FIN, 'TA2714'),
  hingeSeries('Stanley', 'FBB168', 'A8111', 'Steel, 5 knuckle, ball bearing, heavy weight (ASSUMPTION)', HINGE_STEEL_FIN),
  hingeSeries('Stanley', 'FBB191', 'A5112', 'Stainless, 5 knuckle, ball bearing, standard weight (ASSUMPTION)', HINGE_SS_FIN),
  hingeSeries('Stanley', 'FBB199', 'A5111', 'Stainless, 5 knuckle, ball bearing, heavy weight (ASSUMPTION)', HINGE_SS_FIN),
  hingeSeries('McKinney', 'MPB79', 'A8112', 'MacPro, steel, 5 knuckle, ball bearing, standard weight (template 55432)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'TA2895', '', 'Swing clear, steel, 5 knuckle, 2 ball bearing, standard weight, full mortise (templates 55353/55354; NRP set screw)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'T4A3795', '', 'Swing clear, steel, 5 knuckle, 4 ball bearing, heavy weight, full mortise (templates 55358/55359; NRP set screw)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'T4A3789', '', 'Swing clear, heavy weight, half mortise (template 210-15; NRP set screw)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'T4A3796', '', 'Swing clear, heavy weight, half surface (template 55379; NRP set screw)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'TA2774', '', 'Half mortise, steel, 2 ball bearing, standard weight (templates 55361/55362)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'T4A3784', '', 'Half mortise, steel, 4 ball bearing, heavy weight (template 55365)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'TA2772', '', 'Half surface, steel, 2 ball bearing, standard weight (templates 55369/55370)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'T4A3782', '', 'Half surface, steel, 4 ball bearing, heavy weight (templates 55373/55374)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', '1502', '', 'Spring hinge, single acting, full mortise (template 540-98)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'MPB68', 'A8111', 'MacPro, steel, 5 knuckle, 4 ball bearing, heavy weight (template 55434)', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'MPB99', 'A5111', 'MacPro, stainless, 5 knuckle, 4 ball bearing, heavy weight (template 55434)', HINGE_SS_FIN),
  hingeSeries('McKinney', 'MPB91', 'A5112', 'MacPro, stainless, 5 knuckle, ball bearing, standard weight (ASSUMPTION)', HINGE_SS_FIN),
  hingeSeries('McKinney', 'MP79', 'A8133', 'MacPro, steel, 5 knuckle, plain bearing, standard weight (ASSUMPTION)', HINGE_STEEL_FIN),
  {
    id: 'Sargent_8200', manufacturer: 'Sargent', series: '8200', category: 'Locks', description: 'Mortise lock',
    // How to order (catalog p.51, person 12/13): 8205 LNA 3 = function 8205, LN rose + A lever, finish 3. Build only what
    // the number names: no rose/escutcheon code = lock body only.
    format: '{function} {trim}{lever} {finish}',
    options: [{ key: 'function', label: 'Function', values: S8200_FN }, { key: 'trim', label: 'Rose / escutcheon', values: S8200_TRIM, more: S8200_TRIM_MORE },
      { key: 'lever', label: 'Lever', values: S8200_LEVER, more: S8200_LEVER_MORE }, { key: 'finish', label: 'Finish', values: SARGENT_FIN, more: S8200_FIN_MORE }],
    valid: s8200Valid,
    source: 'SARGENT 7800/8200 catalog 90115 (sargentlock.com AADSS1004639): How To Order p.51, functions p.18-27, levers and trim p.7-13, Gramercy p.52 (read 12/13). Lock body: parts manual A4741, template 7057', verified: true,
    // An ordered 8200 (e.g. 8204 LNA 3) is the full lock set: lock body + cylinder (A4741 p.2) and the LN trim on each
    // side the function has trim. Separate files, placed together (person 12/13): the body file and the trim file.
    model: (o) => LOCK_8200_BUILT.includes(o.function)
      ? lockset(`Sargent_8200-${o.function}-${o.trim}${o.lever}_Lockset_RH_v01`, `${o.function} ${o.trim}${o.lever} ${o.finish}`.replace(/\s+/g, ' '),
          { family: 'lock_8200', function: o.function, hand: 'RH', finish: blenderFinish(o.finish), name: `Sargent_8200-${o.function}_LockBody_RH_v03`, part_number: `${o.function} (lock body)` },
          !o.trim ? undefined : o.trim === 'LN' && SARGENT_STD_LEVERS.includes(o.lever) ? { family: 'lever_trim', lever: o.lever, ...(o.lever === 'L' ? { rev: 2 } : {}), rose: 'LN', hand: 'RH', finish: blenderFinish(o.finish), name: `Sargent_LN${o.lever}_Lever_RH_v${o.lever === 'L' ? '02' : '01'}`, part_number: `LN${o.lever} (trim)` } : null,
          `Sargent ${o.trim}${o.lever} trim (${[...S8200_TRIM, ...S8200_TRIM_MORE].find((t) => t.code === o.trim)?.label ?? o.trim}, ${[...S8200_LEVER, ...S8200_LEVER_MORE].find((t) => t.code === o.lever)?.label ?? o.lever}) is not modeled yet; the LN rose with the standard levers A, B, E, F, J, L, P and W is. The lock body is shown without trim.`)
      : `${o.function} is not built yet. Built: ${LOCK_8200_BUILT.join(', ')} (the A4741 p.2 lock body). ${o.function} needs its own parts manual page.`,
  },
  {
    id: 'Sargent_10X', manufacturer: 'Sargent', series: '10X Line', category: 'Locks', description: 'Cylindrical (bored) lock, L rose',
    format: '{function} L{lever} {finish}',
    options: [{ key: 'function', label: 'Function', values: S10X_FN }, { key: 'lever', label: 'Lever', values: LEVERS }, { key: 'finish', label: 'Finish', values: SARGENT_FIN }],
    source: 'Sargent 10X Line catalog — seed list, confirm. Lock: parts manual A8287, template A8294', verified: false,
    // Full lock set from the cylindrical-lockbody-creator skill (10XG05 with L lever and L rose so far).
    model: (o) => o.function === '10G05' && o.lever === 'L'
      ? { family: 'lock_10x', kind: 'set', function: '10XG05', hand: 'RH', finish: blenderFinish(o.finish), name: 'Sargent_10XG05-LL_Lockset_RH_v01', part_number: '' }
      : `Only 10XG05 with the L lever is built so far (cylindrical-lockbody-creator). ${o.function} L${o.lever} needs its own script copy and parts manual check (A8287).`,
  },
  ...EXIT_SERIES,
  EXIT_TRIM,
  DC8000,
  {
    id: 'Sargent_351', manufacturer: 'Sargent', series: '351', category: 'Closers', description: 'Surface closer',
    format: '351 {arm} {finish}',
    options: [
      { key: 'arm', label: 'Arm', values: [['O', 'Regular arm'], ['P9', 'Parallel arm'], ['P10', 'Parallel arm, heavy'], ['CPS', 'Parallel arm, cush stop'], ['CPSH', 'Parallel arm, cush stop + hold open'], ['UO', 'Top jamb']].map(([code, label]) => ({ code, label })) },
      { key: 'finish', label: 'Finish', values: F(['EN', 'BRZ', 'BLK', 'WHT']) },
    ],
    source: 'Arm codes and finishes: Sargent 351 catalog (seed list). Parts: Sargent parts manual 90902 (AADSS1061306) p.4 body, p.10-11 CPS/CPSH arms. Placement: 351 CPS/CPSH template A7379 (AADSS1055752). Model: closer_351 Blender script, checked against the parts manual 12/14.', verified: false,
    model: (o) => (o.arm === 'CPS' || o.arm === 'CPSH')
      ? { family: 'closer_351', arm: o.arm, hold_open: 105, finish: o.finish, name: `Sargent_351-${o.arm}_Closer_NA_v01`, part_number: `351 ${o.arm} ${o.finish}` }
      : `Arm ${o.arm} is not in the closer builder yet (build-closer-model covers CPS / CPSH).`,
  },
  {
    id: 'Rockwood_K1050', manufacturer: 'Rockwood', series: 'K1050', category: 'Protection plates', description: 'Kick plate, .050" stainless, beveled 3 sides',
    format: 'K1050 {height} x {width} {finish}',
    options: [
      { key: 'height', label: 'Height', values: F(['6', '8', '10', '12', '16']) },
      { key: 'width', label: 'Width', values: F(Array.from({ length: 11 }, (_, i) => String(26 + i * 2))) },
      { key: 'finish', label: 'Finish', values: F(['US32D', 'US32', 'US4', 'US10B']) },
    ],
    source: 'Rockwood protection plate catalog (made to order sizes)', verified: false,
    model: (o) => ({ family: 'plate', height: Number(o.height), width: Number(o.width), finish: o.finish, name: `Rockwood_K1050-${o.height}x${o.width}_KickPlate_NA_v01`, part_number: '' }),
  },
  {
    id: 'Pemko_171A', manufacturer: 'Pemko', series: '171A', category: 'Thresholds', description: 'Saddle threshold 5" x 1/2", aluminum',
    format: '171A x {length}', options: [{ key: 'length', label: 'Length', values: F(['36', '42', '48', '60', '72', '96']) }],
    source: 'Pemko catalog 171A', verified: false,
    model: (o) => ({ family: 'threshold', length: Number(o.length), finish: '689', name: `Pemko_171A-${o.length}_Threshold_NA_v01`, part_number: '' }),
  },
  {
    // the person's approved Dropbox models (hinge_pemko_fm_v01.py, matched within 0.0001" 12/14); C = clear anodized
    id: 'Pemko_FM_HD1', manufacturer: 'Pemko', series: 'FM_HD1', category: 'Hinges', description: 'Geared continuous hinge, full mortise, heavy duty',
    format: 'CFM{length}HD1', options: [{ key: 'length', label: 'Length', values: F(['83', '85', '95', '107', '119']) }],
    source: 'Pemko drawing AADSS1051129; templates FM83_1100, FM85_STD_HD1, FM95_1100, FM120_STD_HD1 (via the Dropbox script)', verified: false,
    model: (o) => ({ family: 'hinge_pemko_fm', length: Number(o.length), finish: '628', name: `Pemko_FM${o.length}HD1_ContHinge_NA_v01`, part_number: '' }),
  },  ...MORE_SERIES,
];

/** Every part number for every series (seed tables) — computed, not stored. */
/** Every lockset part number builds the whole set unless it is ordered as a body only (person 12/13): the lock body
 *  and the trim are separate files, placed together. Trim files are right hand with the lever pointing -X; a right
 *  hand lock body has its lever pointing +X (to the hinges), so its trim is the mirror (= the left hand file). */
/** Only what the part number names is built (person 12/13): trim undefined = the number has no trim designation
 *  (body only); null = it names trim the program has not modeled yet (said so, never replaced by another design). */
export function lockset(name: string, part_number: string, body: ModelJob, trim: ModelJob | null | undefined, missing: string): ModelJob {
  if (trim === undefined) return { ...body, name: body.name, part_number };
  return { family: 'set', name, part_number, finish: body.finish, components: [
    { role: 'body', job: body },
    { role: 'trim', side: 'outside', mount: 'LeverOutside', mirror_x: true, ...(trim ? { job: trim } : { missing }) },
    { role: 'trim', side: 'inside', mount: 'LeverInside', mirror_x: true, ...(trim ? { job: trim } : { missing }) },
  ] };
}

export function enumerate(series: Series): CatalogItem[] {
  const out: CatalogItem[] = [];
  const rec = (i: number, acc: Record<string, string>) => {
    if (i === series.options.length) {
      if (series.valid && !series.valid(acc)) return;
      out.push(itemFor(series, acc));
      return;
    }
    for (const v of series.options[i].values) rec(i + 1, { ...acc, [series.options[i].key]: v.code });
  };
  rec(0, {});
  return out;
}

function itemFor(series: Series, acc: Record<string, string>): CatalogItem {
  const pn = series.format.replace(/\{(\w+)\}/g, (_, k) => acc[k] ?? '').replace(/\s+/g, ' ').trim();
  const desc = series.options.map((o) => [...o.values, ...(o.more ?? [])].find((v) => v.code === acc[o.key])?.label).filter(Boolean).join(', ');
  return { pn, manufacturer: series.manufacturer, series: series.series, category: series.category, description: `${series.description}${desc ? ' — ' + desc : ''}`, options: { ...acc }, seriesId: series.id, source: series.source, verified: series.verified };
}

/** Read a typed part number with each series' order format and code tables (listed + more codes). Separators
 *  " x " and extra spaces are ignored, case too. Every reading the How To Order rules allow is returned. */
export function decode(pn: string, list: Series[] = SERIES): CatalogItem[] {
  const text = pn.toUpperCase().replace(/\s+X\s+/g, ' ').replace(/\s+/g, ' ').trim();
  if (!text) return [];
  const out: CatalogItem[] = [];
  for (const s of list) {
    const parts = s.format.split(/(\{\w+\})/).filter((x) => x !== '');
    const opts = new Map(s.options.map((o) => [o.key, o]));
    const rec = (pi: number, pos: number, acc: Record<string, string>) => {
      if (out.length > 50) return;
      if (pi === parts.length) {
        if (pos === text.length && (!s.valid || s.valid(acc))) out.push(itemFor(s, acc));
        return;
      }
      const part = parts[pi];
      const m = /^\{(\w+)\}$/.exec(part);
      if (!m) { // literal: spaces are optional, other characters must match
        let p = pos;
        for (const ch of part.toUpperCase()) { if (ch === ' ') { while (text[p] === ' ') p++; } else if (text[p] === ch) p++; else return; }
        rec(pi + 1, p, acc);
        return;
      }
      const o = opts.get(m[1]);
      if (!o) { rec(pi + 1, pos, acc); return; }
      for (const v of [...o.values, ...(o.more ?? [])]) {
        if (text.startsWith(v.code.toUpperCase(), pos)) rec(pi + 1, pos + v.code.length, { ...acc, [o.key]: v.code });
      }
    };
    rec(0, 0, {});
  }
  const seen = new Set<string>();
  return out.filter((i) => !seen.has(i.seriesId + '|' + i.pn) && !!seen.add(i.seriesId + '|' + i.pn));
}

/** A part number the program builds completely today (rollback 12/14): its skill script builds it, and every component
 *  its number names (lock body + trim) is modeled. Only these are listed; any other valid number still decodes when typed. */
export function isComplete(item: CatalogItem): boolean {
  const j = modelFor(item);
  if (typeof j === 'string') return false;
  return !(j.family === 'set' && (j.components as { missing?: string }[] | undefined)?.some((c) => c.missing));
}

export function modelFor(item: CatalogItem): ModelJob | string {
  const s = SERIES.find((x) => x.id === item.seriesId);
  if (!s?.model) return 'No 3D builder for this series yet.';
  const j = s.model(item.options);
  if (typeof j !== 'string') j.part_number = item.pn;
  return j;
}
