# Nyāyavārttika, tail (NS 5.1.35 to the end) — model transcription

Scan: Bibliotheca Indica, ed. Vindhyeśvarīprasāda Dube (Dvivedin), Calcutta 1887–1907 (archive.org
`spwg_nyayavartika-of-udyotakaramisrapasupatacharyya-vindhyesvariprasaddube-1907-bibli`), PDF pp. 560–576
(printed pp. 552–568), filed at `data/sources/sanskrit/nyaya/uddyotakara/bibl-indica-1907/`. Purpose: complete
the typed E-Bharati text (KSS 1916, `../../../../../sanskrit/nyaya/uddyotakara/ebharati_a688ca4033fe/`), whose
`text.txt` breaks off inside the Vārttika on NS 5.2.15 ("…प्रतिपादितार्थप्रति-").
Method: `scripts/ocr/scan_ocr_openrouter.py`, google/gemini-4-argon, effort high (setting chosen in
`../../../vijnanabhiksu/vijnanamrtabhasya-1979-llm/pilot/PILOT.md`). Cap $3; `ledger.jsonl` settles 17 calls
(nv-560 … nv-576) for $2.39456.

Files:
- `responses/google_gemini-4-argon/` — one raw model response per scan page (17).
- `nv_tail_raw.txt` — the 17 pages joined; begins mid-Vārttika before NS 5.1.35 and runs to the colophon.
  The model's printed-page readings in the `<<scan …>>` markers are not all correct (nv-562, nv-570, nv-571,
  nv-572 and nv-575 are misread; nv-564 has none); the PDF page number is authoritative.
- `nv_tail_review.jsonl` — the model's own list of doubtful readings with alternatives (108 items). It is
  an uncertainty list for the reviewer, not a record of review.

Review status:
- **NS 5.2.15 to 5.2.25 and colophon (PDF pp. 573–576, printed 565–568): reviewed.** Claude checked the
  transcription line by line against the page images on 2026-12-01; the reviewed text is
  `data/sources/sanskrit/nyaya/uddyotakara/nyayavarttika_5.2.15-end_bibl-indica-1907.txt`
  (sha256 `2fff0256f6bf0c546f78f19b3c9fc81a8f9b88034d33ca88d3d765ba498ed5a4`), whose header lists the
  corrections made against the model (e.g. नाबाधना-/अबाधनात् for the model's नासाधना-).
- **Everything before NS 5.2.15 (PDF pp. 560–572 and the top of p. 573, through NS 5.2.14): unreviewed.**
  This overlaps text the typed KSS 1916 edition already supplies and was not reviewed or promoted. Do not
  quote it.
