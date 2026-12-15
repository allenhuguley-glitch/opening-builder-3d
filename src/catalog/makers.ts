import { blenderFinish, lockset, type Series, type Option } from './series';
import type { ModelJob } from '../models/library';

/**
 * How-to-order tables for the other manufacturers in scope (12/13).
 * Every table is seed data (verified: false). `source` names the catalog it came from:
 *  - "read from <catalog>" = codes read from that manufacturer document on 12/13;
 *  - "ASSUMPTION" = from general knowledge of the catalog, to be confirmed against it.
 * No 3D builder yet for these series (model is a reason string), so "Generate 3D model" finds and saves documents.
 */
type P = [string, string?];
const opt = (key: string, label: string, vals: P[], optional = false): Option =>
  ({ key, label, values: vals.map(([code, l]) => ({ code, label: l })), optional });
const fin = (codes: string[]) => opt('finish', 'Finish', codes.map((c) => [c] as P));
const noModel = (what: string) => () => `${what} has no family yet: Generate 3D model finds its documents and Claude builds the family once, for your approval; after that it builds offline.`;

function S(mfr: string, series: string, category: string, description: string, format: string, options: Option[], source: string): Series {
  return { id: `${mfr}_${series}`.replace(/\W+/g, '_'), manufacturer: mfr, series, category, description, format, options, source, verified: false,
    model: noModel(`${mfr} ${series}`) };
}

// ---------------------------------------------------------------- Corbin Russwin
const CR_FIN = ['605', '606', '611', '612', '613', '618', '619', '625', '626', '629', '630'];
// Read from the Corbin Russwin ML2000 catalog 45300 06/26 (corbinrusswin.com AADSS1006326) 12/13: functions p.4-9,
// trim designs p.22-58, How to Order p.77-79, finishes p.80.
const ML2000_FN: P[] = [
  ['ML2002', 'Classroom Intruder'], ['ML2003', 'Classroom'], ['ML2004', 'Classroom'], ['ML2010', 'Passage or Closet (F01)'], ['ML2011', 'Deadlock (F18)'], ['ML2012', 'Deadlock (F16)'],
  ['ML2013', 'Deadlock (F17)'], ['ML2017', 'Classroom Deadlock (F29)'], ['ML2020', 'Privacy Bedroom or Bathroom (F02)'], ['ML2022', 'Store Door (F14)'],
  ['ML2024', 'Entrance or Storeroom (F21)'], ['ML2029', 'Hotel or Motel (F15)'], ['ML2030', 'Privacy Bedroom or Bathroom (F19)'], ['ML2032', 'Institution or Utility (F30)'],
  ['ML2040', 'Passage with Indicator'], ['ML2042', 'Entrance or Public Restroom (F09)'], ['ML2048', 'Entrance or Apartment (F08/F10)'], ['ML2049', 'Storeroom Deadbolt'],
  ['ML2050', 'Half Dummy Trim'], ['ML2051', 'Entrance or Office (F04)'], ['ML2052', 'Classroom Intruder (F32)'], ['ML2053', 'Entrance or Office'], ['ML2054', 'Entrance or Office (F04)'],
  ['ML2055', 'Classroom (F05)'], ['ML2056', 'Classroom Holdback (F06)'], ['ML2057', 'Storeroom or Closet (F07)'], ['ML2058', 'Entrance or Office Holdback'],
  ['ML2059', 'Security Storeroom or Closet'], ['ML2060', 'Privacy (F22)'], ['ML2062', 'Intruder Deadbolt (F33)'], ['ML2065', 'Dormitory or Entrance (F13)'],
  ['ML2067', 'Apartment or Dormitory (F20)'], ['ML2068', 'Privacy or Apartment'], ['ML2069', 'Institutional Privacy (F26)'], ['ML2070', 'Full Dummy Trim'],
  ['ML2072', 'Classroom Intruder'], ['ML2073', 'Classroom Security'], ['ML2075', 'Security Entrance or Office'], ['ML2080', 'Half Active Dummy Trim'],
  ['ML2082', 'Dormitory or Exit (F11)'], ['ML2087', 'Security Vestibule'], ['ML2090', 'Full Active Dummy Trim'], ['ML2092', 'Security Institution or Utility'],
];
// Trim code = design letter + S (cast lever) / W (wrought lever) / Z (zinc knob) + rose or escutcheon letter, e.g. LWA, NSA.
// Lock only (case, armored front, strike, screws) is ordered with a trim key instead (p.78): "ML2055 LL 626".
const ML2000_KEYS: P[] = [['LL', 'Lock only, lever x lever'], ['KK', 'Lock only, knob x knob'], ['LK', 'Lock only, lever x knob'], ['KL', 'Lock only, knob x lever'],
  ['HL', 'Lock only, lever inside only'], ['HK', 'Lock only, knob inside only']];
const ML2000_LEVER: P[] = [['AS', 'Armstrong lever, cast'], ['CS', 'Citation lever, cast'], ['DS', 'Dirke lever, cast'], ['ES', 'Essex lever, cast'], ['LS', 'Lustra lever, cast'],
  ['LW', 'Lustra lever, wrought'], ['NS', 'Newport lever, cast'], ['PS', 'Princeton lever, cast'], ['RS', 'Regis lever, cast'], ['RW', 'Regis lever, wrought'],
  ['FS', 'Frascati lever (Vineyard)'], ['MS', 'Merlot lever (Vineyard)'], ['ZS', 'Zinfandel lever (Vineyard)'], ['GZ', 'Global knob'], ['YZ', 'Yankee knob'], ...ML2000_KEYS];
const ML2000_MUSEO: P[] = ['102', '103', '104', '105', '106', '107', '108', '109', '110', '111', '112', '114', '115', '116', '117', '119', '121', '122', '123', '124', '125', '128',
  '133', '134', '135', '136', '137', '138', '139', '140', '143', '147', '148', '149', '150', '151', '152'].map((c) => [c, `Museo ${c} lever`]);
const ML2000_ROSE: P[] = [['', ''], ['A', 'A rose (wrought)'], ['B', 'B rose (cast)'], ['F', 'F rose (cast)'], ['M', 'M escutcheon (wrought)'], ['N', 'N escutcheon (wrought)'],
  ['P', 'P escutcheon (wrought)'], ['R', 'R escutcheon (solid stainless / forged brass)']];
const ML2000_ROSE_MORE: P[] = [['H', 'H rose (wrought, knobs)'], ['G', 'G rose (cast, Vineyard)'], ['L', 'L escutcheon (cast)'], ['E2', 'E2 rose (Museo)'], ['E3', 'E3 rose (Museo)'],
  ['E4', 'E4 rose (Museo)'], ['T', 'T rose (Museo)'], ['U', 'U rose (Museo)'], ['V', 'V rose (Museo)'], ['W', 'W rose (Museo)'], ['X', 'X rose (Museo)'], ['Y', 'Y rose (Museo)']];
function ml2000Valid(o: Record<string, string>) {
  if (ML2000_KEYS.some(([k]) => k === o.lever)) return !o.trim;
  if (!o.trim) return false;
  if (/^\d/.test(o.lever)) return ['E2', 'E3', 'E4', 'T', 'U', 'V', 'W', 'X', 'Y', 'L', 'R'].includes(o.trim);
  if (['FS', 'MS', 'ZS'].includes(o.lever)) return ['G', 'L'].includes(o.trim);
  if (['GZ', 'YZ'].includes(o.lever)) return ['A', 'B', 'F', 'H', 'M', 'N', 'P', 'R'].includes(o.trim);
  return ['A', 'B', 'F', 'M', 'N', 'P', 'R'].includes(o.trim);
}
const ML2000: Series = S('Corbin Russwin', 'ML2000', 'Locks', 'Mortise lock', '{function} {lever}{trim} {finish}', [
  opt('function', 'Function', ML2000_FN), { ...opt('lever', 'Lever / knob (or lock-only trim key)', ML2000_LEVER), more: ML2000_MUSEO.map(([code, label]) => ({ code, label })) },
  { ...opt('trim', 'Rose / escutcheon', ML2000_ROSE), more: ML2000_ROSE_MORE.map(([code, label]) => ({ code, label })) },
  { ...fin(['626', '630', '613', '605']), more: ['606', '611', '612', '613E', '613L', '618', '619', '625', '626C', '629', '630C', '722', 'BSP', 'WSP'].map((code) => ({ code })) }],
  'Corbin Russwin ML2000 catalog 45300 (AADSS1006326), read 12/13: How to Order p.77-78 ("ML2055 LWA 626", lock only "ML2055 LL 626"), functions p.4-9, trim designs p.22-58, finishes p.80. Not decoded: Museo Piet levers (own order format, p.79), ML20900/ML20600 electrified, options.');
ML2000.valid = ml2000Valid;
ML2000.verified = true;

const CL3300_FN: P[] = [['CL3310', 'Passage or Closet (F75)'], ['CL3320', 'Privacy (F76A)'], ['CL3320H', 'Hospital Privacy'], ['CL3320TO', 'Time Out'], ['CL3329', 'Hotel or Motel (F93)'],
  ['CL3332', 'Institutional or Utility (F87)'], ['CL3340', 'Patio or Privacy (F77)'], ['CL3340NT', 'Exit Latch (F89)'], ['CL3350', 'Half Dummy Trim'], ['CL3351', 'Entrance or Office (F109)'],
  ['CL3352', 'Classroom Intruder (F110)'], ['CL3355', 'Classroom (F84)'], ['CL3357', 'Storeroom or Closet (F86)'], ['CL3359', 'Barrier Free Storeroom or Public Restroom'],
  ['CL3361', 'Entry or Office (F82A)'], ['CL3362', 'Communicating (F80)'], ['CL3370', 'Full Dummy Trim'], ['CL3372', 'Apartment, Exit or Public Toilet (F88)'],
  ['CL3375', 'Corridor / Dormitory (F90)'], ['CL3380', 'Passage Lever x Blank Plate (F111)'], ['CL3381', 'Keyed Lever x Blank Plate (F113)'], ['CL3390', 'Passage Lever x Turnpiece'],
  ['CL3391', 'Keyed Lever x Turnpiece'], ['CL3393', 'Service Station (F92)']];
const CL3300: Series = S('Corbin Russwin', 'CL3300', 'Locks', 'Cylindrical lock, extra heavy duty, Grade 1', '{function} {lever} {finish}', [
  opt('function', 'Function', CL3300_FN), opt('lever', 'Lever', [['AZD', 'Armstrong'], ['NZD', 'Newport'], ['PZD', 'Princeton'], ['FZD', 'Frascati']]),
  fin(['605', '606', '611', '612', '613', '613E', '618', '619', '625', '626', '722', 'BSP', 'WSP'])],
  'Read from the Corbin Russwin CL3300 catalog How to Order (12/13): functions, levers, finishes. Options (M04, B334, D214, strikes) not enumerated.');

const ED_SIZE: P[] = [['W036', '36" door'], ['W048', '48" door']];
const ED_DEV = (pre: string, list: P[], desc: string, src: string) => S('Corbin Russwin', pre, 'Exit devices', desc, '{device}{fire} {size} {finish}', [
  opt('device', 'Device', list), opt('fire', 'Fire rated', [['', 'No'], ['A', '3 hour fire exit hardware'], ['B', '1-1/2 hour fire exit hardware']], true),
  opt('size', 'Bar length', ED_SIZE), fin(['605', '606', '611', '612', '613', '626', '630', 'BSP', 'WSP'])], src);
const ED5000 = ED_DEV('ED5000', [['ED5200', 'Rim'], ['ED5200S', 'Rim, SecureBolt'], ['ED5600', 'Mortise'], ['ED5400', 'Surface vertical rod'], ['ED5470', 'Surface vertical rod (less bottom rod variant, ASSUMPTION)'],
  ['ED5800', 'Concealed vertical rod'], ['ED5860', 'Concealed vertical rod (variant, ASSUMPTION)']], 'Exit device, wide stile (device only; outside trim is its own part)',
  'Device numbers, A/B fire suffixes, W036/W048 and finishes read from the Corbin Russwin ED5000 catalog (12/13). Order: device x finish x hand. ASSUMPTION: what ED5470 and ED5860 differ by.');
const PED5000 = ED_DEV('PED5000', [['PED5200', 'Rim'], ['PED5600', 'Mortise'], ['PED5400', 'Surface vertical rod'], ['PED5800', 'Concealed vertical rod']],
  'Exit device, PED5000 (device only; outside trim is its own part)',
  'Rim, mortise, surface and concealed vertical rod types from Corbin Russwin PED5000 product notice. ASSUMPTION: model numbers follow the ED5000 numbering with a P prefix.');
const ED_TRIM: Series = S('Corbin Russwin', 'ED5000 trim', 'Exit devices', 'Exit device outside lever trim (its own part)', '{lever}{function} {finish}', [
  opt('lever', 'Lever', [['A9', 'Armstrong'], ['C9', 'Citation'], ['D9', 'Dirke'], ['E9', 'Essex'], ['L9', 'Lustra'], ['N9', 'Newport'], ['R9', 'Regis'], ['PR9', 'Princeton']]),
  opt('function', 'Function', [['910', 'Passage'], ['950', 'Dummy'], ['955ET', 'Classroom (key)'], ['957ET', 'Nightlatch (key)'], ['959ET', 'Storeroom (key)']]),
  fin(['605', '606', '611', '612', '613', '626', '630', 'BSP'])],
  'Trim prefixes and functions 910/950/955/957/959 with ET for the cylinder, read from the Corbin Russwin ED5000 catalog (12/13).');

const DC_ARM: P[] = [['', 'Standard arm'], ['A1', 'Hold open'], ['A2', 'Heavy duty parallel, hold open'], ['A3', 'Heavy duty parallel'], ['A4', 'Heavy duty backstop'],
  ['A5', 'Heavy duty backstop, hold open'], ['A10', 'Heavy duty regular']];
const DC_FIN = ['600', '689', '690', '691', '693', '696', 'BSP', 'WSP'];
const DC3000 = S('Corbin Russwin', 'DC3000', 'Closers', 'Surface closer', '{model}{arm} {finish}', [
  opt('model', 'Mounting', [['DC3200', 'Regular arm'], ['DC3210', 'Parallel arm'], ['DC3220', 'Top jamb']]),
  { ...opt('arm', 'Arm', DC_ARM.map(([c, l]) => [c ? '-' + c : '', l] as P)) }, fin(DC_FIN)],
  'Read from the Corbin Russwin DC3000 catalog How to Order (12/13). Options (M54, M71...) not enumerated.');
const DC6000 = S('Corbin Russwin', 'DC6000', 'Closers', 'Surface closer, heavy duty', '{model}{arm} {finish}', [
  opt('model', 'Mounting', [['DC6200', 'Regular arm'], ['DC6210', 'Parallel arm'], ['DC6220', 'Top jamb'], ['DC6230', 'Track, pull side'], ['DC6240', 'Track, push side']]),
  opt('arm', 'Arm', [...DC_ARM, ['A6', 'Deep reveal'], ['A8', 'Deep reveal, hold open'], ['A11', 'Spring stop'], ['A12', 'Spring stop heavy duty, hold open'], ['A13', 'Heavy duty parallel, extra clearance'],
    ['A14', 'Heavy duty friction hold open']].map(([c, l]) => [c ? '-' + c : '', l] as P)), fin(['600', '689', '690', '691', '693', '696', '605', '606', '611', '612', '625', '626'])],
  'Read from the Corbin Russwin DC6000 catalog How to Order (12/13). Not every arm fits every mounting (catalog notes); DC6400 sized models not listed yet.');

// ---------------------------------------------------------------- other makers (ASSUMPTION tables)
const BHMA = ['605', '606', '612', '613', '619', '625', '626', '630'];
const A = 'ASSUMPTION: from general knowledge of the catalog; confirm.';
const OTHERS: Series[] = [
  S('Accentra', '8800FL', 'Locks', 'Mortise lock (formerly Yale 8800FL)', '{function} {lever} {finish}', [
    opt('function', 'Function', [['8801FL', 'Passage'], ['8802FL', 'Privacy'], ['8805FL', 'Office / entry'], ['8807FL', 'Storeroom'], ['8808FL', 'Classroom'], ['8822FL', 'Classroom security'], ['8847FL', 'Entry / apartment']]),
    opt('lever', 'Lever', [['AU', 'Augusta'], ['PB', 'Pacific Beach'], ['MO', 'Monroe'], ['JN', 'Jefferson']]), fin(BHMA)], `Accentra 8800FL catalog. ${A}`),
  S('Accentra', '5400LN', 'Locks', 'Cylindrical lock, Grade 1 (formerly Yale 5400LN)', '{function} {lever} {finish}', [
    opt('function', 'Function', [['5401LN', 'Passage'], ['5402LN', 'Privacy'], ['5405LN', 'Entry / office'], ['5407LN', 'Storeroom'], ['5408LN', 'Classroom'], ['5422LN', 'Classroom security']]),
    opt('lever', 'Lever', [['AU', 'Augusta'], ['PB', 'Pacific Beach'], ['MO', 'Monroe']]), fin(BHMA)], `Accentra 5400LN catalog. ${A}`),
  S('Accentra', '7000', 'Exit devices', 'Exit device (formerly Yale 7000)', '{device} {finish}', [
    opt('device', 'Device', [['7100', 'Rim'], ['7150', 'Mortise'], ['7110', 'Surface vertical rod'], ['7170', 'Concealed vertical rod']]), fin(['605', '606', '612', '613', '626', '630'])], `Accentra 7000 exit device catalog. ${A}`),
  S('Accentra', '4400', 'Closers', 'Surface closer (formerly Yale 4400)', '{model} {finish}', [
    opt('model', 'Mounting', [['4400', 'Regular arm'], ['4410', 'Parallel arm'], ['4420', 'Top jamb']]), fin(['689', '690', '693'])], `Accentra 4400 closer catalog. ${A}`),

  S('dormakaba', '8900', 'Closers', 'Surface closer, heavy duty', '{model} {arm} {finish}', [
    opt('model', 'Model', [['8916', 'Multi-size 1-6']]), opt('arm', 'Arm', [['AF89', 'Regular arm'], ['AF89P', 'Parallel arm'], ['AF89PH', 'Parallel arm, hold open'], ['AF89TJ', 'Top jamb']]),
    fin(['689', '690', '693'])], `dormakaba 8900 catalog. ${A}`),
  S('dormakaba', '8600', 'Closers', 'Surface closer', '{model} {arm} {finish}', [
    opt('model', 'Model', [['8616', 'Multi-size 1-6']]), opt('arm', 'Arm', [['AF86', 'Regular arm'], ['AF86P', 'Parallel arm'], ['AF86PH', 'Parallel arm, hold open']]),
    fin(['689', '690', '693'])], `dormakaba 8600 catalog. ${A}`),
  S('dormakaba', '9300', 'Exit devices', 'Exit device (9000 family)', '{device} {finish}', [
    opt('device', 'Device', [['9300', 'Rim'], ['9400', 'Surface vertical rod'], ['9500', 'Concealed vertical rod'], ['9600', 'Mortise']]), fin(['613', '626', '630'])], `dormakaba 9000 exit device catalog. ${A}`),

  S('Best', '45H', 'Locks', 'Mortise lock', '45H7{function}{lever}{trim} {finish}', [
    opt('function', 'Function', [['N', 'Passage'], ['L', 'Privacy'], ['AB', 'Office / entry'], ['D', 'Storeroom'], ['R', 'Classroom'], ['TD', 'Dormitory'], ['W', 'Classroom security']]),
    opt('lever', 'Lever', [['14', '14 lever'], ['15', '15 lever'], ['16', '16 lever'], ['17', '17 lever']]), opt('trim', 'Rose / escutcheon', [['H', 'H rose'], ['J', 'J rose'], ['M', 'M escutcheon']]),
    fin(BHMA)], `Best 45H catalog (7-pin core). ${A}`),
  S('Best', '9K', 'Locks', 'Cylindrical lock, Grade 1', '9K37{function}{lever}{rose} {finish}', [
    opt('function', 'Function', [['N', 'Passage'], ['L', 'Privacy'], ['AB', 'Entry / office'], ['D', 'Storeroom'], ['R', 'Classroom'], ['W', 'Classroom security']]),
    opt('lever', 'Lever', [['14', '14 lever'], ['15', '15 lever'], ['16', '16 lever'], ['17', '17 lever']]), opt('rose', 'Rose', [['D', 'D rose'], ['R', 'R rose']]), fin(BHMA)],
    `Best 9K catalog (9K3 = 2-3/4" backset, 7-pin core). ${A}`),

  S('Precision', 'Apex 2000', 'Exit devices', 'Exit device', '{device} {finish}', [
    opt('device', 'Device', [['2103', 'Rim, exit only'], ['2203', 'Surface vertical rod, exit only'], ['2303', 'Mortise, exit only'], ['2803', 'Rim, narrow stile, exit only']]),
    fin(['613', '626', '628', '630'])], `Precision Apex 2000 catalog. ${A}`),

  S('Hager', '3400', 'Locks', 'Cylindrical lock, Grade 1', '{function} {lever} {finish}', [
    opt('function', 'Function', [['3410', 'Passage'], ['3440', 'Privacy'], ['3453', 'Entry / office'], ['3470', 'Storeroom'], ['3471', 'Classroom']]),
    opt('lever', 'Lever', [['WTN', 'Withnell'], ['ARC', 'Archer'], ['LEV', 'Levan']]), fin(BHMA)], `Hager 3400 catalog. ${A}`),
  S('Hager', '3800', 'Locks', 'Mortise lock', '{function} {lever} {finish}', [
    opt('function', 'Function', [['3810', 'Passage'], ['3820', 'Privacy'], ['3853', 'Office'], ['3870', 'Storeroom'], ['3871', 'Classroom']]),
    opt('lever', 'Lever', [['WTN', 'Withnell'], ['ARC', 'Archer']]), fin(BHMA)], `Hager 3800 catalog. ${A}`),
  S('Hager', '4500', 'Exit devices', 'Exit device', '{device} {finish}', [
    opt('device', 'Device', [['4501', 'Rim'], ['4500', 'Surface vertical rod'], ['4502', 'Concealed vertical rod'], ['4503', 'Mortise']]), fin(['613', '626', '630'])], `Hager 4500 catalog. ${A}`),
  S('Hager', '5100', 'Closers', 'Surface closer', '{model} {finish}', [
    opt('model', 'Mounting', [['5100', 'Regular arm'], ['5100P', 'Parallel arm'], ['5100TJ', 'Top jamb']]), fin(['ALM', 'DKB', 'BLK'])], `Hager 5100 catalog. ${A}`),

  S('National Guard', 'Thresholds', 'Thresholds', 'Aluminum threshold', '{model} x {length}', [
    opt('model', 'Model', [['896', 'Saddle 5" x 1/2"'], ['425', 'Saddle 4" x 1/2"'], ['513', 'Saddle 5" x 1/4"'], ['8655', 'Thermal break']]), opt('length', 'Length', [['36'], ['42'], ['48'], ['72']])],
    `National Guard catalog. ${A}`),
  S('National Guard', 'Sweeps', 'Weatherstrip', 'Door sweep / bottom', '{model} x {length}', [
    opt('model', 'Model', [['200NA', 'Sweep, neoprene'], ['198NA', 'Door bottom'], ['C627A', 'Sweep, brush']]), opt('length', 'Length', [['36'], ['42'], ['48']])], `National Guard catalog. ${A}`),

  S('Rockwood', 'Pulls', 'Pulls and push plates', 'Door pull', '{model} {finish}', [
    opt('model', 'Model', [['111', '1" dia, 10" CTC'], ['107', '1" dia, 8" CTC'], ['BF111', 'Back to back 111'], ['RM201', 'Offset pull']]), fin(['US26D', 'US32D', 'US10B'])], `Rockwood catalog. ${A}`),
  S('Rockwood', 'Push plates', 'Pulls and push plates', 'Push plate', '{model} {size} {finish}', [
    opt('model', 'Model', [['70C', '.050" square corners']]), opt('size', 'Size', [['4 x 16'], ['6 x 16'], ['8 x 16']]), fin(['US32D', 'US26D', 'US10B'])], `Rockwood catalog. ${A}`),
  S('Rockwood', 'Stops', 'Stops and holders', 'Door stop', '{model} {finish}', [
    opt('model', 'Model', [['409', 'Wall stop, concave'], ['403', 'Wall stop, convex'], ['440', 'Floor stop'], ['441', 'Floor stop, high'], ['471', 'Floor stop dome']]), fin(['US26D', 'US32D', 'US10B'])],
    `Rockwood catalog. ${A}`),
  S('Rockwood', 'Flush bolts', 'Flush bolts', 'Flush bolt', '{model} {finish}', [
    opt('model', 'Model', [['555', 'Manual, metal door'], ['557', 'Manual, wood door'], ['1842', 'Automatic, metal door'], ['2842', 'Self-latching, metal door']]), fin(['US26D', 'US32D', 'US10B'])],
    `Rockwood catalog. ${A}`),

  S('Pemko', 'Thresholds', 'Thresholds', 'Aluminum threshold', '{model} x {length}', [
    opt('model', 'Model', [['270A', 'Saddle 5" x 1/2"'], ['271A', 'Saddle 4" x 1/2"'], ['2005AT', 'Thermal']]), opt('length', 'Length', [['36'], ['42'], ['48'], ['72']])], `Pemko catalog. ${A}`),
  S('Pemko', 'Sweeps and gasketing', 'Weatherstrip', 'Sweep / gasketing', '{model} x {length}', [
    opt('model', 'Model', [['315CN', 'Sweep, neoprene'], ['18062CNB', 'Sweep, brush'], ['S88D', 'Gasketing, adhesive'], ['303AS', 'Gasketing, silicone']]), opt('length', 'Length', [['36'], ['84']])],
    `Pemko catalog. ${A}`),
  S('Pemko', 'Continuous hinges', 'Hinges', 'Geared continuous hinge', '{model} {length}', [
    opt('model', 'Model', [['CFM_HD1', 'Full mortise'], ['FS_HD1', 'Full surface'], ['HS_HD1', 'Half surface']]), opt('length', 'Length', [['83'], ['85'], ['95']])], `Pemko continuous hinge catalog. ${A}`),

  S('Markar', 'Continuous hinges', 'Hinges', 'Continuous hinge (pin and barrel / geared)', '{model} {length} {finish}', [
    opt('model', 'Model', [['FM300', 'Full mortise'], ['FS300', 'Full surface'], ['HG305', 'Half surface'], ['FM1000', 'Full mortise, heavy duty']]), opt('length', 'Length', [['83'], ['85'], ['95']]),
    fin(['US28', 'US32D'])], `Markar catalog. ${A}`),

  S('McKinney', 'MCK-12HD', 'Hinges', 'Geared continuous hinge, heavy duty', 'MCK-12HD {length} {finish}', [
    opt('length', 'Length', [['83'], ['85'], ['95']]), fin(['CL', 'DB'])], `McKinney continuous hinge catalog. ${A}`),

  S('LCN', '4040XP', 'Closers', 'Surface closer, heavy duty', '4040XP {arm} {finish}', [
    opt('arm', 'Arm', [['REG', 'Regular arm'], ['RW/PA', 'Parallel arm'], ['HCUSH', 'Hold open cush'], ['SCUSH', 'Spring cush'], ['EDA', 'Extra duty parallel'], ['HEDA', 'Extra duty parallel, hold open'], ['CUSH', 'Cush'], ['TJ', 'Top jamb']]),
    fin(['AL', 'DKBRZ', 'BLACK'])], `LCN 4040XP catalog. ${A}`),
  S('LCN', '4010/4110', 'Closers', 'Surface closer, concealed in frame or surface', '{model} {finish}', [
    opt('model', 'Model', [['4011', 'Pull side'], ['4111', 'Push side'], ['4111-CUSH', 'Push side, cush']]), fin(['AL', 'DKBRZ', 'BLACK'])], `LCN 4010/4110 catalog. ${A}`),
  S('LCN', '1450', 'Closers', 'Surface closer', '{model} {finish}', [
    opt('model', 'Model', [['1450', 'Regular arm'], ['1460', 'Regular, extra duty'], ['1461', 'Parallel arm'], ['1461-CUSH', 'Parallel arm, cush']]), fin(['AL', 'DKBRZ', 'BLACK'])], `LCN 1450 catalog. ${A}`),

  S('Norton', '7500', 'Closers', 'Surface closer, heavy duty', '{model} {finish}', [
    opt('model', 'Model', [['7500', 'Regular / parallel / top jamb'], ['7500BF', 'Barrier free'], ['7500DA', 'Delayed action']]), fin(['689', '690', '693'])], `Norton 7500 catalog. ${A}`),
  S('Norton', '8500', 'Closers', 'Surface closer', '{model} {finish}', [
    opt('model', 'Model', [['8501', 'Regular / parallel / top jamb'], ['8501BF', 'Barrier free']]), fin(['689', '690', '693'])], `Norton 8500 catalog. ${A}`),
  S('Norton', '1600', 'Closers', 'Surface closer', '{model} {finish}', [
    opt('model', 'Model', [['1601', 'Regular / parallel / top jamb'], ['1601BF', 'Barrier free']]), fin(['689', '690', '693'])], `Norton 1600 catalog. ${A}`),

  S('Sargent', '281', 'Closers', 'Surface closer, heavy duty', '281 {arm} {finish}', [
    opt('arm', 'Arm', [['O', 'Regular arm'], ['P10', 'Parallel arm'], ['PS', 'Parallel, spring cush'], ['CPS', 'Parallel, cush stop'], ['CPSH', 'Parallel, cush stop + hold open'], ['UO', 'Top jamb']]),
    fin(['EN', 'BRZ', 'BLK', 'WHT'])], 'Arm codes and finishes: Sargent 281 catalog 90119. Parts: Sargent parts manual 90902 (281/351/1431, AADSS1061306) p.3 body, p.9-12 P10/CPS/CPSH/PS arms. Placement: 281 templates A7389 (CPS/CPSH), P10/PH10 and PS/PSH. Model: closer_281 Blender script, checked against the parts manual 12/14.'),
  S('Sargent', '1431', 'Closers', 'Surface closer', '1431 {arm} {finish}', [
    opt('arm', 'Arm', [['O', 'Regular arm'], ['P9', 'Parallel arm'], ['CPS', 'Parallel, cush stop'], ['UO', 'Top jamb']]), fin(['EN', 'BRZ', 'BLK'])], `Sargent 1431 catalog. ${A}`),
];

// ---------------------------------------------------------------- makers the Opening Builder schedules use (person, 12/13). All ASSUMPTION tables.
const OB_MAKERS: Series[] = [
  S('Von Duprin', '98/99', 'Exit devices', 'Exit device, wide stile', '{fire}{device}{fn} {size} {finish}', [
    opt('fire', 'Fire rated', [['', 'No'], ['F-', 'Fire exit hardware']], true),
    opt('device', 'Device', [['99', 'Rim'], ['9927', 'Surface vertical rod'], ['9947', 'Concealed vertical rod'], ['9975', 'Mortise'], ['98', 'Rim, less trim prep'], ['9827', 'SVR, less trim prep']]),
    opt('fn', 'Function', [['EO', 'Exit only'], ['NL', 'Night latch'], ['L', 'Lever trim'], ['DT', 'Dummy trim'], ['TP', 'Thumbpiece trim']]), opt('size', 'Size', [['3', '36" door'], ['4', '48" door']]),
    fin(['US26D', 'US32D', 'US10B', '626', '630', '613'])], `Von Duprin 98/99 catalog. ${A}`),
  S('Von Duprin', '33/35', 'Exit devices', 'Exit device, narrow stile', '{device}{fn} {size} {finish}', [
    opt('device', 'Device', [['35A', 'Rim'], ['3527A', 'Surface vertical rod'], ['3547A', 'Concealed vertical rod'], ['3575', 'Mortise'], ['33A', 'Rim, narrow']]),
    opt('fn', 'Function', [['EO', 'Exit only'], ['NL', 'Night latch'], ['L', 'Lever trim']]), opt('size', 'Size', [['3', '36" door'], ['4', '48" door']]), fin(['US26D', 'US32D', 'US10B'])],
    `Von Duprin 33A/35A catalog. ${A}`),
  S('Schlage', 'L9000', 'Locks', 'Mortise lock', 'L9{fn} {lever}{rose} {finish}', [
    opt('fn', 'Function', [['010', 'Passage'], ['040', 'Privacy'], ['050', 'Office'], ['060', 'Apartment'], ['070', 'Classroom'], ['071', 'Classroom security'], ['080', 'Storeroom'], ['082', 'Institution'], ['453', 'Entrance, deadbolt'], ['456', 'Dormitory']]),
    opt('lever', 'Lever', [['03', '03 lever'], ['06', '06 lever'], ['07', '07 lever'], ['17', '17 lever'], ['93', '93 lever']]), opt('rose', 'Rose / escutcheon', [['A', 'A rose'], ['B', 'B rose'], ['L', 'L escutcheon'], ['N', 'N escutcheon']]),
    fin(['605', '606', '612', '613', '619', '625', '626', '630'])], `Schlage L9000 catalog. ${A}`),
  S('Schlage', 'ND', 'Locks', 'Cylindrical lock, Grade 1', 'ND{fn} {lever} {finish}', [
    opt('fn', 'Function', [['10S', 'Passage'], ['40S', 'Privacy'], ['50PD', 'Entrance / office'], ['70PD', 'Classroom'], ['75PD', 'Classroom security'], ['80PD', 'Storeroom'], ['82PD', 'Institution'], ['94PD', 'Hospital privacy']]),
    opt('lever', 'Lever', [['RHO', 'Rhodes'], ['SPA', 'Sparta'], ['TLR', 'Tubular'], ['ATH', 'Athens']]), fin(['605', '606', '612', '613', '619', '625', '626'])], `Schlage ND catalog. ${A}`),
  S('Schlage', 'ALX', 'Locks', 'Cylindrical lock, Grade 1 (ALX)', 'ALX{fn} {lever} {finish}', [
    opt('fn', 'Function', [['10', 'Passage'], ['40', 'Privacy'], ['50', 'Entrance'], ['70', 'Classroom'], ['80', 'Storeroom']]), opt('lever', 'Lever', [['SAT', 'Saturn'], ['LON', 'Longitude']]),
    fin(['605', '613', '619', '625', '626'])], `Schlage ALX catalog. ${A}`),
  S('Ives', 'Hinges', 'Hinges', 'Butt hinge, 5 knuckle', '{model} {size} {finish}', [
    opt('model', 'Model', [['5BB1', 'Ball bearing, standard weight'], ['5BB1HW', 'Ball bearing, heavy weight'], ['5PB1', 'Plain bearing'], ['3CB1', 'Concealed bearing']]),
    opt('size', 'Size', [['4.5 x 4.5'], ['4.5 x 4'], ['5 x 4.5']]), fin(['652', '630', '626', '613'])], `Ives hinge catalog. ${A}`),
  S('Ives', 'Stops and holders', 'Stops and holders', 'Door stop', '{model} {finish}', [
    opt('model', 'Model', [['WS406CCV', 'Wall stop, concave'], ['WS407CVX', 'Wall stop, convex'], ['FS436', 'Floor stop'], ['FS18L', 'Floor stop, high']]), fin(['US26D', 'US32D', 'US10B'])], `Ives catalog. ${A}`),
  S('Ives', 'Flush bolts', 'Flush bolts', 'Flush bolt', '{model} {finish}', [
    opt('model', 'Model', [['FB458', 'Manual, metal door'], ['FB358', 'Manual, wood door'], ['FB31P', 'Constant latching'], ['FB41P', 'Automatic']]), fin(['US26D', 'US32D', 'US10B'])], `Ives catalog. ${A}`),
  S('Ives', 'Pulls and plates', 'Pulls and push plates', 'Pull / push plate', '{model} {finish}', [
    opt('model', 'Model', [['8103-0', 'Pull 10" CTC'], ['8302-0', 'Push plate 4 x 16'], ['8400', 'Kick plate 10 x 34']]), fin(['US32D', 'US26D', 'US10B'])], `Ives catalog. ${A}`),
  S('Rixson', 'Pivots and floor closers', 'Closers', 'Floor closer / pivot', '{model} {finish}', [
    opt('model', 'Model', [['27', 'Floor closer, single acting'], ['28', 'Floor closer, double acting'], ['M19', 'Intermediate pivot'], ['117', 'Offset pivot set'], ['ML19', 'Lead-lined pivot']]),
    fin(['US26D', 'US32D', 'US10B'])], `Rixson catalog. ${A}`),
  S('Glynn-Johnson', '90', 'Stops and holders', 'Overhead stop / holder, heavy duty', '{model} {size} {finish}', [
    opt('model', 'Model', [['90S', 'Stop'], ['90H', 'Hold open'], ['90F', 'Friction hold'], ['100S', 'Stop, concealed']]), opt('size', 'Size', [['3', 'up to 36"'], ['4', 'up to 42"'], ['5', 'up to 48"']]),
    fin(['US26D', 'US32D', 'US10B'])], `Glynn-Johnson catalog. ${A}`),
  S('Zero', 'Thresholds', 'Thresholds', 'Aluminum threshold', '{model} x {length}', [
    opt('model', 'Model', [['655A', 'Saddle 5" x 1/2"'], ['545A', 'Saddle 4" x 1/2"'], ['8655', 'Thermal break']]), opt('length', 'Length', [['36'], ['42'], ['48'], ['72']])], `Zero International catalog. ${A}`),
  S('Zero', 'Seals and sweeps', 'Weatherstrip', 'Gasketing / sweep / door bottom', '{model} x {length}', [
    opt('model', 'Model', [['188S', 'Gasketing, silicone'], ['328', 'Gasketing, adhesive'], ['39A', 'Sweep, neoprene'], ['365A', 'Automatic door bottom']]), opt('length', 'Length', [['36'], ['84']])],
    `Zero International catalog. ${A}`),
  S('Trimco', 'Pulls and plates', 'Pulls and push plates', 'Pull / push plate / kick plate', '{model} {finish}', [
    opt('model', 'Model', [['1191-3', 'Pull 10" CTC'], ['1001-3', 'Push plate 4 x 16'], ['K0050', 'Kick plate 10 x 34'], ['1270CV', 'Wall stop, concave']]), fin(['US32D', 'US26D', 'US10B'])],
    `Trimco catalog. ${A}`),
  S('Yale', '8800FL', 'Locks', 'Mortise lock (now Accentra 8800FL)', '{function} {lever} {finish}', [
    opt('function', 'Function', [['8801FL', 'Passage'], ['8802FL', 'Privacy'], ['8805FL', 'Office'], ['8807FL', 'Storeroom'], ['8808FL', 'Classroom']]), opt('lever', 'Lever', [['AU', 'Augusta'], ['PB', 'Pacific Beach']]),
    fin(['605', '613', '626', '630'])], `Yale 8800FL catalog (same as Accentra). ${A}`),
  S('Yale', '7000', 'Exit devices', 'Exit device (now Accentra 7000)', '{device} {finish}', [
    opt('device', 'Device', [['7100', 'Rim'], ['7150', 'Mortise'], ['7110', 'Surface vertical rod']]), fin(['613', '626', '630'])], `Yale 7000 catalog. ${A}`),
  S('ABH', 'Continuous hinges', 'Hinges', 'Geared continuous hinge', '{model} {length}', [
    opt('model', 'Model', [['A110HD', 'Full mortise'], ['A240HD', 'Full surface'], ['A170HD', 'Half surface']]), opt('length', 'Length', [['83'], ['85'], ['95']])], `ABH catalog. ${A}`),
  S('ABH', 'Overhead stops', 'Stops and holders', 'Overhead stop / holder', '{model} {finish}', [
    opt('model', 'Model', [['9000', 'Surface stop'], ['9000H', 'Surface hold open'], ['1000', 'Concealed stop']]), fin(['US26D', 'US32D'])], `ABH catalog. ${A}`),
  S('Bommer', 'Hinges', 'Hinges', 'Butt / spring hinge', '{model} {size} {finish}', [
    opt('model', 'Model', [['BB5000', 'Ball bearing, standard weight'], ['BB5002', 'Ball bearing, heavy weight'], ['LB4310', 'Spring hinge']]), opt('size', 'Size', [['4.5 x 4.5'], ['4.5 x 4']]),
    fin(['US26D', 'US32D', 'US10B'])], `Bommer catalog. ${A}`),
  S('Select', 'Continuous hinges', 'Hinges', 'Geared continuous hinge', '{model} {length}', [
    opt('model', 'Model', [['SL11HD', 'Full mortise'], ['SL24HD', 'Full surface'], ['SL57HD', 'Half surface']]), opt('length', 'Length', [['83'], ['85'], ['95']])], `Select Hinges catalog. ${A}`),
  S('Burns', 'Plates and stops', 'Protection plates', 'Kick plate / stop', '{model} {finish}', [
    opt('model', 'Model', [['KP050', 'Kick plate .050 10 x 34'], ['MP050', 'Mop plate 4 x 34'], ['570', 'Wall stop']]), fin(['US32D', 'US26D', 'US10B'])], `Burns catalog. ${A}`),
  S('Door Controls', 'Closers', 'Closers', 'Surface closer', '{model} {finish}', [
    opt('model', 'Model', [['7200', 'Regular / parallel'], ['8200', 'Heavy duty']]), fin(['689', '690'])], `Door Controls International catalog. ${A}`),
  S('Securitron', 'Magnetic locks and strikes', 'Electrified hardware', 'Electromagnetic lock / electric strike', '{model}', [
    opt('model', 'Model', [['M62', 'Magnalock 1200 lb'], ['M32', 'Magnalock 600 lb'], ['M680', 'Double magnalock'], ['UNL', 'Electric strike'], ['EEB2', 'Exit button']])], `Securitron catalog. ${A}`),
];

// Sargent 281: the parallel arms are built by the closer_281 Blender script (parts manual 90902, templates A7389 / P10 / PS).
const S281 = OTHERS.find((x) => x.id === 'Sargent_281')!;
S281.verified = true;
S281.model = (o) => ['P10', 'PS', 'CPS', 'CPSH'].includes(o.arm)
  ? { family: 'closer_281', arm: o.arm, hold_open: o.arm === 'P10' ? 120 : 105, finish: o.finish, name: `Sargent_281-${o.arm}_Closer_NA_v01`, part_number: `281 ${o.arm} ${o.finish}` }
  : `281 ${o.arm} arm is not built yet; the closer_281 script builds the parallel arms (P10, PS, CPS, CPSH).`;

// ML2000: latchbolt-case functions are built by the lock_ml2000 Blender script (template T30600-11, parts manual ML2051 table).
const ML2000_BUILT = ['ML2002', 'ML2003', 'ML2010', 'ML2020', 'ML2032', 'ML2042', 'ML2051', 'ML2052', 'ML2053', 'ML2054', 'ML2055', 'ML2056', 'ML2057', 'ML2058', 'ML2059', 'ML2060', 'ML2072', 'ML2073', 'ML2080', 'ML2090'];
ML2000.model = (o) => ML2000_BUILT.includes(o.function)
  ? lockset(`CorbinRusswin_ML2000-${o.function}-${o.lever}${o.trim}_Lockset_RH_v01`, `${o.function} ${o.lever}${o.trim} ${o.finish}`,
      { family: 'lock_ml2000', function: o.function, hand: 'RH', finish: blenderFinish(o.finish), name: `CorbinRusswin_ML2000-${o.function}_LockBody_RH_v02`, part_number: `${o.function} (lock body)` },
      o.trim ? ml2000Trim(o) : undefined, `Corbin Russwin ${[...ML2000_LEVER, ...ML2000_MUSEO].find(([c]) => c === o.lever)?.[1] ?? o.lever} trim ${o.lever}${o.trim} is not modeled yet. Modeled: the Armstrong, Citation, Lustra, Newport and Regis cast levers (AS, CS, LS, NS, RS) with the A rose. Dirke, Essex and Princeton are being remodeled. The lock body is shown without trim.`)
  : `${o.function} is not built yet (deadbolt cases and indicator/dummy functions need their own parts manual pages). Built: the latchbolt-case functions (${ML2000_BUILT.join(', ')}). The lever trim is its own part.`;

/** ML2000 trim built from the person's Dropbox lever models (lever_cr_ml2000, matched within 0.0005" 12/14): cast levers
 *  with the A rose. Set trim files point the lever -X, which is the scripts' LH build. */
/** Dirke, Essex and Princeton removed 12/14 (person's decision): their shapes did not match Design Lab; to be remodeled. */
const ML2000_TRIM_DESIGNS: Record<string, string> = { AS: 'Armstrong', CS: 'Citation', LS: 'Lustra', NS: 'Newport', RS: 'Regis' };
/** v03 (12/14, person approved): blade outline re-traced from ASSA ABLOY Design Lab's front view (cr_levers_v03.py). */
const ML2000_V03 = new Set(['Armstrong', 'Citation', 'Newport']);
function ml2000Trim(o: Record<string, string>): ModelJob | null {
  const design = ML2000_TRIM_DESIGNS[o.lever];
  if (!design || o.trim !== 'A') return null;
  return { family: 'lever_cr_ml2000', design, hand: 'LH', finish: blenderFinish(o.finish), name: `CorbinRusswin_ML2000-${design}_Lever_LH_${ML2000_V03.has(design) ? 'v03' : 'v01'}`, part_number: `${o.lever}${o.trim} ${o.finish}` };
}
export const MORE_SERIES: Series[] = [ML2000, CL3300, ED5000, PED5000, ED_TRIM, DC3000, DC6000, ...OTHERS, ...OB_MAKERS];
