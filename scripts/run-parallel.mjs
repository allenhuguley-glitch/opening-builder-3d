// Runs the given commands side by side (npm test's two slow model checks each load all models), prints each one's
// output whole when it ends, in the order given, and fails when any of them fails. Speed only: the same commands run.
import { spawn } from 'node:child_process';
const runs = process.argv.slice(2).map((cmd) => new Promise((done) => {
  const p = spawn(cmd, { shell: true, env: { ...process.env, FORCE_COLOR: process.env.FORCE_COLOR ?? '0' } });
  let out = ''; p.stdout.on('data', (d) => { out += d; }); p.stderr.on('data', (d) => { out += d; });
  p.on('close', (code) => done({ cmd, code, out }));
}));
let bad = 0;
for (const r of await Promise.all(runs)) {
  process.stdout.write(`\n> ${r.cmd}\n${r.out}`);
  if (r.code !== 0) { bad++; console.log(`FAILED (exit ${r.code}): ${r.cmd}`); }
}
process.exit(bad ? 1 : 0);
