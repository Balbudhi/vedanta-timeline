# Provenance: data/sources/sanskrit/vijnanabhiksu/vijnanamrtabhasya

| File | Origin | SHA-256 (16) | Bytes |
|---|---|---|---|
| `bhu-1979/vijnanamrtabhasya_bhu1979_spreads.pdf` | Copied 2026-12-01 from the Time Crystals library replica, `sources/comparative/invariance-epistemology-20261119/sanskrit/vijnanamrtabhasya-1979/vijnanamrtabhasya_1979.pdf` (Acrobat-made scan, 2018). Ed. Kedarnath Tripathi, BHU 1979. | `ef69331caf36f4bb` | 22,123,656 |
| `chowkhamba-1900/ksu.k1575.brahmasutra0000sriv.pdf` | https://archive.org/details/ksu.k1575.brahmasutra0000sriv, downloaded 2026-12-01 (CSS 30, ed. Mukunda Śāstrī, 1900). See `chowkhamba-1900/SOURCE.txt`. | `7ab939e7a1c92e23` | 46,331,699 |
| `chowkhamba-1900/ksu.k1575.brahmasutra0000sriv_djvu.txt` | archive.org OCR of the same item; uncorrected, not a witness. This is the only text of the 1900 edition held: it was not transcribed by model. | `12572ec6b01fbacf` | 1,874,366 |
| `vijnanamrtabhasya_bhu1979.txt` | Reviewed reading text of the 1979 edition, made 2026-12-01 (method in its header). Raw page transcriptions, the model pilot, ledgers and the full change log: `data/sources/_unverified_ocr/sanskrit/vijnanabhiksu/vijnanamrtabhasya-1979-llm/`. Scripts: `scripts/ocr/{scan_ocr_openrouter,targeted_reread,finalize_text}.py`. | `983e782d9323dec8` | 2,008,846 |

The old symlinked path `parishishta/materials/collections/vijnanabhiksu/incoming-20261201/vab-chowkhamba-1900-ksu/*`
points here. `../vijnanabhiksu_vijnanamrta_bhasya_vol1_kashi_scan_compressed.pdf` is a single-page scan of the
same 1979 BHU edition (misnamed; not renamed, to keep existing references valid).

Editions transcribed: only the 1979 BHU edition (`bhu-1979/`) was transcribed by model (gemini-4-argon first
read, gemini-4-neon targeted second read, reviewed), giving `vijnanamrtabhasya_bhu1979.txt`. The Chowkhamba
1900 edition (`chowkhamba-1900/`) has only archive.org's uncorrected OCR and has not been collated.
Page-by-page coverage of the clean text, including the one failed-then-re-run page (p. 100), is in `README.md`.
