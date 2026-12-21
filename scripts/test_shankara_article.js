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
