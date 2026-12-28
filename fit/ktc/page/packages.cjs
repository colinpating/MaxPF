// Search Colin's roster once per release. The extra asset may be inexpensive,
// but must carry at least 15% of the larger piece's KTC quote.
const {teamValue} = require('./lineup.cjs');
const {finderAsset, finderPrice} = require('./finder.cjs');

function uneven(L, rosters, blocked, rbFlags, provisional) {
  const ids = new Map(L.players.map((p, i) => [p, i]));
  const eligible = p => finderAsset(p, blocked.has(p), false) &&
    (!p.s || p.s === 'IR') && !rbFlags[p.n] && !provisional.includes(ids.get(p));
  const top = Math.max(...L.players.map(p => p.k || 0));
  const base = rosters.map((r, o) => L.years.map((_, h) => teamValue(L, r, h, null, o)));
  function gain(o, send, receive) {
    const after = rosters[o].filter(p => !send.includes(p)).concat(receive);
    return 37 * base[o].reduce((s, v, h) => s + (teamValue(L, after, h, null, o) - v), 0);
  }
  function inventory(roster) {
    const singles = roster.filter(eligible).sort((a,b) => b.k - a.k);
    const pairs = [];
    for (const [i, a] of singles.entries()) {
      for (const b of singles.slice(i+1)) {
        if (b.k < .15 * a.k) break;
        pairs.push([a, b]);
      }
    }
    return {singles, pairs};
  }
  const results = [], mine = inventory(rosters[L.me]);
  const index = x => ids.get(x);
  function test(o, left, right) {
    const q = finderPrice(left, right, top);
    if (!q?.priceOK) return;
    const us = gain(L.me, left, right);
    if (us < 1) return;
    const them = gain(o, right, left);
    if (them < 1) return;
    results.push({out:left.map(index), into:right.map(index), give:q.t2, get:q.t1,
      gain:Math.round(us*100)/100, partnerGain:Math.round(them*100)/100});
  }
  for (const [o, roster] of rosters.entries()) {
    if (o === L.me) continue;
    const theirs = inventory(roster);
    for (const a of mine.singles) for (const pair of theirs.pairs) test(o, [a], pair);
    for (const a of theirs.singles) for (const pair of mine.pairs) test(o, pair, [a]);
  }
  return results;
}
module.exports = {uneven};
