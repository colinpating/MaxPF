// Run the embedded page calculations without an external browser or network.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const html=fs.readFileSync(process.argv[2],'utf8');
const data=html.split('id="data">')[1].split('</script>')[0];
const script=html.split('<script>')[1].split('</script>')[0];
const d=JSON.parse(data);
assert.equal(d.model,'lineup-par-1');
assert.equal(d.leagues.length,2);
for(const width of [390,1440]){
 const elems=new Map();
 global.matchMedia=()=>({matches:width<=600});
 function element(id){
   if (!elems.has(id)) elems.set(id,{
     textContent:id==='data'?data:'',innerHTML:'',style:{setProperty(){}},
     setAttribute(k,v){this[k]=v},getAttribute(k){return this[k]},clientWidth:width,
     replaceChildren(){this.innerHTML=''},querySelectorAll(){return []},addEventListener(){},
     classList:{toggle(){},add(){},remove(){}}
   });
   return elems.get(id);
 }
 const doc={getElementById:element,querySelectorAll(){return []},addEventListener(){}};
 const src=script.slice(0,script.indexOf('  wire(); render();'))+
 ' render(); } return {start,LG,toggle,renderScatter,trade:()=>S.trade[S.lg],get:()=>S};}';
 const api=new Function('document','window','setTimeout','requestAnimationFrame',src)(doc,{},fn=>fn(),fn=>fn());
 for(const L of Object.values(api.LG)){
   api.start({lg:L.key,trade:{}});
   api.renderScatter();
   const initial=element('net').textContent;
   assert.match(element('ctd').textContent,/expected titles/);
   assert(element('tfList').innerHTML.length>0);
   assert.match(element('sc').innerHTML,/svg/);
   for(const id of [...api.trade()]) api.toggle(id,false);
   assert.equal(+element('net').textContent,0);
   assert.equal(element('ctd').textContent,'');
   assert.equal(L.players.filter(z=>z.p==='PICK').length,120);
   for (const p of L.players) {
     if (!p.t) {assert.equal(p.t5,undefined); continue;}
     assert.equal(p.t.length,5);
     assert(p.t.every(v=>Number.isFinite(v)&&v>=0));
     assert(Math.abs(p.t.reduce((x,y)=>x+y,0)-p.t5)<.051);
     if(p.season===2028) assert.equal(p.t[0],0);
   }
   for(const [id,e] of elems) assert(!/NaN|Infinity/.test(e.innerHTML+e.textContent),id);
   console.log(L.key,width,'example net',initial,'cleared to zero');
 }
}