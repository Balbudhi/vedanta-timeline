# Ātmabodha 18: source-resolution note for name 11

## Scope and status

This is bounded source research for the still-unresolved long expression in
Ātmabodha 18. It does not change `name-0011.json`, does not promote its
status, and does not itself constitute independent review.

Verse witness already held locally:

```text
देहेन्द्रियमनोबुद्धिप्रकृतिभ्यो विलक्षणम् ।
तद्वृत्तिसाक्षिणं विद्यादात्मानं राजवत्सदा ॥ १८ ॥
```

`internal/sanskrit_reviews/verified-pilot/witnesses/atmabodha-18.txt`,
Ātmabodha 18; SHA-256
`3897b0af2da1f37bd5931739a0d211081ff53b71758a0c9a988014c4305621ea`.

## Local-library result

No Ātmabodha text or traditional Ātmabodha commentary is present in
`/Users/eeshan/Dev/prakriya/sources/primary/` or `raw/`; a direct search for
the verse and for `देहेन्द्रियमनोबुद्धिप्रकृत्यादिभ्यः` returned no result.
The library is therefore evidence for the grammatical sources below, not a
local textual witness for the ṭīkā.

## Traditional-commentary lead: not admitted as evidence

A web-search result identified a Bhattacharya (1961) edition as an *Ātmabodha*
with a Padmapāda commentary and displayed a putative verse-18 expansion. That
result is **not admitted as evidence here**: it was neither acquired nor
rendered against the scan.

One direct acquisition attempt was made on 2026-08-31 at
`https://prajnaquest.fr/downloads/BookofDzyan/Sanskrit%20Hindu%20Texts/atmabodha_and_commentary_1961.pdf`.
It failed before download because TLS hostname verification reported that the
certificate did not match `prajnaquest.fr`. Certificate verification was not
bypassed. No local copy, page number, or quoted commentary text was therefore
created or relied on.

Consequently, neither of these readings is certified by a directly read
traditional commentary in this note:

1. **Coordinate/list reading:** *prakṛti* is an additional item after body,
   *indriya*, *manas*, and *buddhi*.
2. **Qualificational reading:** *prakṛti* specifies the nature(s) of the
   preceding members.

The verse's unsegmented surface plus the general compound rules do not by
themselves choose between those analyses or establish a precise Pāṇinian
subtype. The compound relation remains unresolved.

## Chinmayananda: authorial-intent evidence, not grammar authority

Both supplied files are byte-identical:

```text
c294c71eb3c524822d8dd3d4df9addf32906e109af1cd1932ce342e49d479a00
```

Rendered source checked:

`/Users/eeshan/Zotero/storage/4JAYBT2Q/Swami Chinmayananda - Atma - Bodha of Sri Adi Sankaracarya.pdf`, PDF p. 47 / printed p. 37; continuation PDF p. 48 / printed p. 38. The duplicate is `/Users/eeshan/Downloads/Atma - Bodha of Sri Adi Sankaracarya -- Swami Chinmayananda -- ( WeLib.org ).pdf`.

On printed p. 37, Chinmayananda renders the listed terms as body, senses,
mind, and intellect, and says that they “constitute the matter (Prakrti)”; the
continuation describes the Self as a witness and “never a participant.” This
is direct evidence of **his** intended English interpretation and of the
source of the name-11 footnote's surrounding exposition. It is not a
traditional Sanskrit grammatical authority and cannot select either compound
reading or establish a subtype.

## Derivation audit: only evidenced paths

All source paths below were read directly, with their paired raw witness named
where available. No interpreter, parser, generated table, or dictionary was
used.

| Member | Evidence that is supported | What remains withheld |
| --- | --- | --- |
| *buddhi* | Dhātupāṭha `बुधँ अवगमने`: `sources/primary/panini/dhatupatha/dhatupatha_upstream.txt`, lines 2960–2962; paired raw `sources/raw/panini/lexica/dhatupatha.json`, baseindex `01.0994`, gaṇa 1, P. Aṣṭādhyāyī 3.3.94 `स्त्रियां क्तिन्`: primary line 1051, paired raw `sutrapatha/ashtadhyayi.json` p. 3 n. 94. Thus √*budh* + feminine *kti(n)* is evidenced as the root/suffix path. | A complete rule-by-rule surface derivation from *budh* to *buddhi* was not reconstructed here. |
| *prakṛti* | Dhātupāṭha `डुकृञ् करणे`: primary lines 5009–5011; paired raw baseindex `08.0010`, gaṇa 8, U. The same Aṣṭādhyāyī 3.3.94 supports *kti(n)*. Thus `pra-` + √*kṛ* + feminine *kti(n)* is an evidenced root/suffix path. | A complete rule-by-rule surface derivation, including every phonological operation, was not reconstructed here. |
| *deha* | Dhātupāṭha has `दिहँ उपचये`: primary lines 3491–3493; paired raw baseindex `02.0005`, gaṇa 2, U. | No consulted grammatical text supplied an affix/rule path that derives this lexical *deha* from √*dih*. Do not represent a complete derivation. |
| *vi-lakṣaṇa* | Dhātupāṭha has `लक्षँ दर्शनाङ्कनयोः`: primary lines 5240–5242; paired raw baseindex `10.0006`, gaṇa 10, U. | No consulted grammatical text supplied a full derivation of lexical *lakṣaṇa* (and hence *vi-lakṣaṇa*) from this root. Aṣṭādhyāyī 3.3.115 `ल्युट् च` is a general available rule, not proof that it is the suffix of this word; it must not be assigned here without a direct derivation witness. |

## Resolution for integration

Keep *indriya*, *manas*, *buddhi*, and *prakṛti* as glossary-linked Sanskrit
terms. Do not add a coordinate/list claim, a qualificational claim, or a strict
compound subtype until a traditional commentary is acquired and visually
checked. Keep *deha* and *vi-lakṣaṇa* derivations explicitly withheld; describe
*buddhi* and *prakṛti* only to the root-plus-*kti* scope documented above.

**Result: no directly read traditional commentary currently resolves the
semantic grouping or precise compound classification; both remain explicitly
withheld.**

**One decisive next step:** acquire a rights-clear or institutionally accessible
copy of Bhattacharya's 1961 Padmapāda commentary, render its verse-18 page, and
then compare the exact prose expansion with the two readings above.
