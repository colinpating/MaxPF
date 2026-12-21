// Probabilities over the draft after a projected season. Fit to real playoff
// finishes and the non-playoff MaxPF order, never to today's KTC quotes.
const mean = a => a.reduce((s, v) => s + v, 0) / a.length;
const sd = a => {
  const m = mean(a);
  return Math.sqrt(mean(a.map(v => (v - m) ** 2)));
};
function strength(scores, first) {
  const m = mean(scores), scale = Math.max(sd(scores), sd(first));
  return scores.map(v => scale ? (v - m) / scale : 0);
}
function probabilities(z, tilt, winnerFirst) {
  if (z.length !== 12 || typeof winnerFirst !== 'boolean') throw Error('Check playoff rules');
  // Finish increases with strength. Fifth beats sixth but drafts earlier
  // when the 5th-place game is an incentive game.
  const order = z.map((_, i) => i + 1);
  if (winnerFirst) [order[6], order[7]] = [8, 7];
  const scale = sd(order);
  const p = z.map(x => order.map(s => Math.exp(tilt * x * (s - 6.5) / scale)));
  // Entropy balancing. One slot per original roster, one team per slot.
  for (let n = 0; n < 200; n++) {
    for (const row of p) {
      const total = row.reduce((s, v) => s + v, 0);
      for (let j = 0; j < row.length; j++) row[j] /= total;
    }
    const sums = p[0].map((_, j) => p.reduce((s, row) => s + row[j], 0));
    if (sums.every(s => Math.abs(s - 1) < 1e-10)) return p;
    for (const row of p) for (let j = 0; j < row.length; j++) row[j] /= sums[j];
  }
  throw Error('Unbalanced future draft');
}
module.exports = {strength, probabilities};

// One view of all future drafts, calculated in chronological order. Each row
// contains the original team's expected slot and five arrays of discounted
// rookie contributions from entry. Keep these out of the asset inventory.
function futureDrafts(L, season, curve, tilt = 0.25) {
  const { windowValue } = require('../page/lineup.cjs');
  const n = L.teams.length, years = L.years, rounds = season.draft_rounds;
  if (season.playoff_teams !== 6 || n !== 12 || curve.length !== rounds*n ||
      curve.some(t => t.length !== 5 || !t.every(x => Number.isFinite(x) && x >= 0)))
    throw Error('Check format and generic class before projecting lineups');
  const future = [], league = {...L, future};
  const rosters = L.teams.map((_, i) => L.players.filter(p => p.o === i));
  const scores = h => rosters.map((r, i) => windowValue(league, r, h, null, i) * (1 + L.disc)**h);
  const first = scores(0);
  const round = v => Math.round(v*1e5)/1e5;
  for (let lag=2; lag<years.length; lag++) {
    const z = strength(scores(lag-1), first);
    const odds = probabilities(z, tilt, season.fifth_winner_first);
    const rows = odds.map(row => {
      const slot = Math.round(100 * row.reduce((s,p,j) => s + p*(j+1), 0))/100;
      const payments = Array.from({length:rounds}, (_, r) =>
        years.slice(lag).map((_, age) => {
          const value = row.reduce((s,p,j) => s + p*curve[r*n+j][age], 0);
          return round(value / (1 + L.disc)**(lag+age));
        }));
      return [slot, ...payments];
    });
    future.push(rows);
  }
  return future;
}
module.exports.futureDrafts = futureDrafts;
