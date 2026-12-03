# Meaning review brief — Bhagavad-Gītā chapter 12 (owner feedback round, 2026-11-08)

The owner read the built chapter and said: some words are not well translated;
they have traditional etymologies and meanings that are richer; look at what they
mean in context and in the traditions, what other translators render them as, and
whether they should be translated at all. He wants a richer, more accurate, more
literal, more *embodied* rendering of what the Sanskrit means, without losing
grammar or poetry and without becoming confusing or clunky. Meaning matters more
than beauty, but the line must not be hard to read. Nobody is followed blindly:
not the commentators, not the translators, not our own first draft.

The first round was reviewed for grammar and citation. It was **not** reviewed for
meaning, richness or readability. That is your job now.

## Read first

1. `docs/SANSKRIT_TRANSLATION_STANDARD.md` — especially §1, §6.2 (parallel
   derivations and traditional nirvacanas), §6.3 (intentional semantic activation
   and the Aurobindonian depth-reading: the six categories a card must keep
   apart), §7 (anti-distortion rules), §8 (preserve or translate).
2. `docs/GITA_FULL_TRANSLATION_PLAN.md` §4 (term rule: the three tests), §11–§13.
3. `data/glossary/term_policy.json` — the current renderings. A row is a decision,
   not a truth: you may propose to change it, with the effect on every occurrence.
4. Your verses in `internal/sanskrit_reviews/gita/ch12/producer-AA-BB.json`
   (the accepted cards, lines, forks, wording records, deviations).
5. The evidence in `internal/sanskrit_reviews/gita/ch12/packet.json` for your
   verses: Śaṅkara, Rāmānuja, Madhva on disk; the `gita_gita_sanskrit`
   commentaries (Ānandagiri, Dhanapati, Śrīdhara, Madhusūdana, Nīlakaṇṭha,
   Abhinavagupta, Vedānta Deśika, Jayatīrtha, Puruṣottama, Vallabha, Madhva's
   other text, Rāmānuja's other text); the English secondaries per verse
   (Adidevananda, Gambhirananda, Sivananda, Sankaranarayan, Purohit Swami); the
   chapter texts of Besant–Das 1905 (word-for-word glosses) and Roy 1938 (the
   Aurobindo compilation); also
   `/Users/eeshan/Dev/prakriya/sources/raw/upstream_data/secondaries/sivananda_bgita_dls.txt`
   and, if present, `cwsa19_essays_on_the_gita.txt` in the same directory
   (Sri Aurobindo, *Essays on the Gita*; search it for each term and verse).
6. Precedent on the site: how `gita/ch5/verses.js`, `gita/sthitaprajna/verses.js`
   and `gita/kama/verses.js` render the same lemmas, and the Yoga-Vāsiṣṭha Dāma
   reader's `semantic_fields` (`gita/yogavasistha-dama/`) as a model of how a
   richer meaning layer is carried.

Tools (run from `/Users/eeshan/Dev/prakriya`): `python3 scripts/lookup/lookup.py
kosha WORD --dict mw,ap90,skd,vcp`, `amara`, `unadi`, `dhatu`, `sutra`, `gita
CH.V` (all witnesses), `define WORD` (an English headword's own definitions),
`english "sense description"` (reverse lookup). Grep the BORI text
(`/Users/eeshan/Dev/vedanta-timeline/data/sources/sanskrit/vedanta/bhagavadgita_mula_bori.txt`)
for every other occurrence of a lemma in the Gītā.

## What to do, for every verse in your range

### A. Every content word: a meaning dossier

For each content word (and each member of a compound that carries its own
meaning), record:

1. **Root and image** — the dhātu and its concrete image (what the body or the
   hand does: √ās *sit*, √yuj *yoke*, √viś *enter*, √sthā *stand*, √dhā *place*,
   √hṛ *carry*, √tyaj *leave*…), and the upasargas' force.
2. **Traditional nirvacana / etymology** — what the commentators on THIS verse
   say the word means and why (quote the gloss with its locus), what the Nirukta
   or the kośas give, any transmitted nirvacana. Keep §6.3's categories apart:
   formation, lexical sense, nirvacana, activation in this passage, later
   reception, site synthesis.
3. **Meaning here** — what the word does in this verse and argument, and its use
   elsewhere in the Gītā (cite verses).
4. **What others render** — each English secondary's rendering of this word, and
   Besant–Das's gloss, and Aurobindo's where he renders the verse or discusses
   the term.
5. **Preserve or translate** — apply the three tests (plan §4). Say whether it
   should stay Sanskrit, and why.
6. **Verdict** — `keep` (our rendering is the best; defend it against the
   alternatives), `revise` (give the better English and say what it gains), or
   `preserve` (keep IAST, glossary-linked). If the change concerns a term-policy
   row, it is a **policy proposal**: list every chapter-12 occurrence it changes.

Be honest about our own mistakes. Candidates the owner is likely to question
include (judge them, do not assume): "wait upon (on every side)" for
upa-√ās / pari-upa-√ās; "yoked"; "the most knowing in yoga"; "lodged";
"exclusive yoga alone"; "the one who lifts up out of"; "awareness" for cetas;
"the travail"; "with hardship"; "the everywhere-going"; "the unchanging" for
kūṭastha; "the indefinable"; "set / settle" for ā-√dhā / ni-√viś; "compose";
"the yoga of practice"; "is distinguished"; "bearing no dveṣa"; "without
'mine'"; "the same"; "forbearing"; "sitting apart"; "looking to nothing";
"relinquisher of all undertakings"; "the fair and the foul"; "content with
whatsoever"; "without abode"; "this deathless accordant with dharma"; "wait upon
on every side"; "bhaktas"; "dear".

### B. Every line

1. Read the current line aloud in your head. Is it clear, natural English? Where
   is it clunky, confusing, stiff, archaic without cause, or so literal that the
   meaning is lost? Where is it so smooth that the Sanskrit's image or grammar is
   lost?
2. Propose the revised line in slotted form (`{i:…}`), keeping every slot mapped
   to its word, nothing added (§7.3), the forms the Sanskrit has (§7.2), and
   your dossier verdicts. A supplied copula or a supplied English function word
   needed for grammar is allowed; content words are not.
3. Say what the revision gains and loses.

### C. The big differences from other translations

For each secondary (Roy/Aurobindo, Gambhirananda, Adidevananda, Sivananda,
Sankaranarayan, Purohit, Besant–Das): the significant differences between the
revised line and theirs. For each: who is right and why (grammar, kośa, Gītā
usage, commentator evidence). Where they are right, adopt it. Where we differ on
purpose, give the defence in two or three sentences a reader can follow.

## Output (phase 1: propose; do not edit the producer file)

Write two files:

- `internal/sanskrit_reviews/gita/ch12/meaning-review-AA-BB.json`:
  `{ "range": "…", "verses": [ { "locus", "current_line", "revised_line",
  "line_gains", "line_losses", "dossiers": [ { "i", "iast", "root_image",
  "nirvacana": [ {"source","locus","gloss"} ], "meaning_here", "gita_usage",
  "secondaries": {name: rendering}, "preserve_test", "current", "verdict",
  "proposed", "defence", "policy_row" } ], "differences": [ { "secondary",
  "theirs", "ours", "who_is_right", "defence" } ] } ], "policy_proposals": [ {
  "row", "sense", "current", "proposed", "occurrences": ["12.x[i]", …],
  "reason" } ], "notes_for_lead": [] }`
- `internal/sanskrit_reviews/gita/ch12/meaning-review-AA-BB.md`: the same,
  readable, for the owner: per verse the Sanskrit, the old line, the new line,
  then the important word decisions and the big differences, each with its
  defence. Plain English, short paragraphs.

You will be asked afterwards (phase 2) to apply the lead's consolidated decisions
to the producer file, so keep your proposals exact.

## Addendum (lead, after the owner's question on register): the rich candidate

The owner asked how well we use uncommon English words (as Sri Aurobindo's
renderings sometimes do) and the Joycean compounds of the Bhakti design. The
honest answer is: barely. Of 155 wording decisions only one chosen word is tagged
rare or archaic; of 4 "Joycean" records, 3 are the ordinary word "unmanifest" and
one is the calque "the everywhere-going". The producers chose the plainest word
and the reviewers pushed toward the most common one.

So, for every content word, give TWO candidates in the dossier:

- `plain`: the plainest exact English.
- `rich`: the richest exact English — a rare, archaic or literary attested word
  (verify with `lookup.py define WORD`; tags obsolete/archaic/rare are not
  disqualifying), or a compact fused formation (Joycean) where the Sanskrit is a
  compound or a root image no attested word carries. A formation must keep the
  Sanskrit's image and add none; record its parts, their sources, the relation
  and a plain paraphrase.

Then choose for the line: the rich candidate when it carries the meaning more
exactly AND reads clearly in the line; otherwise the plain one. Say which you
chose and why. Examples of what the engine already finds (illustrations, not
decisions): "pangless" (Webster, Byron) for *gatavyatha*; "houseless" for
*aniketa*; "expectant" as the base of a formation for *apekṣā*. Good formations
are short, transparent, and read as English ("mineless"? "I-less"? judge them);
bad ones are opaque calques ("summit-standing") or add an image.

Register model: Aurobindo's practice is a deliberate register — principles
capitalised (the Immutable, the Unmanifest), abstractions like "equality",
compound epithets — not rarity for its own sake. Record, per verse, whether the
line should adopt any of that register, and where it would mislead (his
renderings are exegesis; do not import his commentary into the line).
