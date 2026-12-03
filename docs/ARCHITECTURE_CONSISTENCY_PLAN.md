# Architecture Consistency Plan

*Single source of truth for entities (schools, thinkers/commentators, works, terms),
a corpus that builds on itself, and drift caught automatically.*

Status: design proposal. Author: investigation pass, 2026-06-16.
Companion artifact: `scripts/check_entity_consistency.js` (proof-of-concept,
read-only; flags 106 live drift issues today).

---

## 0. TL;DR / Executive verdict

The pain is **data modeling, not UI reactivity.** The site already has the right
*idea* — a `school_color_token` on each thinker that indexes
`data/registries/schools.json` — but it is applied **half-way**: colors and lane
geometry resolve through the registry, while the *displayed* school name, the
commentator metadata, and the glossary's per-school labels are all re-typed as
free text in 247 + 71 + 243 files. Three competing copies of the same fact.

> **Do not adopt Svelte.** A framework solves reactive UI, which is not the
> problem here and would cost a full rewrite plus a build pipeline the project
> deliberately does not have (no `package.json`, GitHub Pages deploy-on-push to
> `vedanta.eeshan.xyz`). The leanest fix that actually ends the drift is:
> **(a) make the existing registries the only place a display string lives,
> (b) have thinker/Gita/glossary data reference entities by `id`/`token` and let
> the app resolve the string at load, and (c) extend the existing Node checkers
> (which already run with no build step) to fail on any drift.** A *tiny,
> optional* Node "generate" step is worth it for one thing only — deriving the
> glossary index from the corpus — and even that can stay a pre-commit check
> rather than a build artifact.

Phased, each phase shippable, no big-bang. If we do nothing structural, ship at
minimum §6 (the checker + a CONTRIBUTING notice) this week.

---

## 1. Where entities are duplicated today (the drift map)

Every row below is a place the *same* fact is restated as free text. Citations
are real paths/lines verified during investigation.

### 1.1 Schools — **three** competing sources of truth

| # | Source of truth claimant | Path | What it stores | Authority |
|---|---|---|---|---|
| A | `schools.json` registry | `data/registries/schools.json` | `token → {display_name, aliases, color_hex, color_palette, short_description}` | **Should be canonical** |
| B | `LANE_DISPLAY` literal | `assets/app.js:72-106` | `token → display_name` (hardcoded, 35 rows) | A second, drifting registry |
| C | `t.school` free text | every `data/thinkers/*.json` | a display string typed by hand | Drifts from A |
| D | `per_school[].school` | every `data/glossary/*.json` | a display string typed by hand (133 distinct values) | Drifts from A |

**Concrete drift already measured (via `scripts/check_entity_consistency.js`):**

- **83 of 247 thinkers** carry a `school` string that does not equal the
  `display_name` (or a declared alias) of their own `school_color_token`.
  Examples: `nagarjuna.json` token `madhyamaka-comparator` says
  `"Cross-tradition"` but the registry says `"Mādhyamaka"`;
  `apadeva.json`/`salikanatha.json`/`parthasarathi.json` say `"Mīmāṃsā"` vs
  registry `"Pūrva-Mīmāṃsā"`; the whole Trika cluster
  (`utpaladeva`, `somananda`, `vasugupta`, …) says `"Pratyabhijñā/Trika"`
  (no spaces) vs registry `"Pratyabhijñā / Trika"`.
- **A vs B drift exists in the registry layer itself:** `LANE_DISPLAY` has rows
  for `purna-advaita`, `vyakarana-comparator`, `alankara-comparator` that have
  **no entry in `schools.json` at all** — so for those tokens the *only* source
  of truth is a string buried in `app.js`. And where both exist they disagree on
  punctuation (`"Śākta · Krama / Kālīkula"` in app.js vs
  `"Śākta — Krama / Kālīkula"` in the registry).
- **The exact reported failure mode (Madhva):** `dvaita` resolves to
  `"Tattva-vāda"` in the registry; the glossary still carries **116** per-school
  labels that do not match any registry name, including
  `"Tattva-vāda (Dvaita)"`, `"Tattva-vāda (Madhva)"`, `"Vaiṣṇava (Madhva)"`,
  `"Advaita Vedānta"`, `"Trika / Kashmir Śaivism"`. Some of these are *legitimate*
  finer-grained sub-positions; many are pure aliasing drift. (See §2.4 for how
  the target model distinguishes the two.)
- The Gītā commentary **was** `"Dvaita Vedānta"` per-locus and had to be
  hand-fixed to `"Tattva-vāda"` (now 17 consistent occurrences, 0 of the old
  string). That hand-fix is exactly what this plan makes unnecessary.

**Why drift is structurally guaranteed:** `renderHeroBlock` in
`assets/app.js` prints `t.school` **directly** (the `schoolText`/`school-pill`
path, ~:2005-2027) (after stripping
parentheticals), never going through the registry. The token→registry path is
used for color (`colorFor`, `app.js:476`) and lane label
(`laneDisplayName`, `app.js:119` — which *does* prefer the registry), but the
**pill the reader sees is the free-text copy.** So a thinker can render the wrong
school name while sitting in the correctly-colored lane.

### 1.2 Commentator voices (Gītā reader) — name/school/work repeated per locus

`gita/sthitaprajna/commentaries.js` (`window.GITA_COMMENTARY`) is
`{ locus → [ {voiceId, author, school, work, locus, sanskrit, ourRendering, words[] …} ] }`.

- Only **4 distinct voices** (`shankara`, `madhva`, `sridhara`, `madhusudana`),
  but **71 entries**, each restating `author`, `school`, `work`. Today they are
  internally consistent *only because they were last hand-fixed* — there is no
  guard.
- A *fourth* copy of the same fact lives in `assets/gita.js`: `VOICE_YEAR`
  (`gita.js:104`) and `VOICE_THINKER` (`gita.js:113`) are keyed by the **display
  name string** (`"Madhva (Ānandatīrtha)"`, `"Madhva"`, `"Śrīdhara Svāmī"`,
  `"Śrīdhara"` — note the doubled keys to absorb naming variance). `buildVoices`
  (`gita.js:136`) reconstructs voice identity from `c.author` and `c.school`.
- These voices are *also* thinkers (`data/thinkers/madhva.json`, etc.) with their
  own canonical `name`, `name_iast`, `school_color_token`, dates — a fifth copy
  of name/school/dates that `VOICE_YEAR`/`VOICE_THINKER` manually mirror.

### 1.3 Works (texts) — free text, no registry

`work` ("Gītā-bhāṣya", "Subodhinī", …) appears as free text in each Gītā entry
and `engaged_works[].title` in thinkers. There is **no works registry**. Same
text can be titled differently in two places with nothing catching it. (Lower
priority than schools/voices — fewer call sites — but the same disease.)

### 1.4 Terms (glossary) — partly self-consistent, not yet corpus-derived

- The glossary is **243 files + `manifest.json`** (a flat `terms[]` list).
  Each term has `term_key`, `term_iast`, `aliases[]`, `per_school[]`.
- Good news: the **corpus already references the glossary by key.** Gītā words
  carry `glossaryKey`, and `check_gita_terms.js` already confirms **all 113
  distinct `glossaryKey`s used resolve to a real entry** (0 dangling). This is
  the one place the "build on itself" idea is already working.
- Gap 1 (**reverse direction**): nothing checks that a glossary term which *says*
  it has primary loci in the corpus actually appears there, nor that the long
  romanized-Sanskrit blobs in `per_school[].definition` link their technical
  terms back to the glossary. The glossary is hand-authored, not *derived* from
  the texts.
- Gap 2 (**school label drift**, = §1.1 D): `per_school[].school` is free text.

---

## 2. Target architecture — one definition, referenced by id

Principle: **an entity is defined once, in a registry, keyed by a stable id.
Everything else references the id and resolves the display at load.** Invalid
states (a school string that doesn't exist; a voice whose school disagrees with
the thinker record) become *unrepresentable*, not merely *discouraged*.

### 2.1 Canonical registries (the single sources of truth)

`data/registries/schools.json` **already is** the school registry — keep it,
make it authoritative, and close its gaps (add the 3 missing tokens; reconcile
its strings with `LANE_DISPLAY`, then delete `LANE_DISPLAY`). Add two siblings:

**`data/registries/people.json`** — canonical thinkers/commentators, keyed by id.
This can be *generated* from the existing `data/thinkers/*.json` (they already
have `id`, `name`, `name_iast`, `school_color_token`, dates) so we do not
re-author anything — we just stop *also* storing the derived facts elsewhere:

```jsonc
// people.json (generated index; thinkers/*.json stay the per-person source)
{
  "madhva": {
    "name": "Madhva",
    "name_iast": "Madhva",
    "alternate_names": ["Ānandatīrtha", "Pūrṇaprajña", "Madhvācārya"],
    "school_token": "dvaita",     // -> schools.json (NOT a free-text school)
    "year": 1238                  // from dates_low; feeds the Gita voice ordering
  }
  // …
}
```

**`data/registries/works.json`** — canonical texts, keyed by id (new, small):

```jsonc
{
  "madhva-gita-bhasya": { "title": "Gītā-bhāṣya", "author_id": "madhva", "lang": "sa" },
  "shankara-gita-bhasya": { "title": "Gītā-bhāṣya", "author_id": "sankara", "lang": "sa" }
}
```

### 2.2 Thinkers reference the registry; stop storing the school *name*

`data/thinkers/*.json` already carry `school_color_token` — that is the id. The
free-text `t.school` becomes **derivable** and should be *removed* from the
hand-authored fields (or, transitionally, validated to equal the registry —
§5 Phase 1). The app changes one line:

```js
// app.js renderHeroBlock — today:
const schoolText = stripDesc(t.school);
// target: resolve through the single source of truth
const schoolText = state.schools[t.school_color_token]?.display_name
                || t.school_color_token;
```

**Sub-positions stay expressible.** Some current `t.school` strings are *finer*
than the lane (e.g. "Continental Philosophy" inside the `cross-tradition` lane,
"Vijñāna Vedānta" inside `advaita`). The model keeps these as a **separate,
explicit field** — `sub_school` already exists, and the registry should gain an
optional `sub_schools` table (or reuse `data/registries/sub_schools.json`,
which already exists at 45 KB). Rule: the **lane name** always comes from the
token+registry; any finer label is a *typed sub-position*, never a re-spelling of
the lane.

### 2.3 Gītā per-locus entries carry only `voiceId`

Target shape for `commentaries.js` — strip the duplicated metadata down to the
reference; resolve name/school/work/year at load from the registries:

```jsonc
// commentaries.js — per entry, target
{
  "voiceId": "madhva",          // -> people.json (name, school_token, year)
  "workId":  "madhva-gita-bhasya", // -> works.json (title)
  "locus": "2.55",
  "sanskrit": "…",
  "ourRendering": "…",
  "words": [ … ]                // the slot system is unchanged
}
```

`gita.js` then deletes `VOICE_YEAR` and `VOICE_THINKER` (the string-keyed maps)
and builds voices from the registries:

```js
// gita.js buildVoices — target sketch
const person = PEOPLE[c.voiceId];                 // injected by host or fetched
ensure(c.voiceId, person.name,
       SCHOOLS[person.school_token]?.display_name, person.year);
```

This collapses §1.2's five copies of "who is Madhva and what school" to one
(`people.json`, itself generated from `madhva.json`).

### 2.4 Glossary derived/validated from the corpus

Two moves, in increasing ambition:

1. **Validate `per_school[].school` against the registry (cheap, do first).**
   Each `per_school` entry gets an optional `school_token` (the canonical id).
   When present, the *display* comes from `schools.json`; the existing free-text
   `school` field is kept only for **annotated sub-positions** and must parse as
   `<registry display_name> (<annotation>)` or be a declared sub-school — the
   checker enforces this, ending the 116-label drift while preserving legitimate
   distinctions like "Advaita (anirvacanīya-khyāti)".

2. **Derive the glossary index from the texts ("build on itself").** The corpus
   already points *into* the glossary (`glossaryKey`). Add the reverse link as a
   generated artifact: a small Node script walks `verses.js` + `commentaries.js`
   (and, later, any new text added under the same schema), collects every
   `glossaryKey` actually used and the loci it appears in, and writes a generated
   `data/glossary/usage_index.json` (`term_key → [loci]`). Then:
   - the glossary popover can show "appears in: BG 2.55, 2.62…" for free;
   - a checker flags a glossary term whose `primary_loci` claim a text we have
     but whose key never appears in that text (currently impossible to catch);
   - **the long romanized-Sanskrit `definition` blobs** in `per_school[]` get the
     same treatment as Gītā free-text: run their IAST through the
     `glossaryRegex`/`HOST_LINKIFY` path so every technical term in a definition
     auto-links to its glossary entry, and a checker flags any IAST headword that
     *has* a glossary entry but is *not* linked. This is the literal "glossary
     derived from the texts including the blobs" the owner asked for, and it
     reuses machinery that already exists in `app.js` and `check_gita_terms.js`.

**Note:** the glossary is the one area where the corpus-derivation payoff is
real and worth a generate step. Schools/voices need only *referencing* +
*checking*; the glossary benefits from *generation*.

---

## 3. Framework verdict: Svelte vs vanilla+data-layer vs minimal-checks

Decision criteria, weighted by the actual constraints (no build step today;
1-person + agent-swarm team; deploy-on-push static site; pain is data not UI).

| Option | Fixes the drift? | Cost | New failure surface | Verdict |
|---|---|---|---|---|
| **Svelte (or any SPA framework)** | Only incidentally — you'd still hand-type the same strings unless you *also* build the registry layer | **Very high**: rewrite `app.js` (5 097 lines) + `gita.js` + reauthor templates; introduce `package.json`, a bundler, a CI build, and a deploy artifact (Pages would serve `/build`, not source) | A build pipeline to maintain, version, and debug; loses the "view-source = the site" property; agent swarm now needs `npm install` to make a content edit | **No.** Solves a problem (UI reactivity) the site doesn't have; doesn't solve the one it does. |
| **Vanilla JS + a data layer + checks** (recommended) | **Yes, directly**: registries become canonical, data references ids, app resolves at load, checkers fail on drift | **Low–moderate**: ~1 line change per render site, `school` field removal/validation, two generated registries, extend two existing checkers | A generated `people.json`/`usage_index.json` that must be regenerated when sources change (guarded by a check) | **Yes.** Leanest path that actually ends drift. Preserves no-build deploy. |
| **Minimal checks only** (no restructure) | Catches drift after the fact; doesn't prevent re-typing | **Lowest**: ship `check_entity_consistency.js` + CONTRIBUTING note | Drift still *occurs*, just gets caught in review | Acceptable **fallback** (see §6), not the destination. |

**On a build step / TypeScript.** A *full* TS migration is not warranted — the
data is JSON and the renderers are stable. But **one tiny, optional Node script**
is worth it: the glossary `usage_index.json` + `people.json` generator. Keep it
**out of the deploy path** — run it as a pre-commit/CI check that *verifies the
committed generated files are up to date* (regenerate, `git diff --exit-code`),
exactly like the existing read-only checkers. The site keeps deploying source
with no bundler. If the team later wants type safety on the registries
specifically, a `*.d.ts` + `// @ts-check` on `app.js`'s data-loading functions is
a far smaller step than Svelte and can be added independently.

---

## 4. Incremental migration path (phased, each phase shippable)

Each phase leaves `main` deployable and is independently revertible. No phase
requires a build step to deploy.

**Phase 0 — Guard (ship now, ~half a day).**
Land `scripts/check_entity_consistency.js` (already written, read-only). It does
*not* change behavior; it documents the 106 issues and prevents *new* drift once
wired into review (§6). Add the CONTRIBUTING notice.

**Phase 1 — Schools: collapse to one registry.**
1. Close registry gaps: add `purna-advaita`, `vyakarana-comparator`,
   `alankara-comparator` (and any other LANE-only tokens) to `schools.json`;
   reconcile punctuation between `LANE_DISPLAY` and the registry.
2. Delete `LANE_DISPLAY` from `app.js`; `laneDisplayName` already falls through
   to the registry first (`app.js:121`). Keep `LANE_DISPLAY_COMPACT` (it's a
   genuinely different, viewport-specific concern) or move it into the registry
   as `display_name_compact`.
3. Change the hero pill to resolve via token (§2.2 one-liner).
4. Run the checker; fix the 83 thinker `school` strings — *or better*, since the
   pill now ignores `t.school`, **delete `t.school`** from thinkers whose value
   was just the lane name, and convert genuine sub-positions to `sub_school`.
   Checker enforces: `t.school` (if present) must equal registry name or be a
   declared sub-position. Ships green.

**Phase 2 — Gītā voices: reference, don't repeat.**
1. Generate `people.json` from `data/thinkers/*.json`.
2. Add the checker invariant (already in PoC): every `voiceId`'s
   author/school/work tuple is identical across loci. Ship that guard first.
3. Migrate `commentaries.js` entries to `{voiceId, workId, locus, sanskrit,
   ourRendering, words}`; add `works.json`. Update `gita.js buildVoices` to read
   the registries and **delete `VOICE_YEAR`/`VOICE_THINKER`**. The slot system
   (`words[]`, `{i:…}` english) is untouched — `validate_gita_slots.js` and
   `check_gita_terms.js` keep passing.

**Phase 3 — Glossary: validate labels, then derive usage.**
1. Add optional `school_token` to `per_school[]`; checker validates the display
   against the registry, allowing `(annotation)` sub-positions. Ends the 116-label
   drift.
2. Add the `usage_index.json` generator + the "key claims a text it never
   appears in" check.
3. Linkify the romanized-Sanskrit `definition` blobs through the existing
   glossary-regex path; checker flags an unlinked IAST headword that has an entry.

**Phase 4 (optional) — works registry everywhere + `// @ts-check` on the data layer.**
Point `engaged_works[].title` and any remaining free-text titles at `works.json`;
add `@ts-check` + a `registries.d.ts` so the loaders are type-checked in-editor
without a bundler.

---

## 5. Consistency-check tooling to add (so it can't regress)

Extend the **existing** Node checkers — they already evaluate the `.js` data
files in a sandbox with `new Function("window", code)` and cross-read
`manifest.json`, so no new infrastructure is needed.

Existing (keep): `scripts/validate_gita_slots.js` (slot indices),
`scripts/check_gita_terms.js` (preserve/translate term policy, glossaryKey
resolves).

New / extended:

1. **`scripts/check_entity_consistency.js`** (delivered with this plan):
   - LANE_DISPLAY ↔ schools.json agreement (and LANE-only token gaps);
   - every `thinker.school` ↔ its `school_color_token` registry name;
   - Gītā voice author/school/work identical across all loci for a `voiceId`.
   After Phase 1–2 the thinker/voice rules tighten to "string must be *absent or*
   a declared sub-position," and the LANE check becomes "LANE_DISPLAY deleted."
2. **Glossary label check** (Phase 3): `per_school[].school` must resolve to a
   registry name or parse as `<registry name> (<annotation>)`.
3. **Glossary↔corpus check** (Phase 3): generated `usage_index.json` must be
   up to date (`regenerate && git diff --exit-code`); every `glossaryKey` used
   resolves (already covered by `check_gita_terms.js` — keep); every glossary
   term claiming a locus in a text we hold actually appears there.
4. **Wire into deploy.** There is no CI today. Add a single GitHub Actions
   workflow (`.github/workflows/checks.yml`) running `node scripts/validate_gita_slots.js
   && node scripts/check_gita_terms.js && node scripts/check_entity_consistency.js`
   on PR/push. This is *not* a build step (it produces no artifact; Pages still
   deploys source) — it's a gate. Optionally mirror it as a `pre-commit` hook so
   agents catch drift before pushing.

---

## 6. "If we do nothing structural" fallback (minimum to ship this week)

If the restructure is deferred, do at least this — it catches drift even though
it doesn't prevent re-typing:

1. **Ship `scripts/check_entity_consistency.js` as-is** (done; read-only, exits
   non-zero on drift). It already surfaces all 106 current issues.
2. **Add the CI gate** from §5.4 (or a pre-commit hook) so the checker actually
   runs. Without this, the script is just documentation.
3. **Add a CONTRIBUTING notice** — `CONTRIBUTING.md` or a section in `CLAUDE.md`
   (which agents already read):
   > *Schools have ONE source of truth: `data/registries/schools.json`, keyed by
   > `school_color_token`. Never type a school display name in a thinker, glossary,
   > or Gītā entry — reference the token and let the app resolve it. Commentator
   > identity lives in `data/thinkers/<id>.json`; Gītā entries reference it by
   > `voiceId`, not by repeating name/school/work. Run
   > `node scripts/check_entity_consistency.js` before committing.*
4. **One-time cleanup** of the 83 thinker strings + 116 glossary labels to green
   the checker, so the gate starts from a clean baseline.

This fallback is genuinely useful on its own and is also exactly Phase 0 of the
real plan — nothing is wasted.

---

## 7. Appendix — files cited

- Registries: `data/registries/schools.json`, `data/registries/sub_schools.json`,
  `data/registries/sub_axes.json`, `data/registries/pramanas.json`.
- App: `assets/app.js` (`LANE_DISPLAY` :72, `laneDisplayName` :119,
  `colorFor` :476, hero pill `renderHeroBlock` :2027, glossary load :318).
- Gītā reader: `assets/gita.js` (`VOICE_YEAR` :104, `VOICE_THINKER` :113,
  `buildVoices` :136, render :162-218), `gita/sthitaprajna/commentaries.js`
  (`window.GITA_COMMENTARY`), `gita/sthitaprajna/verses.js`.
- Data: `data/thinkers/*.json` (247), `data/glossary/*.json` (243) +
  `data/glossary/manifest.json`.
- Existing checkers: `scripts/validate_gita_slots.js`, `scripts/check_gita_terms.js`.
- Standard: `docs/SANSKRIT_TRANSLATION_STANDARD.md` §4 (glossary), §7-§8
  (faithful rendering / preserve-vs-translate; enforced by `check_gita_terms.js`).
- Deploy: `CNAME` (`vedanta.eeshan.xyz`), no `package.json`, no
  `.github/workflows/` — pure static, deploy-on-push.
- This plan's PoC: `scripts/check_entity_consistency.js`.
