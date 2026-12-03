# Discovering and integrating Sanskrit and Indian philosophy sources

Assessed 2026-09-26. Start with [local holdings](SOURCE_LOCATOR.md), then the
[provider registry](SOURCE_DATABASE_REGISTRY.md). Detailed observations, URLs,
access failures and reproducible metadata checks are in the
[dated assessment](../audit/source-discovery-2026-09-26/README.md).

**September 30 text-database follow-up:** read the
[actual findings](../audit/institutional-sources-2026-09-30/FINDINGS.md) before
new acquisition. It compares recently added text databases with current grammar
and philosophy holdings, including successful DiPAL/Pramāṇa NLP retrievals that
supersede the September 26 access-failure observations below. No production
connector or verified-witness promotion is implied.

This guide covers discovery and research intake. It does not certify new texts,
replace the [content policy](CONTENT_AND_SOURCE_STANDARD.md), or turn catalog
descriptions into public claims. “Tested” below means the stated operation was
observed, not that the whole provider or every work was checked.

## Choose a route by the question

| Research question | First route | What to retain |
|---|---|---|
| Do we already have the work? | SOURCE_LOCATOR and collection indexes | Actual path, coverage and witness status; check symlink targets |
| Which works/commentaries/manuscripts exist? | PANDiT full metadata; named descriptive catalogs | Entity ID, author role, relation, catalog reference, revision |
| Where is searchable Sanskrit text? | Existing GRETIL/SARIT/eBhāratī/etc. records; SETI; HANSEL | Direct provider, source edition/header, exact extent |
| Which scan or regional-language edition can we consult? | NDLI → original provider; Internet Archive; HathiTrust | Edition, language **and** script, volume, provider identifier |
| Is there an unpublished manuscript or another witness? | Gyan Bharatam; IFP; IGNCA; NGMCP | Institution, shelfmark, bundle/part, folio range, access restrictions |
| Was it edited or studied in a dissertation? | Shodhganga and IndCat | Researcher, university, thesis handle, contents and individual files |
| Where is a quotation or parallel passage? | Vātāyana/Pramāṇa NLP; direct Sanskrit corpus; existing Tibetan/Chinese archive workflow | Both passages and their edition/page/line evidence |
| Is a Sanskrit work preserved through another language? | Existing rKTs/BDRC/CBETA assessment | Translation identity and recension; never invent a Sanskrit reconstruction |

The readiness report's `primary_texts_not_in_public_corpus` is a **public-corpus
gap**, not proof that a source is absent from this computer. September tradition
collections already resolve some older acquisition gaps. Older
[acquisition pathways](ACQUISITION_PATHWAYS.md) are leads to recheck, including
their dates, prices, edition descriptions and quality claims.

## NDLI: broad discovery and provider routing

Entry: [Cultural Archives](https://www.ndl.gov.in/ndl_ch).
Its [metadata description](https://project.ndl.gov.in/products/metadata-standard/)
explains the aggregation role. It is different from the older **Digital Library
of India (DLI)**, which appears as one of its content providers.

1. Search a distinctive title, then author variants and a broader work-family
   term. Use IAST, plain Roman and source-script variants where appropriate.
2. Refine by provider, language, resource type and access restriction. A Sanskrit
   work can be in a book labeled English, Telugu or another language; inspect
   mixed-language books before excluding them.
3. Open the record. Preserve NDLI URL **and underlying provider ID**. Follow the
   actual resource and inspect its title page, contents and ending when acquired.
4. For an Internet Archive/HathiTrust result, use their documented metadata
   interfaces below. For DLI/World eBook Library, retain any login requirement.

**Tested:** `Sankhya` produced 489 records. DLI `393418`, a Telugu *Sankhya
Darsanam* lead, required login. DLI `196196` puts *Sankhya Sara* under
`Bhikshu, Vijnana`; the single-token `Vijnanabhikshu` query returned no result.
The Sanskrit *Sāṃkhyasāra* is already held locally. These are demonstrations of
alias/edition discovery, not 489 new works.

No current public search/export API contract was verified. NDLI's institutional
harvesting services describe feeding material **into** NDLI; they do not establish
an unrestricted API for us. Start with browser discovery and original-provider
APIs. A free account can unlock some content, but download and reuse conditions
remain item-specific. Do not make an account or purchase access as an incidental
step in a discovery batch.

## PANDiT: identify works and follow the scholarly record

Entry: [Search](https://panditproject.org/search). Filter by entity type and
project/discipline. Work, person, manuscript, extract and printed edition are
different entity types; do not flatten them into one list of “texts.”

**Tested example:** [work 90740](https://panditproject.org/entity/90740/work),
Prakāśānanda's *Vedāntasiddhāntamuktāvalī*, links commentaries, manuscripts,
extracts and editions. Follow a commentary to its author and a manuscript to its
holding institution, shelfmark, catalog and opening/closing extracts. A
cataloged complete manuscript is not a complete online transcription.

For unfamiliar works, begin with an already identified author/work and inspect
its neighboring commentary/edition records. Keep the new lead separately until
identity and relevance are reviewed. For example, the snapshot records
*Siddhāntadīpa* (91293), *Bālabodhinī* (94295) and *Bhāṣānuvāda* (94409) as
commentaries on 90740; this establishes catalog leads, not acquired texts.

For Vijñānabhikṣu, an exact `Vedantaloka` search of the snapshot misses separate
records titled “Āloka on” Kaivalya (91198), Muṇḍaka (91199), Praśna (91200) and
Taittirīya (91203). Inspect author IDs too: 85939 and 87962 share the name and
must not be automatically merged. Record 91194's title associates
Īśvaragītābhāṣya with Bhagavadgītā; preserve this as a catalog identity question,
not an automatic correction to our work records.

The browser's initial CAPTCHA was completed by the user; subsequent page access
worked in that session. Reuse the session. Clearance expiration and cross-process
reuse were not tested. A new challenge is a resumable access condition, not a
negative result. PANDiT offers CSV export in Search; prefer bounded exports or
the published snapshot below over repeatedly traversing thousands of pages.
Retain contributor, revision and [CC BY-NC-SA 4.0 attribution](https://panditproject.org/entity/132/info).

## Pāṇḍitya and SETI: the best tested automation starting point

[Pāṇḍitya](https://panditya.info/about) is an independent PANDiT-derived project;
[SETI](https://panditya.info/seti) maps work IDs to e-text locations. Its
[GitHub repository](https://github.com/tylergneill/panditya) supplies a complete
PANDiT metadata export and a smaller derived person/work graph. The graph omits
entity types, so use the **full export for manuscripts and editions**.

Both published metadata snapshots are dated **2025-11-07**. Treat them as a
cached starting point, not the live catalog. The raw SETI file's row counts also
differ from its summary webpage for some collections; retain the actual file
and hash used in a run. Missing SETI mappings do not establish missing texts.

The [documented API](https://panditya.info/api/docs) exposes these tested GET routes:

```sh
# Resolve known IDs to labels.
curl --fail --max-time 30 \
  'https://panditya.info/api/entities/labels?ids=90740,85817'

# Find text links for work IDs, in one request.
curl --fail --max-time 30 \
  'https://panditya.info/api/seti/by_work?ids=91201,89616'

# Find works mapped only to DiPAL within SETI's indexed population.
curl --fail --max-time 30 \
  'https://panditya.info/api/seti/by_collection/unique?collection=DiPAL%20DCV'
```

Observed: 91201 returned its GRETIL *Sāṃkhyasāra* link; 89616 was absent from
that response, and 90740 alone returned `{}`. The DiPAL query returned nine
mapped work IDs. “Unique” here is relative to SETI, **not our holdings or all
libraries**. Resolve each direct text link and its rights/extent before intake.

**Import traps verified over the whole downloaded snapshot:** 69,779 rows,
163 column positions but only 149 distinct header names, 69,579 unique entity
IDs, and 200 extra rows that are exact duplicates. A plain `csv.DictReader`
silently overwrites repeated column names. Use positional parsing or names
qualified by occurrence; preserve raw rows. Collapse exact duplicates only in
a derived index, retaining all source row numbers. Conflicting duplicate IDs
must stop an import. The [inspection script](../audit/source-discovery-2026-09-26/inspect_snapshot.py)
and [result](../audit/source-discovery-2026-09-26/snapshot-inspection.json) reproduce
these facts using hash-pinned inputs.

Do not import inferred graph dates as author/work chronology. Do not convert
authorship, attributed authorship, teaching, influence and commentary into one
relationship type. Pāṇḍitya's [data notes](https://panditya.info/notes/data) describe
selection/cleaning; its [license notes](https://panditya.info/notes/license)
identify the relationship to PANDiT and CC BY-NC-SA 4.0 terms.

## Gyan Bharatam and the NMM legacy route

Use [gyanbharatam.gov.in](https://gyanbharatam.gov.in/); the older `.com` URL
redirected there in the browser. Search supports an Exact Match control and an
Advanced Search entry. Record the actual query and match setting. Do not rely
on temporary zero counters while the home page is loading.

**Tested:** `Vedanta` with Exact Match checked returned 392 records; the same
setting for `Vedantaloka` returned zero. A generic Vedānta record from
Anandashram, [GBMHPUOAANCBM009095](https://gyanbharatam.gov.in/manuscript/view?id=fe203e58-5590-4ce4-a7d3-1cb018d95375),
identified accession F18-6-57, one folio/page, unknown author, incomplete extent,
Private Access and Public View: No. View Manuscript opened a login dialog.
Login is necessary for that route; it was not established that login alone grants access.

Use this portal to locate a **specific institutional witness**. Record title,
alternate title, author as cataloged, barcode, accession, collection, language,
script, extent, bundle and public-view status. A generic title is insufficient
for mapping to one of our works. Separate manuscript images from OCR,
transliteration, translation and the site's AI answers; none is automatically
our checked Sanskrit witness.

[NMM](https://www.namami.gov.in/) and
[Pandulipi Patala](https://www.pandulipipatala.nic.in/) remain discovery leads.
During this assessment NMM timed out and Pandulipi Patala failed TLS verification
with an expired certificate. Preserve `fetch-failed`, not `no-title-match`.
Do not disable TLS checks. A complete migration to Gyan Bharatam was not verified;
retain legacy identifiers and owning-institution routes.

## Shodhganga and IndCat: scholarship and editions inside theses

[IndCat](https://indcat.inflibnet.ac.in/index.php/main/theses) is the metadata
route. Search by title/author/topic, inspect researcher versus guide, university,
year, language, accession and any Fulltext link. Its Full-Text filter narrows
discovery, but individual records can still be catalog-only. Download MARC was
visible on the tested record; its output was not downloaded in this assessment.

**Tested:** `Vijnanabhikshu` returned
[Urmila Chaturvedi's 1973 Hindi thesis](https://indcat.inflibnet.ac.in/index.php/thesesrequest?id=th_128363)
at BHU, without a full-text link. It is a research lead, not a Sanskrit witness.

[Shodhganga](https://shodhganga.inflibnet.ac.in/) provides the thesis files.
The browser became usable after its initial Anubis check, while a direct web
fetch had been denied. `Vijnanabhikshu` returned four results. The
[Saheli Basu record](https://shodhganga.inflibnet.ac.in/handle/10603/149378)
lists eleven PDFs, including contents, six chapters and bibliography. A direct
browser navigation to the contents PDF timed out; no thesis file was acquired.

For intake, keep the stable `10603/...` handle, full item metadata and the actual
bitstream list. Download contents/bibliography first when available, then the
needed chapters. Reconcile all files before calling a thesis complete. Upload
date is not degree date; the tested record leaves Completed Date blank. An
edition embedded in a thesis needs its own page range, editor, source-manuscript
description and collation check. Keep the thesis author's scholarship separate
from the historical text. Preserve the displayed CC BY-NC 4.0 notice and any
item-specific exceptions. No production OAI/search adapter was verified here.

## IFP: inspect manuscripts and their paper transcripts separately

Start at the [collection index](https://digitalcollections.ifpindia.org/s/manuscripts/page/index-list).
Choose **Transcripts of the Indology Collection** for the modern paper copies,
or **Manuscripts of the Indology Collection** for the manuscript catalog.
Use title/creator/commentary indexes and collection-scoped search. Sanskrit is a
language, not a script: Grantha, Devanāgarī and other scripts occur separately.

**Tested:** transcript search `Kriyākramadyotikā` returned 30 results, including
commentaries and bundles. [T0179](https://digitalcollections.ifpindia.org/s/manuscripts/item/372917)
identifies Aghoraśiva, the alternate title Aghoraśivācāryapaddhati, a complete
paper transcript, range 1–214, and its source manuscript owned by S. P. Ganapati
Gurukkal. The linked PDF responded HTTP 200 with a PDF signature; only its
header was fetched, so neither full acquisition nor textual completeness is certified.

[T0962c](https://digitalcollections.ifpindia.org/s/manuscripts/item/374466)
illustrates the distinctions: catalog entry Complete, manuscript extent
Incomplete, range [218]–[245], copied from RE43328. Its PDF is the whole T0962
bundle containing several works. Cache one bundle and map its components; do
not count each component link as another independent scan.

These item pages display CC BY-NC 4.0, while IFP's
[general image-supply page](https://www.ifpindia.org/resources/manuscripts/)
describes study/reproduction restrictions and paid requests. Record the exact
item/media license and resolve any ambiguity before redistribution. A transcript
derived from a manuscript is not automatically an independent corroborating
witness. Older `ifp.inist.fr` links exist in our audit; current item routes were
verified on `digitalcollections.ifpindia.org`.

The catalog initially delayed browser loading; a plain HTTP request returned
a JavaScript challenge with **HTTP 200**. Validate response content, not just
status. Browser catalog access later worked. No public Omeka API contract was
verified; use observed item links rather than assuming an API from the software.

## IGNCA and Vedic Heritage: catalogs, microfilms, texts and audio

[IGNCA's manuscript table](https://ignca.gov.in/divisionss/kalanidhi/reference-library/non-print-material/catalogue-of-manuscripts/)
is an institutional discovery map. Follow the original institution and the
subject-wise catalog links; retain shelfmark, collection, roll and catalog page.
The [microfilm service](https://ignca.gov.in/divisionss/kalanidhi/microfilm-microfische/)
describes access/copy conditions tied to institutional agreements. Holding a
microfilm does not imply a publicly downloadable image.

Official indexed pages were readable, but several live catalog requests timed
out. Mark this route **documented with live access limits**, not fully exercised.
The [Gaudiya Grantha Mandira mirror](https://ignca.gov.in/online-digital-resources/gaudiya-grantha-mandira-sanskrit-text-repository/)
is another edition/transcription lead reached here; direct retrieval timed out.
Resolve its upstream source before treating mirror copies as independent.

[Vedic Heritage](https://vedicheritage.gov.in/upanishads/) supplies textual and
recitation routes. Its indexed [Kaṭha page](https://vedicheritage.gov.in/hi/upanishads/kathopanishad/)
showed Sanskrit, but direct fetching returned 403 and extracted text included a
private-use glyph. This is a comparison lead, not an admitted clean witness.
For audio, record reciter, śākhā, pāṭha style and segment; an audio recording
does not establish the edition of adjacent text. For textual intake, inspect
recension, accents, encoding and source statement before comparison.

## Further providers with distinct value

| Provider | Value and tested evidence | Integration limit |
|---|---|---|
| [Internet Archive](https://archive.org/developers/) | Already used locally. NDLI-derived item `thesaankhyakaari00alasuoft` returned metadata and a 27-file inventory through the official API. | Scan, OCR and derivatives of one item remain one witness family; inspect edition and per-file access. |
| [HathiTrust](https://www.hathitrust.org/member-libraries/resources-for-librarians/data-resources/bibliographic-api/) | Tested record `001912821` resolves to an 1837 edition and Michigan volume `mdp.39015024358528`, marked US Full view. | Identifier lookup, not keyword search. Full view and full-download entitlement differ. |
| [HANSEL](https://github.com/tylergneill/hansel-data) | Versioned TXT/TEI with original submissions and detailed metadata. Ślokavārtika metadata explicitly identifies its 1978 edition and continuing proofreading need. | Root text excludes Nyāyaratnākara commentary. Metadata flags missing pages in linked scan. Pin commit and source header; don't equate validated XML with checked Sanskrit. |
| [DiPAL](https://www.dipal.org/) | Digambara philosopher/work bibliography plus SETI-linked philosophical text material. Useful beyond the existing Jain scan route. | Seventeen SETI rows are not seventeen verified complete texts; direct target-page fetch failed. Inspect exact excerpt/edition coverage. |
| [Vātāyana / Pramāṇa NLP](https://github.com/tylergneill/pramana-nlp) | Intertextuality discovery across philosophical texts; original, cleaned and processed representations are distinguished. | Repository archived in March 2026; current web fetch returned 403. Similarity is a lead, not proof of borrowing. Trace normalized text back to its source. |
| [DCS](https://github.com/OliverHellwig/sanskrit/tree/master/dcs) | SETI links to annotated Sanskrit data; useful for lexical search and locating passages. | Not a grammatical derivation authority; no new DCS acquisition in this pass. |
| [Sanskrit Library / TITUS](https://www.sanskritlibrary.org/) | Additional edition and Vedic-recension links in SETI. TITUS already occurs in the Prakriya source manifest. | Catalog wrapper and underlying text have separate provenance; provider-wide retrieval untested here. |
| [UT Austin Sanskrit resources](https://sites.utexas.edu/sanskrit/resources/dharmasastra/dharmasutras/) | Named-edition Dharmaśāstra transcriptions; [Olivelle Upaniṣads](https://sites.utexas.edu/sanskrit/resources/early-upanisads-olivelle-edition/) linked from the same resource hub. | Some combined files mix editions. Linked documents were not acquired; retain edition and permissions. |
| [NGMCP](https://www.aai.uni-hamburg.de/en/forschung/ngmcp.html) | Manuscript discovery beyond India; current MyCoRe catalogs and descriptive wiki are linked by Hamburg. Already known in local archive research. | Reel/shelfmark matters; microfilm ordering is a separate route. Older project contacts may be outdated. |
| [Tibetan/Chinese archive assessment](../audit/tibetan-chinese-recovery-2026-09-16/ARCHIVES.md) | Existing rKTs, BDRC, CBETA and related work includes tested text/scan routes. | Reuse its measured coverage; don't relabel existing controls as new recoveries. |

These supporting providers have differing assessment depth. See the machine
record for the exact verification tier. A link from SETI is a reason to inspect,
not a site-wide acquisition authorization or an assertion of scholarly quality.

## Fit this into the agentic research system

The **documentation and assessment are implemented**. The following adapter/index
design is the recommended next implementation; no scheduled crawler or production
provider connector was installed in this pass.

### Prefer exact metadata work before model reasoning

1. Generate the readiness worklist; reconcile it with sibling holdings.
2. Maintain a local, versioned metadata index from licensed exports. Preserve raw
   bytes, checksum, upstream version, all columns and source row coordinates.
3. Match stable provider IDs first. Normalize title spellings only in search keys;
   retain original titles. Resolve ambiguous author/work/edition joins by review.
4. Use SETI to generate direct-text leads. Use PANDiT's full export for editions,
   manuscripts and unlisted related works. Keep unresolved mappings explicit.
5. Send one coherent packet to semantic review: local work identity, candidate
   identity, source header/catalog evidence, title-page/contents evidence where
   available, exact differences and the decision needed.
6. Acquire a selected eligible witness through the source's supported route.
   Preserve text layers, scans and OCR separately. Run source review before any
   manifest/ledger promotion or public prose change.

### Minimal discovery record (proposed adapter contract)

```json
{
  "query_id": "batch/work/provider/variant",
  "local_work_key": "thinker_id/work_id",
  "discovery_provider": "ndli",
  "source_provider": "internet-archive",
  "provider_record_id": "exact-upstream-id",
  "record_url": "https://example.org/record",
  "query": "exact query and filters",
  "checked_at": "ISO-8601 timestamp",
  "transport_status": "ok",
  "result": "metadata-only",
  "coverage_checked": false,
  "edition": null,
  "language": null,
  "script": null,
  "rights_evidence_url": null,
  "evidence_path": "batch-relative-capture",
  "sha256": null,
  "next_action": "inspect source identity"
}
```

`result` uses the registry vocabulary **only after an actual catalog/item
check**. A challenge, login-only search, TLS error, timeout or parse failure gets
a separate transport/access status and `result: null`, not `no-title-match`.
An item visibly requiring login can be `account-gated`. Store candidate IDs
separately from work IDs and keep alternate editions. Hashes identify byte
copies, not independent textual witnesses. Avoid making a new global schema
without checking existing candidate/ledger consumers.

### Supported automation and existing code

| Mechanism | Decision |
|---|---|
| Pāṇḍitya GitHub snapshots + documented API | **First adapter.** Tested without browser cookies. Full export for identity; SETI for text links. Store snapshot age in every output. |
| Internet Archive metadata API / official `internetarchive` tooling | **Use for selected scan candidates.** [Official automated-access guidance](https://archive.org/developers/bots.html) requires a descriptive tool/version/model User-Agent, caching and rate-limit handling. |
| HathiTrust Bibliographic API | **Use for known identifiers.** Retain record and individual volume IDs; inspect rights on the returned volume. |
| Persistent browser session | **Fallback for human-oriented catalogs.** Reuse a legitimately verified session; checkpoint queries and result IDs. Clearance is not guaranteed across browsers, processes or time. |
| Existing `scripts/fetch_source_candidate.js` | **Keep its narrow role.** Requires a registered Sanskrit candidate; rejects PDF and HTML wrappers. It is not a catalog, manuscript-PDF or multilingual-thesis downloader. |
| Local Deep Research / Aja browser tooling | **Existing orchestration components, not ready-made source adapters.** Found at `/Users/eeshan/Dev/deep-research/vendor/local-deep-research-src` and `vendor/aja`; README/code inspection only, no end-to-end compatibility claim. |

The locally available Aja `scripts/webui_research.py` uses named browser sessions
and profiles, but targets a different workflow. Do not start another browser
controller against an actively controlled browser or assume its session shares
this task's cookies. No PANDiT/Pāṇḍitya integration was found in the bounded local
README/package and source-script searches. A general scraper package would not
resolve source identity, licensing, pagination or witness quality.

Cache by provider/query/version and by fetched-object hash. Start with one request
at a time per provider; batch known IDs where documented. Stop on access challenges,
TLS errors and schema surprises, and honor `Retry-After`. Keep the pending query
and continue other providers. Do not solve challenges by proxy rotation, token
forging, disabled certificate checks or repeated retry loops. Session state stays
outside the public repo; record that verification occurred, never cookie values.

### Where results belong

- Provider capabilities and usage: this guide and the central registry.
- Dated discovery findings and blocked routes: `audit/` or a named research batch.
- A complete work/provider sweep: dated machine records under
  `data/editorial/catalogue_sweeps/`, with declared population and query coverage.
- Eligible witness candidates: existing `data/editorial/source_candidates.json`
  workflow after identity/rights screening; unresolved/private materials remain
  outside the public repository.
- Acquired tradition holdings: the relevant sibling collection's index and
  provenance manifest, linked from SOURCE_LOCATOR.
- Public citation support: only after the editorial workflow's witness review,
  source ledger, locus mapping and impact report. A successful download never
  authorizes an automatic rewrite.

Keep two acquisition queues: **known-work gaps** and **new work/witness leads**.
The latter is how an agent discovers material outside today's roster. Before
scaling, freeze the work population, variants, provider limits and expected
outputs. Report all outcomes, duplicate/ambiguous matches, failed queries and
uninspected items. A representative provider test is not a complete corpus sweep.
