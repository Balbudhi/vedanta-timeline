"use strict";
const assert = require("node:assert/strict");
const manifest = require("../data/articles/manifest.json");
const entry = manifest.articles.find(a => a.slug === "shankara-aurobindo");
assert.ok(entry && entry.kind === "essay" && entry.status !== "unpublished", "listed essay");
const { parts } = require("../" + entry.source_doc);
assert.deepEqual(parts.map(p => p.id), ["isha", ...Array.from({length:8},(_,i)=>"chandogya-"+(i+1))]);
const index = require("../data/citation_index.json").entries;
const ids = new Set();
const glosses = new Set();
const counts = [0,0];
for (const part of parts) {
  const chapter = require("../data/articles/source/shankara-aurobindo/" + part.id + ".json");
  assert.ok(chapter.notes.length && chapter.rows.length);
  const scope = part.id === "isha" ? 0 : 1;
  let next = 0;
  for (const [id,kind,sa,roman,gl] of chapter.rows) {
    assert.ok(id.startsWith(scope ? "Ch_C0"+part.id.at(-1)+"_" : "IS_C01_"), id);
    assert.ok(!ids.has(id) && sa.trim() && roman.trim(), id);
    ids.add(id);
    if (kind === "verse") counts[scope]++;
    for (const [key,body] of gl) {
      assert.ok(!glosses.has(key) && body.trim(),key);
      glosses.add(key);
    }
  }
  for (const note of chapter.notes) {
    assert.equal(note.begin,next);
    assert.ok(note.end > next && note.end <= chapter.rows.length);
    const first = chapter.rows[note.begin][0];
    assert.ok(index[note.cite].source_url.endsWith("#"+first));
    assert.ok(note.title && note.reading.length > 40 && note.argument.length > 80);
    assert.ok(!/\/Users\/|file:\/\/|[\uFFFD]/.test(JSON.stringify(note)));
    next=note.end;
  }
  assert.equal(next,chapter.rows.length);
  assert.equal(chapter.notes.length,part.count);
}
assert.deepEqual(counts,[18,629]);
assert.equal(parts.reduce((s,p)=>s+p.count,0),230);
assert.equal(ids.size,1624);
assert.equal(glosses.size,3407);
console.log("Śaṅkara essay, passages, paired texts and glosses OK");

// Exercise the same data join as a direct link, not a parallel manifest.
(async () => {
  const source = require("node:fs").readFileSync(require.resolve("../assets/shankara-study.js"),"utf8");
  const study = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
  const counts = {root:0, commentary:0, analyzed:0, words:0};
  const load = path => JSON.parse(JSON.stringify(require("../" + path)));
  const {readings} = await study.prepare({parts}, "", load);
  assert.deepEqual(readings.map(r=>r.part),parts);
  for (const {text, translations} of readings) {
    const seen = new Set();
    for (const [id,kind,sa,roman] of text.rows) {
      if (kind === "colophon" || kind.endsWith("heading")) continue;
      const p = translations.get(id);
      assert.ok(p?.english.trim() && !/\uFFFD|\/Users\/|file:\/\//.test(p.english), id);
      seen.add(id);
      counts[kind === "verse" ? "root" : "commentary"]++;
      if (!p.words && !p.wordStudy) {
        assert.ok(!/[{}]/.test(p.english), id);
        continue;
      }
      const {words} = p.clause || p;
      const {sourceSegments,english} = p.wordStudy || p;
      const printed = sourceSegments.map(s=>s.text).join("");
      if (p.wordStudy) {
        assert.equal(sa.split(printed).length, 2, id);
        assert.equal(roman.split(p.wordStudy.iast).length, 2, id);
        assert.equal(p.english.split(english.replace(/\{[\d,]+:([^}]*)\}/g,"$1")).length, 2, id);
      } else {
        assert.equal(printed, sa, id);
        counts.analyzed++;
      }
      const indices = words.map((w,i)=>{
        assert.ok(w.i===i && w.gloss && w.morph && w.iast && w.deva, id+" word "+i);
        return i;
      });
      counts.words += indices.length;
      const slots = [...english.matchAll(/\{([\d, ]+):([^}]+)\}/g)].flatMap(m=>m[1].split(",").map(Number));
      const ordered = ns => [...new Set(ns)].sort((a,b)=>a-b);
      assert.deepEqual(ordered(slots), indices, id+" English");
      assert.deepEqual(ordered(sourceSegments.flatMap(s=>s.word_indices)), indices, id+" script");
    }
    assert.equal(seen.size, text.rows.filter(r=>r[1]!=="colophon" && !r[1].endsWith("heading")).length);
  }
  console.log("Translated and aligned", counts);
  assert.equal(counts.root,647);
  assert.equal(counts.commentary,660);
  assert.equal(counts.analyzed,29);
})().catch(err=>{ console.error(err.message.slice(0,350)); process.exitCode=1; });
