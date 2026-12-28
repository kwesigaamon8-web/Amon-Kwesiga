import test from 'node:test';
import assert from 'node:assert/strict';
import {closeBooking} from './ledger.mjs';

const event = (ref, amount, patch = {}) => ({
  ref, amount, booking: 'Palm 17', provider: 'desk', currency: 'USD', kind: 'payment', status: 'settled', ...patch
});
const snapshot = (events, patch = {}) => ({id:'Palm 17', currency:'USD', price:10000, events, ...patch});
const close = (events, patch) => closeBooking(snapshot(events,patch));
const palm = [event('A',4000),event('B',6000),event('B',6000),event('C',1500,{kind:'refund'})];
const approved = {reduction:1500};
function* permutations(xs) {
  if (xs.length === 0) { yield []; return; }
  for (const [i, x] of xs.entries()) {
    for (const rest of permutations(xs.filter((_,j)=>i!==j))) yield [x,...rest];
  }
}
test('Palm 17 counts one copy and separates approved credit from cash',()=>{
  assert.deepEqual(close(palm,approved),{state:'balanced',currency:'USD',received:10000,refunded:1500,
    retained:8500,revisedPrice:8500,gap:0,duplicateRows:[3],pendingRows:[],pending:{payment:0,refund:0}});
});
test('Palm 17 shows an unresolved gap without a documented reduction',()=>{
  const r=close(palm);
  assert.equal(r.gap,1500);
  assert.equal(r.state,'shortfall');
});
test('all 24 Palm 17 row permutations return the same amounts',()=>{
  let runs=0;
  for (const p of permutations(palm)) {
    const r=close(p,approved);
    assert.deepEqual([r.state,r.received,r.refunded,r.gap,r.duplicateRows.length],['balanced',10000,1500,0,1]);
    runs++;
  }
  assert.equal(runs,24);
});
test('Bay 22 holds the pending balance, including a duplicate',()=>{
  const booking='Bay 22';
  const pending=event('B',7000,{booking,status:'pending'});
  const r=close([event('A',3000,{booking}),pending,pending],{id:booking});
  assert.deepEqual([r.state,r.retained,r.gap,r.pending.payment,r.pendingRows,r.duplicateRows],
    ['hold',3000,7000,7000,[2],[3]]);
});
test('a pending refund holds an otherwise balanced case',()=>{
  const r=close([event('P',10000),event('R',1000,{status:'pending',kind:'refund'})]);
  assert.deepEqual([r.state,r.gap,r.pending.refund,r.refunded],['hold',0,1000,0]);
});
test('Hill 08 conflicts withhold all totals regardless of order',()=>{
  const booking='Hill 08';
  for (const p of permutations([event('A4',4000,{booking}),event('A4',4500,{booking})])) {
    assert.deepEqual(close(p,{id:booking}),{state:'review',reason:'conflicting reference',rows:[1,2]});
  }
});
test('equal amounts on distinct references both count',()=>assert.equal(close([event('A',5000),event('B',5000)]).received,10000));
test('provider distinguishes otherwise identical identifiers',()=>assert.equal(close([event('A',5000),event('A',5000,{provider:'bank'})]).received,10000));
test('identifiers containing separators stay distinct',()=>assert.equal(close([event('a:b',4000,{provider:'x'}),event('b',6000,{provider:'x:a'})]).received,10000));
test('surplus has a negative gap',()=>assert.equal(close([event('A',12000)]).gap,-2000));
test('no payments yields the entire shortfall',()=>assert.equal(close([]).gap,10000));
test('duplicate refunds are counted once',()=>assert.equal(close([...palm,palm[3]]).refunded,1500));
for (const [name,events,terms] of [
  ['changed status',[event('A',1),event('A',1,{status:'pending'})]],
  ['changed event kind',[event('A',1),event('A',1,{kind:'refund'})]],
  ['missing reference',[event('',100)]],['padded provider',[event('X',5,{provider:' a '})]],
  ['different booking',[event('A',100,{booking:'Other'})]],['mixed currency',[event('A',300,{currency:'EUR'})]],
  ['refund larger than receipts',[event('R',1100,{kind:'refund'}),event('A',1000)]],
  ['negative amount',[event('A',-1)]],['fractional minor unit',[event('A',1.5)]],['zero event',[event('B',0)]],
  ['unknown event',[event('A',1,{kind:'other'})]],['unrecognized status',[event('A',1,{status:'sent'})]],
  ['missing events',null],['invalid price',[],{price:NaN}],['excess reduction',[],{reduction:11000}],
  ['total overflow',[event('A',Number.MAX_SAFE_INTEGER),event('B',1)]]
]) test(name+' requires review with no subtotal',()=>{
  const result=close(events,terms);
  assert.equal(result.state,'review');
  assert.deepEqual(Object.keys(result).sort(),['reason','rows','state']);
});
