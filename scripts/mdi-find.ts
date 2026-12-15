// MDI first (hook 6, rule 12/15): look up what is already known before opening or searching for a document.
//   npm run mdi -- <maker> <terms...>      e.g.  npm run mdi -- Sargent 8200 parts
// 1. docs/DOCUMENT-NOTES.md rows that mention the terms (values already read: don't reopen the document for these)
// 2. Master Document Index records for the maker and terms (MDI path: $MDI, default the Dropbox copy on the Mac)
// Prints at most 15 records so it stays short. Use the web only when neither has the document, and say so.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { readIndexFile, rank, canonMaker, hasTerm } from '../src/research/docindex';

const ROOT = path.resolve(import.meta.dirname, '..');
const args = process.argv.slice(2).filter((a) => a !== '--');
if (!args.length) { console.log('usage: npm run mdi -- <maker> <terms...>   (e.g. npm run mdi -- Sargent 8200 parts)'); process.exit(1); }
const maker = canonMaker(args[0]);
const terms = args.slice(1);
const words = (terms.length ? terms : [args[0]]).map((w) => w.toLowerCase());

// 1. document notes
const notesFile = path.join(ROOT, 'docs', 'DOCUMENT-NOTES.md');
const notes = fs.existsSync(notesFile) ? fs.readFileSync(notesFile, 'utf8').split('\n').filter((l) => l.startsWith('|') && !/^\|\s*-/.test(l)) : [];
const hits = notes.slice(1).filter((l) => { const h = l.toLowerCase(); return words.some((w) => hasTerm(h, w)) && (hasTerm(h, args[0].toLowerCase()) || !terms.length || words.every((w) => hasTerm(h, w))); });
console.log(`DOCUMENT-NOTES (${hits.length}):` + (hits.length ? '\n' + hits.map((l) => '  ' + l).join('\n') : ' none recorded for these terms'));

// 2. MDI
const mdiPath = process.env.MDI || path.join(os.homedir(), 'Library/CloudStorage/Dropbox/Claude Master/Master Document Index.html');
if (!fs.existsSync(mdiPath)) { console.log(`MDI: not found at ${mdiPath} (set MDI=/path/to/Master Document Index.html)`); process.exit(0); }
const docs = readIndexFile(fs.readFileSync(mdiPath, 'utf8'), mdiPath);
const found = rank(docs, maker, terms.length ? terms : [args[0]], ['parts', 'install', 'template', 'catalog', 'cutsheet']).slice(0, 15);
console.log(`MDI (${found.length} of ${docs.length} records):`);
for (const d of found) console.log(`  ${d.kind.padEnd(8)} ${d.mfr} | ${d.title} | ${d.local ?? d.url}`);
if (!found.length) console.log('  nothing in the MDI: a web search is allowed now; record the source as "not in MDI".');
