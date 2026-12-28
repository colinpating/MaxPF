// Run with node fit/ktc/page/test_team_plan.cjs
const assert = require('node:assert/strict');
const { plan, split } = require('./team_plan.cjs');
const { starterReport } = require('./lineup.cjs');
const years = [2027, 2028, 2029, 2030, 2031];
const lineup = { QB: 1, RB: 2, WR: 2, TE: 1, FLEX: 3, SFLEX: 1 };
const create = (o, p, n, t, k) => ({o, p, n, t: years.map(() => t), k});
const wr = create(0, 'WR', 'Trade', 1, 3000);
const qb = create(1, 'QB', 'Starter', 2, 2000);
const wrs = Array.from({length:12}, (_, i) => create(1 + i%11, 'WR', 'Top'+i, 2, 4000));
const qbs = Array.from({length:10}, (_, i) => create(2+i, 'QB', 'QB'+i, 2, 2000));
const players = [wr, qb, ...wrs, ...qbs];
const L = {me:0, lineup, years, players};
const rosters = Array.from({length:12}, (_, i) => players.filter(p => p.o === i));
const d = {a:wr, b:qb, give:3100, get:3100, mine:[1,1,1,0,0], other:[0,0,1,1,0]};
function build(blocked = [], flags = {}, provisional = []) {
  return plan(L, rosters, [d], new Set(blocked), flags, provisional,
    starterReport(L, rosters, 0, years.length), () => d.mine);
}
const base = build();
assert.deepEqual(base.sell, [0]);
assert.deepEqual(base.targets.map(x=>x.id), [1]);
assert.equal(base.offers[0].net, 185);
assert.equal(base.offers[0].both, true);
assert.deepEqual(base.ranks, [12,12,12,12,12]);
assert.equal(base.peak, 0);
assert.deepEqual(build([wr]).caution, [0]);
assert.deepEqual(build([wr]).sell, []);
assert.deepEqual(build([qb]).targets.map(x=>x.id), [players.indexOf(qbs[0])]);
assert.deepEqual(build([], {}, [1]).offers, []);
assert.deepEqual(build([], {Trade:'high'}).offers, []);
qb.s = 'IR';
assert.deepEqual(build().offers, base.offers);
assert.deepEqual(build([qb]).offers, []); // independent review
assert.deepEqual(build([], {}, [1]).offers, []);
assert.deepEqual(build([], {Starter:'low'}).offers, []);
qb.s = 'PUP';
assert.deepEqual(build().offers, []);
delete qb.s;
d.other = [0,0,0,-6,0];
assert.deepEqual(build().offers, []); // no path to a better year, large loss
d.other = [0,0,0,0,0];
d.mine = [-1,0,0,1,1];
assert.deepEqual(build().offers, []); // no upside for the counterparty
// A smaller asset price, a negative change in gap coverage and a weak first
// season do not demote a feasible swap with a larger discounted gain.
const second = {...d, b:qbs[0], mine:[0,0,0,0,1], other:[2,0,0,0,0]};
const losing = {...d, b:qbs[1], mine:[10,0,0,0,0], other:[1,0,0,-2,0]};
const original = qb.t;
qb.t = years.map(() => .6);
const more = {...d, mine:[-1,0,0,0,4], other:[1,0,0,0,0]};
const scored = plan(L, rosters, [second, losing, more], new Set(), {}, [], {
  needs: [], fit: (_, [p]) => ({relief: p === qb ? -10 : 100, focus:p.p}),
}, () => d.mine);
assert.equal(scored.offers[0].index, 2);
assert(scored.offers[0].net < 0 && scored.offers[0].relief < 0);
assert(!scored.offers.some(row => !row.both || !row.priceOK));
qb.t = original;
// Same price on both sides leaves nothing to sell.
wr.k = 2000;
assert.deepEqual(build().sell, []);
assert.deepEqual(build().monitor, [0]);
wr.k = 3000;
wr.r = true;
assert.deepEqual(build().sell, []);
const pick = {...create(0,'PICK','First',5,5000),season:2027};
const whole = [pick, ...wrs, ...qbs];
const parts = split(whole, lineup, 2027);
assert.equal(parts.picks, 925);
assert.equal(parts.first, parts.picks);
assert.equal(parts.QB, 740);
assert.equal(parts.starters, 7*370); // 2 QBs and 5 WRs
assert.equal(parts.total, parts.starters + parts.bench + parts.picks);
// A weak first starter was invisible when only RB2 and WR2 were tested.
// Give the same second starter to all teams. A bench gift cannot make
// a group above the median a priority.
const slot = (p, n) => ({p, t: [n, n]});
for (const pos of ['RB', 'WR']) {
  const cfg = {lineup:{QB:0, RB:0, WR:0, TE:0, FLEX:0, SFLEX:0, [pos]:2}};
  const room = n => [slot(pos,n), slot(pos,2)];
  const teams = [room(3),room(8),room(8),room(11)];
  let report = starterReport(cfg,teams,0,2);
  assert.deepEqual(report.roles, [[pos,10]]);
  assert.deepEqual(report.needs[0].slots.map(x=>[x.role,x.rank,x.gap]),[[pos+'1',4,370],[pos+'2',1,0]]);
  assert.equal(report.fit([],[slot(pos,20)]).relief,370); // cap at the deficit
  assert.equal(starterReport(cfg,teams,3,2).fit([],[slot(pos,20)]).relief,0);
  teams[0] = [slot(pos,8)];
  report = starterReport(cfg,teams,0,1);
  assert.equal(report.needs[0].slots[1].gap,74);
  assert.equal(report.needs[0].gap,74);
}
// Regroup SF fallback separately from FLEX. Giving away a mandatory
// starter opens a hole even if the incoming player addresses another gap.
const cfg = {lineup: {QB:1, RB:1, WR:0, TE:0, FLEX:1, SFLEX:1}};
const typical = () => [slot('QB',8),slot('QB',5),slot('RB',6),slot('WR',4)];
const user = [slot('QB',8),slot('RB',2),slot('WR',4),slot('WR',3),slot('TE',1)];
const board = starterReport(cfg, [user,typical(),typical()],0,1);
assert.deepEqual(board.roles,[['RB',4],['QB',2],['FLEX',0]]);
assert.equal(board.needs[1].slots[1].role,'SF1');
assert.equal(board.needs[1].slots[1].gap,74);
assert.equal(board.fit([user[0]],[slot('RB',6)]).relief,-148);
assert.equal(board.fit([],[slot('TE',1)]).relief,0);
assert.equal(board.fit([],[slot('QB',5)]).relief,74);
// Compare medians of whole lineups. Do not sum individual slot medians.
const wholeGroup = starterReport({lineup:{...lineup,SFLEX:0,FLEX:0}},
  [[slot('WR',6),slot('WR',5)],[slot('WR',9),slot('WR',1)],[slot('WR',8),slot('WR',4)]],0,1);
assert.equal(wholeGroup.needs.find(r => r.pos === 'WR').gap,0);
// Same two-for-two and gains, different review rules. A low RB warning
// takes an offer off the weekly plan but leaves a valid study comparison.
const squad = [create(0,'RB','A',2,4000), create(0,'RB','B',2,4000), create(0,'RB','C',3,0),
  create(1,'QB','D',2,4000), create(1,'QB','E',2,4000), create(1,'QB','F',3,0)];
const sides = [squad.slice(0,3),squad.slice(3)];
const league = {me:0, years, players:squad, lineup:{QB:1,RB:1,WR:0,TE:0,FLEX:0,SFLEX:0}};
const packagePlan = (flags, review = [0,1,3,4]) => plan(league, sides, [], new Set(), flags, [],
  {needs:[], fit:()=>({relief:0,focus:null})}, () => [], review);
assert.equal(packagePlan({}).packages.length,1);
assert.equal(packagePlan({}).signalExtras,undefined);
assert.equal(packagePlan({},[]).signalExtras,undefined);
assert.deepEqual(packagePlan({A:'low'}).packages,[]);
assert.deepEqual(packagePlan({A:'low'}).signalExtras,[[0,1,3,4]]);
assert.equal(packagePlan({A:'low'},[]).signalExtras,undefined);
assert.equal(packagePlan({A:'high'}).signalExtras,undefined);
squad[3].s = 'IR';
assert.equal(packagePlan({}).packages.length,1);
assert.deepEqual(packagePlan({A:'low'},[0,1,4]).signalExtras,[[0,1,3,4]]);
assert.equal(packagePlan({D:'high'}).packages.length,0);
squad[3].s = 'Questionable';
assert.equal(packagePlan({}).packages.length,0);
assert.equal(packagePlan({A:'low'}).signalExtras,undefined);
console.log('Weekly plan checks passed');
