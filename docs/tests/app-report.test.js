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

function deferredFile(name = 'slow.json') {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { file: { name, size: 10, text: () => promise }, resolve, reject };
}
function selectFile(el, file) {
  return el('#file-input').handlers.change({ target: { files: file ? [file] : [] } });
}

test('file selection immediately invalidates the old download', async () => {
  const { el, blobs } = app();
  el('#load-sample').click();
  const pending = deferredFile();
  const done = selectFile(el, pending.file);
  const disabledWhileLoading = el('#download').disabled;
  el('#download').click();
  pending.resolve('[{"id":"new"}]');
  await done;
  assert.equal(disabledWhileLoading, true);
  assert.equal(blobs.length, 0);
});

test('last selected file wins when reads finish in reverse order', async () => {
  const { el } = app();
  const first = deferredFile('first.json'), second = deferredFile('second.csv');
  const a = selectFile(el, first.file), b = selectFile(el, second.file);
  second.resolve('id\nsecond'); await b;
  first.resolve('[{"id":"first"}]'); await a;
  assert.equal(el('#data-input').value, 'id\nsecond');
  assert.equal(el('#source-format').value, 'csv');
});

for (const action of ['clear', 'edit', 'sample', 'format']) {
  test(`pending file cannot overwrite a later ${action}`, async () => {
    const { el } = app();
    const pending = deferredFile();
    const done = selectFile(el, pending.file);
    if (action === 'clear') el('#clear-data').click();
    if (action === 'sample') el('#load-sample').click();
    if (action === 'edit') { el('#data-input').value = 'manual'; el('#data-input').handlers.input(); }
    if (action === 'format') { el('#source-format').value = 'csv'; el('#source-format').handlers.change(); }
    const before = [el('#data-input').value, el('#source-format').value, el('#result').textContent];
    pending.resolve('[{"id":"stale"}]'); await done;
    assert.deepEqual([el('#data-input').value, el('#source-format').value, el('#result').textContent], before);
  });
}

test('read failure is handled without retaining a downloadable report', async () => {
  const { el, blobs } = app();
  el('#load-sample').click();
  await selectFile(el, { name: 'bad.csv', size: 1, text: async () => { throw Error('private path'); } });
  assert.equal(el('#download').disabled, true);
  assert.equal(el('#tool-status').className, 'notice notice-error');
  assert.equal(el('#tool-status').textContent, 'The selected file could not be read. Please try again.');
  el('#download').click(); assert.equal(blobs.length, 0);
});

test('stale read failure does not replace a newer successful input', async () => {
  const { el } = app();
  const first = deferredFile();
  const done = selectFile(el, first.file);
  // Attach rejection handling immediately so the pre-fix defect is reported deterministically.
  const outcome = done.then(() => null, error => error);
  await selectFile(el, { name: 'good.csv', size: 5, text: async () => 'id\nnew' });
  el('#tool-mode').value = 'audit'; el('#run-check').click();
  const before = el('#tool-status').textContent;
  first.reject(Error('stale'));
  assert.equal(await outcome, null);
  assert.equal(el('#tool-status').textContent, before);
  assert.equal(el('#download').disabled, false);
});

for (const selector of ['#key-field', '#amount-field']) {
  test(`explicit None for ${selector} survives checks and exports`, async () => {
    const { el, blobs } = app();
    el('#load-sample').click();
    assert.notEqual(el(selector).value, '');
    el(selector).value = '';
    el(selector).handlers.change();
    el('#run-check').click();
    el('#run-check').click();
    assert.equal(el(selector).value, '');
    el('#download').click();
    const report = JSON.parse(await blobs[0].text());
    if (selector === '#key-field') assert.equal(report.duplicateCount, 0);
    else {
      assert.equal(report.amountField, null);
      assert.ok(el('#result').textContent.includes('No numeric total requested.'));
    }
    // Sample loading explicitly restores automatic selection.
    el('#load-sample').click();
    assert.notEqual(el(selector).value, '');
  });
}
