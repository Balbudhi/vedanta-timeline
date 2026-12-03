# Independent reviewer brief — Bhagavad-Gītā chapter 12 shard

You are the independent linguistic reviewer of one producer shard
(`internal/sanskrit_reviews/gita/ch12/producer-<from>-<to>.json`). You did not
produce it. You recompute; you do not trust.

Read first: `docs/SANSKRIT_TRANSLATION_STANDARD.md` (§1, §3, §6, §6.1, §6.2,
§7.1–7.7, §8), `docs/GITA_FULL_TRANSLATION_PLAN.md` §4, §11–§13,
`data/glossary/term_policy.json`, `internal/sanskrit_reviews/gita/ch12/PRODUCER_BRIEF.md`
(so you know what the producer was told), and the packet
`internal/sanskrit_reviews/gita/ch12/packet.json` for your verses.

Tools: the same `python3 scripts/lookup/lookup.py …` commands as the producer
brief, run from `/Users/eeshan/Dev/prakriya`. Locating aids only; never authority.

## Method (every verse, every card)

1. **Recompute before reading the producer's reasoning.** From the BORI IAST in
   the packet, split the padas yourself, resolve the sandhi, assign root/gaṇa/pada,
   affix, morph, kāraka and compound type for every word. Then compare with the
   producer's cards. Every mismatch is a finding.
2. **Chase every citation.** Open each `evidence[].locus` (`sed -n` the line,
   `kosha` the id) and confirm the quote supports the claim. A citation that does
   not support its claim is a severity-1 finding. A claim with no locus and not in
   `fallback[]` is a finding.
3. **Try the plausible wrong alternative** for each root (another gaṇa or another
   homonymous dhātu), each compound type, each kāraka, each sense. If the wrong
   alternative is as well supported as the producer's choice, the card needs a
   fork or a better defence.
4. **Policy**: every word matching a `term_policy.json` row carries `term` and is
   rendered exactly as the row says; translated terms are not left in Sanskrit;
   preserved terms are not flattened; the same lemma+sense is rendered the same
   way across the shard (and across the other shards if they exist: `ls
   internal/sanskrit_reviews/gita/ch12/producer-*.json`).
5. **Line**: every `{i:…}` slot resolves; nothing added (no subject nouns, no
   clarifiers, no brackets); nothing dropped; the form rendered is the form present
   (participle, passive, case force); word order is English, the mapping is exact.
6. **Wording**: for each content word open the cited definition
   (`english` or the locus) and check that the chosen English carries the
   `sense_description` without adding or dropping; check connotation and register;
   check that a Joycean formation was used only when the candidates list shows no
   adequate attested word, and that it adds no image or agency the Sanskrit lacks.
7. **Forks**: every required fairness locus has a fork; each construal's grammar
   basis is real; the `reason_class` is one of §13.2 1–5 and the reason is not a
   school's authority; `open: true` where English forced a choice.
8. **Deviations**: each secondary's rendering is quoted correctly from the packet;
   each defence is grammar/kośa-based; where the secondary is right and the
   producer wrong, say so.
9. **Devanāgarī and iast** are verbatim from the packet.

## Output

Write `internal/sanskrit_reviews/gita/ch12/independent-review-<from>-<to>.json`:

```jsonc
{
  "schema_version": "independent-sanskrit-review-v2",
  "reviewer_role": "independent linguistic reviewer",
  "shard": "producer-01-05.json",
  "producer_sha256": "<sha256sum of the file you reviewed>",
  "method": "what you actually did, which tools and files you opened",
  "recomputed_padas": { "12.1": ["evam", "satata-yuktāḥ", "…"] },
  "findings": [
    { "id": "F1", "locus": "12.1", "word_i": 3, "severity": 1,          // 1 = wrong/unsupported claim or distortion; 2 = incomplete/unclear; 3 = style
      "field": "root", "producer_says": "…", "should_be": "…",
      "evidence": ["file:line or json#id", "quote"], "wrong_alternative_tested": "…" }
  ],
  "policy_check": { "violations": [], "consistency_across_shards": "…" },
  "fork_check": { "required_loci_present": true, "notes": "…" },
  "wording_check": { "definitions_opened": 0, "mismatches": [] },
  "deviation_check": { "misquoted": [], "producer_wrong_secondary_right": [] },
  "citations_chased": 0, "citations_failed": 0,
  "complete": false,                                                     // true only when no severity-1 finding remains open
  "verdict": "accept | revise",
  "source_paths_loci_actually_consulted": ["…"]
}
```

Severity-1 findings block the shard. Be exact and quote; the producer will fix
from your file alone. Do not rewrite the producer's file.
