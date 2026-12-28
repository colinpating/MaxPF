// node fit/ktc/page/test_window.cjs [path to a built Redux page]
const fs = require('node:fs');
const assert = require('node:assert/strict');
const { windowValue, teamValue, lineupRoster, starterReport } = require('./lineup.cjs');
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
const { probabilities } = require('../futures/slots.cjs');
const strengths = Array.from({length:12}, (_,i) => (i-5.5)/4);
const q = probabilities(strengths, .25, true), normal = probabilities(strengths, .25, false);
for (let i = 0; i < 12; i++) {
  assert(Math.abs(q[i].reduce((s,p)=>s+p,0)-1) < 1e-9);
  assert(Math.abs(q.reduce((s,r)=>s+r[i],0)-1) < 1e-9);
  assert(Math.abs(q[i][6] - normal[i][7]) < 1e-9);
  assert(Math.abs(q[i][7] - normal[i][6]) < 1e-9);
}
assert(q[0][0] > q[11][0]);
assert(probabilities(strengths,0,true).flat().every(p=>p===1/12));
const api = new Function('document', 'setTimeout', script.slice(0,script.indexOf('window.claude?.hot?.snapshot'))+
  'return {LG,esc,renderNeeds,teamRows,renderFinder,tfStart,tfKey,TF,ktcCalc,HAIRCUT,windowRows,windowTrade,sides,lineupDelta,renderWindow,showResult,request:()=>scenario,state:s=>S=s};}')({getElementById:element}, fn=>fn());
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
  const totals = api.teamRows(L);
  const curve = require('../current/pick_values.json')[key]['spots_'+L.years[2]];
  assert.equal(L.future.length,3);
  for (const [j, rows] of L.future.entries()) {
    assert.equal(rows.length, 12);
    const prev = B.v.map(r=>r[j+1]);
    for (let i=0; i<12; i++) {
      assert.equal(rows[i].length,6);
      for(let t=0; t<12; t++) if(prev[i]<prev[t]) assert(rows[i][0]<=rows[t][0]);
    }
    for (let rd=1;rd<=5;rd++) for (let age=0;age<3-j;age++) {
      const offered = rows.reduce((s,r)=>s+r[rd][age],0);
      const expected = curve.slice((rd-1)*12,rd*12).reduce((s,r)=>s+r[age],0) / (1+L.disc)**(j+2+age);
      assert(Math.abs(offered-expected) < .000061);
    }
  }
  for (const [h] of L.years.entries()) {
    assert.equal(windowValue(L, [], h), 0);
    const future = {p:'PICK', season:L.years[1], t:L.years.map(()=>2)};
    assert.equal(windowValue(L, [future], h), h === 0 ? 0 : 2);
    assert.equal(windowValue(L, [{p:'TE', t:L.years.map(()=>-1)}], h), 0);
    for (const i of L.teams.keys()) {
      const roster = L.players.filter(p => p.o === i);
      const pool = lineupRoster(L, roster, i);
      assert.equal(pool.length, roster.length+10);
      for (const p of pool.filter(a=>a.right || a.season>L.years[2])) {
        const offset = p.season-L.years[0];
        assert.deepEqual(p.t.slice(0,offset),Array(offset).fill(0));
        if (p.right) {
          assert.equal(p.right.o, i);
          assert.deepEqual(p.t.slice(offset),L.future[0][p.right.frm][p.right.rd]);
        }
        assert.equal(p.t.length,5);
        assert(p.t[offset]>0);
      }
      check(B.v[i][h], windowValue(L, roster, h, null, i));
      check(B.v[i][h], teamValue(L, pool, h));
      check(B.v[i][h], Object.values(totals[i].by[h]).reduce((s,n)=>s+n,0));
      if (h < 2) check(B.v[i][h],teamValue(L,roster,h));
      if (h > 2) assert(B.v[i][h] >= teamValue(L,pool.filter(a=>!(a.season>L.years[2])),h)-1e-9);
    }
    for (const table of [A,B]) {
      check(table.index.reduce((n,v)=>n+v[h],0),100*L.teams.length);
      check(table.rank[me][h],1+table.v.filter(row=>row[h]>table.v[me][h]+1e-9).length);
    }
    check(A.v[me][h]-B.v[me][h],api.lineupDelta(L,me,X.give,X.get)[h]);
    check(A.v[other][h]-B.v[other][h],api.lineupDelta(L,other,X.get,X.give)[h]);
    check(A.v[(other+1)%L.teams.length][h],B.v[(other+1)%L.teams.length][h]);
  }
  const empty = api.windowRows(L,()=>[]);
  assert(empty.index.every(r=>r.slice(0,3).every(x=>x===null) && r.slice(3).every(x=>x>0)));
  assert(api.windowRows({...L,future:null},()=>[]).index.flat().every(x=>x===null));
  const M = L.maxpf_next;
  if (M?.season === L.years[0] && M.rows?.length) {
    const odds = new Map(M.rows.map(row=>[row.i,row]));
    for (const i of L.teams.keys()) {
      state.as[key]=i;
      api.renderWindow(L);
      const stats=element('baseline').innerHTML;
      assert(stats.includes('Lineup $</span><strong>$'+Math.round(37*B.v[i][0]).toLocaleString('en-US')+'</strong>'));
      const r=odds.get(i);
      for (const [label,value] of [['Title',r?.title],['Playoffs',r?.playoffs]]) {
        const display = value==null ? '—' : (100*value).toFixed(1)+'%';
        assert(stats.includes(label+'</span><strong>'+display+'</strong>'));
      }
      const note=element('oddsNote').textContent;
      assert((note+' '+element('winN').textContent).includes('lineup dollars'));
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
  Object.assign(state, {lg:key, tfPos:'all', tfShape:'all', tfTeam:'all', tfN:500, tfBoth:true});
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
    const roster = L.players.filter(p => p.o === owner);
    for (const row of element('surT').innerHTML.split('<tr data-id="').slice(1)) {
      const player = roster.find(p => api.esc(p.id) === row.split('"')[0]);
      assert(player);
      const rest = roster.filter(p => p !== player);
      const loss = L.years.reduce((sum, _, h) =>
        sum + teamValue(L, roster, h, null, owner) - teamValue(L, rest, h, null, owner), 0);
      assert.equal(row.split('</td>')[3].split('<td>')[1], '$' + (Math.round(3700 * loss) / 100).toFixed(2));
    }
    for (const p of held) {
      assert(!element('surT').innerHTML.includes('data-id="' + api.esc(p.id) + '"'), 'Suggested surplus ' + p.n);
    }
  }
  state.as[key] = me;
  const slots = starterReport(L, L.teams.map((_,o) => L.players.filter(p => p.o === o)), me, L.years.length);
  const cards = require('../current/desk/insights-' + key + '.json');
  const desk = require('../current/desk/trades-' + key + '.json');
  const byTeam = L.teams.map((_,o) => L.players.filter(p => p.o === o));
  const predicted = [];
  // Recalculate on the same roster at full precision. Desk exports round
  // to .01 points, which can move a trade across the $1 gain threshold.
  const delta = (o, give, get) => {
    const before = byTeam[o], after = before.filter(p => p !== give).concat(get);
    return L.years.reduce((total, _, h) => total +
      (teamValue(L, after, h, null, o) - teamValue(L, before, h, null, o)), 0);
  };
  for (const row of desk.comparisons) {
    const o = L.teams.indexOf(row.partner), a = byTeam[me].find(p => p.n === row.send);
    const b = byTeam[o].find(p => p.n === row.receive && p.p === row.pos);
    const g = delta(me,a,b), them = delta(o,b,a);
    if (37 * g >= 1) predicted.push(JSON.stringify([a.id,b.id,o,g,them,row.give-row.get]));
  }
  const actual = api.TF[id].filter(d => d.sh === '11').map(d =>
    JSON.stringify([d.give[0].id,d.get[0].id,d.t,d.g,d.them,d.kn]));
  assert.deepEqual(actual.sort(), predicted.sort(), 'Desk and standalone one-for-ones disagree');
  let previous = null;
  for (const offer of api.TF[id]) {
    const impact = slots.fit(offer.give, offer.get);
    assert.equal(offer.relief,impact.relief);
    assert.equal(offer.focus,impact.focus);
    const paused = offer.give.concat(offer.get).some(p =>
      p.s || cards.rbFlags[p.n] || cards.provisional.includes(L.players.indexOf(p)));
    const tier = paused ? 4 : Number(!offer.priceOK) + Number(37 * offer.them < 1);
    assert.equal(offer.tier, tier);
    assert.equal(Boolean(offer.reason), tier > 0);
    if (previous) assert(previous.tier < tier || (previous.tier === tier &&
      (previous.gain > offer.gain || previous.gain === offer.gain && previous.asset >= offer.asset)));
    previous = offer;
    for (const p of [...offer.give, ...offer.get])
      assert(!held.has(p), 'Automatic trade includes ' + p.n);
    const quote = api.ktcCalc(offer.get.map(p=>p.k), offer.give.map(p=>p.k), L.ktop);
    assert(quote.t1 >= Math.round(quote.t2 * (1 - api.HAIRCUT)));
    assert.equal(offer.priceOK, quote.t2 >= Math.round(quote.t1 * (1 - api.HAIRCUT)));
  }
  for (const tfShape of ['11','12','21']) for (const tfBoth of [true,false]) {
    Object.assign(state,{tfShape,tfBoth});
    api.renderFinder(L);
    const rows = [...element('tfList').innerHTML.matchAll(/data-tf="(\d+)"/g)].map(m => api.TF[id][+m[1]]);
    const pool = api.TF[id].filter(d => d.sh === tfShape && (!tfBoth || 37 * d.them >= 1));
    assert.equal(rows[0],pool[0]);
    assert(rows.every(d => pool.includes(d) && element('tfList').innerHTML.includes(d.reason)));
  }
  console.log(key, api.TF[id].length, 'offers passed,', actual.length, 'Desk singles matched');
}
