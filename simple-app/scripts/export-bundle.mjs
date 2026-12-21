// Makes one folder (and a .zip if `zip` exists) you can copy to any PC:
//   models/*.glb + *.json   the approved models (keep-list.json), unchanged
//   parts.csv, catalog.json the Parts tab data (every part with its dimensions in inches)
//   app/                    the viewer as a plain web page (run serve.bat / serve.sh, or any static server)
//   PC-SETUP.md             short setup notes
// Usage: npm run export   -> simple-app/export/opening-builder-export/
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync, readdirSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(dirname(fileURLToPath(import.meta.url)));
const run = (cmd, args) => execFileSync(cmd, args, { cwd: here, stdio: 'inherit', shell: process.platform === 'win32' });
run('node', ['scripts/prepare-models.mjs']);
run('npx', ['vite', 'build', '--base', './', '--outDir', 'dist-web']);

const root = join(here, 'export', 'opening-builder-export');
rmSync(join(here, 'export'), { recursive: true, force: true });
mkdirSync(join(root, 'models'), { recursive: true });
cpSync(join(here, 'public', 'models'), join(root, 'models'), { recursive: true });
cpSync(join(here, 'dist-web'), join(root, 'app'), { recursive: true });
cpSync(join(here, 'keep-list.json'), join(root, 'keep-list.json'));
cpSync(join(here, 'public', 'catalog.json'), join(root, 'catalog.json'));
rmSync(join(here, 'dist-web'), { recursive: true, force: true });

const catalog = JSON.parse(readFileSync(join(here, 'public', 'catalog.json'), 'utf8'));
const q = (s) => `"${String(s ?? '').replace(/"/g, '""')}"`;
const rows = ['category,model,title,part_number,part,component,item,x_in,y_in,z_in'];
for (const e of catalog) for (const p of e.parts) {
  const d = p.dims_in ?? ['', '', ''];
  rows.push([q(e.category), q(e.model), q(e.title), q(e.part_number), q(p.name), q(p.component), q(p.item), ...d].join(','));
}
writeFileSync(join(root, 'parts.csv'), rows.join('\n') + '\n');

writeFileSync(join(root, 'serve.bat'), '@echo off\r\ncd /d "%~dp0app"\r\necho Open http://localhost:8080 in your browser. Close this window to stop.\r\npython -m http.server 8080 || py -m http.server 8080\r\n');
writeFileSync(join(root, 'serve.sh'), '#!/bin/sh\ncd "$(dirname "$0")/app"\necho "Open http://localhost:8080 in your browser. Ctrl+C to stop."\npython3 -m http.server 8080\n', { mode: 0o755 });
cpSync(join(here, 'scripts', 'PC-SETUP.md'), join(root, 'PC-SETUP.md'));

console.log(`export ready: ${root} (${catalog.length} models, ${rows.length - 1} part rows, ${readdirSync(join(root, 'models')).length} files)`);
try { execFileSync('zip', ['-qr', 'opening-builder-export.zip', 'opening-builder-export'], { cwd: join(here, 'export') }); console.log('zip written'); } catch { console.log('zip tool not found; zip the folder yourself'); }
