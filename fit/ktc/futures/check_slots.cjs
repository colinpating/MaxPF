// node check_slots.cjs /private/path/panel.json. Print only aggregate metrics.
const fs = require('node:fs');
const { windowValue } = require('../page/lineup.cjs');
const { strength, probabilities, futureDrafts } = require('./slots.cjs');
const input = JSON.parse(fs.readFileSync(process.argv[2]));
const leagues = require('../current/roster_titles.json').leagues;
const mean = a => a.reduce((s,v) => s+v,0) / a.length;
const flat = Math.sqrt(143 / 12);
const flatRPS = 13 / 72; // mean Brier score across 11 cumulative cutoffs
function project(x) {
  const L = leagues.find(l => l.key === x.lg);
  const projected = (squad, h) => {
    const r = squad.slice();
    for (let y = 0; y <= h; y++) for (const t of x.rounds)
      r.push({p:'PICK', season:L.years[y], t:[...Array(y).fill(0), ...t]});
    // Dated annual columns are prior to time discounting.
    return windowValue(L, r, h);
  };
  return strength(x.squads.map(r => projected(r, x.lag-1)), x.squads.map(r => projected(r, 0)));
}
function evaluate(rows, k) {
  return rows.map(x => {
    const p = probabilities(x.z,k,true);
    const mse = mean(p.map((r,i) => (r.reduce((s,v,j)=>s+v*(j+1),0)-x.slots[i])**2));
    const rps = mean(p.map((r,i) => {
      let c=0;
      return mean(r.slice(0,-1).map((v,j) => ((c+=v)-Number(x.slots[i]<=j+1))**2));
    }));
    return {hist:x.hist, mse, rps};
  });
}
let seed = 20261221;
function compare(rows, k) {
  const a = evaluate(rows,k), ids = [...new Set(a.map(r=>r.hist))];
  const groups = ids.map(i=>a.filter(r=>r.hist===i));
  const risk = d => Math.sqrt(mean(d.map(r=>r.mse)));
  const intervals = Array.from({length:5000}, () => risk(groups.flatMap(() => {
    seed = (Math.imul(1664525,seed)+1013904223)>>>0;
    return groups[Math.floor(seed / 2**32 * groups.length)];
  })) - flat).sort((a,b)=>a-b);
  console.log(a.length, ids.length, risk(a).toFixed(4),
    intervals[125].toFixed(4), intervals[4874].toFixed(4), mean(a.map(r=>r.rps)).toFixed(5));
}
for (const x of input) x.z = project(x);
const train=input.filter(x=>x.lag>=2 && x.year<=2024);
const grid=Array.from({length:21},(_,i)=>i/20).map(k=>[k,Math.sqrt(mean(evaluate(train,k).map(r=>r.mse)))]);
const k=grid.sort((a,b)=>a[1]-b[1])[0][0];
console.log('flat',flat,flatRPS,'best',grid.slice(0,3));
console.log('training');compare(train,k);
if (!process.argv.includes('--confirm')) process.exit(0);
const test=input.filter(x=>x.year===2025);
for (const fmt of ['all','sf','1qb']) for (const h of [0,1,2,3,4]) {
  const rows=test.filter(x=>(fmt==='all'||x.lg===fmt) && (h ? x.lag===h : x.lag>=2));
  process.stdout.write(fmt+' lag '+(h||'2+')+' ');
  compare(rows,k);
}
console.log('histories absent from fit');
compare(test.filter(x=>x.lag>=2 && !train.some(t=>t.hist===x.hist)), k);

// Replay the production feedback path. Only available after the two nearer
// drafts. Use the same neutral ownership assumption for historical rosters.
function recursive(x) {
  const L = {...leagues.find(l=>l.key===x.lg)};
  L.players = x.squads.flatMap((roster,o) => {
    const rows = roster.slice();
    for (let j=0; j<3; j++) x.rounds.forEach((t,r) => rows.push({
      p:'PICK',generic:j===2,rd:r+1,frm:o,season:L.years[j],t:[...Array(j).fill(0),...t]
    }));
    return rows.map(p=>({...p,o,t:p.t.map((v,h)=>v / (1+L.disc)**h)}));
  });
  L.future = futureDrafts(L, {draft_rounds:5,playoff_teams:6,fifth_winner_first:true}, x.curve, k);
  const points = h => L.teams.map((_,i)=>windowValue(L,L.players.filter(p=>p.o===i),h,null,i)*(1+L.disc)**h);
  return {...x,z:strength(points(x.lag-1),points(0))};
}
console.log('recursive validation, lags 2–4');
compare(test.filter(x=>x.lag>=2).map(recursive), k);
