const test = require('node:test');
const assert = require('node:assert/strict');
const {parseCSV, parseJSON, MAX_BYTES} = require('../assets/engine.js');

test('CSV byte cap counts UTF-8 bytes rather than characters', () => {
  const prefix = 'value\n';
  const csv = prefix + 'é'.repeat((MAX_BYTES - prefix.length) / 2);
  assert.equal(Buffer.byteLength(csv), MAX_BYTES);
  assert.equal(parseCSV(csv).items.length, 1);
  assert.throws(() => parseCSV(csv + 'x'), /5 MB/);
});

test('JSON byte cap accepts the boundary and rejects one extra byte', () => {
  const prefix = '[{"value":"', suffix = '"}]';
  const json = prefix + 'x'.repeat(MAX_BYTES-prefix.length-suffix.length) + suffix;
  assert.equal(Buffer.byteLength(json), MAX_BYTES);
  assert.equal(parseJSON(json).items.length, 1);
  assert.throws(() => parseJSON(json + ' '), /5 MB/);
});

test('CSV and JSON column caps allow 100 and reject 101 distinct names', () => {
  for (const n of [100, 101]) {
    const names = Array.from({length:n}, (_,i)=>'col'+i);
    const csv = names.join(',')+'\n'+names.map(()=> 'x').join(',');
    const json = JSON.stringify([Object.fromEntries(names.map(k=>[k,'x']))]);
    if (n===100) {
      assert.equal(parseCSV(csv).fields.length, 100);
      assert.equal(parseJSON(json).fields.length, 100);
    } else {
      assert.throws(()=>parseCSV(csv), /100/);
      assert.throws(()=>parseJSON(json), /100/);
    }
  }
});
