const test = require('node:test');
const assert = require('node:assert/strict');
const tools = require('../assets/engine.js');

test('quoted empty single-column records survive each line ending and EOF', () => {
  for (const ending of ['', '\n', '\r\n', '\r']) {
    assert.deepEqual(tools.parseCSV('name\n""' + ending).items, [{ name: '' }]);
  }
  assert.deepEqual(tools.parseCSV('name\n\n""\n\n""\n').items, [{name:''}, {name:''}]);
});

test('single-column JSON conversion preserves empty, null and nonempty records', () => {
  const data = tools.parseJSON('[{"name":""},{"name":null},{"name":"x"},{"name":""}]');
  const csv = tools.toCSV(data);
  assert.equal(csv, 'name\r\n""\r\n""\r\nx\r\n""\r\n');
  assert.deepEqual(tools.parseCSV(csv), data);
});

test('quoted empty records count toward the CSV row limit', () => {
  assert.equal(tools.parseCSV('name\n' + '""\n'.repeat(30000)).items.length, 30000);
  assert.throws(() => tools.parseCSV('name\n' + '""\n'.repeat(30000) + '""'), /30,000-row/);
});

test('blank physical lines remain ignorable and empty headers remain invalid', () => {
  assert.deepEqual(tools.parseCSV('name\n\n\n').items, []);
  assert.throws(() => tools.parseCSV('""\nvalue'), /headers must not be empty/);
  const data = tools.parseCSV('first,second\n,\n');
  assert.deepEqual(tools.parseCSV(tools.toCSV(data)), data);
});
