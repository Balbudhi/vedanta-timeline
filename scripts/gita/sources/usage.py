#!/usr/bin/env python3
"""Usage of a word across the Mahābhārata: the usage sheet (pipeline spec §2.3, build B4).

Run with the Vidyut environment (/Users/eeshan/Dev/prakriya/tmp/vidyut-venv/bin/python): the module uses
vidyut.lipi (transliteration), vidyut.prakriya (paradigms) and vidyut.kosha (lemma readings).

    usage.py build-index                       build the corpus index (internal/.../sources/usage/index.pkl)
    usage.py sheet LEMMA [--members a,b] [--out FILE]      print or write one usage sheet (JSON)
    usage.py parallels LOCUS                   the Mahābhārata and Upaniṣad parallels of a Gītā verse
    usage.py lemmas                            build the provisional lemma list (lemmas.json)
    usage.py build-sheets [--workers N] [--only L1,L2]     write a sheet for every listed noun lemma
    usage.py session-sheet LEMMA [--members a,b] [--max-chars N]   print the compact sheet stage 4 receives

Lemma-exact matching and statuses (2026-11-11, DESIGN §2.4, CRITIQUE_1 item 2)
-----------------------------------------------------------------------------
A hit is the word only when no other segmentation is a better reading: su-/dus- + the word is another lexeme
(prādi, like an upasarga: sukha, duḥkha are 'prefixed', kept apart); a junction of two other words inside the
word's letters (rāja|sattama for rājasa) or a longer kosha lexeme that does not hold the word (gandharva for
gandha) drops the hit, or marks it 'ambiguous' when the word's own split is also certain; a token the kosha
reads only as a verb of another root is 'other'. Every sheet records `basis` {exact_form, analysed, ambiguous,
ambiguous_forms with the competing readings, gita_ambiguous}; in 'members' mode an ambiguous hit is counted and
marked, in 'exact' mode (ap, nṛ, participles: whole forms only) it is not counted. Contexts come from exact
forms first (then, for stems of five letters or more, members whose other parts are certainly words), never
from an ambiguous hit, each with its `construction` (the form's case and number, 'compound member', or
'unknown'); `contexts_by_case` keeps two lines per case. Participles get sheets by their own forms; verbs and
function words return status 'unsupported'. Every session sheet and parallels result has a `status`: ok |
empty | unsupported | ambiguous | missing_source. The Gītā places carry their half-verse text.

Query functions
---------------
session_sheet(lemma, members=None, max_chars=SESSION_MAX_CHARS, case=None) -> dict
    (2026-11-11: default 1,000 characters per word -- the brief form below that; `case` such as
    'saptamī bahu' adds `same_construction`, the epic lines whose form has that case.)
    The compact sheet the staged session shows at stage 4; see its docstring. It needs no Vidyut when the
    sheets are built (it reads OUT/manifest.json and OUT/sheets). Verbs, participles and function words return
    {"lemma", "kind", "skipped": reason}; a rare compound (≤ 5 epic verses, or no sheet) returns its members'
    sheets (madāśraya → āśraya); a duplicate returns {"same_as"} (asaṃśayam → asaṃśaya, bhūya → bhūyas).
    Its JSON is at most max_chars characters.

lemma_kind(lemma) -> (kind, reason)
    'noun', 'participle', 'verb' or 'function'. Participles (śatṛ, śānac, kta, ktvā, lyap, tumun … readings
    of the kosha with no plain-stem reading, or an -at stem whose present stem is a finite verb: yatat) get no
    sheet: present participles share their forms with finite verbs (yuñjate is a verb and the dative of
    yuñjat; 16% of the śatṛ participles' tokens, 74% of the -at stems', are also read as finite verbs by the
    kosha, a lower bound), and their meaning comes from the root record. Lexicalised participles the kosha
    lists as stems (yukta, mukta, avyakta, vartamāna) are nouns.

usage_sheet(lemma, members=None) -> dict
    Input. `lemma`: a nominal stem in IAST (any Unicode normalisation; NFC is applied), lower case, letters
    of the IAST alphabet only: "āśraya", "śaśin", "vibhāvasu", "jñānavijñāna". `members`: optional list of
    IAST member stems when the lemma is a compound (as the grammar layer analysed it); it is recorded and
    validated, and does not change the search (the compound is searched as one stem). When None, the
    members recorded by `build-sheets` from the grammar analyses are used, if any.
    Output. A dict (JSON-serialisable, IAST NFC strings):
      lemma, stem_slp1, genders, paradigm (number of forms), members;
      counts: the Mahābhārata constituted text outside the Gītā (6.23–6.40), as
          tokens / lines / verses, raw and with refrains collapsed (a line repeated verbatim elsewhere in
          the constituted text is counted once, at its first occurrence), by position, by form, by parvan
          (with the rate per 10,000 lines), by section; `epic_with_prefixed`: the same with the prefixed
          lexemes added (the study's measure: the stem anywhere); the same totals for the additions (star
          passages and appendices) and for the Gītā;
      excluded: hits dropped as another lexeme (upasarga + word), another word (the kosha reads the token
          only as another lemma), or an unvalidated compound, with counts and examples (never silent);
      partners: compound partners (preceding and following members) with counts;
      collocates: lemmatised words of the same verse ranked by Dunning G², each shared by at least 3
          verses (refrains collapsed), the 150 most common words of the epic excluded;
      contexts: 5 contrasting contexts (verse with its neighbours, speaker, section) from different
          parvans, and `closest_parallel`: the epic verse most like a Gītā verse that uses the word;
      verses: every epic verse with the word when there are ≤ 150 (for sense labelling), otherwise a
          stratified sample of 40 (proportional by parvan, spread within each);
      gita: the Gītā places (BhG chapter.verse, token, position), compound-aware; `prefixed_lexemes`: the
          places of an upasarga + the word (vyapāśraya for āśraya), kept apart; and the comparison with
          packets/concordance.json (listed, found, missed by the concordance, listed but not found);
      sections: the epic verses by section label (upaparvan; Mokṣadharma and Anugītā sub-sections);
      flags: rare, doctrinal_only, homonym_suspected, each with its reason;
      sources: the files read, with `path:line` loci on every quoted line; provisional: the lemma list
          note; timing.
    Invariants. Every quoted line is verbatim from its source file and carries `source` = "path:line".
      counts.epic.tokens = Σ counts.epic.by_position (excluded hits are not in it). A verse is a BORI
      verse unit (locus without its pāda letter; a speaker line belongs to its verse).
    Failures. ValueError for an empty or non-IAST lemma or member; FileNotFoundError when the index has
      not been built; RuntimeError when Vidyut is unavailable. A lemma with no hit returns a sheet with
      zero counts and flags.rare set; it is never an error.

gita_parallels(locus) -> dict
    Input. A Gītā verse "c.v" (BhG numbering, 1 ≤ c ≤ 18), e.g. "2.19".
    Output. {locus, mbh_locus, lines: [{locus, text, source}], epic: [...], upanisad: [...]}: each
      parallel has the Gītā half-verse, the other locus, its layer and section (epic) or work (Kaṭha,
      Śvetāśvatara), its text and `source` path:line, the method ("4-gram": a run of four words shared;
      "letters": ≥ 50% of the half-verse's 7-letter shingles shared, which finds compounds written
      differently) and the score.
    Failures. ValueError for a malformed locus or one outside the Gītā.

Method. Tokens are split on whitespace, ';' and '|'; punctuation stripped; an avagraha restored to a;
transliterated to SLP1 and keyed by pausal form (skey). A hit is any token containing the word's stem,
classified by what surrounds it (position): whole (an inflected form, Vidyut paradigm), fused (a form
joined by vowel sandhi to the next word), cmp_initial / cmp_medial / cmp_final (compound member; a
following member must be validated as a word of the epic or the kosha), negated (a-/an- + the word),
derivative (-vat, -mat, -tva, -tā, -maya, -tas). Excluded: prefixed (an upasarga makes another lexeme:
vijñāna for jñāna; ā-saṅga for saṅga), other (the kosha reads the token, or its part from the word's first
letter, only as another lexeme: bhāvayati, marutta, saṃgata, viśvakarman, vasuṃdharā), unvalidated (no
possible member before or after the word: vai-vasvata-, marudhan-vasu).
Junctions (audit 2026-11-10). A y/v before a vowel-initial word is a final i/u only when the restored word is
a word (api, hi; not sarv- → saru, puṇy- → puṇi). For a privative (a- + a stem far commoner than the
privative: akarman, not amarṣa or anīka) the a- must stand at the token's start, after a fused particle
(nā-, cā-, athā-) or after a word; X-a|karma is X-karma. A word the epic writes with a homorganic nasal
(saṅga) is not searched in the anusvāra spelling, which is sam- (saṃgata). An augment after an upasarga
(abhy-a-yuñjata) is not a negation. A merged vowel before a word of three letters or fewer (ambhas, artha)
is read only after a separate word (iva-ambhasi), not inside a compound (p|ārtha, X-ādya).
Measured precision (hand-labelled, 2026-11-10): 191 of 200 counted epic hits, 10 from each of 20 lemmas
(scratchpad wsC/sample.json); the errors are other lexemes with the word's letters (aṅgāra, niṣaṅga,
karmāra, dhūma-ruddha, marudhanvasu, viprāsaṅga) and fused words (sam-āyānti, somāya iti for māyā).
A vowel-initial word whose first vowel merged with the preceding word's last is found too (ivānalaḥ,
duṣpūreṇānalena, yogeśvara); a hit is dropped when a junction of two other words falls inside the word's
letters (darśana-lālasa, mukta-saṅga, pataṅga). Prototype: survey/corpora/code (139 of 140 sampled hits
correct); this module adds the consonant-stem compound forms (śaśi-, ātma-, mano-), the strong forms of
-at stems that Vidyut omits (bhagavān, mahān), a-adjectives' feminine, privative nir-/dur-/su- compounds,
the merged-vowel and junction rules, refrain collapsing, section labels, the Gītā comparison and the
parallels. Known limits: verbal lemmas (roots) and participles are not covered (lemma_kind); a stem whose
search base is under two letters raises ValueError; stems of two or three letters match noisily (see flags
and counts); a short vowel-initial word merged into a compound is missed (uttamāṅga for aṅga); a privative
merged into a dvandva or compound with a commoner base is missed (lābhālābhau for alābha).
"""
from __future__ import annotations

import argparse
import bisect
import functools
import hashlib
import json
import math
import os
import pickle
import re
import sys
import time
import unicodedata
from array import array
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]                                   # vt-gita-fix
PRAKRIYA = Path(os.environ.get("PRAKRIYA_ROOT", REPO.parent / "prakriya"))
MBH_REL = "corpus/acquisition-20261109/itihasa/mahabharata_bori_gretil"
MBH_FILES = {"c": f"{MBH_REL}/mahabharata_bori_constituted_iast.txt",
             "a": f"{MBH_REL}/mahabharata_bori_additions_iast.txt"}
UPANISADS = {"Kaṭha": "data/sources/sanskrit/vedic/kathopanisad_gretil.txt",
             "Śvetāśvatara": "data/sources/sanskrit/vedic/svetasvatara_upanisad_gretil.txt"}
KOSHA_DIR = PRAKRIYA / "tmp/vidyut-data/kosha"
PACKETS = REPO / "internal/gita_pipeline/packets"
OUT = Path(os.environ.get("USAGE_OUT", REPO / "internal/gita_pipeline/sources/usage"))
INDEX = OUT / "index.pkl"
INDEX_VERSION = 1

GITA_RE = re.compile(r"^6\.(2[3-9]|3\d|40)\.")
RARE_MAX_VERSES = 5
DOCTRINAL_SHARE = 0.8
HOMONYM_SHARE = 0.2
LABEL_ALL_MAX = 150
LABEL_SAMPLE = 40
N_CONTEXTS = 5
N_COMMON = 150
MIN_COLLOCATE_VERSES = 3
PROVISIONAL = ("Provisional lemma list (2026-11-10): the union of packets/concordance.json and inventory.json "
               "keys (content, nominal) and the compound members of packets/analyses.sqlite, built before the "
               "grammar fixes (B1). A lemma with no Gītā place found here is rejected as junk.")

# ---------------------------------------------------------------- sections (survey/corpora: upaparvans.py,
# checked to cover each adhyāya once; least certain boundaries 1.199, 5.138/147, 9.29) and the Mokṣadharma
# and Anugītā sub-sections of catalogue.json.
PARVAN = {1: "Ādi", 2: "Sabhā", 3: "Āraṇyaka", 4: "Virāṭa", 5: "Udyoga", 6: "Bhīṣma", 7: "Droṇa", 8: "Karṇa",
          9: "Śalya", 10: "Sauptika", 11: "Strī", 12: "Śānti", 13: "Anuśāsana", 14: "Āśvamedhika",
          15: "Āśramavāsika", 16: "Mausala", 17: "Mahāprasthānika", 18: "Svargārohaṇa"}
UPAPARVANS = [
    (1, 1, 1, "Anukramaṇī"), (1, 2, 2, "Parvasaṃgraha"), (1, 3, 3, "Pauṣya"), (1, 4, 12, "Pauloma"),
    (1, 13, 53, "Āstīka"), (1, 54, 58, "Aṃśāvataraṇa"), (1, 59, 123, "Sambhava"), (1, 124, 138, "Jatugṛha"),
    (1, 139, 143, "Hiḍimbavadha"), (1, 144, 152, "Bakavadha"), (1, 153, 173, "Caitraratha"),
    (1, 174, 181, "Svayaṃvara"), (1, 182, 191, "Vaivāhika"), (1, 192, 198, "Viduragamana"),
    (1, 199, 199, "Rājyalābha"), (1, 200, 210, "Arjunavanavāsa"), (1, 211, 212, "Subhadrāharaṇa"),
    (1, 213, 213, "Haraṇāharaṇa"), (1, 214, 225, "Khāṇḍavadāha"),
    (2, 1, 11, "Sabhā"), (2, 12, 17, "Mantra"), (2, 18, 22, "Jarāsaṃdhavadha"), (2, 23, 29, "Digvijaya"),
    (2, 30, 32, "Rājasūyika"), (2, 33, 36, "Arghābhiharaṇa"), (2, 37, 42, "Śiśupālavadha"), (2, 43, 65, "Dyūta"),
    (2, 66, 72, "Anudyūta"),
    (3, 1, 11, "Āraṇyaka"), (3, 12, 12, "Kirmīravadha"), (3, 13, 37, "Arjunābhigamana"), (3, 38, 41, "Kairāta"),
    (3, 42, 79, "Indralokābhigamana"), (3, 80, 153, "Tīrthayātrā"), (3, 154, 154, "Jaṭāsuravadha"),
    (3, 155, 172, "Yakṣayuddha"), (3, 173, 178, "Ājagara"), (3, 179, 221, "Mārkaṇḍeyasamāsyā"),
    (3, 222, 224, "Draupadīsatyabhāmāsaṃvāda"), (3, 225, 243, "Ghoṣayātrā"), (3, 244, 244, "Mṛgasvapnodbhava"),
    (3, 245, 247, "Vrīhidrauṇika"), (3, 248, 283, "Draupadīharaṇa"), (3, 284, 294, "Kuṇḍalāharaṇa"),
    (3, 295, 299, "Āraṇeya"),
    (4, 1, 12, "Pāṇḍavapraveśa"), (4, 13, 23, "Kīcakavadha"), (4, 24, 62, "Goharaṇa"), (4, 63, 67, "Vaivāhika"),
    (5, 1, 19, "Senodyoga"), (5, 20, 32, "Saṃjayayāna"), (5, 33, 41, "Prajāgara"), (5, 42, 45, "Sanatsujāta"),
    (5, 46, 69, "Yānasaṃdhi"), (5, 70, 137, "Bhagavadyāna"), (5, 138, 146, "Karṇopanivāda"),
    (5, 147, 152, "Abhiniryāṇa"), (5, 153, 156, "Bhīṣmābhiṣecana"), (5, 157, 160, "Ulūkadūtāgamana"),
    (5, 161, 169, "Rathātirathasaṃkhyā"), (5, 170, 197, "Ambopākhyāna"),
    (6, 1, 11, "Jambūkhaṇḍavinirmāṇa"), (6, 12, 13, "Bhūmi"), (6, 14, 40, "Bhagavadgītā"),
    (6, 41, 117, "Bhīṣmavadha"),
    (7, 1, 15, "Droṇābhiṣeka"), (7, 16, 31, "Saṃśaptakavadha"), (7, 32, 51, "Abhimanyuvadha"),
    (7, 52, 60, "Pratijñā"), (7, 61, 121, "Jayadrathavadha"), (7, 122, 154, "Ghaṭotkacavadha"),
    (7, 155, 165, "Droṇavadha"), (7, 166, 173, "Nārāyaṇāstramokṣa"),
    (8, 1, 69, "Karṇa"),
    (9, 1, 16, "Śalyavadha"), (9, 17, 28, "Hradapraveśa"), (9, 29, 53, "Tīrthayātrā"), (9, 54, 64, "Gadāyuddha"),
    (10, 1, 9, "Sauptika"), (10, 10, 18, "Aiṣīka"),
    (11, 1, 8, "Jalapradānika"), (11, 9, 25, "Strīvilāpa"), (11, 26, 27, "Śrāddha"),
    (12, 1, 128, "Rājadharma"), (12, 129, 167, "Āpaddharma"), (12, 168, 353, "Mokṣadharma"),
    (13, 1, 152, "Dānadharma"), (13, 153, 154, "Bhīṣmasvargārohaṇa"),
    (14, 1, 15, "Āśvamedhika (opening)"), (14, 16, 50, "Anugītā"), (14, 51, 96, "Āśvamedhika (the horse sacrifice)"),
    (15, 1, 35, "Āśramavāsa"), (15, 36, 44, "Putradarśana"), (15, 45, 47, "Nāradāgamana"),
    (16, 1, 9, "Mausala"), (17, 1, 3, "Mahāprasthānika"), (18, 1, 5, "Svargārohaṇa"),
]
SUBSECTIONS = [
    (12, 168, 174, "Renunciation tales (Senajit, the father and son, Bodhya, the python vow)"),
    (12, 175, 185, "Bhṛgu–Bharadvāja"), (12, 186, 193, "Conduct; adhyātma; dhyānayoga; the reciter"),
    (12, 194, 199, "Manu–Bṛhaspati"), (12, 200, 202, "Kṛṣṇa as Puṇḍarīkākṣa"),
    (12, 203, 210, "Guru–śiṣya (Vārṣṇeyādhyātma)"), (12, 211, 212, "Pañcaśikha–Janaka"),
    (12, 213, 221, "Self-restraint; Śakra–Prahrāda; Bali; Namuci; Śrī"), (12, 222, 223, "Jaigīṣavya–Devala; Nārada"),
    (12, 224, 247, "Vyāsa–Śuka"), (12, 248, 250, "The origin of Death"), (12, 251, 257, "Tulādhāra–Jājali"),
    (12, 258, 263, "Cirakārin; Dyumatsena–Satyavat; Kapila–Syūmaraśmi"),
    (12, 264, 269, "Sacrifice without killing; nirveda; Asita Devala"), (12, 270, 274, "Vṛtra; Jvara"),
    (12, 275, 288, "Nārada–Samaṅga; Parāśaragītā"), (12, 289, 290, "Sāṃkhya and Yoga"),
    (12, 291, 296, "Vasiṣṭha–Karāla Janaka"), (12, 297, 306, "Yājñavalkya–Janaka"),
    (12, 307, 308, "Sulabhā–Janaka"), (12, 309, 320, "Śuka"), (12, 321, 339, "Nārāyaṇīya"),
    (12, 340, 353, "The gleaner and the nāga"),
    (14, 16, 19, "Anugītā proper (the siddha and Kāśyapa)"), (14, 20, 34, "Brāhmaṇagītā"),
    (14, 35, 50, "Guru–śiṣya (Brahmā and the ṛṣis)"),
]
DOCTRINAL = {"Mokṣadharma", "Anugītā", "Sanatsujāta", "Bhagavadgītā"}
_UPA = {(p, x): n for p, a, b, n in UPAPARVANS for x in range(a, b + 1)}
_SUB = {(p, x): f"{n} ({p}.{a}–{b})" for p, a, b, n in SUBSECTIONS for x in range(a, b + 1)}


def section(locus: str) -> dict:
    """The section of a Mahābhārata locus ('12.297.10a', '1.3.8*192_1'): parvan, upaparvan, sub-section
    (Mokṣadharma and Anugītā only) and a one-line label. Front matter (adhyāya 0) is '(front matter)'."""
    m = re.match(r"(\d+)\.(\d+)", locus)
    if not m:
        raise ValueError(f"not a Mahābhārata locus: {locus!r}")
    return _section(int(m.group(1)), int(m.group(2)))


@functools.lru_cache(maxsize=None)
def _section(p: int, a: int) -> dict:
    upa = _UPA.get((p, a), "(front matter)" if a == 0 else "?")
    sub = _SUB.get((p, a))
    if p == 6 and 14 <= a <= 22:
        sub = "the frame: Saṃjaya's report (6.14–22)"
    label = f"{PARVAN.get(p, '?')} › {upa}" + (f" › {sub}" if sub else "")
    doctrinal = upa in DOCTRINAL and not (p == 6 and a < 23)
    return {"parvan": p, "parvan_name": PARVAN.get(p, "?"), "upaparvan": upa, "subsection": sub, "label": label,
            "doctrinal": doctrinal}


# ---------------------------------------------------------------- normalisation and keys
_CONS = "kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzsh"
_VOWELS = "aAiIuUfFxXeEoO"
_FINAL_STOP = {"d": "t", "g": "k", "b": "p", "q": "w", "c": "t", "j": "t", "l": "t"}
IAST_LETTERS = set("aāiīuūṛṝḷḹeoṃḥkhgṅcjñṭḍṇtdnpbmyrlvśṣs")
TOK = re.compile(r"[^\s;|]+")
PUNCT = ".,;:|!?()[]\"“”*+-0123456789/="


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


_lipi = None


def _vidyut():
    global _lipi
    if _lipi is None:
        try:
            from vidyut.lipi import Scheme, transliterate
        except ImportError as e:            # pragma: no cover - environment failure
            raise RuntimeError("vidyut is not importable: run with /Users/eeshan/Dev/prakriya/tmp/vidyut-venv/bin/python") from e
        _lipi = (transliterate, Scheme)
    return _lipi


def to_slp(iast: str) -> str:
    """IAST → SLP1. Vidyut reads every "oṃ" as the syllable ॐ (oṃkāra → AUMkAra, bhavatoṃ → BavatAUM);
    no Sanskrit word has ā + u + ṃ, so AUM is put back as oM."""
    tr, S = _vidyut()
    return tr(iast, S.Iast, S.Slp1).replace("AUM", "oM")


def to_iast(slp: str) -> str:
    tr, S = _vidyut()
    return nfc(tr(slp, S.Slp1, S.Iast))


def check_iast(word: str, what: str = "lemma") -> str:
    """NFC, lower-cased IAST; ValueError when empty or containing a non-IAST character."""
    if not isinstance(word, str):
        raise ValueError(f"{what} must be a string, got {type(word).__name__}")
    w = nfc(word.strip()).lower()
    if len(w) < 2:
        raise ValueError(f"{what} {word!r}: empty or a single letter")
    bad = sorted({c for c in w if c not in IAST_LETTERS})
    if bad:
        raise ValueError(f"{what} {word!r}: characters outside the IAST alphabet: {bad}")
    return w


@functools.lru_cache(maxsize=1 << 20)
def skey(t: str) -> str:
    """Pausal key of an SLP1 token: final -s/-r → -ḥ, -o → -aḥ, -ṃ → -m, a final voiced stop devoiced; -ṃs,
    -ṃś, -ṃṣ, -ṃl, -ñ before t/c/ṭ/l/j/ś restored to -n; a nasal before a consonant written as anusvāra."""
    t = re.sub(r"(?<=[aAiIuU])(MS|Ms|Mz|Ml|Y)$", "n", t) if len(t) > 3 else t
    if len(t) > 2:
        if t[-1] in "sSz" and t[-2] in _VOWELS:
            t = t[:-1] + "H"
        elif t[-1] == "r" and t[-2] in "iIuUeEoO":
            t = t[:-1] + "H"
        elif t[-1] == "o":
            t = t[:-1] + "aH"
        elif t[-1] == "M":
            t = t[:-1] + "m"
        elif t[-1] in _FINAL_STOP and t[-2] in _VOWELS:
            t = t[:-1] + _FINAL_STOP[t[-1]]
        elif t.endswith("nn"):
            t = t[:-1]
    return re.sub(rf"[NYRnm](?=[{_CONS}])", "M", t)


def surface_iast(tok: str) -> str:
    t = nfc(tok).strip(PUNCT).lower()
    if t.startswith("'"):
        t = "a" + t[1:]
    return t.replace("'", "")


def unit_of(locus: str, layer: str) -> str:
    if layer == "c":
        return re.sub(r"[a-zA-Z]+$", "", locus)
    return locus.rsplit("_", 1)[0]


def bhg_of(mbh_locus: str) -> str:
    """6.24.19a -> 2.19 (BhG c.v = MBh 6.(22+c).v)."""
    _, a, v = mbh_locus.split(".")[:3]
    return f"{int(a) - 22}.{re.sub(r'[^0-9]', '', v)}"


def mbh_of(bhg: str) -> str:
    m = re.fullmatch(r"(\d{1,2})\.(\d{1,3})", (bhg or "").strip())
    if not m or not 1 <= int(m.group(1)) <= 18:
        raise ValueError(f"Gītā locus {bhg!r}: expected 'chapter.verse' with chapter 1–18")
    return f"6.{int(m.group(1)) + 22}.{int(m.group(2))}"


# ---------------------------------------------------------------- kosha
class Kosha:
    """vidyut.kosha readings, per process (the Rust object is not shared across a fork)."""
    _pid = None
    _k = None

    @classmethod
    def get(cls, slp: str):
        if cls._k is None or cls._pid != os.getpid():
            try:
                from vidyut.kosha import Kosha as K
            except ImportError as e:        # pragma: no cover
                raise RuntimeError("vidyut.kosha is not importable") from e
            if not KOSHA_DIR.exists():
                raise FileNotFoundError(f"Vidyut kosha data missing: {KOSHA_DIR}")
            cls._k, cls._pid = K(str(KOSHA_DIR)), os.getpid()
        return cls._k.get(re.sub("H$", "s", slp))

    @classmethod
    def readings(cls, slp: str) -> set[tuple[str, str]]:
        """{(kind, stem)}: kind 'basic' (stem = pratipadika text), 'krt' (stem = root), 'tin' (root)."""
        out = set()
        for e in cls.get(slp):
            pe = getattr(e, "pratipadika_entry", None)
            if pe is None:
                out.add(("tin", e.lemma or ""))
            elif type(pe).__name__.endswith("Basic"):
                out.add(("basic", pe.pratipadika.text))
            else:
                out.add(("krt", e.lemma or ""))
        return out

    @classmethod
    def lingas(cls, slp_form: str, stem: str) -> set[str]:
        out = set()
        for e in cls.get(slp_form):
            pe = getattr(e, "pratipadika_entry", None)
            if pe is not None and type(pe).__name__.endswith("Basic") and pe.pratipadika.text == stem:
                out.update(str(x) for x in pe.lingas)
        return out


_HOMORGANIC = [("kKgG", "N"), ("cCjJ", "Y"), ("wWqQ", "R"), ("tTdD", "n"), ("pPbB", "m")]


def anusvara(s: str) -> str:
    """A nasal before a consonant written as anusvāra (the other spelling of the epic's text)."""
    return re.sub(rf"[NYRnm](?=[{_CONS}])", "M", s)


def written(key: str) -> str:
    """The key with an internal anusvāra before a stop written as the homorganic nasal (the kosha's spelling)."""
    for stops, nas in _HOMORGANIC:
        key = re.sub(rf"M(?=[{stops}])", nas, key)
    return key


def group_of(key: str, vocab=None) -> str:
    """A collocate's lemma group: the plain stem the kosha gives for the key ('=jYAna'); when it gives an
    -a stem and an -as stem (mana / manas, yoga / yogas), the one whose distinctive forms the epic uses
    more; else the longest stem the key begins with; else the one root of all its verbal readings ('√gam');
    else the pausal key itself."""
    rs = Kosha.readings(key) | Kosha.readings(written(key))
    basics = {s for k, s in rs if k == "basic"}
    if len(basics) == 2 and vocab is not None:
        a, b = sorted(basics, key=len)
        if b == a + "s" and a.endswith("a"):
            n_as = sum(len(vocab.get(b + e, ())) for e in ("A", "e", "aH", "i", "Am", "u", "oH", "AM", "as"))
            n_a = sum(len(vocab.get(a[:-1] + e, ())) for e in ("ena", "eRa", "Aya", "An", "AnAm", "ARAm", "ezu", "E", "EH"))
            n_a += len(vocab.get(a + "sya", ()))
            if n_as != n_a:
                basics = {b if n_as > n_a else a}
    if len(basics) > 1:
        w = written(re.sub("H$", "s", key))
        pref = sorted((x for x in basics if w.startswith(x[:-1] if x[-1] in "aAiIuU" else x)), key=len)
        basics = {pref[-1]} if pref and (len(pref) == 1 or len(pref[-1]) > len(pref[-2])) else basics
    if len(basics) == 1:
        return "=" + basics.pop()
    roots = {s for k, s in rs if k != "basic"}
    if not basics and len(roots) == 1:
        return "√" + roots.pop()
    return key


# ---------------------------------------------------------------- index build
def _read_mbh():
    """[(locus, layer, text, file_id, lineno)] for the constituted text then the additions."""
    rows = []
    for fid in ("c", "a"):
        path = PRAKRIYA / MBH_FILES[fid]
        if not path.exists():
            raise FileNotFoundError(f"Mahābhārata source missing: {path}")
        for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not raw.strip():
                continue
            parts = raw.split("\t")
            locus, text = parts[0], nfc(parts[-1].strip())
            layer = "c" if fid == "c" else ("@" if "@" in locus else "*")
            rows.append((locus, layer, text, fid, n))
    return rows


def _read_upanisad(work: str):
    """Half-verse lines of a GRETIL Upaniṣad after '# Text': [(locus 'Kaṭha 2.18', text, lineno)]."""
    path = REPO / UPANISADS[work]
    if not path.exists():
        raise FileNotFoundError(f"Upaniṣad source missing: {path}")
    out, pend, started = [], [], False
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if raw.strip() == "# Text":
            started = True
            continue
        if not started:
            continue
        line = nfc(raw.strip())
        if not line:
            pend = []
            continue
        m = re.search(r"//\s*(?:kau|SvetUp)_(\d+)\.(\d+)\s*(?://)?\s*$", line)
        pend.append((re.sub(r"//.*$", "", line).strip(" /"), n))
        if m:
            loc = f"{work} {m.group(1)}.{m.group(2)}"
            for text, ln in pend:
                if text:
                    out.append((loc, text, ln))
            pend = []
    return out


def _tokens(text: str) -> list[str]:
    out = []
    for tok in TOK.findall(text):
        s = surface_iast(tok)
        if s and all(c in IAST_LETTERS for c in s):
            out.append(to_slp(s))
    return out


def _parallels(lines, unit, keys_of_line, slp_of_line):
    """Gītā half-verses shared with the rest of the epic and with Kaṭha and Śvetāśvatara."""
    def grams(ks, n=4):
        return {tuple(ks[i:i + n]) for i in range(len(ks) - n + 1)}

    def shingles(s, n=7):
        return {s[i:i + n] for i in range(len(s) - n + 1)}

    gl = [i for i, l in enumerate(lines) if l[1] == "c" and GITA_RE.match(l[0]) and not l[2].endswith("uvāca")]
    gidx, sidx, gsh = defaultdict(set), defaultdict(set), {}
    for i in gl:
        for g in grams(keys_of_line[i]):
            gidx[g].add(i)
        sh = shingles(slp_of_line[i])
        gsh[i] = len(sh)
        for s in sh:
            sidx[s].add(i)

    def match(ks, s):
        found = {}
        for g in grams(ks):
            for i in gidx.get(g, ()):
                found[i] = ("4-gram", 1.0)
        cnt = Counter()
        for x in shingles(s):
            for i in sidx.get(x, ()):
                cnt[i] += 1
        for i, c in cnt.items():
            sc = c / max(1, gsh[i])
            if sc >= 0.5 and i not in found:
                found[i] = ("letters", round(sc, 2))
            elif i in found and found[i][0] == "4-gram":
                found[i] = ("4-gram", round(max(sc, 0.0), 2))
        return found

    out = defaultdict(list)
    for j, l in enumerate(lines):
        if l[1] == "c" and GITA_RE.match(l[0]):
            continue
        for i, (meth, sc) in match(keys_of_line[j], slp_of_line[j]).items():
            out[lines[i][0]].append({"kind": "epic", "other": l[0], "layer": l[1], "line": j, "method": meth, "score": sc})
    for work in UPANISADS:
        for loc, text, ln in _read_upanisad(work):
            ks = [skey(t) for t in _tokens(text)]
            for i, (meth, sc) in match(ks, "".join(ks)).items():
                out[lines[i][0]].append({"kind": "upanisad", "other": loc, "work": work, "text": text,
                                         "source": f"{UPANISADS[work]}:{ln}", "method": meth, "score": sc})
    return dict(out), len(gl)


def build_index(path: Path = INDEX) -> dict:
    """Build the corpus index and write it to `path`. Returns the build statistics."""
    t0 = time.time()
    rows = _read_mbh()
    lines = [(r[0], r[1], r[2]) for r in rows]
    src = array("I", [r[4] for r in rows])
    fid = bytes(0 if r[3] == "c" else 1 for r in rows)
    unit = [unit_of(r[0], r[1]) for r in rows]
    vocab = defaultdict(lambda: array("I"))
    unit_keys = defaultdict(set)
    keys_of_line, slp_of_line = [], []
    for i, (locus, layer, text) in enumerate(lines):
        toks = _tokens(text)
        for s in toks:
            vocab[s].append(i)
        ks = [skey(s) for s in toks]
        keys_of_line.append(ks)
        slp_of_line.append("".join(ks))
        unit_keys[unit[i]].update(ks)
    t_tok = time.time() - t0
    pkey = defaultdict(list)
    for s in vocab:
        pkey[skey(s)].append(s)
    # refrains: a constituted line repeated verbatim (first occurrence kept)
    first, refrain_of = {}, {}
    rep_groups = Counter()
    for i, (locus, layer, text) in enumerate(lines):
        if layer != "c":
            continue
        k = " ".join(keys_of_line[i])
        if k in first:
            refrain_of[i] = first[k]
            rep_groups[first[k]] += 1
        else:
            first[k] = i
    # lemma groups and document frequencies over constituted verse units outside the Gītā
    cunits = {u for i, u in enumerate(unit) if lines[i][1] == "c" and not GITA_RE.match(lines[i][0])}
    all_keys = {k for u in cunits for k in unit_keys[u]}
    key_group = {k: group_of(k, vocab) for k in all_keys}
    group_df = Counter()
    for u in cunits:
        group_df.update({key_group[k] for k in unit_keys[u]})
    common = [g for g, _ in group_df.most_common(N_COMMON)]
    parallels, n_gita_lines = _parallels(lines, unit, keys_of_line, slp_of_line)
    parvan_lines = Counter(int(l[0].split(".")[0]) for l in lines if l[1] == "c" and not GITA_RE.match(l[0]))
    data = {"version": INDEX_VERSION, "lines": lines, "src": src, "fid": fid, "unit": unit,
            "vocab": dict(vocab), "pkey": dict(pkey), "unit_keys": {u: frozenset(v) for u, v in unit_keys.items()},
            "refrain_of": refrain_of, "key_group": key_group, "group_df": dict(group_df), "common": common,
            "n_units": len(cunits), "parallels": parallels, "parvan_lines": dict(parvan_lines),
            "built": time.strftime("%Y-%m-%d %H:%M:%S")}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
    tmp.replace(path)
    stats = {"lines": len(lines), "constituted": sum(1 for l in lines if l[1] == "c"),
             "additions": sum(1 for l in lines if l[1] != "c"), "verse_units_epic": len(cunits),
             "surface_types": len(vocab), "pausal_keys": len(pkey),
             "refrain_lines_recurring": len(rep_groups), "refrain_lines_covered": sum(rep_groups.values()) + len(rep_groups),
             "gita_halfverses": n_gita_lines,
             "gita_halfverses_with_epic_parallel": sum(1 for v in parallels.values() if any(p["kind"] == "epic" for p in v)),
             "gita_halfverses_with_epic_4gram": sum(1 for v in parallels.values() if any(p["kind"] == "epic" and p["method"] == "4-gram" for p in v)),
             "gita_halfverses_with_upanisad_parallel": sum(1 for v in parallels.values() if any(p["kind"] == "upanisad" for p in v)),
             "tokenise_sec": round(t_tok, 1), "build_sec": round(time.time() - t0, 1), "bytes": path.stat().st_size}
    (path.parent / "index_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    return stats


# ---------------------------------------------------------------- paradigms and stems
_ENG = {}
_PARA: dict[str, set[str]] = {}
_CANON: dict[int, set[str]] = {}             # id(paradigm with both spellings) -> the forms as Vidyut derives them


def _subanta(stem: str, gender: str) -> set[str]:
    try:
        import vidyut.prakriya as V
    except ImportError as e:                # pragma: no cover
        raise RuntimeError("vidyut.prakriya is not importable") from e
    pid = os.getpid()
    if _ENG.get("pid") != pid:
        _ENG.update(pid=pid, eng=V.Vyakarana())
    eng = _ENG["eng"]
    lin = {"m": V.Linga.Pum, "f": V.Linga.Stri, "n": V.Linga.Napumsaka}[gender]
    prati = V.Pratipadika.nyap(stem) if (gender == "f" and stem[-1] in "AI") else V.Pratipadika.basic(stem)
    out = set()
    for vib in ("Prathama", "Dvitiya", "Trtiya", "Caturthi", "Panchami", "Sasthi", "Saptami", "Sambodhana"):
        for vac in ("Eka", "Dvi", "Bahu"):
            try:
                out.update(x.text for x in eng.derive(V.Pada.Subanta(prati, lin, getattr(V.Vibhakti, vib), getattr(V.Vacana, vac))))
            except BaseException:          # Vidyut raises PanicException for underivable combinations
                pass
    return out


def genders_of(stem: str) -> tuple[list[str], dict]:
    """The genders whose forms are searched, and why.
    -ā/-ī/-ū stems: feminine. -a stems: masculine and neuter (a compound's final member takes the gender of
    what it qualifies); feminine -ā as well when the kosha lists the stem as feminine too (an adjective:
    puṇya, puṇyā). Other stems: all three."""
    if stem[-1] in "AIU":
        return ["f"], {"rule": "long-vowel stem: feminine"}
    if stem[-1] != "a":
        return ["m", "f", "n"], {"rule": "consonant, -i, -u or -ṛ stem: all genders"}
    lingas = set()
    for probe in (stem + "s", stem + "m", stem[:-1] + "A"):
        lingas |= Kosha.lingas(probe, stem)
    if "strI" in lingas or any(k == "krt" for k, _ in Kosha.readings(stem + "s")) and not lingas:
        return ["m", "n", "f"], {"rule": "-a adjective or participle: masculine, neuter and feminine -ā", "kosha_lingas": sorted(lingas)}
    return ["m", "n"], {"rule": "-a stem: masculine and neuter", "kosha_lingas": sorted(lingas)}


def paradigm(stem: str, genders: list[str]) -> set[str]:
    key = f"{stem}|{','.join(genders)}"
    if key not in _PARA:
        out = set()
        for g in genders:
            out |= _subanta(stem[:-1] + "A" if (g == "f" and stem.endswith("a")) else stem, g)
        if stem.endswith("at") and len(stem) > 3:
            out |= strong_at_forms(stem)
            if "f" in genders:
                out |= _subanta(stem + "I", "f")
        # Vidyut derives some stray stems for an unusual gender (bhūman f. -> bhā-): keep the stem's own forms
        out = {f for f in out if written(f).startswith(written(stem)[:2])}
        sp = set()
        for f in out:
            sp.add(f)
            sp.add(anusvara(f))
        _PARA[key] = sp
        _CANON[id(sp)] = out
    return _PARA[key]


_HEADS_CORE: dict[tuple, list[str]] = {}


def strong_at_forms(stem: str) -> set[str]:
    """The strong forms of an -at stem, which Vidyut's plain stem does not derive (it gives bhagavat,
    bhagavatā …, never bhagavān): -vat/-mat and mahat with ā (bhagavān, bhagavantam, mahān), participles
    and the rest with a (gacchan, gacchantam); both series are added, the impossible one matches nothing.
    The neuter plural -anti and the feminine -antī are included."""
    x = stem[:-2]
    out = set()
    for a in ("A", "a"):
        out |= {x + a + "n", x + a + "ntam", x + a + "ntO", x + a + "ntau", x + a + "ntaH", x + a + "nti"}
    out |= {x + "an", x + "antI", x + "antIm", x + "antyA", x + "antyAH", x + "antInAm"}
    return out


def compound_heads(stem: str) -> list[str]:
    """How the stem is written as a compound's non-final member: -an → -a (ātma-), -in → -i (śaśi-),
    -as → -o/-aḥ/-as (mano-), -is/-us → -ir/-iḥ, -at → -ad, -ṛ → -ṛ/-r, other stops voiced or not."""
    s = stem
    heads = {s}
    if s.endswith("an") and len(s) > 3:
        heads = {s[:-1]}  # ātman -> Atma; but keep the full stem too for rare uses (Atmanā is a form anyway)
    elif s.endswith("in") and len(s) > 3:
        heads = {s[:-1]}
    elif s.endswith("as"):
        heads = {s[:-2] + x for x in ("as", "aH", "aS", "az", "o")}
    elif s.endswith(("is", "us")):
        heads = {s[:-1] + x for x in ("s", "H", "S", "z", "r")}
    elif s.endswith(("at", "ad")):
        heads = {s[:-1] + "t", s[:-1] + "d", s[:-1] + "c", s[:-1] + "j", s[:-1] + "n"}
        if s == "mahat":
            heads |= {"mahA"}
    elif s.endswith("f"):
        heads = {s, s[:-1] + "r"}
    elif s[-1] in "kgcjwqtdpb":
        heads = {s, s[:-1] + _FINAL_STOP.get(s[-1], s[-1]), s[:-1] + {"k": "g", "t": "d", "p": "b", "w": "q"}.get(s[-1], s[-1])}
        if s[-1] in "cj":
            heads |= {s[:-1] + "k", s[:-1] + "g"}
    elif s[-1] in "Sz":
        heads = {s, s[:-1] + "k", s[:-1] + "g", s[:-1] + "w", s[:-1] + "q"}
    core = sorted(heads, key=len, reverse=True)
    heads = {x for h in heads for x in (h, written(h), anusvara(h))}
    out = sorted(heads, key=len, reverse=True)
    _HEADS_CORE[tuple(out)] = core
    return out


# ---------------------------------------------------------------- the index and the classifier
MERGE = {"a": {"A": "aA", "y": "iI", "v": "uU"}, "i": {"e": "aA", "I": "iI"}, "I": {"e": "aA", "I": "iI"},
         "u": {"o": "aA", "U": "uU"}, "U": {"o": "aA", "U": "uU"}, "e": {"E": "aA"}, "o": {"O": "aA"}}
FUSE_PARTICLES = {"iva", "ca", "na", "eva", "vA", "taTA", "yaTA", "iti", "api", "hi", "tu", "sma", "tatra", "yatra",
                  "atra", "punar", "aTa", "tadA", "yadA", "sadA", "iha", "tataH", "evam", "ati", "naiva", "caiva"}
PARTICLE_FUSED = {"c", "n", "ev", "v", "t", "y", "sm", "h", "iv", "ap", "tatr", "yatr", "atr", "ad", "tad", "yad",
                  "cA", "nA", "evA", "vA", "tadA", "yadA", "taTA", "yaTA", "sA"}
PRONOMINAL = {"mad", "tad", "tvad", "yad", "asmad", "yuzmad", "etad", "kad", "anyad", "mat", "tat", "tvat", "yat"}
PRIVATIVE = {"a", "an", "nir", "nis", "niz", "niH", "niS"}
QUALIFIERS = {"dur", "dus", "duz", "duH", "duS", "su"}
UPASARGAS = ["vy", "ny", "aBy", "praty", "pary", "aDy", "anv", "pra", "parA", "apa", "sam", "saM", "san", "anu", "ava", "nis", "niz", "nir", "dus", "duz", "dur", "vi",
             "AN", "A", "ni", "aDi", "api", "ati", "su", "ud", "ut", "uj", "aBi", "prati", "pari", "upa",
             "prAdur", "prAduz", "prAdus", "Avir", "AviS", "AviH"]
SHORT_FINALS = {"sTa", "ja", "jYa", "ga", "da", "pa", "ha", "Ga", "sTA", "jA", "gA", "dA", "vid", "vit", "zWa", "sT", "zW"}
TAS = {"to", "taH", "tas", "taS", "taz", "tar"}
DERIV_VOWEL = {"in", "ika", "ikA", "Iya", "Ina", "eya", "ya"}
FUSED_NEG = ("nA", "cA", "vA", "evA", "sA", "ivA", "aTA")    # a particle fused with a privative a-: nā-jñāna
NOT_MEMBER = {"vE", "ca", "hi", "tu", "sma", "ha", "iti", "eva", "iva", "api", "vA"}   # particles: never a member
IN_ENDINGS = {skey(x) for x in ("I", "inam", "inA", "ine", "inaH", "inoH", "inAm", "ini", "inO", "inA", "inaH", "iByAm",
                                 "iBiH", "iByaH", "izu", "inAm", "inI", "inIm", "inyA", "inyAH", "inyO", "inyaH", "inyAm",
                                 "inIzu", "inIByaH", "inIBiH", "inInAm")}
TADDHITA = ("tas", "vat", "vant", "van", "vAn", "mat", "mant", "man", "mAn", "tva", "tA", "tay", "maya", "mayI", "tara",
            "tama", "tarA", "tamA")
VOW = "aAiIuUfFeEoO"
FUSE = {"a": ["A", "e", "o", "E", "O", "ar"], "A": ["A", "e", "o", "E", "O", "ar"],
        "i": ["I"], "I": ["I"], "u": ["U"], "U": ["U"]}
RESTORE = {"A": ["a", "A"], "e": ["i", "I"], "o": ["u", "U"], "E": ["e", "E"], "O": ["o", "O"], "ar": ["f"],
           "I": ["i", "I"], "U": ["u", "U"]}
RANK = ["whole", "cmp_final", "fused", "cmp_initial", "cmp_medial", "negated", "derivative", "prefixed"]
COUNTED = ("whole", "fused", "cmp_initial", "cmp_medial", "cmp_final", "negated", "derivative")
EXCLUDED = ("prefixed", "other", "unvalidated")


class Index:
    def __init__(self, path: Path = INDEX):
        if not path.exists():
            raise FileNotFoundError(f"usage index not built: {path} (run: usage.py build-index)")
        t = time.time()
        with open(path, "rb") as f:
            d = pickle.load(f)
        if d.get("version") != INDEX_VERSION:
            raise FileNotFoundError(f"usage index {path} is version {d.get('version')}, expected {INDEX_VERSION}: rebuild it")
        self.__dict__.update(d)
        self.unit_lines = defaultdict(list)
        for i, u in enumerate(self.unit):
            self.unit_lines[u].append(i)
        self.common_set = set(self.common)
        self._sorted = sorted(self.vocab)
        self._rsorted = sorted(t[::-1] for t in self.vocab)
        self._known = {}
        self._stem_cache = {}
        self.ambiguous = {}                 # token -> why another segmentation is also possible (last word)
        self._cands_key, self._cands = None, []
        self.load_sec = round(time.time() - t, 2)

    # ---- quoting
    def source(self, i: int) -> str:
        return f"{MBH_FILES['c' if self.fid[i] == 0 else 'a']}:{self.src[i]}"

    def quote(self, i: int) -> dict:
        return {"locus": self.lines[i][0], "text": self.lines[i][2], "source": self.source(i)}

    # ---- lexical checks (prototype logic)
    def kosha_has(self, w: str) -> bool:
        return bool(Kosha.get(w))

    @staticmethod
    @functools.lru_cache(maxsize=None)
    def upasarga_chain(L: str) -> bool:
        """L is one or more upasargas (vi, pra, vipra, saṃpra, samā …)."""
        if not L:
            return True
        return any(L.startswith(u) and Index.upasarga_chain(L[len(u):]) for u in UPASARGAS)

    def ends_in_prefixed(self, L: str, forms) -> bool:
        for k in range(1, len(L) - 1):
            u = L[k:]
            if self.upasarga_chain(u) and len(u) > 1:
                if any(skey(u + f) in self.pkey or self.kosha_has(u + f) for f in forms):
                    return True
        return False

    def fused_upasarga(self, L: str, base: str) -> bool:
        """An upasarga whose final vowel has merged with the word's initial vowel (up+āśraya = upa-āśraya,
        vyap+āśraya = vi-apa-āśraya) or turned into a glide (praty+avāya = prati-avāya)."""
        absorbed = {"A": "aA", "I": "iI", "U": "uU", "e": "a", "o": "a", "E": "a", "O": "a"}.get(base[0], "")
        if not L or not absorbed or L[-1] in VOW:
            return False
        return any(self.upasarga_chain(L + v) for v in absorbed)

    @staticmethod
    def fused_prefixed(L: str) -> bool:
        for u in ("anu", "apa", "aBi", "ava", "aDi", "ati", "api", "upa", "ut", "ud", "ni"):
            for v in ("A", "o", "e"):
                if u[0] in "aui" and L.endswith(v + u[1:]) and len(L) > len(u):
                    if (u[0] == "a" and v == "A") or (u[0] == "u" and v == "o") or (u[0] == "i" and v == "e"):
                        return True
        return False

    def _fused_negation(self, L: str) -> bool:
        """a- fused with the preceding word: vedasyā-jñānāt = vedasya ajñānāt; patya-bhāve = pati abhāve."""
        if self.known_stem(L):
            return False
        if L.endswith("A") and len(L) >= 4 and L[:-1] + "a" in self.vocab:
            return True
        if L.endswith(("ya", "va")) and len(L) >= 4:
            if self.upasarga_chain(L[:-2] + ("i" if L[-2] == "y" else "u")):
                return False                # abhy-a-yuñjata: an upasarga and the augment of a verb
            if any(self.known_stem(L[-k:]) for k in range(3, len(L))):     # krūra-sva-bhāva, not krūrasu-abhāva
                return False
            return self.known_stem(L[:-2] + ("i" if L[-2] == "y" else "u"))
        return False

    def _shifted(self, T: str, L: str, base: str) -> bool:
        """The word's letters straddle a junction of two other words: L is no stem, but moving the boundary
        1–3 letters right gives a known stem and a word of the epic (saṃsparśa-śītena, not saṃspar-śaśi-)."""
        if len(L) < 3 or self.known_stem(L) or self.known_stem(L + "a"):
            return False
        p = len(L)
        for k in (1, 2, 3):
            L2, R2 = T[:p + k], T[p + k:]
            if len(R2) >= 3 and not R2.startswith(base) and R2 in self.vocab and self.known_stem(L2):
                return True
        for k in (1, 2):                    # mukta-saṅgaḥ, karmaphala-āsaṅgam: the junction is to the left
            L2, R2 = T[:p - k], T[p - k:]
            if R2[0] == "a" or len(L2) < 3 or len(R2) < 4:
                continue                    # a- + the word is its negation, not another word
            if (R2 in self.vocab or self.kosha_has(R2)) and (
                    self.known_stem(L2) or any(self.known_stem(L2[-j:]) for j in range(4, min(len(L2), 8) + 1))):
                return True
        return False

    def other_word(self, T: str, base: str) -> bool:
        """The kosha reads T, and never as a plain stem beginning with the word's base."""
        es = Kosha.get(T)
        if not es:
            return False
        for e in es:
            pe = getattr(e, "pratipadika_entry", None)
            if pe is not None and type(pe).__name__.endswith("Basic") and pe.pratipadika.text.startswith(base):
                return False
        return True

    @staticmethod
    def _taddhita(R: str) -> bool:
        """R is a taddhita suffix with at most a case ending: -vat, -vān, -vantaḥ, -mat, -tva, -tā, -maya, -tas."""
        if R in TAS:
            return True
        for r in {R, skey(R), re.sub(r"[MYNR]$", "n", R)}:
            for t in TADDHITA:
                if r.startswith(t) and len(r) - len(t) <= 4:
                    return True
        return False

    @staticmethod
    def _is_form(t: str, fkeys) -> bool:
        return skey(t) in fkeys

    def known(self, w: str) -> bool:
        if w in self._known:
            return self._known[w]
        self._known[w] = False              # guards the recursion below
        ok = False
        if len(w) >= 3 or w in SHORT_FINALS:
            if w in self.vocab or skey(w) in self.pkey or self.kosha_has(w):
                ok = True
            elif len(w) >= 6:
                # the next member begins another word of the epic (a further compound member follows) ...
                pre = w[:max(4, min(8, len(w) - 2))]
                j = bisect.bisect_left(self._sorted, pre)
                ok = j < len(self._sorted) and self._sorted[j].startswith(pre)
            if not ok and len(w) >= 6:
                # ... or ends another word of the epic (an attested compound-final member: -saṃnibham)
                r = w[::-1]
                j = bisect.bisect_left(self._rsorted, r)
                for k in range(j, min(j + 3, len(self._rsorted))):
                    v = self._rsorted[k]
                    if v.startswith(r) and v != r:
                        pre = v[len(r):][::-1]      # the word's letters before w (vaivasv|atakṣayam: none)
                        if any(self._stem_head(x) or any(self._stem_head(x[-n:]) for n in range(3, min(len(x), 8) + 1))
                               for x in (pre, pre + "a")):  # bāṣpa|ākulekṣaṇam: the member's a merged
                            ok = True
                            break
            if not ok and len(w) >= 6:
                # ... or is itself two members: a known stem and a known word (bala-pūtaḥ)
                ok = any(self.known_stem(w[:k]) and self.known(w[k:]) for k in range(3, len(w) - 2))
        self._known[w] = ok
        return ok

    def known_stem(self, x: str) -> bool:
        """x is a plain nominal stem of the kosha (read from x+s, x+m or x)."""
        if len(x) < 3:
            return False
        if x not in self._stem_cache:
            w = written(x)
            self._stem_cache[x] = any(k == "basic" and written(s) == w for e in ("s", "m", "")
                                      for k, s in Kosha.readings(x + e))
        return self._stem_cache[x]

    def _after(self, rest, heads, forms, fkeys, ffkeys=frozenset()):
        if skey(rest) in fkeys or rest in forms:
            return ("end", "", True)
        if skey(rest) in ffkeys:
            return ("end_f", "", True)
        for h in heads:
            if h[-1] == "a" and rest.startswith(h[:-1]) and skey(rest[len(h) - 1:]) in IN_ENDINGS:
                return ("deriv", rest[len(h) - 1:], True)
        if rest[-1:] in "yv" and (rest[:-1] + ("i" if rest[-1] == "y" else "u")) in forms:
            return ("end", "", True)
        key = (id(forms), tuple(heads))
        if self._cands_key != key:
            cands = [(h, "stem") for h in heads] + [(f, "fused") for f in forms if f[-1] in FUSE and f not in heads]
            self._cands = sorted(cands, key=lambda x: (-len(x[0]), x[1] != "stem"))
            self._cands_key = key
        for h, kind in self._cands:
            if rest[:1] != h[:1]:
                continue
            if kind == "stem" and rest.startswith(h) and len(rest) > len(h):
                R = rest[len(h):]
                if self._taddhita(R):
                    return ("deriv", R, True)
                if R[0] not in VOW or h[-1] not in VOW:
                    sk = skey(R)
                    short = sk[:3] in SHORT_FINALS or R[:2] in SHORT_FINALS or sk[:2] in SHORT_FINALS or R[:3] in SHORT_FINALS
                    ok = len(sk.rstrip("Hm")) >= 3 or short
                    return ("stem", R, short or (ok and self.known(R)))
            for j in FUSE.get(h[-1], []):
                pre = h[:-1] + j
                if rest.startswith(pre) and len(rest) > len(pre) + 1:
                    R = rest[len(pre):]
                    ok = sorted((v + R for v in RESTORE[j] if self.known(v + R)),
                                key=lambda x: (x not in self.vocab and skey(x) not in self.pkey, -len(x)))
                    return (kind, ok[0] if ok else RESTORE[j][0] + R, bool(ok))
            if h[-1] in "iIuU":
                semi = h[:-1] + ("y" if h[-1] in "iI" else "v")
                if rest.startswith(semi) and len(rest) > len(semi) and rest[len(semi)] in VOW:
                    R = rest[len(semi):]
                    return (kind, R, self.known(R))
        return None

    def _candidates(self, T: str, base: str):
        """(L as written, L restored, rest, merged) for each place the word can start in T. When the word
        begins with a vowel, the preceding word's final vowel may have merged with it (kāma + anala =
        kāmānala; duṣpūreṇa + analena = duṣpūreṇānalena; yoga + īśvara = yogeśvara): the merged letter is
        given back to the word and the left part is restored."""
        out = []
        bases = {base, anusvara(base)}
        for m in (m for b in bases for m in re.finditer(re.escape(b), T)):
            p = m.start()
            L, rest = T[:p], T[p:]
            Ld, merged = L, False
            if (L and base[0] in VOW and L[-1] not in VOW and L not in PRONOMINAL and L not in PRIVATIVE
                    and L not in QUALIFIERS and not self.upasarga_chain(L) and not self.known_stem(L)):
                g = self._glide_left(L) if (L[-1] in "yv" and len(L) > 1 and L[-2] not in VOW) else None
                if g:
                    Ld, merged = g, True
                elif base[0] == "A":        # a/ā + ā = ā: the left member's final vowel is in the word's ā
                    if self.known_stem(L + "A") and (L + "A") in self.vocab:
                        Ld = L + "A"
                    else:
                        Ld = next((L + v for v in "aA" if self.known_stem(L + v)),
                                  next((L + v for v in "aA" if (L + v) in self.vocab), L + "a"))
                    merged = True
            out.append((L, Ld, rest, merged))
        if base[0] in MERGE:
            for m in (m for b in bases for m in re.finditer(re.escape(b[1:]), T)):
                p = m.start()
                for mark, lefts in MERGE[base[0]].items():
                    q = p - len(mark)
                    if q >= 1 and T[q:p] == mark:
                        L = T[:q]
                        Ld = next((L + v for v in lefts if (L + v) in FUSE_PARTICLES), None) or \
                            next((L + v for v in lefts if self.known_stem(L + v)), None) or \
                            next((L + v for v in lefts if (L + v) in self.vocab), L + lefts[0])
                        out.append((L, Ld, base[0] + T[p:], True))
        return out

    # ---- the lexeme check: what the kosha reads a token as
    def _set_word(self, stem: str, heads: list[str]) -> None:
        """Per-word state of the classifier (one word at a time; the index is not shared across threads)."""
        self._stem = stem
        w = written(stem)
        self._own = {w, anusvara(w)} | ({written(stem[:-1] + "A")} if stem.endswith("a") else set())
        hs = {written(h) for h in heads} | {w}
        self._heads_w = sorted(hs | {anusvara(h) for h in hs}, key=len, reverse=True)
        # a privative: a- + a consonant-initial stem (a-karman, a-saṃśaya), not also an- + a vowel-initial stem
        # (an-ala). A merged ā before it belongs to the preceding member (mahā-karman, not maha-akarman).
        # Only when the base word is far commoner than the privative (karman ≫ akarman); a lexicalised word
        # (amarṣa, anīka, ajina) keeps its compounds (harṣa-amarṣa, pāṇḍava-anīka, caila-ajina).
        self._priv = (len(stem) > 4 and stem[0] == "a" and stem[1] not in VOW and self.known_stem(stem[1:])
                      and not (stem[1] == "n" and stem[2] in VOW and self.known_stem(stem[2:]))
                      and self._whole_freq(stem[1:]) >= 3 * max(1, self._whole_freq(stem)))
        self._own_roots = {s for f in (stem + "s", stem + "m", stem) for k, s in Kosha.readings(f) if k == "krt"}

    def _whole_freq(self, stem: str) -> int:
        """Tokens of the epic that are whole forms of the stem (both spellings of a nasal)."""
        forms = paradigm(stem, genders_of(stem)[0])
        return sum(len(self.vocab.get(f, ())) for f in forms)

    def _lexeme(self, x: str) -> str | None:
        """How the kosha reads the token (or token part) x: 'own' when some reading is the word itself or a
        compound or derivative containing it (sva-bhāva, buddhi-mat, yoga-kṣema, a-karman); 'prefixed' when
        the best reading is an upasarga + the word (ā-saṅga, upa-ā-saṅga); 'other' when every reading is another
        lexeme or a verb form (marutta for marut, saṃ-gata for saṅga, parvan for vasu, viśva-karman for
        a-karman); None when the kosha does not read x."""
        k = re.sub("H$", "s", skey(x))
        rs = Kosha.readings(k) | Kosha.readings(written(k))
        if any(kind == "krt" and s in self._own_roots for kind, s in rs):
            return "own"
        basics = [s for kind, s in rs if kind == "basic"]
        if not basics:                      # no reading, or only verbal ones (śaśivat as a form of √śo): undecided
            return None
        verdict = "other"
        for s in basics:
            v = self._contains(written(s))
            if v == "own":
                return "own"
            if v == "prefixed":
                verdict = "prefixed"
        return verdict

    def _contains(self, S: str) -> str:
        """'own', 'prefixed' or 'other': whether the kosha stem S is the word, or has it as a member with a
        possible member (or nothing) on each side."""
        if S in self._own:
            return "own"
        found = "other"
        for h in self._heads_w:
            spots = [(S[:m.start()], S[m.end():]) for m in re.finditer(re.escape(h), S)]
            if h[0] == "A":                           # sukha + āśraya = sukhāśraya
                spots += [(S[:m.start()] + v, S[m.end():]) for m in re.finditer(re.escape(h), S) if m.start() for v in "aA"]
            if h[-1] in FUSE:                         # jñāna + ātman = jñānātman
                for j in FUSE[h[-1]]:
                    for m in re.finditer(re.escape(h[:-1] + j), S):
                        spots += [(S[:m.start()], v + S[m.end():]) for v in RESTORE[j] if m.end() < len(S)]
            if h[-1] in "iIuU":                       # buddhi + avajñāna = buddhyavajñāna
                g = h[:-1] + ("y" if h[-1] in "iI" else "v")
                spots += [(S[:m.start()], S[m.end():]) for m in re.finditer(re.escape(g), S)
                          if m.end() < len(S) and S[m.end()] in VOW]
            if h[-1] == "a" and len(h) > 3:          # saṅg-in, dharm-ika: the stem's a before a vowel suffix
                spots += [(S[:m.start()], S[m.end():]) for m in re.finditer(re.escape(h[:-1]), S)
                          if S[m.end():] in DERIV_VOWEL]
            if h[0] in MERGE and not self._priv:      # kāma-anala = kāmānala
                for mark, lefts in MERGE[h[0]].items():
                    if mark[0] not in VOW:
                        continue
                    for m in re.finditer(re.escape(mark + h[1:]), S):
                        if m.start() >= 1:
                            spots += [(S[:m.start()] + v, S[m.end():]) for v in lefts]
            for left, right in spots:
                if not self._right_ok(right):
                    continue
                lk = self._left_kind(left)
                if lk == "own":
                    return "own"
                if lk == "prefixed":
                    found = "prefixed"
        return found

    def _right_ok(self, r: str) -> bool:
        """r can follow the word inside a kosha stem: nothing, -am (an avyayībhāva), a derivative suffix, or a
        member (a stem, its head, a feminine -ā stem shortened, or a word of the epic)."""
        return (not r or r in ("m", "M") or r in SHORT_FINALS or r in DERIV_VOWEL or self._taddhita(r)
                or (r.endswith("in") and len(r) > 3 and self._stem_head(r[:-2] + "a"))       # laghv-āśin
                or (len(r) >= 3 and (self._stem_head(r) or self.known_stem(r[:-1] + "A")
                                     or r in self.vocab or anusvara(r) in self.vocab
                                     or (r[-1] in VOW and bool(Kosha.get(r + "s") or Kosha.get(r + "m")))
                                     or any(self._stem_head(r[:k]) and (r[k:] in self.vocab or self._stem_head(r[k:])
                                                                        or bool(Kosha.get(r[k:] + "s")))
                                            for k in range(3, len(r) - 2)))))

    def _left_kind(self, left: str) -> str | None:
        if left in QUALIFIERS:
            return "prefixed"                       # su-kha, duḥ-kha: su and dus are prādi upasargas (1.4.58)
        if not left or left in PRIVATIVE or left in PRONOMINAL:
            return "own"
        if self.upasarga_chain(left) or (left[-1] == "A" and (self.upasarga_chain(left[:-1] + "a")
                                                              or left[:-1] in PRIVATIVE)):
            return "prefixed"                       # pra-saṅga, upa-ā-saṅga, an-ā-saṅga
        if (left in self.vocab or anusvara(left) in self.vocab or self._stem_head(left)
                or any(self._stem_head(left[-k:]) for k in range(3, min(len(left), 8) + 1))
                or (left[-1] in "IU" and self._stem_head(left[:-1] + "a"))      # dvaidhī-bhāva (cvi)
                or (len(left) >= 4 and self.known(anusvara(left)))):
            return "own"
        return None

    def _left_member_ok(self, L: str) -> bool:
        """L can be the members before the word in a compound: a word of the epic (not a particle), a kosha stem
        or head, or ending in one (bhūta-pṛthag, svakarma-yugapad); a cvi form (dvaidhī-)."""
        if L in NOT_MEMBER:
            return False
        for y in {L, anusvara(L), L[:-1] + _FINAL_STOP.get(L[-1], L[-1])}:
            if y in self.vocab or self._stem_head(y):
                return True
            if y[-1] in VOW and (Kosha.get(y + "s") or Kosha.get(y + "m")):
                return True                 # a participle or other kosha word: labdha-vijñāna
            for k in range(3, min(len(y), 10) + 1):
                t = y[-k:]
                # a member after a word fused by vowel sandhi: kliśyantīh|ālpa- is iha alpa-
                ts = [t] + [v + t[1:] for v in RESTORE.get(t[0], ()) if k < len(y)]
                if any((k <= 8 and self._stem_head(x)) or (x in self.vocab and (k >= 4 or x[-1] in "kgcjwqtdpb"))
                       for x in ts):
                    return True
            if y[-1] in "IU" and self._stem_head(y[:-1] + "a"):
                return True
        return False

    def _a_prefixed(self, Lw: str) -> bool:
        """Lw ends in the ā of an ā-prefixed lexeme of the word, merged with an a-stem member before it
        (karmaphala + āsaṅga = karmaphalāsaṅga; upa + āsaṅga = upāsaṅga). Not when Lw itself is a word
        ending in ā (tṛṣṇā-saṅga stays saṅga: the text cannot decide)."""
        if len(Lw) < 3 or Lw[-1] != "A" or Lw in self.vocab or not self.known_stem(written("A" + self._stem)):
            return False
        if self._stem_head(Lw) or any(self._stem_head(Lw[-k:]) and not self._stem_head(Lw[-k:-1] + "a")
                                      for k in range(3, min(len(Lw), 8) + 1)):
            return False                    # mahā-yoga, kṛttikā-yoga: the ā is the member's own (not karmaphal|ā)
        if written("A" + self._stem) not in self.vocab and anusvara("A" + self._stem) not in self.vocab:
            return False                    # the ā-lexeme must be a word of the epic (āsaṅga is; ājñāna is not)
        x = Lw[:-1] + "a"
        if x in FUSE_PARTICLES or self._inflected(x):
            return False                    # vedasyā-jñāna, athā-jñāna: a separate word fused, not a member
        return (self.upasarga_chain(x) or x in self.vocab or self._stem_head(x)
                or any(self._stem_head(x[-k:]) for k in range(3, min(len(x), 8) + 1)))

    def _glide_left(self, L: str) -> str | None:
        """L ends in y/v, which may be a final i/ī/u/ū before the word's vowel (ity-, apy-, nadyā-): the restored
        word when it is one (a particle, a word of the epic, a kosha stem); None when it is not: sv-, sarv-,
        viśv-, puṇy- before a-karma are sva-, sarva-, viśva-, puṇya- karma, the a being theirs."""
        for v in (("i", "I") if L[-1] == "y" else ("u", "U")):
            w = L[:-1] + v
            if w in FUSE_PARTICLES or w in self.vocab:
                return w
        return None

    def _stem_head(self, x: str) -> bool:
        """x is a kosha stem or a compound head of one (janma- of janman, śaśi- of śaśin), in either spelling
        of a nasal before a stop (sāṃkhya, sāṅkhya)."""
        return any(self.known_stem(y) or (y[-1:] in ("a", "i") and self.known_stem(y + "n"))
                   for y in {x, anusvara(x), written(x)})

    def _inside_longer(self, Lw: str) -> bool:
        """The letters before the word, which are no word themselves, make with it a longer stem of the
        kosha: tṛṣṇā-s|aṅga is saṅga, karmaphala-ās|aṅga is āsaṅga, pat|aṅga is pataṅga."""
        for k in (1, 2, 3):
            if k > len(Lw):
                break
            pre = Lw[-k:]
            if (pre in self.vocab or pre in PRIVATIVE or pre in QUALIFIERS or self.upasarga_chain(pre)
                    or self.known_stem(pre) or pre in FUSE_PARTICLES):
                continue
            if self.known_stem(written(pre + self._stem)):
                return True
        return False

    def _inflected(self, w: str) -> bool:
        """w is an inflected word (the kosha reads it, never as a bare stem identical to it)."""
        if w in FUSE_PARTICLES:
            return True
        rs = Kosha.readings(w)
        if any(k == "basic" and written(x) == written(w) for k, x in rs):
            return False                    # a bare stem (bhīmasena, not an instrumental in -ena)
        if w.endswith(("ena", "eRa", "sya", "Aya", "Aye")):
            return True
        if w.endswith("a"):                 # a bare -a stem (or its vocative): a compound member
            return False
        return bool(rs)

    def _straddles(self, T: str, p: int, base: str) -> bool:
        """A junction of two other words falls inside the word's letters (darśana-lālasa, alarka-nala)."""
        for q in range(p + 1, p + len(base)):
            left, right = T[:q], T[q:]
            if len(right) >= 3 and (right in self.vocab or self.kosha_has(right) or (len(right) >= 6 and self.known(right))) \
                    and len(left) >= 3 and (self._stem_head(left)
                                            or any(self._stem_head(left[-k:]) for k in range(3, min(len(left), 8) + 1))):
                return True
        return False

    def _junction_inside(self, T: str, p: int, base: str, skip_first: bool = False) -> bool:
        """Lemma-exactness (2026-11-11): a junction of two other words falls inside the word's letters at
        T[p:]: T = X + S + R where S is a kosha stem of three letters or more that ends inside the word
        (starting at or before it), X is nothing or itself a member (a kosha stem or head, or a word of the
        epic), and R, beginning inside the word, is a whole word of the epic of four letters or more
        (rāja|sattamaḥ, tṛṇa-rāja|samaṃ, gāndhāra-rāja|sahitaś, rāja|senāpatiṃ for rājasa; ga-ja|gato for
        jagat). Every part must be a word: a split that leaves a non-word on either side is not one."""
        for q in range(p + (2 if skip_first else 1), p + len(base)):   # a merged vowel's own junction is the merge
            right = T[q:]
            if not ((len(right) >= 4 and (right in self.vocab or skey(right) in self.pkey or self.kosha_has(right)))
                    or right in TAS):
                continue
            for a in range(0, p + 1):
                S, X = T[a:q], T[:a]
                if len(S) < 3 or S in UPASARGAS or not self.known_stem(S):
                    continue
                if not X or self._stem_head(X) or X in self.vocab:
                    return True
        return False

    def _only_verbal(self, T: str) -> bool:
        """The kosha reads the token, and only as a finite verb or a participle of a root that is not the
        word's own (2026-11-11)."""
        k = re.sub("H$", "s", skey(T))
        rs = Kosha.readings(k) | Kosha.readings(written(k))
        return bool(rs) and any(kd == "tin" for kd, _ in rs) and all(kd in ("tin", "krt") and s not in self._own_roots
                                                                    for kd, s in rs)

    def _longer_lexeme(self, T: str, base: str) -> bool:
        """The token begins with a longer kosha stem that is not the word and does not hold it as a member,
        followed by nothing, a short ending or a word (gandharva-yakṣa- for gandha; saṅgara-hitam beside
        saṅga-rahitam): the word's letters may belong to that lexeme. First: the kosha reads the whole token
        as a form of such a stem (gandharvāṇāṃ)."""
        rs = Kosha.readings(T) | Kosha.readings(written(skey(T)))
        basics = {x for k, x in rs if k == "basic"}
        if basics and not any(written(x) in self._own or self._word_plus_member(written(x)) for x in basics) and any(
                (len(written(x)) >= len(self._stem) + 2 or written(x)[-1:] in "IU")
                and self._contains(written(x)) == "other" for x in basics):
            return True
        for k in range(len(T), len(base) + 1, -1):
            S, R = T[:k], T[k:]
            short = len(S) < len(self._stem) + 2 and not (len(S) == len(self._stem) + 1 and S[-1] in "IU")  # jagat-ī
            if S in self._own or short or self._word_plus_member(S) or not self.known_stem(S):
                continue                    # yogas (a kosha stem) is no longer lexeme beside yoga-; dharma-sūnu
            if R and not ((len(R) >= 4 and (R in self.vocab or self.known(R)
                                             or any(self._stem_head(R[:j]) for j in range(4, len(R) - 1))))
                          or any(k == "basic" and written(x) == written(S)
                                 for k, x in Kosha.readings(T) | Kosha.readings(written(skey(T))))):
                continue                    # gandharvāṇāṃ: a form of gandharva; dharmasū|nuḥ is no split
            if self._contains(written(S)) == "other":
                return True
        return False

    def strong_member_hit(self, h: dict) -> bool:
        """A member hit whose other parts are certainly words: after the word, nothing or a word of four
        letters or more (_sure_member) or a taddhita suffix; before it, nothing, a privative, or a kosha stem
        or word of the epic of three letters or more."""
        if h["cls"] not in ("cmp_initial", "cmp_medial", "cmp_final", "negated", "derivative"):
            return False
        L, R = h["left"], h["right"]
        left_ok = (not L or L in PRIVATIVE or (len(L) >= 3 and (self._stem_head(L) or L in self.vocab)))
        right_ok = (not R or self._taddhita(R) or self._sure_member(R) or h["cls"] in ("cmp_final", "negated"))
        return left_ok and right_ok and h["token"] not in self.ambiguous

    def _word_plus_member(self, S: str) -> bool:
        """S is the word's stem followed by a member of three letters or more (dharma-rāja, dharma-sūnu): a
        compound of the word, not another lexeme (gandharva: 'rva' is no member)."""
        base_hs = set(self._heads_w) | {written(self._stem)}
        hs = {(h, "") for h in base_hs}
        hs |= {(h[:-1] + ("y" if h[-1] in "iI" else "v"), "") for h in base_hs if h[-1:] in "iIuU"}   # pṛthivy-ādi
        hs |= {(h[:-1], "AeoEO") for h in base_hs if h[-1:] in "aA"}          # dharm-ārtha: a merged long vowel
        for h, need in hs:
            if not S.startswith(h) or len(S) - len(h) < 2 or (need and S[len(h)] not in need):
                continue
            x = S[len(h):]
            for y in ((x, "a" + x) if h.endswith(("o", "e")) else (x,)):   # mano-'bhiprāya: a elided after -o
                if len(y) >= 3 and (self._stem_head(y) or (len(y) >= 4 and (y in self.vocab or self.kosha_has(y + "s")))):
                    return True
        return False

    def _sure_member(self, R: str) -> bool:
        """R, what follows the word in the token, is certainly a word: a word of the epic or a kosha stem or
        head of four letters or more (rahitam, varjitaḥ), not a guess from a prefix."""
        return len(R) >= 4 and (R in self.vocab or self._stem_head(R) or self.kosha_has(R)
                                or any(self._stem_head(R[:k]) and (R[k:] in self.vocab or self._stem_head(R[k:]))
                                       for k in range(3, len(R) - 2)))

    def classify(self, T, base, heads, forms, fkeys, ffkeys=frozenset()):
        """(class, left, right, validated) of a surface token, or None when the word is not in it."""
        if skey(T) in fkeys or T in forms:
            return ("whole", "", "", True)
        best = None
        for Lw, L, rest, merged in self._candidates(T, base):
            if len(Lw) == 1 and not merged and Lw not in PRIVATIVE and not self.upasarga_chain(Lw):
                continue                    # one letter is no compound member (s-aṅga is saṅga)
            if merged and not (L in FUSE_PARTICLES or self._inflected(L)) and (len(Lw) == 1 or len(base) < 4):
                continue                    # p|ārtha-, X-ādya: a merged vowel before a short word is read only
                                            # after a separate word (iva-ambhasi, ca-agnaye), not in a compound
            if Lw and not merged and self._inside_longer(Lw):
                continue
            if merged and self._priv and not (L in FUSE_PARTICLES or L.endswith(("sya", "Aya", "AnAm", "ARAm"))):
                continue                    # mahā-karma, pūrva-karma, senā-karma: not maha-, pūru-, sena-akarma
            if (self._priv and Lw and not merged and Lw not in PRIVATIVE and Lw not in QUALIFIERS
                    and Lw not in self.vocab and not self._stem_head(Lw)):
                continue                    # ugr|a-karmā is ugra-karmā: the a belongs to the left member
            if (Lw and base[0] in "aiu" and Lw[-1] not in VOW and not merged and Lw not in PRONOMINAL
                    and Lw not in PRIVATIVE and not (Lw[-2:] == "An" and Lw[:-1] in FUSED_NEG)
                    and self._straddles(T, len(Lw), base)):
                continue
            r = self._after(rest, heads, forms, fkeys, ffkeys)
            if r is None:
                continue
            kind, R, valid = r
            other_split = None              # another segmentation in which the word's letters are not the word
            if merged and Lw and self._junction_inside(T, len(Lw), base, skip_first=True):
                other_split = "a junction of two other words falls inside the word's letters"   # jñāna|lakṣaṇa
            elif not merged and Lw not in PRIVATIVE and Lw not in QUALIFIERS and (not Lw or not self.upasarga_chain(Lw)):
                if self._junction_inside(T, len(Lw), base):
                    other_split = "a junction of two other words falls inside the word's letters"
                elif not Lw and self._longer_lexeme(T, base):
                    other_split = "the token begins with a longer kosha stem that is another word"
            if other_split and not (valid and (kind in ("end", "deriv") or (kind == "stem" and self._sure_member(R)))):
                continue                    # rāja|sattama, tṛṇa-rāja|sama (not rājasa); gandharva (not gandha)
            if kind == "end_f":             # a feminine -ā final member (bahuvrīhi): only after a real member
                if len(L) < 3 or L in PRIVATIVE or self.upasarga_chain(L):
                    continue
                kind = "end"
            if L:
                if merged and self._inflected(L) and not self.upasarga_chain(L):
                    cls = "fused" if kind in ("end", "fused") else ("derivative" if kind == "deriv" else "cmp_initial")
                elif (L in PRIVATIVE or Lw in PRIVATIVE or L in FUSED_NEG or (Lw[-1:] == "a" and Lw[:-1] in PRONOMINAL)
                      or (L[-2:] == "An" and L[:-1] in FUSED_NEG)):      # ca-a-, tad-a-bhāve, na-an-avāptam
                    cls = "negated"
                elif L in QUALIFIERS or Lw in QUALIFIERS:
                    cls = "prefixed"                # su-kha (sukha), duḥ-kha: another lexeme, like vi-jñāna
                elif not merged and self._a_prefixed(Lw):
                    cls = "prefixed"
                elif base[0] not in VOW and self._fused_negation(L):
                    cls = "negated"
                elif (self.upasarga_chain(L) or self.upasarga_chain(Lw) or self.ends_in_prefixed(Lw, forms)
                      or self.fused_prefixed(Lw) or self.fused_upasarga(Lw, base)
                      or any(self.fused_upasarga(Lw[k:], base) for k in range(1, len(Lw) - 2)
                             if Lw[k - 1] in VOW or Lw[k:k + 2] in ("vy", "ny", "py"))):
                    cls = "prefixed"
                else:
                    cls = "cmp_final" if kind == "end" else "cmp_medial"
            else:
                cls = {"end": "whole", "fused": "fused", "stem": "cmp_initial", "deriv": "derivative"}[kind]
            if kind == "deriv" and L and cls != "prefixed":
                cls = "derivative"
            cand = (cls, L, R, valid, Lw, rest, kind, other_split)
            if best is None or RANK.index(cls) < RANK.index(best[0]):
                best = cand
        if best is None:
            return None
        cls, L, R, valid, Lw, rest, kind, other_split = best
        if other_split:
            self.ambiguous[T] = other_split  # both segmentations are words: counted, marked, never a context
        else:
            self.ambiguous.pop(T, None)
        if cls in COUNTED and (L or cls != "whole"):
            # the kosha reads the token, or the part from the word's first letter, as another lexeme: maruttasya
            # (marutta), saṃgataḥ (saṃgata), loka-bhāvanān (bhāvana). The part is not asked when it ends in a
            # form or a taddhita of the word (saumya-bhāvatayā), which the kosha may read otherwise (bhāvat).
            v = self._lexeme(T)
            if v is None and L and kind not in ("end", "deriv"):
                v = self._lexeme(rest)
            if v in ("other", "prefixed"):
                return (v, L, R, valid)
            if v is None and cls != "derivative" and self._only_verbal(T):
                return ("other", L, R, valid)       # tatāpa (√tap), samajīvayat, jīvamāne: verb forms
        if cls in ("cmp_initial", "fused") and not L and self.other_word(T, base):
            return ("other", "", "", True)
        if cls in ("cmp_initial", "cmp_medial", "fused", "negated", "prefixed") and L:
            # after a particle or an upasarga, a token the kosha reads only as another word is a verb form
            verbal_left = (len(Lw) <= 2 or Lw in PARTICLE_FUSED or L in FUSE_PARTICLES or cls == "prefixed")
            if verbal_left and self.other_word(rest, base) and not self._is_form(rest, fkeys):
                return ("other", L, "", True)
        if cls in ("cmp_medial", "cmp_final") and L and L not in QUALIFIERS and L == Lw:
            if self._shifted(T, L, base):
                return ("other", L, "", True)
            if L not in PRONOMINAL and not self._left_member_ok(L):
                return ("unvalidated", L, R, False)     # vai-vasvata-, marudhan-vasu: no member before the word
        if cls in ("cmp_initial", "cmp_medial") and not valid:
            return ("unvalidated", L, R, valid)
        return (cls, L, R, valid)

    def hits_exact(self, stem: str, forms: set[str]):
        """Whole-form hits only (no compound search): every token whose pausal key is a form of the word."""
        self._set_word(stem, compound_heads(stem))
        fkeys = {skey(f) for f in forms} | {skey(f[:-1]) for f in forms if f.endswith(("aH", "AH")) and len(f) > 3}
        out, types = [], {}
        for T, ids in self.vocab.items():
            if skey(T) in fkeys or T in forms:
                types[T] = ("whole", "", "", True)
                out += [(i, T, "whole", "", "") for i in ids]
        return out, types

    def hits(self, stem: str, forms: set[str]):
        """Every token containing the word: [(line id, surface, class, left, right)]."""
        self.ambiguous = {}
        heads = compound_heads(stem)
        self._set_word(stem, heads)
        fkeys = set()
        for f in forms:
            fkeys.add(skey(f))
            if f.endswith(("aH", "AH")) and len(f) > 3:
                fkeys.add(skey(f[:-1]))
        ffkeys = set()
        if stem.endswith("a"):
            for f in paradigm(stem, ["f"]):
                if f not in forms:
                    ffkeys.add(skey(f))
                    if f.endswith("AH") and len(f) > 3:
                        ffkeys.add(skey(f[:-1]))
            ffkeys -= fkeys
        canon = _CANON.get(id(forms), forms)
        core = _HEADS_CORE.get(tuple(heads), heads)
        base = os.path.commonprefix(sorted({written(h) for h in core}) + sorted(written(f) for f in canon))
        nas = [written(f) for f in canon if anusvara(written(f)) != written(f)]
        homorganic = bool(nas) and (sum(len(self.vocab.get(f, ())) for f in nas)
                                    > sum(len(self.vocab.get(anusvara(f), ())) for f in nas))
        if homorganic:                      # the epic writes saṅga with ṅ and sam- with ṃ: saṃgata is not saṅga
            forms = set(canon) | {written(f) for f in canon}
            heads = sorted({x for h in core for x in (h, written(h))}, key=len, reverse=True)
            self._set_word(stem, heads)
        if len(base) < 2:
            raise ValueError(f"stem {stem!r}: its search base {base!r} is shorter than 2 letters")
        out, types = [], {}
        bm = base if homorganic else anusvara(base)
        alt = base[1:] if base[0] in MERGE and len(base) >= 3 else None
        altm = bm[1:] if alt else None
        for T in self.vocab:
            if base not in T and bm not in T and not (alt and (alt in T or altm in T)):
                continue
            c = self.classify(T, base, heads, forms, fkeys, ffkeys)
            if not c:
                continue
            types[T] = c
            for i in self.vocab[T]:
                out.append((i, T) + c[:3])
        return out, types


_IX: Index | None = None


def index() -> Index:
    global _IX
    if _IX is None:
        _IX = Index()
    return _IX


# ---------------------------------------------------------------- the sheet
def g2(a, b, c, d) -> float:
    n = a + b + c + d

    def t(o, e):
        return o * math.log(o / e) if o > 0 and e > 0 else 0.0
    ea, eb, ec, ed = (a + b) * (a + c) / n, (a + b) * (b + d) / n, (c + d) * (a + c) / n, (c + d) * (b + d) / n
    return 2 * (t(a, ea) + t(b, eb) + t(c, ec) + t(d, ed))


def _group_label(ix, g: str) -> str:
    """A lemma group's stem or root in IAST; for an unlemmatised pausal key, its commonest written form."""
    if g.startswith("="):
        return to_iast(g[1:])
    if g.startswith("√"):
        return "√" + to_iast(g[1:])
    return to_iast(max(ix.pkey.get(g, [g]), key=lambda t: len(ix.vocab.get(t, ()))))


def _vkey(locus: str):
    return tuple(int(x) for x in re.findall(r"\d+", locus)[:3])


_MEMBERS: dict | None = None
_CONCORD: dict | None = None


def _members_table() -> dict:
    global _MEMBERS
    if _MEMBERS is None:
        p = OUT / "lemmas.json"
        _MEMBERS = json.loads(p.read_text(encoding="utf-8")).get("members", {}) if p.exists() else {}
    return _MEMBERS


def _concordance() -> dict:
    global _CONCORD
    if _CONCORD is None:
        p = PACKETS / "concordance.json"
        _CONCORD = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return _CONCORD


# stems whose forms Vidyut's plain paradigm does not give: ap is plural (Amara 1.10 'striyāṃ bahuṣv āpaḥ'), its
# bh-endings have d (7.4.48 apo bhi); Vidyut derives singulars (api, apā) that are other words
IRREGULAR_FORMS = {"ap": (["āpaḥ", "apaḥ", "adbhiḥ", "adbhyaḥ", "apām", "apsu"],
                          "feminine plural only (Amara 1.10); adbhiḥ, adbhyaḥ by 7.4.48 apo bhi")}

VIB = {"Prathama": "prathamā", "Dvitiya": "dvitīyā", "Trtiya": "tṛtīyā", "Caturthi": "caturthī", "Panchami": "pañcamī",
       "Sasthi": "ṣaṣṭhī", "Saptami": "saptamī", "Sambodhana": "sambodhana"}
VAC = {"Eka": "eka", "Dvi": "dvi", "Bahu": "bahu"}


def _own_readings(stem: str) -> tuple[set[str], set[str]]:
    """(the written stems that are the word itself -- the stem and its feminine in -ā --, the roots of its
    kṛdanta readings in the kosha): what a kosha reading of a token must be to be this word."""
    own = {written(stem)} | ({written(stem[:-1] + "A")} if stem.endswith("a") else set())
    roots = {s for f in (stem + "s", stem + "m", stem, stem[:-2] + "an" if stem.endswith("at") else stem)
             for k, s in Kosha.readings(f) if k == "krt"}
    return own, roots


def _kosha_entries_of(T: str) -> list:
    """The kosha's readings of a surface token under both spellings of its end (final ṃ as m; -o as -aḥ)."""
    seen, out = set(), []
    for k in dict.fromkeys((T, skey(T), written(skey(T)))):
        for e in Kosha.get(k):
            r = repr(e)
            if r not in seen:
                seen.add(r)
                out.append(e)
    return out


def match_basis(T: str, stem: str, own=None) -> tuple[str, list[str]]:
    """How a whole-form token is known to be this word (2026-11-11, CRITIQUE_1 item 2): 'exact_form' when the
    kosha reads it only as this word (or not at all: a form of the word's own paradigm that no other word
    has in the kosha); 'ambiguous' when the kosha also reads it as another word or as a finite verb (āpaḥ is
    ap and āpa; yuñjate is yuñjat and the verb). Returns (basis, the other readings)."""
    own_w, roots = own or _own_readings(stem)
    others = set()
    for e in _kosha_entries_of(T):
        pe = getattr(e, "pratipadika_entry", None)
        if pe is None:
            others.add(f"tin:{to_iast(e.lemma or '')}")
        elif type(pe).__name__.endswith("Basic"):
            if written(pe.pratipadika.text) not in own_w:
                others.add(f"basic:{to_iast(pe.pratipadika.text)}")
        elif (e.lemma or "") not in roots:
            others.add(f"krt:{to_iast(e.lemma or '')}")
    return ("ambiguous" if others else "exact_form"), sorted(others)


def token_cases(T: str, stem: str, own=None) -> list[str]:
    """The case and number of a whole-form token as this word ('tṛtīyā eka'), from the kosha's readings
    that are this word; [] when the kosha does not read it."""
    own_w, roots = own or _own_readings(stem)
    out = set()
    for e in _kosha_entries_of(T):
        pe = getattr(e, "pratipadika_entry", None)
        if pe is None:
            continue
        mine = (written(pe.pratipadika.text) in own_w) if type(pe).__name__.endswith("Basic") else ((e.lemma or "") in roots)
        if mine and getattr(e, "vibhakti", None) is not None:
            v = str(e.vibhakti).split(".")[-1]
            n = str(e.vacana).split(".")[-1]
            out.add(f"{VIB.get(v, to_iast(v))} {VAC.get(n, to_iast(n))}")
    return sorted(out)


def usage_sheet(lemma: str, members: list[str] | None = None, mode: str | None = None,
                forms_override: set[str] | None = None) -> dict:
    """The usage sheet of `lemma`; see the module docstring for the specification. `mode` 'exact' counts
    whole forms only (no compound search): used when the stem is too short to search inside tokens (ap, nṛ)
    and for participles (forms by root + affix); None chooses 'members' (the compound-aware search) and
    falls back to 'exact' when the search base is under two letters."""
    t0 = time.time()
    lemma = check_iast(lemma)
    if members is not None:
        if not isinstance(members, (list, tuple)) or not members:
            raise ValueError("members must be a non-empty list of IAST stems or None")
        members = [check_iast(m, "member") for m in members]
        members_src = "caller"
    else:
        members = _members_table().get(lemma)
        members_src = "packets/analyses.sqlite (provisional)" if members else None
    ix = index()
    stem = to_slp(lemma)
    genders, gender_why = genders_of(stem)
    if forms_override is None and lemma in IRREGULAR_FORMS:
        forms_override = {to_slp(f) for f in IRREGULAR_FORMS[lemma][0]}
        mode = "exact"
        gender_why = {**gender_why, "forms": IRREGULAR_FORMS[lemma][1]}
    forms = forms_override if forms_override is not None else paradigm(stem, genders)
    if mode is None:
        try:
            hits, types = ix.hits(stem, forms)
            mode = "members"
        except ValueError:
            mode = "exact"
    if mode == "exact":
        hits, types = ix.hits_exact(stem, forms)
    t_scan = time.time() - t0
    own = _own_readings(stem)
    if forms_override is not None:               # apsu: the kosha files the form itself as a stem
        own = (own[0] | {written(f) for f in forms_override}, own[1])
    basis_of = {T: (match_basis(T, stem, own) if c[0] == "whole" else
                    (("ambiguous", [ix.ambiguous[T]]) if T in ix.ambiguous else ("analysed", [])))
                for T, c in types.items()}

    def layer_of(i):
        l = ix.lines[i]
        return "gita" if (l[1] == "c" and GITA_RE.match(l[0])) else ("epic" if l[1] == "c" else "additions")

    H = [{"line": i, "token": T, "cls": c, "left": L, "right": R, "where": layer_of(i), "unit": ix.unit[i],
          "basis": basis_of.get(T, ("analysed", []))[0]} for i, T, c, L, R in hits]
    # in 'members' mode the classifier has validated every hit, an ambiguous whole form included (it is
    # counted and marked); in 'exact' mode nothing has, so an ambiguous form is not counted (basis only)
    counted = [h for h in H if h["cls"] in COUNTED and not (mode == "exact" and h["basis"] == "ambiguous")]
    epic = [h for h in counted if h["where"] == "epic"]
    gita = [h for h in counted if h["where"] == "gita"]
    adds = [h for h in counted if h["where"] == "additions"]
    collapsed = [h for h in epic if h["line"] not in ix.refrain_of]

    def totals(hs):
        return {"tokens": len(hs), "lines": len({h["line"] for h in hs}), "verses": len({h["unit"] for h in hs})}

    by_pos = Counter(h["cls"] for h in epic)
    by_form = Counter(to_iast(h["token"]) for h in epic)
    ev_units = sorted({h["unit"] for h in epic}, key=_vkey)
    by_parvan = Counter(int(u.split(".")[0]) for u in ev_units)
    by_parvan_lines = Counter(int(ix.lines[i][0].split(".")[0]) for i in {h["line"] for h in epic})
    sec_of_unit = {u: section(u) for u in ev_units}
    by_section = Counter(sec_of_unit[u]["label"] for u in ev_units)
    by_upa = Counter(f"{sec_of_unit[u]['parvan_name']} › {sec_of_unit[u]['upaparvan']}" for u in ev_units)
    counts = {
        "epic": {**totals(epic),
                 "collapsed": {**totals(collapsed), "by_position": dict(Counter(h["cls"] for h in collapsed)),
                               "by_form": Counter(to_iast(h["token"]) for h in collapsed).most_common(40)},
                 "by_position": {c: by_pos[c] for c in COUNTED if by_pos[c]},
                 "by_position_verses": {c: len({h["unit"] for h in epic if h["cls"] == c}) for c in COUNTED if by_pos[c]},
                 "by_form": by_form.most_common(40),
                 "by_parvan": [{"parvan": p, "name": PARVAN[p], "verses": by_parvan[p], "lines": by_parvan_lines[p],
                                "per_10k_lines": round(1e4 * by_parvan_lines[p] / ix.parvan_lines[p], 2)}
                               for p in sorted(by_parvan)]},
        "epic_with_prefixed": totals(epic + [h for h in H if h["cls"] == "prefixed" and h["where"] == "epic"]),
        "additions": {**totals(adds), "by_position": dict(Counter(h["cls"] for h in adds))},
        "gita": {**totals(gita), "by_position": dict(Counter(h["cls"] for h in gita))},
    }
    # excluded hits, never silent
    excluded = {}
    for c in EXCLUDED:
        xs = [h for h in H if h["cls"] == c and h["where"] != "additions"]
        if xs:
            tc = Counter(to_iast(h["token"]) for h in xs)
            excluded[c] = {"tokens": len(xs), "verses": len({h["unit"] for h in xs}), "top": tc.most_common(12)}
    # compound partners
    part = Counter()
    for h in epic:
        if h["cls"] in ("cmp_initial", "cmp_medial") and h["right"]:
            part[("follows", to_iast(skey(h["right"])))] += 1
        if h["cls"] in ("cmp_final", "cmp_medial", "negated", "derivative") and h["left"]:
            part[("precedes", to_iast(h["left"]))] += 1
    partners = {"precedes": [(w, n) for (k, w), n in part.most_common() if k == "precedes"][:30],
                "follows": [(w, n) for (k, w), n in part.most_common() if k == "follows"][:30]}
    # collocates: verse units (refrains collapsed), lemma groups, top-150 common words excluded
    cunits = {h["unit"] for h in collapsed}
    own_keys = {skey(f) for f in forms} | {skey(h["token"]) for h in H}
    own_groups = {"=" + stem} | {ix.key_group.get(k) for k in own_keys}
    co, adh = Counter(), defaultdict(set)
    for u in cunits:
        gs = {ix.key_group.get(k) for k in ix.unit_keys[u] if k not in own_keys and len(k) > 2}
        for g in gs:
            if g is None or g in own_groups or g in ix.common_set:
                continue
            co[g] += 1
            adh[g].add(".".join(u.split(".")[:2]))
    A, N = len(cunits), ix.n_units
    colls = []
    for g, a in co.items():
        if a < MIN_COLLOCATE_VERSES:
            continue
        df = ix.group_df.get(g, a)
        b, c = A - a, max(df - a, 0)
        d = N - A - c
        if a / A > df / N:
            colls.append({"word": _group_label(ix, g), "g2": round(g2(a, b, c, d), 1), "verses": a, "epic_verses": df,
                          "adhyayas": len(adh[g]), "lemmatised": g[0] in "=√"})
    colls.sort(key=lambda x: -x["g2"])
    # contexts: never from an ambiguous match; each with its construction when the form tells it
    # contexts: whole forms the kosha reads only as this word first; then members whose other parts are
    # certainly words (2026-11-11: the contrastive choice favoured the oddest tokens, which were other words)
    sure = [h for h in epic if h["basis"] == "exact_form"]
    if len({h["unit"] for h in sure}) < N_CONTEXTS and len(written(stem)) >= 5:   # kha, itas, tara: found inside other words
        sure += [h for h in epic if h["basis"] == "analysed" and ix.strong_member_hit(h)]
    contexts = _contexts(ix, sure, N_CONTEXTS)
    for c in contexts:
        c["basis"] = "analysed" if c.get("position") != "whole" else "exact_form"
    for c in contexts:
        _construction(c, c.get("position"), T=to_slp(c["token"]) if c.get("token") else None, stem=stem, own=own)
    by_case = defaultdict(list)
    for h in sorted(sure, key=lambda h: h["line"]):
        if h["cls"] != "whole" or h["line"] in ix.refrain_of:
            continue
        for cs in token_cases(h["token"], stem, own):
            if len(by_case[cs]) < 2 and all(x["locus"] != h["unit"] for x in by_case[cs]):
                q = ix.quote(h["line"])
                by_case[cs].append({"locus": h["unit"], "token": to_iast(h["token"]), "text": q["text"],
                                    "source": q["source"]})
    amb = [h for h in H if h["cls"] in COUNTED and h["basis"] == "ambiguous"]
    n_ev = len({h["unit"] for h in epic})
    status = ("ok" if contexts else ("ambiguous" if amb else "empty"))
    amb_forms = Counter(to_iast(h["token"]) for h in amb if h["where"] == "epic")
    basis = {"exact_form": sum(1 for h in epic if h["basis"] == "exact_form"),
             "analysed": sum(1 for h in epic if h["basis"] == "analysed"),
             "ambiguous": sum(1 for h in amb if h["where"] == "epic"),
             "ambiguous_verses": len({h["unit"] for h in amb if h["where"] == "epic"}),
             "gita_ambiguous": sorted({bhg_of(ix.lines[h["line"]][0]) for h in amb if h["where"] == "gita"}, key=_vkey),
             "ambiguous_forms": [[f, n, basis_of.get(to_slp(f), ("", []))[1][:4]] for f, n in amb_forms.most_common(12)],
             "rule": ("exact_form: a whole form the kosha reads only as this word; analysed: a compound member, "
                      "derivative, negation or sandhi-fused form accepted by the classifier; ambiguous: a whole "
                      "form the kosha also reads as another word or a verb -- counted here, never used as a context")}
    gunits = sorted({h["unit"] for h in gita}, key=_vkey)
    closest = _closest(ix, epic, gunits)
    # verses for labelling
    vs = ev_units if len(ev_units) <= LABEL_ALL_MAX else _stratified(ev_units, LABEL_SAMPLE)
    tok_of = defaultdict(list)
    for h in epic:
        tok_of[h["unit"]].append((to_iast(h["token"]), h["cls"]))
    verses = [{"locus": u, "section": sec_of_unit[u]["label"], "hits": tok_of[u],
               "refrain": all(i in ix.refrain_of for i in ix.unit_lines[u] if any(h["line"] == i for h in epic)),
               "lines": [ix.quote(i) for i in ix.unit_lines[u]]} for u in vs]
    # Gītā places and the concordance
    gplaces = defaultdict(list)
    for h in gita:
        gplaces[bhg_of(ix.lines[h["line"]][0])].append({"token": to_iast(h["token"]), "position": h["cls"],
                                                         "line": ix.quote(h["line"])})
    gkeys = sorted(gplaces, key=_vkey)
    conc = _concordance()
    listed = sorted({re.sub(r"\[.*$", "", o["at"]) for o in conc.get(lemma, [])}, key=_vkey)
    gpref = [{"bhg": bhg_of(ix.lines[h["line"]][0]), "token": to_iast(h["token"]), "line": ix.quote(h["line"])}
             for h in H if h["cls"] == "prefixed" and h["where"] == "gita"]
    gita_out = {"verses": gkeys, "places": [{"bhg": v, "hits": gplaces[v]} for v in gkeys],
                "prefixed_lexemes": sorted(gpref, key=lambda r: _vkey(r["bhg"])),
                "concordance": {"listed": len(listed), "found": len(gkeys),
                                "missed_by_concordance": [v for v in gkeys if v not in listed],
                                "listed_not_found": [v for v in listed if v not in gplaces]}}
    # sections
    sections = {"by_upaparvan": by_upa.most_common(), "by_label": by_section.most_common(25),
                "doctrinal_verses": sum(1 for u in ev_units if sec_of_unit[u]["doctrinal"])}
    flags = _flags(ix, stem, base_forms=forms, epic=epic, ev_units=ev_units, sections=sections, H=H)
    return {
        "lemma": lemma, "stem_slp1": stem, "genders": genders, "genders_rule": gender_why,
        "paradigm_forms": len(forms), "compound_heads": [to_iast(h) for h in compound_heads(stem)],
        "members": members, "members_source": members_src,
        "mode": mode, "status": status, "basis": basis,
        "counts": counts, "excluded": excluded, "partners": partners, "collocates": colls[:30],
        "contexts": contexts, "contexts_by_case": dict(sorted(by_case.items())), "closest_parallel": closest,
        "verses": {"selection": "all" if len(ev_units) <= LABEL_ALL_MAX else f"stratified sample of {LABEL_SAMPLE}",
                   "n_epic_verses": len(ev_units), "items": verses},
        "gita": gita_out, "sections": sections, "flags": flags,
        "sources": {"prakriya_root": str(PRAKRIYA), "mahabharata": list(MBH_FILES.values()),
                    "index_built": ix.built, "concordance": "internal/gita_pipeline/packets/concordance.json"},
        "provisional": PROVISIONAL,
        "timing": {"index_load_sec": ix.load_sec, "scan_sec": round(t_scan, 3), "query_sec": round(time.time() - t0, 3)},
    }


def _construction(c: dict, position: str | None, T: str | None, stem: str, own) -> None:
    """Mark a context with what code knows of its construction: the case and number of a whole form (from
    the kosha), 'compound member' for a member, else 'unknown'."""
    if position == "whole" and T:
        cs = token_cases(T, stem, own)
        c["construction"] = {"cases": cs} if cs else "unknown"
    elif position in ("cmp_initial", "cmp_medial", "cmp_final"):
        c["construction"] = "compound member"
    else:
        c["construction"] = "unknown"


def _context(ix: Index, i: int) -> dict:
    locus, layer, _ = ix.lines[i]
    u = ix.unit[i]
    p, a = locus.split(".")[:2]
    ids = ix.unit_lines[u]
    lo, hi = ids[0], ids[-1]
    prev = ix.unit[lo - 1] if lo > 0 and ix.lines[lo - 1][0].split(".")[:2] == [p, a] and ix.lines[lo - 1][1] == layer else None
    nxt = ix.unit[hi + 1] if hi + 1 < len(ix.lines) and ix.lines[hi + 1][0].split(".")[:2] == [p, a] and ix.lines[hi + 1][1] == layer else None
    win = [k for uu in (prev, u, nxt) if uu for k in ix.unit_lines[uu]]
    speaker = None
    k = lo
    while k >= 0 and ix.lines[k][0].split(".")[:2] == [p, a]:
        t = ix.lines[k][2].rstrip()
        if ix.lines[k][1] == layer and t.endswith(("uvāca", "ūcuḥ", "abravīt")) and len(t.split()) <= 3:
            speaker = {"text": t, "source": ix.source(k)}
            break
        k -= 1
    return {"locus": u, "section": section(u)["label"], "speaker": speaker,
            "window": [dict(ix.quote(k), hit=(ix.unit[k] == u)) for k in win]}


def _contexts(ix: Index, epic: list, n: int) -> list:
    """Greedy choice for contrast: a new parvan is required while one remains, then a new upaparvan, a new
    position, a new form; lexical overlap with the verses already chosen is penalised; one per verse."""
    pool = sorted({h["unit"]: h for h in sorted(epic, key=lambda h: h["line"], reverse=True)}.values(),
                  key=lambda h: h["line"])
    if len(pool) > 400:                     # a large word: an evenly spread subset keeps the choice fast
        pool = [pool[int((j + 0.5) * len(pool) / 400)] for j in range(400)]
    feat = {h["unit"]: (section(h["unit"]), ix.unit_keys[h["unit"]]) for h in pool}
    chosen, keys, seen = [], [], {"p": set(), "u": set(), "c": set(), "t": set()}
    while len(chosen) < n and pool:
        left_p = {feat[h["unit"]][0]["parvan"] for h in pool} - seen["p"]

        def gain(h):
            s, ks = feat[h["unit"]]
            ov = max((len(ks & c) / max(1, len(ks | c)) for c in keys), default=0)
            return (2 * (s["upaparvan"] not in seen["u"]) + (h["cls"] not in seen["c"]) + (h["token"] not in seen["t"])
                    + 0.5 * s["doctrinal"] - 3 * ov - 0.1 * (h["line"] in ix.refrain_of))
        cands = [h for h in pool if feat[h["unit"]][0]["parvan"] in left_p] or pool
        h = max(cands, key=gain)
        pool = [x for x in pool if x["unit"] != h["unit"]]
        s = section(h["unit"])
        seen["p"].add(s["parvan"]); seen["u"].add(s["upaparvan"]); seen["c"].add(h["cls"]); seen["t"].add(h["token"])
        keys.append(ix.unit_keys[h["unit"]])
        c = _context(ix, h["line"])
        c.update(token=to_iast(h["token"]), position=h["cls"])
        chosen.append(c)
    return chosen


def _closest(ix: Index, epic: list, gunits: list) -> dict | None:
    """The epic verse with the word that is most like a Gītā verse using it: a recorded parallel of that
    verse (a shared run of four words, or shared letters) when there is one; otherwise the verse sharing
    the largest part of its content words (lemma groups outside the 150 commonest; Jaccard)."""
    if not gunits or not epic:
        return None
    hit_lines = {h["line"]: h for h in epic}
    best = None
    for g in gunits:
        for i in ix.unit_lines[g]:
            for p in ix.parallels.get(ix.lines[i][0], ()):
                if p["kind"] == "epic" and p.get("line") in hit_lines:
                    sc = (1 if p["method"] == "4-gram" else 0, p["score"])
                    if best is None or sc > best[0]:
                        best = (sc, p["line"], g, p["method"])
    if best:
        _, j, g, meth = best
        h = hit_lines[j]
        c = _context(ix, j)
        c.update(token=to_iast(h["token"]), position=h["cls"], gita=bhg_of(g), method=f"parallel ({meth})",
                 gita_lines=[ix.quote(i) for i in ix.unit_lines[g]])
        return c
    own = {skey(h["token"]) for h in epic}

    def content(u):
        return {ix.key_group.get(k, k) for k in ix.unit_keys[u]
                if k not in own and len(k) > 2 and ix.key_group.get(k, k) not in ix.common_set}
    gks = {g: content(g) for g in gunits}
    best = None
    for u in sorted({h["unit"] for h in epic}, key=_vkey):
        ks = content(u)
        for g in gunits:
            sc = len(ks & gks[g]) / max(1, len(ks | gks[g]))
            if best is None or sc > best[0]:
                best = (sc, u, g)
    sc, u, g = best
    h = next(h for h in epic if h["unit"] == u)
    c = _context(ix, h["line"])
    c.update(token=to_iast(h["token"]), position=h["cls"], gita=bhg_of(g), method="shared content words",
             score=round(sc, 3), shared=sorted(_group_label(ix, x) for x in content(u) & gks[g]),
             gita_lines=[ix.quote(i) for i in ix.unit_lines[g]])
    return c


def _stratified(units: list, n: int) -> list:
    """n units proportional by parvan (largest remainder), evenly spaced within each parvan."""
    byp = defaultdict(list)
    for u in units:
        byp[int(u.split(".")[0])].append(u)
    tot = len(units)
    quota = {p: n * len(v) / tot for p, v in byp.items()}
    take = {p: int(q) for p, q in quota.items()}
    for p in sorted(quota, key=lambda p: -(quota[p] - take[p]))[: n - sum(take.values())]:
        take[p] += 1
    out = []
    for p, v in byp.items():
        k = take[p]
        if k:
            out += [v[int((j + 0.5) * len(v) / k)] for j in range(k)]
    return sorted(out, key=_vkey)


def _flags(ix, stem, base_forms, epic, ev_units, sections, H) -> dict:
    n = len(ev_units)
    rare = {"value": n <= RARE_MAX_VERSES, "reason": f"{n} epic verses (rare when ≤ {RARE_MAX_VERSES})"}
    dshare = sections["doctrinal_verses"] / n if n else 0.0
    doctrinal = {"value": n > 0 and dshare >= DOCTRINAL_SHARE,
                 "reason": f"{sections['doctrinal_verses']} of {n} epic verses in {sorted(DOCTRINAL - {'Bhagavadgītā'})} "
                           f"(doctrinal-only when ≥ {int(DOCTRINAL_SHARE * 100)}%)"}
    # homonyms: whole-word hits whose form the kosha also reads as a different plain stem or a finite verb
    base = stem[:-2] if stem.endswith(("in", "an")) else (stem[:-1] if stem[-1] in VOW else stem)
    whole = [h for h in epic if h["cls"] == "whole"]
    comp = Counter()
    shared_tokens = 0
    rcache = {}
    for h in whole:
        T = h["token"]
        if T not in rcache:
            rs = Kosha.readings(T)
            rcache[T] = sorted({f"{k}:{to_iast(s)}" for k, s in rs
                                if (k == "basic" and not s.startswith(base)) or k == "tin"})
        if rcache[T]:
            shared_tokens += 1
            comp.update(rcache[T])
    other = sum(1 for h in H if h["cls"] == "other" and h["where"] == "epic")
    share = shared_tokens / len(whole) if whole else 0.0
    hom = {"value": (len(whole) >= 3 and share >= HOMONYM_SHARE),
           "reason": f"{shared_tokens} of {len(whole)} whole-word tokens are also read by the kosha as another word "
                     f"(suspected when ≥ {int(HOMONYM_SHARE * 100)}%); {other} tokens excluded as another word",
           "competitors": comp.most_common(6)}
    return {"rare": rare, "doctrinal_only": doctrinal, "homonym_suspected": hom}


# ---------------------------------------------------------------- what kind of word a lemma is
FUNCTION_WORDS = {"asmad", "yuṣmad", "mad", "mat", "tvad", "tvat", "tad", "tat", "etad", "idam", "adas", "yad", "yat",
                  "kim", "bhavat", "sva", "iha", "api", "ca", "na", "eva", "iti", "tathā", "yathā", "tu", "hi", "vā",
                  "atha", "punar", "sma", "ha", "vai", "iva", "tatra", "yatra", "atra", "tadā", "yadā", "sadā",
                  "kva", "kutra", "evam", "itthām", "nu", "khalu", "u", "cit", "cana", "mā", "no", "ced", "yadi"}
VERBAL_KRT = {"Satf~": "present participle (śatṛ)", "SAnac": "present participle (śānac)",
              "cAnaS": "present participle (cānaś)", "kAnac": "perfect participle (kānac)",
              "kvasu~": "perfect participle (kvasu)", "ktvA": "gerund (ktvā)", "lyap": "gerund (lyap)",
              "tumu~n": "infinitive (tumun)", "ktavatu~": "past active participle (ktavatu)",
              "kta": "past participle (kta)"}


def _kosha_entries(slp: str) -> list[tuple[str, str, str]]:
    """[(kind, stem or root, krt)] of every kosha reading of an SLP1 word: kind basic / krt / tin."""
    out = []
    for e in Kosha.get(slp):
        pe = getattr(e, "pratipadika_entry", None)
        if pe is None:
            out.append(("tin", e.lemma or "", ""))
        elif type(pe).__name__.endswith("Basic"):
            out.append(("basic", pe.pratipadika.text, ""))
        else:
            out.append(("krt", e.lemma or "", str(getattr(pe, "krt", ""))))
    return out


@functools.lru_cache(maxsize=None)
def lemma_kind(lemma: str) -> tuple[str, str]:
    """(kind, reason) of a lemma: 'verb' (a root), 'function' (pronoun or particle), 'participle' (a verbal
    form the kosha has as a kṛdanta of a verbal affix and never as a plain stem, or an -at stem whose present
    stem is a finite verb: yatat, yatate), or 'noun' (everything else, including lexicalised participles the
    kosha lists as stems: yukta, mukta, avyakta). Verbs, participles and function words get no usage sheet:
    their forms cannot be told from finite verbs and other words by spelling (yuñjate is a verb and the dative
    of yuñjat), and their meaning comes from the root records and the grammar."""
    raw = nfc((lemma or "").strip()).lower()
    if raw.startswith("√") or "-" in raw:
        return "verb", f"{raw}: a verb root; its meaning comes from the root record (stage 2), not from usage"
    lemma = check_iast(raw)
    if lemma in FUNCTION_WORDS:
        return "function", f"{lemma}: a pronoun or particle; a usage sheet says nothing about its meaning"
    stem = to_slp(lemma)
    probes = {stem, stem + "s", stem + "m", re.sub("H$", "s", skey(stem))}
    if stem.endswith("at"):
        probes.add(stem[:-2] + "an")
    if stem.endswith("a"):
        probes.add(stem[:-1] + "A")
    es = [x for p in probes for x in _kosha_entries(p)]
    if any(k == "basic" and written(s) == written(stem) for k, s, _ in es):
        return "noun", "the kosha lists it as a stem"
    krts = sorted({(VERBAL_KRT[c], r) for k, r, c in es if k == "krt" and c in VERBAL_KRT})
    if krts:
        indecl = all(n.startswith(("gerund", "infinitive")) for n, _ in krts)
        return "participle", (f"{lemma}: " + "; ".join(f"{n} of √{to_iast(r)}" for n, r in krts)
                              + (". An indeclinable verbal form" if indecl else
                                 ". Its forms coincide with finite verbs and other words (yuñjate is a verb and the "
                                 "dative of yuñjat)") + "; its meaning comes from the root record (stage 2)")
    if stem.endswith("at") and len(stem) > 3 and not stem.endswith(("vat", "mat")):
        fin = [f for f in (stem[:-2] + x for x in ("ati", "ate", "anti", "ante", "atAm", "atu"))
               if any(k == "tin" for k, _, _ in _kosha_entries(f))]
        if fin:
            return "participle", (f"{lemma}: an -at stem whose present stem is a finite verb ({', '.join(to_iast(f) for f in fin)}); "
                                  "a present participle, its meaning from the root record (stage 2)")
    return "noun", "nominal (no verbal reading in the kosha)"


# ---------------------------------------------------------------- the session sheet
SESSION_MAX_CHARS = 1000       # per word; the session's M1 budget (lead, 2026-11-11: usage ≤ ~6k per verse)
CONTEXT_CHARS = 160
_MANIFEST: dict | None = None


def _manifest() -> dict:
    global _MANIFEST
    if _MANIFEST is None:
        p = OUT / "manifest.json"
        _MANIFEST = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return _MANIFEST


def _full_sheet(lemma: str) -> dict | None:
    """The built sheet (OUT/sheets), else a live query when Vidyut is available, else None."""
    m = _manifest().get("sheets", {}).get(lemma)
    if m:
        return json.loads((OUT / m["file"]).read_text(encoding="utf-8"))
    try:
        return usage_sheet(lemma)
    except (RuntimeError, FileNotFoundError, ValueError):     # no Vidyut, no index, or a stem too short to search
        return None


def _kind(lemma: str) -> tuple[str, str]:
    """lemma_kind from the build manifest when recorded there (no Vidyut needed), else computed."""
    man = _manifest()
    if lemma in man.get("sheets", {}):
        return man["sheets"][lemma].get("kind", "noun"), "built"
    if lemma in man.get("skipped", {}):
        s = man["skipped"][lemma]
        return s["kind"], s["reason"]
    raw = nfc((lemma or "").strip()).lower()
    if raw.startswith("√") or "-" in raw or raw in FUNCTION_WORDS:
        return lemma_kind(raw)
    try:
        return lemma_kind(raw)
    except RuntimeError:
        return "noun", "unclassified (Vidyut unavailable)"


def _clip(text: str, token: str | None, n: int) -> str:
    """At most n characters of text, centred on the token when it has to be cut."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= n:
        return text
    at = text.find(token) if token else -1
    lo = max(0, min(at - (n - len(token or "")) // 2, len(text) - n + 1)) if at >= 0 else 0
    out = text[lo:lo + n - 2]
    return ("…" if lo > 0 else "") + out + "…"


def _ctx(c: dict, n: int) -> dict:
    lines = [w["text"] for w in c.get("window", []) if w.get("hit")] or [w["text"] for w in c.get("window", [])][:2]
    out = {"locus": c["locus"], "where": c["section"].split(" › ")[0] + (" › " + c["section"].split(" › ")[1]
                                                                        if " › " in c["section"] else ""),
           "token": c.get("token"), "position": c.get("position"), "text": _clip(" / ".join(lines), c.get("token"), n)}
    if c.get("speaker"):
        out["speaker"] = re.sub(r"\s*uvāca$", "", c["speaker"]["text"])
    if c.get("construction"):
        out["construction"] = c["construction"]
    return out


GITA_LINE_CHARS = 90


def _gita_place(p: dict, n: int = GITA_LINE_CHARS) -> str:
    """'7.9 vibhāvasau (whole): <the half-verse that holds it>' -- the Gītā concordance line with its text."""
    toks = "/".join(h["token"] for h in p["hits"])
    pos = "/".join(sorted({h["position"] for h in p["hits"]}))
    line = p["hits"][0].get("line", {}).get("text", "") if p["hits"] else ""
    return f"{p['bhg']} {toks} ({pos})" + (f": {_clip(line, p['hits'][0]['token'], n)}" if line and n else "")


def compact_sheet(s: dict, max_chars: int = SESSION_MAX_CHARS) -> dict:
    """The session form of a full usage sheet: counts (refrains collapsed), partners, collocates, five contexts
    of at most 160 characters, the closest parallel, the Gītā places and the flags, cut to max_chars."""
    e = s["counts"]["epic"]
    col = e.get("collapsed", {})
    flags = {k: v["reason"] for k, v in s["flags"].items() if v["value"]}
    places = s["gita"]["places"]
    gp = [_gita_place(p, 0) for p in places]
    cp = s.get("closest_parallel")
    limits = {"forms": 10, "partners": 8, "colloc": 10, "gita": 40, "ctx": CONTEXT_CHARS, "n_ctx": 5, "parvan": 18,
              "gline": GITA_LINE_CHARS}
    b = s.get("basis") or {}

    def build():
        out = {
            "lemma": s["lemma"], "kind": s.get("kind", "noun"), "status": s.get("status", "ok"),
            "match": {"mode": s.get("mode", "members"), "exact_form": b.get("exact_form"), "analysed": b.get("analysed"),
                      "ambiguous": b.get("ambiguous"),
                      **({"ambiguous_forms": [f"{f} ({n}; also {', '.join(o)})" for f, n, o in b["ambiguous_forms"][:3]]}
                         if b.get("ambiguous_forms") else {}),
                      **({"gita_ambiguous": b["gita_ambiguous"][:10]} if b.get("gita_ambiguous") else {})},
            "counts": {
                "epic": {"verses": e["verses"], "tokens": e["tokens"],
                         "refrains_collapsed": {"verses": col.get("verses", e["verses"]), "tokens": col.get("tokens", e["tokens"])},
                         "by_position": col.get("by_position") or e["by_position"],
                         "by_form": (col.get("by_form") or e["by_form"])[:limits["forms"]],
                         "by_parvan": {p["name"]: p["verses"] for p in e["by_parvan"][:limits["parvan"]]}},
                "additions_verses": s["counts"]["additions"]["verses"],
                "gita_verses": len(s["gita"]["verses"]),
                "excluded": {k: v["tokens"] for k, v in s["excluded"].items()},
            },
            "partners": {k: v[:limits["partners"]] for k, v in s["partners"].items() if v[:limits["partners"]]},
            "collocates": [[c["word"], c["verses"]] for c in s["collocates"][:limits["colloc"]]],
            "contexts": [_ctx(c, limits["ctx"]) for c in s["contexts"][:limits["n_ctx"]]],
            "closest_parallel": ({"gita": cp.get("gita"), "method": cp.get("method"), **_ctx(cp, limits["ctx"])}
                                 if cp else None),
            "gita": [_gita_place(p, limits["gline"]) for p in places[:limits["gita"]]]
                    + ([f"+{len(gp) - limits['gita']} more"] if len(gp) > limits["gita"] else []),
            "gita_prefixed": [f"{r['bhg']} {r['token']}" for r in s["gita"]["prefixed_lexemes"]][:10],
            "flags": flags,
        }
        if not out["gita_prefixed"]:
            del out["gita_prefixed"]
        return out

    # what goes first when the sheet is over its size: tallies (by parvan, partners, collocates, forms), then the
    # length of each line, then the number of Gītā places and contexts -- the lines themselves go last
    steps = [("parvan", 0), ("partners", 3), ("colloc", 4), ("forms", 4), ("gline", 70), ("ctx", 130), ("gita", 12),
             ("partners", 0), ("colloc", 0), ("forms", 2), ("gline", 55), ("ctx", 110), ("gita", 8), ("n_ctx", 4),
             ("ctx", 90), ("gline", 40), ("gita", 5), ("n_ctx", 3), ("ctx", 70), ("gita", 3), ("n_ctx", 2), ("gline", 0)]
    out = build()
    for k, v in steps:
        if _size(out) <= max_chars:
            break
        limits[k] = v
        out = build()
    if _size(out) > max_chars:                   # the brief form: the evidence lines, few and short, kept first
        def brief(n_ctx, cchars, n_gl, gchars, n_refs):
            return {"lemma": s["lemma"], "kind": s.get("kind", "noun"), "status": s.get("status", "ok"),
                    "counts": {"epic_verses": e["verses"], "epic_tokens": e["tokens"], "gita_verses": len(gp),
                               "match": {k: b.get(k) for k in ("exact_form", "analysed", "ambiguous") if b.get(k)}},
                    "contexts": [{k: v for k, v in _ctx(c, cchars).items() if k in ("locus", "token", "text", "construction")}
                                 for c in s["contexts"][:n_ctx]],
                    "gita": [_gita_place(p, gchars) for p in places[:n_gl]] + [p["bhg"] for p in places[n_gl:n_gl + n_refs]]
                    + ([f"+{len(places) - n_gl - n_refs} more"] if len(places) > n_gl + n_refs else []),
                    **({"flags": list(flags)} if flags else {}), "brief": True}
        for args in ((3, 110, 3, 60, 12), (2, 100, 2, 50, 10), (2, 80, 1, 40, 6), (1, 80, 1, 0, 4), (1, 60, 0, 0, 3),
                     (1, 50, 0, 0, 0), (0, 0, 0, 0, 3)):
            out = brief(*args)
            if _size(out) <= max_chars:
                break
    return out


def _size(d) -> int:
    return len(json.dumps(d, ensure_ascii=False))


def _same_as(lemma: str, s: dict) -> str | None:
    """The lemma whose sheet this one duplicates: an -am adverb of an -a stem (asaṃśayam → asaṃśaya), or an
    -a stem whose counted forms are mostly those of the -as stem beside it (bhūya → bhūyas, the grammar's
    fork between bhūyaḥ as -a and as -as stem; the -as stem is the word)."""
    sheets = _manifest().get("sheets", {})
    if lemma.endswith(("m", "ṃ")) and lemma[:-1] in sheets:
        return lemma[:-1]
    if lemma.endswith("a") and lemma + "s" in sheets:
        other = _full_sheet(lemma + "s")
        mine, theirs = dict(s["counts"]["epic"]["by_form"]), dict(other["counts"]["epic"]["by_form"])
        shared = sum(min(n, theirs.get(f, 0)) for f, n in mine.items())
        x = lemma[:-1]                       # the forms only one of the two stems has (yogena; bhūyasā)
        n_a = sum(mine.get(x + e, 0) for e in ("ena", "eṇa", "āya", "ān", "ānām", "ānāṃ", "eṣu", "aiḥ", "asya"))
        n_as = sum(theirs.get(x + e, 0) for e in ("asā", "asi", "ase", "asaḥ", "āṃsi", "obhiḥ", "asām", "asī"))
        if shared >= 0.5 * (min(sum(mine.values()), sum(theirs.values())) or 1) and n_as > n_a:
            return lemma + "s"
    return None


UPASARGA_IAST = frozenset("pra parā apa sam saṃ anu ava nis nir dus dur vi ā ni adhi api ati su ud ut abhi prati pari "
                          "upa".split())


def split_members(lemma: str) -> list[str] | None:
    """Members of a compound lemma when no grammar analysis gives them: the recorded members (lemmas.json),
    else the longest final part that has a usage sheet, after a part that is a sheet lemma or a pronominal
    stem (madāśraya → mad + āśraya), with a merged vowel restored (jñānāgni → jñāna + agni)."""
    rec = _members_table().get(lemma)
    if rec:
        return list(rec)
    sheets = _manifest().get("sheets", {})
    pron = {"mad", "mat", "tvad", "tvat", "asmad", "yuṣmad", "tad", "tat", "yad", "sva"}
    restore = {"ā": ("a", "ā"), "e": ("i", "ī"), "o": ("u", "ū"), "ī": ("i", "ī"), "ū": ("u", "ū")}
    for k in range(2, len(lemma) - 2):
        left, right = lemma[:k], lemma[k:]
        opts = [(left, right)]
        if left[-1] in restore:                       # jñānāgni: jñāna + agni
            opts += [(left[:-1] + a, b + right) for a in ("a", "ā") for b in restore[left[-1]]] if left[-1] == "ā" \
                else [(left[:-1] + "a", b + right) for b in restore[left[-1]]]
        for l, r in opts:
            if l in UPASARGA_IAST:                    # pra-bhā is prabhā: an upasarga is no member (2026-11-11)
                continue
            if r in sheets and (l in sheets or l in pron) and len(r) > 2:
                return [l, r]
    return None


def _with_construction(out: dict, full: dict, case: str | None, max_chars: int) -> dict:
    """Add the epic lines whose form has the verse's case (`case`, e.g. 'saptamī bahu') when the caller
    gives it and the sheet has them; otherwise say why the contexts are not matched by construction."""
    if case:
        rows = (full.get("contexts_by_case") or {}).get(case) or []
        if rows:
            out["same_construction"] = [{"locus": r["locus"], "token": r["token"], "text": _clip(r["text"], r["token"], 120)}
                                        for r in rows]
            if _size(out) > max_chars:
                out["same_construction"] = out["same_construction"][:1]
            if _size(out) > max_chars:
                del out["same_construction"]
                out["construction"] = "lines with this case left out for size"
        else:
            out["construction"] = f"no epic line with the whole form in {case}"
    else:
        out["construction"] = "contexts not chosen by construction: the caller gave no case"
    return out


def session_sheet(lemma: str, members: list[str] | None = None, max_chars: int = SESSION_MAX_CHARS,
                  _expand: bool = True, case: str | None = None) -> dict:
    """The compact usage sheet the staged session shows at stage 4 (rulebook U5).

    Input. `lemma`: an IAST stem (or a root written with √, which is skipped). `members`: the compound's
    member stems as the grammar analysed them, or None (then the recorded or split members are used).
    `max_chars`: the most characters the JSON of the result may have (≥ 1,500).
    Output. One of
      {"lemma", "kind": "verb"|"participle"|"function", "skipped": reason}: no sheet (see lemma_kind);
      {"lemma", "kind": "noun", "same_as": other}: the sheet is the other lemma's (asaṃśayam → asaṃśaya);
      compact_sheet(...) of the lemma, with "key" (the lemma whose sheet it is);
      {"lemma", "kind": "compound", "key", "rare": reason, "compound": {counts, gita} | None,
       "members": [session sheets of the members]} when the compound has ≤ 5 epic verses or no sheet:
       its members carry the evidence (madāśraya → āśraya);
      {"lemma", "missing": reason} when no sheet is built and none can be computed here.
    Invariant: len(json.dumps(result, ensure_ascii=False)) ≤ max_chars."""
    if max_chars < (800 if _expand else 300):
        raise ValueError("max_chars must be at least 800")
    raw = nfc((lemma or "").strip()).lower()
    kind, why = _kind(raw)
    if kind == "participle" and raw in _manifest().get("sheets", {}):
        full = _full_sheet(raw)
        out = compact_sheet(full, max_chars - 120)
        out["key"] = raw
        return _with_construction(out, full, case, max_chars)
    if kind != "noun":
        return {"lemma": raw, "kind": kind, "status": "unsupported", "skipped": why}
    lemma = check_iast(raw)
    full = _full_sheet(lemma)
    if members is not None:
        if not isinstance(members, (list, tuple)):
            raise ValueError("members must be a list of IAST stems or None")
        members = [check_iast(m, "member") for m in members]
    elif _expand:
        members = split_members(lemma) if (full is None or full["counts"]["epic"]["verses"] <= RARE_MAX_VERSES) else None
    mem = [m for m in (members or []) if len(m) > 2 and m != lemma and _kind(m)[0] == "noun"] if _expand else []
    if (full is None or full["counts"]["epic"]["verses"] <= RARE_MAX_VERSES) and mem:
        out = {"lemma": lemma, "kind": "compound", "status": "ok", "key": lemma,
               "rare": ("no usage sheet of the compound" if full is None else
                        f"{full['counts']['epic']['verses']} epic verses (≤ {RARE_MAX_VERSES}): the members' usage follows"),
               "compound": None if full is None else {
                   "epic_verses": full["counts"]["epic"]["verses"],
                   "contexts": [_ctx(c, 100) for c in full["contexts"][:2]],
                   "gita": [p["bhg"] for p in full["gita"]["places"]][:20]},
               "members": []}
        budget = (max_chars - _size(out) - 20) // len(mem)
        for m in mem:
            out["members"].append(session_sheet(m, None, budget, _expand=False) if budget >= 300 else
                                  {"lemma": m, "status": "unsupported", "skipped": "no room under max_chars"})
        while _size(out) > max_chars and out["members"]:
            out["members"][-1] = {"lemma": out["members"][-1]["lemma"], "skipped": "no room under max_chars"}
            if _size(out) > max_chars:
                out["members"].pop()
        return out
    if full is None:
        return {"lemma": lemma, "status": "missing_source",
                "missing": "no usage sheet built and none computable here (Vidyut unavailable)"}
    same = _same_as(lemma, full)
    if same:
        return {"lemma": lemma, "kind": "noun", "status": "ok", "same_as": same,
                "note": f"the usage of {lemma} is the usage of {same}: ask for {same}"}
    out = compact_sheet(full, max_chars - 120)
    out["key"] = lemma
    return _with_construction(out, full, case, max_chars)


# ---------------------------------------------------------------- parallels
def gita_parallels(locus: str) -> dict:
    """The Mahābhārata and Upaniṣad parallels of a Gītā verse; see the module docstring."""
    mbh = mbh_of(locus)
    ix = index()
    ids = ix.unit_lines.get(mbh)
    if not ids:
        raise ValueError(f"Gītā locus {locus!r} ({mbh}) is not in the BORI text")
    epic, upa = [], []
    for i in ids:
        for p in ix.parallels.get(ix.lines[i][0], []):
            row = {"gita_line": ix.lines[i][0], "gita_text": ix.lines[i][2], "method": p["method"], "score": p["score"]}
            if p["kind"] == "epic":
                j = p["line"]
                epic.append({**row, "other": ix.lines[j][0], "layer": {"c": "constituted", "*": "star passage", "@": "appendix"}[ix.lines[j][1]],
                             "section": section(ix.lines[j][0])["label"] if ix.lines[j][1] == "c" else "additions: " + section(ix.lines[j][0])["label"],
                             "text": ix.lines[j][2], "source": ix.source(j)})
            else:
                upa.append({**row, "other": p["other"], "work": p["work"], "text": p["text"], "source": p["source"]})
    epic.sort(key=lambda r: (r["layer"] != "constituted", -r["score"], _vkey(r["other"])))
    out = {"locus": f"{int(locus.split('.')[0])}.{int(locus.split('.')[1])}", "mbh_locus": mbh,
           "status": "ok" if (epic or upa) else "empty", "epic": epic, "upanisad": upa}
    if not (epic or upa):
        out["searched"] = PARALLELS_SEARCHED
    return out


PARALLELS_SEARCHED = ("no half-verse of the rest of the Mahābhārata (constituted text and additions) or of the "
                      "Kaṭha or Śvetāśvatara shares a run of four words or half its 7-letter shingles with this verse; "
                      "the other Upaniṣads are not searched")


# ---------------------------------------------------------------- the lemma list and the sheets
def _slug(lemma: str) -> str:
    fold = unicodedata.normalize("NFD", lemma).encode("ascii", "ignore").decode() or "x"
    return f"{re.sub(r'[^a-z]', '', fold)[:40]}-{hashlib.sha1(lemma.encode()).hexdigest()[:8]}"


def build_lemma_list() -> dict:
    """The provisional lemma list: concordance and inventory keys (content, nominal) and compound members
    from the grammar analyses (per form, the split with fewest members). Writes OUT/lemmas.json."""
    import sqlite3
    import zlib
    conc = json.loads((PACKETS / "concordance.json").read_text(encoding="utf-8"))
    inv = json.loads((PACKETS / "inventory.json").read_text(encoding="utf-8"))["lemmas"]
    rejected, cands, origin = {}, {}, defaultdict(set)
    for x in inv:
        origin[nfc(x["key"])].add("inventory")
        if not x.get("content", True):
            rejected[nfc(x["key"])] = "not a content word (inventory: content false)"
    for k in conc:
        origin[nfc(k)].add("concordance")
    members = {}
    gm = _grammar_lemmas()
    for k, ms in gm.items():
        origin[k].add("grammar")
        if ms:
            members[k] = ms
            for m in ms:
                origin[m].add("member")
    db = PACKETS / "analyses.sqlite"
    if db.exists():
        best = {}
        for form, blob in sqlite3.connect(str(db)).execute("select form, analysis from analyses"):
            a = json.loads(zlib.decompress(blob))
            if a.get("kind") != "samasa" or not a.get("members") or not a.get("stem"):
                continue
            ms = tuple(nfc(m["stem"]) for m in a["members"])
            st = nfc(a["stem"])
            if st not in best or len(ms) < len(best[st]):
                best[st] = ms
        for st, ms in best.items():
            if st not in members:          # the current grammar layer's analysis wins over the old packets
                members[st] = list(ms)
            for m in ms:
                origin[m].add("member")
    for k in sorted(origin):
        if k in rejected:
            continue
        if "√" in k or "-" in k:
            rejected[k] = "verbal lemma (root): this module covers nominal stems"
            continue
        try:
            check_iast(k)
        except ValueError as e:
            rejected[k] = str(e)
            continue
        if origin[k] == {"member"} and not lexicon_knows(to_slp(k)):
            rejected[k] = "compound member unknown to the Vidyut kosha (likely a split error of the old grammar layer)"
            continue
        cands[k] = sorted(origin[k])
    out = {"note": PROVISIONAL, "built": time.strftime("%Y-%m-%d %H:%M:%S"), "candidates": cands,
           "rejected": rejected, "members": {k: v for k, v in members.items() if k in cands}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "lemmas.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    return {"candidates": len(cands), "rejected": len(rejected), "compounds_with_members": len(out["members"]),
            "from": dict(Counter(o for v in cands.values() for o in v))}


GRAMMAR_VERSES = REPO / "internal/gita_pipeline/sources/grammar/verses"


def _grammar_lemmas() -> dict[str, list[str] | None]:
    """{stem: members or None} of every analysis (checked or fork option) in the grammar layer's verse records
    (sources/grammar/verses/*.json), when they are built."""
    out: dict[str, list[str] | None] = {}
    if not GRAMMAR_VERSES.exists():
        return out
    for f in sorted(GRAMMAR_VERSES.glob("*.json")):
        try:
            words = json.loads(f.read_text(encoding="utf-8")).get("words", [])
        except (OSError, ValueError):
            continue
        for w in words:
            ans = [w.get("analysis")] + [o.get("analysis") for o in w.get("forks") or [] if isinstance(o, dict)]
            for a in ans:
                if not isinstance(a, dict) or not a.get("stem"):
                    continue
                st = nfc(a["stem"])
                ms = a.get("members") or w.get("members")
                ms = [nfc(m) for m in ms if isinstance(m, str)] if isinstance(ms, list) and len(ms) > 1 else None
                if st not in out or (ms and not out[st]):
                    out[st] = ms
    return out


def lexicon_knows(stem: str) -> bool:
    """The kosha lists `stem` as a plain stem, or reads its nominative/accusative as a participle."""
    for f in (stem + "s", stem + "m", stem, stem[:-1] + "A" if stem.endswith("a") else stem):
        rs = Kosha.readings(f)
        if ("basic", stem) in rs or (f != stem and stem.endswith(("ta", "na", "at", "in")) and any(k == "krt" for k, _ in rs)):
            return True
    return False


def _sheet_worker(lemma):
    try:
        kind, why = lemma_kind(lemma)
        if kind == "participle":            # by root + affix: its own whole forms, each marked exact or ambiguous
            stem = to_slp(lemma)
            forms = {stem} if "indeclinable" in why else None
            s = usage_sheet(lemma, mode="exact", forms_override=forms)
            s["kind"], s["kind_reason"] = "participle", why
            return lemma, s, None
        if kind != "noun":
            return lemma, {"kind": kind, "reason": why, "status": "unsupported"}, None
        s = usage_sheet(lemma)
        s["kind"] = "noun"
        return lemma, s, None
    except Exception as e:                  # recorded per lemma, never silent
        return lemma, None, f"{type(e).__name__}: {e}"


def build_sheets(workers: int = 8, only: list[str] | None = None) -> dict:
    """Write OUT/sheets/<slug>.json for every candidate lemma with a Gītā place; record the rest."""
    import multiprocessing as mp
    t0 = time.time()
    lj = json.loads((OUT / "lemmas.json").read_text(encoding="utf-8"))
    lemmas = only or sorted(lj["candidates"])
    index()                                 # load once; forked workers share it
    sd = OUT / "sheets"
    sd.mkdir(parents=True, exist_ok=True)
    manifest, rejected, errors, skipped, qsec = {}, {}, {}, {}, []
    ctx = mp.get_context("fork")
    with ctx.Pool(workers) as pool:
        for lemma, s, err in pool.imap_unordered(_sheet_worker, lemmas, chunksize=8):
            if err:
                errors[lemma] = err
                continue
            if "reason" in s:               # a verb, participle or function word: no sheet, the reason recorded
                skipped[lemma] = s
                continue
            qsec.append(s["timing"]["query_sec"])
            if not s["gita"]["verses"]:
                rejected[lemma] = "no Gītā place found by the compound-aware classifier"
                continue
            f = sd / f"{_slug(lemma)}.json"
            f.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
            manifest[lemma] = {"file": f"sheets/{f.name}", "kind": s.get("kind", "noun"), "status": s.get("status"),
                               "mode": s.get("mode"), "gita_verses": len(s["gita"]["verses"]),
                               "epic_verses": s["counts"]["epic"]["verses"],
                               "flags": [k for k, v in s["flags"].items() if v["value"]]}
    qsec.sort()
    if not only:                            # a sheet of an earlier build that is no longer valid is removed
        keep = {Path(v["file"]).name for v in manifest.values()}
        for f in sd.glob("*.json"):
            if f.name not in keep:
                f.unlink()
    stats = {"lemmas": len(lemmas), "sheets": len(manifest), "skipped": len(skipped),
             "skipped_by_kind": dict(Counter(v["kind"] for v in skipped.values())),
             "rejected_no_gita_place": len(rejected),
             "errors": len(errors), "build_sec": round(time.time() - t0, 1),
             "query_sec_median": qsec[len(qsec) // 2] if qsec else None,
             "query_sec_p95": qsec[int(len(qsec) * 0.95)] if qsec else None, "query_sec_max": qsec[-1] if qsec else None,
             "query_over_0.3s": sum(1 for q in qsec if q > 0.3)}
    if not only:
        (OUT / "manifest.json").write_text(json.dumps({"note": PROVISIONAL, "stats": stats, "sheets": manifest,
                                                      "skipped": skipped, "rejected": rejected, "errors": errors},
                                                     ensure_ascii=False, indent=0), encoding="utf-8")
    return stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build-index")
    s = sub.add_parser("sheet")
    s.add_argument("lemma")
    s.add_argument("--members")
    s.add_argument("--out")
    ss = sub.add_parser("session-sheet")
    ss.add_argument("lemma")
    ss.add_argument("--members")
    ss.add_argument("--max-chars", type=int, default=SESSION_MAX_CHARS)
    p = sub.add_parser("parallels")
    p.add_argument("locus")
    sub.add_parser("lemmas")
    b = sub.add_parser("build-sheets")
    b.add_argument("--workers", type=int, default=8)
    b.add_argument("--only")
    a = ap.parse_args(argv)
    if a.cmd == "build-index":
        print(json.dumps(build_index(), ensure_ascii=False, indent=1))
    elif a.cmd == "sheet":
        r = usage_sheet(a.lemma, a.members.split(",") if a.members else None)
        txt = json.dumps(r, ensure_ascii=False, indent=1)
        if a.out:
            Path(a.out).write_text(txt, encoding="utf-8")
        else:
            print(txt)
    elif a.cmd == "session-sheet":
        print(json.dumps(session_sheet(a.lemma, a.members.split(",") if a.members else None, a.max_chars),
                         ensure_ascii=False, indent=1))
    elif a.cmd == "parallels":
        print(json.dumps(gita_parallels(a.locus), ensure_ascii=False, indent=1))
    elif a.cmd == "lemmas":
        print(json.dumps(build_lemma_list(), ensure_ascii=False, indent=1))
    elif a.cmd == "build-sheets":
        print(json.dumps(build_sheets(a.workers, a.only.split(",") if a.only else None), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
