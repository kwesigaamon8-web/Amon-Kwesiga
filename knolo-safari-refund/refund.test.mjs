import { test } from 'node:test';
import assert from 'node:assert/strict';
import { assess } from './refund.mjs';

const base = { deposit: 100000, returned: 10000, held: 15000,
  departure: '2027-01-03T05:00:00.000Z', cancelled: '2027-01-01T06:00:00.000Z' };
for (const [ms,fee,available,review] of [
  [172800001,0,75000,false], [172800000,0,75000,false], [172799999,20000,55000,false],
  [0,20000,55000,false], [-1,100000,0,true]
]) {
  test('millisecond boundary '+ms, () => {
    const cancelled = new Date(Date.parse(base.departure)-ms).toISOString();
    assert.deepEqual(assess({...base,cancelled}), {fee,available,review});
  });
}
test('the same hold is never released twice', () => {
  const first = assess(base);
  assert.equal(first.available,55000);
  const after = {...base,returned:base.returned+first.available};
  assert.equal(assess(after).available,0);
  const won = {...after,held:0};
  assert.equal(assess(won).available,15000);
  assert.equal(assess({...won,returned:won.returned+15000}).available,0);
  assert.equal(assess({...after,held:0,returned:after.returned+base.held}).available,0);
});
test('fee never exceeds the deposit', () =>
  assert.deepEqual(assess({...base,deposit:3000,held:0,returned:0}),{fee:3000,available:0,review:false}));
for (const change of [{held:90001},{returned:-1},{held:1.5},{deposit:NaN},{held:undefined},
  {deposit:Number.MAX_SAFE_INTEGER+1},{cancelled:'2027-02-29T01:00:00.000Z'},{departure:'2027-01-03'}])
  test('reject '+Object.keys(change)[0]+' '+String(Object.values(change)[0]), () =>
    assert.throws(() => assess({...base,...change}), RangeError));

test('conservation before and after a dispute in 2448 scenarios', () => {
  let count=0;
  for (const cancelled of ['2027-01-01T05:00:00.000Z',base.cancelled,'2027-01-03T05:00:00.001Z']) {
    for (let deposit=0; deposit<=75000; deposit+=5000) {
      for (let returned=0; returned<=deposit; returned+=5000) {
        for (let held=0; held<=deposit-returned; held+=5000) {
          count++;
          const tx={...base,deposit,returned,held,cancelled};
          const {fee,available,review}=assess(tx);
          assert.equal(review,fee+returned+held>deposit);
          if (review) { assert.equal(available,0); continue; }
          assert.equal(available+returned+held+fee,deposit);
          const settled={...tx,returned:returned+available};
          assert.equal(assess(settled).available,0);
          assert.equal(assess({...settled,held:0}).available,held);
          assert.equal(assess({...settled,returned:settled.returned+held,held:0}).available,0);
        }
      }
    }
  }
  assert.equal(count,2448);
});
