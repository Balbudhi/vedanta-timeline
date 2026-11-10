# The Bhagavad-Gītā, word by word: project document

This is the one document for the Gītā translation: its goal, its objectives, the pipeline, the library,
the current state and the roadmap.
- The rules are in the [translation standard](SANSKRIT_TRANSLATION_STANDARD.md).
- The English procedure, with Sri Aurobindo's criteria, is in
  [ENGLISH_CRAFT](gita_briefs/ENGLISH_CRAFT.md).
- How to run the code is in [`scripts/gita/translate/README.md`](../scripts/gita/translate/README.md).

This document links to those and does not restate them. Superseded designs and briefs are in
[`docs/history/gita/`](history/gita/).

*Rewritten 2026-11-10 after the owner rejected the third pipeline design (see §7). §3 describes the
pipeline being built. §6 describes the code that exists today.*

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

## 2. Objectives

### 2.1 The translation

| # | Objective | What it means | How it is checked |
|---|---|---|---|
| Q1 | **Lossless in the line** | Every word's meaning, signification and grammatical form (case force, voice, mood, number, negation, particles) is in the English line itself. No notes layer. | Code: every word has its place in the line. Review: no dropped or collapsed sense. |
| Q2 | **Nothing rich is collapsed** | The text's words are intentional. A word carrying several meanings at once keeps all of them: āditya is the sun and the son of Aditi. Such a word is kept in Sanskrit, or rendered by a formation that holds every meaning. It is translated only where English really carries the whole of it (§4.2). | Every decision records the senses active in context and which of them the rendering carries. |
| Q3 | **Reads well** | Exact, rhythmic, cadenced prose in Sri Aurobindo's sense: the exact and illuminating word, end-weight, figures kept, one register, and lines that parse on first hearing. | The reviewer reads the lines aloud. Then the owner reads them. |
| Q4 | **Continuity** | A passage reads as one movement. A chapter keeps one voice, and the book keeps one voice. | Passages are written whole. Each chapter's English is read once as a whole (§3, step 7). |
| Q5 | **Consistent** | The same word in the same sense gets the same English (or stays the same kept Sanskrit) across the book, held by the library (§4). A change of sense is deliberate and recorded. | Code checks every word against its library row. A deviation needs a recorded reason. |
| Q6 | **Grounded** | Meaning comes from Sanskrit: decode, morpheme meanings, lexical texts, usage, then commentaries as witnesses (standard §6.4). The model's own knowledge of Sanskrit is used, and the sources confirm or correct it. English comes from monolingual English dictionaries. | Each decision names its sources. |

### 2.2 The pipeline

| # | Objective | Target (to be measured on chapter 15, then on an unseen chapter) |
|---|---|---|
| P1 | **Models do the judgement; code does the rest** | Code covers splitting, morphology, derivations, evidence lookup, dictionary search, attestation, coverage and consistency checks, the library and publication. The model handles reading, choosing, writing and reviewing. |
| P2 | **Few calls with good input** | About four model calls per passage of about 8 verses. Everything goes inline in the prompt; there is no file reading by agents. |
| P3 | **Tokens** | At most about 20k tokens per verse all-in, about 15M for the book. Measured in v10: about 1.15M per verse. |
| P4 | **Time** | One chapter in 15 minutes or less (passages in parallel). The book in about five hours with chapters in order, less once the library lets chapters run in parallel. |
| P5 | **Gets cheaper as it goes** | Words already in the library need no evidence and no search. Measured on the BORI packets, if chapters are taken in order, the share of word occurrences whose lemma was seen in an earlier chapter is: chapter 2 54%, chapter 7 71%, chapter 12 76%, chapter 18 80%. 609 lemmas cover 69% of the 9,121 occurrences. |
| P6 | **Easy** | One command per chapter, resumable. Every prompt is self-contained. Any capable model can run it through `runner.py`. |

## 3. The pipeline

One passage is about 5–10 consecutive verses that belong together; a sentence never crosses a passage
boundary. In the table, a model step marked ✱ is a model call; everything else is code.

| # | Step | Code | Model | Input | Output |
|---|---|---|---|---|---|
| 0 | **Prepare** (once for the book; built) | BORI text and token split. Every grammar-engine analysis with its derivation and sūtras. Per lemma, the Sanskrit evidence: Dhātupāṭha and Dhātuvṛttis, affix meanings, kośas, Nirukta/Nighaṇṭu, SKD/VCP, Gītā concordance, Mahābhārata counts. Per verse, the commentaries aligned. The English dictionary index. | — | sources | `internal/gita_pipeline/packets/` |
| 1 | **Narrow** | Removes analyses that agreement, sandhi and the verse rule out. Attaches eva, ca, api and hi to the word they follow, by position. Fixes the compound analyses the grammar decides. Keeps only the real ambiguities. | — | packets | per verse: the settled analyses and the open questions |
| 2 | **Read** ✱ | Validates the answer: one analysis per word, relations agree, every new lemma has its senses. | One call per passage. It decides each open question from the grammar, then reads the commentaries as witnesses and records real forks. For each word **not yet in the library**: the senses active here (all of them), with sources; whether English could carry them all; and English words it knows for them. | narrowed analyses; the compact evidence for new lemmas only; the commentaries, last | construal per verse, forks, senses per new word |
| 3 | **Find English** | For each new sense: searches the dictionaries by the model's sense description and the root's image; verifies the model's own words (attested in that sense, modern first sense, register); builds formations for compounds and negations from attested parts. About 12 options, each with its definition. | — | senses from step 2 | options per new word |
| 4 | **Write** ✱ | — | One call per passage. Writes the lines as one passage, continuing from the previous passage's English. Each word has its place. It follows the library rows (stated deviations allowed). For each new word it chooses English, a phrase, a formation or the kept Sanskrit, with the senses carried and the reason. Uses ENGLISH_CRAFT's line pass. | construal; per word its library row, or its senses and options; the previous lines; the distilled standard and craft (a fixed, cached prefix) | lines with word places; decisions for new words |
| 5 | **Check** | Every word placed. Library rows followed or deviation reasoned. English attested, or a formation from attested parts. Mood, voice, negation and interrogatives present. Measured line facts (length, clause ends, "of"-chains, sibilants, repetitions) are reported as information, never as a veto. | — | step 4 | errors (hard) and facts (soft) |
| 6 | **Review and revise** ✱✱ | Re-checks every revised line. | A fresh reviewer reads the passage against the Sanskrit and aloud. It reports what is lost or collapsed, a wrong construal or sense, and English that does not read well or break continuity, each as a concrete edit. The writer applies the edits in one call. Only changed lines are reviewed again. At most two cycles; anything left goes to the owner sheet. | step 4 plus the facts | final lines |
| 7 | **Library and chapter** | New decisions become library rows (provisional, with locus and reason). Where two passages decided the same new lemma differently, one call per lemma decides with every place in view, and code rewrites only those word places. ✱ Once per chapter, a reading of the chapter's English as a whole for continuity and voice, returning edits. | as stated | all passages | the library updated; the chapter's lines |
| 8 | **Published translations** ✱ | Loads the six private published translations of each verse. | One call per passage. It reports what we lost that they carry, construals we missed, and a better word that passes our own standard. It defends what is ours. | final lines plus the translations | edits back into step 6 for the lines concerned; the owner's differences report (private) |
| 9 | **Owner sheet and publish** | The owner sheet lists new kept Sanskrit, formations, deviations and challenged rows. Builds the article, cards and audio. | — | all | the chapter page |

**Parallelism.** Within a chapter, passages are drafted in parallel (steps 1–6), so a chapter takes
the time of its slowest passage. Step 7 then makes the library consistent and the chapter continuous,
and step 8 runs per passage in parallel. Chapters go in order at first, so each one starts from the
library the earlier ones built (P5). Once the library covers most lemmas, the remaining chapters can
run in parallel. Step 7's per-lemma reconciliation keeps them consistent; what that costs in evidence
and calls is measured before we rely on it.

**Where the commentaries enter.**
- In step 2, after the grammar, to choose among admissible senses and construals and to record forks.
- On the word cards.

They never put a commentator's application into the line.

**Where the published translations enter.** Only in step 8, after our line exists. They are a check: a
loss, a missed construal, a better word. They are never the source of a line (owner M8; standard §9).
They stay private and are never republished.

**How the line reads well.** The model writes the passage whole, as prose, with the previous passage in
view and Sri Aurobindo's criteria in its prompt.
- The reviewer reads it aloud and returns rewrites.
- The chapter reading in step 7 checks the whole movement.
- Code measures facts, but it never chooses words and never vetoes a supported fix.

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
That is why the pipeline gets cheaper and more consistent as the book grows (P5).

### 4.2 Translate, form or keep: the richness test

For each (lemma, sense) not yet decided:
1. List the senses active here. These include the derivational meaning (yoga), the conventional meaning
   (rūḍhi), the kośa senses the context activates, and the root's image where it is live.
2. If an English word or a short, very good phrase carries all of them without adding anything,
   translate.
3. Otherwise, if a formation of real English words carries all of them and passes ENGLISH_CRAFT step 3d,
   use the formation.
4. Otherwise, keep the Sanskrit. The card gives every sense.

Names and epithets follow the same test.
- A name whose derivation is all it says can be carried by English: *pārtha*, "son of Pṛthā".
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
| Sanskrit evidence | `sanskrit_card.py`, `evidence.py`, `affix_meanings.json`, `mbh_usage.py` | Step 2, in a compact form for new lemmas |
| English dictionaries and search | `english_bench.py`, `english.py`, `english_roots.py`, `english_select.py` | Step 3: search by the model's sense description, and verification of its own words |
| Formations | `formations.py` | Step 3 |
| Line facts | `line_score.py` | Step 5, as information |
| Model runner | `runner.py` (Codex; Claude) | All model steps |
| Published-translation check | `blindcheck.py` | Step 8, reworked |
| Publication | `publish.py` → `scripts/build_gita_chapter_reader.py` | Step 9 |
| Orchestration | `drive.py construe`, `pipeline.py` | Replaced by steps 1–7 |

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

### 8.2 Open (owner)

| Decision | Note |
|---|---|
| krodha: keep (like kāma) or translate | Standard §8.4 has "anger"; owner 2026-11-10 named kāma and krodha among words that should not be collapsed |
| The yogarūḍha names in chapter 15: āditya, śaśāṅka, pāvaka, vaiśvānara, soma | Kept, or a formation each (§4.2) |
| Review of the 54 seed rows (puruṣa, ātman, īśvara …) | They bind provisionally |
| Recitation source (A, B, C, or a commissioned reciter) | Chapter 12 uses B, provisional |
| Builder rules for pipeline output: five consulted secondaries per verse, and whether the pipeline's review stands as the independent-review record | Block publication |
| Claude runner: paid extra usage, or Codex only | The account refused the first Claude call |
| Admit the Mahābhārata (no redistribution licence) to the library, or keep it local | It is git-ignored |

## 9. Roadmap

| # | Step | Done when |
|---|---|---|
| 1 | The owner agrees to this plan | — |
| 2 | Steps 1–2 (narrow, read), measured on chapter 15 against the third design's parse | Tokens per verse are at most a tenth of today's; the 15.9 eva and the chapter-15 particle cases are right; no morphology regressions |
| 3 | The library format, loaded from term_policy, the seeds and the published readers | Every chapter-15 lemma with a precedent gets its row |
| 4 | Steps 3–6 on chapter 15 | The owner reads the 20 lines; P2–P4 are measured |
| 5 | Steps 7–8 | Chapter 15 is consistent and continuous; the differences report exists |
| 6 | An unseen chapter (13 or 14) | Same checks, with no prompt or rule tuned to chapter 15 |
| 7 | The book, chapters in parallel | 700 verses; the owner's reading, chapter by chapter |
| 8 | Audio for all chapters | Every verse timed; manifests `verified` |

## 10. Map

| Document | Role |
|---|---|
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
