/* =============================================================
   Bhagavad-Gītā 2.54–72 — reading engine (embeddable).
   GitaReader.render(rootEl, opts) renders the interactive reading into
   rootEl. Used both by the standalone page (gita/sthitaprajna/) and by
   the timeline app's Article pane (assets/app.js), so it opens as a
   normal in-app article.

   - mūla AND every commentator's Sanskrit are word-clickable: tap a word
     → a card with its piece-by-piece translation + grammar, and the
     English below highlights. Cards open on CLICK only (never hover).
   - Voices (ācāryas · Aurobindo · other traditions) are multi-select and
     colour-coded; pick several at once.
   Mūla Sanskrit is shown source-script first, then IAST pada-pāṭha, then
   literal English. Commentary follows the same order when its source-script
   data is available.
   ============================================================= */
(function () {
"use strict";

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}
function mdInline(s) {
  return esc(s)
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\*([^*]+)\*/g, "<em>$1</em>");
}

/* ---------- grammar jargon → plain English ---------- */
const ABBR = [
  [/\bnom\./g, "nominative"], [/\bacc\./g, "accusative"], [/\binstr\./g, "instrumental"],
  [/\bdat\./g, "dative"], [/\babl\./g, "ablative"], [/\bgen\./g, "genitive"],
  [/\bloc\./g, "locative"], [/\bvoc\./g, "vocative"],
  [/\bsg\./g, "singular"], [/\bpl\./g, "plural"], [/\bdu\./g, "dual"],
  [/\bmasc\./g, "masculine"], [/\bfem\./g, "feminine"], [/\bneut\./g, "neuter"],
  [/\bindic\./g, "indicative"], [/\bpres\./g, "present"], [/\bpart\./g, "participle"],
  [/\bppp\./g, "past participle"], [/\bopt\./g, "optative"],
];
function plainMorph(m) { let s = " " + m + " "; for (const [re, full] of ABBR) s = s.replace(re, full); return s.trim(); }
const CASE_SENSE = {
  genitive: "of", instrumental: "by / with", locative: "in / on",
  dative: "to / for", ablative: "from", accusative: "the object",
  nominative: "the subject", vocative: "one addressed",
};
function caseSense(plain) { return CASE_SENSE[plain.split(/[ ,]/)[0]] || null; }

/* ---------- interactive word scope registry ---------- */
// Every word-clickable block (a mūla verse OR a commentary passage) is a
// "scope": its words live in SCOPES[id]; the block carries data-wscope=id.
let SCOPE_N = 0;
const SCOPES = Object.create(null);
function newScope(words) { const id = "s" + (++SCOPE_N); SCOPES[id] = words; return id; }

// Free (non-slotted) English text — the connective prose and any inserted
// Sanskrit (e.g. a clarifying "[indriyas]") — is glossary-linkified by the host
// so those terms are tappable too. Slotted phrases keep the .we behaviour
// (highlight + open the word card), so we only linkify the gaps between slots.
function freeText(s) { return HOST_LINKIFY ? HOST_LINKIFY(s) : esc(s); }
function renderEnglish(english) {
  const re = /\{([\d,\s]+):([^}]*)\}/g;
  let out = "", last = 0, m;
  while ((m = re.exec(english)) !== null) {
    if (m.index > last) out += freeText(english.slice(last, m.index));
    const idx = m[1].split(",").map(s => s.trim()).filter(Boolean).join(" ");
    out += `<span class="we" data-wi="${idx}">${esc(m[2])}</span>`;
    last = m.index + m[0].length;
  }
  if (last < english.length) out += freeText(english.slice(last));
  return out;
}
function wordSpan(w, script) {
  const cls = w.translatable === false ? "w w-name" : "w";
  const text = script === "deva" ? (w.deva || w.iast) : w.iast;
  const lang = script === "deva" ? "sa-Deva" : "sa-Latn";
  return `<span class="${cls}${script === "deva" ? " w-deva" : ""}" data-wi="${w.i}" tabindex="0" role="button" lang="${lang}">${esc(text)}</span>`;
}
function renderPada(words, script) { return words.map(w => wordSpan(w, script)).join(" "); }
function renderDevaSegments(segments) {
  return segments.map(segment => {
    const indices = (segment.word_indices || []).join(" ");
    const gloss = segment.group_gloss ? ` data-group-gloss="${esc(segment.group_gloss)}"` : "";
    return `<span class="wsg w-deva" data-wi="${esc(indices)}"${gloss} tabindex="0" role="button" lang="sa-Deva">${esc(segment.text || "")}</span>`;
  }).join("");
}

// Commentary pada coloured by rhetorical move (gloss · interpretation ·
// citation · objection · reply). gloss is the unlabeled baseline; the others
// get a small inline tag so the reader sees what the commentator is doing.
const SEG_LABEL = { interpretation: "interpretation", citation: "citation", objection: "objection", reply: "reply" };
function renderPadaSegmented(words, segments) {
  return segments.map(s => {
    const ws = [];
    for (let i = s.from; i <= s.to; i++) { const w = words.find(x => x.i === i); if (w) ws.push(wordSpan(w, "iast")); }
    const tag = SEG_LABEL[s.kind] ? `<span class="seg-tag">${SEG_LABEL[s.kind]}</span>` : "";
    return `<span class="seg seg-${esc(s.kind)}">${tag}${ws.join(" ")}</span>`;
  }).join(" ");
}

/* An interactive Sanskrit block: verified source script (when supplied),
   tappable IAST pada line, then slotted English.
   Used for the mūla and for any commentary entry that carries words[]+english.
   When `segments` is present (commentary), the pada is colour-coded by move. */
function interactiveBlock(words, english, segments, devanagari, devaClass, sourceSegments) {
  const id = newScope(words);
  const pada = (segments && segments.length) ? renderPadaSegmented(words, segments) : renderPada(words, "iast");
  const deva = devanagari
    ? (sourceSegments && sourceSegments.length
      ? renderDevaSegments(sourceSegments)
      : (words.every(w => w.deva && w.surface_iast) ? renderPada(words, "deva") : esc(devanagari).replace(/\n/g, "<br>")))
    : "";
  const en = english ? renderEnglish(english) : "";
  return `<div class="ix" data-wscope="${id}">
    ${deva ? `<div class="ix-deva${devaClass ? ` ${esc(devaClass)}` : ""}" lang="sa-Deva">${deva}</div>` : ""}
    <div class="ix-pada" lang="sa-Latn">${pada}</div>
    ${en ? `<div class="ix-en">${en}</div>` : ""}
  </div>`;
}

function interactiveInline(words, text, sourceSegments, language) {
  const id = newScope(words);
  const indices = words.map(word => word.i).join(" ");
  const lang = language === "sa-Deva" ? "sa-Deva" : "sa-Latn";
  const body = sourceSegments && sourceSegments.length
    ? sourceSegments.map(segment => {
      const gloss = segment.group_gloss ? ` data-group-gloss="${esc(segment.group_gloss)}"` : "";
      return `<span class="wsg" data-wi="${esc((segment.word_indices || []).join(" "))}"${gloss} tabindex="0" role="button" lang="${lang}">${esc(segment.text || "")}</span>`;
    }).join("")
    : `<span class="wsg" data-wi="${esc(indices)}" tabindex="0" role="button" lang="${lang}">${esc(text || "")}</span>`;
  return `<span class="ix-inline" data-wscope="${id}">${body}</span>`;
}

/* ---------- voices ---------- */
const VOICE_YEAR = {
  "Śaṅkara": 700, "Abhinavagupta": 975, "Rāmānuja": 1077,
  "Madhva (Ānandatīrtha)": 1238, "Madhva": 1238,
  "Śrīdhara Svāmī": 1400, "Śrīdhara": 1400, "Keśava Kāśmīrī": 1480,
  "Madhusūdana Sarasvatī": 1565, "Madhusūdana": 1565,
  "Viśvanātha Cakravartī": 1650,
  "Baladeva Vidyābhūṣaṇa": 1720, "Baladeva": 1720, "Sri Aurobindo": 1916,
};
function vYear(n) { return VOICE_YEAR[n] != null ? VOICE_YEAR[n] : 9000; }
// commentator → timeline thinker id (so the reader can see who they are)
const VOICE_THINKER = {
  "Śaṅkara": "sankara", "Rāmānuja": "ramanuja",
  "Madhva (Ānandatīrtha)": "madhva", "Madhva": "madhva",
  "Madhusūdana Sarasvatī": "madhusudana", "Madhusūdana": "madhusudana",
  "Viśvanātha Cakravartī": "visvanatha",
  "Baladeva Vidyābhūṣaṇa": "baladeva", "Baladeva": "baladeva",
  "Sri Aurobindo": "aurobindo",
  // Śrīdhara Svāmī (Subodhinī, c. 14th c.) is deliberately NOT mapped.
  // data/thinkers/sridhara.json is Śrīdhara Bhaṭṭa, the 10th-century
  // Vaiśeṣika of the Nyāya-Kandalī — a different man who wrote nothing on
  // the Gītā. Linking the two sent readers to the wrong thinker. His chip
  // renders unlinked until a Śrīdhara Svāmī entry exists.
};
// distinct, theme-safe colours assigned in voice order
const PALETTE = ["#b8860b", "#1d7874", "#9b2226", "#3a5a98", "#6a4c93", "#4d7c2f", "#a15c2b", "#7d5fa3"];

// Resolve entries for a verse, expanding combined-range keys like "2.62-63"
// (which cover 2.62 AND 2.63) to each verse they span.
function chNum(s) { const m = /^(\d+)\.(\d+)$/.exec(s); return m ? [+m[1], +m[2]] : null; }
function entriesFor(map, loc) {
  const out = (map[loc] || []).slice();
  const cn = chNum(loc); if (!cn) return out;
  for (const key in map) {
    const r = /^(\d+)\.(\d+)-(\d+)$/.exec(key);
    if (r && +r[1] === cn[0] && cn[1] >= +r[2] && cn[1] <= +r[3]) out.push(...map[key]);
  }
  return out;
}

function buildVoices(verses, data) {
  const com = data.commentary || {}, auro = data.aurobindo || {}, par = data.parallels || {};
  const meta = {}, byVerse = {};
  const ensure = (id, name, school, year) => { if (!meta[id]) meta[id] = { id, name, school: school || "", year: year != null ? year : 9000, thinkerId: VOICE_THINKER[name] || null }; };
  const add = (loc, id, entry) => { (byVerse[loc] = byVerse[loc] || {})[id] = entry; };

  for (const v of verses) {
    const loc = v.locus;
    for (const c of (v.commentaries || []).concat(entriesFor(com, loc))) {
      const id = "ac:" + c.author;
      ensure(id, c.author, c.school, vYear(c.author));
      add(loc, id, { kind: "commentary", data: c });
    }
    const au = entriesFor(auro, loc);
    if (au.length) { ensure("aurobindo", "Sri Aurobindo", "Integral Yoga", vYear("Sri Aurobindo")); add(loc, "aurobindo", { kind: "aurobindo", list: au }); }
    const ps = entriesFor(par, loc);
    if (ps.length) { ensure("parallels", "Other traditions", "parallel", 9500); add(loc, "parallels", { kind: "parallels", list: ps }); }
  }
  const voices = Object.values(meta).sort((a, b) => (a.year - b.year) || a.name.localeCompare(b.name));
  return { voices: commentaryVoices(voices), byVerse };
}

/* ---------- per-verse + voice rendering ---------- */
function speakerLabel(s) { return s === "arjuna" ? "Arjuna" : s === "krishna" ? "Kṛṣṇa" : ""; }

function renderVoiceInner(entry) {
  if (entry.kind === "aurobindo") {
    return entry.list.map(a =>
      `<div class="voice-src">${esc(a.work || "Essays on the Gita")}${a.ref ? " · " + esc(a.ref) : ""}</div>
       <div class="voice-en">${esc(a.text)}</div>`).join('<hr class="voice-rule">');
  }
  if (entry.kind === "parallels") {
    return entry.list.map(p => {
      const body = (p.words && p.english)
        ? interactiveBlock(p.words, p.english, p.segments, p.devanagari)
        : `<div class="voice-sa" lang="sa-Latn">${esc(p.sanskrit)}</div>${p.ourRendering ? `<div class="voice-en">${esc(p.ourRendering)}</div>` : ""}`;
      return `<div class="voice-src">${esc(p.school || "")}${p.thinker ? " · " + esc(p.thinker) : ""} · ${esc(p.work || "")}${p.locus ? " " + esc(p.locus) : ""}</div>${body}`;
    }).join('<hr class="voice-rule">');
  }
  // commentary
  const c = entry.data;
  const body = (c.words && c.english)
    ? interactiveBlock(c.words, c.english, c.segments, c.devanagari)
    : `<div class="voice-sa" lang="sa-Latn">${esc(c.sanskrit)}</div>${c.ourRendering ? `<div class="voice-en">${esc(c.ourRendering)}</div>` : ""}`;
  return `<div class="voice-src">${esc(c.work || "")}${c.locus ? " · " + esc(c.locus) : ""}</div>${body}`;
}

// The reading's audio manifest (opts.data.audio, else window.GITA_AUDIO) and
// its locus → segment map, both populated at render time.
let AUDIO_MANIFEST = null;
let AUDIO_SEG = Object.create(null);
function hasAudio() { return !!(AUDIO_MANIFEST && Array.isArray(AUDIO_MANIFEST.verses) && AUDIO_MANIFEST.verses.length); }

function renderVoiceBlock(voice, body) {
  const who = (voice.thinkerId && HOST_THINKER)
      ? `<button class="voice-who voice-who-link" data-thinker="${esc(voice.thinkerId)}" type="button">${esc(voice.name)}${voice.school && voice.school !== "parallel" ? ` <span class="voice-school">${esc(voice.school)}</span>` : ""} <span class="who-go" aria-hidden="true">›</span></button>`
      : `<div class="voice-who">${esc(voice.name)}${voice.school && voice.school !== "parallel" ? ` <span class="voice-school">${esc(voice.school)}</span>` : ""}</div>`;
  return `<div class="voice-block" data-voice="${esc(voice.id)}" style="--vc:${voice.color}">
        ${who}
        ${body}
      </div>`;
}

// Embedded commentary readers use the same voice order, palette and controls,
// while keeping selections local to their own reading.
function commentaryVoices(entries) {
  return entries.map((v,i) => ({...v, color: PALETTE[i % PALETTE.length]}));
}

function renderVerse(v, vb) {
  const sp = speakerLabel(v.speaker);
  const muIx = interactiveBlock(v.words, v.english, null, v.devanagari, "verse-deva");
  const blocks = (VOICES || []).map(voice => {
    const entry = vb[voice.id];
    if (!entry) return "";
    return renderVoiceBlock(voice, renderVoiceInner(entry));
  }).join("");
  const playBtn = AUDIO_SEG[v.locus]
    ? `<button class="verse-play" type="button" data-locus="${esc(v.locus)}" aria-label="Play verse ${esc(v.locus)}" title="Play this verse"><span class="vp-icon" aria-hidden="true"></span></button>`
    : "";
  return `<article class="verse" id="v-${esc(v.locus)}">
    <header class="verse-head"><span class="verse-locus">${esc(v.locus)}</span>${sp ? `<span class="verse-speaker">${esc(sp)}</span>` : ""}${playBtn}</header>
    ${muIx}${verseReadingsHtml(v)}
    ${blocks ? `<div class="verse-voices">${blocks}</div>` : ""}
  </article>`;
}

function renderVoiceBar(voices = VOICES, moves = ["gloss","interpretation","citation","objection","reply"]) {
  if (!voices.length) return "";
  const chips = voices.map(voice =>
    `<button class="vchip" data-voice="${esc(voice.id)}" type="button" aria-pressed="false" style="--vc:${voice.color}">
       <span class="vdot" aria-hidden="true"></span>${esc(voice.name)}</button>`).join("");
  const bar = `<div class="voicebar"><span class="voicebar-label" id="vbLabel">Commentary —</span>
    <div class="voicebar-chips" role="group" aria-labelledby="vbLabel">${chips}</div></div>`;
  if (!moves.length) return bar;
  return bar + `<div class="seg-legend"><span class="seg-legend-label">in each commentary:</span>` +
    moves.map(k =>
      `<span class="seg-key seg-${k}">${k}</span>`).join("") + `</div>`;
}

/* ---------- recitation bar ---------- */
function fmtTime(s) {
  if (!isFinite(s) || s < 0) return "0:00";
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60).toString().padStart(2, "0");
  return `${m}:${sec}`;
}
function renderRecitationBar() {
  if (!hasAudio()) return "";
  const attrib = esc(AUDIO_MANIFEST.attribution || "");
  const reciter = esc(AUDIO_MANIFEST.reciter || AUDIO_MANIFEST.attribution || "");
  return `<div class="recite-bar reader-media-dock" id="reciteBar">
    <div class="rb-controls">
      <button class="rb-skip" id="rbBack" type="button" aria-label="Back 10 seconds" title="Back 10 seconds">
        <svg class="rb-skip-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5V1L7 6l5 5V7c3.31 0 6 2.69 6 6s-2.69 6-6 6-6-2.69-6-6H4c0 4.42 3.58 8 8 8s8-3.58 8-8-3.58-8-8-8z"/><text class="rb-skip-num" x="12" y="15.6" text-anchor="middle">10</text></svg>
      </button>
      <button class="rb-play" id="rbPlay" type="button" aria-label="Play" title="Play / pause (space)"><span class="rb-icon" aria-hidden="true"></span></button>
      <button class="rb-skip" id="rbFwd" type="button" aria-label="Forward 10 seconds" title="Forward 10 seconds">
        <svg class="rb-skip-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5V1l5 5-5 5V7c-3.31 0-6 2.69-6 6s2.69 6 6 6 6-2.69 6-6h2c0 4.42-3.58 8-8 8s-8-3.58-8-8 3.58-8 8-8z"/><text class="rb-skip-num" x="12" y="15.6" text-anchor="middle">10</text></svg>
      </button>
    </div>
    <div class="rb-progress" id="rbProgress" role="slider" aria-label="Seek" tabindex="0" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">
      <div class="rb-bar" id="rbBar"></div>
    </div>
    <span class="rb-time" id="rbTime">0:00&thinsp;/&thinsp;0:00</span>
    ${reciter ? `<span class="rb-reciter" title="${attrib}">${reciter}</span>` : ""}
  </div>`;
}

/* ---------- state ---------- */
let VERSES = [], VOICES = [], BYVERSE = {}, ROOT = null, GLOSS_BASE = "../../data/glossary/", AUDIO_BASE = "";
let HOST_GLOSSARY = null;   // when embedded, the app's real glossary popover
let HOST_THINKER = null;    // when embedded, opens a thinker in the Thinker tab
let HOST_LINKIFY = null;    // when embedded, wraps glossary terms in the free
                            // (non-slotted) English text as clickable .term spans
let HOST_RESOLVE = null;    // when embedded, maps a part form / glossaryKey to
                            // { key, iast } so word cards link to the right sub-terms
const VOICE_KEY = "gita-voices";
let active = new Set();

function readActive() {
  try { const a = JSON.parse(localStorage.getItem(VOICE_KEY) || "[]"); return new Set(Array.isArray(a) ? a : []); }
  catch (_) { return new Set(); }
}
function writeActive() { try { localStorage.setItem(VOICE_KEY, JSON.stringify([...active])); } catch (_) {} }

function applyActive() {
  document.querySelectorAll(".vchip").forEach(c => {   // chips may live in #voicebarSlot (standalone) or in ROOT (embed)
    const on = active.has(c.dataset.voice);
    c.classList.toggle("is-active", on);
    c.setAttribute("aria-pressed", on ? "true" : "false");
  });
  ROOT.querySelectorAll(".voice-block").forEach(b => {
    b.style.display = active.has(b.dataset.voice) ? "block" : "none";
  });
  ROOT.querySelectorAll(".verse-voices").forEach(wrap => {
    const any = [...wrap.children].some(b => b.style.display === "block");
    wrap.style.display = any ? "block" : "none";
  });
}
function toggleVoice(id) {
  if (active.has(id)) active.delete(id); else active.add(id);
  writeActive(); applyActive();
}

/* ---------- public render ---------- */
function render(root, opts) {
  opts = opts || {};
  stopAudio();
  AUDIO_EVENTS?.abort();
  AUDIO_EVENTS = null;
  MEDIA_SESSION?.dispose();
  MEDIA_SESSION = null;
  ROOT = root;
  GLOSS_BASE = opts.glossaryBase || GLOSS_BASE;
  AUDIO_BASE = opts.audioBase != null ? opts.audioBase : AUDIO_BASE;
  HOST_GLOSSARY = typeof opts.onGlossary === "function" ? opts.onGlossary : null;
  HOST_THINKER = typeof opts.onThinker === "function" ? opts.onThinker : null;
  HOST_LINKIFY = typeof opts.linkifyGlossary === "function" ? opts.linkifyGlossary : null;
  HOST_RESOLVE = typeof opts.glossaryResolve === "function" ? opts.glossaryResolve : null;
  // Which reading to render. `opts.data` lets a host name the reading's own
  // globals ({verses, commentary, aurobindo, parallels, audio}), so several
  // readings can coexist in one SPA session; omitting it keeps the original
  // window.GITA_* contract used by the sthitaprajña page.
  const data = opts.data || {};
  VERSES = data.verses || window.GITA_VERSES || [];
  indexWordForks(VERSES);
  loadTermPolicy(VERSES);

  AUDIO_MANIFEST = data.audio !== undefined ? data.audio : window.GITA_AUDIO;
  AUDIO_SEG = Object.create(null);
  if (hasAudio()) for (const seg of AUDIO_MANIFEST.verses) AUDIO_SEG[seg.locus] = seg;
  const built = buildVoices(VERSES, {
    commentary: data.commentary || (opts.data ? null : window.GITA_COMMENTARY),
    aurobindo: data.aurobindo || (opts.data ? null : window.GITA_AUROBINDO),
    parallels: data.parallels || (opts.data ? null : window.GITA_PARALLELS),
  });
  VOICES = built.voices; BYVERSE = built.byVerse;

  const bar = renderVoiceBar();
  const recite = renderRecitationBar();
  const versesHtml = VERSES.map(v => renderVerse(v, BYVERSE[v.locus] || {})).join("");
  // Standalone: voice chooser lives in its slot; the recitation bar is the last
  // element in the reading column so it sticks to the bottom of the viewport
  // (thumb-reachable on a phone). Embedded: voicebar at top, recite bar last in
  // flow, sticky to the bottom of the article pane (no viewport-fixed
  // positioning, so the app shell is unaffected).
  if (opts.voicebarSlot) { opts.voicebarSlot.innerHTML = bar; root.innerHTML = versesHtml + recite; }
  else { root.innerHTML = `<div class="gita-reader">${bar}${versesHtml}${recite}</div>`; }

  wireWords();
  wireVoiceBar();
  wireRecitation();
  active = readActive();
  applyActive();
}

// Render selected, fully annotated Sanskrit passages inside a prose article.
// The article itself owns headings and argument; this reader supplies the same
// clickable pada-pāṭha and word-card grammar as the Gītā without introducing a
// second page or a competing voice bar.
function renderPassages(root, passages, opts) {
  opts = opts || {};
  ROOT = root;
  GLOSS_BASE = opts.glossaryBase || GLOSS_BASE;
  HOST_GLOSSARY = typeof opts.onGlossary === "function" ? opts.onGlossary : null;
  HOST_THINKER = typeof opts.onThinker === "function" ? opts.onThinker : null;
  HOST_LINKIFY = typeof opts.linkifyGlossary === "function" ? opts.linkifyGlossary : null;
  HOST_RESOLVE = typeof opts.glossaryResolve === "function" ? opts.glossaryResolve : null;
  GRAMMAR_NOTES.clear();
  grammarNoteN = 0;
  for (const p of passages || []) {
    const host = root.querySelector(`[data-gita-passage="${CSS.escape(p.id)}"]`);
    if (!host || !Array.isArray(p.words) || !p.words.length || !p.english) continue;
    host.innerHTML = `<section class="article-passage">
      <div class="article-passage-head">${esc(p.locus || "Sanskrit passage")}</div>
      <div class="article-passage-sa" lang="sa-Latn">${esc(p.iast || "").replace(/\n/g, "<br>")}</div>
      ${interactiveBlock(p.words, p.english)}
      ${p.grammar ? `<div class="article-passage-grammar">${renderGrammarNote(p)}</div>` : ""}
      ${p.cite ? `<div class="article-passage-source"><a href="cite://${esc(p.cite)}">Source: ${esc(p.source_label || p.locus || "primary text")}</a></div>` : ""}
    </section>`;
  }
  wireWords();
}

// Reader notes sometimes name a Sanskrit form or a compact grammatical label
// which is not otherwise visible as a tappable word. These are *reader-local*
// explanations, not glossary entries: clicking a quoted form opens its existing
// word card; clicking a technical label opens a short, self-contained note.
const GRAMMAR_HELP = {
  "nominal analysis": "A clause organized around nouns and adjectives rather than a finite verb. English normally supplies ‘is’ or ‘are.’",
  "nominal sentence": "A sentence with no expressed finite verb; the relation is understood from case agreement and context.",
  "nominal clauses": "Clauses without an expressed finite verb; English supplies the necessary ‘is’ or ‘are.’",
  "finite conditional sentence": "A full ‘if … then …’ construction with an expressed finite verb. The cited prose is not one.",
  "kta resultative": "kta is the past passive participial suffix. Here it marks a resultative sense: ‘held’ or ‘considered so.’",
  "iti-content": "iti closes quoted or mentally represented content. The preceding words are what the verb ‘knows,’ ‘says,’ or ‘thinks.’",
  "sandhi": "The regular phonetic joining of adjacent Sanskrit sounds at a word boundary.",
  "Aṣṭādhyāyī 8.4.45": "Pāṇini 8.4.45 permits the cited nasal substitution before a following consonant; it accounts for the transmitted sandhi form.",
  "kāraka": "The syntactic-semantic role a word bears in relation to the action, such as agent or object.",
  "kartṛ": "The agent or syntactic subject: the one presented as doing or being in the clause.",
  "karman": "The object most directly affected by the verbal action.",
  "sambandha-genitive": "A genitive (‘of’) expressing relation or possession, rather than an object of an action.",
  "predicate nominative": "A nominative word that says what the nominative subject is, as in ‘the world-manifold is a fivefold difference.’",
  "appositional": "A co-referential expression placed beside another: two descriptions of the same referent.",
  "copula": "The understood linking verb ‘is/are.’ Sanskrit nominal clauses often leave it unspoken.",
  "saṃhitā": "The continuous, sandhied text as transmitted, before it is separated into individual words (pada-pāṭha)."
};
let grammarNoteN = 0;
const GRAMMAR_NOTES = new Map();
let grammarCardEl = null;

function regexEscape(s) { return String(s).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
function renderGrammarNote(p) {
  const annotations = [];
  // Only forms of three or more characters are auto-linked. Short particles
  // such as ya are explained only where the passage supplies an explicit note,
  // so an ordinary English word cannot accidentally become a Sanskrit target.
  for (const w of p.words || []) {
    if (w && w.iast && String(w.iast).length >= 3 && String(p.grammar).includes(w.iast)) {
      annotations.push({ label: String(w.iast), wi: w.i });
    }
  }
  for (const [label, note] of Object.entries(GRAMMAR_HELP)) {
    if (String(p.grammar).includes(label)) annotations.push({ label, note });
  }
  for (const a of p.grammar_annotations || []) {
    if (a && a.label && (a.note || a.wi != null)) annotations.push(a);
  }
  const unique = new Map();
  for (const a of annotations) if (!unique.has(a.label)) unique.set(a.label, a);
  const items = [...unique.values()].sort((a, b) => b.label.length - a.label.length);
  if (!items.length) return esc(p.grammar);
  const re = new RegExp(items.map(a => regexEscape(a.label)).join("|"), "g");
  let last = 0, out = "", match;
  while ((match = re.exec(p.grammar)) !== null) {
    out += esc(p.grammar.slice(last, match.index));
    const a = unique.get(match[0]);
    if (a.wi != null) {
      out += `<button class="grammar-ref" type="button" data-grammar-wi="${esc(a.wi)}" aria-label="Explain ${esc(a.label)}">${esc(a.label)}</button>`;
    } else {
      const id = `gn${++grammarNoteN}`;
      GRAMMAR_NOTES.set(id, { label: a.label, note: a.note });
      out += `<button class="grammar-ref" type="button" data-grammar-note="${id}" aria-label="Explain ${esc(a.label)}">${esc(a.label)}</button>`;
    }
    last = match.index + match[0].length;
  }
  return out + esc(p.grammar.slice(last));
}

/* ---------- word ↔ English highlight + card (CLICK ONLY) ---------- */
let sticky = null;
function scopeOf(span) { return span.closest("[data-wscope]"); }
const printedLookups = new WeakMap();
function wordsOf(span) {
  const sc = scopeOf(span); if (!sc) return null;
  if (span.dataset.wi?.startsWith("p")) {
    const lookup = printedLookups.get(sc.closest("[data-gita-words-bound]"));
    return lookup ? [lookup(sc,span.dataset.wi)] : null;
  }
  const ws = SCOPES[sc.dataset.wscope]; if (!ws) return null;
  const indices = new Set(String(span.dataset.wi || "").split(/\s+/).filter(Boolean));
  return ws.filter(w => indices.has(String(w.i)));
}
function wordOf(span) { return (wordsOf(span) || [])[0] || null; }
// Single entry point for opening the site glossary from the reader: dismiss the
// word-card first so it can never sit on top of and block the glossary, then
// delegate to the host popover (embedded) or our own (standalone, deprecated).
function openTermGlossary(key, anchor) {
  clearSticky();
  hideCard();
  // `fromReader` tells the host popover to (a) persist until explicitly closed
  // — no close-on-scroll / click-away — and (b) park itself in the side margin
  // rather than on top of the tapped word.
  if (HOST_GLOSSARY) HOST_GLOSSARY(key, anchor || ROOT, { fromReader: true });
  else openGlossary(key, anchor);
}
function activate(span) {
  const sc = scopeOf(span); if (!sc) return;
  const indices = new Set(String(span.dataset.wi || "").split(/\s+/).filter(Boolean));
  sc.querySelectorAll(".w").forEach(el => { if (indices.has(el.dataset.wi)) el.classList.add("hi"); });
  sc.querySelectorAll(".wsg").forEach(el => { if (el.dataset.wi.split(/\s+/).some(i => indices.has(i))) el.classList.add("hi"); });
  sc.querySelectorAll(".we").forEach(el => { if (el.dataset.wi.split(/\s+/).some(i => indices.has(i))) el.classList.add("hi"); });
  const words = wordsOf(span) || [];
  if (words.length > 1) showGroupCard(span, words);
  else if (words[0]) showCard(span, words[0]);
  if (cardEl && !cardEl.hidden) {
    cardEl.id = "reader-word";
    cardEl.setAttribute("role",cardEl.querySelector("button,a") ? "dialog" : "tooltip");
    cardEl.setAttribute("aria-label",span.textContent.trim());
    span.setAttribute("aria-describedby",cardEl.id);
  }
}
function deactivate(span) {
  if (span.getAttribute("aria-describedby") === "reader-word") span.removeAttribute("aria-describedby");
  const sc = scopeOf(span); if (!sc) return;
  const indices = new Set(String(span.dataset.wi || "").split(/\s+/).filter(Boolean));
  sc.querySelectorAll(".w").forEach(el => { if (indices.has(el.dataset.wi)) el.classList.remove("hi"); });
  sc.querySelectorAll(".wsg").forEach(el => { if (el.dataset.wi.split(/\s+/).some(i => indices.has(i))) el.classList.remove("hi"); });
  sc.querySelectorAll(".we").forEach(el => { if (el.dataset.wi.split(/\s+/).some(i => indices.has(i))) el.classList.remove("hi"); });
  hideCard();
}
function clearSticky() { if (sticky) { deactivate(sticky); sticky = null; } }

function pinWord(w) {
  hideGrammarCard();
  if (sticky === w) { clearSticky(); return; }
  if (sticky) deactivate(sticky);
  rememberScroll(w);
  sticky = w; activate(w);
}
// Hover highlights the corresponding word(s) in the other language WITHOUT
// opening the card (cards are click-only). Uses a separate .hl class so it
// never clobbers the pinned (.hi) selection.
function hoverSet(scopeEl, indices, on) {
  const set = new Set(indices);
  scopeEl.querySelectorAll(".w").forEach(el => { if (set.has(el.dataset.wi)) el.classList.toggle("hl", on); });
  scopeEl.querySelectorAll(".wsg").forEach(el => { if (el.dataset.wi.split(/\s+/).some(x => set.has(x))) el.classList.toggle("hl", on); });
  scopeEl.querySelectorAll(".we").forEach(el => { if (el.dataset.wi.split(/\s+/).some(x => set.has(x))) el.classList.toggle("hl", on); });
}
function hoverTargets(t) {
  const sc = t.closest("[data-wscope]"); if (!sc) return null;
  const idxs = t.classList.contains("w") ? [t.dataset.wi] : t.dataset.wi.split(/\s+/);
  return { sc, idxs };
}
let wordDismissalBound = false;
function wireWords() {
  if (!ROOT || ROOT.dataset.gitaWordsBound) return;
  ROOT.dataset.gitaWordsBound = "1";
  ROOT.addEventListener("mouseover", e => {
    const t = e.target.closest(".w, .we, .wsg"); if (!t) return;
    const h = hoverTargets(t); if (h) hoverSet(h.sc, h.idxs, true);
  });
  ROOT.addEventListener("mouseout", e => {
    const t = e.target.closest(".w, .we, .wsg"); if (!t) return;
    const h = hoverTargets(t); if (h) hoverSet(h.sc, h.idxs, false);
  });
  ROOT.addEventListener("click", e => {
    const grammarRef = e.target.closest(".grammar-ref");
    if (grammarRef) {
      e.stopPropagation();
      const wi = grammarRef.dataset.grammarWi;
      if (wi != null) {
        const section = grammarRef.closest(".article-passage");
        const word = section && section.querySelector(`.w[data-wi="${CSS.escape(wi)}"]`);
        if (word) pinWord(word);
      } else {
        const note = GRAMMAR_NOTES.get(grammarRef.dataset.grammarNote);
        if (note) showGrammarCard(grammarRef, note);
      }
      return;
    }
    const who = e.target.closest(".voice-who-link");
    if (who) { e.stopPropagation(); if (HOST_THINKER) HOST_THINKER(who.dataset.thinker); return; }
    const w = e.target.closest(".w");
    if (w) { e.stopPropagation(); pinWord(w); return; }
    // Click an English phrase → bidirectional highlight + word-card on its
    // Sanskrit word. The glossary opens ONLY from the card's "Explain …"
    // button, never directly from a word click (so the reader always sees the
    // card's morphology first, and the glossary never surprises them).
    const we = e.target.closest(".we, .wsg");
    if (we) {
      e.stopPropagation();
      const sc = we.closest("[data-wscope]"); if (!sc) return;
      pinWord(we);
    }
  });
  ROOT.addEventListener("keydown", e => {
    const w = e.target.closest(".w, .we, .wsg"); if (!w) return;
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      w.click();
      if (cardEl && !cardEl.hidden) {
        const action = cardEl.querySelector("button,a");
        if (action) action.focus({preventScroll:true});
      }
    }
  });
  // One shared overlay across chapter changes. Each root owns only its local handlers.
  if (wordDismissalBound) return;
  wordDismissalBound = true;
  document.addEventListener("click", e => {
    if (cardEl && cardEl.contains(e.target)) return;
    if (grammarCardEl && grammarCardEl.contains(e.target)) return;
    if (glossEl && glossEl.contains(e.target)) return;
    clearSticky();
    hideGrammarCard();
  });
  document.addEventListener("focusin", e => {
    if (sticky && !sticky.contains(e.target) && !cardEl?.contains(e.target)) clearSticky();
    if (comparisonTrigger && e.target !== comparisonTrigger && !grammarCardEl?.contains(e.target)) hideGrammarCard();
  });
  document.addEventListener("keydown", e => {
    if (e.key !== "Escape") return;
    if (glossEl) { closeGlossary(); return; }
    const origin = sticky || comparisonTrigger;
    clearSticky();
    hideGrammarCard();
    if (origin?.isConnected && (cardEl?.contains(e.target) || grammarCardEl?.contains(e.target))) origin.focus({preventScroll:true});
  });
  window.addEventListener("resize", clearWords);
  window.addEventListener("scroll", dismissCardsOnScroll, { passive: true, capture: true });
}

let cardEl = null;
let scrollAtOpen = new WeakMap();
function rememberScroll(anchor) {
  scrollAtOpen = new WeakMap();
  for (let node = anchor; node; node = node.parentElement) {
    scrollAtOpen.set(node, [node.scrollLeft,node.scrollTop]);
  }
}
function dismissCardsOnScroll(e) {
  // A focus or page jump may already have moved the pane before a card
  // opens, while its queued scroll event is still waiting for a frame.
  const owner = e.target === document ? document.scrollingElement : e.target;
  const start = scrollAtOpen.get(owner);
  if (start && start[0] === owner.scrollLeft && start[1] === owner.scrollTop) return;
  // A long word card scrolls independently. Moving the page still dismisses it.
  if ((cardEl && cardEl.contains(e.target)) || (grammarCardEl && grammarCardEl.contains(e.target))) return;
  clearSticky();
  hideCard();
  hideGrammarCard();
}
function ensureCard() {
  if (cardEl) return cardEl;
  cardEl = document.createElement("div");
  cardEl.className = "wcard"; cardEl.setAttribute("role", "tooltip"); cardEl.hidden = true;
  cardEl.addEventListener("wheel", event => {
    if (cardEl.scrollHeight <= cardEl.clientHeight) return;
    event.preventDefault();
    event.stopPropagation();
    cardEl.scrollTop += event.deltaY;
  }, { passive: false });
  document.body.appendChild(cardEl);
  return cardEl;
}
function analysisModeLabel(mode) {
  return {
    rooted_derivation: "Rooted derivation",
    compound_analysis: "Compound analysis",
    inflected_lexeme: "Inflected lexical form",
    indeclinable: "Indeclinable",
    title_or_work_reference: "Title or work reference",
    root_not_asserted: "No verbal root is asserted",
  }[mode] || "";
}

/* ---------- meaning layer and other readings (docs/GITA_CARD_MEANING_SCHEMA.md) ----------
   word.meaning = { image, lines[{cat, text, who, locus}], rendering, why, alternatives[] };
   verse.forks[] gain { words[], display }. Every field is optional: a card or
   verse without them renders exactly as before. Loci and fork construals stay
   in the data; only reader-facing text is shown. */
const MEANING_LABEL = {   // the closed category list, in display order
  formation: "Formation", lexical: "Dictionary", nirvacana: "Etymology",
  commentator: "Commentator", usage: "In the Gītā", reception: "Translators",
  synthesis: "This site’s reading",
};
const MEANING_ORDER = Object.keys(MEANING_LABEL);
const CARD_MEANING_LINES = 3;     // card size rule: at most three short lines inline,
const CARD_MEANING_CHARS = 120;   // the rest (and the reasoning) open in the panel
function meaningLines(meaning) {
  const lines = meaning && Array.isArray(meaning.lines) ? meaning.lines : [];
  return lines
    .filter(l => l && MEANING_LABEL[l.cat] && String(l.text || "").trim())
    .map((l, n) => ({ l, n }))
    .sort((a, b) => (MEANING_ORDER.indexOf(a.l.cat) - MEANING_ORDER.indexOf(b.l.cat)) || (a.n - b.n))
    .map(x => x.l);
}
function meaningWho(l) { return l.who ? ` <span class="wm-who">— ${esc(l.who)}</span>` : ""; }

// Verse forks with reader-facing text, keyed by the card they name. Rebuilt per render.
let WORD_FORKS = new WeakMap();
function indexWordForks(verses) {
  WORD_FORKS = new WeakMap();
  for (const v of verses || []) for (const f of v.forks || []) {
    if (!f || !f.display || !Array.isArray(f.words)) continue;
    for (const i of f.words) {
      const w = (v.words || []).find(x => x.i === i);
      if (!w) continue;
      if (!WORD_FORKS.has(w)) WORD_FORKS.set(w, []);
      WORD_FORKS.get(w).push(f.display);
    }
  }
}

// The site's term policy, keyed by lemma → senses → { policy, english[], iast }.
// Cards carry only term { lemma, sense }; the note appears once the policy is loaded.
let TERM_POLICY = null, TERM_POLICY_URL = "";
function loadTermPolicy(verses) {
  if (typeof fetch !== "function" || !(verses || []).some(v => (v.words || []).some(w => w.term))) return;
  const url = GLOSS_BASE + "term_policy.json";
  if (url === TERM_POLICY_URL) return;
  TERM_POLICY_URL = url; TERM_POLICY = null;
  fetch(url).then(r => (r.ok ? r.json() : null)).then(p => {
    if (url === TERM_POLICY_URL) TERM_POLICY = p && p.terms ? p.terms : null;
  }).catch(() => { if (url === TERM_POLICY_URL) TERM_POLICY_URL = ""; });
}
function termNote(term) {
  if (!term || !TERM_POLICY) return "";
  const row = TERM_POLICY[term.lemma], sense = row && row.senses && row.senses[term.sense];
  if (!sense) return "";
  if (sense.policy === "preserve") return "Kept in Sanskrit across the Gītā";
  const english = Array.isArray(sense.english) ? sense.english[0] : sense.english;
  return sense.policy === "translate" && english ? `Rendered ‘${english}’ throughout` : "";
}
function termHtml(w) { const t = termNote(w.term); return t ? `<div class="wc-term">${esc(t)}</div>` : ""; }
function sandhiHtml(w) { return w.sandhi ? `<span class="wc-gram-sandhi">sandhi: ${esc(w.sandhi)}</span>` : ""; }

function wordMeaningHtml(w) {
  const m = w.meaning;
  if (!m || typeof m !== "object") return "";
  const lines = meaningLines(m);
  const inline = lines.filter(l => String(l.text).length <= CARD_MEANING_CHARS).slice(0, CARD_MEANING_LINES);
  const alternatives = (Array.isArray(m.alternatives) ? m.alternatives : []).filter(Boolean);
  const more = lines.length > inline.length || m.why;
  const out = [];
  if (m.image) out.push(`<div class="wm-image">${esc(m.image)}</div>`);
  if (inline.length) out.push(`<div class="wc-sec">Meanings</div><ul class="wm-lines">${inline.map(l =>
    `<li><span class="wm-cat">${esc(MEANING_LABEL[l.cat])}</span> <span class="wm-text">${esc(l.text)}</span>${meaningWho(l)}</li>`).join("")}</ul>`);
  if (alternatives.length) out.push(`<div class="wm-alt">Also rendered: ${alternatives.map(esc).join(" · ")}</div>`);
  if (more) out.push(`<button class="wm-more" type="button" data-mwi="${esc(w.i)}" aria-haspopup="dialog">All meanings (${lines.length}) →</button>`);
  return out.length ? `<div class="wc-meaning">${out.join("")}</div>` : "";
}
function wordReadingsHtml(w) {
  const displays = WORD_FORKS.get(w);
  return displays && displays.length
    ? `<div class="wc-readings"><div class="wc-sec">Other readings</div><ul>${displays.map(d => `<li>${esc(d)}</li>`).join("")}</ul></div>`
    : "";
}
function verseReadingsHtml(v) {
  const open = (v.forks || []).filter(f => f && f.open === true && f.display);
  if (!open.length) return "";
  return `<details class="verse-readings"><summary>Other readings (${open.length})</summary><ul>${open.map(f => `<li>${esc(f.display)}</li>`).join("")}</ul></details>`;
}
function meaningPanelHtml(w) {
  const m = w.meaning || {};
  const lines = meaningLines(m);
  const groups = MEANING_ORDER.map(cat => [cat, lines.filter(l => l.cat === cat)]).filter(([, ls]) => ls.length);
  const term = termNote(w.term);
  const alternatives = (Array.isArray(m.alternatives) ? m.alternatives : []).filter(Boolean);
  const readings = WORD_FORKS.get(w) || [];
  return `<button class="gp-x" type="button" aria-label="Close meanings">×</button>
    <div class="gp-term" id="gpTerm" lang="sa-Latn">${esc(w.iast)}</div>
    ${w.gloss ? `<div class="gp-lit">${esc(w.gloss)}</div>` : ""}
    ${term ? `<p class="gp-def">${esc(term)}</p>` : ""}
    ${m.image ? `<p class="gp-def wm-image">${esc(m.image)}</p>` : ""}
    ${groups.length ? `<div class="gp-schools">${groups.map(([cat, ls]) =>
      `<div class="gp-row"><span class="gp-school">${esc(MEANING_LABEL[cat])}</span>${ls.map(l =>
        `<span class="gp-def">${esc(l.text)}${meaningWho(l)}</span>`).join("")}</div>`).join("")}</div>` : ""}
    ${m.why ? `<div class="gp-note"><span class="gp-note-label">${m.rendering ? `Why ‘${esc(m.rendering)}’` : "This rendering"}</span>${esc(m.why)}</div>` : ""}
    ${alternatives.length ? `<div class="gp-note"><span class="gp-note-label">Also rendered</span>${alternatives.map(esc).join(" · ")}</div>` : ""}
    ${readings.length ? `<div class="gp-note"><span class="gp-note-label">Other readings</span><ul class="wm-readings">${readings.map(d => `<li>${esc(d)}</li>`).join("")}</ul></div>` : ""}`;
}
// "All meanings" opens the persistent reference panel, after dismissing the
// card (as "Explain" does), so the panel never sits under the card.
function bindMeaningButtons(card, span, words) {
  card.querySelectorAll(".wm-more").forEach(btn => btn.addEventListener("click", ev => {
    ev.stopPropagation();
    const w = words.find(x => String(x.i) === btn.dataset.mwi);
    if (!w) return;
    clearSticky();
    hideCard();
    presentPanel(meaningPanelHtml(w), span);
  }));
}

function showGroupCard(span, words) {
  const card = ensureCard();
  const rows = [
    `<div class="wc-top"><span class="wc-word" lang="${span.matches(".we") ? "en" : "sa-Deva"}">${esc(span.textContent.trim())}</span></div>`,
    `<div class="wc-mean">${esc(span.dataset.groupGloss || (span.matches(".we") ? words.map(w=>w.iast).join(" · ") : `Printed sandhi surface: ${words.length} grammatical words`))}</div>`,
  ];
  for (const w of words) {
    const details = [];
    if (w.morph) details.push(plainMorph(w.morph));
    if (w.stem) details.push(`stem: ${w.stem}`);
    if (w.affix) details.push(`formation: ${w.affix}`);
    if (w.root && w.rootGloss) details.push(`${w.root}: ${w.rootGloss}`);
    if (w.sandhi) details.push(`sandhi: ${w.sandhi}`);
    const parts = w.parts && w.parts.length
      ? `<div class="wc-parts">${w.parts.map(p => `<span class="wc-part"><span class="wc-pf" lang="sa-Latn">${esc(p.form)}</span>${p.gloss ? `<span class="wc-pg">${esc(p.gloss)}</span>` : ""}</span>`).join("")}</div>`
      : "";
    const mode = analysisModeLabel(w.analysis_mode);
    rows.push(`<div class="wc-group-entry">
      <div class="wc-top"><span class="wc-word" lang="sa-Latn">${esc(w.iast)}</span></div>
      <div class="wc-mean">${esc(w.gloss)}</div>${termHtml(w)}
      ${mode ? `<div class="wc-analysis">${esc(mode)}</div>` : ""}
      ${parts}
      ${details.length ? `<div class="wc-gram">${details.map(esc).join("<br>")}</div>` : ""}${wordMeaningHtml(w)}${wordReadingsHtml(w)}
    </div>`);
  }
  card.innerHTML = rows.join("");
  card.style.visibility = "hidden"; card.hidden = false;
  card.scrollTop = 0;
  place(card, span); card.style.visibility = "visible";
  bindMeaningButtons(card, span, words);
}
function showCard(span, w) {
  const card = ensureCard();
  const rows = [];
  if (w.printed) {
    rows.push(`<div class="wc-top"><span class="wc-word" lang="sa-Deva">${esc(w.deva)}</span>
      ${w.iast ? `<span class="wc-word" lang="sa-Latn">${esc(w.iast)}</span>` : ""}</div>`);
    if (w.parallel || w.examples.length) rows.push('<div class="wc-gram">Same spelling elsewhere</div>');
    if (w.parallel) {
      rows.push(`<div class="wc-mean"><strong>${esc(w.parallel.source)}</strong></div>
        <div class="wc-parts">${w.parallel.parts.map(part =>
          `<span class="wc-part"><span class="wc-pf" lang="sa-Latn">${esc(part.iast)}</span>
           <span class="wc-pg">${esc(part.gloss)}</span></span>`).join("")}</div>`);
    }
    for (const example of w.examples) {
      rows.push(`<div class="wc-mean"><strong>${esc(example.source)}</strong> · ${esc(example.gloss)}</div>
        <div class="wc-gram">${esc(plainMorph(example.morph))}${example.root ? "<br>"+esc(example.root) : ""}</div>`);
    }
    if (w.context) {
      const label = w.inGloss ? "Translation of the passage Ānandagiri glosses" : "Passage translation";
      rows.push(`<div class="wc-context wc-mean"><strong>${label}</strong><br>${esc(w.context)}</div>`);
    }
  } else {
    rows.push(`<div class="wc-top"><span class="wc-word" lang="sa-Latn">${esc(w.iast)}</span></div>`);
    rows.push(`<div class="wc-mean">${w.lexical ? "Lexical sense · " : ""}${esc(w.gloss)}</div>`);
  }
  rows.push(termHtml(w));
  const mode = analysisModeLabel(w.analysis_mode);
  if (mode) rows.push(`<div class="wc-analysis">${esc(mode)}</div>`);
  const parts = w.parts && w.parts.length ? w.parts
    : (w.compound && w.compound.members ? w.compound.members.map(f => ({ form: f, gloss: "" })) : null);
  if (parts && (parts.length > 1 || (parts[0] && parts[0].gloss))) {
    rows.push(`<div class="wc-parts">${parts.map(p =>
      `<span class="wc-part"><span class="wc-pf" lang="sa-Latn">${esc(p.form)}</span>${p.gloss ? `<span class="wc-pg">${esc(p.gloss)}</span>` : ""}</span>`).join("")}</div>`);
  }
  // Sanskrit verbal root, shown only when illuminating (friend-style: "√kṛ: to do,
  // make…"). Plain gloss-list only — cognates and etymology stay behind "Explain".
  if (w.root && w.rootGloss) {
    rows.push(`<div class="wc-root"><span class="wc-pf" lang="sa-Latn">${esc(w.root)}</span><span class="wc-pg">${esc(w.rootGloss)}</span></div>`);
  }
  const gram = [];
  if (w.morph) { const plain = plainMorph(w.morph); const cs = caseSense(plain);
    gram.push(`<span class="wc-gram-main">${esc(plain)}</span>${cs ? ` <span class="wc-gram-sense">→ “${esc(cs)}”</span>` : ""}`); }
  if (w.stem) gram.push(`<span class="wc-gram-stem">stem: <span lang="sa-Latn">${esc(w.stem)}</span></span>`);
  if (w.affix) gram.push(`<span class="wc-gram-affix">formation: ${esc(w.affix)}</span>`);
  if (w.karaka) gram.push(`<span class="wc-gram-karaka">syntax: ${esc(w.karaka)}</span>`);
  if (w.compound) gram.push(`<span class="wc-gram-cmp">${esc(w.compound.type)}: <span lang="sa-Latn">${esc(w.compound.vigraha)}</span></span>`);
  if (w.sandhi) gram.push(sandhiHtml(w));
  if (gram.length) rows.push(`<div class="wc-gram">${gram.join("<br>")}</div>`);
  rows.push(wordMeaningHtml(w));
  if (w.note) rows.push(`<div class="wc-note">${esc(w.note)}</div>`);
  if (w.dhatupatha) {
    const d = w.dhatupatha;
    rows.push(`<div class="wc-note">Dhātupāṭha ${esc(d.locus)} · <span lang="sa-Deva">${esc(d.aupadeshika_devanagari)} ${esc(d.artha_sanskrit)}</span></div>`);
  }
  rows.push(wordReadingsHtml(w));
  // "Explain …" links. A compound is glossed by its parts, so link to each
  // sub-term that has a glossary entry (labelled by the sub-term it opens, not by
  // the whole inflected word). Single, self-contained terms link to themselves.
  if (HOST_RESOLVE) {
    const seen = new Set(), targets = [];
    const add = (r) => { if (r && r.key && !seen.has(r.key)) { seen.add(r.key); targets.push(r); } };
    (w.parts || []).forEach(p => add(HOST_RESOLVE(p.form)));
    if (w.glossaryKey) add(HOST_RESOLVE(w.glossaryKey));
    if (targets.length) rows.push(`<div class="wc-gls">${targets.map(t =>
      `<button class="wc-gl" data-term="${esc(t.key)}" type="button">Explain ‘<span lang="sa-Latn">${esc(t.iast)}</span>’ →</button>`).join("")}</div>`);
  } else if (w.glossaryKey) {
    rows.push(`<button class="wc-gl" data-term="${esc(w.glossaryKey)}" type="button">Explain ‘<span lang="sa-Latn">${esc(w.iast)}</span>’ →</button>`);
  }
  card.innerHTML = rows.join("");
  card.style.visibility = "hidden"; card.hidden = false;
  card.scrollTop = 0;
  place(card, span); card.style.visibility = "visible";
  card.querySelectorAll(".wc-gl").forEach(gl => gl.addEventListener("click", ev => {
    ev.stopPropagation();
    // openTermGlossary dismisses the word-card before the glossary opens, so the
    // card never sits on top of / blocks the popover (worst on mobile).
    openTermGlossary(gl.dataset.term, span);
  }));
  bindMeaningButtons(card, span, [w]);
}
function hideCard() { if (cardEl) cardEl.hidden = true; }

function ensureGrammarCard() {
  if (grammarCardEl) return grammarCardEl;
  grammarCardEl = document.createElement("div");
  grammarCardEl.className = "wcard grammar-card";
  grammarCardEl.setAttribute("role", "tooltip");
  grammarCardEl.hidden = true;
  document.body.appendChild(grammarCardEl);
  return grammarCardEl;
}
function showGrammarCard(anchor, note) {
  clearSticky();
  rememberScroll(anchor);
  const card = ensureGrammarCard();
  card.innerHTML = `<div class="wc-top"><span class="wc-word" lang="sa-Latn">${esc(note.label)}</span></div><div class="wc-mean">${esc(note.note)}</div>`;
  card.style.visibility = "hidden";
  card.hidden = false;
  place(card, anchor);
  card.style.visibility = "visible";
}
let comparisonTrigger = null;
function comparePassage(anchor, lines, event) {
  const closing = comparisonTrigger === anchor;
  clearWords();
  if (closing) return;
  const card = ensureGrammarCard();
  card.id = "reader-passage-comparison";
  card.classList.add("passage-comparison");
  card.replaceChildren(...lines.map(({lang, text}) => {
    const p = document.createElement("p");
    p.lang = lang;
    p.textContent = text;
    return p;
  }));
  rememberScroll(anchor);
  comparisonTrigger = anchor;
  anchor.setAttribute("aria-expanded", "true");
  anchor.setAttribute("aria-describedby", card.id);
  card.hidden = false;
  card.scrollTop = 0;
  // A long passage can span several viewports. Protect the selected line,
  // not the entire block, when finding room for a comparison.
  const rect = anchor.getBoundingClientRect();
  const x = event.detail ? event.clientX : rect.left + rect.width / 2;
  const y = event.detail ? event.clientY : Math.max(40, Math.min(innerHeight / 2, rect.top + 12));
  const point = new DOMRect(x, y - 10, 1, 20);
  place(card, anchor, point);
}
function hideGrammarCard() {
  if (grammarCardEl) grammarCardEl.hidden = true;
  if (comparisonTrigger) {
    comparisonTrigger.setAttribute("aria-expanded", "false");
    comparisonTrigger.removeAttribute("aria-describedby");
    comparisonTrigger = null;
    grammarCardEl.classList.remove("passage-comparison");
  }
}

function protectedWordRects(anchor) {
  const scope = anchor.closest("[data-wscope]") || ROOT || document;
  const nodes = [...scope.querySelectorAll(".hi")];
  if (!nodes.includes(anchor)) nodes.push(anchor);
  return nodes.flatMap(node => [...node.getClientRects()]).filter(rect =>
    rect.width > 0 && rect.height > 0 && rect.bottom > 0 && rect.top < window.innerHeight
  );
}

function place(el, anchor, point) {
  const anchorRect = point || anchor.getBoundingClientRect();
  const viewportWidth = document.documentElement.clientWidth;
  const viewportHeight = window.innerHeight;
  const margin = 10;
  const gap = 10;
  const rootTop = ROOT?.getBoundingClientRect().top;
  const safeTop = Math.max(margin, Number.isFinite(rootTop) ? rootTop : margin);
  const safeBottom = viewportHeight - margin;

  el.style.maxHeight = "";
  el.style.left = "0px";
  el.style.top = "0px";
  let cardRect = el.getBoundingClientRect();
  const protectedRects = point ? [point] : protectedWordRects(anchor);
  const bounds = protectedRects.reduce((box, rect) => ({
    left: Math.min(box.left, rect.left),
    right: Math.max(box.right, rect.right),
    top: Math.min(box.top, rect.top),
    bottom: Math.max(box.bottom, rect.bottom),
  }), { left: anchorRect.left, right: anchorRect.right, top: anchorRect.top, bottom: anchorRect.bottom });

  const clampLeft = left => Math.max(margin, Math.min(viewportWidth - cardRect.width - margin, left));
  const clampTop = top => Math.max(safeTop, Math.min(safeBottom - cardRect.height, top));
  const overlapsProtected = candidate => protectedRects.some(rect => !(
    candidate.left + cardRect.width <= rect.left
    || candidate.left >= rect.right
    || candidate.top + cardRect.height <= rect.top
    || candidate.top >= rect.bottom
  ));
  const fitsViewport = candidate => candidate.left >= margin
    && candidate.left + cardRect.width <= viewportWidth - margin
    && candidate.top >= safeTop
    && candidate.top + cardRect.height <= safeBottom;
  const centeredLeft = clampLeft(anchorRect.left + anchorRect.width / 2 - cardRect.width / 2);
  const centeredTop = clampTop(anchorRect.top + anchorRect.height / 2 - cardRect.height / 2);
  const candidates = [
    { left: centeredLeft, top: bounds.top - cardRect.height - gap },
    { left: centeredLeft, top: bounds.bottom + gap },
    { left: bounds.left - cardRect.width - gap, top: centeredTop },
    { left: bounds.right + gap, top: centeredTop },
  ];
  let chosen = candidates.find(candidate => fitsViewport(candidate) && !overlapsProtected(candidate));

  if (!chosen) {
    const topRoom = Math.max(0, bounds.top - gap - safeTop);
    const bottomRoom = Math.max(0, safeBottom - bounds.bottom - gap);
    const useBottom = bottomRoom >= topRoom;
    const availableHeight = Math.max(1, useBottom ? bottomRoom : topRoom);
    el.style.maxHeight = `${Math.min(cardRect.height, availableHeight)}px`;
    cardRect = el.getBoundingClientRect();
    chosen = {
      left: clampLeft(anchorRect.left + anchorRect.width / 2 - cardRect.width / 2),
      top: useBottom ? bounds.bottom + gap : bounds.top - gap - cardRect.height,
    };
  }

  el.style.left = `${chosen.left + window.scrollX}px`;
  el.style.top = `${chosen.top + window.scrollY}px`;
}

// Side-pin the glossary into the page margin (viewport-fixed) so it never
// covers the text being read and stays put while scrolling. Prefers the wider
// margin; clamps to the viewport. On narrow screens it docks flush to the right
// edge near the top, which the CSS widens to a near-full-width sheet.
function placeGlossarySide(el, anchor) {
  el.style.position = "fixed";
  el.style.left = "0px"; el.style.top = "0px";
  const er = el.getBoundingClientRect();
  const vw = document.documentElement.clientWidth;
  const vh = window.innerHeight;
  const margin = 12;
  const col = ROOT ? ROOT.getBoundingClientRect() : null;
  const ar = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : null;
  let left;
  if (col && (vw - col.right) >= er.width + margin * 2) {
    left = col.right + margin;                          // park in the right margin
  } else if (col && col.left >= er.width + margin * 2) {
    left = col.left - er.width - margin;                // …or the left margin
  } else {
    left = vw - er.width - margin;                      // narrow: flush right
  }
  left = Math.max(margin, Math.min(left, vw - er.width - margin));
  let top = ar ? Math.min(ar.top, vh - er.height - margin) : margin;
  top = Math.max(margin, top);
  el.style.left = left + "px"; el.style.top = top + "px";
}

function wireVoiceBar() {
  const barEl = ROOT.querySelector(".voicebar") || document.querySelector("#voicebarSlot .voicebar");
  if (!barEl) return;
  barEl.addEventListener("click", e => { const chip = e.target.closest(".vchip"); if (chip) toggleVoice(chip.dataset.voice); });
}

/* ---------- recitation player + karaoke ---------- */
// One <audio> per reading instance, created lazily on first render. It is NOT
// in the DOM tree of the reader (so re-rendering the reader never orphans a
// playing clip); we keep a single module-level element and reset it.
let AUDIO = null;          // HTMLAudioElement
let AUDIO_EVENTS = null;
let MEDIA_SESSION = null;

function stopAudio() {
  MEDIA_SESSION?.release();
  AUDIO?.pause();
  segLimit = null;
  setActiveVerse(null);
}
let segLimit = null;       // when set, playback pauses at this time (per-verse play)
let activeLocus = null;    // currently-highlighted verse

function ensureAudio() {
  if (AUDIO) return AUDIO;
  AUDIO = document.createElement("audio");
  AUDIO.id = "gitaAudio";
  AUDIO.preload = "metadata";
  AUDIO.style.display = "none";
  document.body.appendChild(AUDIO);   // attached so the media element stays alive across re-renders
  return AUDIO;
}

function setActiveVerse(locus) {
  if (locus === activeLocus) return;
  if (activeLocus) {
    const prev = document.getElementById("v-" + activeLocus);
    if (prev) prev.classList.remove("is-reciting");
  }
  activeLocus = locus;
  if (!locus) return;
  const el = document.getElementById("v-" + locus);
  if (el) el.classList.add("is-reciting");
}

function locusAt(t) {
  if (!hasAudio()) return null;
  for (const seg of AUDIO_MANIFEST.verses) {
    if (t >= seg.start && t < seg.end) return seg.locus;
  }
  return null;
}

function wireRecitation() {
  if (!hasAudio()) return;
  const bar   = ROOT.querySelector("#reciteBar") || document.getElementById("reciteBar");
  if (!bar) return;
  const playBtn = bar.querySelector("#rbPlay");
  const backBtn = bar.querySelector("#rbBack");
  const fwdBtn  = bar.querySelector("#rbFwd");
  const progEl  = bar.querySelector("#rbProgress");
  const barEl   = bar.querySelector("#rbBar");
  const timeEl  = bar.querySelector("#rbTime");

  const audio = ensureAudio();
  AUDIO_EVENTS = new AbortController();
  const onAudio = (name, callback) => audio.addEventListener(name, callback, { signal: AUDIO_EVENTS.signal });
  const src = AUDIO_BASE + AUDIO_MANIFEST.src;
  // (Re)point the element at this reading's clip without restarting if same.
  if (!audio.src.endsWith(src)) { audio.src = src; }
  segLimit = null;
  activeLocus = null;

  const total = () => Number.isFinite(audio.duration) && audio.duration > 0
    ? audio.duration : AUDIO_MANIFEST.verses[AUDIO_MANIFEST.verses.length - 1].end;
  const paint = () => {
    const dur = total();
    const pct = dur ? Math.max(0, Math.min(100, (audio.currentTime / dur) * 100)) : 0;
    barEl.style.width = pct + "%";
    progEl.setAttribute("aria-valuenow", Math.round(pct));
    timeEl.innerHTML = `${fmtTime(audio.currentTime)} / ${fmtTime(dur)}`;
  };

  // Single play/pause: always resumes from where playback last stopped. Clears
  // any per-verse limit so pressing play after a one-verse clip keeps going.
  playBtn.addEventListener("click", () => {
    if (audio.paused) { segLimit = null; audio.play().catch(() => {}); }
    else audio.pause();
  });
  const skip = (delta) => {
    const dur = total(); if (!dur) return;
    segLimit = null;
    audio.currentTime = Math.max(0, Math.min(dur, audio.currentTime + delta));
    paint();
  };
  backBtn.addEventListener("click", () => skip(-10));
  fwdBtn.addEventListener("click", () => skip(10));

  onAudio("play",  () => { playBtn.classList.add("is-playing");    playBtn.setAttribute("aria-label", "Pause"); bar.classList.add("is-playing"); });
  onAudio("pause", () => { playBtn.classList.remove("is-playing"); playBtn.setAttribute("aria-label", "Play");  bar.classList.remove("is-playing"); });
  onAudio("loadedmetadata", paint);
  onAudio("ended", () => { segLimit = null; setActiveVerse(null); paint(); });

  onAudio("timeupdate", () => {
    if (segLimit != null && audio.currentTime >= segLimit) {
      audio.pause();
      segLimit = null;
    }
    if (!isDragging) paint();
    const loc = locusAt(audio.currentTime);
    if (loc !== activeLocus) {
      setActiveVerse(loc);
      // Gentle auto-scroll only during continuous (non-segment) play.
      if (loc && segLimit == null && !audio.paused) {
        const el = document.getElementById("v-" + loc);
        if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }
  });

  // Drag-to-seek (pointer events unify mouse + touch). Seeking clears any
  // per-verse limit so the listener can scrub freely.
  let isDragging = false;
  const seekFromPointer = e => {
    const dur = total(); if (!dur) return;
    const r = progEl.getBoundingClientRect();
    const pct = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
    segLimit = null;
    audio.currentTime = pct * dur;
    barEl.style.width = (pct * 100) + "%";
    paint();
  };
  progEl.addEventListener("pointerdown", e => {
    isDragging = true; segLimit = null;
    try { progEl.setPointerCapture(e.pointerId); } catch (_) {}
    seekFromPointer(e);
  });
  progEl.addEventListener("pointermove", e => { if (isDragging) seekFromPointer(e); });
  const endDrag = e => {
    if (!isDragging) return;
    isDragging = false;
    try { progEl.releasePointerCapture(e.pointerId); } catch (_) {}
  };
  progEl.addEventListener("pointerup", endDrag);
  progEl.addEventListener("pointercancel", endDrag);
  progEl.addEventListener("keydown", e => {
    const dur = total(); if (!dur) return;
    if (e.key === "ArrowRight") { audio.currentTime = Math.min(dur, audio.currentTime + 5); segLimit = null; paint(); e.preventDefault(); }
    else if (e.key === "ArrowLeft") { audio.currentTime = Math.max(0, audio.currentTime - 5); segLimit = null; paint(); e.preventDefault(); }
  });

  MEDIA_SESSION = window.VedantaMediaSession?.attach(audio, {
    metadata: {
      title: document.getElementById("dpTabTitle")?.textContent || document.title,
      artist: AUDIO_MANIFEST.reciter || "",
      album: "Vedānta",
      artwork: [{ src: new URL("/assets/icon-192.png", location.href).href, sizes: "192x192", type: "image/png" }],
    },
    duration: total,
    beforePlay: () => { segLimit = null; },
    onSeek: () => { segLimit = null; paint(); setActiveVerse(locusAt(audio.currentTime)); },
  });

  // Per-verse ▶ — play just [start,end]; clicking the active one pauses.
  // Guard against duplicate binding when the reader re-renders into the same
  // persistent ROOT element (embedded Article pane).
  if (!ROOT.dataset.reciteBound) {
    ROOT.dataset.reciteBound = "1";
    ROOT.addEventListener("click", e => {
      const btn = e.target.closest(".verse-play");
      if (!btn || !AUDIO) return;
      e.stopPropagation();
      const seg = AUDIO_SEG[btn.dataset.locus];
      if (!seg) return;
      const playingThis = !AUDIO.paused && activeLocus === seg.locus;
      if (playingThis) { AUDIO.pause(); return; }
      segLimit = seg.end;
      AUDIO.currentTime = seg.start;
      AUDIO.play().catch(() => {});
    });
  }

  // Spacebar play/pause when not typing in a field. Bound once per page; it
  // reads the current AUDIO so it stays correct across re-renders.
  if (!window.__gitaSpaceBound) {
    window.__gitaSpaceBound = true;
    document.addEventListener("keydown", e => {
      if (e.key !== " " && e.code !== "Space") return;
      if (!AUDIO || !document.getElementById("reciteBar")) return;
      const t = e.target;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable || (t.classList && t.classList.contains("rb-progress")))) return;
      e.preventDefault();
      if (AUDIO.paused) { segLimit = null; AUDIO.play().catch(() => {}); }
      else AUDIO.pause();
    });
  }

  paint();
}

/* ---------- glossary popover ---------- */
const glossCache = new Map();
async function loadGloss(key) {
  if (glossCache.has(key)) return glossCache.get(key);
  let e = null;
  try { const r = await fetch(GLOSS_BASE + key + ".json"); if (r.ok) e = await r.json(); } catch (_) {}
  glossCache.set(key, e); return e;
}
let glossEl = null, glossReturn = null;
async function openGlossary(key, anchor) {
  const e = await loadGloss(key);
  let html;
  if (!e) html = `<button class="gp-x" aria-label="Close glossary">×</button><div class="gp-term" id="gpTerm">${esc(key)}</div><p class="gp-def">No glossary entry yet.</p>`;
  else {
    const isPlaceholderDef = (t) => {
      const x = String(t || "").trim();
      return x === "" || x === "NOT-APPLICABLE" || x === "NOT-APPLICABLE." || x === "[NOT YET RETRIEVED]";
    };
    const stripMarker = (t) => String(t || "").replace(/^\[NOT YET RETRIEVED\]\s*/, "");
    const perSchool = (e.per_school || []).filter(s => !isPlaceholderDef(s.definition)).map(s =>
      `<div class="gp-row"><span class="gp-school">${esc(s.school)}</span><span class="gp-def">${mdInline(stripMarker(s.definition))}</span></div>`).join("");
    const cog = e.cognates;
    const cogClass = (lang) => {
      const l = String(lang || "").toLowerCase();
      if (l.includes("greek")) return "cog-greek";
      if (l.includes("latin")) return "cog-latin";
      return "cog-other";
    };
    const cognates = (cog && cog.items && cog.items.length)
      ? `<div class="gp-cognates"><span class="gp-cog-label">Cognates</span> <span class="gp-cog-tags">${cog.items.map(i => `<span class="gp-cog-tag ${cogClass(i.lang)}">${esc(i.lang)} <i>${esc(i.form)}</i></span>`).join("")}</span></div>`
      : "";
    const th = e.textual_history;
    const stripParen = (s) => String(s || "").replace(/\s*\([^)]*\)\s*/g, " ").trim();
    const cites = (th && th.stages || []).map(s => stripParen(s.locus)).filter(Boolean);
    const history = (th && th.summary)
      ? `<div class="gp-history"><span class="gp-note-label">Across the texts</span>
           <div class="gp-history-summary">${mdInline(th.summary)}</div>
           ${cites.length ? `<div class="gp-history-cites">${cites.map(c => `<span class="gp-cite">${esc(c)}</span>`).join("")}</div>` : ""}</div>`
      : "";
    html = `<button class="gp-x" aria-label="Close glossary">×</button>
      <div class="gp-term" id="gpTerm" lang="sa-Latn">${esc(e.term_iast || key)}</div>
      ${e.literal ? `<div class="gp-lit">${mdInline(e.literal)}</div>` : ""}
      ${cognates}
      ${e.invariant_definition ? `<p class="gp-def">${mdInline(e.invariant_definition)}</p>` : ""}
      ${perSchool ? `<div class="gp-schools">${perSchool}</div>` : ""}
      ${history}
      ${e.translator_note ? `<div class="gp-note"><span class="gp-note-label">Translator note</span>${mdInline(e.translator_note)}</div>` : ""}`;
  }
  presentPanel(html, anchor);
}
// The reader's persistent reference panel: one at a time, side-pinned, kept
// while reading; × or Escape closes it and returns focus to its origin.
function presentPanel(html, anchor) {
  closeGlossary(); glossReturn = anchor || null;
  glossEl = document.createElement("div");
  glossEl.className = "gpop"; glossEl.setAttribute("role", "dialog"); glossEl.setAttribute("aria-labelledby", "gpTerm");
  glossEl.innerHTML = html;
  document.body.appendChild(glossEl);
  placeGlossarySide(glossEl, anchor);
  const x = glossEl.querySelector(".gp-x"); x.addEventListener("click", closeGlossary); x.focus();
}
function closeGlossary() {
  if (!glossEl) return;
  glossEl.remove(); glossEl = null;
  if (glossReturn && glossReturn.focus) { try { glossReturn.focus(); } catch (_) {} }
  glossReturn = null;
}
// The glossary persists until the user explicitly closes it (× button or
// Escape). It deliberately does NOT close on scroll or click-away, so a reader
// can scroll the text while keeping a term's definition open beside it.

/* ---------- expose ---------- */
function bindWords(root, options) {
  ROOT = root;
  options = options || {};
  HOST_GLOSSARY = options.onGlossary || null;
  HOST_THINKER = options.onThinker || null;
  HOST_LINKIFY = options.linkifyGlossary || null;
  HOST_RESOLVE = options.glossaryResolve || null;
  if (options.printedLookup) printedLookups.set(root,options.printedLookup);
  wireWords();
}

function clearWords({returnFocus = false} = {}) {
  const origin = sticky || comparisonTrigger;
  clearSticky();
  hideCard();
  hideGrammarCard();
  if (returnFocus && origin?.isConnected) origin.focus({preventScroll:true});
}

window.GitaReader = { commentaryVoices, renderVoiceBlock, renderVoiceBar, comparePassage, stopAudio, render, renderPassages, interactiveBlock, interactiveInline, bindWords, clearWords, repositionCard: place };

// Standalone page bootstrap (no-op inside the app, where #gitaRoot is absent).
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("gitaRoot");
  if (!root) return;
  // A standalone page may declare which reading it is via window.GITA_READING
  // ({ data, backSlug }); with none declared this is the sthitaprajña page and
  // the window.GITA_* globals are the reading.
  const reading = window.GITA_READING || {};
  render(root, {
    glossaryBase: "../../data/glossary/", audioBase: "",
    voicebarSlot: document.getElementById("voicebarSlot"),
    data: reading.data,
  });
  const backSlug = reading.backSlug || "gita-sthitaprajna";
  const b = document.getElementById("gitaClose");
  if (b) b.addEventListener("click", () => { window.location.href = "../../#/article/" + backSlug; });
  buildVerseRail(root);
});

// Standalone-only: build the left verse-navigation rail from the rendered verses,
// and keep the active item in sync with scroll position.
function buildVerseRail(root) {
  const nav = document.getElementById("gitaRailNav");
  if (!nav) return;
  const verses = [...root.querySelectorAll(".verse")];
  if (!verses.length) return;

  const links = verses.map(v => {
    const locus = (v.querySelector(".verse-locus") || {}).textContent || v.id.replace(/^v-/, "");
    const a = document.createElement("a");
    a.className = "gita-rail-link";
    a.href = "#" + v.id;
    a.textContent = locus;
    a.dataset.target = v.id;
    a.addEventListener("click", (e) => {
      e.preventDefault();
      v.scrollIntoView({ behavior: "smooth", block: "start" });
      history.replaceState(null, "", "#" + v.id);
    });
    nav.appendChild(a);
    return a;
  });

  const byId = new Map(links.map(a => [a.dataset.target, a]));
  let current = null;
  const setActive = (id) => {
    if (id === current) return;
    if (current && byId.get(current)) byId.get(current).classList.remove("is-active");
    if (byId.get(id)) byId.get(id).classList.add("is-active");
    current = id;
  };

  if ("IntersectionObserver" in window) {
    const visible = new Map();
    const io = new IntersectionObserver((entries) => {
      for (const en of entries) {
        if (en.isIntersecting) visible.set(en.target.id, en.intersectionRatio);
        else visible.delete(en.target.id);
      }
      // pick the verse nearest the top of the viewport among the visible ones
      let best = null, bestTop = Infinity;
      for (const id of visible.keys()) {
        const el = document.getElementById(id);
        if (!el) continue;
        const top = Math.abs(el.getBoundingClientRect().top - 120);
        if (top < bestTop) { bestTop = top; best = id; }
      }
      if (best) setActive(best);
    }, { rootMargin: "-100px 0px -55% 0px", threshold: [0, 1] });
    verses.forEach(v => io.observe(v));
  }
  setActive(verses[0].id);
}
})();
