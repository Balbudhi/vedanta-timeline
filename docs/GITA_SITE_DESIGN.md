# The Bhagavad-Gītā website: design specification

*2026-11-10. Design only; nothing is built. Serves plan wave 5 ([GITA_FULL_TRANSLATION_PLAN](GITA_FULL_TRANSLATION_PLAN.md)
§9). [UI_DESIGN_STANDARD](UI_DESIGN_STANDARD.md), [SANSKRIT_TRANSLATION_STANDARD](SANSKRIT_TRANSLATION_STANDARD.md) §2–3,
[AUDIO_ALIGNMENT_STANDARD](AUDIO_ALIGNMENT_STANDARD.md) and [GITA_RULEBOOK](GITA_RULEBOOK.md) §6 govern; amendments they
need are step A of §8.*

**Owner's intent (2026-11-10).** The finished translation replaces the current Gītā site.
- Keep its chapter slider at the top.
- The rest is a full-page VT Gītā article.
- A bottom bar moves within the chapter, synced to the recitation, with lock (follow) and unlock (scroll freely)
  as on Bhakti.
- A clicked word "decompiles": grammar (root and affixes with what each means), meaning and the property named,
  levels of meaning with who reads them, why our English. Sanskrit terms open glossary pop-ups.

## 1. What exists

### 1.1 Current Gītā site (`/Users/eeshan/Dev/Gita`)

**Deployment: none found.**
- No git repository, `CNAME` or workflow.
- `gita.eeshan.xyz` is NXDOMAIN at 1.1.1.1 and the local resolver (2026-11-10).
- The `eeshan.xyz` zone has no `gita` record. HostGator `public_html` has no Gītā directory. Balbudhi has no Gītā
  repository.

So the "current site" is the local build `gita/index.html`.

**Builders.**
- `page_builder.py` writes `gita/1.html…701.html`, one page per verse.
- `single_page_builder.py` writes `gita/index.html`. All 701 verses and 217 terms are inlined; the hash routes are
  `#N` and `#N-term`.

**Chapter bar.** `<input type="range" id="slider" min="1" max="18">`.
- Style (`gita/page.css`): absolute, top 50px, centred, 70vw, opacity .3, `mix-blend-mode: luminosity`.
- `updateSlider()` maps a verse to its chapter through 17 hard-coded thresholds (48 … 624).
- `oninput` navigates on every input event, so a drag loads each chapter it passes.

**Reading and terms.** One verse at a time (←/→). The 217 terms (`terms_dictionary.json`, cross-linked by
`terms_2.py`) become `button.term`s, with the definition below the verse.

**Content.** `verses.json` (701 entries) is a vulgate text with the extra 13.1, so old 13.(k+1) = BORI 13.k.
`scrapper.js` scraped it from vasa-online.com, so it is third-party text and is not reused.

**Look.** Parchment `rgb(237,219,190)`, brown `rgb(83,50,0)`, Georgia.

### 1.2 Bhakti (`/Users/eeshan/Dev/bhakti`, bhakti.eeshan.xyz)

- **Song data.** `songs/<slug>/data.js` holds `SONG_TIMINGS = [{start, end}]`, one per sung line, and
  `SONG_META.timingStatus`.
- **Player.** One fixed row: home, play, `.ap-progress`, time (`assets/song.js` ≈1240–1300).
  - The progress is a `role="slider"`: arrows ±10 s, Page Up/Down ±60 s, Home/End.
  - `getPlaybackController` handles pending, cancel and retry.
  - The visible ±10 s buttons were removed (`docs/PLAYER_RELIABILITY.md`, 2026-10-28).
- **Lock.** `#songSync` swaps `icon-lock` and `icon-unlock` (`assets/player-icons.svg`); `song.js` 899–975 and
  1066–1085.
  - The preference `bhakti:lyrics-follow-playback` is kept in localStorage, default on.
  - A line change runs `scrollIntoView({block: "center"})` only while following.
  - Re-locking jumps to the active line.
  - Only the button changes the state: a manual scroll never unlocks.
  - A rAF clock runs only during play.
- **Audio** is in GitHub release assets, listed in `data/media.json` with SHA-256.
- **Service worker.** `sw.js` never reloads a page that has begun listening (`docs/DESIGN_STANDARD.md`).

### 1.3 Vedanta Timeline (`/Users/eeshan/Dev/vt-gita-fix`)

**`assets/gita.js` `GitaReader`** renders `article#v-{locus}`: a header (locus, speaker, per-verse ▶), the
Devanāgarī, the IAST tokens `.w`, the slotted English `.we`, and "Other readings".
- The word card `.wcard` opens on click only. It is at most 300px, clamped by `place()`, and dismissed by the same
  token, an outside click, Escape or a scroll.
- "All meanings" opens the persistent panel (`presentPanel`); "Explain" opens the glossary.
- `.recite-bar` holds ±10 s, play, seek and time. It marks the verse `is-reciting` and smooth-scrolls to it during
  play. It has no lock.
- `buildVerseRail()` tracks the verse in view with an IntersectionObserver.

**Readers.**
- `gita/ch12/` is pipeline-built: `verses.js` is 655,066 bytes for 20 verses. `audio.js` is P R Iyer,
  CC BY-NC-ND 4.0, provisional. `recitation.mp3` is 2.3 MB at 64 kbps.
- `gita/kama/` and `gita/sthitaprajna/` carry commentator voices; `gita/ch5/` is legacy.
- The standalone pages forward into the app (`#/article/…`).

**Builders.**
- `scripts/build_gita_chapter_reader.py` is fail-closed. It has a public word-field allow-list (line 1055) and
  meaning checks.
- `scripts/gita/build_whole_gita.py` with `scripts/gita/article/` builds `gita/bhagavad-gita/`. `chapters.js`
  lists `{n, verses, available, files, v}`. The chapter select ‹ › loads lazily and uses a stale-load token. Not
  yet built.

**`assets/app.js`.**
- Glossary: the loader (`data/glossary/`, 255 files), the alias map, the v2 term view (claims with citations) in a
  persistent reader mode, and a mobile dock at ≤720px.
- `linkifyGlossaryText()`, `gitaGlossaryResolve()`, the hash router and the `g=` URL state.

**Also:** `assets/media-session.js`; `sw.js` caches versioned `/gita/…?v=`.

## 2. Data each part consumes

| Part | Consumes | From pipeline output | Gap |
|---|---|---|---|
| Top bar | `chapters.js` | `build_whole_gita.py` | Chapter titles (Q7) |
| Article body | `gita/chN/verses.js` (Devanāgarī, IAST, slotted `english`, `words[]`, `forks[]`) | Builder ← `publish.py` ← run records | `publish.py` reads only the retired `run/RUN/translate/` records; nothing converts the staged session's `run/RUN/session/<passage>/record.json` (`final.verses[].readings`, `review`, `revision`) |
| Card, verse part | `words[i]`: gloss, parts, root, rootGloss, affix, morph, karaka, compound, sandhi, term, `meaning` | Same | `affix` is one string. Needs `affixes[{affix, sutra, meaning}]` from the grammar record and `affix_meanings.json` |
| Card, lemma part | New `gita/studies/<key>.json` | `internal/gita_pipeline/library/studies/*.json` (72: `names_by`, `levels`, `what_it_is`) joined with library rows (39, all provisional: rendering, carries, loses, why, loci) | New publisher and a new word field `study`. The study fields `open`, `record`, `usage` (token counts) and `seconds` are never published |
| Glossary | `data/glossary/*.json` | `library/glossary_drafts/` (72, all `draft`, contract v2) | A draft replaces an entry only after review (pipeline spec §3.1) |
| Bottom bar | `gita/chN/audio.js` `verses[{locus, start, end}]`, reciter, licence, `timing_status` | `scripts/audio/align_gita_chapter.py`, `validate_audio_manifest.js` | Verse-level only; no word sync |

The library file was renamed mid-study (`library.json` → `library.run-b.json`), so the publisher reads one frozen
file per release.

## 3. Page anatomy

```
┌ top bar (sticky) ── 1 ───────●──────────────── 18 ── ch. 7 · 30 vv. ┐
  Chapter 7 (heading, verse count, recitation credit)
  7.1 Kṛṣṇa                                         ▶  ⧉
      Devanāgarī · IAST tokens · English line · Other readings (2)
  ── seam: end of chapter 7 → Chapter 8 ──
└ bottom bar (fixed) ▶ ⟲10 ⟳10 |··|··|··●··|··|  7.12 1:23/9:40  🔒 ┘
```

### 3.1 Top chapter bar

- **Control.** The old native range, 1–18: centred, thin, quiet. It is redrawn in VT tokens, keeping the contrast
  floor and dropping blend modes. It is sticky, not absolute.
- **Labels.** "ch. 7 · 30 vv." While dragging, a bubble names the chapter that would open.
- **Commit.** A drag commits on `change` only; it never navigates on `input`. Arrow keys commit after 300 ms of
  no input.
- **Data.** The thresholds come from `chapters.js`.
- **Value.** The chapter in view (§4.2).

### 3.2 Article body

- **Shell.** A standalone page in the VT reader shell (`style.css`, `gita.css`, masthead, `gita-col`) at a
  60–72ch measure. Remove the app forward (`location.replace`) from `scripts/gita/article/index.html`.
- **Chapters.** Each is a `section.gita-chapter[data-ch]`: a heading (number, title per Q7, verse count,
  reciter and licence), then the `GitaReader` verses.
- **Mūla only.** No voice bar (plan L1); commentators reach the reader as attributed lines on cards.
- **Each verse.** The locus link, speaker, ▶, copy link, Devanāgarī, IAST, English and open forks. `sense` is not
  rendered (standard §3.2).
- **Ending.** "About this translation" (edition, method, credits), in flow.

### 3.3 Verse anchors

- **Ids.** Element ids stay `v-{C}.{V}`; the fragment is `#7.12`.
- **Position.** `scroll-margin-top` = top bar height + 12px.
- **Sharing.** The locus is a real link; "Copy link" follows VT Share.
- **In-text loci** are anchor links that cross chapters (§4.2) and push history. These are usage occurrences,
  Gītā loci in `levels`, and cross-references.

### 3.4 Bottom in-chapter bar

- **Layout.** One row, anchored to the visual viewport's bottom with safe-area padding (Bhakti rule): play, ±10 s
  (Q3), the chapter track, verse and time, lock.
- **Track.** It is the chapter: ticks at each verse's `start`.
- **Without `audio.js`.** Ticks are spaced evenly by verse index, the bar is a verse scroller only, and it reads
  "Recitation not yet available".
- **Lock control.** Bhakti's lock glyphs with `aria-pressed` and action labels ("Unlink text from recitation").

### 3.5 The word card ("decompile")

**Interaction.**
- **Opening.** Click or Enter on an IAST token, a Devanāgarī segment or an English slot opens one anchored,
  non-modal card, never on hover. It highlights the linked Sanskrit and English.
- **Closing.** The same token, an outside click, Escape, focus leaving the card, or a user scroll of the page.
  Follow-mode scrolling never closes it (§4.4).
- **Size.** At most 300px, clamped between the bars; it scrolls inside above 50vh.

**Card** (rulebook C2 order; empty parts omitted):
1. The headword in IAST over its Devanāgarī; the contextual gloss.
2. **How it is built.** Each piece with its meaning (`ā-` "fully" + `√sañj` "cling" + `-ta` "become" …). The root
   with its gaṇa, pada and Dhātupāṭha meaning. The case in plain English with its force (locative → "in, on").
   The syntax, the compound's analysis, the sandhi.
3. **Named for.** The property named (`names_by[0]`) and its source.
4. **Why ‘with your manas fastened’.** The rendering and a one-line reason.
5. Actions: "Decompile ‘āsaktamanāḥ’ →" and one "Explain ‘manas’ →" per glossary term.

**Decompile panel.** The existing `presentPanel`: side-pinned on desktop, the dock on mobile. It persists until ×
or Escape, then returns focus. Sections in C2 order:
1. What it says (`what_it_is`, cited).
2. Form: the root with its Dhātupāṭha number and a Dhātuvṛtti line; each affix with the sūtra that introduces it
   and the sūtra that gives its meaning; the sandhi sūtra.
3. The property named: every `names_by` entry, with its nirvacana and source.
4. Senses in the lexicon: the `lexical` meaning lines.
5. Use: Gītā occurrences as verse links; the epic summary.
6. Levels of meaning, grouped Plain / Inner / Cosmic / Doctrinal (Q9), each with who holds it and the locus. The
   72 studies hold 674 readings (332 plain, 230 doctrinal, 77 inner, 35 cosmic), too many for a card.
7. Our English: the rendering, what it carries, what it loses, why, and the alternatives a reader will meet.
8. Other readings: the `display` of each fork that names the word.

**Rules.**
- Every statement shows its source as a VT citation action (C3).
- The public-text rule (standard §3.4) applies; the builder refuses violations.
- `synthesis` lines wait for Q8.

### 3.6 Glossary pop-ups

**Triggers.**
- Kept Sanskrit terms in the English line (`linkifyGlossaryText`).
- The card's "Explain" buttons (`gitaGlossaryResolve`).
- Terms inside the panel and glossary text.

**Rendering.** The VT v2 term view in reader mode: it persists until × or Escape and parks in the side margin. On
mobile it is the dock above the bottom bar. One reference surface is open at a time: the glossary closes the card
and replaces the panel. The URL carries `?g=<term_key>`, so Back closes it. Only reviewed entries are shown.

### 3.7 Mobile

- **Type and layout.** 16px gutters. Devanāgarī 21px, IAST and English 17px. Compounds wrap inside the pada line
  only; there is no horizontal page scroll.
- **Top bar.** The slider spans the width; the label shortens to "7". Height at most 44px plus
  `safe-area-inset-top`.
- **Bottom bar.** At 390px: play, track, lock and time; the ±10 s buttons drop at this width (Q3). Targets are
  44px. It is anchored by `visualViewport`.
- **Card** clamped above the bottom bar; **panel and glossary** in the existing dock, where a tap always works.
- **Touch.** `touch-action: manipulation`; pinch kept. Rotation keeps the verse in view and the audio.

## 4. Scrolling behaviour

### 4.1 Reading position

The **reading line** is 35% down the viewport. The **verse in view** is the verse that crosses it, found by an
IntersectionObserver as in `buildVerseRail`. It drives the top bar, the URL, and the cue when the recitation is
idle or paused and locked.

### 4.2 Chapter to chapter: a two-chapter window with seams

At ch12's 32.8 KB per verse, chapter 18 is about 2.6 MB and the book about 23 MB uncompressed. That rules out both
one continuous document and a page load per chapter.

- **Window.** At most two chapter sections are in the DOM.
- **Prefetch.** When the last three verses of N enter view, fetch N+1's `verses.js` and `audio.js` at idle, never
  its mp3. The first three verses prefetch N−1.
- **Seam.** After N's last verse: a hairline, "End of chapter N", and N+1's heading. Once loaded, N+1 is appended
  and reading continues unbroken. When its heading passes under the top bar, the slider moves and the URL is
  replaced.
- **Pruning.** When N lies more than one viewport above the view, remove it and `scrollBy` its measured height in
  the same frame. Do not rely on `overflow-anchor`; Safari support is unverified.
- **Prepending.** Scrolling above a chapter's start prepends N−1: insert, measure, scroll by that height, so the
  verse being read stays still.
- **Jumps.** A slider commit or a distant link replaces the window. It cross-fades in at most 200ms (transform and
  opacity; instant under reduced motion) and lands on the heading or verse.
- **Loading.** The old chapter stays visible and the label reads "Loading chapter 9…". The newest request wins
  (`reader.js` token). A failure offers "Try again".
- **Card.** A seam or jump closes an open card; the panel stays.

### 4.3 Within the chapter

- **Thumb.** It shows the recitation position when playing or paused; otherwise the cue. The label names its
  verse.
- **Track keys.** Arrows ±10 s; Page Up/Down to the previous or next verse start; Home/End to the ends. Seeking
  keeps play or pause and clamps.
- **Per-verse ▶** plays one verse (`segLimit`) in both states. Bar Play clears the limit.

### 4.4 Lock and unlock

**State.**
- `follow` ∈ {locked, unlocked}, per device (`gita:follow-recitation`), default locked.
- `playback` ∈ {idle, pending, playing, paused, failed}.

| Situation | Locked | Unlocked |
|---|---|---|
| Playing, verse changes | Mark it (`is-reciting`, `aria-current`); scroll it to the reading line. Smooth, but instant beyond two viewports or under reduced motion | Mark only |
| User scrolls during play | Allowed; re-centres at the next verse (Bhakti parity; Q4) | Free |
| Idle or paused, user scrolls | The cue follows the verse in view; Play starts there | No change |
| Drag or seek the track | Seek, and move the page live to the verse under the thumb | Seek only |
| Tap the verse label | — | Scroll once to the reciting verse; stay unlocked |
| Card or panel open | Follow scrolling is held; marking continues; re-sync on close | — |
| Switch to locked | Scroll to the reciting verse or the cue | — |
| Chapter audio ends | Continue into N+1 if it has audio, crossing the seam (Q5) | Stop |

- **Programmatic scrolls** are flagged until `scrollend` (with a timeout fallback). Card dismissal and the cue
  ignore them.
- **Reading another chapter.** While audio plays chapter N and an unlocked reader is in chapter M, the bar stays
  on N, and its label returns there. When paused, the bar adopts the chapter in view.
- **Media Session:** the verse as the title; Play/Pause; seek-to.

### 4.5 URL and history

- **Forms.** `#7`, `#7.12`, `?g=karma`. Cards never enter the URL.
- **Scrolling.** `replaceState` with the verse in view after 400ms idle, at most once a second. It never pushes.
- **Pushes.** Slider commits, verse links and glossary opens push. Back restores the chapter and verse through
  `popstate`.
- **Load.** Manual scroll restoration; the hash wins, else the last verse read.
- **Old hashes.** Old `#N` and `#N-term` map through the old chapter starts, with the ch13 offset (old 13.1 →
  chapter 13 heading). Optional (Q10).

## 5. Reuse and new work

**Reuse.**
- **Gita:** the slider's form only.
- **Bhakti:** the player row, the lock glyphs and follow logic, the playback controller, the slider keys, the
  no-reload rule, viewport anchoring.
- **VT:** everything in §1.3.

**New:**
1. The standalone shell.
2. The chapter window manager.
3. The top slider.
4. The bottom bar and follow state machine, replacing `.recite-bar`'s wiring.
5. `assets/glossary-core.js`, extracted from `app.js` and then used by it.
6. The study publisher, with the `study` and `affixes` fields.
7. The `publish.py` session-record adapter.
8. The decompile sections.
9. The router.

## 6. Accessibility and performance (UI_DESIGN_STANDARD)

**Accessibility.**
- **Contrast.** Text at least 4.5:1 on its real surface, including the `is-reciting` and selection tints;
  boundaries and focus at least 3:1; no `--muted-soft` text.
- **Focus.** A 2px `:focus-visible` ring with a 2px offset.
- **Keyboard.** Tab, Enter, Space and Escape work without hover. Space plays or pauses outside fields. No bare
  global arrow keys (the old ←/→ would fight the sliders and tokens).
- **Slider text.** `aria-valuetext` reads "Chapter 7 of 18, 30 verses" and "Verse 7.12, 1:23 of 9:40". Chapter
  changes and failures go to a polite live region.
- **Language and targets.** `lang` on Sanskrit; 44px standalone targets.
- **Motion.** 120–200ms, transform and opacity only. Reduced motion gives the same final state without smooth
  scroll.
- **Print and acceptance.** Print has no bars or overlays. Check 390px, tablet, desktop and TV, both themes,
  200% text and safe areas; name unrun device checks.

**Performance.**
- **Data in memory.** At most two chapters plus one prefetch. Studies are fetched on card open, then cached.
- **Following.** No layout reads per frame: cached verse offsets refreshed on resize; the rAF clock runs only
  during play. `preload="metadata"`.
- **Measure, cold and warm, on Chromium, Firefox and Safari:** first verse; chapter-jump latency; long tasks
  (>50ms) at a seam; memory; transfer per chapter.
- **`content-visibility: auto`** only if anchors, find-in-page and follow stay exact.

## 7. Open questions for the owner

1. **Domain.** Only vedanta.eeshan.xyz/gita/bhagavad-gita/ (plan goal 12), or also gita.eeshan.xyz? It has no
   DNS record and would need its own Pages repository and `CNAME`.
2. **Palette.** VT's neutral light/dark, or the old parchment and brown?
3. **±10 s buttons.** The VT standard requires them; Bhakti removed them. Which, and on phones?
4. **Unlock on scroll.** Unlock automatically when the reader scrolls during play, or Bhakti's explicit toggle
   only (the default here)?
5. **Chapter end.** Continue the recitation into the next chapter, or stop?
6. **Untranslated chapters.** A placeholder, or the Devanāgarī and IAST alone?
7. **Chapter titles.** They come from vulgate colophons, not BORI. Show them, and from which source?
8. **Model-written text.** May the model-written `what_it_is` and the `synthesis` lines be published? Rulebook C3
   says readings are "never generated"; pipeline spec §3.1 has the model write the cited synthesis.
9. **Level labels.** Plain, Inner, Cosmic, Doctrinal, or adhyātma, adhidaiva …?
10. **Old URLs.** Map the old `#N` URLs, or drop them?
11. **Audio hosting.** In the repository (as ch12 is), or release assets with SHA-256 (as Bhakti)? The whole
    recitation is about 80 MB at 64 kbps, estimated from ch12.

## 8. Build order

B and C touch disjoint files and run in parallel; E and F run in parallel after D's shell exists.

| Step | Work | After | Checks |
|---|---|---|---|
| A | Amend standard §2: the C2 card order, the panel, the `study` and `affixes` fields, the study schema. Amend the UI standard: top bar, bottom bar with lock, seams. Record Q1–Q5 or the defaults | — | Independent review finds no conflict with rulebook C2–C5, the public-text rule or the audio standard |
| B | The `publish.py` session adapter; the study publisher (studies + one frozen library file → `gita/studies/<key>.json`); the builder allow-list | A | `test_publish.py` extended. The builder fails closed on an unresolved `study`, on pipeline vocabulary, and on any published `open`, `record`, token `usage` or `seconds`. Every `names_by` and `levels` entry has who and locus. Ch12 rebuilds unchanged except the new fields |
| C | `glossary-core.js` extracted; `app.js` uses it | A | App glossary unchanged (v2 entry, alias, dock, four widths); the standalone page renders a cited v2 entry |
| D | Shell, top slider, chapter window, router | A | Node tests: hash parsing, locus↔chapter, the legacy map, window state. Browser: jumps 1→18→1; seams crossed both ways move the reading verse ≤2px; Back/Forward; the stale load loses; retry; reduced motion |
| E | Bottom bar and follow state machine | D | Node tests for every §4.4 row. Browser: locked follow; an open card holds follow; an unlocked drag seeks only; a paused scroll moves the cue; a seek keeps pause; Media Session; no SW reload while listening; a chapter without audio |
| F | Decompile card and panel | B, C, D | ≤300px; click-only; keyboard; dismiss rules; a follow scroll does not dismiss; panel in C2 order, every statement sourced; occurrence links cross chapters |
| G | Mobile, accessibility, performance | E, F | §6 at four widths, both themes, 200% text; measurements on three engines |
| H | Release | G, owner's reading | `build_whole_gita.py` and `scripts/deploy_gita_chapter.sh --whole-gita` in a clean worktree; `run_checks.sh`; owner review; domain per Q1 |
