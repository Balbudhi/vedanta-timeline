# Phase-2 re-review (diff review, one pass)

The shard you accepted earlier has been revised for meaning by a meaning reviewer,
under the lead's decisions in `APPLY_DECISIONS.md` (term policy `2-ch12-meaning`) and
the card contract in `docs/GITA_CARD_MEANING_SCHEMA.md`. Grammar fields and evidence
were meant to stay unchanged. You review the diff, once, and accept or list exact
findings.

1. Diff: compare the revised shard with the version you accepted (your review records
   its sha256; the previous file is in git history? no — use the field-level summary
   the meaning reviewer gives in `self_review` and the meaning-review-AA-BB.md file,
   and spot-check against your own round-1 notes). Confirm no grammar field (root,
   affix, morph, karaka, compound, sandhi, parts forms, evidence) changed except where
   a decision required it.
2. Lines: read each new line aloud with no card. It must parse on first reading,
   carry every word (slot check), add nothing, keep the forms (participle, passive,
   mood). Judge the rich words chosen ("upbearer", "infixed", "loosed", "houseless",
   "weigh alike", "deft", "trembling", "attend wholly upon", "the kūṭastha"): exact
   and clear, or straining? Say which.
3. Meaning layer: every card with a root, compound or preserved term has `meaning`
   in the schema's shape; each line's source and locus are real (open a sample of 10
   loci); categories are honest (§6.3: a translator's view is reception, not
   nirvacana; the site's own reading is synthesis).
4. Forks: every fork has `words` and `display`; displays are true to the construals;
   open/closed matches the reason class.
5. Public text: no pipeline vocabulary in any public field (policy row, lead, owner,
   gate, shard, producer, reviewer, fallback, F-numbers, internal § numbers).
6. Run from the repository root:
   `python3 scripts/build_gita_chapter_reader.py 12 --check-only --allow-unreviewed`
   and `node scripts/validate_gita_slots.js`; nothing may name your verses except the
   stale-review line.

Output: rewrite your `independent-review-AA-BB.json` in place: `producer_sha256` =
the revised file's sha256, `review_round` + 1, a `phase2` object {lines_judgement per
verse, rich_word_judgements, meaning_sample_loci_ok, forks_ok, public_text_ok,
findings: [...]}, `complete: true` and `verdict: "accept"` only if no severity-1
finding exists (S1 = wrong grammar, a dropped/added meaning, a form change, a line
that does not parse, a false source). Do not edit the producer file. Report in under
15 lines.
