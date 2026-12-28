// Trace four synthetic decisions to specific verified rule lookups.
import {closeBooking} from './ledger.mjs';
import assert from 'node:assert/strict';

export function showCases(citations) {
  const payment = (ref, amount, patch = {}) => ({provider:'desk',ref,amount,kind:'payment',status:'settled',...patch});
  const palm = [payment('A',4000),payment('B',6000),payment('B',6000),payment('C',1500,{kind:'refund'})];
  function decision(id, rows, reduction, expected, rules) {
    const events = rows.map(e=>({...e,booking:id,currency:'USD'}));
    const result = closeBooking({id,currency:'USD',price:10000,reduction,events});
    for (const [key,value] of Object.entries(expected)) assert.deepEqual(result[key],value);
    console.log(JSON.stringify({
      id, reduction, result,
      ruleLookups: rules.map(rule=>{
        const proof=citations.get(rule);
        assert.ok(proof);
        return {rule,...proof};
      })
    },null,2));
  }
  decision('Palm 17',palm,1500,{state:'balanced',gap:0,retained:8500,duplicateRows:[3]},['duplicate-check','refund-policy']);
  decision('Palm 17',palm,0,{state:'shortfall',gap:1500,retained:8500},['duplicate-check','refund-policy']);
  decision('Bay 22',[payment('A',3000),payment('B',7000,{status:'pending'})],0,
    {state:'hold',gap:7000,pendingRows:[2]},['partial-settlement']);
  decision('Hill 08',[payment('A4',4000),payment('A4',4500)],0,
    {state:'review',reason:'conflicting reference',rows:[1,2]},['conflict-review']);
}
