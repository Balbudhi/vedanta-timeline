# Roster Curation Audit

**Question per entry:** *Does this figure belong?* — i.e. (A) did they **author written works**, and (B) are they a **Vedāntin or an intentional cross-tradition comparator** (writers, in-scope by design) as opposed to a **devotional/charismatic figure** whose teaching survives only because disciples recorded it?

**Scope of audit:** all 195 files in `data/thinkers/*.json`. Read-only. No data files were modified.

**Method:** for each file, inspected `school`, `engaged_works` (genre + ascription tier + ascription notes), `core_thesis`, and lineage fields. The vast majority are unambiguous authoring philosophers/commentators (`sutra-bhashya`, `tika`, `varttika`, `prakarana`, `monograph`, etc., `securely-authored`). The flagging below isolates only the figures whose corpus is **recorded talks / oral vacanas / disciple-compiled discourse** rather than authored treatises.

---

## 1. Summary — flagged candidates

### REMOVE candidates

| id | why | blast radius |
|---|---|---|
| `ramakrishna` | Wrote **nothing**. Entire `engaged_works` corpus = the *Gospel of Sri Ramakrishna* (3 vols), the Kathāmṛta recorded by "M." (Mahendranath Gupta). Charismatic/devotional, not a philosophical author. The `securely-authored` tier is mislabeled — it tags the *text* as secure, not Ramakrishna as its author. | `medhananda.json` `lineage_in:["ramakrishna","vivekananda"]`; 8 `cite://ramakrishna/...` loci in `primitive_graph.json`; 8 entries in `citation_index.json` (Gospel). No sub-school representative, no counter-edges. |

### BORDERLINE candidates (user call)

| id | why | blast radius |
|---|---|---|
| `the-mother` | Mixed. ~25 of 33 works are **recorded** (*Agenda*, *Questions & Answers* 1929–58, *Words of the Mother*, *New Words/Correspondences*) — disciple-transcribed talks. BUT she **did author** written texts: *Prayers and Meditations* (CWM Vol 1), *Words of Long Ago* (Vol 2), *Thoughts and Aphorisms* (Vol 10), *On Education* (Vol 12). Devotional-mystical register, not systematic philosophy, but not purely oral either. | 7 `cite://the-mother/...` loci in `primitive_graph.json`; cites in `citation_index.json`. No lineage edges in/out, no sub-school representative, no counter-edges. Lowest blast radius of the flagged set. |
| `basava` | Vīraśaiva movement-founder; corpus = *vacanas* (oral-poetic sayings), tier `school-ascribed`, genre `stotra`. Composed verse-sayings, did not author a darśana. Devotional/charismatic. | **Sub-school representative**: `sub_schools.json` "Vīraśaiva — Aniruddha-tradition" `representative_thinker_ids:["basava"]` — removing orphans that sub-school. `allama-prabhu.json` `lineage_out:["basava"]`. Counter-edges: `madhva.json` (refutes), `appayya.json` (refutes). 4 occurrences in `primitive_graph.json`. |
| `allama-prabhu` | Vīraśaiva Vacanakāra; corpus = ~1300 *vacanas*, genre `vacana`, tier `attributed`. Oral-poetic, not authored treatise. | Lowest of the Vīraśaiva pair: only `lineage_out:["basava"]` on its own side; 0 occurrences in `primitive_graph.json`; not a sub-school representative; no counter-edges. Safe to remove with minimal ripple. |
| `caitanya` | Authored exactly **one** short text — the *Śikṣāṣṭakam* (8 verses, `securely-authored`). All doctrine otherwise recorded by disciples (Rūpa, Sanātana, Jīva, Kṛṣṇadāsa Kavirāja's *Caitanya-Caritāmṛta*), genre `dialogue`, tier `school-ascribed`. Verse-composition-only + recorded. Founder figure, not a systematic author. | **Highest blast radius.** Sub-school representative (`sub_schools.json` "Gauḍīya (school-founding)"). `lineage_in:["madhva"]`, `lineage_out:["rupa-gosvami","sanatana-gosvami","jiva-gosvami"]` — and those three plus `kavi-karnapura`, `madhva` list `caitanya` in their lineage; `kesava-kasmiri.json` polemical edge (mutual). Dedicated article in `articles/manifest.json`. 22 occurrences in `primitive_graph.json`; many `citation_index.json` Śikṣāṣṭakam entries. Removing him would tear the Acintya-Bhedābheda spine. |
| `brahmananda-saraswati` | Modern Śaṅkarācārya of Jyotirmath; own thesis states "few formal treatises survive — corpus consists chiefly of **recorded discourses**" (genre `dialogue`, tier `traditionally-ascribed`). Revivalist/oral-transmission figure rather than author. | **Sub-school representative**: `sub_schools.json` "Modern Advaita revival" `representative_thinker_ids:["brahmananda-saraswati"]` — removing orphans it. 9 occurrences in `primitive_graph.json`. No lineage in/out on own side, no counter-edges. |

**Note on `vivekananda`:** authored a large monograph corpus (Raja/Karma/Jnana/Bhakti Yoga lectures he wrote/delivered as texts, 9 works `securely-authored`) — **KEEP**, not flagged. He is the other half of `medhananda`'s `lineage_in`, so even if `ramakrishna` is removed, `medhananda` keeps a valid lineage anchor.

---

## 2. Per-figure detail

### `ramakrishna` — REMOVE
- **Did they write?** No. Corpus is *Gospel of Sri Ramakrishna* vols 1–3 (`lecture-collection`), the disciple-recorded Kathāmṛta. He authored no text himself.
- **In scope?** No. School "Neo-Vedanta"; charismatic/devotional mystic, not a philosophical author in the manner of the rest of the roster.
- **Recommendation:** REMOVE — fails the "actually authored written works" criterion outright.
- **Cross-references that break:**
  - `medhananda.json` → `lineage_in:["ramakrishna","vivekananda"]` — drop `ramakrishna`, retain `vivekananda` (no orphan).
  - `primitive_graph.json` → 8 `citation_locus: cite://ramakrishna/gospel-of-sri-ramakrishna/1.4` entries.
  - `citation_index.json` → 8 Gospel entries.
  - Not a sub-school representative; no counter_thinker edges.

### `the-mother` — BORDERLINE
- **Did they write?** Partly. Authored: *Prayers and Meditations*, *Words of Long Ago*, *Thoughts and Aphorisms*, *On Education*. The bulk (*Agenda*, *Questions & Answers*, *Words of the Mother*) is transcribed conversation.
- **In scope?** Devotional/mystical Integral-Yoga register; not systematic philosophy, but she is a genuine author of some texts and the named co-founder of Aurobindo's school.
- **Recommendation:** BORDERLINE — user call. Defensible to keep on the strength of *Prayers and Meditations* / *On Education*; defensible to cut as predominantly a recorded-talk corpus.
- **Cross-references:** 7 `cite://the-mother/...` loci in `primitive_graph.json`; `citation_index.json` cites. No lineage edges, no sub-school representative, no counter-edges — lowest ripple.

### `basava` — BORDERLINE
- **Did they write?** No authored treatise; *vacanas* (oral sayings, `school-ascribed`).
- **In scope?** Vīraśaiva devotional movement-founder, not a darśana author.
- **Recommendation:** BORDERLINE/REMOVE — fails the authored-works test, but is a load-bearing node.
- **Cross-references:** sub-school representative ("Vīraśaiva — Aniruddha-tradition"); `allama-prabhu` lineage_out; refuted by `madhva` and `appayya`; 4 graph occurrences. Removing requires fixing the sub-school representative and two counter-edges.

### `allama-prabhu` — BORDERLINE
- **Did they write?** No; ~1300 *vacanas*, `attributed`.
- **In scope?** Vīraśaiva Vacanakāra, oral-poetic, not an authoring philosopher.
- **Recommendation:** BORDERLINE/REMOVE — same rationale as `basava`, lowest ripple of the two.
- **Cross-references:** only own `lineage_out:["basava"]`; 0 graph occurrences; not a representative; no counter-edges.

### `caitanya` — BORDERLINE
- **Did they write?** Verse-only: one *Śikṣāṣṭakam* (8 verses). Everything else recorded by disciples.
- **In scope?** Gauḍīya school-founder; devotional, but with one securely-authored text.
- **Recommendation:** BORDERLINE — leans KEEP on practical grounds (he authored a real text and is structurally central), even though by the strict criterion he is a charismatic founder.
- **Cross-references (largest):** Gauḍīya sub-school representative; `lineage_in:["madhva"]`, `lineage_out` to the three Gosvāmīs (who each cite him back); `kavi-karnapura`, `madhva` lineage; `kesava-kasmiri` polemical edge; dedicated article in `articles/manifest.json`; 22 graph occurrences + Śikṣāṣṭakam citation_index entries. Removal would cascade through Acintya-Bhedābheda.

### `brahmananda-saraswati` — BORDERLINE
- **Did they write?** Essentially no; "few formal treatises survive — corpus consists chiefly of recorded discourses" (`traditionally-ascribed`).
- **In scope?** Orthodox Advaita revivalist (Śaṅkarācārya of Jyotirmath); doctrinally in-tradition but an oral-transmission figure.
- **Recommendation:** BORDERLINE — user call; fails authored-works test but doctrinally Advaita.
- **Cross-references:** sub-school representative ("Modern Advaita revival") — would orphan that entry; 9 graph occurrences; no lineage edges on own side, no counter-edges.

---

## 3. Intentional comparators — KEEP (do not remove)

The corpus deliberately includes non-Vedāntic writers as cross-tradition comparators. All are authors and in-scope by design:

- **Buddhist** (logicians, Mādhyamaka, Yogācāra, Abhidharma, Pramāṇa): nagarjuna, aryadeva, buddhapalita, bhaviveka, candrakirti, jnanagarbha, santaraksita, kamalasila, santideva, atisha, asanga, vasubandhu, vasubandhu-abhidharma, sthiramati, dharmapala, dignaga, dharmakirti, dharmottara, jnanasrimitra, ratnakirti, sanghabhadra, buddhaghosa, lankavatara (text), maitreya-attributed.
- **Jaina:** kundakunda, umasvati, samantabhadra, siddhasena-divakara, akalanka, haribhadra, hemacandra, mallisena, yashovijaya.
- **Mīmāṃsā / Nyāya / Vaiśeṣika / Sāṅkhya / Yoga / Cārvāka:** jaimini, shabara, kumarila, prabhakara, parthasarathi, salikanatha, khandadeva, aksapada, vatsyayana, uddyotakara, jayanta-bhatta, bhasarvajna, udayana, gangesa, raghunatha-siromani, kanada, prashastapada, sridhara, isvara-krsna, gaudapada-sankhya, patanjali, vyasa-bhasya, bhojaraja, carvaka, bhartrhari.
- **Śaiva / Tantra / Pratyabhijñā:** abhinavagupta, somananda, utpaladeva, vasugupta, ksemaraja, jayaratha, bhatta-kallata, mahesvarananda, the tantra-text entries, lakulisha, kaundinya, sadyojyotis, bhatta-ramakantha, etc.
- **Western / modern:** kant, hegel, schopenhauer, nietzsche, spinoza, leibniz, husserl, heidegger, bergson, whitehead, freud, marx, adorno, foucault, derrida, deleuze, levinas, macherey, butler, melamed, prigogine, gebser, mcgilchrist, coomaraswamy, clooney.

These were **not** flagged and are **not** removal candidates.

**On the `works=0` stubs** (bergson, deleuze, derrida, foucault, leibniz, levinas, gebser, mcgilchrist, prigogine, anirban): these have empty `engaged_works` but are comparator/modern entries whose works are well-attested in reality — empty arrays are an ingestion-backlog artifact, not evidence of non-authorship. Not a curation problem; out of scope for this audit.
