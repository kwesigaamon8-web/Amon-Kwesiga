const test = require('node:test');
const assert = require('node:assert/strict');
const {parseCSV, parseJSON, analyze} = require('../assets/engine.js');

test('missing counts retain prototype-like CSV column names as own fields', () => {
  const data = parseCSV('__proto__,constructor,toString,normal\n,,,yes\nvalue,,,\n');
  const result = analyze(data);
  assert.equal(Object.hasOwn(result.missing, '__proto__'), true);
  assert.equal(result.missing.__proto__, 1);
  assert.equal(result.missing.constructor, 2);
  assert.equal(result.missing.toString, 2);
  assert.equal(result.missing.normal, 1);
  assert.equal(Object.getPrototypeOf(result.missing), Object.prototype);
  assert.deepEqual(JSON.parse(JSON.stringify(result.missing)),
    JSON.parse('{"__proto__":1,"constructor":2,"toString":2,"normal":1}'));
});

test('JSON missing-field report safely preserves __proto__ column', () => {
  const data = parseJSON('[{"__proto__":""},{"__proto__":"value"},{}]');
  const result = analyze(data);
  assert.equal(Object.hasOwn(result.missing, '__proto__'), true);
  assert.equal(result.missing.__proto__, 2);
  assert.equal(result.rowCount, 3);
  assert.equal(data.items[2].__proto__, '');
});

test('absent JSON prototype-like keys never inherit object properties', () => {
  const data = parseJSON('[{"constructor":"yes","toString":"yes"},{}]');
  assert.deepEqual(data.items[1], {constructor: '', toString: ''});
  assert.deepEqual(analyze(data).missing, {constructor: 1, toString: 1});
});
