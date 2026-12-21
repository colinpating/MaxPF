// Parameterize the production lineup window with each original draft curve.
// No manager or player identifiers cross this pipe.
const {futureDrafts} = require('../../ktc/futures/slots.cjs');
const {teamValue} = require('../../ktc/page/lineup.cjs');
const rl = require('readline').createInterface({input:process.stdin});
rl.on('line', line => {
  const {lineup, rows, yr, curve, tilt} = JSON.parse(line);
  const L = {lineup, players:rows.flat(), teams:rows.map((_,i)=>i),
    disc:0.08, years:[0,1,2,3,4].map(i=>yr+i)};
  L.future = futureDrafts(L, {draft_rounds:curve.length/12, playoff_teams:6,
    fifth_winner_first:true}, curve, tilt);
  const before=rows.map((row,i)=>L.years.reduce((s,_,h)=>s+teamValue(L,row,h,null,i)*37,0));
  console.log(JSON.stringify({future:L.future,before}));
});
