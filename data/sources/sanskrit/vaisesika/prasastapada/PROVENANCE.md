# Provenance: vedanta-timeline/data/sources/sanskrit/vaisesika/prasastapada

## Moved 2026-12-01 from parishishta/materials/collections/nyaya-vaisesika

Public-domain or openly licensed primary texts. OCR files (`*_djvu.txt`, `*ocr*`) are uncorrected and must be checked against the scan before quotation; they are not admitted witnesses.

| File | Former path | SHA-256 | Source note (from the acquiring dossier) |
|---|---|---|---|
| `prasastapada-padarthadharmasangraha.xml` | `parishishta/materials/collections/nyaya-vaisesika/sarit/prasastapada-padarthadharmasangraha.xml` | `bc93f626f5696587` | (no per-file note; see former folder's PROVENANCE.md) |
| `sa_prazastapAda-pAdArthadharmasaMgraha.txt` | `parishishta/materials/collections/nyaya-vaisesika/gretil/sa_prazastapAda-pAdArthadharmasaMgraha.txt` | `2375294a5ff62cb0` | (no per-file note; see former folder's PROVENANCE.md) |
| `sa_prazastapAda-pAdArthadharmasaMgraha.xml` | `parishishta/materials/collections/nyaya-vaisesika/gretil/sa_prazastapAda-pAdArthadharmasaMgraha.xml` | `c2144b3a724d7637` | (no per-file note; see former folder's PROVENANCE.md) |

## Moved 2026-12-02 from `data/sources/sanskrit/nyaya/` (misfiled Vaiśeṣika text)

| File | Former path | SHA-256 | Source note |
|---|---|---|---|
| `prasastapada_padartha_dharma_sangraha.txt` | `data/sources/sanskrit/nyaya/prasastapada_padartha_dharma_sangraha.txt` | `4596f287c1f72f5a27f8e5f04c71a14debf0e329ba6549339fea969f2896f111` | GRETIL corpustei plaintext retrieved 2026-06-15 (commit `60fb8948`) with an 8-line acquisition header prepended. |

Moved with `git mv` (content unchanged, same SHA-256). Not byte-identical to `sa_prazastapAda-pAdArthadharmasaMgraha.txt` (`2375294a…`), but lines 9 onward are byte-identical to that file (checked with `cmp`); the only difference is the acquisition header. Both are kept because `data/sources/sanskrit/metaphysics-control-corpus.json` (entry `prasastapada`) pins this file's SHA-256; that entry's path was updated to the new location. Dated audit snapshots under `audit/` that list the former path were left as records of the tree on their dates.
