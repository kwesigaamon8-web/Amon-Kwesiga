// SPDX-License-Identifier: Apache-2.0
import {readFileSync} from 'node:fs';
import {assess} from './refund.mjs';
const tx={deposit:100000,returned:10000,held:15000,
  departure:'2027-01-03T05:00:00.000Z',cancelled:'2027-01-01T06:00:00.000Z'};
function explain(event,input,rules){
  const evidence=rules.map(rule=>{
    const record=JSON.parse(readFileSync(new URL('./proof/'+rule+'.cite.json',import.meta.url)));
    return {rule,bundle:record.bundleSha256};
  });
  return {event,...assess(input),evidence};
}
const first=explain('Cancellation while dispute is open',tx,['cutoff','hold']);
const settled={...tx,returned:tx.returned+first.available};
const outcomes=[
  first,
  explain('Hold remains pending',settled,['hold']),
  explain('Operator wins dispute',{...settled,held:0},['release']),
  explain('Guest wins dispute',{...settled,held:0,returned:settled.returned+settled.held},['release'])
];
console.log(JSON.stringify({booking:'B41',currency:'UGX',outcomes},null,2));
