// Splits the Opening Builder single-file HTML into its builder pages (door, frame, hardware) and the outer page.
// Usage: node scripts/extract-opening-builder.cjs <Opening-Builder.html> <outDir>
const fs=require('fs');const s=fs.readFileSync(process.argv[2],'utf8');const out=process.argv[3];fs.mkdirSync(out,{recursive:true});
const a=s.indexOf('<script>')+8;const b=s.indexOf('</script>',a);
const code=s.slice(a,b);const w={};const f=new Function('window',code);f(w);
for(const k of Object.keys(w.WT_HTML)){fs.writeFileSync(out+'/'+k+'.html',w.WT_HTML[k]);console.log(k,w.WT_HTML[k].length);}
for(const k of Object.keys(w.WT_LIB)){console.log('lib',k,w.WT_LIB[k].length);}
// rest of outer page
fs.writeFileSync(out+'/outer.html',s.slice(0,a)+'/*LIBS*/'+s.slice(b));
