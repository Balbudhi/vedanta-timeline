# Source-integration review — 2026-08-30

Scope: current uncommitted source-preservation changes only. This is not a
corpus-wide grammatical certification.

## Recheck verdict

The two defects in the initial review are fixed in the current working tree.

- `translation_replay_key()` preserves the normalized position and count of
  ellipsis markers. Its focused tests distinguish no ellipsis, trailing
  ellipsis, and an ellipsis in a different position. In both public reader
  artifacts (`reader.json` and `reader-details.json`), name 946 now retains
  `immovable…` in visible prose and its Gītā quote is no longer moved into an
  author-translation block.
- The renderer now derives the enclosing note's accessible source text from
  every `claim_evidence` child. Direct render checks produce `Gītā 15.1;
  Kaṭha 2.3.1; printed note *` for name 555; name 275 gives Gītā 7.11 plus
  Gītā 10.36; name 834 gives its Taittirīya and Bṛhadāraṇyaka labels.

## Current scoped verdict

No remaining concrete regression was found in the repaired source-integration
surface. The frozen review queue has been regenerated and
`python3 scripts/build_sahasranama_review_queue.py --check` passes against the
current source, reader, and renderer-consumed translation fingerprint. Its
current closed accounting is 1,000 names, 3,662 review units, 5,827 word
records, and 1,113 open mechanical issues, all explicitly pending under its
`audit-only-not-publication-approval` status. Those pre-existing queued review
items are not a claim that the corpus has completed linguistic review.

## Checks run

- `python3 scripts/test_sahasranama_source_preservation.py` — passes,
  including the regression cases for the repaired ellipsis distinction.
- `node scripts/test_gita_word_markup.js` — passes.
- `python3 scripts/test_chinmayananda_commentary_quote_bindings.py` — passes.
- `python3 scripts/validate_sahasranama_presentation.py` — passes, but only
  validates generated translation-slot replay; the focused regression now
  separately covers the ellipsis distinction.
- `python3 scripts/validate_vishnu_name_analysis_review.py` — passes.
- Direct renderer evaluation for multi-source ARIA labels — passes for names
  555, 275, and 834.
- `python3 scripts/build_sahasranama_review_queue.py --check` — passes;
  3,662 units / 5,827 word records / 1,113 pending mechanical flags.

No expensive Gita fuzzy-registry rebuild was run. The eight moved ASCII
occurrences themselves replay without duplication in the current generated
data; this review found no separate occurrence-mapping mismatch.

## Accepted-unit integration adversarial recheck — 2026-08-31

Scope: only the accepted-unit compiler, contract validator, renderer transport,
and the three manifest-pinned units (23 words) at the two declared footnote
targets. This is not a full-reader or corpus-wide linguistic review.

**Verdict: no concrete defect found in this bounded integration surface.**

- The manifest rejects changed producer, packet, review, or evidence hashes;
  each accepted unit must have a complete independent-review receipt and all
  of its word indices reviewed. The tested inputs contain exactly three unique
  units and two unique targets.
- Both partition records replay their complete current source paragraphs;
  their ordered accepted unit population is transported exactly into the
  reader. The current compiled blocks equal a fresh compilation from their
  pinned accepted records, including their word payloads, English slots,
  source segments, citations, review receipts, and the documented name-836
  display normalization.
- The renderer calls `GitaReader.interactiveBlock` with all 3, 11, and 9
  accepted words respectively, passes their accepted slotted English and
  source segments, emits no invalid-unit fallback, and labels the resulting
  source lines as `Naming explanation`, `Kaṭha 1.1.21`, and `Kaṭha 1.2.20`.
  Each translated line is explicitly labelled site-literal, not attributed to
  Chinmayananda.
- Focused checks passed:
  `python3 scripts/test_sahasranama_reviewed_units.py` (3 units / 23 words /
  9 deliberate corruptions rejected) and
  `python3 scripts/validate_sahasranama_presentation.py`.

The manifest's planned name-403 re-review is outside this verdict; no claim is
made that it authorizes additional units or settles the remaining reader.
