const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');

const page = readFileSync(join(__dirname, '../join.html'), 'utf8');
const section = page.match(/<section id="kiswahili" lang="sw"[^>]*>([\s\S]*?)<\/section>/)?.[1] || '';

test('the English and Kiswahili introductions link to each other and use the same opt-in form', () => {
  assert.match(page, /href="#kiswahili" lang="sw">Kiswahili<\/a>/);
  assert.match(page, /<main[^>]+id="welcome">/);
  assert.match(section, /href="#welcome" lang="en">/);
  assert.match(section, /href="https:\/\/github\.com\/kwesigaamon8-web\/Amon-Kwesiga\/issues\/new\?template=collaborator-join\.yml"/);
  assert.match(section, /href="https:\/\/github\.com\/kwesigaamon8-web\/Amon-Kwesiga\/issues\/32"/);
});

test('the translation preserves collaboration, custody and payment restrictions', () => {
  for (const term of [
    'Hakuna ahadi ya mshahara',
    'hauhakikishi kuwa kuna wahudumu saa zote',
    'hakuthibitishi kuajiriwa',
    'Usichimbe Bitcoin kwenye huduma za bure za upangishaji',
    'Zawadi za uchimbaji zinabaki kwa mwendeshaji isipokuwa akubali wazi mapema',
    'Mchango wa hiari hutumia BTC kwenye mtandao mkuu wa Bitcoin pekee',
    'Kwa B1 pekee, USDC asilia ya Circle kwenye mtandao mkuu wa Base inatumika kwa kazi iliyokubaliwa tu',
  ]) {
    assert.ok(section.includes(term), term);
  }
  assert.match(section, /href="payment\.html"/);
  assert.doesNotMatch(section, /<script\b|<form\b|href="bitcoin:/i);
});
