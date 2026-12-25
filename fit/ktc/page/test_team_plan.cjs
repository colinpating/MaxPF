// Run with node fit/ktc/page/test_team_plan.cjs
const assert = require('node:assert/strict');
const { plan, split } = require('./team_plan.cjs');
const { upgradeRoles } = require('./lineup.cjs');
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
    upgradeRoles(L, rosters, 0, years), () => d.mine);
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
assert.deepEqual(build().offers, []);
delete qb.s;
d.other = [0,0,0,-6,0];
assert.deepEqual(build().offers, []); // no path to a better year, large loss
d.other = [0,0,0,0,0];
d.mine = [-1,0,0,1,1];
assert.deepEqual(build().offers, []); // not in the best stretch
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
console.log('Weekly plan checks passed');
