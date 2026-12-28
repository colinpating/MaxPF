// node fit/ktc/page/test_finder.cjs
const assert = require('node:assert/strict');
const { finderAsset, finderPrice, finderRank, finderOrder, finderSingles } = require('./finder.cjs');
const tiny = {t:[0.9999], k:1000, p:'WR'};
assert(!finderAsset(tiny));
assert(finderAsset(tiny, false, false)); // package piece
assert(finderAsset({...tiny,t:[1]}));
assert(!finderAsset({...tiny,t:[1]}, true));
const hurt = {...tiny, t:[1], s:'IR', check:'review'};
assert(!finderAsset(hurt));
assert(finderAsset({...hurt, tradeIR:true}));
assert(!finderAsset({...hurt, tradeIR:true, s:'PUP'}));
assert(!finderAsset({...hurt, tradeIR:true}, true));
const right = {...tiny,p:'PICK',generic:true,season:2029,rd:2};
assert(finderAsset(right));
assert(!finderPrice([right],[{...right}], 9000));
assert(finderPrice([right],[{...right,rd:3}], 9000)?.priceOK);
for (const [player,price,us,them,tier,reason] of [
  [{},true,1,1,0,''], [{},true,.999,1,3,'You gain less than $1'],
  [{},false,1,1,1,'Below their KTC limit'], [{},true,1,.999,1,'Partner gains less than $1'],
  [{},false,1,-1,2,'Below their KTC limit · Partner gains less than $1'],
  [{s:'IR'},true,3,3,0,''], [{s:'Out'},true,3,3,4,'Check status'], [{flag:true},true,3,3,4,'Review RB flag'],
  [{provisional:true},true,3,3,4,'Provisional projection'],
]) {
  const rank = finderRank([{},player],price,us,them,0);
  assert.deepEqual([rank.tier,rank.reason],[tier,reason]);
}
const pack = (gain, asset, price = true) => finderRank([], price, gain, 5, asset);
const rows = [pack(6,15),pack(6,20),pack(12,10,false),pack(5,40)];
assert.deepEqual(rows.sort(finderOrder).map(x => x.asset), [20,15,40,10]);
const seen = [];
finderSingles([right], [right,{...right,rd:3},{...right,k:2000}], 9000,
  (a,b,q) => seen.push([a.rd,b.rd,q.priceOK]));
assert.deepEqual(seen, [[2,3,true]]);
console.log('Shared trade rules passed');
