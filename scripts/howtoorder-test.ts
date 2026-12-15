/** Part numbers decoded with the makers' How To Order pages (Sargent 8200 catalog p.51, Corbin Russwin ML2000 p.77-78). */
export {};
const _store: Record<string, string> = {};
(globalThis as any).localStorage ??= { getItem: (k: string) => _store[k] ?? null, setItem: (k: string, v: string) => { _store[k] = v; }, removeItem: (k: string) => { delete _store[k]; } };
const { SERIES, enumerate, decode, modelFor } = await import('../src/catalog/series');
const { search } = await import('../src/catalog/store');

let pass = 0, fail = 0;
const ok = (c: boolean, m: string) => { if (c) pass++; else { fail++; console.log('FAIL ' + m); } };
const one = (pn: string, series: string) => decode(pn).filter((i) => i.seriesId === series);
const opts = (pn: string, series: string) => JSON.stringify(one(pn, series).map((i) => i.options));

ok(opts('8205 LNA 3', 'Sargent_8200') === JSON.stringify([{ function: '8205', trim: 'LN', lever: 'A', finish: '3' }]), '8205 LNA 3 = 05 office, LN rose, A lever, finish 3: ' + opts('8205 LNA 3', 'Sargent_8200'));
ok(one('8255 x LNB x 26D', 'Sargent_8200').length === 1, 'catalog cover "8255 x LNB x 26D" reads with x separators');
ok(one('8225 FEL 26D', 'Sargent_8200')[0]?.options.trim === 'FE', '8225 FEL = freewheeling trim + L lever (p.13)');
ok(one('8205 WTL 26D', 'Sargent_8200')[0]?.options.trim === 'WT', '8205 WTL = WT escutcheon + L lever (packaging table p.51)');
ok(one('8205 WTMD 26D', 'Sargent_8200').length === 0, 'WT escutcheon takes standard levers only (p.12)');
ok(one('8205 LE1MD 26D', 'Sargent_8200').length === 1, 'LE1 escutcheon with a Studio lever (p.12)');
const body = one('8205 26D', 'Sargent_8200')[0];
const bj = body && modelFor(body);
ok(!!bj && typeof bj !== 'string' && bj.family === 'lock_8200', '8205 26D (no rose/escutcheon code) = lock body only');
const lnl = one('8205 LNL 26D', 'Sargent_8200')[0];
const lj = lnl && modelFor(lnl) as any;
ok(lj?.family === 'set' && lj.components.filter((c: any) => c.job?.family === 'lever_trim').length === 2, '8205 LNL = lock body + LN/L trim both sides');
const lna = modelFor(one('8204 LNA 3', 'Sargent_8200')[0]) as any;
ok(lna?.family === 'set' && lna.components.filter((c: any) => c.job?.family === 'lever_trim' && c.job?.lever === 'A').length === 2, '8204 LNA = lock body + LN/A trim both sides (A lever modeled v0.49.0)');
ok(one('8205 LN 26D', 'Sargent_8200').length === 0, 'a rose without a lever is not an 8200 number');

ok(opts('ML2055 LWA 626', 'Corbin_Russwin_ML2000') === JSON.stringify([{ function: 'ML2055', lever: 'LW', trim: 'A', finish: '626' }]), 'ML2055 LWA 626 = Lustra wrought lever, A rose (p.77)');
const lo = one('ML2055 LL 626', 'Corbin_Russwin_ML2000')[0];
const loj = lo && modelFor(lo);
ok(!!loj && typeof loj !== 'string' && loj.family === 'lock_ml2000', 'ML2055 LL 626 = lock only (trim key LL, p.78)');
ok(one('ML2055 102U 626', 'Corbin_Russwin_ML2000').length === 1, 'Museo 102 lever with U rose (p.77 example)');
ok(one('ML2051 MSG 605', 'Corbin_Russwin_ML2000').length === 1 && one('ML2051 MSA 605', 'Corbin_Russwin_ML2000').length === 0, 'Vineyard Merlot takes G rose / L escutcheon only');
ok(one('ML2055 GZH 626', 'Corbin_Russwin_ML2000').length === 1, 'Global knob with H rose');
ok(one('ML2055 LW 626', 'Corbin_Russwin_ML2000').length === 0, 'a lever without a rose letter is not an ML2000 number');

const n = SERIES.flatMap(enumerate).length;
ok(n > 30000 && n < 80000, 'listed part numbers stay a usable size: ' + n);
ok(search('8205 LE1MD 26D').some((i) => i.pn === '8205 LE1MD 26D'), 'search finds a typed, unlisted order number');
const { seedItems } = await import('../src/catalog/store');
const { isComplete } = await import('../src/catalog/series');
const listed = seedItems();
ok(listed.length > 1000 && listed.every(isComplete), 'only part numbers that build a complete model are listed: ' + listed.length);
ok(listed.some((i) => /^8204 LNA /.test(i.pn)) && listed.some((i) => i.pn === '8205 LNL 26D') && listed.some((i) => i.pn === '8205 26D'), '8204 LNA (A lever modeled), 8205 LNL and the 8205 body are listed');
ok(!listed.some((i) => i.manufacturer === 'Securitron'), 'makers with nothing modeled are not listed');
console.log(`how-to-order: ${pass} pass, ${fail} fail`);
if (fail) process.exit(1);
