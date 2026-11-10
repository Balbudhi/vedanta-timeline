# The Gītā translation pipeline: engineering specification

*2026-11-10. This is the pipeline the [plan](GITA_FULL_TRANSLATION_PLAN.md) §3 commits to. Each step
says what exists today and what is still to be built. The examples are real data from Bhagavad-Gītā
7.1–7.2, a chapter not yet on the site. The full walkthrough of those two verses, including the private
comparison with published translations, is in `internal/gita_pipeline/walkthrough/7.1-7.2.md`. That
file is local and git-ignored, because it quotes the published translations at word level.*

The rules the pipeline applies are in the [standard](SANSKRIT_TRANSLATION_STANDARD.md) and in
[ENGLISH_CRAFT](gita_briefs/ENGLISH_CRAFT.md). This document says who does what, with which data, in
which order, and why it is done there.

## 1. The division of labour

| Done by code (exact, repeatable, cheap) | Done by the model (judgement and writing) |
|---|---|
| Splitting and recomposing sandhi; the grammar engine's analyses and derivations | Choosing among the analyses the grammar leaves open |
| Removing analyses the grammar rules out (agreement, person, lexical gender, particle position) | Construal: who does what, and real alternative readings |
| Looking up the Sanskrit evidence and filtering it to the right root and headword | What a word means here: every sense active in context, with its source |
| Looking up the library; serving a known word its decided rendering | Deciding a new word: English, phrase, formation, or kept Sanskrit, and why |
| Searching the English dictionaries by the model's description of a sense; checking that its own words exist in that sense | Writing the passage as English prose |
| Hard checks on every line; measured line facts | Reviewing against the Sanskrit and aloud; editing |
| Applying edits, re-checking, keeping the record, publishing | Reading the chapter as a whole; comparing with published translations |

A judgement goes to the model only when code cannot make it exactly. Code never chooses an English
word and never vetoes a fix the evidence supports. Section 7 records the three earlier designs and why
this division was chosen over them.

## 2. Data model

All records are JSON, stored locally under `internal/gita_pipeline/run/<run>/` (git-ignored). Types
use TypeScript-style notation; `?` marks an optional field.

```ts
type Locus = string                       // "7.1"
type AnalysisId = string                  // "g-5361473d71f262da" (analyses.sqlite)

// Step 0 (exists: internal/gita_pipeline/packets/verses/<locus>.json)
interface Analysis { id: AnalysisId; kind: "subanta"|"tinanta"|"krdanta"|"samasa"|"avyaya";
  stem?: string; root?: string /* "√yuj rudhādi 7 ubhayapada" */; gram?: string /* "prathamā ekavacana puṃliṅga" */;
  krt?: {name: string}; taddhita?: {name: string}; members?: string[];
  word_class: "content"|"pronoun"|"particle"|...; derives: boolean; agrees_with_gloss: boolean }
interface Split { id: string; tokens: string[]; recomposes: boolean;
  hemistichs: {boundaries: {left: string; right: string; engine_rule: string; sutras: string[]}[]}[] }
interface Gloss { who: string; locus: string; text: string; match: "exact"|"sandhi" }  // commentator, per token

// Step 1: narrow
interface Pada { token_i: number; pada_i: number; form: string;
  candidates: AnalysisId[];               // the analyses that survive the rules
  settled: boolean;                       // exactly one candidate left
  dropped: {id: AnalysisId; rule: RuleId; why: string}[] }   // every drop has a rule and a reason
interface Question { id: string; kind: "split"|"analysis"|"attachment"|"compound"|"root";
  padas: number[]; options: {label: string; ids?: AnalysisId[]}[] }
interface Narrowed { locus: Locus; split_id: string; padas: Pada[]; questions: Question[];
  subject?: {person: 1|2|3; number: "sg"|"du"|"pl"; source: string} }

// Step 2: read (model)
interface Construal { locus: Locus;
  padas: {pada_i: number; analysis_id: AnalysisId; head: number|null; role: string;
          compound?: {type: string; vigraha: string}}[];
  forks: {kind: "analysis"|"relation"|"attachment"|"sense"; padas: number[];
          readings: {construal: string; who: string[]}[]; basis: string}[] }
interface Sense { lemma: string; sense_id: string;
  description: string;                    // plain English, what the word means here (2–8 words)
  active: {what: string; source: string /* "Amarakośa 1.5.328" | "DP 07.0014 viśeṣaṇe" | "model" */}[];
  convention?: string; derivation?: string; image?: string;   // rūḍhi, yoga, the root's live image
  english_known: string[] }               // words the model knows for it

// The library
interface Row { lemma: string; sense_id: string; sense: string;
  policy: "translate"|"form"|"keep"; rendering: string;
  forms?: {[category: string]: string};   // noun, plural, finite, participle, agent, adverb
  carries: string[]; loses: {what: string; why: string}[];
  rejected: {english: string; why: string}[];
  loci: Locus[]; status: "owner"|"seed"|"provisional"; reason: string }

// Step 3: find English
interface Option { english: string; kind: "word"|"phrase"|"formation";
  definition: string; source: string; locus: string;   // the dictionary entry that carries the sense
  modern_first_sense?: string; register?: string; found_by: "meaning"|"model"|"thesaurus"|"formation" }

// Step 4: write (model)
interface Line { locus: Locus; text: string;
  slotted: string;                        // "{0:I} {5:will speak} {1:to you} …", every pada placed
  new_rows: Row[];                        // decisions for words not in the library
  deviations: {pada_i: number; row: string; why: string}[];
  second?: {text: string; slotted: string; fork: number} }   // only for a real construal fork

// Steps 5–8
interface Finding { severity: "S1"|"S2"|"S3";
  kind: "lost"|"collapsed"|"construal"|"sense"|"english"|"continuity"|"library";
  locus: Locus; padas: number[]; says: string;
  edit?: {old: string; new: string} }     // applied to `slotted` by code
```

## 3. The steps

Every step below gives its purpose, who does it, input and output, the procedure, the invariants
(what must be true afterwards), what happens on failure, why the work belongs in this step, and its
status today.

### Step 0. Prepare (code; exists)

- **Purpose:** turn the text and the source library into records the later steps read, once for the
  whole book.
- **Code:** `scripts/gita/build_all_packets.py` (Vidyut 0.4.0 through prakriya `scripts/gita_kit/`),
  `build_commentary_packets.py`.
- **Output:**
  - per verse, `packets/verses/<locus>.json`: the BORI IAST, the Devanāgarī, the tokens, the
    candidate splits with the sandhi rule and sūtras at each boundary, every analysis of every form,
    and each token's commentator glosses;
  - `packets/analyses.sqlite`: the derivations;
  - the concordance;
  - per verse, `packets/commentary/<locus>.json`.
- **Coverage, measured:** 99.48% of the Gītā's 9,121 padas analysed, 99.16% derived back.
- **Defects seen on 7.1–7.2.** The packet's `primary_split` is wrong in four places. In each case
  the right padas are among the split candidates:

  | Verse | Token | Primary split gives | Should be |
  |---|---|---|---|
  | 7.1 | 5 *madāśrayaḥ* | *mada* + *aśrayaḥ* | *mat* + *āśrayaḥ* (the samāsa analysis g-5361… exists) |
  | 7.2 | 8 *jñātvā* | *jñātvāḥ*, lemma *jñātva* | the ktvā analysis g-f1c4… of form *jñātvā* |
  | 7.2 | 9 *neha* | a form of √nah | *na* + *iha*; both forms are in the packet |
  | 7.2 | 1 *te* | primary lemma *tā* | *yuṣmad* dative/genitive (or *tad* plural) |

- **Remedy:** step 1 chooses the split by rule; nothing downstream uses `primary_split` as truth.
  How often the primary split is wrong across the book is still to be counted.

### Step 1. Narrow (code; to build)

- **Purpose:** the model receives only the questions the grammar leaves open. In the third design the
  model read every candidate: 287 analyses for the 13 tokens of 15.9 (553,000 tokens for one verse).
- **Signature:** `narrow(packet: dict, glosses: dict) -> Narrowed`.
- **Procedure.** The rules below run in order, and each drop records its rule and reason.

  | Rule | What it does | 7.1–7.2 |
  |---|---|---|
  | N1 split | Take the candidate split whose padas all have an analysis and which recomposes to the BORI text by the engine's sandhi rules. Of several, prefer the one whose padas are Gītā words in the concordance. A remaining tie becomes a `split` question. | 7.1 token 5 → *mat* + *āśrayaḥ*. 7.2 → *jñātvā*, *na*, *iha*. |
  | N2 person | A finite verb fixes the subject's person and number. A 2nd-person imperative with no nominative pronoun gives the subject *tvam*. | 7.1 *śṛṇu* (loṭ 2 sg) and *jñāsyasi* (lṛṭ 2 sg) → subject 2 sg. 7.2 *vakṣyāmi* (lṛṭ 1 sg) agrees with *aham*. |
  | N3 agreement | A nominative modifier of the subject agrees with it in number, and in gender when the addressee's gender is known from the packet's `speaker_line` (Arjuna). | Removes the plural, feminine and neuter readings of *āsaktamanāḥ*, *madāśrayaḥ* and *yuñjan*. |
  | N4 vocative | If a form's nominative reading agrees with the clause subject, its sambodhana reading is dropped, unless the stem is a name or epithet. | *yuñjan*: the sambodhana readings go; *pārtha* stays a vocative. |
  | N5 lexical gender | A noun reading whose gender contradicts the stem's gender is dropped. The gender comes from the Liṅgānuśāsana or kośa, or else from the stem's other Gītā occurrences. (Which source is reliable is still to be verified.) | *yogam*: *yoga* is masculine, so the neuter readings go. |
  | N6 duplicates | Readings that differ only in the root's gaṇa or derivation path and give the same stem, case and meaning collapse into one. If the gaṇas' Dhātupāṭha meanings differ, it becomes a `root` question for step 2 (a sense question, not a parse question). | *yogam*: √yuj curādi + ṇic, divādi, divādi + ṇic collapse. √yuj divādi *samādhau* against rudhādi *yoge* goes to step 2. *avaśiṣyate*: the √śiṣ gaṇas and √śās go to step 2 with their meanings. |
  | N7 pronoun gender | *asmad* and *yuṣmad* have no gender, so their gender variants collapse. | *te*: dative/genitive m./f. → one *yuṣmad* reading, plus *tad* plural → an `analysis` question. |
  | N8 particles | *eva*, *ca*, *api*, *hi*, *tu* and *vā* attach to the word before them (*ca* coordinates that word with its partner). A different attachment can only be a fork in step 2, with its grounds. | — (15.9 *eva* would have stayed on *ghrāṇam*.) |

  An adverb against a case form is not ruled by code. Example: *asaṃśayam*, an avyaya ("without
  doubt"), against an accusative agreeing with *mām* ("me, undoubted"). It becomes an `analysis`
  question.
- **Invariants:**
  - every pada has at least one candidate;
  - every dropped analysis has a rule and a reason;
  - no rule uses a commentary.

  Commentaries come last (owner's order), so the agreement with glosses (`agrees_with_gloss`) is shown
  to the model and never used to drop anything.
- **Failure:** a pada left with no candidate means a rule is wrong. The verse is sent to step 2
  un-narrowed for that pada and the case is logged.
- **Why here:** these are grammatical facts, and code applies them exactly and for free. Leaving them
  to the model cost tokens and let a commentator's paraphrase override grammar.
- **Alternative not taken:** a grammar engine that parses whole sentences. None is available for
  Sanskrit with the coverage we need, and the rules above handle the cases measured so far.

### Step 2. Read (model, one call per passage; to build)

- **Purpose:** to decide what code cannot: the open questions, the construal, real alternative
  readings, and, for every word not yet in the library, every sense active in this place.
- **Passage:** consecutive verses forming one sentence group, about 8 verses. 7.1–7.2 are the opening
  of one speech, and *tat* in 7.1 points forward to the knowledge of 7.2. Splitting them would hide
  that.
- **Input, built by code** (inline in the prompt, no files):
  1. The verses (IAST), the speaker, the previous passage's verses.
  2. Per pada: the settled analysis (grammar, stem, root with Dhātupāṭha meaning, derivation), or
     the open question with its options.
  3. Per word **not in the library**, compact evidence:
     - the Dhātupāṭha entries of *its* root only;
     - the kośa entries where the lemma is a member of the synonym set;
     - the Nirukta and Nighaṇṭu entries;
     - the SKD/VCP sense list;
     - the Gītā usage count and two other lines.

     The filter rules are in step 2a.
  4. Per word **in the library**: its row (sense and rendering), so the model can say if this place
     uses a different sense.
  5. Last, the commentators' glosses for each token (already aligned in the packet).
- **Output:** `Construal` per verse and `Sense[]` for new words, as JSON.
- **Prompt:**
  - the standard's meaning order (§6.4);
  - the richness test (plan §4.2);
  - the instruction to use its own knowledge of Sanskrit and to name where it departs from every
    text;
  - the output schema.
- **Code checks on the answer:**
  - one analysis per pada, from its candidates (or a manual one with a reason);
  - every head index exists;
  - every new content word has at least one sense with a source;
  - a fork names readings and who holds them.
- **Failure:** on a check error, one correction call with the errors listed. If errors remain, the
  passage stops and its record says why.
- **Why here:** construal and sense depend on each other and on the whole passage, so one call reads
  them together. Library words get no evidence because they are already decided, and that is where
  the saving comes from. The commentaries come after the grammar and the texts, as witnesses.
- **Alternatives not taken:**
  - A separate parse call followed by a separate meaning call. That was the third design: two calls
    reading overlapping evidence, and the meaning call never saw the construal argument.
  - One call per verse. It loses the passage, and *tat* → *jñānam* crosses verses.

#### 2a. Evidence filter (code; partly exists in `sanskrit_card.py`, the filters are to build)

| Filter | Rule | 7.1–7.2 example of what it removes |
|---|---|---|
| E1 root homonyms | Keep Dhātuvṛtti windows, Ākhyātacandrikā lines and SKD/VCP root entries only for the root the analysis names: the same Dhātupāṭha number, or the same gaṇa and meaning. | *avaśiṣyate* (√śiṣḷ rudhādi 07.0014 *viśeṣaṇe*). The card now shows the bhvādi homonym (Mādhavīya: *śiṣa hiṃsārthāḥ*; SKD *śiṣa vadhe*; Ākhyātacandrikā *hiṃsāyām*), meaning "to kill". Removed. |
| E2 headword | Keep a kośa verse only when the lemma is one of the words being defined, not a word used inside another word's definition. | *asaṃśaya*. The card shows Amarakośa 3.3 *dvāparau yugasaṃśayau*, which is *dvāpara*'s entry. Removed. Kept: Halāyudha's *addhā … asaṃśaye*. |
| E3 sense lists whole | A nānārtha verse or an SKD/VCP sense list is kept whole (never cut). | *vijñāna*. Amarakośa 1.5: *mokṣe dhīr jñānam anyatra vijñānaṃ śilpaśāstrayoḥ*. |
| E4 compounds | A compound with no entry of its own carries its members' evidence under it. | *savijñāna* has no kośa entry; *vijñāna* carries it. |
| E5 caps | At most 3 kośa entries per work, 4 SKD/VCP senses, 2 usage lines. | — |

### Step 3. Find English (code; exists as `english_select.py` and `formations.py`)

- **Purpose:** for each new sense, the English options a dictionary supports, each with the entry that
  carries the sense, so the writer chooses from real words and knows what each one says.
- **Signature:** `find(sense: Sense) -> Option[]`. It calls `english_select.select({"senses": [{"words":
  description, "pos", "heads"}], "remembered": english_known, "image"}, k=12)`, and for compounds and
  negations `formations.formations(...)`.
- **Procedure:**
  - semantic search over 872,157 definitions from seven dictionaries;
  - reverse dictionary and thesaurus;
  - the model's own words, each checked for an entry in this sense and its modern first sense;
  - formations from the members' English by productive patterns, with attestation and two models
    each.
- **Measured on 7.1–7.2 senses** (calls of 0.5–3.5 s):
  - "a refuge resorted to" → resort, shelter, refuge, sanctuary, asylum, retreat, recourse, bield,
    haven, harbor, protection, stay;
  - "discerning knowledge of particulars" → discernment, understanding, comprehension, ken,
    judgment, knowledge, cognition, grasp, wisdom;
  - "fastened by clinging" → fastened, attached, tied, fixed, adhering, clung, intent;
  - "is left over" → remain, stay, rest, last, abide, endure, persevere, continue, beleave, keep,
    remainder.
- **Invariants:**
  - every option has a dictionary entry carrying the sense, or is a formation with attested parts;
  - the options are information for the writer, never a cage.

  The writer may use a word not on the list. Step 5 then checks that it exists in that sense.
- **Defects:**
  - noise such as "beleave", "persevere", "clung" (wrong form);
  - the model's "rapt" was not returned;
  - called with a malformed argument (a bare sense instead of `{"senses": [...]}`), it returns an empty
    list silently. It must raise instead.
- **Why here:** the dictionary search is exact lookup. In the third design it ran from a one-phrase
  literal and capped the list at six, so the plain word was often missing (§7). Here it runs from
  every active sense and the model's own words, and does not bind.

### Step 4. Write (model, one call per passage; to build)

- **Purpose:** the English lines of the passage, as continuous prose, carrying everything.
- **Input:**
  - the construal;
  - per word: its library row, or its senses and options;
  - code facts:
    - repeated roots in the passage (7.2: *aśeṣataḥ* and *avaśiṣyate* both from √śiṣ);
    - the finite verbs with tense, mood, person and voice;
    - the vocatives;
  - the previous passage's English lines;
  - a fixed prefix (cached across calls): the standard's line rules (§7) and the preserve test (§8),
    and ENGLISH_CRAFT §1–2 with the line pass.
- **Output:** `Line[]` with `new_rows` for every new word and `deviations` for any library word used
  otherwise.
- **The decision for each new word** (ENGLISH_CRAFT step 3, with the richness test, plan §4.2):
  - an English word or a short, very good phrase that carries every active sense; else
  - a formation that does (step 3d tests); else
  - the Sanskrit kept, with the reason and the beaten candidate.
- **Why one call for words and line together:** a word is chosen for its place in the line. In the
  second design, deciding words apart from lines produced odd words and translationese. Library words
  arrive decided, which keeps the book consistent without a later re-translation.

### Step 5. Check (code; parts exist in `pipeline.py`, to be reduced to this list)

**Hard errors** (the line goes back to the writer):

| Check | Exact rule |
|---|---|
| H1 coverage | `slotted` with its slots removed equals `text`, and every pada index of the verse occurs once (a pada may share a slot with its compound partner) |
| H2 library | Each pada with a row uses the row's rendering or one of its `forms`, or has a `deviation` with a reason; an owner row may not be deviated from without going to the owner sheet |
| H3 kept Sanskrit | A kept word is printed as its own IAST (§7.6) |
| H4 English exists | Every content word of the line is in the dictionaries, or is a formation of attested parts, or is kept Sanskrit |
| H5 forms | Each finite verb's English carries its person and number (pronoun or agreement), its tense or mood (future "will", imperative, optative "should/may"), and its voice. A negation in the Sanskrit appears as a negation. A `?` appears only with a Sanskrit interrogative. A vocative takes "O" |
| H6 second line | Only with a fork from step 2, and it differs from the first |

**Soft facts** (passed to the reviewer, never blocking): length against the Sanskrit, clause-end
stress, "of"-chains, sibilant clusters, a repeated root kept or lost, LanguageTool notes.

**Why the list is this short:** the third design had about 30 code checks. Several vetoed sound fixes,
because a word was not among six candidates. One accepted the writer's own notes as evidence. Code
checks here only what is exact. Meaning and English quality belong to the reviewer.

### Step 6. Review and revise (model, two calls per passage; to build)

- **Reviewer input:**
  - the passage's Sanskrit, construal and senses;
  - the lines and their slots;
  - the soft facts;
  - the previous passage's lines.

  It does not see the writer's reasons, so it judges the line and not the argument.
- **Reviewer output:** `Finding[]`, each with severity and a concrete `edit`.
  - S1: something lost or collapsed, a wrong construal or sense, a broken grammatical form.
  - S2: English that does not read well, broken continuity, a library row misapplied.
  - S3: a preference.
- **Writer revision:** one call. It applies the S1 and S2 edits or answers them with a reason. Code
  applies each accepted edit to `slotted`, re-runs step 5, and sends only the changed lines back to the
  reviewer.
- **Termination:**
  - at most two cycles;
  - an S1 left open goes to the owner sheet with both sides;
  - S3 is recorded and offered to the writer, never forced.
- **Why a separate reviewer:** the writer cannot hear its own lines fresh, and the owner asked for
  independent review (R75).

### Step 7. Library and chapter (code, plus model calls; to build)

1. **Library update** (code): every accepted `new_row` becomes a `provisional` row with its locus.
2. **Conflicts:** two passages of one chapter, run in parallel, may decide the same new
   (lemma, sense) differently. Code collects them; one model call per conflict decides, with every
   place in view; code rewrites only those slots and sends the changed lines to step 6's reviewer.
3. **Chapter reading:** one call per chapter receives the chapter's English alone, in order, and
   returns edits for continuity and voice. The edits go through step 5.
4. **Owner change of a row:** code lists every locus that uses it, rewrites the slots, and sends those
   lines to review.

**Why the library is updated here and not ahead of time:** deciding words out of context was the
second design's failure. A row is born in a line and travels to later lines as a precedent.

### Step 8. Published translations (model, one call per passage; exists as `blindcheck.py`, to rework)

- **Input:**
  - our lines and construal;
  - the six private translations of each verse (`internal/gita_pipeline/secondaries/`);
  - the Sanskrit evidence for any word in question.
- **Output:** findings of three kinds:
  - **lost:** they carry something we do not;
  - **construal:** a reading we did not record;
  - **better word:** passes our own standard and carries more.

  Each goes to step 6 as an edit or to the owner sheet. A difference we keep is defended in the
  private differences report (R49).
- **What it never does:** a published majority is not evidence that our word is worse. Published
  translations collapse rich words; ours must not.
- **Why last:** our line must be made without them (owner M8, R51); then they are a check.

### Step 9. Owner sheet and publish (code; exists, to update to these records)

- **The sheet lists:**
  - new kept Sanskrit and new formations;
  - rows that deviate from an owner or seed row;
  - open S1 findings;
  - the forks;
  - the differences report.
- **Publishing:** `publish.py` → `scripts/build_gita_chapter_reader.py`; the audio follows the plan
  §6.4.

## 4. Order of work and parallelism

```
for each chapter, in order:                                 # the library grows chapter by chapter
    passages = segment(chapter)                             # code: sentence groups of about 8 verses
    parallel over passages:
        narrow -> read -> find English -> write -> check -> review/revise
    library update; conflicts; chapter reading              # step 7
    parallel over passages: published-translation check     # step 8, then step 6 on the edits
    owner sheet
```

- A run can resume: each step writes its record, and a step whose input record is unchanged is not
  re-run.
- Calls go through `runner.py`: Codex by default; Claude when the owner allows.
- Every call records tokens in and out and its wall time.

## 5. What is measured and reported (facts, not goals)

Per step and per chapter:
- calls, tokens and wall time;
- the analyses dropped per rule;
- the open questions;
- the share of words served by a library row;
- the new rows by policy (translate, form, keep);
- hard errors and open findings;
- the published-translation findings by kind.

These numbers report what ran. The goals are the owner's (plan §2).

## 6. Open issues found in the 7.1–7.2 walkthrough

1. `primary_split` is wrong in 4 of 27 tokens (step 0 table). Count it across the book.
2. Lexical gender for N5: the source is not yet chosen and checked.
3. The term-table patterns are not anchored. `yoga` matches any form containing "yoga" (*yogya*,
   *viyoga*), and `(^|-)jñān` matches *jñānacakṣus*. Rows must name their forms.
4. The library needs the published chapters' slot English as precedents. `gita/ch12/verses.js` has
   it as `english` with `{i:…}` slots: 12.8 "{2:the manas} {0:in me}", 12.1 "{1:ever yoked}". The
   thematic readers need a parser (their files are not single JSON arrays).
5. `vijñāna` is a decision for the owner. Amarakośa sets *jñāna* (concerning liberation) against
   *vijñāna* (the arts and sciences). The commentators and published translators disagree on what it
   refers to (realization, knowledge of particulars, practice). Under the kūṭastha precedent (standard
   §8.2) that points to keeping it.
6. `english_select.select` returns `[]` silently on a malformed argument; it must raise.

## 7. Why not the earlier designs

| Design | What it did | Why it failed (measured) | What this one keeps |
|---|---|---|---|
| 1. Agents with tools (2026-11-08) | Agents read files and ran lookups | 40–90 tool calls and 10–13 minutes per lexicon job; verified guesses instead of finding words; commentators' glosses became senses | The model's judgement in context |
| 2. Lexicon first (2026-11-09) | Each word decided per lemma, out of context, by a code score over model marks | Odd words, translationese lines, about 650 calls per chapter | The library |
| 3. One call per sentence, policed by code (2026-11-09/10) | Separate parse, meaning, translate, review and consistency calls; about 30 code checks | One literal per word with referents forbidden ("hare-marked one"); English only from a six-word list ("monocarpic"); a trace check reverting sound fixes; fewest errors beating the better line; a consistency stage re-translating whole units; 23M tokens and 65 minutes for 20 verses | Code doing exact work; the evidence in the owner's order; the dictionaries; the formation tests |
