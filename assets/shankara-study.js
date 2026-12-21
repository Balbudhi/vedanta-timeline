// One continuous reading. The section in an existing shared URL is a scroll target.
const home = "#/article/shankara-aurobindo";
let englishOnly = false;
const voices = new Set(["sankara", "reading"]);

export async function prepare({ parts }, section = "", loadJSON) {
  // All eight Chāndogya sections use the same root text.
  const files = new Map();
  function once(path) {
    if (!files.has(path)) files.set(path, loadJSON(path));
    return files.get(path);
  }
  return { section, readings: await Promise.all(parts.map(part => loadPart(part, once))) };
}

async function loadPart(part, loadJSON) {
  const chapter = part.id.split("-")[1];
  const files = chapter
    ? ["chandogya-root", chapter === "6" ? "ch6" : "commentary-" + chapter]
    : ["isha", "isha-commentary"];
  const [text, roots, commentary, study] = await Promise.all([
    loadJSON("data/articles/source/shankara-aurobindo/" + part.id + ".json"),
    ...files.map(f => loadJSON("data/articles/passages/shankara-" + f + ".json")),
    chapter === "6" ? loadJSON("data/articles/passages/medhananda.json")
      : ["7", "8"].includes(chapter) ? loadJSON("data/articles/passages/shankara-words-" + chapter + ".json") : null
  ]);
  if (!text || text.notes.length !== part.count || !roots || !commentary) throw Error("Incomplete chapter");
  // The local word-by-word edition takes precedence over the historical translation.
  const translations = new Map(roots.passages.map(p => [p.id, {...p,
    translator: p.translator || (chapter ? "F. Max Müller, 1879" : "Vedānta Timeline")}]));
  for (const p of commentary.passages) translations.set(p.id, p);
  if (chapter === "6") {
    const passage = translations.get("Ch_C06_S03_V02_B02");
    const clause = study?.passages.find(p => p.id === passage.wordStudy.id);
    if (!clause) throw Error("Missing 6.3.2 word study");
    passage.clause = clause;
  } else if (["7", "8"].includes(chapter)) {
    for (const p of study.passages) translations.set(p.id, p);
  }
  return { part, text, translations };
}

function introduction() {
  return `<p>Suppose you knew every ornament in a house, its shape, its use, even the hands through which it had passed. Could you still have missed what gold is?</p>
    <p>Now put a ruby in the necklace. You can point to the gold and leave out the ruby. What could you point to in the world and leave out of Being? What would you do with the hand that points?</p>
    <p>Follow Śaṅkara from the being of the thing known to the Self of the knower. When Śvetaketu discovers what is real in everything he sees, his father can say to him, “That thou art.”</p>
    <p>Read the Upaniṣad and its English translation first, then Śaṅkara’s Sanskrit commentary and its translation. <strong>Our reading</strong> explains his argument in Sri Aurobindo’s terms. The longer note follows objections and alternative readings.</p>
    <h2>What changes with knowledge?</h2>
    <p>Begin with <a href="${home}/isha/7">the beings we grieve for</a>. Then follow <a href="${home}/chandogya-6/6.1.4">the clay and its vessels</a> to <a href="${home}/chandogya-6/6.3.1">the will to become many</a> and <a href="${home}/chandogya-6/6.3.2">the reality of the one who suffers</a>. The teacher’s question finally reaches <a href="${home}/chandogya-6/6.16.3">the very person who heard it</a>.</p>
    <p>Now read <a href="${home}/chandogya-7/7.24.1">what it means to see no other</a> beside <a href="${home}/chandogya-7/7.26.1">what the knower sees arising from the Self</a>. What truth remains even to <a href="${home}/chandogya-8/8.5.4">the snake imagined in a rope</a>? How can the Seer <a href="${home}/chandogya-8/8.12.3-2">see without seeing another</a>?</p>
    <h2>What becomes of the power to create?</h2>
    <p>If the world has the Self for its whole reality, who made it? Śaṅkara lets the question turn against the teacher. If I am the creator, why did I make a world in which I suffer? Who would build himself a prison and walk in?</p>
    <p>His answer in the <a href="https://advaitasharada.sringeri.net/read/brahmasutra-bhashya/2/#BS_C02_S01_V22_B1">commentary on Brahmasūtra II.1.22</a> removes both sides of the accusation. When I know the Self, my bondage falls away and so does Brahman’s status as creator. Where then is the creation I accused myself of making?</p>
    <p>Yet <a href="https://advaitasharada.sringeri.net/read/brahmasutra-bhashya/2/#BS_C02_S01_V24_B1">two sūtras later</a> Śaṅkara insists that Brahman is complete in power. A potter needs his wheel. What could come from outside the One to complete its power? Earlier he has traced <a href="https://advaitasharada.sringeri.net/read/brahmasutra-bhashya/2/#BS_C02_S01_V18_B2">the effect to the very being of the power, and the power to the very being of the cause</a>.</p>
    <p>Sri Aurobindo too sets aside the idea that the Absolute makes a world as a craftsman makes a thing. In <a href="https://library.sriaurobindoashram.org/sriaurobindo/cwsa21_22/chapter/31/"><i>The Life Divine</i>, p. 348</a>, what Being eternally is comes to expression in form and movement. He goes further. Even in full knowledge the One can enjoy <a href="https://library.sriaurobindoashram.org/sriaurobindo/cwsa21_22/chapter/16/">the very play of differentiation</a>.</p>
    <p>How far does Śaṅkara take us with him? He speaks of <a href="https://advaitasharada.sringeri.net/read/brahmasutra-bhashya/2/#BS_C02_S01_V33_B1">spontaneous play</a>, and he refers <a href="https://advaitasharada.sringeri.net/read/brahmasutra-bhashya/2/#BS_C02_S02_V07_B1">the setting of things in motion to māyā</a>. He also tells us why scripture speaks of creation at all. It begins with the world of name and form as ignorance presents it, so that we may recognise Brahman as our own Self.</p>
    <p>Read his account of <a href="${home}/chandogya-8/8.14.1">what brings out name and form</a> with this question in mind. When a form ceases to limit our sense of what we are, what can it still express?</p>
    <p>For Sri Aurobindo’s own assessment of Śaṅkara, see <a href="https://library.sriaurobindoashram.org/sriaurobindo/cwsa21_22/chapter/35/">“Reality and the Cosmic Illusion”</a> and <a href="https://library.sriaurobindoashram.org/sriaurobindo/cwsa29/chapter/43/">his letters on Advaita</a>.</p>`;
}

// Section titles and closing formulae belong to the edition, outside the two voices.
function rubric(id, kind, iast) {
  const [,chapter,section] = id.match(/^Ch_C(\d+)(?:_S(\d+))?/) || [];
  if (kind.endsWith("heading")) return "Section " + Number(section);
  if (section) return "Thus ends " + (iast.includes("bhāṣyam") ? "the commentary on " : "") + "section " + Number(section) + ".";
  const work = chapter ? "chapter " + Number(chapter) + " of the commentary on the Chāndogya Upaniṣad"
    : "the commentary on the Īśāvāsya Upaniṣad";
  return "Thus ends " + work + " by the venerable Śaṅkara, teacher among the wandering paramahaṃsas and disciple of the revered Govinda.";
}

function sources(rows, note, translations, esc, opts, voice) {
  const group = rows.slice(note.begin, note.end);
  const roots = group.filter(r => r[1] === "verse");
  if (!roots.length && group[0][0].startsWith("Ch_")) {
    const first = group[0][0];
    const context = first.includes("_B") ? rows.find(r => r[0] === first.split("_B")[0])
      : rows.slice(note.end).find(r => r[1] === "verse");
    if (context?.[1] === "verse") roots.push(context);
  }
  function row([id, kind, sa, iast, glosses]) {
    const p = translations.get(id);
    const root = kind === "verse";
    const frame = kind.endsWith("heading") || kind === "colophon";
    const english = p?.english || (frame && rubric(id, kind, iast));
    if (!english) throw Error("Missing translation for " + id);
    const edition = p?.translator || "Vedānta Timeline";
    const gloss = glosses.length ? `<details class="sa-gloss verse-readings">
      <summary>Ānandagiri’s Sanskrit glosses (${glosses.length})</summary>
      <a href="#" data-thinker-link="anandagiri">Ānandagiri</a>
      ${glosses.map(([key, text]) => `<p lang="sa"><small>${Number(key.slice(-4))}</small> ${esc(text)}</p>`).join("")}</details>` : "";
    if (frame) return `<div class="sa-rubric" data-source="${id}"><span lang="sa">${esc(sa)}</span>
      <span lang="sa-Latn">${esc(iast)}</span><span class="ix-en">${esc(english)}</span></div>`;
    const num = id.startsWith("Ch_") && id.includes("_V") ? id.match(/\d+/g).slice(0,3).map(Number).join(".") : "";
    const credit = root && num ? `<div class="voice-src">${esc(num)} · ${esc(edition)}</div>` : "";
    const body = p.words
      ? window.GitaReader.interactiveBlock(p.words, english, null, sa, root ? "verse-deva" : "", p.sourceSegments)
      : pairedText(sa, iast, p, root, esc, opts);
    const variant = p.textualNote && !id.startsWith("Ch_C03_") ? `<p class="sa-variant">${esc(p.textualNote)}</p>` : "";
    return `<div data-source="${id}" class="${root ? "sa-root" : "sa-bhasya"}">${credit}${body}${variant}${gloss}</div>`;
  }
  // Keep each verse next to its own commentary, including prefatory remarks
  // that precede the quoted verse in the edition. Preserve split continuations.
  const ordered = group.slice();
  for (const root of roots) {
    const at = ordered.indexOf(root);
    if (at >= 0) ordered.splice(at, 1);
    const preface = ordered.findIndex(r => r[0].startsWith(root[0] + "_I"));
    ordered.splice(preface >= 0 ? preface : Math.max(0, at), 0, root);
  }
  // Several successive source rows can form a single commentary on one verse.
  // Keep one attributed voice and one rule around them, as in the Gītā.
  const blocks = [];
  let prose = [];
  function finishVoice() {
    if (!prose.length) return;
    blocks.push(window.GitaReader.renderVoiceBlock(voice, prose.join("")));
    prose = [];
  }
  for (const r of ordered) {
    if (r[1].startsWith("prose") && !r[1].endsWith("heading")) prose.push(row(r));
    else { finishVoice(); blocks.push(row(r)); }
  }
  finishVoice();
  return `<div class="sa-source">${blocks.join("")}</div>`;

}

// This existing article annotation is an extract. Bind its word IDs to the
// exact clause only. The rest of the paragraph remains a passage translation.
function pairedText(sa, iast, p, root, esc, opts) {
  let script = esc(sa);
  let roman = opts.linkifyGlossary(iast);
  let text = opts.linkifyGlossary(p.english);
  let scope = "";
  if (p.clause) {
    const study = p.wordStudy;
    const original = study.sourceSegments.map(s => s.text).join("");
    const translated = study.english.replace(/\{[\d,]+:([^}]*)\}/g, "$1");
    const lines = document.createElement("div");
    lines.innerHTML = window.GitaReader.interactiveBlock(p.clause.words, study.english,
      null, original, "", study.sourceSegments);
    const ix = lines.firstElementChild;
    scope = ` data-wscope="${ix.dataset.wscope}"`;
    script = sa.split(original).map(esc).join(ix.querySelector(".ix-deva").innerHTML);
    roman = iast.split(study.iast).map(opts.linkifyGlossary).join(ix.querySelector(".ix-pada").innerHTML);
    text = p.english.split(translated).map(opts.linkifyGlossary).join(ix.querySelector(".ix-en").innerHTML);
  }
  return `<div class="ix sa-pair"${scope}>
    <div class="ix-deva${root ? " verse-deva" : ""}" lang="sa-Deva">${script}</div>
    <div class="ix-pada" lang="sa-Latn">${roman}</div>
    <div class="ix-en">${text}</div></div>`;
}

export function mount(host, {readings, section}, md, esc, opts) {
  const el = document.createElement("article");
  el.className = "sa-study gita-reader";
  el.dataset.articleSlug = "shankara-aurobindo";
  const reader = window.GitaReader;
  const layers = reader.commentaryVoices([
    {id:"sankara", name:"Śaṅkara", thinkerId:"sankara", school:"Advaita"},
    {id:"reading", name:"Our reading"},
  ]);
  reader.bindWords(el, opts);

  function renderPart({part,text,translations}) {
    const {rows,notes,intro} = text;
    const counts = new Map();
    const entries = notes.map(n => {
      const key = n.locus.split("–")[0].toLowerCase();
      const num = (counts.get(key) || 0) + 1;
      counts.set(key,num);
      const id = key + (num > 1 ? "-" + num : "");
      return {note:n,id};
    });
    const preface = part.id === "isha" ? entries[0] : null;
    function passage({note,id}) {
      const reading = `<div class="sa-reading voice-en">${md(note.reading)}
        <details class="sa-long verse-readings"><summary>Argument and textual notes</summary><div>${md(note.argument)}</div></details></div>`;
      return `<section class="verse" data-locus="${id}" tabindex="-1">
        <header class="verse-head">
          <button class="verse-locus sa-cite" type="button" data-source-key="${esc(note.cite)}" aria-label="View source for ${esc(part.label)} ${esc(note.locus)}" title="View source">${esc(note.locus)}</button>
          <a class="verse-speaker" href="${home}/${part.id}/${id}">${esc(note.title)}</a>
        </header>
        ${sources(rows,note,translations,esc,opts,layers[0])}
        ${reader.renderVoiceBlock(layers[1],reading)}
      </section>`;
    }
    const title = esc(part.label) + " · " + esc(part.title);
    const opening = part.id === "isha" ? `<details class="sa-toc verse-readings">
      <summary>Contents and introduction</summary>
      <nav>${links} · <a href="${home}/isha/prologue">Śaṅkara’s prologue</a></nav>
      <label><input type="checkbox" class="sa-language"> English only</label>
      ${introduction()}
      <h2>${title}</h2>${md(intro)}${passage(preface)}
    </details>` : `<h2>${title}</h2>${intro ? md(intro) : ""}`;
    return `<div data-part="${part.id}" tabindex="-1">${opening}
      ${entries.filter(e=>e!==preface).map(passage).join("")}
    </div>`;
  }

  const links = readings.map(({part}) =>
    `<a href="${home}/${part.id}">${esc(part.label)}</a>`).join(" · ");
  const editions = readings.map(({part,text}) =>
    `<a href="${esc(text.source)}">${esc(part.label)}</a>`).join(", ");
  el.innerHTML = `${reader.renderVoiceBar(layers, [])}
    ${readings.map(renderPart).join("")}
    <p class="sa-credit">English by Vedānta Timeline unless credited otherwise. Corrected Sanskrit from Advaita Śāradā, Śṛṅgeri (${editions}), checked against GRETIL and selected printed readings. <a href="https://github.com/Balbudhi/vedanta-timeline/blob/main/docs/SHANKARA_READING.md">Sources and corrections</a></p>`;
  const toc = el.querySelector(".sa-toc");
  for (const node of toc.querySelectorAll(":scope > p")) {
    const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    const texts = [];
    while (walker.nextNode()) if (!walker.currentNode.parentElement.closest("a")) texts.push(walker.currentNode);
    for (const t of texts) {
      const template = document.createElement("template");
      template.innerHTML = opts.linkifyGlossary(t.data);
      t.replaceWith(template.content);
    }
  }
  const language = el.querySelector(".sa-language");
  language.checked = englishOnly;
  el.classList.toggle("sa-english",englishOnly);
  language.onchange = () => {
    reader.clearWords();
    englishOnly = language.checked;
    el.classList.toggle("sa-english",englishOnly);
  };
  for (const button of el.querySelectorAll(".vchip")) {
    const layer = button.dataset.voice;
    const update = () => {
      const visible = voices.has(layer);
      for (const block of el.querySelectorAll(`.voice-block[data-voice="${layer}"]`)) {
        block.style.display = visible ? "block" : "none";
      }
      button.classList.toggle("is-active", visible);
      button.setAttribute("aria-pressed", String(visible));
    };
    button.onclick = () => {
      if (voices.has(layer)) voices.delete(layer); else voices.add(layer);
      update();
    };
    update();
  }
  el.addEventListener("click", event => {
    const b = event.target.closest("button");
    const pair = event.target.closest(".sa-pair");
    if (pair && !event.target.closest("[data-term],.w,.we,.wsg") && !window.getSelection()?.toString()) {
      event.stopPropagation();
      reader.comparePassage(pair, [
        {lang:"sa-Deva", text:pair.querySelector(".ix-deva").textContent},
        {lang:"sa-Latn", text:pair.querySelector(".ix-pada").textContent},
        {lang:"en", text:pair.querySelector(".ix-en").textContent}
      ], event);
      return;
    }
    if (b?.matches(".sa-cite")) return opts.onSource(b.dataset.sourceKey,b);
    const a = event.target.closest("a");
    if (!a || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (a.hash === location.hash && a.hash.startsWith(home + "/")) {
      event.preventDefault();
      el.goToSection(a.hash.slice(home.length + 1));
    }
  });
  el.addEventListener("click", e => {
    if (e.target.closest(".w,.we,.wsg,.sa-pair")) opts.closePreview();
  }, true);
  for (const pair of el.querySelectorAll(".sa-pair")) {
    pair.tabIndex = 0;
    pair.setAttribute("aria-label", "Compare Sanskrit and English");
    pair.setAttribute("role", "group");
    pair.setAttribute("aria-keyshortcuts", "Enter Space");
  }
  for (const phrase of el.querySelectorAll(".we")) {
    phrase.tabIndex = 0;
    phrase.setAttribute("role","button");
  }
  for (const term of el.querySelectorAll("span.term")) {
    term.tabIndex = 0;
    term.setAttribute("role","button");
  }
  el.addEventListener("keydown", e => {
    if (e.target.matches("span.term,.sa-pair") && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      e.target.click();
    }
  });
  host.replaceChildren(el);
  let cancelAlignment;
  el.goToSection = (path = "") => {
    cancelAlignment?.();
    reader.clearWords();
    const [key,locus] = path.split("/");
    const part = [...el.querySelectorAll("[data-part]")].find(p => p.dataset.part === key);
    const passage = part && [...part.querySelectorAll("[data-locus]")].find(p => p.dataset.locus === locus);
    const target = passage || part;
    toc.open = !!target && toc.contains(target);
    if (!target) host.scrollTop = 0;
    const focus = target || el.querySelector(".voicebar");
    focus.tabIndex = -1;
    focus.focus({preventScroll:true});
    if (target) cancelAlignment = alignPassage(host, el, target);
  };
  el.goToSection(section);
}

// Long chapters reflow by many screens as the panel opens and the webfonts
// replace fallback type. Follow the requested passage only until the reader
// takes control. Scroll the article pane alone, never an embedding page.
function alignPassage(host, article, target) {
  const controller = new AbortController();
  function stop() {
    observer.disconnect();
    controller.abort();
  }
  function align() {
    if (controller.signal.aborted || !article.isConnected) return stop();
    host.scrollTop += target.getBoundingClientRect().top - host.getBoundingClientRect().top - 8;
  }
  const observer = new ResizeObserver(align);
  for (const event of ["pointerdown", "keydown", "wheel", "touchstart"]) {
    host.addEventListener(event, stop, {capture:true, passive:true, signal:controller.signal});
  }
  observer.observe(article);
  observer.observe(host);
  align();
  document.fonts.ready.then(align);
  return stop;
}
