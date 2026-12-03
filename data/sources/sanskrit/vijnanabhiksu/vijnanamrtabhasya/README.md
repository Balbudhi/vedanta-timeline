# Vijñānabhikṣu, Vijñānāmṛtabhāṣya (Brahmasūtra-ṛjuvyākhyā)

Vijñānabhikṣu's commentary on the Brahmasūtra. It is his Vedānta, read together with his Sāṅkhya
(Sāṅkhyapravacanabhāṣya) and Yoga (Yogavārttika) works.

## Witnesses

| Folder | Edition | Extent | Notes |
|---|---|---|---|
| `bhu-1979/` | Brahmasūtravijñānāmṛtabhāṣya, ed. Kedarnath Tripathi, Banaras Hindu University (Prācyavidyā-granthamālā), VS 2036 / 1979 | Complete, BS 1.1–4.4, plus a sūtra index and errata | `vijnanamrtabhasya_bhu1979_spreads.pdf`: 199 two-page spreads at 200 ppi, copied from the Time Crystals library. The single-page scan `../vijnanabhiksu_vijnanamrta_bhasya_vol1_kashi_scan_compressed.pdf` (405 pp.) is the **same 1979 edition**; its "vol1_kashi" name is wrong (title page checked 2026-12-01). |
| `chowkhamba-1900/` | Chowkhamba Sanskrit Series 30, ed. Mukunda Śāstrī, Benares 1900 | Complete, BS 1.1–4.4 | archive.org `ksu.k1575.brahmasutra0000sriv`, 676 pp. **Not transcribed by model.** Its only text is archive.org's uncorrected OCR (`_djvu.txt`), which is not an admitted witness; the edition is downloaded but not collated. See `SOURCE.txt`. |

## Clean text

`vijnanamrtabhasya_bhu1979.txt`: the complete 1979 BHU edition, BS 1.1.1–4.4.22, 554 sūtras (pādas checked
for continuous numbering). Printed pages are marked `[p. N]`, sūtra lines `§`, footnotes `[fn]`. Only this
1979 edition was transcribed by model; the Chowkhamba 1900 copy has only archive.org's uncorrected OCR.

Page coverage (scan stems `s-NNN-L/R` = left/right half of spread NNN of the 199-spread PDF, 398 half-pages):

| Scan | Pages | Content | In the clean text |
|---|---|---|---|
| `s-001-L` … `s-019-L` (37) | before p. 1 | front matter (prastāvanā etc.) | No: not read |
| `s-019-R` … `s-191-L` (344) | pp. 1–344 | the bhāṣya: BS 1.1.1 to 4.4.22 (last sūtra on p. 340), then the closing summary to p. 344 | Yes, every page |
| `s-191-R` | p. 345 | ब्रह्मसूत्रपाठभेदाः (sūtra readings, Śaṅkara vs Vijñānabhikṣu) | Yes |
| `s-192-L` | p. 346 | सहायकग्रन्थसूची (works and manuscripts used) | Yes |
| `s-192-R`, `s-193-L` | pp. 347–348 | the editor's errata (कतिपयसंशोधनानि) | Yes |
| `s-193-R` | after p. 348 | first page of the sūtra index (वर्णानुक्रमणिका) | No: read, then left out |
| `s-194-L` … `s-199-R` (12) | after p. 348 | not inspected | No: not read |

`[p. N]` labels follow page order. The model read a page number on 328 of the 349 pages read; 324 of those
agree with page order (including p. 344 and p. 348) and 4 are misreads (`s-024-R`, `s-159-L`, `s-166-L`,
`s-188-R`). It read no number on pp. 1, 345, 346, 347 or on 16 other text pages.
Every page from p. 1 to p. 348 has exactly one first-read response in `_unverified_ocr/.../full/responses/`
(four of them, `s-020-R`, `s-045-R`, `s-070-L`, `s-070-R`, are the pilot's gemini-4-argon reads). The one
file in `full/failed/`, `s-069-L.7cf341d67a52e53b.json`, is the first attempt at p. 100: the provider stalled
for 300 s and returned nothing. The same request was re-run and succeeded
(`full/responses/google_gemini-4-argon/s-069-L.7cf341d67a52e53b.json`); `[p. 100]` in the clean text is its
35 lines, identical apart from the three changes logged for p. 100 in `review_log.jsonl`. No page is missing.

How it was made, 2026-12-01 (details in the file header):
- **First read:** every page read by gemini-4-argon at high reasoning effort.
- **Targeted second read:** 1,253 doubtful lines re-read independently by gemini-4-neon.
- **Review:** disagreements decided by fixed rules or by the reviewer, with the doctrinally loaded cases
  checked against the scan.
- **Errata:** the editor's 35 errata applied.
- **Change log:** every change is logged in `_unverified_ocr/.../vijnanamrtabhasya-1979-llm/review_log.jsonl`.

Cost: $79.04 of model calls in total ($3.19 model pilot, $53.02 first read, $22.83 second read), summed from the settled entries of the three ledgers; the first-read figure includes the $0.504 the ledger settles for the stalled p. 100 attempt.

It is a careful working text, not a proofread edition. Lines that the first read did not doubt were not
re-read. Quote from the scan for any passage you rely on.

**Local only (2026-12-02).** The BHU 1979 edition is likely still in copyright, so `bhu-1979/`, `vijnanamrtabhasya_bhu1979.txt` and its transcription workings (`_unverified_ocr/.../vijnanamrtabhasya-1979-llm/`) are excluded in `.gitignore` and kept on this machine; the Time Crystals library holds an owner-only copy. Only the Chowkhamba 1900 copy is published here.
