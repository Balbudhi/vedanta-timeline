# Phase 2 — applying the meaning review (lead decisions, 2026-11-08)

Each meaning reviewer now applies its accepted proposals to its producer shard. The
lead's consolidated decisions below override any proposal in a meaning-review file
where they differ. Term policy is now version `2-ch12-meaning`
(`data/glossary/term_policy.json`; read the changelog entry).

## Cross-shard decisions (binding)

1. **upa-√ās**: "attend upon" (12.2, 12.6); **pari-upa-√ās**: "attend wholly upon"
   (12.1, 12.3, 12.20). term `{upasana, attend-upon}`.
2. **atha + indicative protasis**: "If …, then …" in 12.9, 12.10, 12.11 (AP90 cites Bg
   12.9 and 12.11 for atha = if). The echo-question device is retired. 12.11: "If you
   are unable to do even this, leaning on my yoga, then, with self reined in, make the
   relinquishment of the fruit of all actions."
3. **yatātman**: "with self reined in" / "whose self is reined in" (12.11, 12.14).
4. **duḥkha paired with sukha**: "pleasure and pain" / "pain and pleasure" (12.13 and
   12.18); term `{duhkha, pain}`. 12.5 adverb stays "with hardship".
5. **kūṭastha**: preserved, "the kūṭastha", glossaryKey `kutastha`, term
   `{kutastha, system}`; all five readings on the card's `meaning`.
6. **12.1** "the wisest in yoga"; **12.4** "in the weal of all beings" (term `{hita,
   weal}`); **12.5** "by those who have bodies"; **12.2** upetāḥ "endowed with" (keeps
   "possessed of" for the possessive suffix in bhaktimān).
7. **12.6** "laying down all actions in me" (term `{samnyasa, laying-down-in}`),
   "with an undivided yoga" (term `{ananya, undivided}`), "attend upon me".
8. **12.7** samuddhartā "their upbearer" — a recorded Joycean formation (attested verb
   "upbear", Webster; the agent noun is ours), owner's gate. Line: "I become, before
   long, their upbearer out of the ocean of death-saṃsāra, O son of Pṛthā — of those
   whose awareness is lodged in me."
9. **12.8** "Henceforth you will dwell in me alone"; **12.9** "steadily".
10. **12.12** "is distinguished" kept, with the comma; term `{visisyate, distinguished}`.
11. **12.13–12.15**: "Toward all beings bearing no dveṣa, friendly and indeed
    compassionate …"; niścaya "determination"; arpita "infixed" (rich; plain "fixed"
    recorded for the owner); mukta "loosed" (rich; plain "freed" recorded); ud-√vij with
    the ablative "shrink from" (term `{udvega, shrink-from}`), the noun udvega
    "agitation" (term `{udvega, agitation}`); āśrita "leaning on"; "Content, ever a
    yogī" with the satatam attachment as a fork.
12. **12.16–12.20**: dakṣa "deft"; gatavyatha "his trembling gone"; aniketa
    "houseless"; tulya "weigh alike"; yena kena cit "with anything at all"; 12.20
    "this nectar true to dharma, as declared" (term `{amrta, nectar}`; dharmya "true to
    dharma"); dveṣa verb "bears no dveṣa".
13. Anything a meaning review proposed that is not listed here and does not touch a
    policy row: apply it if it is in your accepted revised line.
14. Proposals touching other readers (ch5 5.21 akṣaya, 5.25 weal, 5.2 viśiṣyate, 5.3
    dveṣa, 2.57 śubha, 2.61 matparaḥ) are NOT applied now; list them in
    `cross_reader_sweep` in the shard for task G1.5.

## What to change in the producer shard

For every verse in your range:

- `english` (the slotted line), `sense`, `grammar` texts, and every card's `gloss`,
  `parts[].gloss`, `term` (new sense names), `glossaryKey` as the decisions require.
- `wording` on every content word: `plain` and `rich` candidates (each with the
  headword's own definition and locus from `lookup.py define`), `chosen`, `why`; a
  Joycean formation keeps the full record (parts, sources, relation, paraphrase,
  why no attested word).
- **`meaning`** on every card with a root or a compound and every preserved term, in
  the exact shape of `docs/GITA_CARD_MEANING_SCHEMA.md`: the root image; lines by
  category (lexical, nirvacana, commentator, usage, reception, synthesis) drawn from
  your dossiers, each with who and locus; the rendering, why, and alternatives a
  reader will meet. Reception lines name a translator with at most a few words of
  quotation.
- **forks**: add `words` (card indices) and `display` (one or two reader-facing
  sentences) to every fork; update forks the decisions resolve or reopen (e.g. ananya
  now resolved, satatam attachment in 12.14 new).
- **Public text**: rewrite every `note`, `gloss`, `meaning.*`, `forks[].display`,
  `sense` and `grammar` text for a reader of the site. No pipeline vocabulary: no
  "policy row", "term_policy", "lead", "owner", "gate", "shard", "producer",
  "reviewer", "fallback", "F12", internal § numbers. Say what the word means and why
  it is rendered so.
- Keep all grammar fields and evidence unless a decision changes them; deviations
  (private) updated to the new lines; `policy_version` = "2-ch12-meaning";
  `self_review` appended.

Then run, from `/Users/eeshan/Dev/vedanta-timeline`:
`python3 scripts/build_gita_chapter_reader.py 12 --check-only --allow-unreviewed 2>&1 | grep -E 'ERROR 12\.(A|B…)'`
for your verses, and `node scripts/check_gita_terms.js` once the chapter is rebuilt by
the lead. Fix everything that names your verses. Report the new sha256 and the final
five lines.
