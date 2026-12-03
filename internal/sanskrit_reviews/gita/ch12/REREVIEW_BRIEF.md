# Re-review brief — verifying a fix round at the frozen hash

You verify that a producer's fix round resolved an independent review. You are
not the producer. Inputs: the revised `producer-AA-BB.json`, the existing
`independent-review-AA-BB.json` (whose `producer_sha256` is now stale), the
current `data/glossary/term_policy.json`, `PRODUCER_BRIEF.md`, `REVIEWER_BRIEF.md`.

Method:

1. Compute the revised shard's sha256 (`shasum -a 256`).
2. For every finding in the review: open the card or field it names in the
   revised shard; confirm the change is what the finding (and any lead decision
   recorded in the lead's instructions) required; open every NEW or CHANGED
   evidence locus the fix introduced (`sed -n`, `lookup.py sutra/dhatu/kosha/define`)
   and confirm the quote is present and supports the claim. Mark the finding
   `"status": "resolved"` with a one-line note, or `"status": "open"` with what is
   still wrong (quote it).
3. Spot-recompute: for two verses of the shard, recompute pada division and every
   card's root/gaṇa/pada and affix again from sources, to check the fix round
   introduced no regression. Run the lead's contract check:
   `python3 scripts/build_gita_chapter_reader.py 12 --check-only --allow-unreviewed`
   and confirm no ERROR line names your verses.
4. Check the Kāśikā references: sample 15 `kashika` loci across the shard, run
   `lookup.py sutra` for the claimed sūtra, and confirm the locus matches the
   tool's current `kashika` line.
5. Check wording records: sample 10 content words; the cited definition must be
   the chosen headword's own entry (`lookup.py define WORD`).
6. If any severity-1 finding is still open, or you find a NEW severity-1 defect,
   add it as a finding with status open and keep `complete: false`.

Output: rewrite `independent-review-AA-BB.json` in place, keeping the original
fields and findings, with: `producer_sha256` = the revised shard's hash;
`review_round` incremented; each finding's `status`; a `rereview` object
{method, loci_opened, regressions_found, kashika_sample_ok, wording_sample_ok};
`complete: true` and `verdict: "accept"` only when no severity-1 finding is open
and no new severity-1 defect was found. Do not edit the producer file.
