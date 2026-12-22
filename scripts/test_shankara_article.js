"use strict";
const assert = require("node:assert/strict");
const manifest = require("../data/articles/manifest.json");
const entry = manifest.articles.find(a => a.slug === "shankara-aurobindo");
assert.ok(entry && entry.kind === "reading" && entry.interactive === entry.slug && entry.status !== "unpublished", "listed primary-text reading");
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

// In the clay study, kāraṇa names the cause. Karaṇa names an instrument.
const instrument = require("../data/glossary/karana.json");
assert.ok(instrument.aliases.includes("karaṇa"));
assert.ok(!instrument.aliases.includes("kāraṇa"), "cause opens the instrument glossary entry");

// Exercise the same data join as a direct link, not a parallel manifest.
(async () => {
  const source = require("node:fs").readFileSync(require.resolve("../assets/shankara-study.js"),"utf8");
  const study = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
  assert.equal(study.studySource("IS_C01_I01"),"Śaṅkara on Īśā, prologue");
  assert.equal(study.studySource("IS_C01_I02"),"Śaṅkara on Īśā, epilogue");
  assert.equal(study.studySource("Ch_C01_S01_I03"),"Śaṅkara on Chāndogya 1.1, introduction 3");
  assert.equal(study.studySource("Ch_C01_S01_V03"),"Chāndogya 1.1.3");
  assert.equal(study.studySource("Ch_C01_S01_V03_B01"),"Śaṅkara on Chāndogya 1.1.3");
  const counts = {root:0, commentary:0, frames:0, analyzed:0, words:0};
  const load = path => JSON.parse(JSON.stringify(require("../" + path)));
  const {readings,particles} = await study.prepare({parts}, "", load);
  const lexicon = new Map(particles.map(w=>[w.deva,w]));
  assert.equal(lexicon.size,particles.length);
  for (const entry of particles) {
    assert.ok(entry.morph && entry.gloss && entry.iast && entry.evidence.length);
  }
  const surface = {paired:0,splits:0,gloss:0};
  const sources = new Set();
  const checkTokens = (sa,roman,id) => {
    const tokens = study.printedForms(sa,roman);
    assert.equal(tokens.map(w=>w.deva).join(""),sa.replace(/[^\u0900-\u0963\ua8f3\u200c\u200d]/gu,""),id);
    if (roman) {
      assert.equal(tokens.map(w=>w.iast.replaceAll(" ","")).join(""),roman.replace(/[^\p{L}\p{M}']/gu,""),id);
      surface.paired += tokens.length;
      for (const w of tokens) {
        if (w.iast.includes(" ")) surface.splits++;
        const entry = lexicon.get(w.deva);
        if (entry) assert.equal(w.iast,entry.iast,id);
      }
    } else surface.gloss += tokens.length;
  };
  assert.deepEqual(readings.map(r=>r.part),parts);
  for (const {text, translations} of readings) {
    const seen = new Set();
    for (const [id,kind,sa,roman,glosses] of text.rows) {
      checkTokens(sa,roman,id);
      for (const [key,gloss] of glosses) checkTokens(gloss,null,key);
      sources.add(id);
      const frame = kind === "colophon" || kind.endsWith("heading");
      const p = translations.get(id);
      assert.ok(p?.english.trim() && !/\uFFFD|\/Users\/|file:\/\//.test(p.english), id);
      seen.add(id);
      counts[frame ? "frames" : kind === "verse" ? "root" : "commentary"]++;
      if (/^Ch_C01_S0[1-8]_/.test(id)) {
        assert.ok(p.words?.length, id + " needs a contextual study");
        if (id === "Ch_C01_S08_V02" || id === "Ch_C01_S08_V02_B01") {
          const invite = p.words.find(w => w.iast === "vadatām");
          const speakers = p.words.find(w => w.iast === "vadatoḥ");
          assert.match(invite.morph,/dual imperative/);
          assert.match(speakers.morph,/gen.*du.*participle/);
          assert.equal(invite.dhatupatha.locus, "01.1164");
          assert.equal(speakers.dhatupatha.locus, invite.dhatupatha.locus);
        }
        if (id === "Ch_C01_S08_V03" || id === "Ch_C01_S08_V03_B01") {
          for (const [form, person] of [["pṛcchāni", "first"], ["pṛccha", "second"]]) {
            const word = p.words.find(w => w.iast === form);
            assert.equal(word.dhatupatha.locus, "06.0149");
            assert.ok(word.morph.includes(person) && word.morph.includes("imperative"));
          }
        }
        if (id === "Ch_C01_S08_V04") {
          assert.equal(p.words.filter(w => w.iast === "gatiḥ").length, 4);
          assert.ok(p.words.some(w => w.iast === "prāṇasya"));
        }
        if (id === "Ch_C01_S08_V04_B01") {
          const support = p.words.find(w => w.iast === "mṛdāśrayaḥ");
          assert.match(support.gloss,/clay/i);
          const chant = p.words.find(w => w.iast === "udgītham");
          assert.ok(p.sourceSegments.some(s => s.text.includes("मुद गीथम्") &&
            s.word_indices.includes(chant.i)));
        }
        if (id === "Ch_C01_S07_V02_B01") {
          const image = p.words.find(w => w.iast === "chāyātmā");
          assert.match(image.gloss,/reflect|image|shadow/i);
        }
        if (id === "Ch_C01_S07_V04") {
          // The two spellings in the witness refer to the same colour.
          const occurrences = p.words.filter(w => w.iast === "nīlam");
          assert.equal(occurrences.length, 2);
          for (const [i, spelling] of ["यम्नीलं", "यन्नीलं"].entries()) {
            assert.ok(p.sourceSegments.some(s => s.text.includes(spelling) &&
              s.word_indices.includes(occurrences[i].i)));
          }
        }
        if (id === "Ch_C01_S07_V05_B01") {
          const brahma = p.words.find(w => w.iast === "brahma");
          assert.match([brahma.gloss, brahma.note].join(" "), /Veda/i);
          const division = p.words.find(w => w.iast === "niravayavatvāt");
          assert.match(division.gloss,/part|indivis/i);
          assert.match(division.morph,/abl/);
          assert.ok(p.words.some(w => w.iast === "amunā"));
          assert.ok(p.words.some(w => w.iast === "anena"));
        }
        if (id === "Ch_C01_S07_V09" || id === "Ch_C01_S07_V09_B01") {
          // The closing phrase occurs twice in the verse. Our base
          // commentary quotes it once and explains the repetition.
          const inCommentary = id.endsWith("_B01");
          assert.equal(p.words.filter(w => w.iast === "gāyati").length, inCommentary ? 1 : 2);
          if (inCommentary) {
            const singers = p.words.filter(w => w.iast === "udgātā");
            assert.equal(singers.length, 2);
            assert.ok(singers.every(w => w.dhatupatha));
          }
        }
        if (id === "Ch_C01_S06_V08_B01") {
          for (const reading of ["ugdātā","udgīteti"]) {
            assert.ok(p.words.some(w=>w.iast==="udgātā" && w.note?.includes(reading)), reading);
          }
        }
        if (id === "Ch_C01_S06_V06_B01") {
          const ocular = p.words.find(w=>w.iast==="cākṣuṣe");
          assert.match(ocular.gloss,/person in the eye/i);
          assert.match(ocular.note,/AC_C01_P0368/);
        }
        if (id === "Ch_C01_S06_V07_B01") {
          const seat = p.words.find(w=>w.iast==="āsaḥ");
          assert.equal(seat.dhatupatha.locus,"02.0011");
          assert.ok(seat.evidence.grammar_witnesses.includes("Aṣṭādhyāyī 3.3.121"));
          assert.equal(p.words.filter(w=>w.iast==="kapyāsaḥ").length,2);
        }
        if (id === "Ch_C01_S06_V05_B01") {
          const darkness = p.words.find(w=>w.iast==="kārṣṇyam");
          assert.ok(darkness.evidence.grammar_witnesses.includes("Aṣṭādhyāyī 5.1.123"));
          assert.equal(darkness.stem,"kārṣṇya");
          assert.match(darkness.gloss,/blackness/);
        }
        if (id === "Ch_C01_S05_V03_B01") {
          const go = p.words.filter(w=>w.iast==="eti");
          assert.equal(go.length,2);
          assert.match(go[0].note,/svarannepi/);
          assert.match(go[0].note,/1\.5\.3/);
          assert.ok(p.sourceSegments.some(s=>s.text.includes("स्वरन्नेपि") && s.word_indices.includes(go[0].i)));
        }
        if (id === "Ch_C01_S04_V02") {
          const cover = p.words.filter(w=>w.iast==="acchādayan");
          assert.equal(cover.length,2);
          assert.notEqual(cover[0].i,cover[1].i);
          assert.ok(cover.every(w=>w.dhatupatha.locus==="10.0370"));
          assert.match(cover[1].sandhi,/ꣳ/);
          assert.equal((p.sourceSegments.map(x=>x.text).join("").match(/ꣳ/g)||[]).length,2);
        }
        if (id === "Ch_C01_S03_V10_B01") {
          const forms = p.words.filter(w=>w.iast.startsWith("stoṣy"));
          assert.deepEqual(forms.map(w=>w.iast),["stoṣyan","stoṣyamāṇaḥ","stoṣyamāṇaḥ"]);
          for (const [i,w] of forms.entries()) {
            assert.equal(w.dhatupatha.locus, "02.0038");
            assert.match(w.morph, i ? /middle/ : /active/);
            assert.ok(w.evidence.grammar_witnesses.includes("Aṣṭādhyāyī 1.3."+(i ? 72 : 78)));
          }
          assert.match(forms[2].note, /quot/i);
        }
        if (id === "Ch_C01_S02_V13_B01") {
          const variant = p.words.find(w=>w.iast==="viditvā");
          assert.match(variant.note,/vidātvā/);
          assert.ok(p.sourceSegments.some(s=>s.text.includes("विदात्वा") && s.word_indices.includes(variant.i)));
        }
        if (id === "Ch_C01_S01_I03") {
          const distinction = p.words.find(w=>w.iast==="advaitavijñānam");
          assert.equal(distinction.dhatupatha.locus,"09.0043");
          assert.match(p.words.find(w=>w.iast==="kartum").affix,/tumun/);
          assert.ok(!p.words.find(w=>w.iast==="kartum").affix.includes("ability"));
        }
        if (id === "Ch_C01_S01_V07_B01") {
          const becomes = p.words.filter(w=>w.iast==="bhavati");
          assert.equal(becomes.length,2);
          assert.match(becomes[1].morph, /singular/);
          assert.match(becomes[1].note, /singular/);
          assert.ok(p.words.some(w=>w.note?.includes("10.5.2.25")));
        }
      }
      if (id.startsWith("IS_C01_")) {
        assert.ok(p.words?.length, id + " needs a contextual study");
        if (id === "IS_C01_I02") {
          const basis = p.words.find(w=>w.iast==="tadupādānasya");
          assert.equal(basis.dhatupatha.locus,"03.0010");
          assert.ok(p.english.includes("{" + basis.i + ":that has it for its basis}"));
        }
      }
      if (id === "IS_C01_V02_B02" || id === "IS_C01_V13_I01") {
        const both = p.words.find(w=>w.iast==="ubhayoḥ");
        assert.equal(both.stem,"ubha");
        assert.equal(both.parts[0].form,"ubha");
      }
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
        if (!frame) counts.analyzed++;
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
    assert.equal(seen.size, text.rows.length);
  }
  assert.equal(sources.size,1624);
  assert.equal(surface.splits,5);
  assert.equal(surface.paired,47589);
  assert.equal(surface.gloss,33252);
  console.log("Printed forms",surface);
  console.log("Translated and aligned", counts);
  assert.equal(counts.frames,317);
  assert.equal(counts.root,647);
  assert.equal(counts.commentary,660);
  const studies = require("../data/articles/passages/shankara-studies.json").passages;
  assert.equal(counts.analyzed,29+studies.length);
  for (const id of [
    "IS_C01_I01", "IS_C01_V01_B01", "IS_C01_V02_I01", "IS_C01_V02_B01", "IS_C01_V02_B02",
    "IS_C01_V03_I01", "IS_C01_V03_B01", "IS_C01_V04_I01", "IS_C01_V04_B01",
    "IS_C01_V05_I01", "IS_C01_V05_B01", "IS_C01_V06_B01",
    "IS_C01_V07_I01", "IS_C01_V07_B01", "Ch_C06_S01_V04_B01", "Ch_C01_S01_V01_B01",
    "Ch_C01_S01_V01", "Ch_C01_S01_V02", "Ch_C01_S01_V03"
  ]) {
    assert.ok(studies.some(s=>s.id===id),id);
  }
  const proofs = new Map();
  const reviews = require("node:path").resolve(__dirname, "../internal/sanskrit_reviews/shankara");
  for (const name of require("node:fs").readdirSync(reviews)) {
    if (!name.endsWith("-evidence.json")) continue;
    for (const proof of [require(reviews + "/" + name)].flat()) {
      assert.ok(!proofs.has(proof.source),proof.source);
      proofs.set(proof.source,proof);
    }
  }
  assert.equal(proofs.size,studies.length);
  const partsReview = require(reviews + "/isa-parts.json");
  const supplements = new Map();
  for (const patch of [...partsReview.patches, ...partsReview.corrections]) {
    const key = patch.id+"#"+patch.i;
    const rules = supplements.get(key) || [];
    assert.equal(studies.find(p=>p.id===patch.id).words[patch.i].iast,patch.iast);
    supplements.set(key,rules.concat(patch.evidence));
  }
  const rows = new Map(readings.flatMap(({text})=>text.rows.map(row=>[row[0],row])));
  // Aṣṭādhyāyī 1.4.59 concerns a preverb in construction with an action.
  // Check the occurrences in context, since a detached prefix can matter.
  const unprefixed = new Map([
    ["Ch_C01_S01_I02", ["bhavanti","eti"]],
    ["Ch_C01_S01_V05_B01", ["ucyate"]],
    ["Ch_C01_S02_V01_B01", ["kathyate"]],
    ["Ch_C01_S02_V10", ["manyante"]],
    ["Ch_C01_S02_V11", ["manyante"]],
    ["Ch_C01_S02_V12", ["manyante","ayate"]],
    ["Ch_C01_S03_V01_B01", ["tapati"]],
    ["Ch_C01_S03_V02_I01", ["lakṣyete"]],
    ["Ch_C01_S05_V04_B01", ["codyate"]]
  ]);
  for (const study of studies) {
    if (study.id==="Ch_C01_S01_V10_B01") {
      // Nyāsa on 1.4.59 limits the śrat supplement to the aṅ derivation.
      for (const form of ["śraddhayā","śraddadhānaḥ"]) {
        const word = study.words.find(w=>w.iast===form);
        assert.equal(word.evidence.grammar_witnesses.includes("Aṣṭādhyāyī 1.4.59"),form==="śraddhayā");
      }
    }
    for (const form of unprefixed.get(study.id) || []) {
      const word = study.words.find(w=>w.iast===form);
      assert.ok(word && !word.evidence.grammar_witnesses.includes("Aṣṭādhyāyī 1.4.59"),
                study.id+" "+form);
    }
    const proof = proofs.get(study.id);
    assert.ok(proof, study.id);
    assert.equal(proof.segments.map(s=>s.iast).join(""), rows.get(study.id)[3],study.id);
    assert.equal(proof.evidence.length,study.words.length,study.id);
    const witness = rows.get(study.id).slice(2,4).join("\n");
    assert.equal(proof.sourceSHA256,require("node:crypto").createHash("sha256").update(witness).digest("hex"),study.id);
    assert.deepEqual(proof.segments.map(s=>[s.text,s.word_indices]),
                     study.sourceSegments.map(s=>[s.text,s.word_indices]),study.id);
    for (const [i, item] of proof.evidence.entries()) {
      assert.equal(item.i, i, study.id);
      for (const rule of item.rules) assert.ok(proof.grammar[rule], study.id+" "+rule);
      const extra = supplements.get(study.id+"#"+i) || [];
      const keys = new Set([...item.rules, ...extra]);
      const rules = [...keys].map(k=>"Aṣṭādhyāyī "+k[0]+"."+k[1]+"."+Number(k.slice(2)));
      assert.deepEqual(new Set(study.words[i].evidence.grammar_witnesses),new Set(rules),study.id+" "+i);
    }
    for (const w of study.words) {
      assert.equal(w.evidence.text_witness, study.id);
      // Repeated stems such as eka + eka are legitimate. A doubled ending
      // such as -ti + -ti in a third singular requires a different check.
      for (let i=1;i<(w.parts?.length || 0);i++) {
        const suffix = w.parts[i].form;
        if (suffix.startsWith("-")) assert.notEqual(w.parts[i-1].form,suffix,study.id+" "+w.iast);
      }
      if (w.stem?.endsWith("tṛ") && w.iast.endsWith("tā")) {
        assert.ok(!w.parts.some(piece=>piece.form==="-ḥ"), study.id+" "+w.iast+" has no final visarga");
      }
      if (w.glossaryKey) assert.ok(require("node:fs").existsSync(
        require("node:path").resolve(__dirname,"../data/glossary",w.glossaryKey+".json")
      ),study.id+" missing glossary entry "+w.glossaryKey);
      if (w.root) {
        const d = w.dhatupatha;
        assert.deepEqual(d,proof.evidence[w.i].root.dhatupatha,study.id+" "+w.i);
        assert.ok(w.rootGloss && d?.locus && d.aupadeshika_devanagari && d.artha_sanskrit,study.id+" "+w.iast);
      }
    }
  }
  require("node:child_process").execFileSync(process.execPath,[require.resolve("./build_shankara_concordance.js"),"--check"]);
})().catch(err=>{ console.error(err.message.slice(0,350)); process.exitCode=1; });
