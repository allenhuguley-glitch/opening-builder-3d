// Copies the approved models (keep-list.json) from ../models into public/models and writes public/catalog.json:
// one entry per model with its category and every part with its dimensions (from the model's .json file).
// A model whose .glb no longer matches the approved file is left out and named, so nothing unapproved is shown.
// With --preview (npm run preview) it is shown anyway, marked "(changed)", so a model edit can be seen at once.
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(dirname(fileURLToPath(import.meta.url)));
const src = join(here, '..', 'models');
const out = join(here, 'public', 'models');
mkdirSync(out, { recursive: true });

const preview = process.argv.includes('--preview');
const MAKERS = { CorbinRusswin: 'Corbin Russwin' };
const keep = JSON.parse(readFileSync(join(here, 'keep-list.json'), 'utf8')).models;
const catalog = [];
const skipped = [];
for (const k of keep) {
  const glb = join(src, `${k.model}.glb`), man = join(src, `${k.model}.json`);
  if (!existsSync(glb) || !existsSync(man)) { skipped.push(`${k.model}: file missing`); continue; }
  const hash = createHash('sha256').update(readFileSync(glb)).digest('hex');
  const changed = hash !== k.glb_sha256;
  if (changed && !preview) { skipped.push(`${k.model}: file changed since it was approved`); continue; }
  if (changed) skipped.push(`${k.model}: shown, but changed since it was approved`);
  copyFileSync(glb, join(out, `${k.model}.glb`));
  copyFileSync(man, join(out, `${k.model}.json`));
  const m = JSON.parse(readFileSync(man, 'utf8'));
  const [maker, series, , hand] = k.model.split('_');
  const parts = Object.entries(m.geometry ?? {}).map(([name, g]) => ({
    name, component: g.component ?? '', item: g.item ?? '', dims_in: g.dims_in ?? null,
  }));
  catalog.push({
    file: `models/${k.model}.glb`, manifest: `models/${k.model}.json`, model: k.model, category: k.category,
    title: `${MAKERS[maker] ?? maker} ${series}${hand && hand !== 'NA' ? ` ${hand}` : ''}${changed ? ' (changed)' : ''}`,
    part_number: m.part_number ?? '', parts,
  });
}
writeFileSync(join(here, 'public', 'catalog.json'), JSON.stringify(catalog));
console.log(`${catalog.length} of ${keep.length} approved models ready`);
for (const s of skipped) console.log(s.includes(': shown') ? `  ${s}` : `  not shown: ${s}`);
