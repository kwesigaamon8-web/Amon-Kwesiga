const test = require('node:test');
const assert = require('node:assert/strict');
const {parseCSV, MAX_BYTES} = require('../assets/engine.js');

test('a leading UTF-8 BOM permits quoted and unquoted headers', () => {
  for (const header of ['id,value', '"id",value', '"record,id",value']) {
    const input = header + '\r\n001,yes\r\n';
    assert.deepEqual(parseCSV('\uFEFF' + input), parseCSV(input));
  }
});

test('BOM handling preserves data characters and CSV syntax validation', () => {
  assert.equal(parseCSV('\uFEFF"id"\n"\uFEFFvalue"').items[0].id, '\uFEFFvalue');
  assert.throws(() => parseCSV('\uFEFF"id"oops\nvalue'), /Unexpected text after quoted field/);
  assert.throws(() => parseCSV('\uFEFF""\nvalue'), /headers must not be empty/);
});

test('the original BOM bytes count toward the input size cap', () => {
  const prefix = '\uFEFF"id"\n';
  const atLimit = prefix + 'x'.repeat(MAX_BYTES - Buffer.byteLength(prefix));
  assert.equal(Buffer.byteLength(atLimit), MAX_BYTES);
  assert.equal(parseCSV(atLimit).items.length, 1);
  assert.throws(() => parseCSV(atLimit + 'x'), /5 MB/);
});
