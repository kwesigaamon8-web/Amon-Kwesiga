const t=require('node:test'), assert=require('node:assert/strict'), R=require('../assets/reconcile.js');
t('matches exact cents once and isolates extra records',()=>{
 const x=R.reconcile('reference,amount\nA,10.25\nB,5.00\nC,7.00\n','reference,amount\nA,10.25\nB,6.00\nD,1.00\n');
 assert.deepEqual(x.summary,{firstRows:3,secondRows:3,matched:1,mismatches:1,ambiguous:0,firstOnly:1,secondOnly:1,invalid:0});
 assert.equal(x.rows.find(r=>r.result==='AMOUNT_MISMATCH').difference,'-1.00');
});
t('duplicate references are consumed one-to-one',()=>{
 const x=R.reconcile('ref,amount\nA,5.00\nA,5.00\n','ref,amount\nA,5.00\n');
 assert.equal(x.summary.matched,1); assert.equal(x.summary.firstOnly,1);
});
t('multiple possible unequal references remain ambiguous',()=>{
 const x=R.reconcile('ref,amount\nA,7.00\n','ref,amount\nA,1.00\nA,2.00\n');
 assert.equal(x.summary.ambiguous,1);assert.equal(x.summary.secondOnly,2);
});
t('malformed and thousands-separated amounts are flagged',()=>{
 const x=R.reconcile('reference,amount\nA,1.234\nB,"1,200"\nC,10\n','reference,amount\nA,1.23\nB,1200\nC,10.00\n');
 assert.equal(x.summary.invalid,2); assert.equal(x.summary.matched,1);
});
t('leading-zero reference IDs remain distinct',()=>{
 const x=R.reconcile('reference,amount\n001,10\n1,10\n','reference,amount\n1,10\n001,12\n');
 assert.equal(x.summary.matched,1); assert.equal(x.summary.mismatches,1);
});
t('BigInt exact cents avoids float rounding',()=>{
 assert.equal(R.fmt(R.cents('123456789012345678.90')),'123456789012345678.90');
 assert.equal(R.fmt(R.cents('-0.05')),'-0.05');
 assert.equal(R.cents('1.234'),null);
});
t('CSV export protects formula-like references',()=>{
 const x=R.reconcile('reference,amount\n=1+1,2\n','reference,amount\n=1+1,2\n');
 assert.equal(x.summary.matched,1); assert.ok(x.csv.includes("'=1+1"));
});
t('column schema errors are visible',()=>{
 assert.throws(()=>R.reconcile('id,value\nA,1\n','ref,cost\nA,1\n'),/Second CSV/);
});

t('later exact amount is reserved before earlier mismatch',()=>{
 const x=R.reconcile('ref,amount\nA,7.00\nA,5.00\n','ref,amount\nA,5.00\n');
 assert.equal(x.summary.matched,1);assert.equal(x.summary.mismatches,0);assert.equal(x.summary.firstOnly,1);
 assert.equal(x.rows[0].result,'FIRST_ONLY');assert.equal(x.rows[1].result,'MATCHED');
});
t('signed duplicate amounts reserve exact matches before differences',()=>{
 const x=R.reconcile('ref,amount\nA,9.00\nA,-5.00\nA,+2.00\n','ref,amount\nA,-5.00\nA,2.00\nA,8.00\n');
 assert.equal(x.summary.matched,2);assert.equal(x.summary.mismatches,1);
 assert.equal(x.rows[0].difference,'1.00');
});

t('empty and whitespace-only references cannot match even when amounts agree', () => {
  const x = R.reconcile(
    'ref,amount\n,10.00\n   ,25.00\nA,10.00\n',
    'ref,amount\n   ,10.00\n,30.00\nA,10.00\n',
  );
  assert.deepEqual(x.summary, {
    firstRows: 3, secondRows: 3, matched: 1, mismatches: 0,
    ambiguous: 0, firstOnly: 0, secondOnly: 0, invalid: 4,
  });
  assert.deepEqual(x.rows.map(row => row.result), [
    'INVALID_FIRST_REFERENCE', 'INVALID_FIRST_REFERENCE', 'MATCHED',
    'INVALID_SECOND_REFERENCE', 'INVALID_SECOND_REFERENCE',
  ]);
  assert.match(x.csv, /INVALID_FIRST_REFERENCE,2,,10\.00/);
  assert.match(x.csv, /INVALID_SECOND_REFERENCE,,,,2,10\.00/);
});

t('multiple unmatched first rows cannot arbitrarily consume one second row',()=>{
 for(const first of ['A,7\nA,8','A,8\nA,7']){
  const x=R.reconcile('ref,amount\n'+first+'\n','ref,amount\nA,9\n');
  assert.equal(x.summary.mismatches,0);
  assert.equal(x.summary.ambiguous,2);
  assert.equal(x.summary.secondOnly,1);
 }
});
t('exact reservations leave a unique unequal pair eligible',()=>{
 const x=R.reconcile('ref,amount\nA,7\nA,8\n','ref,amount\nA,8\nA,9\n');
 assert.equal(x.summary.matched,1);
 assert.equal(x.summary.mismatches,1);
 assert.equal(x.summary.ambiguous,0);
});
t('invalid first amount does not create matching ambiguity',()=>{
 const x=R.reconcile('ref,amount\nA,bad\nA,8\n','ref,amount\nA,9\n');
 assert.equal(x.summary.invalid,1);
 assert.equal(x.summary.mismatches,1);
});
