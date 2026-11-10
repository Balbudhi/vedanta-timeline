# The Gītā translation pipeline: engineering specification

*Rewritten 2026-11-10 after the source studies. It replaces the earlier draft of the same day. The rules the
pipeline enforces are in [GITA_RULEBOOK.md](GITA_RULEBOOK.md). The goals are in the
[plan](GITA_FULL_TRANSLATION_PLAN.md) §2. Everything below that is marked "measured" was measured on 2026-11-10;
"prototype" means working code in the scratchpad that must still be moved into a repository and tested.*

## 0. What the studies established

On 2026-11-10 we ran an experiment and nine studies. The reports are private (scratchpad
`/private/tmp/claude-501/-Users-eeshan-Dev-prakriya/d17505e7-cee7-49c2-815a-5183c68df89d/scratchpad/`;
`study/<area>/REPORT.md` and `survey/<area>/REPORT.md` + `catalogue.json`).

- **The model translates well when the material is clean and comes in order. Noise makes it worse.** On
  7.1–7.12, the same model was given the text and a one-page method (A), or the sources pasted in (I), or a
  desk with tools (T), or two passes (S). Two blind judges both ranked A first (5 of 12 first places each,
  mean rank 1.92). The sources as delivered made the English stiffer and kept more needless Sanskrit. A used
  58k tokens for 12 verses; T used 2.39M; the third design used about 1.15M per verse.
- **Every source layer was delivered broken** (§2 gives the counts):
  - the grammar's first split was wrong in 6 of 12 verses;
  - 54% of the meaning pages were for non-words;
  - roots were chosen alphabetically;
  - Madhva sat on the wrong verse in 7 of 12;
  - the Mahābhārata was searched by whole words only;
  - 63% of the keyword reverse dictionary's output was junk.
- **The library holds much more than we used, often already structured:**
  - headword-keyed kośa data (11,572 + 7,689 + 23,440 entries);
  - Dhātuvṛtti entries keyed to Dhātupāṭha numbers (about 1,700 per work);
  - a sūtra index joining the Kāśikā, Siddhāntakaumudī and Laghusiddhāntakaumudī (3,983 sūtras);
  - two complete commentaries never used (Viśvanātha, Baladeva);
  - 1,271 quotations of the Gītā in 40 works;
  - the Upaniṣads the Gītā echoes word for word.

## 1. Architecture

```
source library (code, once)  ->  records per word and verse (code)  ->  staged session per passage (model)
      clean, one script,            the standard formats of §3               rulebook W1: six stages,
      indexed by key                                                         each committed before the next
                                                                                     |
library of decisions  <-  checks (code) + fresh review (model) + revision  <---------+
                                                                                     |
                               published translations, last and private (model)  <--+
```

Code does all exact work: splitting, analysis, lookup, cleaning, alignment, indexing, counting, checking.
The model does the judgement and the writing. The model never searches a raw source. It receives the record
for each stage, and it can ask for more by key (a word, a root, a verse) through the same index.

## 2. The source library: what each layer needs (measured defect → fix → output)

Each layer becomes one module behind one query function. Each module has tests on the 7.1–7.12 gold data
that the studies built.

### 2.1 Grammar (`study/grammar`, `survey/grammar`)

**Measured defects.**
- **First split.** The correct split is among the engine's candidates for all 168 words of 7.1–7.12. But
  the first split is wrong in 6 of 12 verses (16 of 168 words), and about 43% of all 700 verses have at
  least one implausible word in it.
- **Vocatives always split.** A vocative is always broken into pieces (`grammar.py:1554`): kaunteya 24 of 25
  times, bhārata 22 of 22.
- **Junk filter never runs.** The kvip/vic junk filter never fires: `names.affix_name` receives a dict.
- **Missing readings.** The correct analysis is missing for yatati, yatatām, mattaḥ (only "intoxicated") and
  śaśisūryayoḥ.
- **Noise.** Of 3,702 analyses for 162 words, at least 59% are noise. The first analysis shown is right for
  only 64 of 147 words.
- **Lost explanations.** `compact_derivation` strips the sūtra text and the Kāśikā. The LSK lookup fails on
  Devanāgarī digits. The SK explanation is dropped.

**Fix.**
1. Rank splits correctly: fix the vocative penalty; rank the gita/gita word list and the forms the
   commentators write above Vidyut's own segmenter.
2. Repair the analyses: fix `affix_name`; collapse readings that differ only by gaṇa; drop gender for
   asmad/yuṣmad; drop kvip/vic readings and vocatives except at a vocative position.
3. Add readings by rule: the ārṣa parasmaipada, asmad + tasil, and karmakartṛ beside karmaṇi.
4. Filter by agreement within the verse, and match against the commentators' glosses.
5. The result is **one checked analysis per word, plus grammatical forks that change the meaning**, each
   with its warrant.
6. The decode joins the sūtra index: Kāśikā, SK, LSK and Mahābhāṣya per sūtra, plus the affix and case
   meaning sūtras (`meaning_index` checked against `affix_meanings.json`).

**Output.** The grammar record (worked example: yuñjan, in `study/grammar/REPORT.md` §5).

**Status (2026-11-10).** Built: `scripts/gita/sources/grammar.py`, with the sūtra index in `grammar_sutras.py`. Being fixed, from the audit: forks that differ only by case or gender; ungrammatical options; wrong "checked" splits (mahābāho); compound members.

### 2.2 Lexical texts (`study/lexical`, `survey/meaning`)

**Measured defects.**
- 100 of 185 meaning pages for 7.1–7.12 (54%) are for non-words. Āśraya, śaśin and vijñāna have no page.
- The root is chosen alphabetically (√as over √bhū for 18 words).
- The kit searches verse text, not headwords: 307 Amara hits for eka, against 5 headword entries.
- The tokenizer drops the initial a after an avagraha about 4,500 times, so anala loses its entry.
- Relevance of what is shown: 64% of kośa items, 37% of root-commentary items, 23% of Nirukta/Nighaṇṭu
  items.
- MW, Apte and PW take more space on the pages than SKD and VCP.

**Fix.**
- Build the word list from the accepted split only, plus every compound member and the bases of derived
  words.
- Look kośas up by headword in `amara.json`, `halayudha.json` and `yaadavakosha.json` (word, gender,
  concept, synonyms), plus the nānārtha sections.
- Key the Dhātuvṛttis by Dhātupāṭha number from the raw XML, and use the root that matches the attested
  derivation, with homonyms shown and the vṛttis' own reasons for choosing.
- Add:
  - the Ākhyātacandrikā JSON (by Dhātupāṭha id);
  - the Upasargārthacandrikā (prefix + root meanings);
  - SKD/VCP numbered senses;
  - the Nirukta and Nighaṇṭu;
  - Kṣīrasvāmin and Sarvānanda;
  - Liṅgānuśāsana gender;
  - the Kāśikā indexed by example word.
- Cut the Uṇādi file at line 770.
- Drop MW, AP90, PW and `artha_english` from every path the model sees.

**Output.** The lexical record (worked example: puṇya, in `study/lexical/REPORT.md` §4).

**Status (2026-11-10).** Built: `scripts/gita/sources/lexical.py`. Being fixed, from the audit: the tattva headword; long Vācaspatya entries; the Śabdakalpadruma head field; compound member splits; full entry text and naming passages.

### 2.3 Usage (`study/usage`, `survey/corpora`)

**Measured defects.**
- `mbh_usage.py` counts whole words only: āśraya 11 of 176 verses, vijñāna 33 of 119, puṇya 449 of 888.
- No 7.1–7.12 word had a paradigm.
- `concordance.json` undercounts: vijñāna 1 of 5 Gītā places, āśraya 0 of 5.
- Collocates are polluted by refrains.
- The lemmatised DCS corpus is not on disk.

**Fix.** Use the prototype index (`survey/corpora/code/`), which handles inflected forms, compound members,
fused sandhi, negation and derived words. It builds in 3.1 s and answers a query in 0.01–0.2 s; 139 of 140
sampled hits were correct. Build a **usage sheet** per lemma and per compound member:
- counts by form, position and parvan;
- compound partners;
- collocates ranked by G² with refrains collapsed;
- 5 contrasting contexts and a closest parallel;
- the Gītā places;
- flags.

Add the Gītā's parallels:
- 143 of its 1,400 half-verses recur in the Mahābhārata;
- the Kaṭha and Śvetāśvatara Upaniṣads repeat Gītā verses (Kaṭha 2.18–19 = Gītā 2.19–20; Śvetāśvatara
  3.16–17 = Gītā 13.13–14).

For a word with 150 epic verses or fewer, the model labels the sense of every context once, and the labels
are cached.

**Output.** The usage sheet (worked example: vibhāvasu, in `study/usage/REPORT.md`).

**Status (2026-11-10).** Built: `scripts/gita/sources/usage.py` and sheets for every lemma. Being fixed, from the audit: participle and short-stem matching; compound members; a compact session sheet.

### 2.4 Commentaries (`study/commentaries`, `survey/doctrine`)

**Measured defects.**
- The 16 "commentators" in each packet are 13 works. Śaṅkara, Rāmānuja and Madhva each appear twice, in
  two scripts, with real variants: at 7.11 one copy reverses a negative.
- Madhva sits on the right verse in only 5 of 12 (127 closing tags are not parsed).
- 405 Śaṅkara records carry the next verse's introduction.
- 835 group comments are repeated on every verse of their range.
- Word-gloss recall is 67% (kaś cid 0 of 10), and 55% of gloss records are duplicates.
- Viśvanātha and Baladeva are complete and unused.
- 778 passages are placeholders.

**Fix.**
- One IAST copy per work, with the other copy's differences kept as variants.
- Verse alignment repaired: Madhva's tag pattern; a `covers` field for grouped comments; `avatarana` for
  introductions; Deśika's 7.1/7.2 split.
- Viśvanātha, Baladeva and Yāmuna added.
- Glosses attached by headword markers and by lemma (Vidyut over the commentaries), including compound
  members and vigrahas.
- Per verse, a **reading list**: every distinct reading, layered lexical or doctrinal, with who advocates it
  and who argues against it. A model extracts it once per verse; code removes duplicates; the list is cached.
- The term index (50 Gītā terms to their defining passages in the darśanas) feeds system terms.

**Output.** The commentary-witness-v2 record (worked example: savijñānam, in
`study/commentaries/REPORT.md` §6).

**Status (2026-11-10).** Built: `scripts/gita/sources/commentary.py`. Being fixed, from the audit: glosses cut at the commentator's markers; alignment of glosses by word, not position. The reading lists (B6) are not built.

### 2.5 English (`study/english`)

**Measured defects.**
- Junk on 15 hard words: keyword reverse lookup 63%, semantic search 42%, `english_select` 23%, plus 11
  wrong-sense definitions.
- `define` hides the deciding sense: "stay" as a prop (Milton) is not shown.
- The recall floor is broken (stay, mainstay and prop were dropped).
- Formations lack possessive and N-rich patterns; "rid by" inverts the sense.
- `line_score`'s total mostly measures length.
- `select()` returns `[]` silently on a malformed argument.

**Fix.**
- `define` shows the matching sense and the modern first sense, with a mishearing flag.
- Duplicate dictionaries are removed (GCIDE against Webster, WordNet 3.1 against OEWN), Moby is hidden, and
  Roget is reduced to its categories.
- The recall floor is repaired.
- Formation patterns are added.
- Root echoes are computed per verse.
- `line_score` passes on its flags but no total.

**Output.** The English options record (worked example: madāśrayaḥ, in `study/english/REPORT.md` §5).

**Status (2026-11-10).** Built: `scripts/gita/sources/english.py`. Being fixed, from the audit: junk in real session requests; formations and root-echo pairs actually delivered.

## 3. Records (one standard format, IAST, every quotation with its source path)

| Record | Built for | Sent at stage | Fields |
|---|---|---|---|
| grammar | each word of the verse | 1 | form, agreement, decode (root with Dhātupāṭha number; affixes with introducing and meaning sūtras, Kāśikā, SK), forks with warrant |
| morphemes | each root and affix | 2 | Dhātupāṭha entry; Dhātuvṛtti lines for that root; homonyms with the reason they are set aside; affix and case meaning sūtras |
| lexical | each new lemma and compound member | 3 | derivations given by the tradition; senses by source (synonym sets, nānārtha, SKD/VCP numbered); reverse senses; what was excluded |
| usage | words flagged by code or by the model | 4 | the usage sheet |
| English options | each new sense | 5 | candidates with the matching definition, what a reader hears first, register; constructions; rejected words; root echoes |
| reading list | each verse | 6 | readings by unit and kind, lexical or doctrinal, with advocates and opponents |

A word already in the library arrives at stage 1 as its row, and its other records are skipped unless the
model reports a different sense here.

### 3.1 The word's study and its glossary entry (rulebook U10, §6)

**The study.** One study per lemma, plus one per proper name or epithet. It is the understanding that travels
with the word through the book. Code assembles every sourced part. A model writes only the synthesis, and
every statement in it cites a part.

```
study {lemma, kind: word|name|epithet|system-term,
  form:        {root, dp, artha, affixes:[{affix, sutra, meaning}]}                    # grammar + lexical
  names_by:    [{property, derivation, source}]       # the nirvacana: what property the word names it by
  senses:      [{sense, source}]                       # kośa synonym sets, nānārtha, SKD/VCP numbered
  usage:       {gita_places, epic_summary, contrasts:[locus], parallels:[locus]}         # usage sheet
  levels:      [{level: plain|inner|cosmic|doctrinal, reading, who, locus}]   # commentators and darśanas, attributed
  what_it_is:  "<plain words: the word understood, citing the parts above>"             # model, sourced
  rendering:   {line_english, kind, why}                                                # library row
  open:        [questions for the owner]}
```

Example: for *pāṇḍu*, `names_by` holds whiteness (Amarakośa 1.5.342–343; SKD: white mixed with yellow), and
`levels` holds Abhinavagupta's *pāṇḍuḥ śuddhaḥ* (on 1.1).

**Build order.** First the names and epithets of the Gītā; then its system terms; then the lemmas of
chapters 7 and 1; then the rest, chapter by chapter, as the translation reaches them.

**The glossary entry.** It is generated from the study under `editorial_contract: "v2"` of
[EDITORIAL_DATA_STANDARD](EDITORIAL_DATA_STANDARD.md) §8:
- a plain-language opening;
- the derivation (`derivations`);
- `exposition_sections`, whose claims each carry their citation and evidence level;
- `legacy_coverage`, which records which old fields are kept, revised or dropped.

The 88 existing entries that concern Gītā lemmas are rewritten this way; examples are *karma*, *yoga*,
*ātman*, *jñāna*, *buddhi* and *brahman*. The Gītā terms with no entry get new ones (pārtha, arjuna, yajña,
avyaya, deva, loka, phala, veda …), with the full list taken from the corrected lemma set once B1 has
landed. A rewritten entry replaces the old one only after review, and the reader shows only reviewed claims.

## 4. The staged session

- `session.py` runs one passage through the six stages of rulebook W1. Each stage is a fresh `codex exec`
  call that carries:
  - the rulebook's position, without the commentators' readings;
  - the stage's rules, verbatim;
  - a digest of the earlier commitments;
  - the stage's records.

  A first design that continued one conversation with `codex exec resume` re-sent every earlier stage's
  material on each turn: about 4.1M input tokens for 7.1–7.3, measured 2026-11-10. It was replaced. Each
  commitment (JSON) is saved before the next stage is built; tokens and time are recorded per stage.
- The stage-5 and stage-6 lines are compared by code; any change that is not a recorded addition is
  flagged (rulebook W2).
- Then come the code checks (W3), the fresh review and one revision (W4), the library update (W5), and,
  after the chapter, the published-translation check (W6).
- Passages of a chapter run in parallel. Chapters run in order, so the library grows.

## 5. Build order

| # | Build | Test that decides it | Depends on |
|---|---|---|---|
| B1 | Grammar fixes and the checked analysis (§2.1) | On the 7.1–7.12 gold (`study/grammar/tokens_7_1-12.tsv`), the correct split and analysis are chosen for every word or flagged as a fork; no regression on the accepted ch12/ch15 parses; the 700-verse implausible-split count drops | — |
| B2 | Commentary normalisation and the verse index (§2.4) | Madhva aligned on 12 of 12; no duplicate work; Viśvanātha and Baladeva present; the hand-check set reaches gloss recall ≥ 90% with precision held | — |
| B3 | Lexical records (§2.2) | On the 221 labelled items, relevance ≥ 90%; anala's Amara entry restored; āśraya, śaśin and vijñāna get records | B1 (lemmas) |
| B4 | Usage index and sheets (§2.3) | Counts match the prototype; the vibhāvasu sheet matches the worked example | B1 |
| B5 | English options (§2.5) | Junk ≤ 10% on the 15 labelled words; stay and mainstay found for āśraya; formations for śaśin and vibhāvasu | — |
| B6 | Reading lists (model, cached) | 7.1–7.12 lists contain every dispute the commentary study quoted | B2 |
| B7 | `session.py` with the rulebook's stage prompts and the stage-6 comparison | It runs 7.1–7.2 end to end and keeps every commitment | — |
| B8 | Experiment: staged session against text-only (A) on 7.1–7.12, then on 7.13–7.30 | Two blind judges; commentary influence measured by the stage-6 comparison; the owner reads the lines | B1–B7 |

B1, B2, B5 and B7 touch disjoint files and run in parallel; B3, B4 and B6 follow. The prototypes move out of
the scratchpad:
- the source indexes go into prakriya (`scripts/lookup/` and `sources/index/`);
- the pipeline code goes into vedanta-timeline `scripts/gita/translate/`.

The third design's orchestration (`pipeline.py` translate, consistency, `drive.py`) is retired once B8 passes.

## 6. Decisions for the owner

1. **Approve the rulebook.** Its position (§0) and R2 follow the owner's statement of 2026-11-10: translate, form, or bring the Sanskrit into English, and never collapse.
2. **Fetching the DCS lemmatised Mahābhārata and Rāmāyaṇa**, and acquiring the GRETIL Rāmāyaṇa and
   Harivaṃśa.
3. **A copy of Armstrong's translation**, for the private store.
4. **vijñāna**: kept (proposed), or a formation.
