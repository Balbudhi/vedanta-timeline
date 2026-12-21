// One article, with shareable chapters and passages. Only fetch a part in the index.
const home = "#/article/shankara-aurobindo";
let englishOnly = false;

export async function prepare({ parts }, section = "", loadJSON) {
  const [id, locus] = section.split("/");
  const part = parts.find(p => p.id === id);
  if (!part) return { parts };
  const text = await loadJSON("data/articles/source/shankara-aurobindo/" + part.id + ".json");
  if (!text || text.notes.length !== part.count) throw Error("Incomplete chapter");
  return { parts, part, text, locus };
}

function introduction(parts, esc) {
  const item = p => `<a href="${home}/${p.id}">${esc(p.label)} · ${esc(p.title)}</a>`;
  return `<h1>Śaṅkara in Sri Aurobindo’s framework</h1>
    <p>Suppose you knew every ornament in a house, its shape, its use, even the hands through which it had passed. Could you still have missed what gold is?</p>
    <p>Now put a ruby in the necklace. You can point to the gold and leave out the ruby. What could you point to in the world and leave out of Being? What would you do with the hand that points?</p>
    <p>Śaṅkara’s answer takes us from the cause of a thing to the identity of the one who knows it. In these readings we use Sri Aurobindo’s distinctions between consciousness and its instruments, between vital desire and will, to follow Śaṅkara’s argument. The English is our interpretation of his commentary.</p>
    <nav aria-label="Read the commentaries">
    <h2>Īśā Upaniṣad</h2><p>${item(parts[0])}</p>
    <h2>Chāndogya Upaniṣad</h2>
    <ul>${parts.slice(1).map(p=>`<li>${item(p)}</li>`).join("")}</ul></nav>
    <h2>What changes with knowledge?</h2>
    <p>For a shorter reading, begin with <a href="${home}/isha/7">the beings we grieve for</a>. Then follow <a href="${home}/chandogya-6/6.1.4">the clay and its vessels</a> to <a href="${home}/chandogya-6/6.3.2">the individual who suffers</a>. What is true of <a href="${home}/chandogya-8/8.5.4">the imagined snake after awakening</a>? How can the Seer <a href="${home}/chandogya-8/8.12.3-2">see without seeing another</a>?</p>
    <p>For the other side of the question, read Sri Aurobindo on <a href="https://library.sriaurobindoashram.org/sriaurobindo/cwsa21_22/chapter/35/">the reality of the individual in <i>The Life Divine</i></a> alongside <a href="https://library.sriaurobindoashram.org/sriaurobindo/cwsa29/chapter/43/">his letters on Advaita</a>.</p>`;
}

function sources(rows, note, base, esc) {
  const group = rows.slice(note.begin,note.end);
  const roots = group.filter(r => r[1] === "verse");
  const prose = group.filter(r => r[1] !== "verse");
  if (!roots.length && group[0][0].startsWith("Ch_")) {
    const first = group[0][0];
    const context = first.includes("_B") ? rows.find(r => r[0] === first.split("_B")[0])
      : rows.slice(note.end).find(r => r[1] === "verse");
    if (context?.[1] === "verse") roots.push(context);
  }
  function row([id, kind, sa, iast, glosses]) {
    const label = kind === "colophon" ? "Colophon" :
      kind.endsWith("heading") ? "Section" : "";
    const gl = glosses.length ? `<details class="sa-gloss"><summary>Ānandagiri · ${glosses.length}</summary>
      ${glosses.map(([k,g]) => `<p lang="sa"><small>${Number(k.slice(-4))}</small> ${esc(g)}</p>`).join("")}</details>` : "";
    return `<div data-source="${esc(id)}">${label ? `<small>${label}</small>` : ""}
      <p lang="sa">${esc(sa)}</p><p lang="sa-Latn">${esc(iast)}</p>${gl}</div>`;
  }
  const block = (items,cls,title) => items.length ? `<div class="${cls}"><h3><a href="${esc(base)}#${esc(items[0][0])}" target="_blank" rel="noopener">${title}</a></h3>${items.map(row).join("")}</div>` : "";
  return `<div class="sa-source">${block(roots,"sa-root","Upaniṣad")}${block(prose,"sa-bhasya","Śaṅkara’s commentary")}</div>`;
}

export function mount(host, {parts,part,text,locus}, md, esc) {
  const el = document.createElement("article");
  el.className = "sa-study";
  el.dataset.articleSlug = "shankara-aurobindo";
  let target;
  if (!part) {
    el.innerHTML = introduction(parts,esc);
  } else {
    const {rows,notes,source,intro} = text;
    const counts = new Map();
    const entries = notes.map(n => {
      const key = n.locus.split("–")[0].toLowerCase();
      const num = (counts.get(key) || 0) + 1;
      counts.set(key,num);
      const id = key + (num > 1 ? "-" + num : "");
      return {note:n,id,link:`<a href="${home}/${part.id}/${id}">${esc(n.locus)} · ${esc(n.title)}</a>`};
    });
    const next = parts[parts.indexOf(part)+1];
    const back = `<a href="${home}">All chapters</a>`;
    el.innerHTML = `<nav>${back} · ${esc(part.label)}</nav><h1>${esc(part.title)}</h1>
      ${intro ? md(intro) : ""}
      <details class="sa-toc"><summary>Find a passage · ${notes.length}</summary>
      <ul>${entries.map(e=>`<li>${e.link}</li>`).join("")}</ul></details>
      <div class="sa-options" role="group" aria-label="Reading view"><button type="button">Full text</button><button type="button">English only</button></div>
      ${entries.map(({note,id,link})=>`<section data-locus="${id}" tabindex="-1">
        <h2>${link}</h2>${sources(rows,note,source,esc)}
        <div class="sa-reading"><h3>Our reading</h3>${md(note.reading)}</div>
        <details class="sa-long"><summary>Full argument and textual notes</summary>${md(note.argument)}</details>
        <nav>${back} · <a href="${home}/${part.id}">${esc(part.label)} contents</a></nav>
      </section>`).join("")}
      ${next ? `<p><a href="${home}/${next.id}">Next · ${esc(next.label)} · ${esc(next.title)}</a></p>` : ""}
      <p class="sa-credit">Corrected Sanskrit text from <a href="${esc(source)}">Advaita Śāradā, Śṛṅgeri</a>, checked against GRETIL and selected printed readings. <a href="https://github.com/Balbudhi/vedanta-timeline/blob/main/docs/SHANKARA_READING.md">Sources and corrections</a></p>`;
    for (const section of el.querySelectorAll("section")) {
      const jump = document.createElement("button");
      jump.className = "sa-skip";
      jump.textContent = "Skip to our reading";
      jump.onclick = () => {
        const heading = section.querySelector(".sa-reading h3");
        heading.tabIndex = -1;
        heading.focus({preventScroll:true});
        heading.scrollIntoView({block:"start"});
      };
      section.querySelector("h2").after(jump);
    }
    const buttons = el.querySelectorAll(".sa-options button");
    function mode(english) {
      englishOnly = english;
      el.classList.toggle("sa-english",english);
      buttons.forEach((b,i)=>b.setAttribute("aria-pressed",String(english === (i === 1))));
    }
    buttons.forEach((b,i)=>b.addEventListener("click",()=>mode(i === 1)));
    mode(englishOnly);
    const toc = el.querySelector(".sa-toc");
    const sections = [...el.querySelectorAll("section")];
    target = sections.find(s => s.dataset.locus === locus);
    el.addEventListener("click", event => {
      const a = event.target.closest("a");
      if (!a || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      if (a.hash === home + "/" + part.id) {
        event.preventDefault();
        toc.open = true;
        toc.querySelector("summary").focus({preventScroll:true});
        toc.scrollIntoView({block:"start"});
      } else if (a.hash === location.hash && target) {
        event.preventDefault();
        toc.open = false;
        target.focus({preventScroll:true});
        target.scrollIntoView({block:"start"});
      }
    });
  }
  host.replaceChildren(el);
  host.scrollTop = 0;
  const focus = target || el.querySelector("h1");
  focus.tabIndex = -1;
  focus.focus({preventScroll:true});
  if (target) target.scrollIntoView({block:"start"});
}
