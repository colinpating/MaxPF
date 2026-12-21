// Compare the new lineup with the same release using owned picks at their
// trade prices only. No archived prices or external league data required.
const assert = require('node:assert/strict');
const {windowValue, teamValue, lineupRoster} = require('../page/lineup.cjs');
const {leagues} = require('../current/roster_titles.json');
const sum = a => a.reduce((s,v)=>s+v,0);
const average = a => sum(a)/a.length;
const money = n => (Math.round(n) < 0 ? '−' : '') + '$' + Math.abs(Math.round(n));
const join = a => a.join(' / ');
for (const L of leagues) {
  const future = require('../current/desk/needs-'+L.key+'.json').future;
  const rosters = L.teams.map((_,i) => L.players.filter(p=>p.o===i));
  const score = n => rosters.map((r,i)=> L.years.map((_,h)=>
    windowValue({...L, future:future.slice(0,n)}, r, h, null, i)*37));
  const old=score(0), conditional=score(1), revised=score(3);
  const ranks = (v,i)=>v[i].map((x,h)=>1+v.filter(a=>a[h]>x+37e-9).length);
  const teams = L.teams.map((name,i)=>{
    const before = ranks(old,i), after = ranks(revised,i);
    const pool = lineupRoster({...L, future},rosters[i],i);
    const departures = pool.filter(p=>p.season>=L.years[2]).map(p =>
      revised[i].map((v,h)=>v-37*teamValue(L,pool.filter(a=>a!==p),h)));
    const peak = Math.max(...departures.flatMap(d=>d.map((v,h)=>v/revised[i][h])));
    const contributors = departures.filter(d=>d[4]>1e-7).length;
    const change = revised[i].map((v,h)=>v-old[i][h]);
    const later = revised[i].map((v,h)=>v-conditional[i][h]);
    assert.deepEqual(change.slice(0,2),[0,0]);
    assert(later.every(g=>g>=-1e-7));
    return {name,i,before,after,change,later,peak,contributors};
  });
  console.log('### '+L.name.replace(/[^\w ]/g,'').trim()+'\n');
  console.log('| Team | Before | After | Mean slots | Change in lineup $ | Later drafts alone |');
  console.log('|---|---|---|---|---|---|');
  for(const t of teams.sort((a,b)=>a.after[4]-b.after[4])) {
    const {name,i,before,after,change,later} = t;
    console.log('| '+[name,join(before),join(after),join(future.map(d=>d[i][0].toFixed(1))),
      join(change.slice(2).map(money)),join(later.slice(3).map(money))].join(' | ')+' |');
  }
  const most = teams.reduce((a,b)=>a.peak>b.peak?a:b);
  console.log('\nThe largest share lost by removing any one 2029–31 rookie was '+
    (most.peak*100).toFixed(1)+'% ('+most.name+'). In 2031, '+
    Math.min(...teams.map(t=>t.contributors))+' to '+Math.max(...teams.map(t=>t.contributors))+
    ' of these rookies per lineup added value above the next alternative.\n');
  for(const h of [3,4]){
    const order=teams.slice().sort((a,b)=>a.after[h-1]-b.after[h-1]);
    const slice = g => {
      const gross = average(g.map(t=>sum(future[h-2][t.i].slice(1).map(r=>r[0]))*37));
      return money(gross)+' of incoming rookies and '+money(average(g.map(t=>t.later[h])))+' of lineup gain';
    };
    console.log('In '+L.years[h]+', the prior bottom four averaged '+slice(order.slice(-4))+
      '. The top four averaged '+slice(order.slice(0,4))+'.\n');
  }
}
