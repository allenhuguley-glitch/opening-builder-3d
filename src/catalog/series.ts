import type { ModelJob } from '../models/library';

/**
 * Part-number catalog. Each series is a "how to order" table: the program multiplies its option lists
 * to list every orderable part number. No 3D model is made until the user asks for one.
 *
 * `verified` = the option lists were checked against the named catalog page. Seed lists that have not
 * been checked are flagged so the person can confirm them (or import the catalog to replace them).
 */
export interface Option { key: string; label: string; values: { code: string; label?: string }[]; optional?: boolean }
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
const finMap: Record<string, string> = { '26D': 'US26D', '26': 'US26', '32D': 'US32D', '32': 'US32', '10B': 'US10B', '3': 'US3', '4': 'US4', US26D: 'US26D', US26: 'US26', US32D: 'US32D', US32: 'US32', US10B: 'US10B', US3: 'US3', US4: 'US4', USP: 'USP', EN: 'EN', '689': '689' };
const blenderFinish = (f: string) => finMap[f] ?? 'US26D';
const sizeTag = (s: string) => s.replace(/-1\/2/g, '.5').replace(/ /g, '');

const HINGE_SIZES = F(['3-1/2 x 3-1/2', '4 x 4', '4-1/2 x 4', '4-1/2 x 4-1/2', '4-1/2 x 5', '5 x 4-1/2', '5 x 5', '6 x 4-1/2']);
const MODELED_HINGE_SPECS = new Set(['TA2714 4-1/2 x 4-1/2']);

function hingeSeries(mfr: string, series: string, ansi: string, desc: string, fins: { code: string }[], modelAs?: string): Series {
  return {
    id: `${mfr}_${series}`.replace(/\W+/g, '_'), manufacturer: mfr, series, category: 'Hinges', description: `${desc} (ANSI ${ansi})`,
    format: `${series} {size} {finish}{nrp}`,
    options: [
      { key: 'size', label: 'Size (H x W)', values: HINGE_SIZES },
      { key: 'finish', label: 'Finish', values: fins },
      { key: 'nrp', label: 'Non-removable pin', values: [{ code: '', label: 'No' }, { code: ' NRP', label: 'NRP' }], optional: true },
    ],
    source: mfr === 'McKinney' ? 'McKinney Full Line Catalog 1010289 p.36-43 (sizes per series to confirm)' : 'Hager Catalog 2024 - Commercial Hinges (cross reference by ANSI number)',
    verified: false,
    model: (o) => {
      const spec = `${modelAs ?? series} ${o.size}`;
      if (!MODELED_HINGE_SPECS.has(spec)) return `No template data yet for ${spec}. Load the McKinney template for this size (hinge-creator skill) to enable the model.`;
      if (o.nrp) return 'NRP set screw is not in the hinge script yet (hinge-creator: "Not yet in the script").';
      return { family: 'hinge_5k', spec, finish: blenderFinish(o.finish), name: `${mfr}_${series}-${sizeTag(o.size)}_Hinge_NA_v01`, part_number: '' };
    },
  };
}

const S8200_FN = [
  ['8204', 'Storeroom'], ['8205', 'Office / entry'], ['8206', 'Apartment / corridor'], ['8215', 'Passage'], ['8217', 'Asylum / institutional'],
  ['8225', 'Dormitory / exit'], ['8236', 'Closet'], ['8237', 'Classroom'], ['8238', 'Classroom security'], ['8243', 'Apartment entry'], ['8265', 'Privacy'],
].map(([code, label]) => ({ code, label }));
const S10X_FN = [
  ['10G04', 'Storeroom'], ['10G05', 'Entry / office'], ['10G16', 'Classroom security'], ['10G37', 'Classroom'], ['10G38', 'Classroom security'], ['10U15', 'Passage'], ['10U65', 'Privacy'],
].map(([code, label]) => ({ code, label }));
const LEVERS = ['A', 'B', 'E', 'F', 'J', 'L', 'P', 'W'].map((code) => ({ code, label: `${code} lever` }));

export const SERIES: Series[] = [
  hingeSeries('McKinney', 'TA2714', 'A8112', 'Steel, 5 knuckle, 2 ball bearing, standard weight, full mortise', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'T2714', 'A8133', 'Steel, 5 knuckle, plain bearing, standard weight, full mortise', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'T4A3786', 'A8111', 'Steel, 5 knuckle, 4 ball bearing, heavy weight, full mortise', HINGE_STEEL_FIN),
  hingeSeries('McKinney', 'TA2314', 'A5112', 'Stainless, 5 knuckle, 2 ball bearing, standard weight, full mortise', HINGE_SS_FIN),
  hingeSeries('McKinney', 'T2314', 'A5133', 'Stainless, 5 knuckle, plain bearing, standard weight, full mortise', HINGE_SS_FIN),
  hingeSeries('McKinney', 'T4A3386', 'A5111', 'Stainless, 5 knuckle, 4 ball bearing, heavy weight, full mortise', HINGE_SS_FIN),
  hingeSeries('Hager', 'BB1279', 'A8112', 'Steel, 5 knuckle, ball bearing, standard weight', HINGE_STEEL_FIN, 'TA2714'),
  hingeSeries('Hager', '1279', 'A8133', 'Steel, 5 knuckle, plain bearing, standard weight', HINGE_STEEL_FIN),
  hingeSeries('Hager', 'BB1168', 'A8111', 'Steel, 5 knuckle, ball bearing, heavy weight', HINGE_STEEL_FIN),
  hingeSeries('Hager', 'BB1191', 'A5112', 'Stainless, 5 knuckle, ball bearing, standard weight', HINGE_SS_FIN),
  hingeSeries('Hager', '1191', 'A5133', 'Stainless, 5 knuckle, plain bearing, standard weight', HINGE_SS_FIN),
  hingeSeries('Hager', 'BB1199', 'A5111', 'Stainless, 5 knuckle, ball bearing, heavy weight', HINGE_SS_FIN),
  {
    id: 'Sargent_8200', manufacturer: 'Sargent', series: '8200', category: 'Locks', description: 'Mortise lock, lever trim with LN rose',
    format: '{function} LN{lever} {finish}',
    options: [{ key: 'function', label: 'Function', values: S8200_FN }, { key: 'lever', label: 'Lever', values: LEVERS }, { key: 'finish', label: 'Finish', values: SARGENT_FIN }],
    source: 'Sargent 8200 Series catalog (functions p.4-9, levers p.11) — seed list, confirm', verified: false,
    model: (o) => o.lever === 'L'
      ? { family: 'lever_trim', lever: 'L', rose: 'LN', hand: 'RH', finish: blenderFinish(o.finish), name: `Sargent_LN${o.lever}_Lever_RH_v01`, part_number: '' }
      : `Lever ${o.lever} needs its spec entry in the lever builder (lever-creator: loft levers B, E, F, W, A; sweep J).`,
  },
  {
    id: 'Sargent_10X', manufacturer: 'Sargent', series: '10X Line', category: 'Locks', description: 'Cylindrical (bored) lock, L rose',
    format: '{function} L{lever} {finish}',
    options: [{ key: 'function', label: 'Function', values: S10X_FN }, { key: 'lever', label: 'Lever', values: LEVERS }, { key: 'finish', label: 'Finish', values: SARGENT_FIN }],
    source: 'Sargent 10X Line catalog — seed list, confirm', verified: false,
    model: () => '10X chassis and L rose are not built in Blender yet. Load the 10X template / parts manual.',
  },
  {
    id: 'Sargent_80_8800', manufacturer: 'Sargent', series: '80 Series 8800 rim', category: 'Exit devices', description: 'Rim exit device, ET lever trim',
    format: '{fire}{function} ET{lever} {finish}',
    options: [
      { key: 'fire', label: 'Fire rated', values: [{ code: '', label: 'No' }, { code: '12-', label: 'Fire exit hardware (12-)' }], optional: true },
      { key: 'function', label: 'Function', values: [['8804', 'Night latch'], ['8810', 'Exit only'], ['8813', 'Key retracts / locks trim'], ['8815', 'Passage'], ['8816', 'Key outside unlocks']].map(([code, label]) => ({ code, label })) },
      { key: 'lever', label: 'Lever', values: LEVERS }, { key: 'finish', label: 'Finish', values: F(['10B', '26D', '32D', 'BSP']) },
    ],
    source: 'Sargent PE80 / 80 Series catalog (P700 trim p.74, exit L lever p.78) — seed list, confirm', verified: false,
    model: () => 'Exit device not built to spec yet: needs the 80 Series parts manual (exit device creator).',
  },
  {
    id: 'Sargent_351', manufacturer: 'Sargent', series: '351', category: 'Closers', description: 'Surface closer',
    format: '351 {arm} {finish}',
    options: [
      { key: 'arm', label: 'Arm', values: [['O', 'Regular arm'], ['P9', 'Parallel arm'], ['P10', 'Parallel arm, heavy'], ['CPS', 'Parallel arm, cush stop'], ['CPSH', 'Parallel arm, cush stop + hold open'], ['UO', 'Top jamb']].map(([code, label]) => ({ code, label })) },
      { key: 'finish', label: 'Finish', values: F(['EN', 'BRZ', 'BLK', 'WHT']) },
    ],
    source: 'Sargent 351 data sheet A7379 — seed list, confirm', verified: false,
    model: (o) => (o.arm === 'CPS' || o.arm === 'CPSH')
      ? { family: 'closer_351', hold_open: 105, finish: o.finish === 'EN' ? 'EN' : 'BLK', name: `Sargent_351-${o.arm}_Closer_NA_v01`, part_number: '' }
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
];

/** Every part number for every series (seed tables) — computed, not stored. */
export function enumerate(series: Series): CatalogItem[] {
  const out: CatalogItem[] = [];
  const rec = (i: number, acc: Record<string, string>) => {
    if (i === series.options.length) {
      const pn = series.format.replace(/\{(\w+)\}/g, (_, k) => acc[k] ?? '').replace(/\s+/g, ' ').trim();
      const desc = series.options.map((o) => o.values.find((v) => v.code === acc[o.key])?.label).filter(Boolean).join(', ');
      out.push({ pn, manufacturer: series.manufacturer, series: series.series, category: series.category, description: `${series.description}${desc ? ' — ' + desc : ''}`, options: { ...acc }, seriesId: series.id, source: series.source, verified: series.verified });
      return;
    }
    for (const v of series.options[i].values) rec(i + 1, { ...acc, [series.options[i].key]: v.code });
  };
  rec(0, {});
  return out;
}

export function modelFor(item: CatalogItem): ModelJob | string {
  const s = SERIES.find((x) => x.id === item.seriesId);
  if (!s?.model) return 'No 3D builder for this series yet.';
  const j = s.model(item.options);
  if (typeof j !== 'string') j.part_number = item.pn;
  return j;
}
