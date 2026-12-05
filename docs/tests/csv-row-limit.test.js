const test = require('node:test');
const assert = require('node:assert/strict');
const {parseCSV} = require('../assets/engine.js');

test('CSV accepts exactly 30000 records with or without a final newline', () => {
  const csv = 'ref,amount\n' + Array(30000).fill('A,1').join('\n');
  for (const ending of ['', '\n', '\r\n']) {
    assert.equal(parseCSV(csv + ending).items.length, 30000);
  }
});

test('CSV rejects record 30001 regardless of the final newline', () => {
  const csv = 'ref,amount\n' + Array(30001).fill('A,1').join('\n');
  for (const ending of ['', '\n', '\r\n']) {
    assert.throws(() => parseCSV(csv + ending), /30,000-row limit/);
  }
});

test('quoted newlines count as field contents, not extra records', () => {
  const csv = 'ref,amount\n' + Array(30000).fill('"A\nB",1').join('\n');
  const parsed = parseCSV(csv);
  assert.equal(parsed.items.length, 30000);
  assert.equal(parsed.items[29999].ref, 'A\nB');
});
