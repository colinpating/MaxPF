// Usage: node desk.cjs roster_titles.json latest.json output_directory
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { HAIRCUT, ktcPricer, teamValue, starterReport } = require('./lineup.cjs');
const { finderAsset, finderLimit, finderSingles, finderTier } = require('./finder.cjs');

const { futureDrafts } = require('../futures/slots.cjs');
const HORIZON = 5; // validated proxy window, bounded by the available annual values
const sum = (a, h) => a.slice(0, h).reduce((s, n) => s + n, 0);
const round = (n) => Math.round((n + 1e-9) * 100) / 100;
function build(L, season, meta) {
  const me = L.me,
    years = L.years.slice(0, HORIZON);
  assert.equal(years.length, HORIZON);
  assert.equal(years[0], season.season + 1);
  assert(L.teams[me] === 'cpdodger' || L.teams[me].endsWith(' (cpdodger)'));
  assert.deepEqual(L.teams, season.teams);
  assert.equal(L.teams.length, 12);
  assert.equal(L.me, season.me);
  assert.equal(L.maxpf_next.rows.length, 12);
  for (const row of L.maxpf_next.rows) {
    const result = season.next.rows.find((r) => r.i === row.i);
    for (const [field, value] of Object.entries(row)) assert.equal(result[field], value);
  }
  assert.equal(season.id, ids[L.key]);
  assert(!season.error && !season.next?.error && season.updated === meta.run);
  assert.equal(Math.min(season.reg_end, season.last_scored), Math.min(meta.week, season.reg_end));
  const rosters = L.teams.map((_, i) => L.players.filter((p) => p.o === i));
  L.future = futureDrafts(L, season, curves[L.key]['spots_' + years[2]]);
  const score = (r, i) => years.map((_, j) => teamValue(L, r, j, null, i));
  const base = rosters.map(score);
  function change(i, out, add) {
    const roster = rosters[i].filter((p) => p !== out);
    if (add) roster.push(add);
    return score(roster, i).map((v, j) => v - base[i][j]);
  }
  const starters = starterReport(L, rosters, me, HORIZON);
  const rawAudit = fs.readFileSync(path.join(out, 'flags-' + L.key + '.json'));
  const audit = JSON.parse(rawAudit.toString('utf8'));
  // A price rebuild can reuse the same Tuesday roster timestamp. Match checks to that exact review.
  const review = require('node:crypto').createHash('sha256').update(rawAudit).digest('hex');
  assert.equal(audit.league, L.key);
  for (const key of ['built','market','run','week']) assert.equal(audit[key], meta[key]);
  // A missing screen is never a clearance. Check full roster coverage before
  // any name can enter a suggestion, even outside the written review.
  const screened = new Map(audit.passed);
  assert.equal(screened.size, audit.passed.length);
  const blocked = new Set();
  for (const f of audit.flags) {
    const p = L.players[f.asset];
    assert(p && p.n === f.name && p.p === f.pos && (p.gap ?? null) === f.gap);
    assert(!screened.has(f.asset));
    screened.set(f.asset, f.id);
    if (f.type !== 'plausible_market_disagreement') blocked.add(p);
  }
  const identities = new Map(season.rosters.map(r => [
    JSON.stringify([r.owner, r.pos, r.name]), 'n' + r.pid,
  ]));
  L.players.forEach((p, i) => {
    if (p.p === 'PICK') return;
    const uid = identities.get(JSON.stringify([p.o, p.p, p.n]));
    assert(uid && screened.get(i) === uid, 'Missing or stale screen for ' + p.n);
  });
  // Compact subset for the first view. The full audit stays available separately.
  const checks = Object.fromEntries(audit.flags.filter(f => blocked.has(L.players[f.asset])).map(f => [f.asset, f.reason]));
  const cleared = audit.flags.filter(f => !blocked.has(L.players[f.asset])).map(f => f.asset);
  const provisional = audit.flags.filter(f => audit.jobs[f.id]?.provisional).map(f => f.asset);
  const { flags, blends, levels, hiddenRB } = display[L.key];
  assert(Array.isArray(hiddenRB));
  const rbFlags = {};
  for (const r of season.rosters) {
    if (r.pos === 'RB' && flags[r.gsis]) rbFlags[r.name] = flags[r.gsis];
  }
  // Keep medical cautions for roster insights. Only an IR-only warning
  // can be waived for swaps. Frozen screens predate the explicit tag.
  const reserve = new Set(audit.flags.filter(f => f.type === 'missing_information' &&
    f.tags.includes('availability') && (f.tags.includes('IR only') ||
      /^On reserve after [0-9]+ games\. Check his return plan\.$/.test(f.reason))).map(f => f.asset));
  const tradeBlocked = new Set(blocked), ir = [];
  L.players.forEach((p, i) => {
    if (p.s !== 'IR') return;
    if (rbFlags[p.n] || provisional.includes(i) || (blocked.has(p) && !reserve.has(i))) {
      tradeBlocked.add(p);
      return;
    }
    tradeBlocked.delete(p);
    ir.push(i);
  });
  const tradable = L.players.filter(p => finderAsset(p, tradeBlocked.has(p)));
  const pool = tradable.filter(p => p.p !== 'PICK' && !blocked.has(p));
  const lost = new Map(tradable.map((p) => [p, change(p.o, p, null).map((v) => -v)]));
  // Separate possible roster fits from actual swaps. A player can
  // upgrade another lineup even when no one-for-one return works.
  const fits = pool.flatMap((p) =>
    (p.o === me ? rosters.map((_, i) => i).filter((i) => i !== me) : [me]).map((i) => ({
      player: p,
      to: i,
      gain: change(i, null, p),
    })),
  );
  const top = Math.max(...L.players.map((p) => p.k || 0));
  const price = (p) => 37 * (sum(p.t) + (p.extra || 0));
  const quoted = ktcPricer(L.players, price);
  const premium = (p) => quoted(p.k) - price(p);
  const deals = [];
  finderSingles(tradable.filter(p => p.o === me), tradable.filter(p => p.o !== me), top,
    (a, b, {t1: get, t2: give}) => {
      deals.push({ a, b, give, get, mine: change(me, a, b), other: change(b.o, b, a) });
    });
  function quote(d, h) {
    const { a, b, give, get } = d;
    return {
      send: a.n,
      receive: b.n,
      pos: b.p,
      partner: L.teams[b.o],
      give,
      get,
      floor: finderLimit(give),
      status: [a.s, b.s],
      first: [round(d.mine[0]), round(d.other[0])],
      raw: [a.k, b.k],
      gaps: [a.gap, b.gap],
      mine: round(sum(d.mine, h)),
      other: round(sum(d.other, h)),
      loss: round(sum(lost.get(a), h)),
      theirLoss: round(sum(lost.get(b), h)),
    };
  }
  const playerDeal = d => d.a.p !== 'PICK' && d.b.p !== 'PICK';
  const needs = {};
  for (const h of new Set([1, Math.min(3, HORIZON), HORIZON])) {
    const report = h === HORIZON ? starters : starterReport(L, rosters, me, h);
    const spare = (p) => sum(p.t, h) >= 1 && sum(lost.get(p), h) <= 0.6 * sum(p.t, h);
    function options(incoming) {
      const seen = new Set();
      return fits
        .filter(({ player: p, to }) => (to === me) === incoming && spare(p))
        .map(({ player: p, to, gain }) => ({
          name: p.n,
          pos: p.p,
          team: L.teams[incoming ? p.o : to],
          price: p.k,
          gain: round(sum(gain, h)),
          loss: round(sum(lost.get(p), h)),
          relief: incoming ? report.fit([], [p]).relief : report.fit([p], []).relief,
        }))
        .filter((a) => a.gain - a.loss >= 0.05)
        .sort((a, b) => incoming ? b.gain - a.gain : a.loss - b.loss || b.gain - a.gain)
        .filter((a) => {
          const k = incoming ? a.pos : a.name;
          if (seen.has(k)) return false;
          seen.add(k);
          return true;
        })
        .slice(0, 4);
    }
    const matches = deals.filter(d => playerDeal(d) && !blocked.has(d.a) && !blocked.has(d.b))
      .filter(
        (d) =>
          sum(d.mine, h) >= 0.05 &&
          sum(d.other, h) >= 0.05 &&
          d.get >= Math.round(d.give * (1 - HAIRCUT)) &&
          d.give >= Math.round(d.get * (1 - HAIRCUT)),
      )
      .sort((a, b) => sum(b.mine, h) - sum(a.mine, h));
    const targets = matches.filter((d) => spare(d.b));
    const reverse = matches.filter((d) => spare(d.a)).sort((a, b) => sum(b.mine, h) - sum(a.mine, h));
    needs[h] = {
      incoming: options(true),
      outgoing: options(false),
      roles: report.roles,
      targets: targets
        .filter((d, i) => targets.findIndex((x) => x.b.p === d.b.p) === i)
        .map((d) => quote(d, h)),
      reverse: reverse.slice(0, 5).map((d) => quote(d, h)),
      depth: pool
        .filter((p) => p.o === me && spare(p))
        .sort((a, b) => sum(b.t, h) - sum(a.t, h))
        .slice(0, 5)
        .map((p) => [p.n, round(sum(lost.get(p), h))]),
    };
  }
  // Market feasibility and partner benefit first, then our discounted gain.
  const mutual = d => finderTier(d.give >= finderLimit(d.get), 37 * sum(d.mine), 37 * sum(d.other)) === 0;
  // Keep the headline and needs limited to players. The finder includes
  // all quoted assets and sorts its results by the selected gain.
  const comparisons = deals
    .sort(
      (x, y) =>
        Number(playerDeal(y)) - Number(playerDeal(x)) ||
        Number(mutual(y)) - Number(mutual(x)) || sum(y.mine) - sum(x.mine) ||
        premium(y.a) - premium(x.a) ||
        Number(y.a.p === y.b.p) - Number(x.a.p === x.b.p) ||
        Math.abs(x.give - x.get) - Math.abs(y.give - y.get),
    )
    .map((d) => quote(d, HORIZON));
  const qbs = L.players
    .filter((p) => !blocked.has(p) && p.p === 'QB' && p.k > 0)
    .sort((a, b) => b.k - a.k)
    .slice(0, 6)
    .map((p) => [p.n, p.gap]);
  const tiers = L.ktc_picks.map(({ n, k, gap, t5 }) => ({ n, k, gap, t5 }));
  // Keep NFL IDs inside the engine. Never attach manager or roster data to draft prices.
  const plan = require('./team_plan.cjs').plan(L, rosters, deals, blocked, rbFlags, provisional, starters, change, cleared, tradeBlocked);
  plan.uneven = require('./packages.cjs').uneven(L, rosters, tradeBlocked, rbFlags, provisional);
  const packages = plan.packages.concat(plan.uneven);
  // Score the same identities in the same order on every rebuild. Write no
  // report if the simulation, pricing audit or row reconciliation fails.
  const swaps = deals.map(({a,b}) => [[L.players.indexOf(a)], [L.players.indexOf(b)]])
    .concat(packages.map(t => [t.out, t.into]));
  const code = path.join(__dirname, '../../prize_trades/export.py');
  const result = require('node:child_process').execFileSync('python3',
    ['-I', code, path.dirname(file), latest], {input: JSON.stringify([L, swaps]), encoding: 'utf8'});
  const [metadata, estimates] = JSON.parse(result);
  const rows = comparisons.concat(packages);
  assert.equal(estimates.length, rows.length);
  plan.prizes = metadata;
  rows.forEach((r,i) => {r.prize = estimates[i];});
  const header = { ...meta, review, rbFlags, league: L.key, years, discount: L.disc, haircut: HAIRCUT };
  return {
    insights: { ...header, checks, cleared, provisional, ir, lead: needs[HORIZON].roles[0], trade: deals.length && playerDeal(deals[0]) ? comparisons[0] : null, qbs, tiers },
    needs: { ...header, needs, levels, blends, hiddenRB, future: L.future },
    trades: { ...header, comparisons, plan, recent: L.trades },
  };
}

const [file, latest, out] = process.argv.slice(2);
const read = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const D = read(file),
  S = read(latest);
// Bind only the two approved leagues and their team order. Verify the
// mapping independently of both inputs without embedding league IDs.
const ids = {};
for (const key of ['sf', '1qb']) {
  const {teams} = D.leagues.find(l => l.key === key);
  const [source] = S.leagues.filter(l => JSON.stringify(l.teams) === JSON.stringify(teams));
  ids[key] = source.id;
}
assert.equal(require('node:crypto').createHash('sha256').update(JSON.stringify(ids)).digest('hex'),
  'c62b39c7bc58dc75ad4520f5646798a61d133101387a7ed3c152d3a8ef66a893');
const curves = read(path.join(path.dirname(file), 'pick_values.json'));
const display = read(path.join(path.dirname(file), 'display.json'));
assert.equal(display.week, D.week);
assert.equal(display.built, D.built);
assert(S.leagues.every((l) => l.season === display.season));
assert.equal(S.username, 'cpdodger');
assert.equal(D.asof, S.generated.slice(0, 10));
assert.deepEqual(S.leagues.map((l) => l.id).sort(), Object.values(ids).sort());
assert.deepEqual(D.leagues.map((l) => l.key).sort(), Object.keys(ids).sort());
const meta = {
  schema: 1,
  run: S.generated,
  rosters: D.asof,
  market: D.ktc_asof,
  built: D.built,
  week: D.week,
};
const output = {};
for (const L of D.leagues) {
  const reports = build(
    L,
    S.leagues.find((l) => l.id === ids[L.key]),
    meta,
  );
  for (const [tab, payload] of Object.entries(reports)) {
    const json = JSON.stringify(payload) + '\n';
    assert(Buffer.byteLength(json) < { insights: 12000, needs: 30000, trades: 120000 }[tab]);
    output[tab + '-' + L.key + '.json'] = json;
  }
}
fs.mkdirSync(out, { recursive: true });
for (const [name, json] of Object.entries(output)) fs.writeFileSync(path.join(out, name), json);
