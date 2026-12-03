# Producer brief — Bhagavad-Gītā chapter 12, word by word (pilot)

You are producing the word-by-word data for a shard of chapter 12 for the public
reader at `gita/ch12/`. Read, in this order, before writing anything:

1. `docs/SANSKRIT_TRANSLATION_STANDARD.md` — all of it, especially §1, §3, §6, §6.1,
   §6.2, §7.1–7.7, §8.
2. `docs/GITA_FULL_TRANSLATION_PLAN.md` §4 (term rule), §6 (English discovery),
   §11 (kind of translation), §12 (secondaries: inspiration for form, never
   authority), §13 (forks and fairness).
3. `data/glossary/term_policy.json` — every row is binding; a word whose stem or
   part matches a row MUST carry `term: {lemma, sense}` and MUST be rendered as the
   row says. If you believe a row is wrong, obey it and write your objection in
   `policy_objections[]`; the lead decides.
4. `internal/sanskrit_reviews/gita/ch12/packet.json` — your verses: BORI mūla,
   Devanāgarī, Śaṅkara/Rāmānuja/Madhva and the gita/gita Sanskrit commentaries
   (Śrīdhara, Madhusūdana, Nīlakaṇṭha, Abhinavagupta, Vedānta Deśika, Jayatīrtha,
   Vallabha…) as evidence, five English secondaries per verse, and the Besant–Das
   and Roy chapter texts.
5. Format models: `gita/ch5/verses.js` (mūla-only chapter; the closest template)
   and `gita/sthitaprajna/verses.js`. These are older and contain mistakes
   (e.g. roots without gaṇa/pada); do better than them, do not copy them.

## The owner's standing instruction

"Don't blindly follow any of these guys. They're making mistakes. Everything should
be grounded in the Sanskrit, in the tradition, in your ability to make it as
accurate as possible … as accurate and as poetic as possible." The commentators are
evidence that a construal is attested and how the tradition read it; the English
secondaries show how a rendering can look. Neither decides a card. Grammar and the
kośas decide; where they underdetermine, §13 applies.

## Tools (deterministic locating aids; they never decide)

All run from `/Users/eeshan/Dev/prakriya`:

```
python3 scripts/lookup/lookup.py sutra 3.3.18           # Aṣṭādhyāyī line + Kāśikā + SK/LSK loci
python3 scripts/lookup/lookup.py dhatu yuj               # gaṇa, pada, artha, Dhātupāṭha loci
python3 scripts/lookup/lookup.py kosha bhakti --dict mw,ap90[,skd,vcp,pw]   # Cologne dictionaries
python3 scripts/lookup/lookup.py amara yoga              # Amarakośa lines
python3 scripts/lookup/lookup.py unadi "क्षर"             # Uṇādi-sūtras with vṛtti (grep)
python3 scripts/lookup/lookup.py linga "भक्ति"            # Liṅgānuśāsana (grep)
python3 scripts/lookup/lookup.py gita 12.7               # all witnesses on a verse (same as the packet)
python3 scripts/lookup/lookup.py cheda "mayy āveśya mano ye"   # Vidyut split: weak, a hint only
python3 scripts/lookup/lookup.py english "steady, firm, not wavering" --limit 25 [--pos a]
```

`define WORD` prints the definitions of exactly that headword; a wording record's
`candidates[].definition` and `locus` MUST be the chosen headword's own entry
(from `define`), never a neighbouring headword's definition returned by `english`.
If `define` prints NO HEADWORD, the word is not attested in the stack and may be
used only as a recorded Joycean formation.

`english` searches 550k definitions (Webster 1913, GCIDE, WordNet 3.1) by sense
description and returns headwords with their definitions, tags ([obsolete],
[archaic], [rare]) and loci. Rarity is not a reason to reject a word.

Every grammatical claim on a card must either cite a locus the tools return (or a
file:line you read yourself in `/Users/eeshan/Dev/prakriya/sources/primary/` or the
vedanta witnesses) or be listed in the card's `fallback[]` with the claim stated
plainly. Do not cite what you did not open. A root must carry gaṇa and pada from
the Dhātupāṭha (`dhatu`), and the kṛt/taddhita/sup/tiṅ affix must be named with
its sūtra where one applies (3.1.x–3.4.x for tiṅ and kṛt, 4.1.2 for sup, 4.x/5.x
for taddhita, 2.1–2.2 for compounds, 6.1 for sandhi). Cite the Kāśikā only from the
`kashika` locus the `sutra` tool returns for THAT sūtra (it is the vṛtti's own
line); do not cite neighbouring lines as "also". Quote a clean-library line exactly
as it reads; if the reading looks corrupt, quote it as witnessed and flag it.

## What to produce

One JSON file `internal/sanskrit_reviews/gita/ch12/producer-<from>-<to>.json`
(two-digit verse numbers, e.g. `producer-01-05.json`) with this shape:

```jsonc
{
  "schema_version": "gita-producer-v1",
  "chapter": 12, "range": "1-5",
  "packet_path": "internal/sanskrit_reviews/gita/ch12/packet.json",
  "policy_version": "1-ch12-pilot",
  "verses": [
    {
      "locus": "12.1", "speaker": "arjuna", "meter": "anuṣṭubh",
      "iast": "<verbatim from packet.verses[].iast>",
      "devanagari": "<verbatim from packet.verses[].devanagari>",
      "sense": "One plain paragraph: what the verse says, in the register of the sthitaprajña reader's `sense`. No interpretation beyond the words.",
      "english": "{0:…} {1:…} …",          // the literal slotted line; every word index used; nothing added (§7.3); no [brackets]
      "words": [ { /* card, see below */ } ],
      "grammar": { "karakaSummary": "…", "verbalModality": "…" },   // as in the sthitaprajña reader
      "forks": [ { "at": "akṣaram avyaktam", "construals": [ { "reading": "…", "grammar_basis": "…", "evidence": ["file:line", "…"], "traditions": ["Śaṅkara", "Rāmānuja"] } ], "followed": 0, "reason_class": 4, "reason": "…", "open": false } ],
      "deviations": [ { "secondary": "Gambhirananda", "their_rendering": "…", "ours": "…", "defence": "grammar/kośa-based, cite" } ],
      "secondaries_consulted": ["Gambhirananda", "Adidevananda", "Sivananda", "Sankaranarayan", "Purohit Swami", "Besant–Das 1905", "Roy/Aurobindo 1938"]
    }
  ],
  "policy_objections": [],
  "fallback_count": 0,
  "self_review": "What you re-read adversarially before handing off, and what you changed."
}
```

### The card (one per pada word, in source order, `i` contiguous from 0)

All fields of the standard §3 plus:

```jsonc
{
  "i": 0, "iast": "evam", "deva": "एवम्",
  "gloss": "thus",
  "parts": [ { "form": "evam", "gloss": "thus, in this way" } ],
  "stem": "evam", "root": null, "rootGloss": null,
  "affix": "— (nipāta; avyaya)", "morph": "indeclinable", "karaka": "— (adverbial, modifying paryupāsate)",
  "compound": null,
  "sandhi": "evam + satata- → evaṃ satata- (8.3.23 mo 'nusvāraḥ)",       // when the surface form is a sandhi product
  "glossaryKey": null, "translatable": true,
  "term": { "lemma": "yukta", "sense": "yoked" },                         // REQUIRED when any term_policy row matches
  "evidence": [ { "claim": "√yuj rudhādi 7U 'yoge'", "locus": "sources/raw/panini/lexica/dhatupatha.json#…", "quote": "युजिर् योगे" },
                { "claim": "kta after a dhātu in bhūta sense", "locus": "sources/primary/panini/ashtadhyayi/ashtadhyayi_collated_clean.txt:…", "quote": "…" } ],
  "fallback": [],                                                          // claims you could not locate: state them
  "wording": {                                                             // REQUIRED for every content word (not for particles, pronouns, names)
    "sense_description": "ever/continually yoked: joined and held to one object without break",
    "candidates": [ { "word": "yoked", "source": "gcide", "locus": "gcide-0.53/CIDE.Y", "definition": "…" }, { "word": "steadfast", "source": "webster1913", "locus": "…", "definition": "…", "rejected_because": "adds firmness-of-will the Sanskrit does not state" } ],
    "chosen": "yoked", "connotation": "harness image kept; neutral register",
    "joycean": null                                                        // or {"formation": "…", "parts": [...], "relation": "…", "paraphrase": "…", "why_no_attested_word": "…"}
  },
  "note": "optional, for the reader: the honest ambiguity or the tradition's reading, labelled"
}
```

Rules that the validators and the reviewer will enforce:

- `iast` tokens in order, sandhi resolved, reproduce the BORI saṃhitā exactly
  (nothing dropped, nothing invented). Compounds stay one word with `compound{}`;
  do not split a compound into separate cards. Speaker lines (`arjuna uvāca`) are
  NOT part of the verse `words[]`; they are rendered by the reader from `speaker`.
- Every `glossaryKey` must be a file in `data/glossary/` (check with `ls`). If a
  preserved term lacks a glossary file, use the key the policy names and list the
  missing file in `policy_objections[]`; the lead creates it.
- The `english` line follows §7: literal, participle as participle, passive as
  passive, no inserted subject nouns, no bracket inserts, the same lemma+sense
  always rendered the same way (the policy), distinct Sanskrit words distinct in
  English. Poetry comes from exact, well-chosen English words and word order, never
  from paraphrase. Supplied copulas are allowed and unslotted.
- Preserved terms appear in the line in IAST exactly as the policy's `iast`.
  Translated terms never appear in the line in Sanskrit.
- Forks: open one for every place where more than one construal is grammatically
  admissible (pada division, sandhi, case force, compound type, referent, sense,
  scope of negation). Resolve only by §13.2 reasons 1–5; never "because school X".
  Chapter-12 fairness loci that MUST carry a fork: 12.3–4 *akṣaram avyaktam* (and
  whether 12.3–4 is one sentence), 12.5 *avyaktāsakta-cetasām* and the adverbial
  *duḥkham*, 12.6 *ananyena yogena*, 12.10 *mat-karma-paramaḥ*, 12.11 *mad-yogam*,
  12.12 the ordering *jñāna → dhyāna → karma-phala-tyāga* and what *tyāga* is
  relinquishment of, 12.13 *nirmamaḥ*, 12.16 *udāsīnaḥ*, 12.19 *aniketaḥ*, 12.20
  *dharmyāmṛtam*. Add any others you find.
- Deviations: for every verse, compare the line with each of the five English
  secondaries in the packet and the Besant–Das word-glosses; record each
  significant difference with a grammar/kośa defence or correct yourself. Where a
  secondary's wording is better English for the same literal sense, you may adopt
  the word (record it in `wording.candidates` with the source).
- Before handing off, re-read your own file adversarially (every card: is the
  root right, does the gaṇa match the artha used here, is the kāraka tied to the
  actual verb, does the slot text equal the gloss's sense, is the policy applied),
  fix, then write `self_review`.

## Pacing

Work verse by verse. For each verse: (1) split the padas and resolve sandhi,
noting the sūtra; (2) build every card with `dhatu`, `sutra`, `kosha`; (3) decide
senses and forks against the commentators in the packet; (4) run `english` for
every content word and record the wording decision; (5) write the slotted line
and `sense`; (6) compare with the secondaries and record deviations. Then the
next verse. Write the file incrementally (valid JSON after each verse) so partial
work is never lost. Do not stop until every verse of your range is complete and
`python3 -c "import json;json.load(open('<your file>'))"` succeeds.
