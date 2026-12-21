// node fit/ktc/page/test_window.cjs [path to a built Redux page]
const fs = require('node:fs');
const assert = require('node:assert/strict');
const { windowValue, teamValue } = require('./lineup.cjs');
const html = fs.readFileSync(process.argv[2] || __dirname + '/../current/index.html', 'utf8');
const data = html.split('id="data">')[1].split('</script>')[0];
const script = html.split('<script>')[1].split('</script>')[0];
new Function(script); // parse the complete page
const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, {
    textContent:id==='data' ? data : '',
    setAttribute(k,v){this[k]=v;}, getAttribute(k){return this[k];},
    replaceChildren(){this.innerHTML='';}
  });
  return elements.get(id);
}
const api = new Function('document', 'setTimeout', script.slice(0,script.indexOf('window.claude?.hot?.snapshot'))+
  'return {LG,renderNeeds,tfStart,tfKey,TF,ktcCalc,HAIRCUT,windowRows,windowTrade,sides,lineupDelta,renderWindow,showResult,request:()=>scenario,state:s=>S=s};}')({getElementById:element}, fn=>fn());
for (const L of Object.values(api.LG)) {
  const key=L.key, me=L.me, other=(me+1)%L.teams.length;
  const one = t=>L.players.find(p=>p.o===t && p.p!=='PICK');
  const pick = L.players.find(p=>p.o===me && p.p==='PICK');
  const distant = L.players.filter(p => p.season === L.years[2] && p.p === 'PICK');
  assert.equal(distant.length, 60);
  for (const p of distant) {
    assert(p.generic && p.extra > 0);
    assert.deepEqual(p.t.slice(0, 2), [0, 0]);
    for (const h of L.years.keys()) assert.equal(windowValue(L, [p], h), p.t[h]);
    assert(Math.abs(p.t.reduce((x,y)=>x+y,0) + p.extra - p.t5) < .051);
  }
  const state={trade:{[key]:[one(me).id,pick.id,one(other).id]},as:{[key]:me},
    example:{},loaded:{},over:{[key]:{}}};
  api.state(state);
  const B=api.windowRows(L,i=>L.players.filter(p=>p.o===i));
  const X=api.sides(L), A=api.windowTrade(L,me,X);
  const check = (a,b)=>assert(Math.abs(a-b)<1e-8);
  for (const [h] of L.years.entries()) {
    assert.equal(windowValue(L, [], h), 0);
    const future = {p:'PICK', season:L.years[1], t:L.years.map(()=>2)};
    assert.equal(windowValue(L, [future], h), h === 0 ? 0 : 2);
    assert.equal(windowValue(L, [{p:'TE', t:L.years.map(()=>-1)}], h), 0);
    for (const i of L.teams.keys()) {
      const roster = L.players.filter(p => p.o === i);
      check(B.v[i][h], windowValue(L, roster, h));
      check(B.v[i][h], teamValue(L, roster, h));
    }
    for (const table of [A,B]) {
      check(table.index.reduce((n,v)=>n+v[h],0),100*L.teams.length);
      check(table.rank[me][h],1+table.v.filter(row=>row[h]>table.v[me][h]+1e-9).length);
    }
    check(A.v[me][h]-B.v[me][h],api.lineupDelta(L,me,X.give,X.get)[h]);
    check(A.v[other][h]-B.v[other][h],api.lineupDelta(L,other,X.get,X.give)[h]);
    check(A.v[(other+1)%L.teams.length][h],B.v[(other+1)%L.teams.length][h]);
  }
  assert(api.windowRows(L,()=>[]).index.flat().every(x=>x===null));
  const M = L.maxpf_next;
  if (M?.season === L.years[0] && M.rows?.length) {
    const odds = new Map(M.rows.map(row=>[row.i,row]));
    for (const i of L.teams.keys()) {
      state.as[key]=i;
      api.renderWindow(L);
      const stats=element('baseline').innerHTML;
      assert(stats.includes('Lineup index</span><strong>'+B.index[i][0].toFixed(1)+'</strong>'));
      const r=odds.get(i);
      for (const [label,value] of [['Title',r?.title],['Playoffs',r?.playoffs]]) {
        const display = value==null ? '—' : (100*value).toFixed(1)+'%';
        assert(stats.includes(label+'</span><strong>'+display+'</strong>'));
      }
      const note=element('oddsNote').textContent;
      assert((note+' '+element('winN').textContent).includes('100 = league average'));
      if (r && M.asof) assert(note.includes(M.asof));
    }
    state.as[key]=me;
  }
  api.renderWindow(L);
  const req=JSON.parse(api.request());
  assert.equal(req.partner,other);
  assert.equal(req.team,me);
  const result={request:req,before:[.1,.2,.1,.1,.1,.34],after:[.12,.2,.1,.1,.1,.35],
    se:Array(6).fill(.01),sims:2000,batches:20,run:'2026-12-15'};
  api.showResult(result);
  assert.match(element('result').innerHTML,/Any title/);
  assert.match(element('result').innerHTML,/\+2\.0/);
  assert.throws(()=>api.showResult({...result,after:[.2,.2,.2,.2,.2,.1]}));
  assert.throws(()=>api.showResult({...result,request:{...req,asof:'2000-01-01'}}));
  state.as[key]=other;
  api.renderWindow(L);
  assert.equal(element('result').innerHTML,'');
  assert.throws(()=>api.showResult(result));
  state.as[key]=me;
  api.renderWindow(L);
  api.showResult(result);
  const original=element('baseline').innerHTML;
  state.trade[key].shift();
  api.renderWindow(L);
  assert.equal(element('baseline').innerHTML,original);
  assert.equal(element('result').innerHTML,'');
  assert.throws(()=>api.showResult(result));
  state.trade[key].push(one((other+1)%L.teams.length).id);
  api.renderWindow(L);
  assert.equal(api.request(),null);
  state.trade[key].pop();
  for (const field of ['loaded','example']) {
    state[field][key]=true;
    api.renderWindow(L);
    assert.equal(api.request(),null);
    state[field][key]=false;
  }
  api.renderWindow({...L,maxpf_next:null});
  assert.match(element('oddsNote').textContent,/unavailable/);
  // Run every offer through the same adjusted price check, even offers
  // hidden by the display limit or the second lineup filter.
  state.lg = key;
  element('tfShape').querySelectorAll = () => [];
  const id = api.tfKey(L);
  api.tfStart(L, id);
  assert(api.TF[id].length);
  const review = require('../current/desk/flags-' + key + '.json');
  const held = new Set(review.flags.filter(f => f.type !== 'plausible_market_disagreement')
    .map(f => L.players[f.asset]));
  for (const owner of L.teams.keys()) {
    state.as[key] = owner;
    api.renderNeeds(L);
    for (const p of held) {
      assert(!element('surT').innerHTML.includes('data-id="' + p.id + '"'), 'Suggested surplus ' + p.n);
    }
  }
  state.as[key] = me;
  for (const offer of api.TF[id]) {
    for (const p of [...offer.give, ...offer.get])
      assert(!held.has(p), 'Automatic trade includes ' + p.n);
    const quote = api.ktcCalc(offer.get.map(p=>p.k), offer.give.map(p=>p.k), L.ktop);
    assert(quote.t1 >= Math.round(quote.t2 * (1 - api.HAIRCUT)));
  }
  console.log(key, api.TF[id].length, 'offers passed');
}
