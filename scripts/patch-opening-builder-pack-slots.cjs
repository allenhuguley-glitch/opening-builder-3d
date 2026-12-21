// Adds pack slots to an Opening Builder single-file HTML: a product in an asset pack (ob-hw-pack v1) that carries
// `slot` + `set` (written by Opening Builder Models, src/export/obpack.ts) is drawn in place of the tab's built-in mesh
// of that slot (hinge, plate, exit) for the items mapped to it. Packs without slots behave exactly as before.
// Usage: node scripts/patch-opening-builder-pack-slots.cjs <in.html> <out.html>
const fs = require('fs');
const path = require('path');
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
// 1b. the model library: it is the pack whenever no project pack is open; lines are matched by the rules inside it
const swapOne = (a, b) => { if (s.split(a).length !== 2) throw new Error('anchor not found once: ' + a.slice(0, 80)); s = s.replace(a, () => b); };
const plain = (code) => JSON.stringify(code).slice(1, -1);
swapOne(plain('function clearPack(){PACK=null;}'), plain('function clearPack(){PACK=LIBRARY;}'));
swapOne(plain('(PACK.byCat&&PACK.byCat[c]); return'), plain('(PACK.byCat&&PACK.byCat[c])||ruleId(PKNRM(mfr),c); return'));
swapOne(plain('let PACK=null;'), plain(`let PACK=null, LIBRARY=null;
/* same matching as src/export/obpack.ts fits() */
function ruleSize(c){const n='(\\\\d+(?:\\\\.\\\\d+)?(?:[- ]\\\\d+\\\\/\\\\d+)?)', m=new RegExp(n+'\\\\s*X\\\\s*'+n,'i').exec(c); if(!m) return null; const v=t=>t.trim().split(/[- ]/).reduce((a,q)=>{const f=q.split('/'); return a+(f.length>1?f[0]/f[1]:+f[0]);},0); return [v(m[1]),v(m[2])];}
function ruleId(M,C){const fits=r=>{if(r.not&&new RegExp(r.not).test(C)) return false; if(!r.size) return true; const d=ruleSize(C.replace(/[\\x22\\u201d]/g,'')); return d?Math.abs(d[0]-r.size[0])<0.01&&Math.abs(d[1]-r.size[1])<0.01:r.size[0]===4.5;};
  const r=((PACK&&PACK.rules)||[]).find(x=>new RegExp(x.mfr).test(M)&&new RegExp(x.cat).test(C)&&fits(x)); return r?r.id:null;}
async function loadLibrary(buf){const own=PACK!==LIBRARY?PACK:null; await loadPack(buf); LIBRARY=PACK; if(own) PACK=own; return packInfo();}
`));
swapOne('packNote,packFit,withPack,packSlot};', 'packNote,packFit,withPack,packSlot,loadLibrary};');
swapOne(plain('window.wtHwOpenPack=openPackFile;'), plain(`window.wtHwOpenPack=openPackFile;
window.wtHwLibrary=async function(buf){await HWP.loadLibrary(buf); state.items.forEach(it=>{if(it.src) HWP.packTag(it,it.src);}); renderPackInfo(); refresh();};`));
// 1c. a continuous hinge keeps its true section (only the length is fitted), 23/32 in of it proud of the pull face (drawing AADSS1051129; ASSUMPTION which surface seats on the face)
swapOne(plain('M.fromArray(e); const pg='), plain("M.fromArray(e); if(kind==='conthinge'){const sy=tS[1]/mS[1]; M.makeScale(1,sy,1).setPosition(0,tC[1]-sy*mC[1],bb.min.z-lo[2]-0.3);} const pg="));
swapOne(plain('const m=new THREE.Mesh(mgeo(P.parts[c]),mmat(c,fin)); pg.add(m);'), plain("const m=new THREE.Mesh(mgeo(P.parts[c]),mmat(c.replace(/\\d+$/,''),fin)); pg.add(m);"));
// 1d. the pack hinge says how far its pin stands (barrel radius)
swapOne(plain('r=(s.hw&&MESH.hingeHW?0.3125:0.3015)*sx'), plain('r=(M.ref.r||(s.hw&&MESH.hingeHW?0.3125:0.3015))*sx'));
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
// 5b. closers: a pack closer (body and arm on the door, shoe on the frame, forearm between) takes the place of the drawing,
// placed at the app's spindle position and body drop, posed and swung with the same two-link solver as the built-in 351
{ const a = plain("ISO3D.closer=(p,it,c,G,H,mat)=>{if(p.src&&p.src.mesh==='closer351')");
  swapOne(a, plain(`/* asset pack closer */
const PKCL=new WeakMap();
function isoCloserPack(p,it,c,G,H,mat){const P=HWP.packSlot(it); if(!P||P.slot!=='closer') return false; const set=P.set, ref=set.ref;
  if((p.src.armKey&&p.src.armKey!=='PA'&&ref.arm&&p.src.armKey!==ref.arm)||(p.src.side||'push')==='pull'||(it.loc&&it.loc.side==='pull')) return false; /* only the arm and side the model has; 'PA' is the tab's name for a closer it has no arm list for */
  let K=PKCL.get(set); if(!K){K={}; ['body','arm','fore','shoe'].forEach(g=>{K[g]={}; Object.keys(set[g]).forEach(cls=>{K[g][cls]=mesh351(set[g][cls]);});}); PKCL.set(set,K);}
  Object.keys(CL351MAT).forEach(k=>{if(!CL351W['pkm'+k]){const v=CL351MAT[k]; CL351W['pkm'+k]=new THREE.MeshStandardMaterial({color:v[0],roughness:v[1],metalness:v[2],side:THREE.DoubleSide,envMapIntensity:0.5});}});
  const n=p.n, T=c.T, Q=CLPOSE, on=k=>!Q||Q.keep===k, zf=ref.P/2, S={u:ref.spindle||cPlan(p).S.u,w:zf};
  const R=new THREE.Group(); R.position.set(S.u,H-n.bodyTopDn,S.w); G.add(R);
  const lift=n.bodyTopDn-ref.btd-ISO_STOPDROP; /* the soffit bracket goes up to the underside of the frame stop */
  const add=(parts,par,dy)=>{Object.keys(parts).forEach(cls=>{const k=cls.replace(/\d+$/,''), m=new THREE.Mesh(isoTrimGeo(parts[cls].w||(parts[cls].w={mesh:parts[cls]})),CL351W['pkm'+k]||mat); if(dy) m.position.y=dy; (par||R).add(m);});};
  const pv={x:ref.pivot[0],z:ref.pivot[1]-zf}, E0={x:ref.elbow[0],z:ref.elbow[1]-zf};
  /* the forearm rises from the elbow to the shoe pivot */
  const fk='f'+lift.toFixed(3); if(!K[fk]){const o={}; Object.keys(K.fore).forEach(cls=>{const m=K.fore[cls], q=new Float32Array(m.p); for(let i=0;i<q.length;i+=3){const f=Math.min(1,Math.max(0,(E0.x-q[i])/(E0.x-pv.x))); q[i+1]+=lift*f;} o[cls]={p:q,n:m.n,i:m.i};}); K[fk]=o;}
  if(!Q){add(K.body); add(K.arm); add(K[fk]); add(K.shoe,null,lift); return true;}
  if(on('body')) add(K.body);
  const Pp={u:S.u+pv.x,w:S.w+pv.z}, Ep={u:S.u+E0.x,w:S.w+E0.z}; CLREACH=Math.min(CLREACH,clArmReach(S,Pp,Ep,T,false)); const J=clArmAt(S,Pp,Ep,T,false,Q.th||0), ang=(a,b)=>Math.atan2(b.w-a.w,b.u-a.u);
  if(Q.keep==='arm'){const g=new THREE.Group(); g.rotation.y=-(ang(S,J.Ed)-ang(S,Ep)); R.add(g); add(K.arm,g);}
  if(Q.keep==='f'){const pg=new THREE.Group(), g=new THREE.Group(); pg.position.set(pv.x,0,pv.z); pg.rotation.y=-(ang(Pp,J.Ef)-ang(Pp,Ep)); g.position.set(-pv.x,0,-pv.z); pg.add(g); R.add(pg); add(K[fk],g); add(K.shoe,null,lift);}
  return true;}
`) + a.replace("{if(p.src", "{if(isoCloserPack(p,it,c,G,H,mat)) return; if(p.src")); }
// 5c. a pack closer with a compression stop arm (CPS) stops the door, also on an item the tab has no arm list for
swapOne(plain("src.armKey||it.loc&&it.loc.arm||''"), plain("(src.armKey!=='PA'&&src.armKey)||it.loc&&it.loc.arm||(((HWP.packSlot(it)||{}).set||{}).ref||{}).arm||''"));
// 6. outer page (not escaped): File > Import hardware pack… opens the Hardware tab and hands it the .hwpack
{ const raw = (a, code) => { if (s.split(a).length !== 2) throw new Error('anchor not found once: ' + a); s = s.replace(a, () => a + code); };
  raw('<button id="mClose" role="menuitem">Close project</button>', '\n        <button id="mPack" role="menuitem" title="Open a .hwpack file made by Opening Builder Models (Export for Opening Builder)">Import hardware pack…</button>');
  raw('<input type="file" id="projFile" accept=".json,application/json" hidden>', '\n      <input type="file" id="packFileOuter" accept=".hwpack" hidden>');
  raw("$('mOpen').onclick=function(){$('projFile').click();};", `
$('mPack').onclick=function(){$('packFileOuter').click();};
$('packFileOuter').onchange=function(e){var f=e.target.files[0]; e.target.value=''; if(!f) return;
  show('hardware').then(function(){var w=frameOf('hardware').contentWindow; if(w&&w.wtHwOpenPack) return w.wtHwOpenPack(f); toast('The Hardware builder is not ready. Try the import again.');});};`); }
// 7. outer page: the model library. The copy built in here works offline; the newest one on GitHub (main) wins when it loads.
{ const lib = fs.readFileSync(path.join(__dirname, '../reference/opening-builder/library.hwpack')).toString('base64');
  const url = 'https://raw.githubusercontent.com/allenhuguley-glitch/opening-builder-3d/main/reference/opening-builder/library.hwpack';
  swapOne('function load(t){if(!loaded[t]){loaded[t]=true;', `/* Opening Builder Models library: handed to the Hardware builder as soon as it starts */
var LIB_BUILTIN='${lib}';
function libDate(buf){return new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).json().then(function(j){return String(j.created);});}
var libLatest=fetch('${url}',{cache:'no-cache',signal:AbortSignal.timeout(10000)}).then(function(r){return r.ok?r.arrayBuffer():null;}).catch(function(){return null;});
var libReady=null; /* the newer of the two is given once, before the first project reaches the Hardware builder */
function giveLibrary(){var w=frameOf('hardware').contentWindow, mine=Uint8Array.from(atob(LIB_BUILTIN),function(c){return c.charCodeAt(0);}).buffer;
  return libLatest.then(function(b){if(!b) return mine; return Promise.all([libDate(b),libDate(mine)]).then(function(d){return d[0]>d[1]?b:mine;},function(){return mine;});}).then(function(b){return w.wtHwLibrary(b);}).catch(function(e){toast('Could not load the hardware models: '+((e&&e.message)||e));}).then(function(){return true;});}
function load(t){if(!loaded[t]){loaded[t]=true; if(t==='hardware') libReady=ready[t].then(giveLibrary);`);
  swapOne('return Promise.race([ready[t],', "return Promise.race([t==='hardware'?libReady:ready[t],"); }
fs.writeFileSync(out, s);
console.log('patched ->', out);
