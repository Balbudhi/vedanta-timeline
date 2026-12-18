# Finding local sources

Start here when asked to find a text, thinker, or tradition. The timeline project
uses both its repository corpus and larger local research collections. These are
integrated through the indexes below; not every research file belongs in the
public repository or website.

The [current shared typed-text catalogue](../../prakriya/research/recovery-v1/typed-databases-20261002/typed-source-catalogue.tsv)
and [access recipes](../../prakriya/research/recovery-v1/typed-databases-20261002/README.md)
locate the recent Sanskrit Library, Hyderabad/CIIL, DCS, HANSEL, Pramāṇa NLP and
DiPAL text bodies on this computer. Consult
[the missing/qualification status](../../prakriya/docs/research/LIBRARY_COMPLETENESS_20261002.md)
before calling acquisition exhaustive or treating a candidate as a clean witness.

The two corpus owners are the public `vedanta-timeline` repository and its private
`parishishta` companion. Admitted public witnesses remain in `data/sources/`;
restricted primary editions, secondary scholarship, mixed collections and private
research live in Parishishta. Source role and permission to publish are separate.
The [private collection index](/Users/eeshan/Dev/parishishta/materials/collections/README.md)
locates the formerly loose collections. Existing author folders and topic indexes
remain in Parishishta; grammar remains owned by Prakriya.

Paths below assume the checkouts in `/Users/eeshan/Dev`. Old collection paths remain
compatibility symlinks for existing manifests and jobs; use canonical paths for new
work. On another computer, locate the companion checkout or report local holdings
unavailable. A missing directory or Git LFS pointer is not readable source content.

## Collections by subject

| Subject and search spellings | Start here | Find individual files |
|---|---|---|
| Kabīr / Kabir / कबीर / ਕਬੀਰ, Loī / Loi, Bījak / Bijak, Granthāvalī, Rāmānand, Taqī, Kabir Panth | [Texts, scope and registers](../data/sources/hindi/bhakti/kabir/PROVENANCE.md) | [Selected readings](../data/sources/hindi/bhakti/kabir/readings.md), [private archive](../../parishishta/materials/collections/bhakti/kabir/README.md), [dates and survey pages](../../parishishta/materials/research/kabir-dates-2026-12-18/README.md) |
| Sāṅkhya / Sāṃkhya / Sankhya / Samkhya; Kapila, Īśvarakṛṣṇa, Aniruddha, Hariharānanda Āraṇya | [Author/work index](/Users/eeshan/Dev/parishishta/materials/collections/samkhya/README.md) | Public GRETIL/SARIT texts by thinker in `data/sources/sanskrit/samkhya/<thinker>/`; [source files](/Users/eeshan/Dev/parishishta/materials/collections/samkhya/SOURCES.md), [later acquisitions](/Users/eeshan/Dev/parishishta/materials/collections/samkhya/SUPPLEMENT.md), [timeline coverage](/Users/eeshan/Dev/parishishta/materials/collections/samkhya/timeline-coverage.json) |
| Nyāya / Nyaya / Navya-Nyāya; Vaiśeṣika / Vaisesika / Vaisheshika; Gautama / Akṣapāda, Kaṇāda | [Author/work index](/Users/eeshan/Dev/parishishta/materials/collections/nyaya-vaisesika/README.md) | Public GRETIL/SARIT texts by thinker in `data/sources/sanskrit/{nyaya,vaisesika}/<thinker>/`; [source files](/Users/eeshan/Dev/parishishta/materials/collections/nyaya-vaisesika/SOURCES.md), [timeline coverage](/Users/eeshan/Dev/parishishta/materials/collections/nyaya-vaisesika/timeline-coverage.json) |
| Vijñānabhikṣu / Vijnanabhiksu / Vijnanabhikshu; Bhāva-Gaṇeśa; Avibhāgādvaita | [Works and tradition](/Users/eeshan/Dev/parishishta/materials/collections/vijnanabhiksu/README.md) | [Source files](/Users/eeshan/Dev/parishishta/materials/collections/vijnanabhiksu/SOURCES.md), [timeline coverage](/Users/eeshan/Dev/parishishta/materials/collections/vijnanabhiksu/timeline-coverage.json); public texts in [data/sources/sanskrit/vijnanabhiksu/](../data/sources/sanskrit/vijnanabhiksu/), including the reviewed Vijñānāmṛtabhāṣya ([vijnanamrtabhasya/](../data/sources/sanskrit/vijnanabhiksu/vijnanamrtabhasya/README.md)) |
| Rāmāyaṇa / Ramayana, Rāma, Sītā; Mahābhārata / Mahabharata, Harivaṃśa; Purāṇas | [Itihāsa guide](../data/sources/sanskrit/itihasa/README.md), [private Rāmāyaṇa collection](/Users/eeshan/Dev/parishishta/materials/collections/ramayana/README.md) | Public: Vālmīki (critical edition, vulgate, recensions) in `data/sources/sanskrit/itihasa/ramayana/valmiki/`, the whole Pune Mahābhārata in `data/sources/sanskrit/itihasa/mahabharata/`, Purāṇas in `data/sources/sanskrit/purana/<name>/`, Rāma kāvya in `data/sources/sanskrit/kavya/<poet>/`. Traditional Vālmīki commentaries (OCR plus scans; each folder's PROVENANCE.md lists edition, kāṇḍas and commentaries) in `data/sources/_unverified_ocr/sanskrit/itihasa/ramayana/`. Govindarāja, Maheśvaratīrtha, Rāmānujīya and Taniślokī are in `commentaries_govindaraja_mahesvaratirtha/`; Govindarāja's Uttarakāṇḍa is in `govindaraja_kumbakonam/`. The Tilaka is in `tilaka/` and in `tilaka_hemacandra_calcutta/`; the Tilaka, Śiromaṇi and Bhūṣaṇa together are in `tilaka_siromani_bhusana_gujarati_press/`. Tryambaka's Dharmākūta is in `dharmakuta_tryambaka/`. A typed Amṛtakataka (Mādhava Yogin), Bāla and Ayodhyā-1, is in `data/sources/sanskrit/itihasa/ramayana/madhava_yogin_amrtakataka/`. Private: Jain Rāma texts. Preserve each edition's numbering. |
| German philosophy; Hegel and Nietzsche | [Work index](/Users/eeshan/Dev/parishishta/materials/collections/german-philosophy/README.md) | [Provider terms and provenance](/Users/eeshan/Dev/parishishta/materials/collections/german-philosophy/SOURCES.md); private provider editions remain distinct from the public German mirror. |
| Vedānta polemics | [Local inventory](/Users/eeshan/Dev/parishishta/materials/collections/vedanta-polemics/metadata/local-source-inventory.json) | [Source batch](/Users/eeshan/Dev/parishishta/materials/collections/vedanta-polemics/article-followup/source-batch.json); these are research holdings, not automatic public admissions. |
| Dharmaśāstra / Dharmashastra, Manu, Yājñavalkya, Parāśara, dharmasūtras; Arthaśāstra, Kauṭilya | `data/sources/sanskrit/dharmasastra/`, `data/sources/sanskrit/arthasastra/kautilya/` | Mūla texts from GRETIL; early translations (Jones 1794, Bühler 1886) under `_unverified_ocr/sanskrit/dharmasastra/manu/translations/`; commentary excerpts from restricted providers in Parishishta `collections/dharmasastra/`. |
| Western philosophy: Greek (Heraclitus, Plato, Aristotle, Plutarch, Simplicius, Clement, Hippolytus, Cyril), Latin (Seneca, Censorinus, Leo I, Anquetil-Duperron), German (Hegel, Kant, Schopenhauer, Nietzsche, Trendelenburg, Humboldt, Luther), Danish (Kierkegaard) | `data/sources/{greek,latin,german,danish}/<thinker>/` | Open TEI corpora (Perseus, First1KGreek), zeno.org, SKS (CC0); raw OCR under `data/sources/_unverified_ocr/`. Provider editions with restricted terms stay in the private [German philosophy collection](/Users/eeshan/Dev/parishishta/materials/collections/german-philosophy/README.md). |
| Other traditions, including Vedānta, Mīmāṃsā, Śaiva, Śākta, Buddhist and Jaina | [Thinker records](../data/thinkers/), [primary corpus](../data/sources/) | [Source ledger](../data/editorial/source_ledger.json), [acquisition candidates](../data/editorial/source_candidates.json), [citation index](../data/citation_index.json) |
| Modern scholarship and secondary literature | [Private research library](/Users/eeshan/Dev/parishishta/materials/) | Author/work directories hold scholarship and restricted editions; consult their provenance. Collections and private research have their own indexes. |
| Milton H. Erickson; hypnosis, teaching tales, Haley, Rosen | [Private Erickson library](/Users/eeshan/Dev/parishishta/materials/collections/milton-erickson/README.md) | [Agent reading key](/Users/eeshan/Dev/parishishta/materials/collections/milton-erickson/AGENT_GUIDE.md): local search/read commands, chapter addresses, edition overlap, OCR limits and source/editor distinctions. |
| Sanskrit grammar and derivation evidence | [Prakriya source-library guide](/Users/eeshan/Dev/prakriya/sources/README.md) | [Clean-witness manifest](/Users/eeshan/Dev/prakriya/sources/manifest/clean_witnesses.json), paired `primary/` and `raw/` witnesses. Use the texts, not the unfinished interpreter. |
| Owner's older Hindu-philosophy working notes | [Note collection](/Users/eeshan/Desktop/for-others-hinduism/) | [Pre-rewrite recovery guide](/Users/eeshan/Desktop/for-others-hinduism/drafts/recovered-pre-rewrite-2026-03-05/README.md); recovered `hindu-philosophy-unified`, `trika`, `forms` and `aurobindo` notes. The owner describes these as older, imperfect interpretations. Use them to understand questions; check Sanskrit and historical claims independently. Current files include documented later rewrites. |
| Earlier project research and interpretation | [Articles](../data/articles/source/), [research records](../internal/), [audits](../audit/) | Treat these as leads to named primary witnesses, not substitutes for those witnesses. |

## How to locate a passage

1. Look up the thinker and work in the relevant collection's `README.md`, then
   `SOURCES.md`. These resolve to actual text, XML, HTML, or scan paths, including
   files whose provider filenames are opaque IDs.
2. Read the linked provenance/quality record before using the text. Provider
   manifests retain edition, URL, hashes and retrieval coverage. `timeline-coverage.json`
   records leads and gaps; an author-level match does not prove every work is present.
3. Search the selected text and its surroundings. Retain distinctions between the
   root text, commentary, later notes, and translation. A PDF/OCR reading needs
   checking against the scan before quotation.
4. Only after checking local holdings, use [the database registry](SOURCE_DATABASE_REGISTRY.md)
   and [source discovery guide](SOURCE_DISCOVERY_GUIDE.md), plus recorded catalogue
   results, for additional acquisition. The guide distinguishes work identification
   (PANDiT), machine-readable text links (SETI), scans (NDLI and original providers),
   manuscripts (Gyan Bharatam/IFP/IGNCA/NGMCP) and theses (Shodhganga/IndCat). A historical
   `clean-on-disk` label without a resolvable file is not sufficient evidence.

For example, from the repository root:

```sh
# Locate named works across the three collection indexes.
rg -n -i 'aniruddha|harihar|gautama|kanada' \
  ../parishishta/materials/collections/samkhya/{README,SOURCES,SUPPLEMENT}.md \
  ../parishishta/materials/collections/nyaya-vaisesika/{README,SOURCES}.md \
  ../parishishta/materials/collections/vijnanabhiksu/{README,SOURCES}.md

# Look up another tradition's thinker and existing acquisition leads.
rg -n -i 'jayanta|nyayamanjari|nyāyamañjarī' \
  data/thinkers data/editorial/source_candidates.json docs/PRIMARY_SOURCE_INVENTORY.md
```

## Organization and evidence status

The tradition folders use `gretil/`, `sarit/`, `ebharati/` or `ebharati-paged/`,
`scans/`, and `existing/` (links to already-held files). Their `*-manifest.json`
files describe provenance; `validation.json` records retrieval/integrity checks.
Alternate editions and provider duplicates are retained. Download counts are not
counts of independent authors or complete works.

These collections are **discoverable research holdings**, not automatically
verified public citation sources. OCR, partial editions, multilingual books,
title collisions and inaccessible works remain labelled. Some `existing/` entries
are symlinks: keep their targets when moving a collection.

On 2026-12-01 the source texts gathered by the Hegel–Nietzsche–Indic study and the Rāmāyaṇa collection were filed by tradition and thinker: public-domain or openly licensed primary texts in `data/sources/<language>/<tradition>/<thinker>/` (raw OCR in `_unverified_ocr/` with the same layout), (owner rule, same day) every traditional Indic text in this corpus even when its scan or digitization is restricted, secondary scholarship in Parishishta author folders. Old research paths are symlinks to the new files; each destination `PROVENANCE.md` records origin, licence note and hash. These are working witnesses, not admitted citations.

When adding a collection, add its subject aliases, location and index links to
this table. Update the collection's author/work and provenance indexes in the same
change. Preserve acquisition status separately from publication verification.

## External discovery and automation

The expanded [cross-project database audit](SOURCE_DATABASE_AUDIT_2026_09_30.md)
adds actual institutional text captures, source maps and a shared cleaning queue.
The complete acquisition evidence is at
[/Users/eeshan/Dev/prakriya/corpus/acquisition-20260930/](/Users/eeshan/Dev/prakriya/corpus/acquisition-20260930/README.md).
Research text files are at
[/Users/eeshan/Dev/parishishta/materials/collections/sanskrit-discovery/comprehensive-2026-09-30/](/Users/eeshan/Dev/parishishta/materials/collections/sanskrit-discovery/comprehensive-2026-09-30/).
They are unproofread candidates; explicit item checks precede public use.

For actual newly located Sanskrit text candidates, start with the
[September 30 database comparison](../audit/institutional-sources-2026-09-30/FINDINGS.md).
It records grammar/philosophy gains and duplicates against current holdings.
Selected research captures are at
[/Users/eeshan/Dev/parishishta/materials/collections/sanskrit-discovery/2026-09-30/](/Users/eeshan/Dev/parishishta/materials/collections/sanskrit-discovery/2026-09-30/),
with provider metadata and hashes; they are not admitted or proofread witnesses.

The [2026-09-26 provider assessment](../audit/source-discovery-2026-09-26/README.md)
records tested routes, failures and new leads. Its PANDiT/SETI snapshot inspection
is metadata research, not an acquired Sanskrit corpus. For reproducible metadata
access, start with the [automation guidance](SOURCE_DISCOVERY_GUIDE.md#fit-this-into-the-agentic-research-system).
No production connector or scheduled crawler was installed by that assessment.

For quotation/translation recovery beyond Sanskrit, reuse the
[Tibetan/Chinese archive guide](../audit/tibetan-chinese-recovery-2026-09-16/ARCHIVES.md)
and its linked results. A provider omitted from the registry may still have been
used in an earlier audit; search those records before repeating acquisition.
