// Adds pack slots to an Opening Builder single-file HTML: a product in an asset pack (ob-hw-pack v1) that carries
// `slot` + `set` (written by Opening Builder Models, src/export/obpack.ts) is drawn in place of the tab's built-in mesh
// of that slot (hinge, plate, exit) for the items mapped to it. Packs without slots behave exactly as before.
// Usage: node scripts/patch-opening-builder-pack-slots.cjs <in.html> <out.html>
const fs = require('fs');
const [inp, out] = process.argv.slice(2);
let s = fs.readFileSync(inp, 'utf8');
const esc = (code) => JSON.stringify(code).slice(1, -1).replace(/<\/script/gi, '<\\\\/script');
const put = (anchor, code, where) => {
  const n = s.split(anchor).length - 1;
  if (n !== 1) throw new Error(`anchor found ${n} times: ${anchor.slice(0, 60)}`);
  s = s.replace(anchor, where === 'before' ? esc(code) + anchor : anchor + esc(code));
};
if (s.includes('withPack')) throw new Error('already patched');

// 1. in HWP: slot lookup and the swap of the built-in mesh while an item is drawn
put('const FIT_KIND={sweep:1,threshold:1,conthinge:1};', `
/* pack slots (Opening Builder Models export): a pack product with slot + set (same layout and anchor as the built-in MESH[slot]) stands in for the built-in mesh while its item is drawn; hingeHW / plate46 are set aside so the pack mesh is the one used */
let SLOT=null;
function packSlot(it){const row=it&&it.pk&&PACK?PACK._man[it.pk]:null, P=row&&PACK.products[row.id]; return P&&P.slot&&P.set?P:null;}
function withPack(it,fn){const P=packSlot(it); if(!P) return fn(); if(!MESH) MESH={}; const k=P.slot, keep={}, swap={[k]:P.set}; if(k==='hinge') swap.hingeHW=undefined; if(k==='plate') swap.plate46=undefined;
  Object.keys(swap).forEach(n=>{keep[n]=MESH[n]; MESH[n]=swap[n];}); const prev=SLOT; SLOT=k; try{return fn();} finally{SLOT=prev; Object.keys(keep).forEach(n=>{MESH[n]=keep[n];});}}
`, 'after');
put('packNote,packFit};', '', 'after');
s = s.replace('packNote,packFit};', 'packNote,packFit,withPack,packSlot};');
// 2. exit: a pack exit device is drawn whatever the catalog number
s = s.replace("if(MESH&&MESH.exit&&!s.svr&&/PE88(13|15)/i.test(s.model||''))", "if(MESH&&MESH.exit&&!s.svr&&(SLOT==='exit'||/PE88(13|15)/i.test(s.model||'')))");
// 3. the Hardware iso and Real World draw hinges, plates and exit devices through the pack slot
put('function isoExitGen(p,c,G,mat,svr,it){', `
/* asset pack slots: hinge, protection plate and exit device items mapped to a pack product draw its mesh (HWP.withPack) */
{const _h=ISO3D.hinge, _p=ISO3D.plate; ISO3D.hinge=function(p,it){const a=arguments; return HWP.withPack(it,()=>_h.apply(this,a));}; ISO3D.plate=function(p,it){const a=arguments; return HWP.withPack(it,()=>_p.apply(this,a));};}
`, 'before');
s = s.replace('function isoExitGen(p,c,G,mat,svr,it){', 'function isoExitGen(p,c,G,mat,svr,it){return HWP.withPack(it,()=>isoExitGen0(p,c,G,mat,svr,it));}\nfunction isoExitGen0(p,c,G,mat,svr,it){'.replace(/\n/g, '\\n'));
// 4. an 80 Series exit device mapped to a pack slot skips the app's 80 Series library drawing and uses the pack mesh
for (const f of ['exitRim', 'exitSVR']) {
  const a = `ISO3D.${f}=(p,it,c,G,H,mat)=>{const r=isoLib80(p,it,c,G,H,mat);`;
  if (s.split(a).length !== 2) throw new Error('anchor not found once: ' + a);
  s = s.replace(a, `ISO3D.${f}=(p,it,c,G,H,mat)=>{const r=(HWP.packSlot(it)||{}).slot==='exit'?false:isoLib80(p,it,c,G,H,mat);`);
}
// 5. the iso view is rebuilt when an item's pack product changes (opening or clearing a pack); before, it kept the old drawing
{ const a = 'return [it.fam,it.pid,it.fin,it.opts,it.leaf,it.loc,p.n];';
  if (s.split(a).length !== 2) throw new Error('anchor not found once: ' + a);
  s = s.replace(a, 'return [it.fam,it.pid,it.fin,it.opts,it.leaf,it.loc,p.n,it.pk||\'\'];'); }
// 6. outer page (not escaped): File > Import hardware pack… opens the Hardware tab and hands it the .hwpack
{ const raw = (a, code) => { if (s.split(a).length !== 2) throw new Error('anchor not found once: ' + a); s = s.replace(a, () => a + code); };
  raw('<button id="mClose" role="menuitem">Close project</button>', '\n        <button id="mPack" role="menuitem" title="Open a .hwpack file made by Opening Builder Models (Export for Opening Builder)">Import hardware pack…</button>');
  raw('<input type="file" id="projFile" accept=".json,application/json" hidden>', '\n      <input type="file" id="packFileOuter" accept=".hwpack" hidden>');
  raw("$('mOpen').onclick=function(){$('projFile').click();};", `
$('mPack').onclick=function(){$('packFileOuter').click();};
$('packFileOuter').onchange=function(e){var f=e.target.files[0]; e.target.value=''; if(!f) return;
  show('hardware').then(function(){var w=frameOf('hardware').contentWindow; if(w&&w.wtHwOpenPack) return w.wtHwOpenPack(f); toast('The Hardware builder is not ready. Try the import again.');});};`); }
fs.writeFileSync(out, s);
console.log('patched ->', out);
