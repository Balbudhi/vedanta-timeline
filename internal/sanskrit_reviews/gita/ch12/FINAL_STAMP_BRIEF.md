# Final stamp — verify the last changes and stamp the final hash

Since your last review the shard changed in three ways:

1. **Mechanical schema-v2 migration** by `scripts/migrate_gita_producer_v2.py`
   (deterministic): `schema_version`, `policy_sha256` (now a hash of the policy's
   decisions only), `word_class`, evidence `kind`, `root_id`, `also` split into its own
   evidence items, `locus_repaired` dropped. Spot-check 10 cards that these fields are
   right (word_class matches the card; root_id resolves to the Dhātupāṭha record the
   card's gaṇa/pada name).
2. **Your earlier findings**: verify each open finding of your last round is resolved.
3. **Content residue fixes** listed in the producer's latest `self_review` entries:
   re-cited English candidates (headword's own entry via `define`), fallback kinds,
   quotes trimmed to the cited line, public-text cleanups, and derivations resolved from
   the library (where present in your verses: vyathā via 3.3.104 on a ṣit root; parama
   via para + √mā + ka by 3.2.3 with SKD #20364 / VCP #30710; dhruva via Uṇādi
   bāhulaka; manas under Uṇādi 4.188; sāgara via aṇ; dakṣa/nara via the open ac list).
   Open every new locus and confirm the quote supports the claim.

Confirm no line (`english`), rendering, term, fork construal or grammar field changed
except as listed. Run `python3 scripts/build_gita_chapter_reader.py 12 --check-only`
from the repository root: nothing may name your verses except your own review file
and the two chapter-wide B10 reader-display lines (they clear in the deploy build with
the new reader).

Rewrite your review file in place: `producer_sha256` = the current sha256,
`review_round` + 1, statuses, a `final_stamp` object {migration_sample_ok,
findings_resolved, new_loci_opened, regressions}, and `complete: true`, `verdict:
"accept"` if no severity-1 item is open. Do not edit the producer file. Report in under
10 lines.
