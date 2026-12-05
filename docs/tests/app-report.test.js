// Handler integration tests with a minimal DOM double; not browser rendering tests.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const tools = require('../assets/engine.js');

function app() {
  const elements = new Map();
  const blobs = [];
  const anchors = [];
  function element() {
    return { value: '', textContent: '', disabled: true, hidden: true,
      handlers: {}, options: [],
      addEventListener(name, callback) { this.handlers[name] = callback; },
      replaceChildren(...options) { this.options = options; this.value = options[0]?.value || ''; },
      add(option) { this.options.push(option); },
      click() { this.handlers.click?.(); }, remove() {} };
  }
  const document = {
    querySelector(selector) {
      if (!elements.has(selector)) elements.set(selector, element());
      return elements.get(selector);
    },
    createElement(tag) { assert.equal(tag, 'a'); const a = element(); anchors.push(a); return a; },
    body: { append() {} }
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../assets/app.js'), 'utf8'), {
    window: { StudioTools: tools }, document, Blob,
    Option: function(text, value) { this.text = text; this.value = value; },
    URL: { createObjectURL(blob) { blobs.push(blob); return 'blob:local-test'; }, revokeObjectURL() {} },
    setTimeout(callback) { callback(); }
  });
  return { el: s => document.querySelector(s), blobs, anchors };
}

test('oversized file selection invalidates the previous report without reading the file', async () => {
  const { el, blobs } = app();
  el('#load-sample').click();
  assert.equal(el('#download').disabled, false);
  let read = false;
  await el('#file-input').handlers.change({ target: { files: [{
    size: tools.MAX_BYTES + 1, name: 'too-large.csv',
    text() { read = true; return Promise.resolve('id\nnew'); }
  }] } });
  assert.equal(read, false);
  assert.equal(el('#download').disabled, true);
  el('#download').click();
  assert.equal(blobs.length, 0);
});

for (const selector of ['#source-format', '#key-field', '#amount-field']) {
  test(`changing ${selector} invalidates the previous report`, () => {
    const { el, blobs } = app();
    el('#load-sample').click();
    assert.equal(el('#download').disabled, false);
    el(selector).handlers.change?.();
    assert.equal(el('#download').disabled, true);
    el('#download').click();
    assert.equal(blobs.length, 0);
  });
}

for (const [format, source, expected] of [
  ['csv', '__proto__,constructor,toString,normal\n,,,yes\nvalue,,,',
    { ['__proto__']: 1, constructor: 2, toString: 2, normal: 1 }],
  ['json', '[{"__proto__":""},{"__proto__":"value"},{}]', { ['__proto__']: 2 }],
  ['json', '[{"constructor":"yes","toString":"yes"},{}]', { constructor: 1, toString: 1 }]
]) {
  test(`UI handler preserves ${format} missing counts for ${Object.keys(expected).join(', ')}`, async () => {
    const { el, blobs, anchors } = app();
    el('#source-format').value = format;
    el('#tool-mode').value = 'audit';
    el('#data-input').value = source;
    el('#run-check').click();
    assert.equal(el('#download').disabled, false);
    for (const [field, count] of Object.entries(expected)) {
      assert.ok(el('#result').textContent.split('\n').includes(`  ${field}: ${count}`));
    }
    el('#download').click();
    assert.equal(anchors[0].download, 'b1b2-quality-report.json');
    assert.equal(blobs[0].type, 'application/json');
    assert.deepEqual(JSON.parse(await blobs[0].text()).missing, expected);
    // A subsequent parse error must clear both the UI and the internal download payload.
    el('#source-format').value = 'json';
    el('#data-input').value = '{broken';
    el('#run-check').click();
    assert.equal(el('#download').disabled, true);
    assert.equal(el('#tool-status').className, 'notice notice-error');
    el('#download').click();
    assert.equal(blobs.length, 1);
  });
}
