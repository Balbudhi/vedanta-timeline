#!/usr/bin/env node
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../assets/sahasranama.js'), 'utf8');
const context = {window:{}};
vm.runInNewContext(source.replace('window.SahasranamaReader = { render };',
  'window.SahasranamaReader = { render, readingVerse };'), context);
const pick = context.window.SahasranamaReader.readingVerse;
assert.match(source, /<article class="verse vsn-verse"[^>]*data-stanza-number="\$\{stanza.number\}"/,
  'the actual observed verse must carry the stanza identity used by the range handler');
let reads = 0;
const verses = Array.from({length:107}, (_, i) => ({
  i, offsetTop:0, // Deliberately useless: nested offset parents are not the viewport.
  getBoundingClientRect() {reads++;return {top:i * 150 - 9000};}
}));
for (let i = 0; i < verses.length; i++) {
  reads = 0;
  assert.equal(pick(verses, i * 150 - 9000), verses[i]);
  assert.equal(pick(verses, i * 150 - 9000 + 149), verses[i]);
  assert.ok(reads <= 14, 'two lookups must be logarithmic, not a full scroll-time scan');
}
assert.equal(pick(verses,-9001),null);
assert.equal(pick([],100),null);
assert.match(source, /addEventListener\("resize", scheduleSync/);
assert.match(source, /new ResizeObserver\(scheduleSync\)/);
console.log('Reading range: all 107 boundaries, shifted viewport coordinates, and resize scheduling pass.');
