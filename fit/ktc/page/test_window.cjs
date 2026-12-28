// Validate the public inputs without parsing a second application.
const assert = require('node:assert/strict');
const {windowValue, teamValue, lineupRoster, starterReport} = require('./lineup.cjs');
const {finderPrice, finderAsset, finderSingles} = require('./finder.cjs');
const {uneven} = require('./packages.cjs');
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
for (const L of require('../current/roster_titles.json').leagues) {
  const {key,me} = L;
  const desk = require('../current/desk/trades-' + key + '.json');
  const cards = require('../current/desk/insights-' + key + '.json');
  L.future = require('../current/desk/needs-' + key + '.json').future;
  const rosters = L.teams.map((_,o) => L.players.filter(p => p.o === o));
  const B = {v:rosters.map((r,o)=>L.years.map((_,h)=>windowValue(L,r,h,null,o)))};
  const check = (a,b)=>assert(Math.abs(a-b)<1e-8);
  const distant = L.players.filter(p => p.season === L.years[2] && p.p === 'PICK');
  assert.equal(distant.length, 60);
  for (const p of distant) {
    assert(p.generic && p.extra > 0);
    assert.deepEqual(p.t.slice(0, 2), [0, 0]);
    for (const h of L.years.keys()) assert.equal(windowValue(L, [p], h), p.t[h]);
    assert(Math.abs(p.t.reduce((x,y)=>x+y,0) + p.extra - p.t5) < .051);
  }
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
      const parts = {QB:0,RB:0,WR:0,TE:0,PICK:0};
      teamValue(L, roster, h, parts, i);
      check(B.v[i][h], Object.values(parts).reduce((s,n)=>s+n,0));
      if (h < 2) check(B.v[i][h],teamValue(L,roster,h));
      if (h > 2) assert(B.v[i][h] >= teamValue(L,pool.filter(a=>!(a.season>L.years[2])),h)-1e-9);
    }
  }
  const blocked = new Set(Object.keys(cards.checks).filter(i => !cards.ir.includes(+i)).map(i => L.players[i]));
  const top = Math.max(...L.players.map(p => p.k || 0));
  const valid = L.players.filter(p => finderAsset(p, blocked.has(p)));
  const singles = [];
  finderSingles(valid.filter(p => p.o === me), valid.filter(p => p.o !== me), top,
    (a,b,quote) => singles.push([a.n,b.n,L.teams[b.o],quote.t1,quote.t2]));
  assert.deepEqual(singles.sort(), desk.comparisons.map(r => [r.send,r.receive,r.partner,r.get,r.give]).sort());
  assert.deepEqual(desk.recent,L.trades);
  const packages = uneven(L, rosters, blocked, cards.rbFlags, cards.provisional);
  assert.deepEqual(packages,desk.plan.uneven.map(({prize,...row})=>row));
  const gain = (o, out, add) => {
    const after = rosters[o].filter(p => !out.includes(p)).concat(add);
    return L.years.reduce((s,_,h) => s + 37*(windowValue(L,after,h,null,o)-B.v[o][h]),0);
  };
  const ids = new Set();
  for (const x of desk.plan.uneven) {
    const left=x.out.map(i=>L.players[i]), right=x.into.map(i=>L.players[i]), o=right[0].o;
    assert.equal(left.length + right.length, 3);
    assert(o!==me && left.every(p=>p.o===me) && right.every(p=>p.o===o));
    const all=x.out.concat(x.into);
    assert.equal(new Set(all).size,3);
    const name=all.slice().sort().join(',');
    assert(!ids.has(name)); ids.add(name);
    for(const i of all) {
      const p=L.players[i];
      assert((!p.s || (p.s === 'IR' && cards.ir.includes(i))) && !cards.rbFlags[p.n] && !cards.provisional.includes(i) && !blocked.has(p));
    }
    const pair=left.length===2?left:right;
    assert(pair[0].k>=pair[1].k && pair[1].k>=.15*pair[0].k);
    const price=finderPrice(left,right,top);
    assert(price.priceOK && price.t1===x.get && price.t2===x.give);
    const us=gain(me,left,right), them=gain(o,right,left);
    assert(us>=1 && them>=1 && Math.abs(us-x.gain)<.00501 && Math.abs(them-x.partnerGain)<.00501);
    assert(Number.isFinite(x.prize.us) && Number.isFinite(x.prize.them));
  }
  if(packages.length){
    const i=packages[0].out[0];
    const paused=uneven(L,rosters,blocked,cards.rbFlags,cards.provisional.concat(i));
    assert.deepEqual(paused,packages.filter(r=>!r.out.includes(i)));
  }
  assert.deepEqual(starterReport(L,rosters,me,5).needs,desk.plan.needs);
  console.log(key,singles.length,'singles,',packages.length,'uneven packages and',desk.recent.length,'league trades verified');
}
