# Cross-project Sanskrit provider reconciliation

The [main database registry](SOURCE_DATABASE_REGISTRY.md) remains the discovery
entrypoint. [SOURCE_PROVIDER_INDEX.json](SOURCE_PROVIDER_INDEX.json) accounts for
all **91 rows** in the Timeline registry, Prakriya database ledger, and its actual
institutional/typed intake notes. Rows include repeated and grouped providers;
91 is not a count of distinct databases. This is comprehensive for those named
local lists, not proof that every Sanskrit database worldwide is known.

The previous registry had most major providers but some routes were only explicit
in Prakriya's notes. Keep the following routes visible here:

| Route | Role / current known limit |
|---|---|
| [IIT Bombay CFILT](https://www.cfilt.iitb.ac.in/) / [downloads](https://www.cfilt.iitb.ac.in/downloads.html) | Actual lexical/NLP datasets; Sanskrit WordNet/Shabdamitra are not full classical books. |
| [IIT Kanpur Sanskrit host](https://sanskrit.iitk.ac.in/) / [Gita Supersite](https://www.gitasupersite.iitk.ac.in/) | Dedicated host DNS failed; the Gita/Brahmasutra route is separate and not an all-Sanskrit corpus. |
| [Cologne Digital Sanskrit Lexicon](https://www.sanskrit-lexicon.uni-koeln.de/) | Dictionaries and source references; not whole copies of cited books. |
| [Sanskrit Heritage](https://sanskrit.inria.fr/) | Actual text-reader and tools; parsers are not source authority. |
| [Digital KoshaSHRI](https://koshashri-dc.ac.in/) | Actual source bibliography identifies Jyotish editions; useful even without full-book downloads. |
| [eGangotri](https://egangotri.org/) / [Internet Archive](https://archive.org/) | Selected original-language page witnesses; preserve institutional/uploader provenance. The historical egangaotripublisher.com link failed DNS. |
| [WorldCat](https://search.worldcat.org/), [Google Books](https://books.google.com/), [HathiTrust](https://www.hathitrust.org/), [JSTOR](https://www.jstor.org/), institutional discovery | Catalog/edition/scholarship routes, sometimes authenticated. A record is not a readable whole book. |

[The Jyotish audit](../../mumma-jyotish/docs/PROVIDER_AUDIT.md) reports exact scoped
searches, recovered browser routes, access failures, title collisions and useful
witnesses. Procurement status is project-specific; do not copy it into a claim
that a provider lacks those works globally. Source texts remain in their projects.

No source files were moved, no existing registry rows were removed, and no public
site content or deployment changed. “Digital Disha” was a dictation error for
digital Sanskrit databases, not a missing service to install.
