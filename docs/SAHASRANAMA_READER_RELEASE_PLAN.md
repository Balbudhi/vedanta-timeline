# Sahasranama reader release plan

Status: in progress. Existing review labels and passing schema checks are not
evidence that the published linguistic content has been independently reviewed.

## Product contract

The reader must preserve Chinmayananda's argument and make every Sanskrit use
understandable without turning ordinary prose into a succession of large cards.

- Terms, titles, and isolated words remain inline. Their cards give the actual
  Devanagari, IAST, contextual meaning, and supported analysis.
- Quoted passages use one compact source-script, IAST, and literal-English
  presentation. English and Sanskrit share word mappings. The site translation
  is identified once; Chinmayananda's wording remains separately attributed.
- Derivational formulas receive the same linguistic completeness in a compact
  formula block. They are not certified as scripture quotations.
- Lists remain lists. A Roman duplicate of a quoted Sanskrit passage is recorded
  as an alternate surface, not displayed as a second passage.
- Notes attach to their exact claims. A note cannot interrupt a quotation's
  introduction. Several citations remain distinct and follow the author's order.
- Printed readings, normalized readings, primary-source corrections, and site
  translations remain separate data. No silent OCR correction or text deletion.

## Execution order and ownership

1. Release infrastructure: reconcile the nine existing Simplified summaries with
   the normalizer, include the real reader checks, and require validation before
   deployment. This does not certify the remaining content.
2. Source inventory: pin available witnesses, freeze hashes and all 1,000 name
   packets, and account for every source paragraph, note, quotation, inline
   occurrence, and public word payload. Recover the old received-text snapshot
   or collate its replacement; never simply change the expected hash.
3. Representative end-to-end batch: names 1, 2, 5, 11, 23, 39, 101, 160, 303,
   403, 436, 500, 501, 673, 742, 750, 895, and 997. This set exercises all known
   failures, including wrong script, untranslated English, interrupted quotes,
   formulas classified as citations, merged English/Sanskrit, and duplicate
   surfaces. A successful sample unlocks batching, not release.
4. Linguistic batches: Terra producers own disjoint stable unit IDs and output
   only review artifacts. Each receives prejoined source/context and the fixed
   schema. Start with at most two producers and at most five passage units per
   batch. Record actual elapsed time, output size, acceptance, and tool-reported
   usage when available. Stop and diagnose a failed mechanism before scaling.
5. Integrate only independently accepted records into one canonical builder.
   Reuse only an exact supported form in the same grammatical context; spelling
   similarity and shared headings are insufficient.
6. Complete the three reviews below, then publish the same verified artifact.

The primary agent owns schema, integration, release decisions, and the defect
ledger. Workers do not commit, push, rewrite unrelated files, mark the global
goal complete, or continue producing repetitive status messages after handoff.

## Producer and reviewer contract

Each accepted passage records stable source identity and ranges; exact printed
text; any normalized reading with its evidence; complete pada division;
per-word script, IAST, gloss, morphemes, morphology, roots/affixes/compound
analysis where supported; one coherent literal translation with complete slots;
and exact evidence loci. A non-verbal word does not acquire an invented root.

Every producer word also declares `word_class` (`nominal`, `finite_verb`,
`indeclinable`, `root_citation`, or `uninflected_lexeme`). Nominals include
adjectives, pronouns and participles. Inflected words carry an `inflection`
record with its kind, technical ending and the exact `parts[]` indices that
explain that ending; uninflected classes use null. This structural gate cannot
choose a case from a spelling, but it prevents a list of derivational pieces
from silently omitting the inflection. The independent reviewer must verify
both the declared ending and its formal/source justification.

Review classifications are not generated from field presence. Generic labels
such as "inline Sanskrit token" and joins of gloss strings do not count as
completed morphology or a translated sentence. A known unresolved record stays
open in the ledger and blocks the requested complete release.

## Three independent acceptance passes

1. **Source preservation:** 100% of names, paragraphs, notes and Sanskrit
   occurrences accounted for against the witnesses. Verify source boundaries,
   quotation ownership, citation loci, normalization, and actual rendered-text
   preservation. Comparing a retained source string with itself is insufficient.
2. **Linguistic correctness:** independently inspect every public word record
   and passage translation against the textual and grammatical witnesses.
   Recheck segmentation, inflection, derivation, script, contextual meaning,
   literal English, and English/Sanskrit alignment. Zero open concrete defects.
3. **Reader behavior:** render the full population and compare it to the accepted
   records; test bidirectional interactions and exact anchors. Visually inspect
   every presentation category and all flagged cases in the in-app browser at
   phone, tablet and desktop widths. Verify source/translation order, citations,
   popup clipping, keyboard/touch access, sticky ranges, typography and overflow.

After a correction, invalidate and rerun the affected passes. Record the hashes
reviewed, reviewer identity, findings, corrections and final verdicts. No pass
may be satisfied by relabelling the same producer output as reviewed.

## Release requirements

- The complete review ledger has no pending or failed entries.
- A clean build uses immutable inputs and reproduces the accepted artifacts.
- CI runs the same integrity and review-manifest checks and prevents deployment
  on failure. There are no skipped dependencies disguised as a success.
- Live in-app-browser verification confirms the deployed artifact and key flows.
- The handoff distinguishes evidence from limitations and never promises that
  three schema runs constitute three independent content reviews.

## Current evidence and unresolved work

- The nine-summary validator mismatch is repaired by registering the existing
  published paraphrases in the normalizer; the published source text is unchanged.
- The original received-text bytes were recovered from the Internet Archive
  capture at `20250611100109id_` and independently hash-checked against the
  existing `b53e64398d0a340dd01d2a83979c13346d6b27ec29f50a46a41b9d14080bb19b`
  pin. The builder now uses that archive URL by default and continues to accept
  `--received-source` for an exact local copy. The raw archive was not added to
  the public repository; its redistribution terms still apply.
- The initial rebuild exposed 34 stale fields. The canonical working-tree
  artifacts have now been regenerated alongside the six scan-backed source
  repairs and author-translation placement corrections. A fresh
  `--check-generated --require-commentary` passes exact equality for all three
  files. This is working-tree evidence, not a claim that the live site or the
  remaining linguistic content is corrected. Release is still closed.
- `scripts/build_sahasranama_review_queue.py` creates the frozen audit queue from
  source hashes. Its flags identify review work; absence of a flag never marks
  a unit accepted. Source, linguistic, and rendered reviews start pending.
- Do not use the current generic morphology labels, automatic gloss joins, or
  existing "reviewed" strings as proof that the linguistic pass is finished.
- The initial Terra pilot was rejected for concrete transport/alignment errors.
  `validate_sahasranama_producer_packet.py` now checks input hashes, source
  excerpts, structured roots, script fields, source segments, and English-slot
  replay. `--require-resolved` rejects unresolved producer units. A transport
  pass still requires a separate linguistic reviewer and rendered review.
- The Kaṭha collation found a verified counterexample to automatic primary-text
  substitution: name 403's printed `suvijñeyam` is also the Sringeri verse
  reading, while the local GRETIL verse has `sujñeyam`. Preserve the printed
  reading and analyze `su-vi-jñeya`; record the alternative without declaring
  a print error. See `internal/sanskrit_reviews/katha-collation-2026-08-30.md`.
- That scan pass also exposed source-coverage defects upstream of the reader:
  name 107 was expanded past a printed ellipsis, and name 555 lost its printed
  English translations. They block the source-preservation pass. Before bulk
  linguistic work, reconcile scan/body/note/alternate-script/translation
  coverage; a frozen JSON hash alone does not make the transcription complete.

### Working-tree integration checkpoint (2026-08-30, not published)

- Repaired source text in names 8, 107, 555, 619, 776 and 895, preserving the
  printed ellipsis in 107 and restoring both authored English translations in
  555. No other name's stored commentary or Simplified summary was changed.
- Froze all 142 existing Gītā quotation IDs and their English bindings as an
  explicit input. Source span ordinal changes no longer rename quotations;
  ordinary regeneration no longer drops six previously saved translations.
- Standalone authored translations appear within their own source blocks;
  mixed explanatory prose stays in place. Eight existing Sanskrit occurrences
  in moved English remain explicitly mapped to interactive translation slots.
  Ellipsis positions are preserved in the matching key; source 946 has a
  regression test after the independent reviewer caught a lost ellipsis.
- Name 555's two quotations share their one printed call but have separate
  source labels, including the screen-reader label. Its source-script, IAST and
  authored English use the same 14.5px computed size at mobile and tablet.
- Shared English slots now have keyboard focus/activation. Punctuation-only
  Sanskrit segments have no empty tab stops. English “the ancient” selects only
  its Sanskrit word in Devanagari and IAST in the actual in-app browser.
- Name 555 was visually inspected at 390, 768, 1440 and 2560 CSS-pixel widths;
  no horizontal overflow was found and desktop reading width remains 840px.
  This does not stand in for the remaining visual-category/full-population pass.
- Full local checks passed. Three new focused checks cover quote identity,
  source/translation preservation, and word markup; the frozen audit queue is
  refreshed to 3,662 units / 5,827 words / 1,113 mechanical review flags. Every
  global review remains pending; a lower flag count is not linguistic approval.
- The independent nine-word name-836 candidate is accepted after repairing
  missing nominative endings in its comparative breakdowns; the name-403
  candidate is also accepted. They still need canonical integration, while
  name 11 has unresolved compound/member-derivation work. The user's local
  Chinmayananda books were found in Zotero and Downloads and compared directly.
- Impact notices for the māyā glossary and Gauḍapāda profile were reviewed:
  their cited claims depend on other primary witnesses, and these transcription
  repairs do not change those reference entries.

### Recovery and integration checkpoint (2026-08-31, not published)

- Three independently accepted units (23 grammatical words) in names 403 and
  836 now compile from pinned producer/reviewer records. Name 403's naming
  formula and Kaṭha citation are distinct units; name 836's correction is
  explicitly documented. Source partitions replay without dropping the printed
  Roman duplicate, attribution, or annotation identities from the audit record.
- The shared word-card formatter now retains the same detailed analysis in
  grouped and single-word cards. Case names no longer generate guessed English
  senses. Every one of the 23 English slots was activated in the in-app browser;
  wrapped “of this” was verified with a real text tap and keyboard activation,
  not a bounding-box-center click into the whitespace between its two lines.
- Browser review exposed Escape closing both the word card and the reader.
  The overlay now consumes that first Escape before host navigation. This was
  retested in the real reader. Card-internal scrolling is distinguished from
  page scrolling; page scrolling also clears the selected word so it can reopen
  on the first tap. The latter scroll behavior still needs a rendered recheck.
- The compiler now supports exact body-paragraph partitions as well as notes.
  Its synthetic replay tests reject 16 corruptions, including dropped source,
  changed accepted analysis, bad offsets, and punctuation changes that merge
  words. Actual name-1 body integration is not yet accepted.
- The first name-1 candidate was rejected because it had skipped direct primary
  and paired grammar research. A replacement was produced from prejoined
  witnesses and is awaiting independent review. Do not count its transport pass
  as acceptance. Its Māṇḍūkya wording is found in the bhāṣya on mantra 1, not
  verbatim in mantra 1 itself; the citation must preserve that distinction.
- An interrupted parent run reported `server_overloaded` on GPT-5.6 Sol/high,
  not an invalid model or exhausted allowance. The same model resumed without a
  switch or reset. See `internal/sanskrit_reviews/runtime-recovery-2026-08-31.md`.

### Subsequent resumed checkpoint (2026-08-31, not published)

- Name 1's two closing quotations are now independently accepted and compiled
  as separate body units. The source paragraph is exactly partitioned, the
  introductions end in colons, and all printed quotation punctuation remains
  in the source audit. The Māṇḍūkya footer identifies the bhāṣya wording rather
  than falsely labelling it verbatim mūla text. This brings the accepted subset
  to five units / 31 words, not five complete names.
- All eight English slots of those two units were clicked in the in-app
  browser and checked against their Sanskrit word/card; the formerly missed
  `ity` resolves to `iti`. Both blocks were visually read on phone and desktop,
  with no horizontal overflow and matching 14.5px source/IAST/English at 390,
  768 and 1440 widths. The desktop content width remains 840px.
- Actual page scrolling clears the word selection and the same word opens on
  its next tap. A long two-word card was checked in a 390x500 viewport: internal
  scrolling moved its scroll position while leaving the card open.
- The sticky-range bug was reproduced in the browser: range tracking read
  `data-stanza-number` from the outer verse, but that attribute existed only on
  an inner details container. The outer verse now carries the ID; tracking
  also uses viewport rectangles and rechecks after resize/layout changes.
  The name-101 link landed at name 101 beneath the headers, and subsequent
  resized reading positions matched their actual stanza ranges. Fresh-preview
  asset versions were checked before accepting these results.
- The frozen audit now contains 3,658 rendered review units / 5,835 words and
  1,096 mechanical flags. These are an inventory and defect queue, not a count
  of independently reviewed content. Full-corpus review and publication remain
  open.

Next critical work: finish the remaining representative semantic categories
through the canonical compiler, especially the other name-1 passages, name 2's
note/quotation ordering, and name 11's compound analysis; then run disjoint
producer/reviewer batches. Do not publish this working-tree checkpoint as a
completed reader.
