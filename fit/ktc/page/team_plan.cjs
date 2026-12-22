// Manager-specific, generated alongside the finder. Only indices within the
// reviewed release leave this module. Never modify valuations or simulate games.
const { windowValue, HAIRCUT } = require('./lineup.cjs');
const sum = (a) => a.reduce((s, n) => s + n, 0);
const money = (x) => Math.round(3700 * x) / 100;
const cents = (p) => (p.t ? Math.round(3700 * (sum(p.t) + (p.extra || 0))) : 0);
const total = (rows) => sum(rows.map(cents)) / 100;
const roles = ['QB', 'RB', 'WR', 'TE'];
function split(roster, slots, first) {
  // One lifetime asset per starting slot. Picks stay in their own bucket.
  const players = roster.filter((p) => p.p !== 'PICK').sort((a, b) => cents(b) - cents(a));
  const picks = roster.filter((p) => p.p === 'PICK');
  const used = new Set();
  function add(n, eligible) {
    const pool = players.filter((p) => !used.has(p) && eligible(p)).slice(0, n);
    pool.forEach((p) => used.add(p));
    return pool.length;
  }
  const costs = {};
  for (const pos of roles) {
    add(slots[pos], (p) => p.p === pos);
    const count = slots[pos] + (pos === 'QB' ? slots.SFLEX : 0);
    costs[pos] = total(players.filter((p) => p.p === pos).slice(0, count));
  }
  add(slots.FLEX, (p) => p.p !== 'QB');
  const q = add(slots.SFLEX, (p) => p.p === 'QB' && cents(p) >= 370);
  add(slots.SFLEX - q, () => true);
  return {
    total: total(roster),
    starters: total([...used]),
    bench: total(players.filter((p) => !used.has(p))),
    picks: total(picks),
    first: total(picks.filter((p) => p.season === first)),
    ...costs,
  };
}

function plan(L, rosters, deals, blocked, rbFlags, provisional, upgrades, change) {
  const { players, me, lineup } = L;
  const years = L.years.slice(0, 5);
  const own = rosters[me],
    ids = new Map(players.map((p, i) => [p, i]));
  const priced = players.filter((p) => p.t && p.k > 0);
  const rate = total(priced) / sum(priced.map((p) => p.k));
  const values = rosters.map((r) => split(r, lineup, years[0]));
  const annual = rosters.map((r, o) => years.map((_, h) => windowValue(L, r, h, null, o)));
  const rank = (series) => 1 + series.filter((v) => v > series[me] + 1e-9).length;
  const ranks = years.map((_, h) => rank(annual.map((a) => a[h])));
  const portfolio = {};
  for (const k of ['total', 'starters', 'bench', 'picks', 'first'])
    portfolio[k] = [values[me][k], rank(values.map((v) => v[k]))];
  const needs = roles
    .map((pos) => {
      const costs = values.map((v) => v[pos]);

      // Try each depth for this position independently. Never sum overlapping upgrades.
      const best = upgrades.filter((u) => u.pos === pos).sort((a, b) => sum(b.delta) - sum(a.delta))[0];
      return {
        pos,
        count: lineup[pos] + (pos === 'QB' ? lineup.SFLEX : 0),
        cost: costs[me],
        rank: rank(costs),
        role: best.role,
        upgrade: money(sum(best.delta)),
        first: money(best.delta[0]),
      };
    })
    .sort((a, b) => b.upgrade - a.upgrade);
  // Choose the strongest run of three ranks. A tie goes to the earlier window.
  const runs = ranks.slice(2).map((_, h) => sum(ranks.slice(h, h + 3)));
  const peak = runs.indexOf(Math.min(...runs));
  const windowGain = (x) => money(sum(x.slice(peak, peak + 3)));
  const market = (p) => rate * p.k;
  const premium = (p) => rate * p.gap;
  const held = (p) => blocked.has(p) || !!p.s || !!rbFlags[p.n] || provisional.includes(ids.get(p));
  const eligible = (p) => !held(p) && p.k > 0 && cents(p) >= 3700 && Number.isFinite(p.gap);
  const caution = own
    .filter((p) => p.p !== 'PICK' && held(p))
    .sort((a, b) => cents(b) - cents(a))
    .map((p) => ids.get(p));
  // A better quote than the usual one may still buy fewer lifetime dollars.
  const receivers = players.filter((p) => p.p === 'WR' && p.k > 0);
  const rankWR = (p) => 1 + receivers.filter((q) => q.k > p.k).length;
  const examine = own.filter((p) => p.p === 'WR' && eligible(p) && !p.r && rankWR(p) > 12);
  const sell = examine
    .filter((p) => premium(p) >= 20 && market(p) > cents(p) / 100)
    .sort((a, b) => premium(b) - premium(a))
    .slice(0, 3)
    .map((p) => ids.get(p));
  const monitor = examine
    .filter((p) => rankWR(p) <= 24 && !sell.includes(ids.get(p)))
    .sort((a, b) => premium(b) - premium(a))
    .slice(0, 2)
    .map((p) => ids.get(p));
  const need = new Set(needs.filter((n) => n.rank > 6 && n.upgrade > 0).map((n) => n.pos));
  const discount = (p) => eligible(p) && premium(p) <= 0 && market(p) <= cents(p) / 100;
  const choices = [];
  for (const [index, d] of deals.entries()) {
    const { a, b, mine, other, get, give } = d;
    if (held(a) || held(b) || get < Math.round(give * (1 - HAIRCUT)) || cents(b) < cents(a)) continue;
    const gain = money(sum(mine)),
      partner = money(sum(other));
    const both = gain >= 1 && partner >= 1;
    const sale = sell.includes(ids.get(a)) && eligible(b) && premium(b) <= 0;
    if (!both && (gain < 1 || windowGain(mine) < 1 || !(sale || (need.has(b.p) && discount(b))))) continue;
    // A negotiation needs a reason beyond "we like their player".
    const theirBest = Math.max(...other.map(money));
    // Do not strip a thin position to patch another. If their lineup loss
    // exceeds the entire lifetime price they receive, require a winning year.
    if (!both && need.has(a.p) && a.p !== b.p) continue;
    if (!both && partner < -cents(a) / 100 && theirBest < 1) continue;
    // A reordered row must never resolve an ambiguous offer.
    if (
      own.filter((p) => p.n === a.n).length !== 1 ||
      rosters[b.o].filter((p) => p.n === b.n && p.p === b.p).length !== 1
    )
      continue;
    choices.push({
      index,
      out: ids.get(a),
      into: ids.get(b),
      net: (cents(b) - cents(a)) / 100,
      gain,
      partner,
      annual: mine.map(money),
      theirAnnual: other.map(money),
      both,
    });
  }
  // Prefer mutual gains, then a real need or a sale, then a smaller sacrifice
  // for the partner. Avoid suggesting three versions of the same deal.
  const priority = (t) => [
    +t.both,
    +sell.includes(t.out),
    +need.has(players[t.into].p),
    +(t.partner >= -cents(players[t.out]) / 100),
    t.both ? Math.min(t.gain, t.partner) : t.gain,
    t.net,
  ];
  choices.sort((a, b) => {
    const x = priority(a),
      y = priority(b);
    for (let j = 0; j < x.length; j++) if (x[j] !== y[j]) return y[j] - x[j];
    return a.index - b.index;
  });
  const offers = [];
  for (const t of choices) {
    if (
      offers.some(
        (o) =>
          o.into === t.into ||
          (!t.both && o.out === t.out) ||
          (players[t.into].p === 'PICK' && players[o.into].p === 'PICK'),
      )
    )
      continue;
    offers.push(t);
    if (offers.length === 3) break;
  }
  const targets = [];
  for (const n of needs.filter((n) => need.has(n.pos))) {
    const pool = players
      .filter((p) => p.p === n.pos && p.o !== me && discount(p))
      .map((p) => {
        const delta = change(me, null, p);
        return { id: ids.get(p), gain: money(sum(delta)), first: money(delta[0]), window: windowGain(delta) };
      })
      .filter((x) => x.gain > 1 && x.window > 0);
    const linked = (t) => offers.some((o) => o.into === t.id);
    pool.sort((a, b) => Number(linked(b)) - Number(linked(a)) || b.window - a.window);
    if (pool.length) targets.push(pool[0]);
    if (targets.length === 3) break;
  }
  return { owner: me, portfolio, ranks, peak, needs, sell, monitor, caution, targets, offers };
}
module.exports = { plan, split };
