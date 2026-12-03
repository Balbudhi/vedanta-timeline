# Source database registry

For **files already on this computer**, start at [SOURCE_LOCATOR.md](SOURCE_LOCATOR.md).
The registry below describes external discovery providers; it is not the full local
holdings list. The September 2026 tradition collections have their own source and
coverage manifests linked from that guide.

For tested search/access recipes, supported automation, and how to route a
catalog hit into research intake, read [SOURCE_DISCOVERY_GUIDE.md](SOURCE_DISCOVERY_GUIDE.md).
The [2026-09-26 assessment](../audit/source-discovery-2026-09-26/README.md)
adds manuscript, thesis and metadata routes below. It is a provider assessment,
not a new complete sweep of the work queue. Earlier sweep counts/states in this
file describe their recorded populations; they do not establish present global
coverage or account for every later local acquisition.

**Typed-reader follow-up (2026-10-02):** the
[working typed database intake](../../prakriya/research/recovery-v1/typed-databases-20261002/README.md)
now provides [actual text file paths](../../prakriya/research/recovery-v1/typed-databases-20261002/typed-source-catalogue.tsv).
Sanskrit Library's public reader service supplies four grammatical bodies;
Hyderabad supplies nine native text variants, with metadata moved to sidecars;
DCS's official export supplies selected literal source passages. No PDFs were
acquired in this continuation. Complete clean replacements and source promotion
remain unproved; preserve the recorded partial extent and server failures.

**Earlier actual-text comparison (2026-09-30):**

The expanded [cross-project audit](SOURCE_DATABASE_AUDIT_2026_09_30.md) now
retains full finite inventories, actual provider bodies and replayable research
readings in the shared local research collection. It adds Central Sanskrit
University's framed grammatical text, Hyderabad's direct text branches and DCV's
Alaṅkāra representation; it checks 4,241 eBhāratī catalogue records, including
whole and paged reader routes for selected grammar/word-meaning leads. Use its
item records and cleaning queue before repeating acquisition. No candidate has
been promoted as a verified public citation source.

[findings and gap reconciliation](../audit/institutional-sources-2026-09-30/FINDINGS.md).
HANSEL's Prameyasaṃgraha, typed Nyāya–Vaiśeṣika commentaries in Pramāṇa NLP,
and DiPAL's Vidyānanda texts supplied concrete research candidates. See the
report before repeating searches; it separates new typed access from already-held
text, title collisions and incomplete witnesses.

This is the consolidated discovery map for the thinker-first acquisition
programme. It records what each database is for, whether it has been swept,
and what a hit means. A database is not re-searched without a reason; work
partitions consume its recorded results first.

| Database | Scope / evidence | Current use | Sweep state |
|---|---|---|---|
| E-Bharatisampat | 9,519 uploaded books; 5,576 searchable records; public metadata, Unicode readers, and account-gated e-books | Primary catalogue and authenticated-download queue; do not confuse e-book reader with clean text | Complete title sweep for all 368 current Sanskrit gaps, 2026-08-19 |
| SARIT | Named-edition TEI, per-file editorial headers and licences | First-choice scholarly digital witness; preserve TEI header | Complete 88-file corpus sweep |
| GRETIL | Large Sanskrit corpus with mixed legacy/TEI quality | Candidate discovery; assess each header/edition, never infer proofing from format | Existing full catalogue/filename sweep; use recorded candidates |
| Muktabodha | Śaiva/Śākta/Tantra corpus with IAST/Devanāgarī downloads and catalogue metadata | Direct paired-witness intake for relevant named thinkers; retain both scripts | Full local 569-record catalogue audit |
| Sanskrit Wikisource | Revisioned Unicode community transcription | Candidate source, capture revision/oldid and collate | Full 32,430-title dump compared to current gaps |
| Sanskrit Documents | Volunteer Unicode HTML/ITX with contributor fields | Candidate/discovery source; respect page permission notice and collate | Full 87-page sitemap, 9,823 records compared to current gaps |
| Ambuda | Readable/downloadable Sanskrit texts with proofing indicators | Working witness only when source identity and proofing status are retained | Targeted validated route; expand through work partitions |
| DSBC | Buddhist Digital Sanskrit Canon reader/transcriptions | Read/collate/bibliography only; its policy does not authorise republication | Buddhist gap sweep complete |
| JainQQ / Jain eLibrary | Large Jain scan library with page images, download controls, Book Text, and Romanized Text | Downloadable scan/OCR intake and edition/collation source; do not mistake its raw OCR/romanization for a proofread clean witness | Jain gap sweep complete |
| Project Madurai | Headered Unicode Tamil originals | Native-language primary witness candidate; retain header and follow redistribution condition | Relevant Tamil thinker sweep complete |
| Marathi Wikisource | Revisioned Marathi public transcription | Native-language primary witness candidate; capture revision and sample | Relevant Marathi thinker sweep complete |
| Vachana Sanchaya | Research Vachana corpus with author/verse citations | Allama discovery/collation route; text-data licence still unclear | Relevant Kannada thinker sweep complete |
| madhva.in | Structured Madhva Sanskrit/roman reader | Comparison/source-provenance lead; site-wide rights notice prevents automatic copying | Relevant Sarvamūla subset checked |
| Tattvavada E-LIB | Multilingual bibliographic directory | Discover print/Drive links only; current typed links are stubs | Madhva bibliography checked |
| Acharya.org | Śrīvaiṣṇava catalogue | Bibliographic only for the missing primary works | Śrīvaiṣṇava catalogue checked |
| raw_etexts / GitHub aggregators | Broad raw/derived corpora | Discovery metadata only, unless traced to a direct authorised source | GitHub audit complete |
| ashtadhyayi.com data | Structured grammatical texts, root/list and lexical data | Already used by Prakriya; distinguish textual witnesses, merged layers and generated resources | September 21 acquisition recorded in Prakriya commit `e9450010`; resolve repository URLs from its source manifest |
| [Samsaadhanii SCL](https://github.com/samsaadhanii/scl) | Sanskrit computational resources, including dhātu/kośa texts | Use named textual files and edition provenance; analyzers/generated output are not source witnesses | Prakriya already holds root-commentary and lexical inputs; adding this row is not a new acquisition |
| [sanskrit-kosha](https://github.com/sanskrit-kosha/kosha) | Sanskrit lexical texts with source metadata | Compare exact editions and retain computational annotations separately in reproducible derivatives | September 21 Prakriya acquisition already recorded Vaijayantī/Halāyudha copies; use that result |

## Result vocabulary

Every work/database check must use one of these results: `clean-public`
(candidate may be downloaded), `account-gated`, `reader-or-collation-only`,
`metadata-only`, `already-held`, `no-title-match`, `wrong-author-or-work`,
`ritual-only-or-anonymous`, or `lost/fragmentary`.

The full E-Bharatisampat matrix is in `data/editorial/catalogue_sweeps/`.
Other partition reports must be added there in a dated, machine-readable form
before their coverage is considered complete.

Transport and access failures are separate from catalog results. A CAPTCHA,
timeout, TLS failure, denied fetch or unparsed response is **not** `no-title-match`.
Record the failure, tested URL/query and next action; leave catalog result
undetermined. A visible item-level login gate can be `account-gated`.
`clean-public` is a discovery/intake label, never proof of collation or publication
readiness. Do not force a scan, metadata record or OCR into a clean-text category.

## Additional discovery routes assessed 2026-09-26

Provider-specific evidence and limitations are in
[provider-assessment.json](../audit/source-discovery-2026-09-26/provider-assessment.json).
None of these rows asserts an exhaustive work sweep.

| Database / route | Project use | Verification and integration state |
|---|---|---|
| [NDLI](https://www.ndl.gov.in/ndl_ch) | Federated edition, scan and regional-language discovery; DLI is one underlying provider | Browser queries and login gate tested; route source IDs to original provider; no current public search API verified |
| [PANDiT](https://panditproject.org/search) | Author/work/commentary identities, manuscript shelfmarks, catalog extracts and edition references | Live work page and export control inspected after user verification; full published metadata snapshot audited; catalog leads only |
| [Pāṇḍitya / SETI](https://panditya.info/seti) | Work-ID joins, e-text locations and bounded graph exploration | Documented API tested; 2025-11-07 snapshots retrieved and structurally audited; first recommended automation adapter, not installed |
| [Gyan Bharatam](https://gyanbharatam.gov.in/) | Institutional manuscript discovery, extent and item-specific image access | Search and one detailed private/incomplete record tested; `.com` redirected to `.gov.in`; post-login access unverified |
| [NMM / Pandulipi Patala](https://www.namami.gov.in/) | Legacy manuscript catalog leads and repository identification | NMM timeout; Pandulipi Patala certificate failure; no search coverage claimed, migration completeness unknown |
| [Shodhganga](https://shodhganga.inflibnet.ac.in/) / [IndCat](https://indcat.inflibnet.ac.in/index.php/main/theses) | Theses, embedded-edition leads, university holdings and bibliographies | Both browser searches tested; IndCat metadata-only thesis and Shodhganga chapter-file list inspected; no thesis acquired |
| [IFP Digital Collections](https://digitalcollections.ifpindia.org/s/manuscripts/page/index-list) | Śaiva and other manuscript/transcript witnesses; bundle-level provenance | Catalog search, T0179 candidate and T0962c control inspected; T0179 PDF header available; item-level rights and full page verification still required |
| [IGNCA Kalānidhi](https://ignca.gov.in/online-digital-resources/manuscripts/) | Cross-institution catalogs, microfilm identifiers and copy-request routes | Official descriptions inspected; several live requests timed out; distinguish holdings metadata from downloadable images |
| [Vedic Heritage](https://vedicheritage.gov.in/upanishads/) | Vedic text/recension and recitation comparison | Indexed Kaṭha text inspected, encoding issue observed; direct fetch denied; no clean witness admitted |
| [Internet Archive](https://archive.org/developers/) | Existing scan intake, including DLI-origin materials | Already used locally; metadata/file-list API tested on an NDLI result; scan/OCR derivatives remain one witness family |
| [HathiTrust](https://www.hathitrust.org/member-libraries/resources-for-librarians/data-resources/bibliographic-api/) | Edition and volume identity plus rights metadata | Identifier API tested; not a keyword-search or full-book-download API |
| [HANSEL](https://github.com/tylergneill/hansel-data) | Versioned TXT/TEI candidates with detailed edition and digitization metadata | Updated Sep 30: all nine metadata entries assessed; Prameyasaṃgraha original/intermediate/project texts retrieved as a supplementary grammar candidate. Preserve damage, uncertainty brackets and item license |
| [DiPAL / DCV](https://www.dipal.org/) | Digambara philosopher bibliography and encoded Sanskrit texts | Updated Sep 30: Aṣṭasahasrī and selected Tattvārthaślokavārttika body retrieved. TEI is embedded in `script#sample-xml`; retain author layers and header. Earlier web-tool failure did not mean unavailable text |
| [Vātāyana / Pramāṇa NLP](https://github.com/tylergneill/pramana-nlp) | Searchable philosophical Sanskrit, parallels and source metadata | Updated Sep 30: typed Nyāyakandalī, Vyomavatī, Candrānanda, Muktivāda and selected bodies retrieved. Proofreading/extent limits apply; Tattvacintāmaṇi metadata lags its body. Pin commit and retain original provenance |
| [DCS](https://github.com/OliverHellwig/sanskrit/tree/master/dcs) | Typed source passages and annotated-corpus leads | Oct 2: official repository inventoried (271 exported work folders); 82 selected files projected from literal source text, with sentence-ID/span replay. Partial coverage; reconstructed/model annotations excluded. Old full-dump Drive link returns 404 |
| [Sanskrit Library / TITUS](https://www.sanskritlibrary.org/) | Typed scholarly text, edition and Vedic-recension discovery | Oct 2: actual public text-service requests recovered from its client; Aṣṭādhyāyī/Kāśikā/Mahābhāṣya/Ṛgveda-Prātiśākhya bodies retained with source IDs/apparatus. Five other reader bodies fail; catalogue presence is not successful acquisition. Native accent notation retained, unqualified |
| [UT Austin Sanskrit resources](https://sites.utexas.edu/sanskrit/resources/dharmasastra/dharmasutras/) | Named-edition Dharmaśāstra and Upaniṣad transcriptions | Official resource pages inspected; linked documents not acquired |
| [NGMCP](https://www.aai.uni-hamburg.de/en/forschung/ngmcp.html) | Nepalese Sanskrit manuscripts, reel/shelfmark identity and copy routes | Official current catalog pointers verified; already present in archive audit; no new work sweep |
| rKTs / BDRC / CBETA / SAT and related archives | Translation-preserved works and quotations | Reuse the [existing assessment](../audit/tibetan-chinese-recovery-2026-09-16/ARCHIVES.md) and PHASE3 results; not re-tested here |

## Indian institutional text routes added to the audit

The [2 October government/IIT/NLP inspection](../../prakriya/research/recovery-v1/source-readiness-20261002/institutional/README.md)
follows actual book/corpus resources from both project lists. It includes 69
selected routes, all 24 CSU alphabetic directories, retained PDFs, public corpus
documentation/samples, login gates and access failures. It does not infer absence
from an NLP-tool label or timeout.

| Route | Actual use and limits |
|---|---|
| [JNU Computational Linguistics](https://sanskrit.jnu.ac.in/) | Lexical/text search, prose corpus, tagged samples and grammar lessons actually followed; no complete export of the outstanding classical commentaries established |
| [TDIL](https://tdil-dc.in/) / [Hyderabad tagged data](https://sanskrit.uohyd.ac.in/scl/GOLD_DATA/tagged_data.html) | Direct TDIL requests timed out; funded corpus/data download routes preserved via Hyderabad; datasets and underlying textual sources checked separately |
| [LDC-IL Sanskrit release](https://data.ldcil.org/products/sanskrit-parallel-text-corpus-linguistic-features-and-structures) | September 2026 parallel corpus; description and public sample retained. Full dataset not acquired; not a named classical-commentary recovery |
| [Bharatavani Sanskrit](https://bharatavani.in/sanskrit/) | Actual grammar/language book records and category pages retained; 22 inspected records explicitly say Login to Read, with edition/language qualifications |
| [LINGUINDIC](https://www.linguindic.com/data/api/) | 76 returned work records and 102 passage records retained; author/work/edition bibliography leads. Prakriyākaumudī, Rūpāvatāra, Pradīpa/Uddyota work records were not full Sanskrit bodies |
| [Central Sanskrit University e-books](https://www.sanskrit.nic.in/ebooks.php) / [library index](https://library.sanskrit.ac.in/ebooks.php) | Actual grammatical/semantic PDFs and Śābdikābharaṇam Unicode pages captured. Legacy-font extraction and editorial contamination remain explicit; campus-produced PDFs are not automatically clean text |
| [University of Hyderabad Digital Resources](https://sanskrit.uohyd.ac.in/Corpus/) | All 91 catalogue rows retained; selected original/proofread branches and typed archives captured with credits. Sandhi split, tagging and generated tools are comparison data |
| [Digital KoshaSHRI, Deccan College](https://koshashri-dc.ac.in/) | Source bibliography and historical quotation leads; not complete copies of the cited works |
| [NSU publications](https://nsktu.ac.in/storage/2025/09/OUR-PUBLICATIONS-09.09.2025.pdf), [TTD e-books](https://ebooks.tirumala.org/), [Osmania Sanskrit Academy](https://sanskritacademy.net/) | Publication/catalogue and acquisition routes inspected; item-level typed-text availability must be checked |
| [Somnath institutional repository guide](https://sites.google.com/view/sssulibrary/jyotih-institutional-repository), [SRSRI](https://srsri.org/) | Additional publication/manuscript/scan leads; provider-wide body coverage is not claimed |

Historical `sansknet.org` links must be treated as retired: the inspected domain
now serves unrelated content. Trace the historical Sansknet transcriptions through
retained GRETIL/edition evidence and institutional archives.

## Curated directories versus text databases

[Rare Book Society of India — Sanskrit theme](https://www.rarebooksocietyofindia.org/grid-layout.php?t=66)
is a curated collection of books and essays with upstream library links. Retain
it as a discovery directory, not a typed Sanskrit corpus. The supplied NDLI RBSI
record returned HTTP 401 on September 30; its exact target mapping was not verified.
University library link lists may similarly point back to already-listed services
rather than supply independent text collections.

## Cross-project provider reconciliation — October 2026

See [the reconciled provider index](SOURCE_PROVIDER_RECONCILIATION.md) for the
union of this registry and Prakriya’s named provider/intake lists, including
explicit IIT, dictionary, tool and catalog routes. Provider registration is
separate from the project-specific [Jyotish search audit](../../mumma-jyotish/docs/PROVIDER_AUDIT.md).
