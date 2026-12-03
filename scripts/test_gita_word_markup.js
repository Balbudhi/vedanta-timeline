#!/usr/bin/env node
/* Pure markup regression; actual keyboard/card behavior is checked in-browser. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
let card;
const context = {window: {scrollX: 0, scrollY: 0, innerHeight: 844}, document: {
  addEventListener() {}, documentElement: {clientWidth: 390}, body: {appendChild() {}}, querySelectorAll() {return [];},
  createElement() { card = {style: {}, setAttribute() {}, addEventListener() {}, getClientRects() {return [];}, matches() {return false;}, contains(target) {return target === this;}, querySelectorAll() {return [];},
    getBoundingClientRect() {return {width: 300, height: 300};}}; return card; }
}};
const source = fs.readFileSync(path.join(__dirname, "../assets/gita.js"), "utf8");
assert.doesNotMatch(source, /CASE_SENSE|caseSense/, "case alone must not invent a contextual meaning");
// Test-only access to the actual shared formatter; no production export added.
vm.runInNewContext(source.replace('window.GitaReader = {',
  'window.cardTest = {wordCardHtml, showGroupCard, dismissReaderOverlay, dismissCardsOnScroll}; window.GitaReader = {'), context);
const words = [{i: 0, iast: "oṃ", deva: "ॐ", gloss: "Om"}];
const reader = context.window.GitaReader;
const segments = [{text: "ॐ", word_indices: [0]}, {text: " ।", word_indices: []}];
const block = reader.interactiveBlock(words, "{0:Om}.", null, "ॐ ।", "test-deva", segments);
assert.match(block, /class="we" data-wi="0" tabindex="0" role="button">Om<\/span>/);
assert.doesNotMatch(block, /data-wi=""/);
const inline = reader.interactiveInline(words, "ॐ ।", segments, "sa-Deva");
assert.doesNotMatch(inline, /data-wi=""/);
assert.match(inline, /<\/span> ।<\/span>$/);
const particle = {iast: "api", gloss: "also; even", parts: [{form:"api",gloss:"also; even"}],
  stem:"api", affix:"none (avyaya)", morph:"indeclinable particle"};
const particleHtml = context.window.cardTest.wordCardHtml(particle);
assert.doesNotMatch(particleHtml, /wc-parts|wc-gram-stem|wc-gram-affix/);
assert.match(particleHtml, /indeclinable particle/);
const detailed = {iast:"testam",gloss:"test meaning",parts:[{form:"√test",gloss:"test root"},{form:"am",gloss:"ending"}],
  root:"√test",rootGloss:"test root",stem:"testa",affix:"am",morph:"accusative singular",
  karaka:"explicit syntax",compound:{type:"test compound",vigraha:"explicit expansion"},
  note:"source evidence note",glossaryKey:"test-glossary"};
const detailedHtml = context.window.cardTest.wordCardHtml(detailed);
assert.doesNotMatch(detailedHtml, /class="wc-root"/);
const anchor = {textContent:"combined source",dataset:{groupGloss:"cohesive meaning"}, closest() {return null;}, getClientRects() {return [];},
  getBoundingClientRect() {return {left:20,top:400,bottom:430,width:80};}};
context.window.cardTest.showGroupCard(anchor,[particle,detailed]);
assert.ok(card.innerHTML.includes(detailedHtml), "group card must retain identical compound, syntax, source and glossary details");
context.window.cardTest.dismissCardsOnScroll({target:card});
assert.equal(card.hidden, false, "scrolling a long card must not dismiss it");
assert.match(source, /addEventListener\("keydown", dismissReaderOverlay, true\)/,
  "reader overlay Escape must run before host bubble shortcuts");
let consumed = 0;
const escape = {key:"Escape", preventDefault() {consumed++;}, stopImmediatePropagation() {consumed++;}};
context.window.cardTest.dismissReaderOverlay(escape);
assert.equal(consumed, 2, "Escape closes the word card without reaching host navigation");
assert.equal(card.hidden, true);
context.window.cardTest.dismissReaderOverlay(escape);
assert.equal(consumed, 2, "without an overlay, Escape remains available to the host");
context.window.cardTest.showGroupCard(anchor,[particle,detailed]);
context.window.cardTest.dismissCardsOnScroll({target:{}});
assert.equal(card.hidden, true, "page scrolling dismisses the card");
console.log("Word markup: focusable English; punctuation has no empty tab stops.");
