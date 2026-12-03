# Provenance: vedanta-timeline/data/sources/sanskrit/vedic/grhyasutra

- `sa_AzvalAyanagRhyasUtra.txt` — Āśvalāyana Gṛhyasūtra, GRETIL plain-text transformation of
  `sa_AzvalAyanagRhyasUtra.xml` (data entry Muneo Tokunaga, version 2020-07-31), fetched 2026-12-01 from
  https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/plaintext/sa_AzvalAyanagRhyasUtra.txt ;
  SHA-256 prefix `8fe845030588bbc6`. GRETIL's sūtra numbering differs from older editions (e.g. the madhuparka cow is
  AsvGS_1.24-30…33 here, 1.24.23–26 in Stenzler/Kane; the Śūlagava is 4.8 here, 4.9 elsewhere).
  Pāraskara and Baudhāyana Gṛhyasūtras were not found under the tried GRETIL names.

## Added 2026-12-02: Pāraskara Gṛhyasūtra (TITUS)

- `paraskaragrhyasutra_titus_pargs_html.tar.gz` — the unchanged upstream TITUS pages `pargs.htm`, `pargsxx.htm` and
  `pargs001.htm`–`pargs058.htm`, fetched 2026-12-02 from
  https://titus.uni-frankfurt.de/texte/etcs/ind/aind/ved/yvw/pargs/pargs.htm by following each page's "Next part" link.
  SHA-256 of the archive `bdca5172b694e64c50c518c953b855973b6e85d4939488d87c078c1b899feb08`.
- `paraskaragrhyasutra_titus_pargs.txt` — plain IAST conversion with a header documenting the conversion (TITUS ʰ → h,
  r̥ → ṛ, `\` → `|`; one sūtra per line with a `// ParGS_k.k.s` reference). SHA-256
  `93bb907090e322002fe132a53b53a4e7ccc933be70019f73fbaf99695faa449f`.
- Edition as stated upstream: "On the basis of the edition by M.G. Bākre, Grihya-Sūtra by Pāraskar with five commentaries,
  Bombay: Munshiram Manoharlal Publishers 1982, prepared by an anonymous group of students, Fairfield, Iowa, 2001; TITUS
  version by Jost Gippert, Frankfurt a.M., 30.12.2001 / 7.12.2008 / 21.4.2012 [This is a preliminary edition only. J.G.]".
- Rights stated upstream: "Copyright TITUS Project, Frankfurt a/M, 22.4.2012. No parts of this document may be republished
  in any form without prior permission by the copyright holder." The Sanskrit Library redistributes the same TITUS text
  (P. M. Scharf, ed., 2010) under CC BY-NC-SA 3.0: https://sanskritlibrary.org/catalogsText/titus/vedic/pargs.html .
- Completeness check (2026-12-02): kāṇḍa 1: 19 kaṇḍikās, kāṇḍa 2: 17, kāṇḍa 3: 16 (52 in all, the division of Bākre and of
  Oldenberg's SBE 29 translation), plus six pariśiṣṭas; 736 numbered sūtra/sentence lines. TITUS headings on pages
  pargs045–047 read Khanda 11, 12, 13; by sequence and content (vṛṣotsarga, udakakarma, paśu-kalpa) they are 3.9, 3.10, 3.11,
  and the .txt renumbers them with a note. The Sanskrit Library JSON of the same text has the same mislabels, so it is not an
  independent witness.
- Not on GRETIL (its Gṛhyasūtra section lists no Pāraskara file) or sa.wikisource.
- typed e-text, not proofread against a printed edition.

- Local only (2026-12-02): the TITUS terms forbid republication and this repository is public, so both files above are excluded in `.gitignore` and stay on this machine. The Time Crystals library holds an owner-only copy for private research.
