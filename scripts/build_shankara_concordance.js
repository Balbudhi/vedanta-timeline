"use strict";
// Index attested spelling matches only. Never transfer a gloss, parse or
// Sanskrit segmentation from one context to another.
const fs = require("node:fs");
const path = require("node:path");
const dir = path.resolve(__dirname, "..");
const filename = path.join(dir,"data/articles/passages/shankara-concordance.json");
const {parts} = require("../data/articles/source/shankara-aurobindo/contents.json");
const found = new Set(), written = new Map();
const references = new Map();
for (const part of parts) {
  const {rows} = require("../data/articles/source/shankara-aurobindo/"+part.id+".json");
  for (const [, , sa, roman, glosses] of rows) {
    for (const token of roman.match(/[\p{L}\p{M}']+/gu)) found.add(token);
    for (const text of [sa,...glosses.map(g=>g[1])]) {
      for (const word of text.match(/[\u0900-\u0963\ua8f3\u200c\u200d]+/gu)) written.set(word,null);
    }
  }
}
function witnessRoot(root) {
  return root && typeof root.form === "string" && typeof root.gloss === "string" && root.dhatupatha?.locus;
}
function cite(words, source) {
  for (const {iast,deva,gloss,morph,root,rootGloss} of words || []) {
    if (written.has(deva) && iast) {
      let forms = written.get(deva);
      if (!forms) written.set(deva,forms = new Set());
      forms.add(iast);
    }
    if (!found.has(iast) || !gloss || !morph) continue;
    let uses = references.get(iast);
    if (!uses) references.set(iast,uses=[]);
    if (uses.length >= 2 || uses.some(u=>u.morph===morph || u.source===source)) continue;
    const example = {source, gloss, morph};
    if (root && rootGloss && typeof root==="string") example.root = root+" · "+rootGloss;
    if (witnessRoot(root)) example.root = root.form+" · "+root.gloss;
    uses.push(example);
  }
}
global.window = {};
for (const file of ["ch12/verses","ch5/verses","kama/verses","sthitaprajna/verses","kama/commentaries","sthitaprajna/commentaries"]) {
  require("../gita/"+file+".js");
}
for (const [name, texts] of Object.entries(window)) {
  if (name.endsWith("_VERSES")) {
    for (const verse of texts) cite(verse.words, "Gītā "+verse.locus);
  } else if (name.endsWith("_COMMENTARY")) {
    for (const entries of Object.values(texts)) {
      for (const c of entries) cite(c.words,c.author+" on Gītā "+c.locus);
    }
  }
}
// The Sahasranāma reader contains a second set of reviewed Gītā
// verses quoted by the commentator, including chapters outside the pilot.
const quoted = require("../gita/vishnu-sahasranama/commentary-quote-analysis.json");
if (quoted.review_status !== "primary-grammar-reviewed-complete") throw Error("Unreviewed quotation data");
for (const q of Object.values(quoted.quotes)) {
  if (q.status === "source-joined" && q.review_status === "primary-text-reviewed" &&
      /^Gītā [0-9]+\.[0-9]+$/.test(q.canonical_locus)) cite(q.words,q.canonical_locus);
}
const deva = {};
for (const [key,forms] of written) {
  if (forms?.size === 1 && references.has([...forms][0])) deva[key] = [...forms][0];
}
const json = JSON.stringify({examples:Object.fromEntries(references),deva})+"\n";
if (process.argv.includes("--check")) require("node:assert/strict").ok(fs.readFileSync(filename,"utf8")===json,"Rebuild Śaṅkara concordance");
else fs.writeFileSync(filename,json);
console.log(references.size,"IAST entries,",Object.keys(deva).length,"Devanagari cross-references");
