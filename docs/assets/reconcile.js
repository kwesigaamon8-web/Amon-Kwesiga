/* B1/B2: original no-upload, exact-cents two-file matching */
(function (root, factory) {
  const engine = typeof module === 'object' && module.exports ? require('./engine.js') : root.StudioTools;
  const api = factory(engine);
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.StudioReconcile = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function (tools) {
  'use strict';
  function field(fields, names, which) {
    const found = names.map(n => fields.find(f => f.toLowerCase() === n)).find(Boolean);
    if (!found) throw new Error(which + ' requires reference and amount columns.');
    return found;
  }
  function cents(raw) {
    const s = String(raw == null ? '' : raw).trim();
    if (!/^[+-]?\d+(?:\.\d{1,2})?$/.test(s)) return null;
    const negative = s.startsWith('-');
    const pair = s.replace(/^[+-]/,'').split('.');
    const n = BigInt(pair[0]) * 100n + BigInt(((pair[1] || '') + '00').slice(0,2));
    return negative ? -n : n;
  }
  function fmt(c) {
    const neg = c < 0n, n = neg ? -c : c;
    return (neg ? '-' : '') + (n / 100n) + '.' + String(n % 100n).padStart(2,'0');
  }
  function reconcile(firstCsv, secondCsv) {
    const a = tools.parseCSV(firstCsv), b = tools.parseCSV(secondCsv);
    const refs=['reference','ref','invoice_id','transaction_id','id'], amts=['amount','total','value'];
    const aRef=field(a.fields,refs,'First CSV'), aAmt=field(a.fields,amts,'First CSV');
    const bRef=field(b.fields,refs,'Second CSV'), bAmt=field(b.fields,amts,'Second CSV');
    const ledger=b.items.map((r,i)=>({
      row:i+2, ref:String(r[bRef]).trim(), amount:String(r[bAmt]).trim(),
      parsed:cents(r[bAmt]), used:false
    }));
    const lookup=new Map();
    for (const entry of ledger) {
      if (!entry.ref) continue;
      if (!lookup.has(entry.ref)) lookup.set(entry.ref,[]);
      lookup.get(entry.ref).push(entry);
    }
    const rows=[], totals={};
    function add(status,x,y,diff) {
      totals[status]=(totals[status]||0)+1;
      rows.push({
        result:status, first_csv_row:x?String(x.row):'',
        reference:x?x.ref:y.ref, first_amount:x?x.amount:'',
        second_csv_row:y?String(y.row):'',
        second_amount:y?y.amount:'',
        difference:diff===null?'':fmt(diff)
      });
    }
    // Reserve exact matches across the whole first file before allocating any mismatch.
    // This prevents an earlier unequal amount from consuming a later exact match.
    const first=a.items.map((r,i)=>({row:i+2,ref:String(r[aRef]).trim(),
      amount:String(r[aAmt]).trim(),parsed:cents(r[aAmt])}));
    const exactMatches=new Map();
    for(const x of first){
      if(x.parsed===null || !x.ref)continue;
      const y=(lookup.get(x.ref)||[]).find(y=>!y.used&&y.parsed===x.parsed);
      if(y){y.used=true;exactMatches.set(x.row,y);}
    }
    // An unequal match is defensible only if both unmatched sides are unique.
    // Count all valid, unmatched first rows before consuming second rows.
    const remainingFirst=new Map();
    for(const x of first){
      if(x.parsed===null || !x.ref || exactMatches.has(x.row))continue;
      remainingFirst.set(x.ref,(remainingFirst.get(x.ref)||0)+1);
    }
    for(const x of first) {
      if(x.parsed===null){add('INVALID_FIRST_AMOUNT',x,null,null);continue;}
      if(!x.ref){add('INVALID_FIRST_REFERENCE',x,null,null);continue;}
      const exact=exactMatches.get(x.row);
      if(exact){add('MATCHED',x,exact,0n);continue;}
      const candidates=(lookup.get(x.ref)||[]).filter(y=>!y.used&&y.parsed!==null);
      if(candidates.length===1 && remainingFirst.get(x.ref)===1){
        const y=candidates[0];y.used=true;
        add('AMOUNT_MISMATCH',x,y,x.parsed-y.parsed);
      }
      else if(candidates.length>0)add('AMBIGUOUS_REFERENCE',x,null,null);
      else add('FIRST_ONLY',x,null,null);
    }
    for(const y of ledger) {
      if(y.used)continue;
      if(y.parsed===null)add('INVALID_SECOND_AMOUNT',null,y,null);
      else if(!y.ref)add('INVALID_SECOND_REFERENCE',null,y,null);
      else add('SECOND_ONLY',null,y,null);
    }
    const fields=['result','first_csv_row','reference','first_amount','second_csv_row','second_amount','difference'];
    return {
      summary:{firstRows:a.items.length,secondRows:b.items.length,
        matched:totals.MATCHED||0,mismatches:totals.AMOUNT_MISMATCH||0,
        ambiguous:totals.AMBIGUOUS_REFERENCE||0,firstOnly:totals.FIRST_ONLY||0,
        secondOnly:totals.SECOND_ONLY||0,
        invalid:(totals.INVALID_FIRST_AMOUNT||0)+(totals.INVALID_SECOND_AMOUNT||0)+
          (totals.INVALID_FIRST_REFERENCE||0)+(totals.INVALID_SECOND_REFERENCE||0)},
      rows,csv:tools.toCSV({fields,items:rows}),
      caveat:'Exact case-sensitive one-to-one matches require nonempty references and same-sign two-decimal amounts; no bank integration, fuzzy matching or audit opinion.'
    };
  }
  return {reconcile,cents,fmt};
});
