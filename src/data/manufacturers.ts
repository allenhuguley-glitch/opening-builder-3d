/**
 * Manufacturer database. Editable in the app (user additions are saved locally and merged).
 * `literature` is the page where catalogs, templates and installation instructions are published.
 * URLs change; the desktop app's link checker flags any that stop answering.
 */
export interface Manufacturer {
  name: string;
  parent?: string;
  categories: string[];
  website: string;
  literature?: string;
  notes?: string;
}

export const MANUFACTURERS: Manufacturer[] = [
  { name: 'Sargent', parent: 'ASSA ABLOY', categories: ['Locks', 'Exit devices', 'Closers'], website: 'https://www.sargentlock.com', literature: 'https://www.sargentlock.com/en/support' },
  { name: 'Corbin Russwin', parent: 'ASSA ABLOY', categories: ['Locks', 'Exit devices', 'Closers'], website: 'https://www.corbinrusswin.com', literature: 'https://www.corbinrusswin.com/en/support' },
  { name: 'Accentra (formerly Yale Commercial)', parent: 'ASSA ABLOY', categories: ['Locks', 'Exit devices', 'Closers'], website: 'https://www.accentrahardware.com' },
  { name: 'McKinney', parent: 'ASSA ABLOY', categories: ['Hinges', 'Continuous hinges', 'Electrified hinges'], website: 'https://www.assaabloydss.com/en/local/dss/brands/mckinney' },
  { name: 'Rockwood', parent: 'ASSA ABLOY', categories: ['Pulls', 'Push plates', 'Protection plates', 'Stops', 'Flush bolts'], website: 'https://www.rockwoodmfg.com' },
  { name: 'Pemko', parent: 'ASSA ABLOY', categories: ['Thresholds', 'Weatherstrip', 'Door bottoms', 'Continuous hinges'], website: 'https://www.pemko.com' },
  { name: 'Markar', parent: 'ASSA ABLOY', categories: ['Continuous hinges'], website: 'https://www.pemko.com', notes: 'Markar products are published with Pemko.' },
  { name: 'Norton', parent: 'ASSA ABLOY', categories: ['Closers', 'Auto operators'], website: 'https://www.nortonrixson.com' },
  { name: 'Rixson', parent: 'ASSA ABLOY', categories: ['Pivots', 'Overhead stops', 'Floor closers'], website: 'https://www.nortonrixson.com' },
  { name: 'Ceco Door', parent: 'ASSA ABLOY', categories: ['Hollow metal doors', 'Hollow metal frames'], website: 'https://www.cecodoor.com' },
  { name: 'Curries', parent: 'ASSA ABLOY', categories: ['Hollow metal doors', 'Hollow metal frames'], website: 'https://www.curries.com' },
  { name: 'Graham / Maiman', parent: 'ASSA ABLOY', categories: ['Wood doors'], website: 'https://www.grahamdoors.com' },
  { name: 'dormakaba', categories: ['Locks', 'Exit devices', 'Closers', 'Auto operators'], website: 'https://www.dormakaba.com/us-en' },
  { name: 'Best', parent: 'dormakaba', categories: ['Locks', 'Cores', 'Exit devices', 'Closers', 'Hinges'], website: 'https://www.bestaccess.com' },
  { name: 'Precision', parent: 'dormakaba', categories: ['Exit devices'], website: 'https://www.dormakaba.com/us-en' },
  { name: 'Stanley (Best hinges)', parent: 'dormakaba', categories: ['Hinges'], website: 'https://www.bestaccess.com' },
  { name: 'Hager', categories: ['Hinges', 'Locks', 'Exit devices', 'Closers', 'Thresholds', 'Trim'], website: 'https://www.hagerco.com' },
  { name: 'National Guard Products', categories: ['Thresholds', 'Weatherstrip', 'Door bottoms', 'Continuous hinges'], website: 'https://www.ngpinc.com' },
  { name: 'LCN', parent: 'Allegion', categories: ['Closers', 'Auto operators'], website: 'https://us.allegion.com/en/brands/lcn.html' },
  { name: 'Schlage', parent: 'Allegion', categories: ['Locks'], website: 'https://us.allegion.com/en/brands/schlage.html' },
  { name: 'Von Duprin', parent: 'Allegion', categories: ['Exit devices'], website: 'https://us.allegion.com/en/brands/von-duprin.html' },
  { name: 'Ives', parent: 'Allegion', categories: ['Hinges', 'Pulls', 'Stops', 'Flush bolts', 'Protection plates'], website: 'https://us.allegion.com/en/brands/ives.html' },
  { name: 'Glynn-Johnson', parent: 'Allegion', categories: ['Overhead stops'], website: 'https://us.allegion.com/en/brands/glynn-johnson.html' },
  { name: 'Zero International', parent: 'Allegion', categories: ['Thresholds', 'Seals'], website: 'https://us.allegion.com/en/brands/zero.html' },
  { name: 'Steelcraft', parent: 'Allegion', categories: ['Hollow metal doors', 'Hollow metal frames'], website: 'https://us.allegion.com/en/brands/steelcraft.html' },
  { name: 'Falcon', parent: 'Allegion', categories: ['Locks', 'Exit devices', 'Closers'], website: 'https://us.allegion.com/en/brands/falcon.html' },
  { name: 'Republic Doors and Frames', categories: ['Hollow metal doors', 'Hollow metal frames'], website: 'https://www.republicdoor.com' },
  { name: 'Mesker', categories: ['Hollow metal doors', 'Hollow metal frames'], website: 'https://www.meskerdoor.com' },
  { name: 'Pioneer Industries', categories: ['Hollow metal doors', 'Hollow metal frames'], website: 'https://www.pioneerindustries.com' },
  { name: 'VT Industries', categories: ['Wood doors'], website: 'https://www.vtindustries.com' },
  { name: 'Marshfield-Algoma', categories: ['Wood doors'], website: 'https://www.marshfielddoors.com' },
  { name: 'Eggers Industries', categories: ['Wood doors'], website: 'https://www.eggersindustries.com' },
  { name: 'Trimco', categories: ['Pulls', 'Push plates', 'Stops', 'Flush bolts'], website: 'https://www.trimcohardware.com' },
  { name: 'ABH', categories: ['Overhead stops', 'Continuous hinges', 'Pulls'], website: 'https://www.abhmfg.com' },
];

export function loadManufacturers(): Manufacturer[] {
  try {
    const extra = JSON.parse(localStorage.getItem('obm.manufacturers.extra') ?? '[]') as Manufacturer[];
    return [...MANUFACTURERS, ...extra];
  } catch { return MANUFACTURERS; }
}
export function addManufacturer(m: Manufacturer) {
  const extra = JSON.parse(localStorage.getItem('obm.manufacturers.extra') ?? '[]') as Manufacturer[];
  extra.push(m); localStorage.setItem('obm.manufacturers.extra', JSON.stringify(extra));
}
