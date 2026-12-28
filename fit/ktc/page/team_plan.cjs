// Manager-specific, generated alongside the finder. Only indices within the
// reviewed release leave this module. Never modify valuations or simulate games.
const { windowValue, ktcPricer, teamValue } = require('./lineup.cjs');
const { finderLimit, finderPrice } = require('./finder.cjs');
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

function plan(L, rosters, deals, blocked, rbFlags, provisional, starters, change, cleared = [], tradeBlocked = blocked) {
  const { players, me, lineup } = L;
  const years = L.years.slice(0, 5);
  const own = rosters[me],
    ids = new Map(players.map((p, i) => [p, i]));
  const quote = ktcPricer(players, (p) => cents(p) / 100);
  const values = rosters.map((r) => split(r, lineup, years[0]));
  const annual = rosters.map((r, o) => years.map((_, h) => windowValue(L, r, h, null, o)));
  const rank = (series) => 1 + series.filter((v) => v > series[me] + 1e-9).length;
  const ranks = years.map((_, h) => rank(annual.map((a) => a[h])));
  const portfolio = {};
  for (const k of ['total', 'starters', 'bench', 'picks', 'first'])
    portfolio[k] = [values[me][k], rank(values.map((v) => v[k]))];
  const { needs, fit } = starters;
  // Choose the strongest run of three ranks. A tie goes to the earlier window.
  const runs = ranks.slice(2).map((_, h) => sum(ranks.slice(h, h + 3)));
  const peak = runs.indexOf(Math.min(...runs));
  const windowGain = (x) => money(sum(x.slice(peak, peak + 3)));
  // What KTC charges above our price, with the star premium its calculator adds.
  const premium = (p) => quote(p.k) - cents(p) / 100;
  const flagged = p => !!rbFlags[p.n] || provisional.includes(ids.get(p));
  const held = p => blocked.has(p) || !!p.s || flagged(p);
  const tradeHeld = p => tradeBlocked.has(p) || (p.s && p.s !== 'IR') || flagged(p);
  const eligible = (p) => !held(p) && p.k > 0 && cents(p) >= 3700;
  const caution = own
    .filter((p) => p.p !== 'PICK' && held(p))
    .sort((a, b) => cents(b) - cents(a))
    .map((p) => ids.get(p));
  const receivers = players.filter((p) => p.p === 'WR' && p.k > 0);
  const rankWR = (p) => 1 + receivers.filter((q) => q.k > p.k).length;
  const examine = own.filter((p) => p.p === 'WR' && eligible(p) && !p.r && rankWR(p) > 12);
  const sell = examine
    .filter((p) => premium(p) >= 20)
    .sort((a, b) => premium(b) - premium(a))
    .slice(0, 3)
    .map((p) => ids.get(p));
  const monitor = examine
    .filter((p) => rankWR(p) <= 24 && !sell.includes(ids.get(p)))
    .sort((a, b) => premium(b) - premium(a))
    .slice(0, 2)
    .map((p) => ids.get(p));
  const need = new Set(needs.filter((n) => n.gap > 0).map((n) => n.pos));
  const discount = (p) => eligible(p) && premium(p) <= 0;
  const choices = [];
  for (const [index, d] of deals.entries()) {
    const { a, b, mine, other, get, give } = d;
    if (tradeHeld(a) || tradeHeld(b) || get < finderLimit(give)) continue;
    const gain = money(sum(mine)),
      partner = money(sum(other));
    if (37 * sum(mine) < 1) continue;
    const both = 37 * sum(other) >= 1;
    const { focus, relief } = fit([a], [b]);
    const priceOK = give >= finderLimit(get);
    // Near misses are explanations only. A one-sided offer with no
    // upside for them in any season is not a negotiation lead.
    if (!both && Math.max(...other) * 37 < 1) continue;
    // A reordered row must never resolve an ambiguous offer.
    if (
      own.filter((p) => p.n === a.n).length !== 1 ||
      rosters[b.o].filter((p) => p.n === b.n && p.p === b.p).length !== 1
    )
      continue;
    choices.push({
      index, focus, relief, priceOK,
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
  // Preserve the other side's constraints. A missed floor or a losing
  // counterparty is a negotiation example, never a mutual recommendation.
  choices.sort((a, b) =>
    Number(b.priceOK && b.both) - Number(a.priceOK && a.both) ||
    sum(deals[b.index].mine) - sum(deals[a.index].mine) || a.index - b.index);
  // If there is no clean match, illustrate each obstacle once. The full
  // finder still contains every comparable offer, including repeated names.
  const offers = [];
  for (const t of choices) {
    if (!t.both || !t.priceOK) {
      if (offers.some(o => o.both && o.priceOK) || !t.both && !t.priceOK) continue;
      if (offers.some(o => o.both === t.both)) continue;
    }
    if (
      offers.some(
        (o) =>
          o.into === t.into ||
          (o.out === t.out && o.focus === t.focus) ||
          (players[t.into].p === 'PICK' && players[o.into].p === 'PICK'),
      )
    )
      continue;
    offers.push(t);
    if (offers.length === 3) break;
  }
  const targets = [];
  for (const {pos} of needs.filter(n => need.has(n.pos))) {
    const pool = players
      .filter(p => p.o !== me && p.p !== 'PICK' && discount(p) &&
        (pos === 'FLEX' ? p.p !== 'QB' : p.p === pos) && !targets.some(t => t.id === ids.get(p)))
      .map(p => {
        const delta = change(me, null, p), {relief, changes} = fit([], [p]);
        return { id: ids.get(p), pos, relief, closed: changes[pos], gain: money(sum(delta)),
          first: money(delta[0]), window: windowGain(delta) };
      })
      .filter(x => x.closed > 0 && x.relief > 0 && x.gain > 1);
    pool.sort((a, b) => b.gain - a.gain);
    if (pool.length) targets.push(pool[0]);
  }
  // Search two-for-twos offline so the phone only has to check resale
  // for the few viable packages. These are outside the single-swap study.
  const top = Math.max(...players.map(p => p.k || 0));
  const nfl = ktcPricer(players.filter(p => p.p !== 'PICK'), p => cents(p) / 100);
  // The separate signal study needs a reviewed disagreement on every
  // piece, but allows a low RB flag. Cover both sets in one search.
  const reviewed = new Set(cleared);
  const signal = p => p.s === 'IR' ? !tradeHeld(p) :
    reviewed.has(ids.get(p)) && !blocked.has(p) && !p.s &&
      !provisional.includes(ids.get(p)) && rbFlags[p.n] !== 'high';
  const pairs = rosters.map(roster => {
    const pool = roster.filter(p => p.p !== 'PICK' && (!tradeHeld(p) || signal(p)) &&
      p.t && p.k > 0 && nfl(p.k) >= 50);
    return pool.flatMap((a,i) => pool.slice(i+1).map(b => [a,b]));
  });
  const delta = (o, out, incoming) => {
    const after = rosters[o].filter(p => !out.includes(p)).concat(incoming);
    return 37 * sum(years.map((_, h) =>
      teamValue(L, after, h, null, o) - teamValue(L, rosters[o], h, null, o)));
  };
  const packages = [], signalExtras = [];
  for (const [o, theirs] of pairs.entries()) {
    if (o === me) continue;
    for (const give of pairs[me]) for (const get of theirs) {
      const pieces = give.concat(get);
      const standard = !pieces.some(tradeHeld), study = pieces.every(signal);
      if ((!standard && !study) || !finderPrice(give, get, top)?.priceOK) continue;
      const gain = delta(me, give, get);
      if (gain < 1 || delta(o, get, give) < 1) continue;
      if (!standard) {
        // The browser already has every standard package. Only a low RB
        // warning can leave a reviewed study candidate outside that list.
        signalExtras.push(pieces.map(p => ids.get(p)));
        continue;
      }
      const {relief, focus} = fit(give, get);
      packages.push({gain, out: give.map(p => ids.get(p)), into: get.map(p => ids.get(p)), relief, focus});
    }
  }
  packages.sort((a,b) => b.gain - a.gain);
  for (const t of packages) t.gain = Math.round(t.gain * 100) / 100;
  const result = { method: 'starters-v1', owner: me, portfolio, ranks, peak, needs, sell, monitor, caution, targets, offers, packages };
  if (signalExtras.length) result.signalExtras = signalExtras;
  return result;
}
module.exports = { plan, split };
