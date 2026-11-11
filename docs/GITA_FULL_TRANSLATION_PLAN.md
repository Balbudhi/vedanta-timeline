# The Bhagavad-Gītā, word by word: project document

This is the one document for the Gītā translation: its goal, its objectives, the pipeline, the library,
the current state and the roadmap.
- The rules are in the [translation standard](SANSKRIT_TRANSLATION_STANDARD.md).
- The English procedure, with Sri Aurobindo's criteria, is in
  [ENGLISH_CRAFT](gita_briefs/ENGLISH_CRAFT.md).
- How to run the code is in [`scripts/gita/translate/README.md`](../scripts/gita/translate/README.md).

This document links to those and does not restate them. Superseded designs and briefs are in
[`docs/history/gita/`](history/gita/).

*Rewritten 2026-11-10 after the owner rejected the third pipeline design (see §7). The pipeline being
built is specified in [`GITA_PIPELINE_SPEC.md`](GITA_PIPELINE_SPEC.md). §6 describes the code that
exists today. Amended 2026-11-11 to the pipeline's design v2 and the owner's decisions (§3, §4.2, §6.1, §8, §8.5
status, §9).*

## 1. Goal

The goal is a complete word-by-word English translation of the Bhagavad-Gītā: the BORI critical text,
700 verses, published on vedanta.eeshan.xyz as one article. The article has:
- the Devanāgarī text;
- the IAST word division, with a card on every word;
- the English line;
- a recitation synced verse by verse.

It is the best translation by the owner's measure. It is richer, more exact and freer than the published
ones, and it reads as English worth reading aloud.

The translation is made by smart models, chosen on purpose because they know Sanskrit and write well.
They work inside a pipeline that the owner can run with Codex, ChatGPT or Claude. Code does everything
exact and keeps the record. The model reads, judges and writes.

## 2. The owner's goals

These are the owner's goals as stated, with their entries in the private requirements register
(`docs/gita_briefs/REQUIREMENTS_REGISTER.md`). Nothing is added to them. Numbers the pipeline measures
(tokens, time, calls) are facts reported against these goals, not goals of their own.

**The translation.**
1. **The definitive word-by-word Gītā**, the best by the owner's measure, following Sri Aurobindo
   and the owner in the use of English and the way of translating (R4, R121).
2. **Lossless in the line.** Every meaning, signification and grammatical feature is carried by the
   line itself; there is no notes layer (R5, R118).
3. **Never collapse a richer word.** The text's choices are intentional (R16). A word that means
   several things at once (āditya: the sun and Aditi's son) is kept in Sanskrit or rendered by a
   Joycean formation of real English, unless English in context carries the whole. This is decided
   word by word; some words can be translated (R25, R31, R125, R126).
4. **It reads well.** Rhythm and grammar in Sri Aurobindo's sense; meaning first, but never clunky or
   confusing; the full resources of English (R13, R15, R28, R38, T1).
5. **Continuity and consistency** in a passage, a chapter and the whole book (R127).
6. **Meaning from Sanskrit, in the owner's order**: decode, then morpheme meanings, then lexical
   texts, then usage (Gītā and Mahābhārata), then commentaries last as witnesses. Never through
   Sanskrit–English dictionaries (R119, R120, R21). The model may use what it knows of Sanskrit (R130).
7. **Our English is our own**, made without published translations. They come after our line, to
   check and defend it (R42, R51, R131, M8).

**The pipeline.**
8. **Smart models translate and write; code does everything else** it can do exactly (R98, R129).
9. **Minimise tokens and time; performance-optimised; as easy as possible** (R129). Fast, cheap and
   parallel.
10. **A library that builds up**: each decision (English or kept Sanskrit) with its precedent and
    reason, so later chapters are easier and consistent (R128).
11. **Runnable by the owner with Codex, ChatGPT or Claude** (R112, R113).
12. **Published on vedanta.eeshan.xyz with a synced recitation**; the owner reads it and the feedback
    flows back (R114, R115).

## 3. The pipeline

The engineering specification is [`GITA_PIPELINE_SPEC.md`](GITA_PIPELINE_SPEC.md). It gives the
division of labour between code and model, the data types, and every step's input, output,
procedure, invariants, failure handling, checks and tests (design v2, 2026-11-11). In short, per passage of
consecutive verses:

| # | Step | Who |
|---|---|---|
| 0 | Prepare: grammar settled by rule (residual forks only), morphemes, Sanskrit lexical texts, usage, the verse's metre, word order and sound repeats; nothing from the commentaries | code |
| 1 | Understand: construal, forks, every active sense with its source, in the owner's order (one call, pending the pre-registered ablation) | model |
| 2 | Write, turn A: what the writer is looking for in each word (senses, the English form the Sanskrit requires, root image, register, the words it has in mind) | model |
| 3 | Dictionary: the words, formations and phrases the writer named, looked up by key, with the English family of the Sanskrit root; never a search by sense description | code |
| 4 | Write, turns B–C: the lines; each decision cites the dictionary sense it relies on, and a formation or kept word lists the candidates checked; corrections to code's findings | model |
| 5 | Check: exact checks only, owner rows included | code |
| 6 | Witnesses: the commentaries; a valid reading the line does not hold goes back to the writer | model |
| 7 | Review and revise | model (2 calls) + code |
| 8 | Library update; at chapter end, one consistency pass | code + model |
| 9 | Published translations, privately: losses, missed construals, better words; our choices defended | model |
| 10 | Owner sheet and publish | code |

**Where the commentaries enter:** step 6, after our line exists, as witnesses; nothing derived from them
reaches an earlier step, the grammar included. **Where the published translations enter:** step 9 only,
after the chapter's lines exist.

## 4. The library

### 4.1 What it is

The library holds every decision with its precedent:
- the owner's rows: `data/glossary/term_policy.json` (65 rows; they bind);
- the seed rows: `scripts/gita/translate/seed_terms.json` (54, provisional);
- the decisions the pipeline makes (provisional until the owner reads them);
- the renderings in the published chapter 12, chapter 5 and the thematic readers
  (`gita/ch12`, `gita/ch5`, `gita/kama`, `gita/sthitaprajna`), read as precedents.

Each row records:
- the lemma and the sense;
- the rendering and its English forms (noun, verb, participle, plural…), or the Sanskrit kept, or a
  formation;
- the senses it carries and any it loses, with the reason;
- the rejected alternatives;
- the loci where it was used, and its status: owner, seed or provisional.

A word in the library comes to the writer as its row, a few lines long, instead of a card of evidence.
That is how later chapters become easier and consistent (goal 10). Measured on the BORI packets: of the Gītā's 9,121 word occurrences (3,027 lemmas), the share whose lemma already occurred in an earlier chapter is 54% in chapter 2, 71% in chapter 7, 76% in chapter 12 and 80% in chapter 18.

### 4.2 Translate, form or keep: the richness test

For each (lemma, sense) not yet decided:
1. List the senses active here. These include the derivational meaning (yoga), the conventional meaning
   (rūḍhi), the kośa senses the context activates, and the root's image where it is live.
2. If an English word or a short, very good phrase carries all of them without adding anything,
   translate.
3. Otherwise, if a formation of real English words carries all of them and passes ENGLISH_CRAFT step 3d,
   use the formation.
4. Otherwise, keep the Sanskrit. The card gives every sense.

A formation or a kept word records the English candidates checked, each looked up in the dictionary, and the
sense each lacks (rulebook R12).

Names and epithets follow the same test, and none is collapsed (rulebook R11).
- A name is kept, formed, or rendered by its meaning only where that rendering carries the whole. For a name
  whose derivation is all it says, such a rendering can (owner decision, 2026-11-10): *pārtha*, "son of
  Pṛthā".
- A name that is both a thing's conventional name and a live meaning cannot (yogarūḍha): *āditya* (the
  sun; Aditi's son), *śaśāṅka* (the moon; the hare-marked), *pāvaka* (fire; the purifier),
  *vaiśvānara*, *soma*. Either alone collapses the word. Such a name is kept, or a formation holds both.
  The owner decides each such row.
- Two Sanskrit words may share an English word only if neither loses anything by it (standard §7.6, as
  amended 2026-11-10).

### 4.3 Changing a row

When the owner changes a row, code lists every place it was used and re-renders those word places. The
lines concerned are reviewed again. Nothing else is re-translated.

## 5. Where the meaning comes from

The owner's order is fixed: decode, then morpheme meanings, then lexical texts, then usage, then
commentaries last as witnesses. The model is a reader of Sanskrit. It states what a word means and is
held to the sources: each sense names the text that gives it. Where its reading departs from every text,
it says so. Sanskrit–English dictionaries never decide a meaning (standard §6.4). The source inventory is
prakriya `docs/research/INTERPRETER_VS_KIT_20261108.md` §3; the lookups are prakriya `docs/GITA_KIT.md`.

## 6. Current state (measured 2026-11-10)

### 6.1 The code that exists

| Part | Files | Use in the new pipeline |
|---|---|---|
| Packets: text, analyses, derivations, concordance, commentaries | `scripts/gita/build_all_packets.py`, `build_commentary_packets.py`, `gitapipe/` | Step 0, as is |
| Grammar engine | prakriya `scripts/gita_kit/grammar.py` (Vidyut 0.4.0): 99.48% of 9,121 padas analysed, 99.16% derived back | Step 0, as is |
| Sanskrit evidence | `sanskrit_card.py`, `evidence.py`, `affix_meanings.json`, `mbh_usage.py` | Step 0, through `scripts/gita/sources/` (spec §3) |
| English dictionaries and search | `english_bench.py`, `english.py`, `english_roots.py`, `english_select.py` | Replaced at step 3 by `sources/english_facts.py`, lookup by key (spec §5); the old modules are deleted after their consumers migrate |
| Formations | `formations.py` | Replaced by `formation_record` (spec §5) |
| Line facts | `line_score.py` | Replaced by the line checks (spec §5) |
| Model runner | `runner.py` (Codex; Claude) | All model steps |
| Published-translation check | `blindcheck.py` | Step 9, reworked |
| Publication | `publish.py` → `scripts/build_gita_chapter_reader.py` | Step 10, through `publish_session.py` (spec §9) |
| Orchestration | `drive.py construe`, `pipeline.py`, the six-stage `session.py` | Replaced by `run.py` (spec §7) |

### 6.2 What the third design did (ch15-v10, 20 verses)

| Stage | Wall time | Tokens | Calls |
|---|---|---|---|
| Parse | 12.5 min | 16.0M (the model paged a 60–90 KB file with shell commands; 553k for 15.9) | 2–3 rounds per verse |
| Meaning, translate, review | 28 min | ≈6M in, 0.36M out | 151 |
| Consistency (re-translates whole units) | 17 min | — | 41 |
| Published-translation check | 7 min | 0.6M | 19 |

Total: about 65 minutes and about 23M tokens for 20 verses.

Line-by-line audit with traces (private; it quotes published translations at word level):
`/private/tmp/claude-501/-Users-eeshan-Dev-prakriya/d17505e7-cee7-49c2-815a-5183c68df89d/scratchpad/v10_audit_*.md`.

### 6.3 Publication

- Live: chapter 12 (2026-11-08) and chapter 5 (an older reader), plus the thematic readers.
- Chapter 12's audio is P R Iyer, provisional.
- `publish.py` builds the builder's input from a run. It fails closed on the fields that need owner
  decisions (§8).

### 6.4 Audio

One lawful, complete recitation with verse-level timing, under the rules in
[`AUDIO_ALIGNMENT_STANDARD.md`](AUDIO_ALIGNMENT_STANDARD.md).
- `scripts/audio/align_gita_chapter.py` aligns with two independent acoustic models.
- Manifests stay `provisional` until the owner listens.
- Lawful candidates (archive.org):
  - A. Sakhare Maharaj (Public Domain Mark; a written licence to be requested);
  - B. P R Iyer (CC BY-NC-ND 4.0);
  - C. Samskrita Samvadah (Public Domain Mark).

## 7. Why the third design failed, and what is kept from all three

Three designs were built.
1. **Agents with tools and disk jobs.** They made 40–90 tool calls per job, verified guesses instead of
   finding words, and turned commentators' glosses into senses.
2. **Lexicon-first.** Each word was decided per lemma, out of context, by a code score: odd words,
   translationese lines, and about 650 calls a chapter.
3. **One call per sentence, policed by code.** Each failure added a rule or a check, until the pipeline
   worked against the model:
   - A meaning call had to give one literal meaning and was told not to name what a word refers to.
     That gave "hare-marked one" for *śaśāṅka* and "purifier" for *pāvaka*.
   - Every English word had to come from a six-word list searched from that literal. That gave
     "monocarpic plants", and the plain words could not get in.
   - A trace check reverted the reviewer's sound fixes and accepted the writer's own notes as evidence.
   - The version with the fewest errors won over the better line.
   - A consistency stage applied "distinct Sanskrit words get distinct English" to plain synonyms, and
     re-translated whole units to change one word.
   - A heavy parse let one commentator's paraphrase move a particle ("only after" in 15.9).

   No step asked the question that matters: which senses are active here, and can English carry all of
   them? The model's judgement was spent on satisfying checks. Meanwhile no step remembered decisions
   from one chapter to the next.

What is kept:
- from the first design, the model's judgement in context;
- from the second, the library;
- from the third, code doing the exact work, the evidence in the owner's order, the dictionaries and
  the formation tests.

What is dropped:
- tools and file reading by models;
- out-of-context word decisions;
- code that chooses or vetoes words;
- post-hoc re-translation.

## 8. Decisions

### 8.1 Decided by the owner (2026-11-10)

- Names and other words carrying more than one meaning are not collapsed. They are kept, or rendered by
  a formation that holds every meaning, unless an English word in context carries the whole (§4.2). Some
  may be translated: the decision is per word, and the owner reviews each row.
- A richer word is never collapsed into a plainer English word (standard §7.6, amended).
- Lossless in the line, and it reads well, with continuity in the passage, the chapter and the book.
- The library accumulates decisions and their precedents so that later chapters are easier and
  consistent.
- Smart models translate and write. Code does everything exact. Tokens and time are minimised.
- Published translations: after our line, as a check (M8). The register is
  `docs/gita_briefs/REQUIREMENTS_REGISTER.md` (private).
- *krodha* is kept in Sanskrit, like *kāma* (owner decision 2026-08-01, reaffirmed 2026-11-10; recorded
  2026-11-11 as the `term_policy.json` row `krodha.system`).

### 8.2 Open (owner)

| Decision | Note |
|---|---|
| The yogarūḍha names in chapter 15: āditya, śaśāṅka, pāvaka, vaiśvānara, soma | Kept, or a formation each (§4.2) |
| Review of the 54 seed rows (puruṣa, ātman, īśvara …) | They bind provisionally |
| Recitation source (A, B, C, or a commissioned reciter) | Chapter 12 uses B, provisional |
| Builder rules for pipeline output: five consulted secondaries per verse, and whether the pipeline's review stands as the independent-review record | Block publication |
| Claude runner: paid extra usage, or Codex only | The account refused the first Claude call |
| Admit the Mahābhārata (no redistribution licence) to the library, or keep it local | It is git-ignored |

## 8.5 Current milestone (set 2026-11-10, evening)

**Goal.** The staged pipeline translates Bhagavad-Gītā 7.1–7.12 as the rulebook intends, and is shown to be
better than giving the model the text alone.

**Done when every check below passes, measured on the run records:**
1. **Quality.** Two independent blind judges rank the staged lines above the text-only lines (experiment arm
   A) on fidelity and on English, over 7.1–7.12.
2. **The owner's decisions hold.** No line breaks an owner row of `term_policy.json` (manas stays manas), and
   code enforces this.
3. **The order holds.** No commentary or commentator reading reaches stages 1–5. Every stage-6 change is tied
   to the reading it adds.
4. **The checks run.** Every rulebook W3 check is implemented and passes on every final line. Every accepted
   review edit is present in the final line.
5. **No contamination.** No prompt carries an answer for a verse under test.
6. **Each stage earns its place.** Every source layer kept in the session improves the lines in a with/without
   comparison on 7.1–7.3. Tokens per verse are measured and reported.
7. **The word studies.** The studies of the Gītā's names meet the description standard in the studies audit
   (audit2/studies/REPORT.md): correct occurrences, glosses aligned by word, full naming passages, and a
   description in four parts. The glossary drafts pass the repository's v2 validator.

**Failures being fixed.** They are recorded in the four audits of 2026-11-10 (scratchpad `audit2/`:
project, session, sources, studies). Each is assigned to one workstream and is closed only by a test that
reproduces it and passes.

**Amendment (owner, 2026-11-11).** The goal is the whole pipeline, finished: simple and minimal, yet comprehensive.
It has every stage the owner specified and each stage works as intended. Code does all the exact work and hands
the model clean material: grammar settled, nothing wrong or irrelevant, and each source used the way a scholar
uses it. An English dictionary is used to know a chosen English word, never to reverse-search for one. The model
makes only the judgements that code cannot make. The pipeline is planned, critiqued, implemented and tested on
7.1–7.12 against the checks above before it is called done.

Task list (design files are private, in `internal/gita_pipeline/design/`):
1. The owner's intent for every stage, from every chat (`INTENT.md`).
2. An empirical audit of every stage's input and output on 7.1–7.12 (`AUDIT_*.md`).
3. One design for each stage: what code does, what the model receives and returns, and how it is checked.
4. Adversarial critique, including one critic on a different model, until no material finding remains.
5. `GITA_PIPELINE_SPEC.md` amended, and tests written before the code.
6. The implementation, with its tests passing.
7. A run on 7.1–7.12 that passes checks 1–7, rerun after each fix until it passes.
8. A report to the owner of what was measured.

Status (2026-11-11): design v2 exists (`DESIGN.md`, after the first critique round), and `GITA_PIPELINE_SPEC.md`,
the rulebook, the standard, ENGLISH_CRAFT and `term_policy.json` are amended to it.

## 9. Roadmap

The owner confirmed the goals and the method on 2026-11-10. The work runs in waves; a wave starts when the
one before it has passed its tests.

| Wave | Work | Done when |
|---|---|---|
| 1 (running) | The pipeline of design v2: the source layer in `scripts/gita/sources/` (grammar, morphemes and lexical texts, usage, commentaries, English facts by key), the shared contracts, and `run.py` (spec §2–§7) | Each passes its tests (spec §8.1) |
| 2 | The commentary material per word for the witness step (spec §6.1); the word study for every Gītā lemma and name (rulebook U10), with name-meanings and grounded inner readings attributed to their sources | Every lemma of chapter 7 and chapter 1 has a study |
| 2 | The glossary: every entry concerning a Gītā term rewritten to rulebook §6, and the missing entries written | Gītā terms all covered; each statement sourced |
| 3 | The ablation and the milestone: the pipeline against the text-only run on 7.1–7.12 and a held-out passage, 1.1–1.12 (where the names matter most), with blind judges (spec §8.2–§8.3) | The owner reads the lines |
| 4 | Chapter 7, then the book, chapters in order | The owner's reading, chapter by chapter |
| 5 | Publication and audio | Every chapter live, recitation verified |

## 10. Map

| Document | Role |
|---|---|
| [`GITA_RULEBOOK.md`](GITA_RULEBOOK.md) | The position and the rules: understanding, rendering, the line, the workflow, judging, cards; given to the model verbatim |
| [`GITA_PIPELINE_SPEC.md`](GITA_PIPELINE_SPEC.md) | The engineering specification of the pipeline |
| [`GITA_SITE_DESIGN.md`](GITA_SITE_DESIGN.md) | The design of the new Gītā website: chapter bar, article, audio-synced scroller with lock, word cards, glossary pop-ups; build order and open questions |
| [`SANSKRIT_TRANSLATION_STANDARD.md`](SANSKRIT_TRANSLATION_STANDARD.md) | The rules: reader, schema, grammar, meaning layer, forks, line rules, preserve or translate, other translations |
| [`gita_briefs/ENGLISH_CRAFT.md`](gita_briefs/ENGLISH_CRAFT.md) | Sri Aurobindo's criteria and the word-choice procedure |
| [`AUDIO_ALIGNMENT_STANDARD.md`](AUDIO_ALIGNMENT_STANDARD.md) | Audio timing |
| [`../scripts/gita/translate/README.md`](../scripts/gita/translate/README.md) | The code as it is, and how to run it |
| [`../scripts/gita/README.md`](../scripts/gita/README.md) | The packet builders and the whole-Gītā article |
| prakriya `docs/GITA_KIT.md` | The Sanskrit lookups and the grammar and meaning oracles |
| [`history/gita/`](history/gita/) | Superseded designs, briefs and audits |

| Location | What |
|---|---|
| `internal/gita_pipeline/` (local, git-ignored) | Packets, runs, the private store of published translations |
| `data/glossary/term_policy.json`, `scripts/gita/translate/seed_terms.json` | Owner rows; seed rows |
| `scripts/build_gita_chapter_reader.py`, `scripts/deploy_gita_chapter.sh`, `scripts/gita/build_whole_gita.py` | Building and deploying readers |
| `assets/gita.js`, `assets/gita.css`, `gita/ch*/` | The reader and published chapters |
| `scripts/audio/` | Recitation alignment and mastering |
