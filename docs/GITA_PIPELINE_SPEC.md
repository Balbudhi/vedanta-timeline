# The Gītā translation pipeline: engineering specification

*Amended 2026-11-11 to design v2: this is the one pipeline specification. The rules the model follows are in
[GITA_RULEBOOK.md](GITA_RULEBOOK.md); the goals and the milestone are in the [plan](GITA_FULL_TRANSLATION_PLAN.md)
§2 and §8.5. The design record (private) is `internal/gita_pipeline/design/DESIGN.md`, with the owner's intent,
the audits and the critiques beside it.*

*Superseded: the 2026-11-10 version of this document (six fresh-call stages, code-built English options found by
reverse lookup and semantic search, grammar filtered by the commentators' glosses, build order B1–B8); it is in
the repository history and is not a competing plan.*

## 0. Principles (owner decisions, 2026-11-08 to 2026-11-11)

- **P1. Code does all exact work; one smart model judges and writes.** Codex `gpt-6-astra` at high effort is the
  only model that chooses, ranks or writes anything. No small or local model, no embeddings, and no code that
  ranks, filters or vetoes English words.
- **P2. Clean material only.** The model receives grammar settled by rule, no junk, no impossible options, and
  only what the stage needs.
- **P3. The owner's order.** Grammar → morphemes (Dhātupāṭha, affixes) → Sanskrit lexical texts → usage → our
  line, written with the English dictionary → commentaries, as witnesses → at chapter end, a consistency pass,
  then the published translations as a check on the pipeline. Nothing derived from a commentary reaches any
  stage before the witnesses, the grammar included.
- **P4. The English dictionary is used as a translator uses one.** The writer first states what it is looking
  for: the senses, the English grammatical form the Sanskrit requires, the root image, the register, and the words
  it already has in mind. Code answers by key with exact entries. The writer then chooses, citing the sense it
  relies on. There is no search by description and no list of neighbouring words. An empty result means "not
  found", never "no such word exists".
- **P5. Translate, then form, then keep.** A formation or a kept Sanskrit word shows the English candidates that
  were checked and the sense each lacks. No rich word or name is collapsed. The line holds every valid reading;
  it carries no notes, allegory or commentary, and it keeps the rhythm and the word order.
- **P6. Consistency through a library** keyed by exact identity and sense. Owner rows
  (`data/glossary/term_policy.json`) bind and are enforced by code on the rendering of the word they govern.

## 1. The stages at a glance

| # | Stage | Who | Receives | Returns |
|---|---|---|---|---|
| 0 | Prepare (§3) | code | the verse text and the source library | settled grammar with residual forks, morpheme, lexical and usage records, verse form facts |
| M1 | Understand (§4) | model, 1 call | §3's records; no English, no commentary | construal, fork choices, active senses with evidence ids, open questions |
| M2 | Write (§5) | model: turns A→B one thread; C (corrections) a fresh compact call | M1's answer, settled grammar, form facts, owner rows and precedents, rulebook R/L | Turn A: what it seeks per word; Turn B: the lines with cited decisions; Turn C: corrections |
| — | Dictionary lookups and line checks (§5) | code | Turn A's and Turn B's payloads | exact dictionary records; hard errors and facts |
| M4 | Witnesses (§6.1) | model, fresh thread | the lines, M1, the commentary material selected by code | readings, each held in the line or not |
| M2 D | Add readings (§6.1) | writer, fresh compact call | the missing valid readings, stated on the Sanskrit side with their evidence | revised lines, through §5's lookups and checks |
| M5 | Review → revise (§6.2) | model: fresh reviewer, then the writer in a fresh compact call | the interpretation state, decisions, dictionary facts, owner rows, lines | findings with edits; accepted or rejected, each with a reason |
| — | Library (§6.3) | code | the final aligned renderings | rows keyed by lexeme, sense and construction |
| — | Chapter end (§6.4) | code + 1 model call; then the private check | precedent keys rendered differently; then the published translations | consistency edits; a verdict per significant deviation |

Model calls per passage: M1 (and its usage follow-up in the same thread), the writer's Turns A and B (one
thread), Turn C only on hard errors, M4, Turn D only when valid readings are missing, the reviewer, the revision;
plus the chapter-end calls. Turns C, D and the revision are fresh calls with a compact, complete context: resumed
threads re-send their whole history (measured 2026-11-11: the writer thread grew from 43k to 477k input tokens over
six turns). Each call's cost is reported (§7).

## 2. Shared contracts (`scripts/gita/translate/contracts.py`, one module)

- `WordRef = {locus, i, member_path: [int]}`. Every record and every answer refers to words by WordRef.
- Every source query returns `status ∈ {ok, empty, unsupported, ambiguous, missing_source}` and
  `evidence: [{id, work, locator, text}]`; ids resolve within the run's snapshot.
- Every model answer is `{schema_version, stage, passage_id, input_sha256, payload}`. Unknown fields are rejected;
  exact coverage of the required WordRefs, fork ids and finding ids is enforced.
- A rendering is `primary = {line, slotted, reading_ids}` and `second = null | {line, slotted, fork_ids,
  reading_ids}`. `slotted` is fully parsed: every content word slotted once, no unknown or duplicate index. Both
  lines are checked alike.
- An edit is `{id, locus, base_sha256, old, new, reason_ids}` against the whole verse rendering and its decisions;
  `old` must equal the current state; `new.second: null` deletes a second line explicitly.

## 3. Prepare (code; `scripts/gita/sources/`)

**3.1 Grammar (`grammar.py`).** Readings are eliminated by rule, each elimination recorded as `{rule_id, premises,
rejected_reading}`; where the premises are insufficient the fork stays. Rules: government and agreement once heads
and governors are identified; the number of coordinated predicates; no verb reading for a nominal list without a
subject of that person; each affix sūtra's own conditions; matup/tarap/vat as affixes; a stem dropped only when no
kośa has it *and* the engine does not derive it as a productive formation (unavailable is not impossible). Gender
comes from the Sanskrit lexicons (Amarakośa liṅga, SKD/VCP headword gender); where they are silent the gender
stays open. Added to each word: compound type with the members' roots; kṛt/taddhita/uṇādi derivation with its
sūtra; an ārṣa flag; agreement links. Each residual fork is grammatical and says why it is open. No commentary and
no Sanskrit–English dictionary is an input.

**3.2 Morphemes (`lexical.py`).** The root: its Dhātupāṭha meaning and each Dhātuvṛtti's meaning clause; homonyms
as one "not this root" line. The affix: its meaning sūtra and the Kāśikā line. Only for surviving readings,
members and derived nouns; every meaning-bearing root present.

**3.3 Sanskrit lexical texts (`lexical.py`).** Headword-exact kośa entries (synonym line, gender); nirvacana; the
sense-defining clauses of SKD/VCP only; naming passages; para/apara/bhūyas looked up; commentary spans stripped
from every field. No Sanskrit–English dictionary.

**3.4 Usage (`usage.py`).** Lemma-exact, with the match basis (exact, analysed, ambiguous; ambiguous never
silently included); verbs and participles by root and form, or `unsupported`; context lines by construction where
known; the Gītā concordance with text. A full usage sheet goes to a word that is rare (corpus count), a name, under
an open fork, governed by an owner or library row for a rich word, or with many lexicon senses; every other content
word gets a one-line summary. M1 may ask for more sheets in one follow-up turn.

**3.5 Verse form facts.** Metre and pāda boundaries with the words of each pāda; Sanskrit word order and its
emphatic positions (verse-initial, verse-final, pāda-initial); sound repeats, including root echoes between nominal
stems (*aśeṣataḥ / avaśiṣyate*, √śiṣ).

## 4. M1 Understand (one call)

The model answers the four Sanskrit layers in the owner's order, section by section, each section citing only its
own layer's evidence ids. This is one call rather than four pending the ablation of §8.2, whose rule is fixed
before it runs.

- **Input:** the verses; the settled grammar (one line per word) and the residual forks; morphemes; lexical
  records; usage; form facts. No English and no keep/translate policy; an owner row that fixes a sense is shown as
  a sense. Budget: at most 35,000 characters of material per verse. Where the material lacks a derivation, an
affix rule or a case meaning, M1 supplies it from its own knowledge and marks it as its own; a gap in the material
is never a reason to stop. Open questions go to the writer and the reviewer and are reported. They never stop the
passage.
- **Payload:** `verses[{locus, construal, relations}]`; `forks[{fork_id, chosen_option_ids, warrant,
  evidence_ids}]` (several ids mean both, and the line must hold both); `words[{ref, active_senses[{sense_id,
  text, evidence_ids}], root_image, names_by, rich}]`; `open[{ref, question, blocking}]`; optional
  `usage_requests[ref]`.
- **Code checks:** every content word answered, every fork resolved, every evidence id resolves.

## 5. M2 Write: the English, with the dictionary in the choosing (Turns A→B one thread; C, D and the revision fresh)

**Turn A: what the writer is looking for (no line yet).** Input: the verses, M1's payload, the settled grammar,
the form facts, owner rows and library precedents with their English, the rulebook's R and L rules, and the craft.
Per content word the writer returns `{ref, senses: [sense_id], english_form, root_image, register, candidates,
formations: [{form, parts}], phrases}`, where `english_form` is the part of speech and form the Sanskrit requires
(present participle, gerundive, agent noun, passive, comparative …) and `candidates` are the words it has in mind.

**Code answers by key (`scripts/gita/sources/english_facts.py`), forward lookup only:**
- `dictionary_record(word, pos)`: senses per source with sense ids and their order (Wiktionary, Webster 1913,
  OEWN; GCIDE only where it adds), tags and register, the etymology chain and PIE root, the attested inflection in
  the required form, Zipf frequency (a fact, never a filter), stress alternatives, a quotation or two; `status`.
- `root_family(sanskrit_root)`: from a versioned **Sanskrit-root → PIE bridge table** (one row per Gītā root: the
  PIE root with homonym id, evidence rows, a `verified` flag, or an explicit "no secure PIE etymon"). The family is
  the direct members only: inherited English reflexes, and Latin or Greek borrowings whose first etymon is the
  same root and sense, with their derivational closure parsed from the etymology text, filtered to the required
  form. `status: found | no_mapping | ambiguous`. English and Sanskrit are both Indo-European; a cognate is a fact
  the writer may use, never a choice code makes.
- `formation_record(form, parts)`: attested or not; the parts as headwords; attested words with the same affix
  and base part of speech; stress.
- `phrase_record(text)`: attestation among the dictionary's phrases and multiword headwords; `unknown` when absent.

Missing data is reported as missing; unattested is not ungrammatical. The English database is
`/Users/eeshan/Dev/prakriya/tmp/english/english.db` (local).

**Turn B: the line.** Per verse: `primary`, `second`, and `decisions[{ref, span, how: translate|form|keep,
english, pos, sense_cited: "source:entry#sense", candidates_checked: [{word, sense_lacking | wrong_sense_brought,
cites}], why}]`. A form or keep decision without `candidates_checked`, each looked up and each citation existing,
is a hard error.

**Line checks (code).** Hard errors: schema and coverage; `slotted` equals the line; owner rows on the aligned
rendering of each governed word, through compound members and same-root lemmas, on both lines; every cited sense
exists; every new word was looked up. Facts returned to the writer: a cited sense that is not the first listed for
that part of speech (with the first sense's text); two Sanskrit roots given one English word; a root echo or an
emphatic position not kept; stress per pāda segment.

**Turn C: correction.** The writer answers each hard error and each fact (`kept | changed`, with why) and returns
complete replacement verses. One bounded correction loop on hard errors; errors still open block the passage.

## 6. After the line

**6.1 M4 Witnesses (fresh thread).** Input: the verses, the final renderings and decisions, M1's construal and
forks, and per word the commentary material code selects (vigraha, construal statements, disputes naming the other
reading, short synonyms), joined by word with its alignment status, each work named once. The selector is held to
precision ≥ 90% and recall of construals and disputes ≥ 90% on held-out labels. Payload: `readings[{id, ref,
fork_id?, option_ids?, witness_ids, evidence_ids, class: held | missing_valid | doctrinal}]`. A `missing_valid`
reading must cite Sanskrit-side support (grammar, morpheme, lexical or usage evidence, or a fork option); one
supported only by witnesses is moved by code to doctrinal and reported. Readings of degree or intensity,
exclusivity, doctrine, the identity of a referent, or an added predicate are doctrinal. The first real run
(2026-11-11) showed why: without this, commentators' intensive and exclusive readings entered the line as "very
firmly" and "only", and Rāmānuja's pravṛtta became "engaging in". M4 writes no English. The writer (Turn D)
receives each missing valid reading as a reading of the Sanskrit word with its evidence, never M4's reasoning or
witness wording, and renders it through §5's lookups.

**6.2 M5 Review → revise.** The reviewer (fresh) receives the verses, the interpretation state (M1 and M4's
readings), the decisions with their cited senses, the dictionary facts, the owner rows and the renderings, and no
commentary text. It returns `findings[{id, severity, rule_id, evidence_ids, edit}]`. An S1 or S2 finding is a fault in the line
and must carry the edit that fixes it; incomplete evidence is S3. Code looks up every
replacement word before the writer decides. The writer answers each finding exactly once (`accepted`, why). Code
applies accepted edits atomically and reruns every hard check. An edit that removes something recorded on purpose
(a root image, a root echo, a cited sense, a reading) must name it in its reason, or code rejects it. Code applies an accepted edit and re-derives each decision's span from the new slot. A finding the writer declines
with a reason, or accepts when it carries no edit, is recorded and reported; it does not block. Only an edit that
code rejects, because it would break a hard check, leaves the finding open and blocks promotion. No stage waits on
the owner.

**6.3 Library (code).** An occurrence is `(locus, i, member_path)`; a lexeme is a namespaced stem, homonym and
part of speech, or a Dhātupāṭha id with ordered prefixes and sanādi; a precedent key is `(lexeme, sense_id,
construction)`. Rows come from the final aligned rendering with how, why, sense and candidates. Closed-class words
are excluded. A row that breaks an owner row is refused. Each run has its own library; promotion to the book
library is idempotent and pins the policy and library snapshot hashes. Conflicts are shown as conflicts.

**6.4 Chapter end.** Code lists every precedent key rendered differently across loci without a recorded sense
difference; one model call decides, and its edits go through §6.2's machinery. Then the published translations are
read privately: per significant deviation, `defended | pipeline_defect(stage)`. Nothing is copied from them into
the line.

## 7. Running it

- One command: `python scripts/gita/run.py --chapter 7` (or `--loci 7.1-7.12`) prepares, calls, checks, writes the
  library and resumes after interruption.
- Each call is a checkpoint persisted before dispatch: request hash, stage, model settings, input, source, policy
  and library hashes, thread id. States: `prepared → dispatched → received → validated → committed`, and `failed`
  or `outcome_unknown`. The raw response and usage are saved before parsing. One bounded contract correction per
  call. Validated checkpoints whose dependencies match are resumed; descendants of a changed input are
  invalidated. Dry runs never write the library.
- `docs/GITA_RUN.md` holds one instruction to paste into Codex or Claude Code to run the pipeline and report. For
  ChatGPT, `run.py --export DIR` writes each call's prompt in order and `run.py --import DIR` checks the returned
  JSON.
- Cost is reported per completed passage and per run, with model time and end-to-end time separately.

## 8. Tests and evaluation

**8.1 Tests, written before the code that depends on them.** Each source layer on real data: gold grammar for
7.1–7.12; the root fixes (*siddhi* √ṣidhu saṃrāddhau; *dhāryate* √dhṛñ + ṇic); kośa exactness; no commentary in any
pre-witness layer, proved by changing the commentary store and observing no change in any pre-witness input; usage
match basis; commentary precision and recall; bridge rows for the roots of 7.1–7.12, with expected families for
yuj, jñā, vid, sthā, śru and vac and rejected noise; `dictionary_record` fields for yoke, yoking, know and abide.
The session with a fake model: contract rejection (missing verses, duplicate or unknown slots, string second
lines), atomic edits, the edit-reason rule, order (no commentary text or commentator name in any M1 or M2 prompt,
correction turns included), contamination, checkpoint resume and invalidation, library keys.

**8.2 The M1 ablation (pre-registered).** Before any run, an independent gold for 7.1–7.12 is written without
seeing any pipeline output: the genuine fork decisions and the source-derived senses a scholar expects. Two arms on
identical cleaned material: M1 as one call, and four staged calls. Scored by code. The rule: split back into
stages only if the staged arm gets at least 2 more forks right or at least 3 more cited senses that reach the
line; otherwise M1 stays one call.

**8.3 The milestone (plan §8.5).** Frozen prompts, policy and settings; the full pipeline against a text-only
baseline regenerated under the same rules, on 7.1–7.12 (development) and a held-out passage, 1.1–1.12 (names).
Blind Codex judges in fresh threads, arm-blind and randomized, second lines included, are a filter before the
owner, who judges the English. Required: zero hard violations; no loss of fidelity; the English preferred;
disagreements reported.

**8.4 Walk-through.** `internal/gita_pipeline/walkthrough/7.1.md` shows each step's real input (trimmed), real
output and code checks, with the dictionary turn shown on *yogaṃ yuñjan* and *vetti / jñāsyasi*.

## 9. Site, studies and old code

- `publish_session.py` turns a session record into a `gita-producer-v2` shard; a card's `meaning` comes from M1's
  active senses and `names_by`, with their sources. The pop-up rewrite is a separate stage the owner reviews.
- The word studies (rulebook U10, §6) stay paused; their gloss join is fixed first.
- Old modules (`sources/english.py`, `translate/english_select.py`, `english_bench.py`, `formations.py`,
  `line_score.py`, `pipeline.py`, and the six-stage `session.py`) are deleted only after every consumer has
  migrated. Legacy run records are kept apart.

## 10. Status (2026-11-11, morning)

Built to this design and tested with a fake model (scripts/gita/translate: contracts, checks, state, library,
session, run; sources: grammar, lexical, usage, commentary, english_facts with the PIE bridge, form_facts; milestone,
baseline, judge, publish_session). Real Codex runs on 7.1–7.12 and on the held-out 1.1–1.12 are the milestone
evidence (plan §8.5). Open defects from the independent code review are listed with their dispositions in the
private design notes and must be closed before book-scale runs: consistency edits replayed on resume, owner rows
selected by sense for multi-sense terms, second-line decisions, edit-bundle sense validation, library identity from
the chosen fork option, superseded rows on promotion, and a cost ledger that counts failed calls.
