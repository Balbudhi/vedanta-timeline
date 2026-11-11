"""Grammar records for the Bhagavad-Gītā (docs/GITA_PIPELINE_SPEC.md §2.1, build B1).

One record per BORI verse: the pada split, and for each pada one checked analysis, or the
grammatical options that remain (a fork) with their warrants, plus the decode (the sūtras that
introduce each affix and the sūtras that state its meaning, with the Kāśikā, Siddhāntakaumudī and
Laghusiddhāntakaumudī text). Code decides only what the grammar decides; the model decides forks.

Query
-----
``verse_grammar(locus: str, engine: Engine | None = None) -> dict``

Input: ``locus`` 'C.V' in BORI numbering (C in 1..18, V in 1..the chapter's verse count).
Raises ``ValueError`` for a malformed or unknown locus, ``RuntimeError`` when the grammar engine
(prakriya ``scripts/gita_kit/grammar.py`` under the Vidyut venv) is unavailable or no split
candidate recomposes the verse.

Output (all Sanskrit IAST NFC; every quotation carries its prakriya ``path:line`` locus)::

  {"schema", "locus", "text", "bori_loci",
   "split": {"padas": [str],
             "tokens": [{"bori", "padas", "sources", "basis", "rejected": [{"padas", "sources"}]}],
             "gita_gita": [str] | None},
   "words": [{"i", "form" (the BORI token), "pada" (citation form), "bori_token", "members_written"?,
              "analysis": {id, ids, kind, stem, root: {dhatu, root, gana, gana_name, dp, dp_locus, artha,
                           pada, upasargas, sanadi} | None, root_homonyms?, vibhakti, vacana, linga,
                           linga_options?, lakara, purusha, voice, prayoga, krt, taddhita, members, avyaya,
                           pausal, source, derivable, derivations?, rule?} | None,
              "agreement": [{"i", "pada", "basis"}],
              "decode": {"steps": [{"sutra", "text", "kashika", "sk", "lsk", "result"}],
                         "affix_meanings": [{"affix", "kind", "sutra", "artha", "text", "kashika", "verified"}],
                         "derivation": {...}, "route_note"?} | None,
              "forks": [{"kind": "analysis"|"root"|"derivation"|"meaning", "reading", "warrant",
                         "analysis"?, "decode"?, "agreement"?, "meaning_forks"?}],
              "status": "checked"|"fork"|"unresolved", "reason",
              "eliminated": [{"rule", "premises", "rejected"}], "open": [{"kind", "options", "why_open"}],
              "compound"?, "formation"?, "case_meaning"?, "arsha"?, "root_decision"?,
              "variants"?: [{"reading", "analysis", "agreement"}] (other cases of the same word; also on forks),
              "members"?: [stem, ...] (a compound's member stems),
              "dispositions": {analysis_id: "kept" | "merged into <id>: <why>" | "dropped: <why>"}}],
   "sutra_texts": {sutra: {"text", "ashtadhyayi", "kashika": {text, locus}, "sk": {number, text, locus},
                           "lsk": {number, text, locus}}},
   "provenance": {...}}

In ``decode`` the ``kashika``, ``sk`` and ``lsk`` of a step or meaning row are loci; their texts are in
``sutra_texts`` once per verse.

Invariants:
- ``split.padas`` lists the words in verse order; every BORI token yields at least one pada.
- status "checked": one form reading remains (stem, case, number, verb categories); ``analysis`` and
  ``decode`` are set. Alternative derivations of that same form (√yuj + ghañ or + gha; a stem's root
  homonyms) are in ``analysis.derivations`` / ``analysis.root_homonyms`` and listed as forks of kind
  "derivation"; meaning forks of the affix (3.2.126 lakṣaṇa/hetu; kṛtya karmaṇi/arhe/śaki) as kind
  "meaning". status "fork": ``analysis`` is None and ``forks`` holds every remaining option (≥ 2) of
  kind "analysis" (different forms) or "root" (one verb form from different roots: vac/vah), each
  with its own analysis, decode, agreement and warrant. status "unresolved": the engine and the rules
  give no reading (the reason is recorded).
- Every engine analysis id of the pada is in ``dispositions``; an id is "dropped" only by a rule
  named there.

2026-11-11 (DESIGN §2.1, AUDIT_SANSKRIT §7, the lead's review): no commentary is read (the split drops the
engine's commentator proposals; vocatives and spellings are decided by sandhi: 8.3.15 pausa, the hiatus of a lost
visarga, 8.2.66); genders from the Sanskrit lexicons only (`_kosha_genders`, no Monier-Williams); the affix sūtras'
conditions (3.3.118 gha, 3.2.1 aṇ, 3.2.78 ṇini, 3.3.57 ap, 3.3.106 aṅ, 7.2.115 vṛddhi); matup/tarap/tamap as
taddhitas; the clause rules of `_clause_rules` (government, coordination, lists, relative clauses, 2.4.26); root
decisions recorded in ROOT_DECISIONS and a noun's root only where a lexicon names it (`_root_support`); compound
types, formations (with the lexicons' etymology), case meanings, the ārṣa flag, and every residual judgement with
why_open in `open`. Every reading a rule removes is in the word's `eliminated` with its premises.

Method (study/grammar REPORT §5, measured defects in brackets):
1. Split. Candidates from ``grammar.split`` (Vidyut segmentations scored by each commentator's
   vocabulary and by the kosha, and the gita/gita word list) are aligned to the BORI tokens; per
   token the options are ranked: every pada analysable (root nouns aside); the gita/gita list
   (compound members it writes apart are joined; a particle it writes joined, kaścit, is split);
   more closed-class particles split off by vowel fusion (neha, cāham, itīyam); the number of
   commentators who write every pada; fewer padas. [first split wrong in 6/12 verses; vocatives
   split: fixed in grammar.py `_segment_hemistich`]
2. Readings: the engine's analyses of the pada; kvip/vic root nouns dropped when another reading
   fits; vocatives dropped unless no other reading fits or a commentator addresses the word
   ("he X"); readings that differ only by gaṇa or Dhātupāṭha copy collapsed (distinct arthas kept as
   a root fork); a basic stem merged into its derivation; the gender of asmad/yuṣmad dropped;
   compound segmentations kept only when they match the members the gita/gita list or the
   commentators write. [59% noise; affix_name received a dict]
3. Readings added by rule: the ārṣa parasmaipada of an ātmanepadin root (yatati) and its ārṣa
   śatṛ (yatatām); asmad/yuṣmad + tasil (mattaḥ, 5.3.7); karmakartṛ beside every karmaṇi form
   (3.1.87), dropped when the verse has an instrumental. [missing for yatati, yatatām, mattaḥ]
4. Agreement across the verse: a participle, pronominal or compound in the nominative needs a
   nominative or a verb's subject of its number and gender (2.3.46); a dual pronoun, participle or
   verb needs another dual; a participle homographic with the word's finite verb (bhavati, yānti)
   needs an agreeing word; in other cases agreement only narrows a modifier's gender. A karmakartṛ
   reading goes when the verse has an instrumental. Commentator glosses decide where a reading has
   a standard equivalent they write (te → tubhyam/tava, yatatām → yatamānānām).
5. Decode: the derivation steps of chapters 3–5, voice (1.3.12–93), kāraka (1.4.23–55) and the
   meaning sūtras, each joined to the sūtra index (grammar_sutras.py).
6. (audit 2026-11-10: 47% of words were forks, half of them one stem in two cases; ungrammatical and junk
   options; mahābāho split as mahāba aho.) The split: the gita/gita list is aligned token by token when the
   whole verse does not align (`_align_loose`; its ṭ-for-v spelling is read as v); code splits a particle off
   only a word the lexicon does not know, unless both parts are particles (`_known_whole`); a finite verb is
   not joined into a compound (bhava arjuna). The readings: a ṭāp/ṅīp stem only feminine; a derived stem must
   decline to the form (`_stem_mismatch`); a bare stem equal to the surface yields to the case form of another
   stem (karmaṇi of karman); enclitics never begin a pāda (8.1.18); a particle (cādi, prādi) excludes verb
   homographs (cana, ati); an augmentless verb after mā only for an open-class word; final -n read as -t only
   where no reading has the -n form (8.4.45: yuñjan); the noun's gender from the Sanskrit lexicons
   (`lexicon_entry`: Amarakośa liṅga, SKD/VCP headword gender; an adjective, compound or participle by its own entry,
   the adverbial neuter accusative kept); stems no lexicon lists and no productive rule forms yield to listed or
   derived ones; a rare word yields to an absolutive or
   infinitive (kartum); vocatives masculine (the Gītā's addressees are men). Across the verse, until nothing
   changes: modifiers need a head (adjectives included; the subject of a first- or second-person verb is
   masculine); prohibitive mā takes a verb (3.3.175); a verb's nominal homograph needs a decided partner.
   Readings of one meaning (one stem, or one verb form) that differ only in case, number or gender are one
   option with `variants` and `analysis.case_options`; a fork remains only between meanings. Each compound
   word carries `members` (the engine's samāsa analysis, or the members the gita/gita list writes).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
GITA = HERE.parent
if str(GITA) not in sys.path:
    sys.path.append(str(GITA))  # after the standard library: scripts/gita/queue.py shadows `queue`
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from gitapipe import common as C  # noqa: E402
from gitapipe import names as N  # noqa: E402
from gitapipe import oracle as O  # noqa: E402
from gitapipe import stage_a as SA  # noqa: E402
import grammar_sutras as GS  # noqa: E402

SCHEMA = "gita-grammar-record/1"
OUT_DIR = C.PIPE / "sources/grammar"
VERSES_DIR = OUT_DIR / "verses"
GG = "gita-gita word_meanings"

ROOT_NOUN_KRT = {"kvip", "vic", "kvin", "ṇvi", "viṭ"}          # not kvasu: vidvān is √vid + kvasu
# kṛt affixes the grammar restricts to names (3.3.174 ktic ktau ca saṃjñāyām, in a blessing): read only
# when nothing else fits, like the root nouns
NAME_ONLY_KRT = {"ktic"}
PARTICIPLE_KRT = {"kta", "ktavatu", "śatṛ", "śānac", "tavya", "tavyat", "anīyar", "yat", "ṇyat", "kyap",
                  "kānac", "kvasu", "kelimar"}
KRTYA = {"tavya", "tavyat", "anīyar", "yat", "ṇyat", "kyap", "kelimar"}
SARVANAMA = {"sarva", "viśva", "ubha", "ubhaya", "anya", "anyatara", "itara", "tad", "yad", "etad", "idam",
             "adas", "eka", "kim", "katara", "katama", "yatara", "yatama", "tatara", "tatama", "ekatara",
             "pūrva", "para", "avara", "dakṣiṇa", "uttara", "apara", "adhara", "sva", "antara"}
PERSONAL = {"asmad", "yuṣmad"}
# closed-class words a split may separate by vowel fusion (study measure700c.py FUNC list)
FUNC = {"ca", "eva", "iti", "iva", "api", "na", "iha", "tu", "hi", "vā", "cit", "cid", "cana", "aham", "idam",
        "iyam", "ayam", "asmi", "asi", "u", "atha", "tat", "tad", "yat", "yad", "te", "me", "sa", "saḥ", "tvam",
        "evam", "yaḥ", "kaḥ", "kim", "ha", "punaḥ", "ataḥ", "nu", "khalu", "vai", "etat", "enam", "imam", "mām",
        "tam", "tām", "atra", "tatra", "yatra", "adya", "iti"}

# 8.1.20–23 enclitics: the full forms a commentator writes for each reading (gloss check)
ENCLITIC_FULL = {
    ("asmad", "dvitīyā", "ekavacana"): ["mām"], ("asmad", "caturthī", "ekavacana"): ["mahyam", "mahyaṃ"],
    ("asmad", "ṣaṣṭhī", "ekavacana"): ["mama"], ("yuṣmad", "dvitīyā", "ekavacana"): ["tvām"],
    ("yuṣmad", "caturthī", "ekavacana"): ["tubhyam", "tubhyaṃ"], ("yuṣmad", "ṣaṣṭhī", "ekavacana"): ["tava"],
    ("asmad", "dvitīyā", "bahuvacana"): ["asmān"], ("asmad", "caturthī", "bahuvacana"): ["asmabhyam"],
    ("asmad", "ṣaṣṭhī", "bahuvacana"): ["asmākam"], ("yuṣmad", "dvitīyā", "bahuvacana"): ["yuṣmān"],
    ("yuṣmad", "caturthī", "bahuvacana"): ["yuṣmabhyam"], ("yuṣmad", "ṣaṣṭhī", "bahuvacana"): ["yuṣmākam"],
    ("asmad", "dvitīyā", "dvivacana"): ["āvām"], ("asmad", "caturthī", "dvivacana"): ["āvābhyām"],
    ("asmad", "ṣaṣṭhī", "dvivacana"): ["āvayoḥ"], ("yuṣmad", "dvitīyā", "dvivacana"): ["yuvām"],
    ("yuṣmad", "caturthī", "dvivacana"): ["yuvābhyām"], ("yuṣmad", "ṣaṣṭhī", "dvivacana"): ["yuvayoḥ"],
}
ENCLITICS = {"me", "te", "naḥ", "vaḥ", "nau", "vām", "mā", "tvā"}

# ārṣa parasmaipada: thematic parasmaipada ending → (ātmanepada ending, lakāra, puruṣa, vacana)
ARSHA_TIN = [("anti", "ante", "laṭ", "prathama", "bahuvacana"), ("ti", "te", "laṭ", "prathama", "ekavacana"),
             ("si", "se", "laṭ", "madhyama", "ekavacana"), ("āmi", "e", "laṭ", "uttama", "ekavacana"),
             ("ātha", "adhve", "laṭ", "madhyama", "bahuvacana"), ("āmaḥ", "āmahe", "laṭ", "uttama", "bahuvacana"),
             ("antu", "antām", "loṭ", "prathama", "bahuvacana"), ("atu", "atām", "loṭ", "prathama", "ekavacana"),
             ("et", "eta", "vidhiliṅ", "prathama", "ekavacana"), ("eyuḥ", "eran", "vidhiliṅ", "prathama", "bahuvacana"),
             ("a", "asva", "loṭ", "madhyama", "ekavacana")]      # yudhya ~ yudhyasva (8.7)
# śatṛ (thematic stem in -at) case endings → (vibhakti, vacana, liṅga list, śānac a-stem ending)
SATR_ENDINGS = [("antam", "dvitīyā", "ekavacana", ["puṃliṅga"], "amānam"),
                ("antaḥ", "prathamā", "bahuvacana", ["puṃliṅga"], "amānāḥ"),
                ("antau", "prathamā", "dvivacana", ["puṃliṅga"], "amānau"),
                ("atām", "ṣaṣṭhī", "bahuvacana", ["puṃliṅga", "napuṃsakaliṅga"], "amānānām"),
                ("atsu", "saptamī", "bahuvacana", ["puṃliṅga", "napuṃsakaliṅga"], "amāneṣu"),
                ("atā", "tṛtīyā", "ekavacana", ["puṃliṅga", "napuṃsakaliṅga"], "amānena"),
                ("ataḥ", "ṣaṣṭhī", "ekavacana", ["puṃliṅga", "napuṃsakaliṅga"], "amānasya"),
                ("an", "prathamā", "ekavacana", ["puṃliṅga"], "amānaḥ")]
# nipātas (1.4.57 cādayo 'sattve, Gaṇapāṭha cādi) and pronouns (1.1.27 sarvādīni sarvanāmāni): closed
# classes. A surface that is one of these is not read as an open-class homograph (aha ← √ah + gha for
# aham, ap loc. for api, mā ← √me + ac for mām).
NIPATA = {"ca", "na", "eva", "api", "iti", "iva", "hi", "tu", "vā", "cit", "cid", "cana", "u", "ha", "sma", "iha",
          "atha", "tathā", "yathā", "evam", "punar", "punaḥ", "ced", "cet", "nu", "khalu", "kila", "vai", "ā", "mā",
          "aho", "bata", "he", "om", "atra", "tatra", "yatra", "kva", "katham", "yadi", "tadā", "yadā", "kadā",
          "sadā", "sarvadā", "tataḥ", "yataḥ", "ataḥ", "itaḥ", "kutaḥ", "adya", "iva", "nanu", "api", "ca", "svid",
          "vinā", "ṛte", "saha", "pṛthak", "yāvat", "tāvat", "kutra", "nūnam", "hanta", "nahi", "jātu", "dhik", "aho",
          "tūṣṇīm", "mṛṣā",
          "asti", "asmi", "asi",
          # 1.4.58 prādayaḥ: the upasargas are nipātas; standing alone (nāti, ati) they are not √at, √āp
          "ati", "adhi", "anu", "apa", "abhi", "ava", "ud", "upa", "ni", "parā", "pari", "pra", "prati", "vi", "sam", "su"}
CADI_VERB_FORMS = {"asti", "asmi", "asi"}   # cādi items that are the verb's own forms (Gaṇapāṭha cādi)
GANAPATHA = C.PRAKRIYA / "sources/primary/panini/ganapatha/ganapatha_wikisource_clean.txt"


# the lists' headings, accent notes, class descriptions and metalinguistic items (not words)
_GANA_EDITORIAL = {"svarādiḥ", "cādiḥ", "antodāttāḥ", "antodāttaḥ", "ādyudāttāḥ", "ādyudāttaḥ", "cādirapyākṛtigaṇaḥ",
                   "tasilādayaḥprākpāśapaḥ", "śasprabhṛtayaḥprāksamāsāntebhyaḥ", "kṛtvorthāḥ", "tasivatī", "nānāñau",
                   "etadantamapyavyayam", "nañ", "māṅ", "tak", "uñ", "ukañ", "caṇ", "ātaḥ", "ai", "au", "am", "ām"}


@lru_cache(maxsize=1)
def _avyaya_gana() -> dict[str, str]:
    """The cādi (1.4.57 cādayo 'sattve) and svarādi (1.1.37 svarādinipātam avyayam) items of the
    Gaṇapāṭha, IAST pausal → 'path:line' of the list. A pada that is one of them has an avyaya reading."""
    lines = GANAPATHA.read_text(encoding="utf-8").split("\n")
    out: dict[str, str] = {}
    for head in ("स्वरादिः", "चादिः"):
        i = next(k for k, l in enumerate(lines) if l.strip().endswith(head) and l.strip()[0] in "०१२३४५६७८९")
        k = i + 1 if "(" not in lines[i + 1] else i + 2       # skip the sūtra line
        for item in lines[k].split("।"):
            t = GS.iast(item.strip())
            if not t or " " in t or "(" in t or len(t) < 2 or t.endswith(("ḥ", ":")) and False:
                continue
            t = re.sub("[sr]$", "ḥ", t)
            if re.fullmatch("[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]+", t) and t not in _GANA_EDITORIAL:
                out.setdefault(t, f"{GS.rel(GANAPATHA)}:{k + 1}")
    return out
CLOSED_STEMS = SARVANAMA | PERSONAL
# numerals: their stems and genders are grammar's, not the lexicon's (dvi, dva; tri, trayas)
NUMERALS = {"eka", "dvi", "dva", "tri", "catur", "pañcan", "ṣaṣ", "saptan", "aṣṭan", "navan", "daśan", "ubha", "ubhaya"}
# a kṛt affix the grammar allows only after an upapada (3.3.126 īṣadduḥsuṣu kṛcchrākṛcchrārtheṣu khal)
KRT_UPAPADA = {"khal": (("īṣat", "īṣad", "dus", "dur", "duḥ", "duṣ", "su"), "3.3.126 īṣadduḥsuṣu kṛcchrākṛcchrārtheṣu khal")}
# roots another root replaces (the derivation is the substitute's): 2.4.52 asterbhūḥ, 2.4.53 brūvo vaciḥ,
# 2.4.54 cakṣiṅaḥ khyāñ, 2.4.56 ajer vy aghañapoḥ
ROOT_SUBSTITUTE = {"as": ("bhū", "2.4.52"), "brū": ("vac", "2.4.53"), "cakṣ": ("khyā", "2.4.54"), "aj": ("vī", "2.4.56")}


def _nkey(s: str | None) -> str:
    """Key of an indeclinable's stem: final s and ḥ alike (itas / itaḥ)."""
    return re.sub("s$", "ḥ", _mod(s or ""))
# gender an affix fixes (the affix's own sūtra or the Liṅgānuśāsana); a reading of another gender is
# not a form of that affix (a ktin noun is feminine: vetti, viddhi, asti, iti are not ktin nouns)
KRT_GENDER = {
    "ktin": ("strīliṅga", "3.3.94 striyāṃ ktin"),
}  # not gha (3.3.118 'prāyeṇa': mostly masculine) nor ghañ (Liṅgānuśāsana rules have exceptions): pada n.

TASIL = {"mattaḥ": ("asmad", "ekavacana"), "tvattaḥ": ("yuṣmad", "ekavacana"),
         "asmattaḥ": ("asmad", "bahuvacana"), "yuṣmattaḥ": ("yuṣmad", "bahuvacana")}

MEANING_RANGES = [((1, 3, 12), (1, 3, 93)), ((1, 4, 23), (1, 4, 55)), ((2, 1, 1), (2, 3, 73)),
                  ((3, 1, 1), (5, 4, 160))]


class GrammarError(RuntimeError):
    pass


# ---------------------------------------------------------------- lexicon genders (the Sanskrit lexicons)
# Owner 2026-11-11: a noun's gender is the Sanskrit lexicons', never Monier-Williams'. The index joins every
# headword of the Amarakośa, Halāyudha and the Vaijayantī (their liṅga labels) and of the Śabdakalpadruma
# and Vācaspatya (the gender written after the head: puṃ / strī / klī / tri, pu0 / strī0 / na0 / tri0 /
# avya0). Genders come from the Amarakośa, SKD and VCP (PRIMARY_LEX); Halāyudha and the Vaijayantī give a
# gender only where those three give none. A stem none of them lists has no lexicon gender: its gender
# reading stays open (no fallback to any other dictionary).
KOSHA_INDEX = OUT_DIR / "kosha_genders.json"
KOSHA_SCHEMA = "gita-kosha-genders/1"
PRIMARY_LEX = ("Amarakośa", "Śabdakalpadruma", "Vācaspatya")
_G3 = ["puṃliṅga", "strīliṅga", "napuṃsakaliṅga"]
_KCODE = {"P": "p", "M": "p", "m": "p", "PUM": "p", "पुं": "p", "पुंल्लिङ्ग": "p", "S": "s", "F": "s", "STRI": "s",
          "Stri": "s", "स्त्री": "s", "N": "n", "NAP": "n", "नपुं": "n", "नपुंसक": "n", "V": "t", "Tri": "t", "T": "t",
          "त्रि": "t", "A": "a", "Avyaya": "a", "avyaya": "a", "Indec": "a", "Ind": "a", "PN": "pn", "पुंनपुंसक": "pn",
          "PS": "ps", "पुंस्त्री": "ps", "SN": "sn", "PB": "p", "SB": "s", "PD": "p", "SD": "s", "NA": "na",
          "पुंस्त्रीनपुंसक": "psn", "M/F": "ps"}
_KLETTER = {"p": "puṃliṅga", "s": "strīliṅga", "n": "napuṃsakaliṅga"}


def _kosha_codes(code: str) -> str:
    """A kośa liṅga label as letters: p, s, n (the genders), t (triṣu, the head's gender), a (avyaya)."""
    code = (code or "").strip()
    if code in _KCODE:
        return _KCODE[code]
    return "".join(_KCODE.get(p, "") for p in re.split(r"[,/ ]+", code) if p)


def _skd_codes(g: str) -> str:
    out = ""
    for t in re.split(r"[\s\-,]+", g or ""):
        if t.startswith("pu"):
            out += "p"
        elif t.startswith("st"):
            out += "s"
        elif t.startswith("kl"):
            out += "n"
        elif t.startswith(("tri", "trī")):
            out += "t"
        elif t in ("vya", "avya", "bya", "avyaya"):
            out += "a"
    return out


_VCP_G = {"पु०": "p", "पुं": "p", "पुं०": "p", "स्त्री": "s", "स्त्री०": "s", "न०": "n", "क्ली०": "n", "त्रि०": "t",
          "अव्य०": "a"}


def _degem(d: str) -> set[str]:
    """Spellings of a Devanāgarī head as a stem key: as written, with the consonant doubled after r undone
    (कर्म्म = कर्म) and a consonant doubled before r/v/y undone (पुत्त्र = पुत्र) — the SKD/VCP orthography."""
    a = re.sub(r"र्([क-ह])्\1", r"र्\1", d)
    return {d, a, re.sub(r"([क-ह])्\1्(?=[रवय])", r"\1्", a)}


def _skd_stems(head: str, bracket: str | None) -> set[str]:
    """The stems an SKD head (written in the nominative: बुद्धिः, गन्धं, तेजः [स्], शशी [न्]) stands for."""
    h = re.sub(r"\([^)]*\)", "", head).replace(" ", "").replace("-", "")
    b = (bracket or "").strip("[] ,")
    if not b:
        return {re.sub("[ःं]$", "", h)}
    if b == "न्":
        if h.endswith("ी"):
            return {h[:-1] + "िन्"}
        if h.endswith("ा"):
            return {h[:-1] + "न्"}
        return {re.sub("[ःं]$", "", h) + "न्"}
    if b == "स्":
        if h.endswith("ः"):
            return {h[:-1] + "स्"}
        if h.endswith("ान्"):
            return {h[:-3] + "स्"}
        if h.endswith("ा"):
            return {h[:-1] + "स्"}
        return {h + "स्"}
    if b in ("ऋ", "तृ"):
        return {h[:-1] + "ृ"} if h.endswith("ा") else {h}
    if b == "त्":
        if h.endswith("ान्"):
            return {h[:-3] + "त्"}
        if h.endswith("न्"):
            return {h[:-2] + "त्"}
        return {h}
    if b == "म्":
        return {re.sub("ं$", "म्", h)}
    if len(b) == 2 and b.endswith("्") and h.endswith("्"):
        return {h[:-2] + b}                       # अंशभाक् [ज्] → अंशभाज्
    return {re.sub("[ःं]$", "", h)}


def _vcp_stems(head: str) -> set[str]:
    """A VCP head (a stem: मनस्, भूमि(मी), अति(ती)सार): with and without its bracketed variant."""
    out = {re.sub(r"\([^)]*\)", "", head)}
    m = re.search(r"([क-ह](?:्[क-ह])*[ा-ौ]?)\(([^)]*)\)", head)
    if m:
        out.add(head[:m.start()] + m.group(2) + head[m.end():].split("(")[0].replace(")", ""))
    return {x for x in out if x}


def _build_kosha_genders() -> dict:
    import lexical as L                       # the lexical layer's readers of the same sources
    raw: dict[str, dict] = {}

    def add(deva_stem: str, work: str, codes: str, size: int) -> None:
        for d in _degem(C.nfc(deva_stem)):
            k = _lex_key(L.iast(d))
            if not k or not re.search("[aāiīuūṛṝḷeo]", k):
                continue
            e = raw.setdefault(k, {"src": {}, "n": 0})
            e["src"].setdefault(work, "")
            e["src"][work] = "".join(sorted(set(e["src"][work] + codes)))
            e["n"] += size
    for work, (jp, _cp, title) in L.KOSHA.items():
        for x in json.loads(jp.read_text(encoding="utf-8"))["data"]:
            for w in x["words"]:
                add(w["word"], {"amara": "Amarakośa", "halayudha": "Halāyudha", "yaadavakosha": "Vaijayantī"}[work],
                    _kosha_codes(w.get("linga")), 1)
    skd = L._dict("skd")
    for i, tw in skd["text"].items():
        t = tw[0]
        if "कविकल्पद्रुमः" in t[:250]:
            continue                                # a root entry
        m = re.match(r"^([^,]+),\s*(\[[^\]]*\])?\s*([^,(]{0,25}?),\s*", t)
        if not m:
            continue
        for st in _skd_stems(m.group(1).strip(), m.group(2)):
            add(st, "Śabdakalpadruma", _skd_codes(L.iast(m.group(3))), 1 + len(t) // 400)
    vcp = L._dict("vcp")
    for i, tw in vcp["text"].items():
        t = tw[0]
        if L._VCP_ROOT.match(t):
            continue
        toks = t.split()
        if not toks:
            continue
        codes = ""
        for tok in toks[1:4]:
            if tok in _VCP_G:
                codes += _VCP_G[tok]
            else:
                break
        for st in _vcp_stems(toks[0]):
            add(st, "Vācaspatya", codes, 1 + len(t) // 400)
    out = {}
    for k, e in raw.items():
        prim = "".join(e["src"].get(w, "") for w in PRIMARY_LEX)
        codes = prim if re.search("[psnt]", prim) else "".join(e["src"].values())
        g = sorted({_KLETTER[c] for c in codes if c in _KLETTER} | (set(_G3) if "t" in codes else set()), key=_G3.index)
        out[k] = {"g": g, "adj": "t" in codes, "noun": bool(re.search("[psn]", codes)),
                  "ind": "a" in prim, "n": e["n"],
                  "src": {w: e["src"][w] for w in sorted(e["src"])}}
    return out


@lru_cache(maxsize=1)
def _kosha_genders() -> dict[str, dict]:
    """Stem key → {"g": [liṅga ...] (the lexicons' genders; triṣu gives all three), "adj": a triṣu/vācyaliṅga
    label, "noun": a gender label, "ind": an avyaya label, "n": entries weighted by length (how much the
    lexicons say: tejas 25, teja 0), "src": {work: label letters p s n t a}}. Built once into the grammar store
    (kosha_genders.json) from the prakriya copies of the five lexicons."""
    if KOSHA_INDEX.is_file():
        d = json.loads(KOSHA_INDEX.read_text(encoding="utf-8"))
        if d.get("schema") == KOSHA_SCHEMA:
            return d["stems"]
    stems = _build_kosha_genders()
    KOSHA_INDEX.parent.mkdir(parents=True, exist_ok=True)
    tmp = KOSHA_INDEX.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps({"schema": KOSHA_SCHEMA, "sources": ["amara.json", "halayudha.json", "yaadavakosha.json",
                                                                   "skd.json", "vcp.json"], "stems": stems},
                              ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, KOSHA_INDEX)
    return stems


def lexicon_entry(stem: str | None) -> dict | None:
    """The Sanskrit lexicons' record of a stem (`_kosha_genders`), or None when no lexicon lists it."""
    return _kosha_genders().get(_lex_key(stem or "")) if stem else None


def lexicon_gender(stem: str | None) -> list[str] | None:
    """The genders the lexicons give the stem, or None when they give none (the gender reading stays open)."""
    e = lexicon_entry(stem)
    return e["g"] if e and e["g"] else None


def _lex_key(stem: str) -> str:
    """A stem's lexicon key: NFC, hyphens dropped, a nasal before a consonant as anusvāra (the lexicons write
    अंश and अङ्ग alike, the engine aṅśa or aṃśa)."""
    s = C.nfc(stem or "").replace("-", "")
    return re.sub("[ṃṅñṇnm](?=[kgcjṭḍtdpbśṣsyrlvh])", "ṃ", s)


# ---------------------------------------------------------------- engine
class Engine:
    """The grammar oracle (prakriya gita_kit grammar.py, Vidyut 0.4.0, non-authoritative) through
    the pipeline's venv worker; analyze/derive/split, cached per process."""

    def __init__(self) -> None:
        try:
            self.o = O.KitOracle(need_grammar=True, need_meaning=False)
        except O.OracleUnavailable as e:
            raise GrammarError(str(e)) from e
        self._a: dict[str, list[dict]] = {}
        self._k: dict[tuple, object] = {}

    def kit(self, op: str, *args):
        """A function of the prakriya kit (scripts/gita_kit/grammar.py) by name, with JSON arguments, through the
        venv worker (or in process under the Vidyut venv); cached; None where the kit raises (the caller then
        reports the derivation as unknown)."""
        key = (op, json.dumps(args, sort_keys=True, ensure_ascii=False))
        if key not in self._k:
            w = getattr(self.o, "worker", None)
            try:
                if w is not None:
                    res = w.call(op, *args)
                elif getattr(self.o, "grammar", None) is not None:
                    res = O._jsonable(getattr(self.o.grammar, op)(*args))
                else:
                    res = None
            except (O.OracleError, AttributeError, TypeError, ValueError, KeyError):
                res = None
            self._k[key] = res
        return self._k[key]

    def analyze(self, form: str) -> list[dict]:
        f = C.nfc(form).strip()
        if f not in self._a:
            try:
                self._a[f] = self.o.analyze(f)
            except O.OracleError:
                self._a[f] = []
        return self._a[f]

    def derive(self, a: dict) -> dict | None:
        try:
            return self.o.derive(a)
        except O.OracleError as e:
            return {"analysis_id": a.get("id"), "matches": False, "steps": [], "error": str(e)}

    def split(self, locus: str) -> list[dict]:
        """The engine's split candidates without the commentators' proposals: the prakriya splitter also
        segments each verse by every commentator's vocabulary ('commentator: X' sources) and ranks the
        candidates by how many sources agree. Commentaries reach nothing before the witness stage (owner
        order; review 2026-11-11), so every candidate is fetched (keep_all), the commentator sources are
        removed, a candidate only commentators proposed is dropped, and the rest are ranked by the
        non-commentary evidence alone (recomposes the saṃhitā, sources, analysable tokens, fewer tokens)."""
        w = getattr(self.o, "worker", None)
        if w is not None:
            raw = w.call("split", locus, True)
        elif getattr(self.o, "grammar", None) is not None:
            raw = O._jsonable(self.o.grammar.split(locus, True))
        else:
            raw = self.o.split(locus)
        out = []
        for k, c in enumerate(raw or []):
            c = O.normalise_split(c, k) if not isinstance(c, dict) or "tokens" not in c or "id" not in c else dict(c)
            src = [x for x in c.get("sources") or [] if not str(x).startswith("commentator")]
            if not src:
                continue
            out.append(dict(c, sources=src, agreement=len(src)))
        out.sort(key=lambda c: (not c.get("recomposes", True), -len(c["sources"]), len(c.get("unanalysed") or []),
                                len(c["tokens"])))
        return out

    def identity(self) -> dict:
        return self.o.identity()


# ---------------------------------------------------------------- small helpers
def _nm(x) -> str | None:
    """Affix name from the engine's krt/taddhita field (a dict {'name', ...} or a string)."""
    if not x:
        return None
    return N.affix_name(x)


def _mod(t: str) -> str:
    """Sandhi-tolerant spelling key of a pada (study measure700c.py `mod`)."""
    t = C.nfc(t).lower().replace("'", "").replace("’", "")
    t = re.sub("[ṃṅñṇnm](?=[kgcjṭḍtdpbśṣsyrlvh-])", "M", t)
    t = re.sub("[mṃ]$", "M", t)
    t = re.sub("[dn]$", "t", t)
    t = re.sub("[gṅ]$", "k", t)
    return t.replace("-", "")


_VS = [("aa", "ā"), ("aā", "ā"), ("āa", "ā"), ("āā", "ā"), ("ai", "e"), ("āi", "e"), ("aī", "e"), ("au", "o"),
       ("āu", "o"), ("aū", "o"), ("āe", "ai"), ("āo", "au"), ("ii", "ī"), ("iī", "ī"), ("īi", "ī"), ("uu", "ū"), ("aṛ", "ar"), ("ae", "ai"),
       ("ao", "au")]


def _skel(t: str) -> str:
    """Sandhi-insensitive skeleton (measure700c.py `skel`)."""
    t = C.nfc(t).lower().replace("'", "").replace("’", "")
    t = re.sub("[ṃṅñṇnm](?=[kgcjṭḍtdpbśṣsyrlvh-])", "M", t)
    t = re.sub("[mṃ]$", "M", t)
    t = re.sub("[dn]$", "t", t)
    t = re.sub("[gṅ]$", "k", t)
    t = _joinv(t.split("-")) if "-" in t else t
    t = t.replace("ḥ", "").replace("M", "m")
    for a, b in [("śc", "c"), ("st", "t"), ("ṣṭ", "ṭ"), ("śś", "ś"), ("ss", "s")]:
        t = t.replace(a, b)
    for a, b in [("d", "t"), ("g", "k"), ("b", "p"), ("ḍ", "ṭ"), ("j", "c"), ("o", "a"), ("r", "")]:
        t = t.replace(a, b)
    return t


def _joinv(parts: list[str]) -> str:
    s = parts[0]
    for p in parts[1:]:
        s2 = s + p
        for a, b in _VS:
            if s.endswith(a[0]) and p.startswith(a[1:]):
                s2 = s[:-1] + b + p[len(a) - 1:]
                break
        s = s2
    return s


def _hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def _parse_locus(locus: str) -> tuple[int, int]:
    m = re.fullmatch(r"\s*(\d{1,2})\.(\d{1,3})\s*", str(locus or ""))
    if not m:
        raise ValueError(f"malformed locus {locus!r}: expected 'C.V'")
    ch, v = int(m.group(1)), int(m.group(2))
    if ch not in C.VERSE_COUNTS or not 1 <= v <= C.VERSE_COUNTS[ch]:
        raise ValueError(f"no BORI verse {locus!r}")
    return ch, v


# ---------------------------------------------------------------- split
def _member_like(piece: str, eng: Engine) -> bool:
    """A non-final piece the gita/gita list writes apart inside one saṃhitā token is a compound
    member when the engine reads it, as written, only as a bare stem (the stem itself, a vocative
    singular) or not at all (jñāna asinā → jñāna-asinā)."""
    if _mod(piece) in {_mod(f) for f in FUNC}:
        return False
    own = [a for a in _all_readings(piece, eng) if _nm(a.get("krt")) not in ROOT_NOUN_KRT
           and C.nfc(a.get("pausal") or "") == C.nfc(piece)]
    if any((a.get("stem") or "") in CLOSED_STEMS or a.get("avyaya") or a.get("kind") == "tinanta" for a in own):
        return False                       # tava, anena, ātiṣṭha: a pronoun, particle or verb, not a member
    rs = [a for a in own if C.nfc(a.get("stem") or "") == C.nfc(piece)]
    if own and not rs:
        return False                       # asinā: an inflected word
    return all(a.get("vibhakti") == "sambodhana" and a.get("vacana") == "ekavacana" for a in rs)


_VOWELS = "aāiīuūṛṝḷeo"


def _has_verb(piece: str, eng: Engine) -> bool:
    """The piece, as written, is a finite verb (bhava in tasmād yogī bhavārjuna): a word, not a compound
    member, even where commentators quote the joined token."""
    return any(a.get("kind") == "tinanta" and C.nfc(a.get("pausal") or "") == C.nfc(piece) for a in eng.analyze(piece))


def _vowel_junction(left: str, right: str) -> bool:
    """Inside one BORI token two padas meet only by vowel sandhi (a consonant junction keeps the
    space: kaś cid, tad eva), so a split inside a token needs a vowel on both sides."""
    l, r = C.nfc(left), C.nfc(right)
    return bool(l) and bool(r) and (l[-1] in _VOWELS or l.endswith("ai") or l.endswith("au")) and r[0] in _VOWELS


def _all_readings(pada: str, eng: Engine) -> list[dict]:
    """The engine's analyses of a spelling and the rule readings that need no context."""
    return list(eng.analyze(pada)) + _tasil(pada) + _ena(pada, []) + _gana_avyaya(pada, list(eng.analyze(pada)))


# vowel sandhi read backwards (6.1.87, 6.1.88, 6.1.101, 6.1.77): fused vowel → (left end, right start)
_UNFUSE = {"ai": [("a", "e"), ("ā", "e"), ("a", "ai"), ("ā", "ai")], "au": [("a", "o"), ("ā", "o"), ("a", "au"), ("ā", "au")],
           "e": [("a", "i"), ("ā", "i"), ("a", "ī"), ("ā", "ī")], "o": [("a", "u"), ("ā", "u"), ("a", "ū"), ("ā", "ū")],
           "ā": [("a", "a"), ("ā", "a"), ("a", "ā"), ("ā", "ā")], "ī": [("i", "i"), ("ī", "i"), ("i", "ī")],
           "ū": [("u", "u"), ("ū", "u"), ("u", "ū")]}
PARTICLES = {"na", "ca", "eva", "iva", "api", "iti", "iha", "hi", "tu", "vā", "aham", "asmi", "asi", "asti", "āha",
             "atra", "tatra", "yatra", "atha", "adya", "uta", "iyam", "ayam", "idam", "imam", "imām", "ime", "imāni", "imau",
             "anena", "anayā", "asya", "asyāḥ", "asmai", "asmāt", "asmin", "ebhiḥ", "ebhyaḥ", "eṣām", "eṣu", "ābhiḥ", "āsām",
             "āsu", "enam", "enām", "enat", "enau", "enān", "eṣaḥ", "eṣā", "etat", "ete", "etāni", "etān", "etena", "etasya",
             "etasmin", "eteṣām", "eteṣu", "ubhau", "ubhe", "aho"}


def _junction_alternatives(left: str, right: str) -> list[tuple[str, str]]:
    """Other underlying shapes of a vowel junction the sources resolved one way: a/ā + e/ai (ai),
    a/ā + o/au (au), a/ā + a/ā (ā)."""
    l, r = C.nfc(left), C.nfc(right)
    if "-" in l or "-" in r or not l or not r or l[-1] not in "aā":
        return []
    out = []
    for a, b in (("ai", "e"), ("au", "o"), ("e", "ai"), ("o", "au")):
        if r.startswith(a):
            out.append((l, b + r[len(a):]))
    if r[0] in "aā":
        out.append((l, ("ā" if r[0] == "a" else "a") + r[1:]))
    out.append((l[:-1] + ("ā" if l[-1] == "a" else "a"), r))
    return [x for x in out if x != (l, r)]


LEFT_PARTICLES: set[str] = set()
_CLOSED_KEYS = {re.sub("[ḥrsśṣ](?=.)", "H", _mod(x)) for x in PARTICLES | NIPATA | FUNC}
# on the left of a fused word the engine does not know (nānupaśyanti, evāvatiṣṭhate, tavogram), not of a
# known one (nāradaḥ, vedaiḥ); with a particle on the right any left side goes (naiva, nāham)
LEFT_IF_UNKNOWN = {"na", "atha", "eva", "ca", "iva", "api", "hi", "tu", "vā", "iti", "tava", "mama", "asya", "tasya",
                   "yasya"}


def _particle_splits(piece: str, eng: Engine, depth: int = 2) -> list[list[str]]:
    """Splits of a piece at a fused vowel where one side is a particle and both sides analyse."""
    p = C.nfc(piece)
    if "-" in p or len(p) < 4:
        return []
    known = _known_whole(p, eng)            # only two closed-class words may be split out of a known word (vāpi)
    out = []
    for i in range(1, len(p) - 1):
        for fused, pairs in _UNFUSE.items():
            if p[i:i + len(fused)] != fused or (fused in ("a", "ā") and False):
                continue
            for l_end, r_start in pairs:
                left, right = p[:i] + l_end, r_start + p[i + len(fused):]
                # a particle splits off on the right (enclitics, pronouns: cāham, cainam, apradāyaibhyaḥ) or,
                # on the left, only the prepositive ones (na eva); vā, ca, eva never begin a word group (vedaiḥ)
                if len(left) < 2 or len(right) < 2:
                    continue
                if re.sub("o$", "aḥ", right) not in PARTICLES and right not in PARTICLES and left not in LEFT_PARTICLES \
                        and not (left in LEFT_IF_UNKNOWN and not _analysable(p, eng)):
                    continue
                rp = re.sub("o$", "aḥ", right) if re.sub("o$", "aḥ", right) in PARTICLES else right
                lefts = [[left]] if _analysable(left, eng) or (rp in PARTICLES and len(left) >= 3) else []
                if not lefts:
                    continue
                right = rp
                rights = [[right]] if _analysable(right, eng) or right in PARTICLES else []
                if depth > 1:
                    rights += _particle_splits(right, eng, depth - 1)
                for r in rights:
                    if known and not all(_okey(x) in _CLOSED_KEYS for x in [left] + r):
                        continue
                    if left in PARTICLES or r[0] in PARTICLES:
                        out.append([left] + r)
    uniq = []
    for x in out:
        if x not in uniq:
            uniq.append(x)
    return uniq[:6]


def _known_whole(pada: str, eng: Engine) -> bool:
    """The spelling is one known word: a nominal reading of the engine whose stem Monier-Williams lists with
    a gender (or a participle of a root), not a kvip/vic root noun, not the engine's last-resort compound
    decomposition (source 'vidyut-kosha-members', made only when nothing else analyses the form: mahāba =
    mahā + ba), not a verb (neha) or an indeclinable group (naiva). Code does not split a particle off a
    known word: mahābāho is not mahābā aho, jñeyam not jña iyam, aprameyam not aprama iyam."""
    def known(a: dict) -> bool:
        if _nm(a.get("krt")) in ROOT_NOUN_KRT or a.get("kind") == "tinanta":
            return False
        if a.get("source") == "vidyut-kosha-members":     # a compound of words (mahā + bāhu), not mahā + ba
            ms = [m.get("stem") for m in a.get("members") or [] if isinstance(m, dict)]
            return len(ms) > 1 and all(m and len(m) >= 3 and _member_known(m, None) for m in ms)
        if a.get("avyaya"):                # naiva, nāpi: particle groups the lexicon lists stay splittable
            return False
        lx = lexicon_entry(a.get("stem"))
        st = C.nfc(a.get("stem") or "")
        # a stem no lexicon lists that is two lexicon words written together (mahā + bāhu) is known too
        two = any((lexicon_entry(st[:i]) or {}).get("g") and (lexicon_entry(st[i:]) or {}).get("g")
                  for i in range(3, len(st) - 2))
        return bool(lx and lx["g"]) or two or (_nm(a.get("krt")) in PARTICIPLE_KRT and bool(a.get("dhatu")))
    return any(known(a) for a in eng.analyze(pada))


def _analysable(pada: str, eng: Engine) -> bool:
    rs = _all_readings(pada, eng)
    return any(_nm(a.get("krt")) not in ROOT_NOUN_KRT for a in rs) or _arsha_candidates(pada, eng) != []


def _token_options(locus: str, iast_text: str, cands: list[dict], eng: Engine) -> list[dict]:
    builder = C.import_builder()
    n_tok = len(builder.samhita_tokens(iast_text))
    opts: list[dict] = [dict() for _ in range(n_tok)]
    gg_seen = False
    func = {_okey(f) for f in FUNC | NIPATA | PARTICLES}
    # the gita/gita list last: its pieces are read against the padas the other sources propose
    for rank, c in sorted(enumerate(cands), key=lambda rc: GG in (rc[1].get("sources") or [])):
        is_gg = GG in (c.get("sources") or [])
        groups = _align(builder, iast_text, c["tokens"])
        if groups is None and is_gg:
            groups = _align_loose(builder, iast_text, c["tokens"])
        if groups is None:
            continue
        gg_seen |= is_gg
        for t in range(n_tok):
            pieces = [p for p, g in zip(c["tokens"], groups) if g == t]
            if not pieces:                         # a token the loose alignment left without gita/gita pieces
                continue
            if is_gg and len(pieces) > 1:          # members written apart → one compound pada
                merged = [pieces[0]]
                # a joined form another candidate (the engine's segmentation) keeps whole (karmānubandhīni)
                single = {k[0] for k, o_ in opts[t].items() if len(k) == 1 and not o_["gg"]}
                for p in pieces[1:]:
                    left = merged[-1].split("-")[-1]
                    # a pronoun's case form is a word, not a member (tava arjuna, not tavārjuna)
                    content = _okey(left) not in func and _okey(p) not in func and left not in LEFT_IF_UNKNOWN
                    if not _vowel_junction(merged[-1], p) or (content and (
                            _member_like(left, eng) or (_okey(merged[-1] + "-" + p) in single
                                                        and not _has_verb(left, eng)))):
                        merged[-1] = merged[-1] + "-" + p
                    else:
                        merged.append(p)
                pieces = merged
            key = tuple(_okey(p) for p in pieces)
            o = opts[t].setdefault(key, {"variants": [], "sources": set(), "rank": rank, "gg": False})
            if pieces not in o["variants"]:
                o["variants"].append(pieces)
            o["sources"].update(c.get("sources") or [])
            o["gg"] |= is_gg
            o["rank"] = min(o["rank"], rank)
    # a particle fused by vowel sandhi that no source splits off (naiva = na eva): split by code
    for t in range(n_tok):
        for k, o in list(opts[t].items()):
            for v in list(o["variants"]):
                for j, piece in enumerate(v):
                    if _okey(piece) in func:
                        continue
                    for parts in _particle_splits(piece, eng):
                        nv = v[:j] + parts + v[j + 1:]
                        key = tuple(_okey(p) for p in nv)
                        o2 = opts[t].setdefault(key, {"variants": [], "sources": set(), "rank": o["rank"], "gg": False})
                        if nv not in o2["variants"]:
                            o2["variants"].append(nv)
                        o2["sources"].add("particle split by vowel sandhi (code)")
    # gita/gita joins a particle the grammar splits (kaścit = kaḥ cit): its support goes to the split
    for t in range(n_tok):
        for k, o in list(opts[t].items()):
            if not o["gg"] or len(k) != 1 or not any(len(v) == 1 and "-" not in v[0] for v in o["variants"]):
                continue
            for k2, o2 in opts[t].items():
                if len(k2) > 1 and sum(1 for p in k2 if p not in {_okey(f) for f in FUNC}) <= 1 \
                        and any(p in {_okey(n) for n in NIPATA} for p in k2[1:]) \
                        and _skel("".join(k2)) == _skel(k[0]):
                    o2["gg"] = True
                    o2["sources"].add(GG + " (particle joined)")
    # the token itself is an option when every source splits it (avidvāṃso, daśanāntareṣu)
    toks_raw = [t for t in re.split(r"\s+", iast_text.replace("|", " ").replace(";", " ")) if t]
    for t in range(min(n_tok, len(toks_raw))):
        if not any(len(k) == 1 for k in opts[t]):
            tok = _pausal_token(toks_raw[t], toks_raw[t + 1] if t + 1 < len(toks_raw) else None)
            o = opts[t].setdefault((_okey(tok),), {"variants": [], "sources": set(), "rank": len(cands), "gg": False})
            if [tok] not in o["variants"]:
                o["variants"].insert(0, [tok])      # the saṃhitā's own spelling first
            o["sources"].add("BORI token unsplit (code)")
    # the other readings of a vowel junction between two padas (ca ainam ~ ca enam; sukṛtasya ahuḥ ~ āhuḥ)
    for t in range(n_tok):
        for k, o in list(opts[t].items()):
            for v in list(o["variants"]):
                for j in range(1, len(v)):
                    for alt in _junction_alternatives(v[j - 1], v[j]):
                        nv = v[:j - 1] + list(alt) + v[j + 1:]
                        key = tuple(_okey(p) for p in nv)
                        o2 = opts[t].setdefault(key, {"variants": [], "sources": set(), "rank": o["rank"], "gg": False})
                        if nv not in o2["variants"]:
                            o2["variants"].append(nv)
                        o2["sources"].add("vowel junction read otherwise (code)")
    out = []
    for t in range(n_tok):
        scored = []
        for k, o in opts[t].items():
            spell = _spelling(o["variants"])
            ana = [_analysable(p, eng) or any(_analysable(v[i], eng) for v in o["variants"] if len(v) == len(spell))
                   for i, p in enumerate(spell)]
            # a particle split off a word the engine does not know still counts (apradāya ebhyaḥ)
            ok = (all(ana) or (len(spell) > 1 and any(_okey(p) in func for p in spell)
                               and all(a or len(p) >= 3 for a, p in zip(ana, spell)))) \
                and all(_vowel_junction(a, b) for a, b in zip(spell, spell[1:]))
            nf = sum(1 for p in k if p in func)
            # gita/gita decides the segmentation; among spellings of one segmentation (purāṇī/purāṇi,
            # oṣadhīḥ/auṣadhīḥ, yathā/yathāḥ) the citation-form and closed-class tests below decide
            cls = _lskel_key(k)
            cls_gg = any(o2["gg"] for k2, o2 in opts[t].items() if _lskel_key(k2) == cls)
            # inside one token a vowel junction of two content words is a compound unless the gita/gita
            # list separates them (prasaviṣi adhvam, avidva aṃsaḥ, daśanā antareṣu)
            if len(spell) > 1 and nf == 0 and not cls_gg:
                ok = False
            # within one segmentation: a spelling that is a citation form of its own readings (naḥ, not
            # no), then one with a pronoun or particle reading (enam, not ainam)
            valid = all(any(_okey(a.get("pausal") or "") == _okey(p) for a in _all_readings(p, eng)) for p in spell)
            closed = sum(1 for p in spell if any((a.get("stem") or "") in CLOSED_STEMS or
                                                 (a.get("avyaya") and _nkey(a.get("stem")) in {_nkey(n) for n in NIPATA})
                                                 for a in _all_readings(p, eng)))
            # a pada read only by the engine's last-resort kośa-member segmentation (tavārjuna) is no evidence
            lastresort = any(all(a.get("source") == "vidyut-kosha-members" for a in _all_readings(p, eng)
                                 if _nm(a.get("krt")) not in ROOT_NOUN_KRT) and _all_readings(p, eng) for p in spell)
            score = (ok, not lastresort, cls_gg, nf, valid, closed, o["gg"], -len(spell), -o["rank"])
            scored.append({"key": k, "padas": spell, "variants": o["variants"], "sources": sorted(o["sources"]),
                           "gg": o["gg"], "analysable": ok, "particles": nf, "score": score})
        scored.sort(key=lambda x: x["score"], reverse=True)
        out.append({"options": scored, "gg_aligned": gg_seen})
    return out


def _pausal_token(tok: str, nxt: str | None) -> str:
    """A saṃhitā token in pausal shape: avagraha restored as a, final ṃ as m, -o before a voiced
    consonant as -aḥ (6.1.114), a voiced final stop as voiceless (8.4.56 vāvasāne)."""
    t = C.nfc(tok).strip("'’;,")
    if tok[:1] in "'’":
        t = "a" + t
    t = re.sub("ṃ$", "m", t)
    if t.endswith("o") and nxt and C.nfc(nxt)[:1] in "gjḍdbnmyrlvhṅñṇ":
        t = t[:-1] + "aḥ"
    return re.sub("d$", "t", re.sub("g$", "k", re.sub("b$", "p", t)))


def _okey(p: str) -> str:
    """Option key of a pada as a source writes it: compound members joined by vowel sandhi, voicing
    of stops and a member-final visarga ignored (mat-āśrayaḥ = madāśrayaḥ, dharma-aviruddhaḥ =
    dharmāviruddhaḥ, niḥ-māna-mohāḥ = nirmānamohāḥ, catuḥ-vidham = caturvidham)."""
    k = _mod(_joinv(p.split("-")) if "-" in p else p)
    for a, b in (("d", "t"), ("g", "k"), ("b", "p"), ("j", "c"), ("ḍ", "ṭ")):
        k = k.replace(a, b)
    return re.sub("[ḥrsśṣ](?=.)", "H", k)


def _lskel_key(k: tuple) -> tuple:
    """A segmentation's padas with vowel length, visarga and au/o, ai/e ignored."""
    out = []
    for p in k:
        x = _skel(p.replace("au", "o").replace("ai", "e")).replace("H", "")
        for a, b in (("ā", "a"), ("ī", "i"), ("ū", "u")):
            x = x.replace(a, b)
        out.append(re.sub("([aiu])\\1+", "\\1", x))   # a hiatus written out (janaārdana)
    return tuple(out)


def _align(builder, iast_text: str, padas: list[str]) -> list[int] | None:
    """BORI token index of each pada (stage_a.align_groups), with a hyphenated pada aligned through
    its members so that a vowel fusion inside it (dharma-aviruddhaḥ) does not defeat the match."""
    parts, owner = [], []
    for i, p in enumerate(padas):
        for m in [x for x in p.split("-") if x] or [p]:
            parts.append(m)
            owner.append(i)
    g = SA.align_groups(builder, iast_text, parts, max_group=8)
    if g is None:
        return None
    out: list[int | None] = [None] * len(padas)
    for k, i in enumerate(owner):
        if out[i] is None:
            out[i] = g[k]
        elif out[i] != g[k]:
            return None
    return out


def _align_loose(builder, iast_text: str, padas: list[str], max_group: int = 8) -> list[int | None] | None:
    """The gita/gita list aligned to the BORI tokens where `_align` fails on the whole verse: the list may
    carry the speaker line or the next verse's words, a variant reading, a misspelling or a reordered
    pāda (1.20, 5.3 'nirdvaṃdvo', 10.42 'tava arjuna', 11.20). A least-cost alignment: a token matched by
    a group of consecutive pieces (sandhi-blind skeletons equal) costs 0; an unmatched token or piece costs 1; pieces
    before the first and after the last token are free. Returns the token of each piece, None for a piece
    left unaligned (its token then has no gita/gita evidence), or None when no token matches at all."""
    sam = builder.samhita_tokens(iast_text)
    raw = [t for t in re.split(r"\s+", iast_text.replace("|", " ").replace(";", " ")) if t]
    if len(raw) != len(sam):
        return None
    tok_skel = [_skel(_pausal_token(re.sub("([aāiīuūeo])([yv])$", lambda m: m.group(1) + ("i" if m.group(2) == "y" else "u"),
                                           t), None)) for t in raw]          # karmaṇy → karmaṇi
    parts, owner = [], []
    for i, p in enumerate(padas):
        for m in [x for x in p.split("-") if x] or [p]:
            parts.append(m)
            owner.append(i)
    keys = [C.latin_key(p) for p in parts]
    m, n = len(sam), len(keys)

    def matches(i: int, j: int, g: int) -> bool:
        # the builder's test, and the sandhi-blind skeletons equal or one edit apart (a misspelling:
        # anśena ~ aṃśena); 'tava idam' is not tavograṃ
        if not builder.group_matches(keys[j:j + g], *sam[i]) and g > 1:
            return False
        # the skeletons equal: a misspelled piece (anśena, sanyāsī) leaves its token without gita/gita
        # evidence rather than lending the misspelling to the split
        return _skel(_joinv(parts[j:j + g])) == tok_skel[i]
    INF = 10 ** 9
    cost = [[INF] * (n + 1) for _ in range(m + 1)]
    back: dict[tuple[int, int], tuple[int, int, bool]] = {}
    for j in range(n + 1):
        cost[0][j] = 0                                   # leading pieces are free
    for i in range(m + 1):
        for j in range(n + 1):
            c = cost[i][j]
            if c >= INF:
                continue
            steps = []
            if i < m:
                steps.append((i + 1, j, 1, False))       # a token without a piece
                for g in range(1, max_group + 1):
                    if j + g <= n and matches(i, j, g):
                        steps.append((i + 1, j + g, 0, True))
            if j < n:
                steps.append((i, j + 1, 0 if i == m else 1, False))
            for i2, j2, dc, match in steps:
                if c + dc < cost[i2][j2]:
                    cost[i2][j2] = c + dc
                    back[(i2, j2)] = (i, j, match)
    end = min(range(n + 1), key=lambda j: cost[m][j])
    piece_tok: list[int | None] = [None] * n
    cur, matched = (m, end), 0
    while cur in back:
        i, j, match = back[cur]
        if match:
            matched += 1
            for k in range(j, cur[1]):
                piece_tok[k] = i
        cur = (i, j)
    if not matched:
        return None
    out: list[int | None] = [None] * len(padas)
    for k, i in enumerate(owner):
        if piece_tok[k] is None:
            out[i] = None
            continue
        if out[i] is None and all(piece_tok[x] is not None for x in range(len(parts)) if owner[x] == i):
            out[i] = piece_tok[k]
    for i in range(len(padas)):                          # a pada whose members fall in different tokens
        toks = {piece_tok[x] for x in range(len(parts)) if owner[x] == i}
        if len(toks) != 1:
            out[i] = None
    return out


def _spelling(variants: list[list[str]]) -> list[str]:
    """The spelling of an option: an engine/commentator candidate's (unhyphenated, saṃhitā-faithful)
    when one has the same number of padas, else the gita/gita one."""
    plain = [v for v in variants if not any("-" in p for p in v)]
    return list((plain or variants)[0])


def _basis(o: dict) -> str:
    if o["gg"]:
        return "gita/gita word list"
    if o["particles"]:
        return "particle split by vowel fusion"
    return "engine segmentation only"


# ---------------------------------------------------------------- readings
def _root(d: dict | None) -> dict | None:
    if not d or not d.get("root"):
        return None
    return {"dhatu": GS.iast(d.get("aupadeshika")), "root": d.get("root"), "gana": d.get("gana"),
            "gana_name": d.get("gana_name"), "dp": d.get("code"), "dp_locus": d.get("dp_locus"),
            "artha": GS.iast(d.get("artha")), "pada": d.get("pada"),
            "upasargas": [u for u in d.get("upasargas") or [] if isinstance(u, str)],
            "sanadi": [str(s) for s in d.get("sanadi") or []]}


def _reading(a: dict, source: str | None = None) -> dict:
    """The record's analysis view of an engine Analysis (or of a rule reading built the same way)."""
    krt = a.get("krt")
    tad = a.get("taddhita")
    r = {"id": a["id"], "ids": [a["id"]], "kind": a.get("kind"), "stem": a.get("stem"), "root": _root(a.get("dhatu")),
         "root_options": [], "vibhakti": a.get("vibhakti"), "vacana": a.get("vacana"),
         "linga": a.get("linga"), "lakara": a.get("lakara"), "purusha": a.get("purusha"), "voice": a.get("pada"),
         "prayoga": a.get("prayoga") if a.get("kind") == "tinanta" or krt else None,
         "krt": None, "taddhita": None, "members": [m.get("stem") for m in a.get("members") or [] if isinstance(m, dict)] or None,
         "avyaya": bool(a.get("avyaya")), "pausal": a.get("pausal"), "source": source or a.get("source"),
         "derivable": a.get("derivable"), "enclitic": a.get("enclitic"), "_a": a,
         "nyap": bool(((a.get("engine") or {}).get("pratipadika") or {}).get("is_nyap"))}
    if krt:
        r["krt"] = {"name": _nm(krt), "substitute": ((krt.get("substitute") or {}).get("name") if isinstance(krt, dict) else None)}
    if tad:
        r["taddhita"] = {"name": _nm(tad), "base": tad.get("base") if isinstance(tad, dict) else None}
    if r["stem"] in PERSONAL:
        r["linga"] = None
    if r["root"]:
        r["root_options"] = [r["root"]]
    if r["stem"]:
        # a dental n is never written before a palatal inside a word (8.4.40 stoḥ ścunā ścuḥ): sanjñā is saṃjñā, the
        # BORI spelling; the particle cit written before a sound (kaścid, kaścin) is the stem cit
        r["stem"] = re.sub("n(?=[cjñ])", "ṃ", C.nfc(r["stem"]))
        if r["avyaya"] and r["stem"] in ("cid", "cin"):
            r["stem"] = "cit"
    return r


def _fkey(r: dict) -> tuple:
    """What the form says: stem, case/number/gender or verb categories, voice, avyaya."""
    stem = _okey(r["stem"] or "").replace("aṛ", "ar").replace("āṛ", "ār").replace("aa", "ā")
    return (r["kind"] == "tinanta", stem, r["vibhakti"], r["vacana"], r["linga"],
            r["lakara"], r["purusha"], r["voice"], r["prayoga"] if r["kind"] == "tinanta" else None, r["avyaya"])


def _dkey(r: dict) -> tuple:
    """How it is derived: root (without gaṇa), prefixes, sanādi, kṛt, taddhita, compound members."""
    rt = r["root"] or {}
    return (rt.get("root"), tuple(rt.get("upasargas") or []), tuple(rt.get("sanadi") or []),
            (r["krt"] or {}).get("name"), (r["taddhita"] or {}).get("name"), (r["taddhita"] or {}).get("base"),
            tuple(r["members"] or []), r["prayoga"] if r["kind"] != "tinanta" else None)


def describe(r: dict) -> str:
    bits = []
    if r["kind"] == "tinanta":
        rt = r["root"] or {}
        pre = "-".join(rt.get("upasargas") or [])
        bits.append(f"{pre + '-' if pre else ''}√{rt.get('root')}" + (f" ({', '.join(rt.get('sanadi'))})" if rt.get("sanadi") else ""))
        bits += [x for x in (r["lakara"], r["purusha"], r["vacana"], r["voice"], r["prayoga"]) if x]
    else:
        bits.append(r["stem"] or r["pausal"] or "?")
        if r["root"]:
            rt = r["root"]
            pre = "-".join(rt.get("upasargas") or [])
            bits.append(f"from {pre + '-' if pre else ''}√{rt['root']}" + (f" ({', '.join(rt['sanadi'])})" if rt.get("sanadi") else "")
                        + (f" + {r['krt']['name']}" if r["krt"] else ""))
        elif r["krt"]:
            bits.append(f"+ {r['krt']['name']}")
        if r["taddhita"]:
            bits.append(f"{r['taddhita'].get('base') or ''} + {r['taddhita']['name']} (taddhita)")
        if r["members"]:
            bits.append("compound of " + " + ".join(r["members"]))
        g = r.get("genders") or r.get("linga_options") or ([r["linga"]] if r.get("linga") else [])
        bits += ["avyaya"] if r["avyaya"] else [x for x in (r["vibhakti"], r["vacana"], "/".join(g)) if x]
    if r["source"] and r["source"].startswith("rule"):
        bits.append(f"[{r['source']}]")
    return " ".join(bits)


def _arsha_candidates(pada: str, eng: Engine) -> list[dict]:
    """Rule readings for an ātmanepadin root used with parasmaipada endings (ārṣa): a finite verb
    (yatati ~ yatate) and the śatṛ participle (yatatām ~ yatamānānām). Each is built from the
    engine's own ātmanepada reading of the standard form, which must be kartari and of a root the
    Dhātupāṭha lists as ātmanepada."""
    out = []
    p = C.nfc(pada)

    def atm(form: str, lak: str, pur: str, vac: str) -> list[dict]:
        return [a for a in eng.analyze(form)
                if a.get("kind") == "tinanta" and a.get("lakara") == lak and a.get("purusha") == pur
                and a.get("vacana") == vac and a.get("prayoga") == "kartari" and a.get("pada") == "ātmanepada"
                and (a.get("dhatu") or {}).get("pada") == "ātmanepada"]

    if not any(a.get("kind") == "tinanta" and C.nfc(a.get("pausal") or "") == p for a in eng.analyze(p)):
        for pe, ae, lak, pur, vac in ARSHA_TIN:
            if p.endswith(pe) and len(p) > len(pe) + 1:
                std = p[:-len(pe)] + ae
                for a in atm(std, lak, pur, vac):
                    b = dict(a, form=p, pausal=p, pada="parasmaipada", derivable=False, source="rule: ārṣa parasmaipada",
                             ending={"type": "tiṅ", "name": N.tin_name("P", N.purusha(pur), N.vacana(vac)), "sutra": "3.4.78"})
                    b["id"] = "rule-" + _hash(["arsha-tin", p, a["id"]])
                    b["rule"] = {"name": "ārṣa parasmaipada", "standard_form": std, "standard_id": a["id"],
                                 "gloss_forms": [std],
                                 "warrant": (f"√{a['dhatu']['root']} is ātmanepadin in the Dhātupāṭha "
                                             f"({a['dhatu'].get('code')}, 1.3.12 anudāttaṅita ātmanepadam); the epic uses the "
                                             f"parasmaipada ending (ārṣa). The standard form {std} is the engine's reading.")}
                    out.append(b)
    for end, vib, vac, lins, sanac in SATR_ENDINGS:
        if p.endswith(end) and len(p) > len(end) + 1:
            base = p[:-len(end)]                         # yat(atām) → present stem 'yata'
            if not base:
                continue
            stem = base + "at"
            for a in atm(base + "ate", "laṭ", "prathama", "ekavacana"):
                for lin in lins:
                    std = base + sanac
                    b = {"id": "rule-" + _hash(["arsha-satr", p, a["id"], lin]), "form": p, "pausal": p,
                         "variant": {"surface": p, "underlying": p, "rule": None}, "kind": "krdanta", "stem": stem,
                         "dhatu": a["dhatu"], "lakara": "laṭ", "prayoga": "kartari", "purusha": None, "vacana": vac,
                         "linga": lin, "vibhakti": vib, "pada": None, "krt": {"name": "śatṛ"}, "taddhita": None,
                         "ending": None, "avyaya": False, "derivable": False, "source": "rule: ārṣa śatṛ",
                         "rule": {"name": "ārṣa śatṛ", "standard_form": std, "standard_id": a["id"], "gloss_forms": [std],
                                  "warrant": (f"śatṛ (3.2.124, 3.4.69) of the ātmanepadin √{a['dhatu']['root']} "
                                              f"({a['dhatu'].get('code')}), which takes śānac (1.4.100 taṅānāv ātmanepadam): "
                                              f"the standard form is {std}; the epic uses śatṛ (ārṣa).")}}
                    out.append(b)
    return out


def _tasil(pada: str) -> list[dict]:
    p = C.nfc(pada)
    if p not in TASIL:
        return []
    base, vac = TASIL[p]
    return [{"id": "rule-" + _hash(["tasil", p]), "form": p, "pausal": p, "kind": "taddhitanta", "stem": p,
             "dhatu": None, "lakara": None, "prayoga": None, "purusha": None, "vacana": None, "linga": None,
             "vibhakti": None, "pada": None, "krt": None, "taddhita": {"name": "tasil", "base": base}, "ending": None,
             "avyaya": True, "derivable": False, "source": "rule: pañcamyās tasil",
             "rule": {"name": "asmad/yuṣmad + tasil", "steps": ["5.3.7", "7.2.98", "8.4.55", "1.1.38"],
                      "gloss_forms": [],
                      "warrant": (f"{base} + tasil in the sense of the ablative (5.3.7 pañcamyās tasil); {base} of "
                                  f"{'one' if vac == 'ekavacana' else 'many'} becomes {'ma' if base == 'asmad' else 'tva'}- "
                                  f"before an affix (7.2.98); an avyaya (1.1.38). The engine derives only 'asmattaḥ'.")}}]


# the n-final numerals (ṣaṭ by 1.1.24 ṣṇāntā ṣaṭ): nominative and accusative plural with the ending dropped
# (7.1.22 ṣaḍbhyo luk) and the stem's n dropped (8.2.7 nalopaḥ prātipadikāntasya): pañca, sapta, nava, daśa
NUMERAL_N = {"pañcan", "saptan", "aṣṭan", "navan", "daśan", "ekādaśan", "dvādaśan", "trayodaśan", "caturdaśan",
             "pañcadaśan", "ṣoḍaśan", "saptadaśan", "aṣṭādaśan", "navadaśan"}


def _numeral_n(pada: str) -> list[dict]:
    p = C.nfc(pada)
    st = p + "n"
    if st not in NUMERAL_N:
        return []
    out = []
    for vib in ("prathamā", "dvitīyā"):
        out.append({"id": "rule-" + _hash(["numeral", p, vib]), "form": p, "pausal": p, "kind": "subanta", "stem": st,
                    "dhatu": None, "lakara": None, "prayoga": None, "purusha": None, "vacana": "bahuvacana",
                    "linga": None, "vibhakti": vib, "pada": None, "krt": None, "taddhita": None, "ending": None,
                    "avyaya": False, "derivable": False, "source": "rule: ṣaḍbhyo luk",
                    "rule": {"name": "n-final numeral, nom./acc. plural", "steps": ["1.1.24", "7.1.22", "8.2.7"],
                             "gloss_forms": [],
                             "warrant": (f"{st} is ṣaṭ (1.1.24 ṣṇāntā ṣaṭ): jas/śas are dropped after it (7.1.22 ṣaḍbhyo "
                                         f"luk) and the stem's final n (8.2.7): {p}, the same in every gender. The engine "
                                         "has no reading of the numeral.")}})
    return out


def _mang(pada: str, prev: str | None, eng: Engine) -> list[dict]:
    """After prohibitive mā (within the three preceding padas), an aorist or imperfect without its
    augment (6.4.74 na māṅyoge): mā karmaphalahetur bhūḥ."""
    if "mā" not in C.nfc(prev or "").split() or not pada or pada[0] in _VOWELS:
        return []
    # a particle or pronoun is not an augmentless verb (cana is not √can, mā not √mā), nor is a word
    # that has a finite-verb reading of its own
    if _okey(pada) in _CLOSED_KEYS or any(a.get("kind") == "tinanta" or (a.get("stem") or "") in CLOSED_STEMS
                                          for a in eng.analyze(pada)):
        return []
    out = []
    for a in eng.analyze("a" + pada):
        if a.get("kind") == "tinanta" and a.get("lakara") in ("luṅ", "laṅ"):
            b = dict(a, form=pada, pausal=pada, derivable=False, source="rule: na māṅyoge")
            b["id"] = "rule-" + _hash(["mang", pada, a["id"]])
            b["rule"] = {"name": "augment dropped after mā", "standard_form": "a" + pada, "standard_id": a["id"],
                         "gloss_forms": [], "steps": ["6.4.74"],
                         "warrant": (f"6.4.74 na māṅyoge: after prohibitive mā the augment of {a.get('lakara')} is not "
                                     f"added; the engine's reading of a{pada} with the augment.")}
            out.append(b)
    return out


# 2.4.34 dvitīyāṭaussv enaḥ: in anvādeśa, idam and etad take ena- in the accusative, in ṭā and os
ENA = {"enam": ("dvitīyā", "ekavacana", "puṃliṅga"), "enām": ("dvitīyā", "ekavacana", "strīliṅga"),
       "enat": ("dvitīyā", "ekavacana", "napuṃsakaliṅga"), "enau": ("dvitīyā", "dvivacana", None),
       "enān": ("dvitīyā", "bahuvacana", "puṃliṅga"), "enāḥ": ("dvitīyā", "bahuvacana", "strīliṅga"),
       "enāni": ("dvitīyā", "bahuvacana", "napuṃsakaliṅga"), "enena": ("tṛtīyā", "ekavacana", None),
       "enayā": ("tṛtīyā", "ekavacana", "strīliṅga"), "enayoḥ": ("ṣaṣṭhī", "dvivacana", None)}


def _ena(pada: str, have: list[dict]) -> list[dict]:
    p = C.nfc(pada)
    if p not in ENA or any((a.get("stem") or "") in ("idam", "etad") for a in have):
        return []
    vib, vac, lin = ENA[p]
    out = []
    for stem in ("idam", "etad"):
        out.append({"id": "rule-" + _hash(["ena", p, stem]), "form": p, "pausal": p, "kind": "subanta", "stem": stem,
                    "dhatu": None, "lakara": None, "prayoga": None, "purusha": None, "vacana": vac, "linga": lin,
                    "vibhakti": vib, "pada": None, "krt": None, "taddhita": None, "ending": None, "avyaya": False,
                    "derivable": False, "source": "rule: enādeśa",
                    "rule": {"name": "ena- for idam/etad (anvādeśa)", "gloss_forms": [], "steps": ["2.4.34"],
                             "warrant": (f"2.4.34 dvitīyāṭaussv enaḥ: {stem} referring back to what was named "
                                         f"(anvādeśa) takes ena- in this case; {p} is {vib} {vac}. The engine has no "
                                         f"reading of it.")}})
    return out


def _gana_avyaya(pada: str, have: list[dict]) -> list[dict]:
    """An avyaya reading for a pada the Gaṇapāṭha lists in cādi or svarādi, when the engine has none."""
    p = re.sub("[sr]$", "ḥ", C.nfc(pada))
    loc = _avyaya_gana().get(p)
    # only where the engine reads the word neither as an indeclinable, a pronoun nor a verb
    # (vinā, ṛte, saha); asmi, tat, yat, anyat stay the verb and pronoun forms they are
    if not loc or any(a.get("avyaya") or a.get("kind") == "tinanta" or (a.get("stem") or "") in CLOSED_STEMS
                      for a in have):
        return []
    return [{"id": "rule-" + _hash(["gana-avyaya", p]), "form": pada, "pausal": pada, "kind": "avyaya", "stem": p,
             "dhatu": None, "lakara": None, "prayoga": None, "purusha": None, "vacana": None, "linga": None,
             "vibhakti": None, "pada": None, "krt": None, "taddhita": None, "ending": None, "avyaya": True,
             "derivable": False, "source": "rule: Gaṇapāṭha avyaya",
             "rule": {"name": "avyaya of the Gaṇapāṭha", "gloss_forms": [], "steps": ["1.1.37", "1.4.57", "2.4.82"],
                      "warrant": f"listed in cādi/svarādi ({loc}); 1.1.37 svarādinipātam avyayam, 2.4.82 the case "
                                 f"ending is dropped. The engine has no avyaya reading of it."}}]


def _karmakartr(a: dict) -> dict:
    b = dict(a, prayoga="karmakartari", source="rule: karmakartṛ", derivable=False)
    b["id"] = "rule-" + _hash(["karmakartr", a["id"]])
    b["rule"] = {"name": "karmakartṛ", "same_form_as": a["id"], "gloss_forms": [],
                 "warrant": ("3.1.87 karmavat karmaṇā tulyakriyaḥ: the object acting of itself takes the object's "
                             "affixes (yak, ātmanepada), Kāśikā 'bhidyate kāṣṭhaṃ svayam eva'. Condition not checked by "
                             "code: the action must reside in the object (karmasthakriyā).")}
    return b


# kṛt affixes that form words productively (participles, kṛtyas, absolutives, infinitives, the regular action
# and agent nouns): a stem so formed is a word whether or not a lexicon lists it. Affixes limited to names or to
# a list (gha 3.3.118 saṃjñāyām, ac 3.1.134 pacādi, ḍa, ka, the root nouns) form words a lexicon must attest.
PRODUCTIVE_KRT = PARTICIPLE_KRT | {"ktvā", "lyap", "tumun", "ghañ", "lyuṭ", "ktin", "tṛc", "tṛn", "ṇvul", "ṇini", "ap",
                                   "yuc", "a", "aṅ"}
# matup/tarap/tamap read as the last member of a compound (buddhi + mat, bala + vata, para + tara): affixes
# (5.2.94 tad asyāsty asminn iti matup, with m → v by 8.2.9; 5.3.57 dvivacanavibhajyopapade tarabīyasunau;
# 5.3.55 atiśāyane tamabiṣṭhanau), not words
AFFIX_MEMBERS = {"mat": ("matup", "5.2.94"), "mant": ("matup", "5.2.94"), "vat": ("matup", "5.2.94 + 8.2.9"),
                 "vant": ("matup", "5.2.94 + 8.2.9"), "vata": ("matup", "5.2.94 + 8.2.9"), "mata": ("matup", "5.2.94"),
                 "tara": ("tarap", "5.3.57"), "tama": ("tamap", "5.3.55")}
_VRDDHI = {"i": "ai", "ī": "ai", "u": "au", "ū": "au", "ṛ": "ār", "ṝ": "ār", "a": "ā"}
_VRDDHI_PRE = {"i": "āy", "ī": "āy", "u": "āv", "ū": "āv", "ṛ": "ār", "ṝ": "ār", "ai": "āy", "au": "āv"}
_GUNA_PRE = {"i": "ay", "ī": "ay", "u": "av", "ū": "av", "ṛ": "ar", "ṝ": "ar"}


def _plain_root(rt: dict | None) -> str:
    r = (rt or {}).get("root") or ""
    return re.sub(r"[~̐ँ]", "", C.nfc(r))


def _vrddhi_shown(x: dict) -> bool:
    """The stem shows vṛddhi of its root's vowel (bhāva of √bhū, kāma of √kam, pārtha): only a ñit or ṇit affix
    (or a ṇic/ṇiṅ root) makes it (7.2.115 aco ñṇiti, 7.2.116 ata upadhāyāḥ)."""
    r = _plain_root(x["root"])
    st = C.nfc(x["stem"] or "")
    for u in (x["root"] or {}).get("upasargas") or []:
        u = {"āṅ": "ā", "nis": "nir", "dus": "dur"}.get(u, u)
        if st.startswith(u):
            st = st[len(u):]
    if not r or not st or r[-1:] == "ā":
        return False
    m = re.fullmatch(r"([^aāiīuūṛṝḷeo]*)([aāiīuūṛṝḷeo]+)([^aāiīuūṛṝḷeo]*)", r)
    if not m:
        return False
    onset, vow, coda = m.groups()
    if coda:                                    # penultimate a: kam → kām (7.2.116)
        return vow == "a" and st.startswith(onset + "ā" + coda) and not st.startswith(r)
    v = _VRDDHI_PRE.get(vow)                    # final vowel before a vowel affix: bhū → bhāv (7.2.115)
    g = _GUNA_PRE.get(vow)
    return bool(v) and st.startswith(onset + v) and not (g and st.startswith(onset + g))


def _nit(x: dict) -> bool:
    """A ñit or ṇit affix makes the word, or the root carries ṇic/ṇiṅ."""
    k = (x["krt"] or {}).get("name") or ""
    return "ñ" in k or "ṇ" in k or any(s in ("ṇic", "ṇiṅ") for s in (x["root"] or {}).get("sanadi") or [])


def _affix_member(x: dict) -> None:
    """matup/tarap/tamap read as a compound member become the taddhita they are (in place)."""
    ms = [m.replace("-", "") for m in x["members"] or []]
    if len(ms) < 2 or ms[-1] not in AFFIX_MEMBERS:
        return
    aff, code = AFFIX_MEMBERS[ms[-1]]
    base = "".join(ms[:-1])
    x["members"] = None
    if x["kind"] == "samasa":
        x["kind"] = "taddhitanta"
    x["taddhita"] = {"name": aff, "base": base, "sutra": code}
    x["affix_not_member"] = {"rule": "taddhita.affix-not-member",
                             "premises": [f"-{ms[-1]} is the affix {aff} ({code}), not a word: {base} + {aff}"]}


PREFIX_MEMBERS = {"a", "an", "su", "dus", "dur", "duḥ", "nis", "nir", "niḥ", "sa", "sam", "saṃ", "vi", "pra", "prati", "ā",
                  "ati", "adhi", "anu", "apa", "abhi", "ava", "ud", "upa", "ni", "parā", "pari", "sv"}


def _member_known(m: str, mdict: dict | None, final: bool = False) -> bool:
    """A compound member is a word: a lexicon headword (a noun or adjective), a pronoun's compound form, a prefix
    (a-, an-, su-, an upasarga), a prefix + a word (vi-mūḍha), or a regular kṛt formation the engine analyses
    (āsakta = ā-√sañj + kta)."""
    if m in PREFIX_MEMBERS:
        return True
    for pre in sorted(PREFIX_MEMBERS, key=len, reverse=True):
        if m.startswith(pre) and len(m) > len(pre) + 2 and (lexicon_entry(m[len(pre):]) or {}).get("g"):
            return True
    if not final and m.endswith(("a", "i")) and (lexicon_entry(m + "n") or {}).get("g"):
        return True                      # an n-stem's compound form before another member (karma-, ātma-, śaśi-)
    if (lexicon_entry(m) or {}).get("g") or m in CLOSED_STEMS or _nkey(m) in {"mat", "mad", "tvat", "tvad", "asmat", "yuṣmat"}:
        return True
    for sa in (mdict or {}).get("stem_analyses") or []:
        if sa.get("dhatu") and _nm(sa.get("krt")) in PRODUCTIVE_KRT:
            return True
    return False


def _member_dicts(x: dict) -> list[dict]:
    return [m for m in (x["_a"].get("members") or []) if isinstance(m, dict)]


def _readings(pada: str, variants: list[str], member_hint: list[str] | None, eng: Engine,
              prev: str | None = None, nxt: str | None = None,
              pada_initial: bool = False, elims: list | None = None, pausa: bool = False,
              hiatus: bool = False) -> tuple[list[dict], dict]:
    """The pada's readings after the per-word rules (method 2–3); dispositions of every id. Every reading a
    rule removes is also logged in `elims` as {rule, premises, rejected} (the word's `eliminated`)."""
    elims = elims if elims is not None else []
    raw: dict[str, dict] = {}
    from_members: set[str] = set()          # readings of a spelling with the members marked (mat-āśrayaḥ)
    if hiatus and "-" not in pada and pada[-1:] in ("a", "ā"):     # varta eva = varte eva (6.1.78, 8.3.19)
        variants = list(variants) + [pada[:-1] + ("e" if pada[-1] == "a" else "ai")]
    for v in [pada] + [x for x in variants if x != pada]:
        for a in eng.analyze(v):
            raw.setdefault(a["id"], a)
            if "-" in v:
                from_members.add(a["id"])
    disp: dict[str, str] = {}
    rs = [_reading(a) for a in raw.values()]
    rules = [_reading(b) for b in _tasil(pada) + _numeral_n(pada) + _arsha_candidates(pada, eng) + _mang(pada, prev, eng)
             + _gana_avyaya(pada, [raw[i] for i in raw]) + _ena(pada, [raw[i] for i in raw])]
    for x in rules:
        x["rule"] = x["_a"]["rule"]
    rs += [_reading(dict(_karmakartr(r["_a"]))) for r in rs if r["kind"] == "tinanta" and r["prayoga"] == "karmaṇi"]
    for x in rs:
        if x["_a"].get("rule"):
            x["rule"] = x["_a"]["rule"]
    rs += rules
    for x in rs:
        _affix_member(x)

    drop_log: list[tuple] = []

    def drop(xs, why, rule, log=True):
        drop_log.append((rule, list(xs)))
        for x in xs:
            disp[x["id"]] = f"dropped: {why}"
            if log:
                elims.append({"rule": rule, "premises": [why], "rejected": describe(x)})

    # a reading of another pausal form than the chosen pada (the split decided it: na, not naḥ)
    if "-" not in pada:
        nasal_next = bool(nxt) and nxt[:1] in "mnñṇṅ"

        # 8.4.45 yaro 'nunāsike 'nunāsiko vā: a final t may be written n before a nasal; a pada the split
        # writes with -n is read as -t only when no reading has the -n form itself (yuñjan madāśrayaḥ is
        # the masculine yuñjan, not the neuter yuñjat)
        exact_n = C.nfc(pada).endswith("n") and any(C.nfc(x["pausal"] or "") == C.nfc(pada) and
                                                   (x["krt"] or {}).get("name") not in ROOT_NOUN_KRT for x in rs)
        nasal_next = nasal_next and not exact_n

        def pk(t: str) -> str:            # final t~d always; n~t only before a nasal (8.4.45)
            k = _mod(t)
            return k if nasal_next or not C.nfc(t).endswith("n") else k[:-1] + "n"
        spellings = {pk(pada)} | {pk(v) for v in variants if "-" not in v}
        # a visarga lost before a voiced sound may be restored (vimūḍhā → vimūḍhāḥ), not on an avyaya,
        # absolutive or instrumental (yathā, jñātvā, mayā: study REPORT §3b)
        plain = [x for x in rs if pk(x["pausal"]) == pk(pada)]
        no_visarga = any(x["avyaya"] or x["vibhakti"] == "tṛtīyā" or (x["krt"] or {}).get("name") in ("ktvā",)
                         for x in plain if (x["krt"] or {}).get("name") not in ROOT_NOUN_KRT)
        # where the text allows it: -āḥ loses its visarga before any voiced sound, -aḥ before a vowel
        # other than a (8.3.17, 8.3.19 lopaḥ śākalyasya, 8.3.22), and -aḥ is -o before a voiced
        # consonant (6.1.114 haśi ca); at the verse end (avasāna) the visarga stays (8.3.15)
        vowels, voiced_cons = "aāiīuūṛeo", "gjḍdbnmyrlvhṅñṇ"
        voiced = vowels + voiced_cons
        nx = C.nfc(nxt or "")[:1]
        if not no_visarga and nx:
            if pada.endswith("ā") and nx in voiced:
                spellings.add(pk(pada) + "ḥ")
            elif pada.endswith("a") and nx in "āiīuūṛeo":
                spellings.add(pk(pada) + "ḥ")
            elif pada.endswith("o") and nx in voiced_cons:
                spellings.add(pk(pada[:-1] + "aḥ"))
        if no_visarga:
            spellings = {k for k in spellings if not k.endswith("ḥ") or pk(pada).endswith("ḥ")}
        # in hiatus a final -a may be -e and a final -ā may be -ai before the vowel (6.1.78 eco 'yavāyāvaḥ, then 8.3.19
        # lopaḥ śākalyasya drops the y): varta eva is varte eva
        if hiatus and pada[-1:] == "a":
            spellings.add(pk(pada[:-1] + "e"))
        elif hiatus and pada[-1:] == "ā":
            spellings.add(pk(pada[:-1] + "ai"))

        def same(x):
            pz = pk(x["pausal"])
            return (pz in spellings or x["id"] in from_members
                    or (x["stem"] in ("tad", "etad") and pz == pk(pada) + "ḥ"))   # sa, eṣa before a consonant (6.1.132)
        other = [x for x in rs if x["pausal"] and not same(x) and not x["source"].startswith("rule")]
        if len(other) < len(rs):
            # not readings of this pada: recorded in the dispositions only
            drop(other, "a reading of another word form than the split's pada", "spelling.other-form", log=False)
            rs = [x for x in rs if x not in other]
        # a reading of another spelling of the same segmentation (a vowel length the split did not choose:
        # paśya adityān for paśyādityān) stays only as a spelling of a stem the chosen pada has, or when the
        # chosen pada has no reading of its own (purāṇī/purāṇi)
        core = {pk(pada)} | {k for k in spellings if k.endswith("ḥ") and not pk(pada).endswith("ḥ")}
        own = [x for x in rs if pk(x["pausal"] or "") in core or x["id"] in from_members or x["source"].startswith("rule")]
        own_stems = {_okey(x["stem"] or "") for x in own}
        alt = [x for x in rs if x not in own and x["pausal"] and _okey(x["stem"] or "") not in own_stems
               and not (x["stem"] in ("tad", "etad"))]
        if own and alt:
            drop(alt, "a reading of a spelling the split did not choose (another vowel length or junction)",
                 "spelling.other-junction", log=False)
            rs = [x for x in rs if x not in alt]
    # the sandhi the text shows decides between a vowel-final form and a visarga form of the same pada:
    # - at a pause (the end of a half-verse) the visarga stays (8.3.15 kharavasānayor visarjanīyaḥ): a pada written
    #   without it is not a visarga form (madhusūdana | iṣubhiḥ is the vocative, not madhusūdanaḥ);
    # - a pada in -a/-ā written apart before a vowel (hiatus) has lost a visarga (8.3.17, 8.3.19 lopaḥ śākalyasya):
    #   a vowel-final form would have joined the next vowel (6.1.87 ādguṇaḥ, 6.1.88, 6.1.101 akaḥ savarṇe dīrghaḥ)
    surf = _joinv(C.nfc(pada).split("-")) if "-" in pada else C.nfc(pada)
    if pausa and not surf.endswith("ḥ"):
        pv = [x for x in rs if C.nfc(x["pausal"] or "").endswith("ḥ") and not x["source"].startswith("rule")]
        if pv and len(pv) < len(rs):
            drop(pv, f"{pada} ends a half-verse (a pause), where a visarga stays (8.3.15): it is not a visarga form",
                 "sandhi.pausa")
            rs = [x for x in rs if x not in pv]
    if hiatus and surf[-1:] in ("a", "ā"):
        vf = [x for x in rs if C.nfc(x["pausal"] or "") == surf and not x["source"].startswith("rule")]
        if vf and len(vf) < len(rs) and any(C.nfc(x["pausal"] or "") == surf + "ḥ" for x in rs):
            drop(vf, f"{pada} stands apart before a vowel: a vowel-final form would have joined it (6.1.87, 6.1.101); "
                     "the hiatus is that of a lost visarga (8.3.17, 8.3.19)", "sandhi.hiatus")
            rs = [x for x in rs if x not in vf]
    # a visarga after a vowel other than a/ā is never lost: before a voiced sound it is r (8.2.66 sasajuṣo ruḥ,
    # 8.3.17 applies only after a/ā/bho/bhago/agho), at the verse end it stays (8.3.15). A pada written in -o/-u/-i/-e
    # without it is not the -oḥ/-uḥ/-iḥ/-eḥ form (mahābāho yayā is the vocative, not the genitive mahābāhoḥ)
    vend = surf[-1:] in ("i", "ī", "u", "ū", "e", "o")
    vis = [x for x in rs if vend and C.nfc(x["pausal"] or "") == surf + "ḥ" and not x["source"].startswith("rule")]
    if vis and len(vis) < len(rs):
        drop(vis, f"{pada} is written without the visarga, which after {C.nfc(pada)[-1]} would be r before a voiced "
                  "sound (8.2.66 sasajuṣo ruḥ) or stay at a pause (8.3.15)", "sandhi.visarga-not-lost")
        rs = [x for x in rs if x not in vis]
    # the gender an affix fixes
    badg = [x for x in rs if x["krt"] and x["krt"]["name"] in KRT_GENDER and x["linga"]
            and x["linga"] != KRT_GENDER[x["krt"]["name"]][0] and not x["members"]]
    for x in badg:
        drop([x], f"{x['krt']['name']} makes a {KRT_GENDER[x['krt']['name']][0]} noun ({KRT_GENDER[x['krt']['name']][1]})",
             "sutra.affix-gender")
    rs = [x for x in rs if x not in badg]
    # a ṭāp/ṅīp stem (4.1.4 ajādyataṣ ṭāp, 4.1.5 ṛnnebhyo ṅīp …) makes a feminine word: ādityā, śaṅkhā, devā
    # read as masculine, hastinī, sakhī, dehī as neuter are not forms of anything
    ny = [x for x in rs if x["nyap"] and x["linga"] and x["linga"] != "strīliṅga"]
    if ny and len(ny) < len(rs):
        drop(ny, "a ṭāp/ṅīp (feminine) stem read in another gender (4.1.3 striyām)", "sutra.4.1.3-nyap-feminine")
        rs = [x for x in rs if x not in ny]
    # the stem a derived reading names must produce the form in its case: mugdha (√muh + kta) does not
    # give mūḍhāḥ, pralā (pra-√lī + gha) does not give pralayaḥ; the engine's derivation went another way
    bad_stem = [x for x in rs if not x["source"].startswith("rule") and _stem_mismatch(x, eng)]
    covered = [x for x in bad_stem if any(y not in bad_stem and y["vibhakti"] == x["vibhakti"] and y["vacana"] == x["vacana"]
                                          for y in rs)]
    if covered:
        drop(covered, "the named stem does not produce this form in this case (paradigm check); another stem does",
             "paradigm.stem")
        rs = [x for x in rs if x not in covered]
    # a bare stem that is the surface itself, where the surface is a regular case form of the word's other
    # stem: karmaṇi is the locative of karman, not a stem karmaṇi
    bare = [x for x in rs if x["kind"] == "subanta" and not any((x["root"], x["krt"], x["taddhita"], x["members"]))
            and _okey(x["stem"] or "") == _okey(pada) and x["vibhakti"]]
    infl = [y for y in rs if y not in bare and y["stem"] and _okey(y["stem"]) != _okey(pada) and not y["avyaya"]
            and y["kind"] != "tinanta" and _okey(y["pausal"] or "") == _okey(pada)]
    if bare and infl:
        drop(bare, f"a stem equal to the surface, which is a case form of {infl[0]['stem']}", "paradigm.surface-stem")
        rs = [x for x in rs if x not in bare]
    # 8.1.17 padāt, 8.1.18 anudāttaṃ sarvam apādādau: the enclitics me, te, mā, naḥ, vaḥ, nau, vām, tvā
    # never begin a pāda (mā karmaphalahetur bhūḥ: mā is the particle)
    if pada_initial:
        enc = [x for x in rs if x["enclitic"] or (x["stem"] in PERSONAL and (x["pausal"] or "") in ENCLITICS)]
        if enc and len(enc) < len(rs):
            drop(enc, "an enclitic at the start of a pāda (8.1.18 apādādau)", "sutra.8.1.18-enclitic")
            rs = [x for x in rs if x not in enc]
    # closed classes first: a nipāta or pronoun reading excludes open-class homographs
    nip = {_nkey(n) for n in NIPATA}
    pron = [x for x in rs if (x["stem"] or "") in CLOSED_STEMS and not any((x["root"], x["krt"], x["members"]))]
    closed = pron + [x for x in rs if x["avyaya"] and _nkey(x["stem"]) in nip]
    if closed:
        # a pronoun's homographs go, verbs included (anyām is not √an); a particle's homographs go, verbs
        # included (cana is not √can loṭ), except for the cādi items that are the verb's own forms (asti,
        # asmi, asi)
        verb_item = _nkey(pada) in {_nkey(v) for v in CADI_VERB_FORMS}
        openc = [x for x in rs if x not in closed and not x["avyaya"] and not x["source"].startswith("rule")
                 and (pron or not verb_item or x["kind"] != "tinanta")]
        if openc and len(openc) < len(rs):
            drop(openc, "an open-class homograph of a nipāta or pronoun (1.4.57, 1.1.27)", "class.closed-homograph")
            rs = [x for x in rs if x not in openc]
    # an affix that needs an upapada the word lacks
    up = [x for x in rs if x["krt"] and x["krt"]["name"] in KRT_UPAPADA
          and not any((x["stem"] or "").startswith(u) for u in KRT_UPAPADA[x["krt"]["name"]][0])]
    for x in up:
        drop([x], f"{x['krt']['name']} needs an upapada ({KRT_UPAPADA[x['krt']['name']][1]})", "sutra.3.3.126-khal")
    rs = [x for x in rs if x not in up]
    # 1.2.48 gostriyor upasarjanasya: a compound whose last member is a feminine ā/ī stem keeps the long vowel only
    # as a feminine (a tatpuruṣa or dvandva has that member's gender, 2.4.26); in another gender it is a bahuvrīhi and
    # the vowel is shortened — bhīmārjunasamā (m.) is no form, bhīmārjunasama is
    g148 = []
    for x in rs:
        ms = x["members"] or []
        st = C.nfc(x["stem"] or "")
        if x["kind"] == "samasa" and len(ms) > 1 and st[-1:] in ("ā", "ī") and C.nfc(ms[-1])[-1:] in ("ā", "ī") \
                and lexicon_gender(ms[-1]) == ["strīliṅga"] \
                and x["linga"] and x["linga"] != "strīliṅga" and not lexicon_entry(st):
            g148.append(x)
    if g148 and len(g148) < len(rs):
        drop(g148, f"a compound ending in the feminine {(g148[0]['members'] or [''])[-1]} is not "
                   f"{g148[0]['linga']} with a long final (1.2.48 gostriyor upasarjanasya; 2.4.26)",
             "sutra.1.2.48-gostriyor-upasarjanasya")
        rs = [x for x in rs if x not in g148]
    # root nouns and name-only affixes only when nothing else fits (a preference, not a sūtra: kvip/vic are
    # possible after any root, so they stand only where no other derivation makes the form)
    def root_noun_last(x):                 # a compound whose last member is only a root noun (mat + āśri ← ā-√śri + kvip)
        md = _member_dicts(x)
        sa = (md[-1].get("stem_analyses") or []) if md else []
        return bool(sa) and all(_nm(a.get("krt")) in ROOT_NOUN_KRT for a in sa)
    rn = [x for x in rs if x["krt"] and x["krt"]["name"] in ROOT_NOUN_KRT or x["members"] and root_noun_last(x)]
    if len(rn) < len(rs):
        drop(rn, "kvip/vic root noun while another reading fits", "preference.root-noun")
        rs = [x for x in rs if x not in rn]
    # the engine's last-resort compound segmentation (source vidyut-kosha-members, made from kośa words when its
    # analyser has nothing better) yields to a reading of another stem that a lexicon lists or a rule derives
    # (jñānavat + matup, not jñāna + vā; kuladharma, not kula + dharman)
    def good(y):
        return y["source"] != "vidyut-kosha-members" and y["id"] not in from_members and (y["kind"] == "tinanta" or y["avyaya"] or y["krt"] or y["taddhita"]
                                                          or lexicon_entry(y["stem"]))
    km = [x for x in rs if x["source"] == "vidyut-kosha-members" and x["members"]
          and not any(good(y) and _okey(y["stem"] or "") == _okey(x["stem"] or "") for y in rs)
          and any(good(y) for y in rs)]
    if km and len(km) < len(rs):
        drop(km, "the engine's last-resort compound segmentation, beside a reading of another stem that a lexicon lists "
                 "or a rule derives", "preference.kosha-members-fallback")
        rs = [x for x in rs if x not in km]
    # of two compound segmentations of the surface, one whose last member the lexicons barely know (an entry at most
    # half as large, beside one of five or more: mahā + bāha beside mahā + bāhu, kula + dharman beside kula + dharma)
    # yields — a preference, recorded as such
    def last_n(x):
        return (lexicon_entry((x["members"] or [""])[-1]) or {}).get("n", 0)
    cm = [x for x in rs if x["members"] and len(x["members"]) > 1]
    weak = [x for x in cm if any(_okey(y["stem"] or "") != _okey(x["stem"] or "") and last_n(y) >= 5 and 2 * last_n(x) <= last_n(y)
                                 for y in cm)]
    if weak and len(weak) < len(rs):
        drop(weak, "a compound segmentation whose last member the lexicons barely know, beside one whose last member "
                   "they know well", "preference.rare-last-member")
        rs = [x for x in rs if x not in weak]
    nm = [x for x in rs if x["krt"] and x["krt"]["name"] in NAME_ONLY_KRT]
    if len(nm) < len(rs):
        drop(nm, "ktic forms names only (3.3.174 ktic ktau ca saṃjñāyām) and another reading fits", "sutra.3.3.174-ktic")
        rs = [x for x in rs if x not in nm]
    # a derivation that does not reproduce the form, when one that does exists (engine readings)
    nd = [x for x in rs if x["derivable"] is False and not x["source"].startswith("rule")]
    if len(nd) < len(rs):
        drop(nd, "the engine's derivation does not reproduce the form", "derivation.not-reproduced")
        rs = [x for x in rs if x not in nd]
    rs = _affix_conditions(rs, drop)
    # an address is to a person: a neuter vocative yields to a masculine or feminine one of the stem
    nv = [x for x in rs if x["vibhakti"] == "sambodhana" and x["linga"] == "napuṃsakaliṅga"
          and any(y["vibhakti"] == "sambodhana" and y["stem"] == x["stem"] and y["linga"] != "napuṃsakaliṅga" for y in rs)]
    if nv:
        drop(nv, "neuter vocative beside a masculine/feminine one of the same stem", "vocative.neuter")
        rs = [x for x in rs if x not in nv]
    # compound segmentations: every member a word (a lexicon headword, a pronoun's compound form, a-/an-, or a
    # regular kṛt formation: āsakta); those whose members the gita/gita list writes are preferred
    comps = [x for x in rs if x["members"]]
    if comps:
        def mkey(m: str) -> str:
            return re.sub("[ḥrs]$", "H", _okey(m))
        hint = [mkey(h) for h in member_hint or []]

        def shape_ok(x) -> bool:
            # two letters at least (a- only first): not tṛ (para + tṛ), ba (mahā + ba)
            ms = [m.replace("-", "") for m in x["members"]]
            md = {C.nfc(d.get("stem") or ""): d for d in _member_dicts(x)}
            return all((len(m) >= 2 or m == "a" and k == 0) and
                       (k == 0 and m in PREFIX_MEMBERS or _member_known(m, md.get(C.nfc(m)), k == len(ms) - 1)
                        and m not in PREFIX_MEMBERS)
                       for k, m in enumerate(ms))
        bad = [x for x in comps if not shape_ok(x)]
        if bad and len(bad) == len(rs) and all(x["source"] == "vidyut-kosha-members" for x in bad):
            # the engine's last-resort segmentation is all there is, and a member is no word (prati + yot + syām for
            # pratiyotsyāmi): nothing is shown; the word is unresolved rather than given a junk reading
            drop(bad, "the engine's last-resort compound segmentation has a member that is no word, and no other "
                      "reading exists (the word is left unresolved)", "compound.member-not-a-word")
            rs, comps = [], []
        elif len(bad) < len(rs):
            drop(bad, "compound segmentation with a member that is no word (no lexicon lists it, no kṛt forms it)",
                 "compound.member-not-a-word")
            rs = [x for x in rs if x not in bad]
            comps = [x for x in comps if x not in bad]
        hinted = [x for x in comps if hint and len(hint) == len(x["members"])
                  and [mkey(m.replace("-", "")) for m in x["members"]][:-1] == hint[:-1]]
        if hinted:                                # the members the gita/gita list writes (nir-māna-mohāḥ)
            weak = [x for x in comps if x not in hinted]
            drop(weak, "compound segmentation other than the members the gita/gita list writes", "compound.other-segmentation")
            rs = [x for x in rs if x not in weak]
    # a karmakartṛ reading stands on its karmaṇi reading: where the rules above dropped that (api is not √āp
    # luṅ), it goes too
    orphan = [x for x in rs if x["source"] == "rule: karmakartṛ" and (x.get("rule") or {}).get("same_form_as")
              and str(disp.get(x["rule"]["same_form_as"], "")).startswith("dropped")]
    if orphan:
        drop(orphan, "its karmaṇi reading was dropped", "karmakartr.orphan")
        rs = [x for x in rs if x not in orphan]
    # gaṇa / Dhātupāṭha-copy duplicates → one reading with root options
    out: list[dict] = []
    by: dict[tuple, dict] = {}
    for x in rs:
        k = _fkey(x) + _dkey(x)
        if k in by:
            y = by[k]
            y["ids"].append(x["id"])
            if x["root"] and all((o["gana"], o["dp"]) != (x["root"]["gana"], x["root"]["dp"]) for o in y["root_options"]):
                y["root_options"].append(x["root"])
            disp[x["id"]] = f"merged into {y['id']}: differs only by gaṇa or Dhātupāṭha copy"
        else:
            by[k] = x
            out.append(x)
    # a replaced root's derivation is the substitute's (√as → √bhū 2.4.52; √brū → √vac 2.4.53)
    for x in list(out):
        rt = (x["root"] or {}).get("root")
        if rt in ROOT_SUBSTITUTE:
            sub, code = ROOT_SUBSTITUTE[rt]
            host = next((y for y in out if y is not x and (y["root"] or {}).get("root") == sub and _fkey(y) == _fkey(x)
                         and _dkey(y)[1:] == _dkey(x)[1:]), None)
            if host:
                host["ids"] += x["ids"]
                host.setdefault("also_from", []).append({"root": x["root"], "by": code})
                for i in x["ids"]:
                    disp[i] = f"merged into {host['id']}: √{rt} is replaced by √{sub} ({code})"
                out.remove(x)
    out = _root_decisions(out, drop)
    _root_support(out)
    # a feminine stem in -ā/-ī is the ṭāp/ṅīp form of the stem it extends (bhinnā of bhinna)
    for x in list(out):
        st = x["stem"] or ""
        if st[-1:] in ("ā", "ī") and not any((x["root"], x["krt"], x["taddhita"])):
            host = next((y for y in out if y is not x and (y["stem"] or "") == st[:-1] + ("a" if st[-1] == "ā" else "")
                         and y["vibhakti"] == x["vibhakti"] and y["vacana"] == x["vacana"]
                         and y["linga"] == "strīliṅga"), None)
            if host and any((host["root"], host["krt"], host["taddhita"], host["members"])):
                host["ids"] += x["ids"]           # bhinnā: the feminine of the participle bhinna
                for i in x["ids"]:
                    disp[i] = f"merged into {host['id']}: the feminine stem of the derived stem (ṭāp/ṅīp)"
                out.remove(x)
            elif host:
                x["ids"] += host["ids"]           # śraddhā: a noun of its own; the a-stem feminine is the same form
                for i in host["ids"]:
                    disp[i] = f"merged into {x['id']}: the same feminine form, the -ā/-ī noun is the headword"
                out.remove(host)
    # a basic stem merged into its derivation (same form, the derived reading names root/affix)
    final = []
    for x in out:
        if not any((x["root"], x["krt"], x["taddhita"], x["members"])):
            hosts = [y for y in out if y is not x and _fkey(y) == _fkey(x) and any((y["root"], y["krt"], y["taddhita"]))]
            if hosts:
                hosts[0]["ids"].append(x["id"])
                disp[x["id"]] = f"merged into {hosts[0]['id']}: the same stem and form, derived there"
                continue
        final.append(x)
    # readings that differ only by gender merge (the form does not decide it): a noun's gender is the
    # lexicon's; a modifier's is narrowed by agreement below
    merged: list[dict] = []
    for x in final:
        host = next((y for y in merged if x["linga"] and y["linga"]
                     and _fkey(dict(y, linga=None)) == _fkey(dict(x, linga=None)) and _dkey(y) == _dkey(x)), None)
        if host:
            host.setdefault("linga_options", [host["linga"]])
            if x["linga"] not in host["linga_options"]:
                host["linga_options"].append(x["linga"])
            host["ids"] += x["ids"]
            for i in x["ids"]:
                disp[i] = f"merged into {host['id']}: the same noun form in another gender (the form does not decide it)"
            continue
        merged.append(x)
    for x in merged:
        x["genders"] = x.get("linga_options") or ([x["linga"]] if x["linga"] else [])
    # the noun's gender is the Sanskrit lexicons' (Amarakośa liṅga, SKD/VCP headword gender): yogam is the
    # masculine accusative, not a neuter nominative; a triṣu (adjective) entry takes any gender; a stem the
    # lexicons give no gender keeps every gender the form allows
    lex_drop = []
    for x in merged:
        lx = _lex_gender_check(x)
        if lx is None:
            continue
        # an adverb is a neuter accusative singular whatever the noun's gender (vārttika 'kriyāviśeṣaṇānāṃ
        # karmatvaṃ napuṃsakaliṅgatā ca'): asaṃśayam, sukham — an adjective's, or a word whose -am the
        # lexicons list as an avyaya; not yogam
        adverb = ["napuṃsakaliṅga"] if (x["vibhakti"], x["vacana"]) == ("dvitīyā", "ekavacana") \
            and (x["stem"] or "").endswith("a") and (
                (lexicon_entry(x["stem"]) or {}).get("adj") or (lexicon_entry(x["stem"] + "m") or {}).get("ind")
                or (x["stem"] or "").startswith("a")) else []
        keep = [g for g in x["genders"] if g in lx or g in adverb]
        if not keep:
            lex_drop.append(x)
        elif len(keep) < len(x["genders"]):
            x["genders_not_in_lexicon"] = [g for g in x["genders"] if g not in keep]
            x["genders"] = keep
    if lex_drop and len(lex_drop) < len(merged):
        for x in lex_drop:
            src = ", ".join(f"{w} {v}" for w, v in (lexicon_entry(x["stem"]) or {}).get("src", {}).items() if v)
            drop([x], f"{x['stem']} is {'/'.join(_lex_gender_check(x))} in the lexicons ({src}), not "
                      f"{'/'.join(x['genders'])}", "lexicon.gender")
        merged = [x for x in merged if x not in lex_drop]
    # a stem no lexicon lists and no productive rule forms (a plain stem, or a noun of a list-limited kṛt: viddhi
    # n., yogas n., teja m.), beside a verb or a listed reading of the same surface: unavailable, not impossible —
    # it goes only because a word the lexicons or a productive formation give reads the same surface
    def noun_like(x):
        return x["kind"] != "tinanta" and not x["avyaya"] and not x["members"] and x["kind"] != "samasa" \
            and (x["stem"] or "") not in CLOSED_STEMS | NUMERALS and not x["taddhita"] \
            and not (x["krt"] and (x["krt"]["name"] in PRODUCTIVE_KRT or x["krt"]["name"] in ROOT_NOUN_KRT))

    def has_entry(x):
        return lexicon_entry(x["stem"]) is not None
    compound_stems = {_okey(x["stem"] or "") for x in merged if x["members"]}
    listed = [x for x in merged if x["kind"] == "tinanta" or x["avyaya"] or has_entry(x) or not noun_like(x)]
    unlisted = [x for x in merged if noun_like(x) and not has_entry(x) and _okey(x["stem"] or "") not in compound_stems]
    if listed and unlisted and len(unlisted) < len(merged):
        for x in unlisted:
            drop([x], f"the stem {x['stem']} is in no lexicon (Amarakośa, Halāyudha, Vaijayantī, SKD, VCP) and no "
                      f"productive rule forms it; {describe(listed[0])} reads the same surface", "lexicon.unavailable")
        merged = [x for x in merged if x not in unlisted]
    # a rare word beside the regular one: a noun stem the lexicons give one short entry (kartu, hitvan, jitvan),
    # beside an absolutive or infinitive of the same surface (kartum, hitvā, jitvā). Not beside a finite verb
    # nor beside another noun.
    def sal(x):
        return (lexicon_entry(x["stem"]) or {}).get("n", 0)
    rare = []
    for x in merged:
        if not noun_like(x) or sal(x) > 2:
            continue
        if any((y["krt"] or {}).get("name") in ("ktvā", "lyap", "tumun") for y in merged if y is not x):
            rare.append(x)
    if rare and len(rare) < len(merged):
        for x in rare:
            drop([x], f"{x['stem']} is a rare word (the lexicons give it {sal(x)} short entr(y/ies)) beside the regular "
                      "reading of the form", "preference.rare-word")
        merged = [x for x in merged if x not in rare]
    # a compound stem no lexicon lists, beside a reading of the same surface that a lexicon lists or a productive
    # rule forms: āsakta + mana (f., acc. pl.) beside āsaktamanas — only when one of its members is no word
    attested = [x for x in merged if x["kind"] != "tinanta" and not x["avyaya"] and x["kind"] != "samasa"
                and (lexicon_entry(x["stem"]) or x["taddhita"] or (x["krt"] and x["root"]))]
    unatt = [x for x in merged if x["kind"] == "samasa" and not lexicon_entry(x["stem"])
             and not all(_member_known(m, None) for m in (x["members"] or []) if m not in ("a", "an"))]
    if attested and unatt and len(unatt) < len(merged):
        for x in unatt:
            drop([x], f"the compound stem {x['stem']} is in no lexicon and a member is no word; "
                      f"{attested[0]['stem']} (listed, or a regular derivation) reads the same surface",
                 "lexicon.compound-unavailable")
        merged = [x for x in merged if x not in unatt]
    # vocatives only where no other reading fits (a preference: commentaries are not consulted before the
    # witness stage, so an address the verse does not mark stays open only where nothing else reads the form)
    voc = [x for x in merged if x["vibhakti"] == "sambodhana"]
    if voc and len(voc) < len(merged):
        drop(voc, "vocative where another reading fits", "preference.vocative")
        merged = [x for x in merged if x not in voc]
    # a preference never leaves only a verb reading where it removed a nominal one (lead 2026-11-11): the nominal
    # readings the last such preference dropped come back, and the clause rules (or the model) decide
    if merged and all(x["kind"] == "tinanta" for x in merged):
        prefs = ("preference.vocative", "preference.rare-word")    # lexicon.unavailable is a rule (DESIGN §2.1), not a preference
        back = next(([y for y in xs if y["kind"] != "tinanta"] for rule, xs in reversed(drop_log)
                     if rule in prefs and any(y["kind"] != "tinanta" for y in xs)), [])
        for y in back:
            for i in y["ids"]:
                disp[i] = "kept"            # a preference may not leave only a verb reading; the clause rules decide
            elims[:] = [e for e in elims if not (e["rejected"] == describe(y) and e["rule"] in prefs)]
        merged = back + merged
    # an address is to a man in the Gītā (Kṛṣṇa, Arjuna, Dhṛtarāṣṭra, Saṃjaya): a vocative is masculine
    vocs = [x for x in merged if x["vibhakti"] == "sambodhana"]
    if any("puṃliṅga" in x["genders"] for x in vocs):
        for x in vocs:
            if "puṃliṅga" in x["genders"]:
                if len(x["genders"]) > 1:
                    x["genders_dropped"] = [g for g in x["genders"] if g != "puṃliṅga"]
                    x["genders"] = ["puṃliṅga"]
        fv = [x for x in vocs if "puṃliṅga" not in x["genders"]]
        if fv and len(fv) < len(merged):
            drop(fv, "a feminine or neuter vocative; the Gītā's addressees are men", "vocative.addressee-masculine")
            merged = [x for x in merged if x not in fv]
    for x in merged:
        for i in x["ids"]:
            disp.setdefault(i, "kept")
    return merged, disp


def _affix_conditions(rs: list[dict], drop) -> list[dict]:
    """The kṛt affixes' own sūtra conditions, on each derivation of a form:
    - gha (3.3.118 puṃsi saṃjñāyām) makes masculine nouns only: a feminine or neuter reading by gha goes;
    - kṛt aṇ (3.2.1 karmaṇy aṇ) needs an object upapada: a reading of upasarga + root alone goes;
    - vṛddhi of the root vowel needs a ñit/ṇit affix (7.2.115–116): bhāva, kāma by ac or gha go;
    - ap (3.3.57 ṛdor ap, the apavāda of ghañ after ṛ/u-final roots): ghañ beside ap goes;
    - aṅ (3.3.106 ātaś copasarge): a feminine noun of upasarga + ā-final root (prabhā) is formed by aṅ — the
      reading is added where the engine lacks it.
    A rule removes a derivation only where another derivation of the same form remains."""
    def form(x):
        return _fkey(dict(x, linga=None))
    out = list(rs)
    # aṅ for a feminine noun of upasarga + ā-final root
    for x in list(out):
        rt = x["root"] or {}
        r, ups = _plain_root(rt), [u for u in rt.get("upasargas") or [] if u]
        st = C.nfc(x["stem"] or "")
        if not (ups and r.endswith("ā") and st.endswith(r) and x["linga"] == "strīliṅga" and x["kind"] != "tinanta"
                and (x["krt"] or {}).get("name") not in ("aṅ",) and not x["members"]):
            continue
        if any((y["krt"] or {}).get("name") == "aṅ" and form(y) == form(x) for y in out):
            continue
        a = dict(x["_a"], krt={"name": "aṅ"}, source="rule: ātaś copasarge", derivable=False,
                 id="rule-" + _hash(["an", x["id"]]))
        a["rule"] = {"name": "aṅ after an ā-final root with an upasarga", "steps": ["3.3.106", "4.1.4"],
                     "gloss_forms": [],
                     "warrant": (f"3.3.106 ātaś copasarge: after an ā-final root with an upasarga, aṅ forms a feminine "
                                 f"noun (striyām, bhāve and akartari kārake); {'-'.join(ups)}-√{r} + aṅ + ṭāp (4.1.4) "
                                 f"= {st}. The engine has no aṅ reading.")}
        y = _reading(a)
        y["krt"] = {"name": "aṅ", "substitute": None}      # names.affix_name folds aṅ into aṇ
        y["rule"] = a["rule"]
        y["affix_rule"] = True
        y["root_options"] = list(x["root_options"])
        out.insert(out.index(x), y)
    for x in list(out):
        k = (x["krt"] or {}).get("name")
        rt = x["root"] or {}
        r = _plain_root(rt)
        if x["kind"] == "tinanta" or not k or x["source"].startswith("rule") and not x.get("affix_rule"):
            continue
        why = None
        if k == "gha" and x["linga"] and x["linga"] != "puṃliṅga" and not x["members"]:
            why = ("sutra.3.3.118-gha-masculine", f"gha makes a masculine noun (3.3.118 puṃsi saṃjñāyām); this reading is "
                                                  f"{x['linga']}")
        elif k == "ṇini" and not x["members"] and r:
            why = ("sutra.3.2.78-nini-upapada", "ṇini is introduced after a root with a nominal upapada (3.2.78 supy ajātau "
                                               f"ṇinis tācchīlye, 3.2.79–86); {x['stem']} has none")
        elif k == "aṇ" and not x["members"] and r:
            ups = "-".join(u for u in rt.get("upasargas") or [] if u)
            why = ("sutra.3.2.1-an-upapada", "kṛt aṇ is introduced after a root with an upapada (3.2.1 karmaṇy aṇ, "
                                            f"3.3.12 aṇ kriyārthāyām); {x['stem']} is {ups + '-' if ups else ''}√{r} "
                                            "with no upapada")
        elif _vrddhi_shown(x) and not _nit(x):
            why = ("sutra.7.2.115-vrddhi-nit", f"{x['stem']} shows vṛddhi of √{r}, which only a ñit or ṇit affix makes "
                                              f"(7.2.115 aco ñṇiti, 7.2.116 ata upadhāyāḥ); {k} is neither")
        elif k == "ghañ" and r[-1:] in ("ṛ", "ṝ", "u", "ū") and any(
                (y["krt"] or {}).get("name") == "ap" and form(y) == form(x) for y in out if y is not x):
            why = ("sutra.3.3.57-ap", f"after √{r} (ṛ/u-final) ap replaces ghañ (3.3.57 ṛdor ap, ghaño 'pavādaḥ)")
        if why and any(form(y) == form(x) and y is not x for y in out):
            drop([x], why[1], why[0])
            out.remove(x)
    # an affix the aṅ reading replaces: gha (masculine only) and kṛt aṇ (no upapada) went above; a feminine kvip/vic
    # root noun is already a fallback
    return out


# Root decisions where several Dhātupāṭha entries give the same form and the Dhātuvṛttis decide which entry the
# word belongs to (AUDIT_SANSKRIT §2.1, measured wrong roots; the four debatable ones are recorded here too).
# Each: the root, the entry chosen, the entries it replaces, the condition, and the reason with its sources.
ROOT_DECISIONS = [
    {"root": "sidh", "choose": "04.0089", "over": {"01.0049", "01.0050", "01.0450"},
     "when": lambda x: (x["krt"] or {}).get("name") in ("kta", "ktin", "ktavatu"),
     "why": ("siddha/siddhi belong to ṣidhu saṃrāddhau (divādi 04.0089, saṃrāddhi = niṣpatti, Kṣīrataraṅgiṇī): the "
             "Dhātupradīpa lists 'siddham … siddhiḥ' among its derivatives; ṣidha/ṣidhu gatyām (01.0049, 01.0450) "
             "'go' and ṣidhū śāstre māṅgalye (01.0050) give the same kta/ktin forms but not this word")},
    {"root": "dhṛ", "choose": "01.1047", "over": {"01.1115", "06.0148", "09.0029"},
     "when": lambda x: "ṇic" in ((x["root"] or {}).get("sanadi") or []),
     "why": ("dhārayati/dhāryate (ṇic) is dhṛñ dhāraṇe (bhvādi 01.1047, Mādhavīya: 'dhārayatīti'); dhṛṅ avadhvaṃsane "
             "(01.1115), dhṛṅ avasthāne (06.0148, dhriyate) and dhṝ vayohānau (09.0029, akarmaka 'grow old', "
             "Mādhavīya gives only dhṛṇāti) give the same causative form, which the Dhātuvṛttis do not use for them")},
    {"root": "dhṝ", "choose": "01.1047", "over": {"09.0029"},
     "when": lambda x: "ṇic" in ((x["root"] or {}).get("sanadi") or []), "why": None},
    {"root": "kṛ", "choose": "08.0010", "over": {"05.0007", "10.0247"},
     "when": lambda x: x["kind"] != "tinanta" or x["lakara"] not in ("laṭ", "laṅ", "loṭ", "vidhiliṅ"),
     "why": ("a form that does not show the present stem (a kṛt, or an ārdhadhātuka tense) is kṛñ karaṇe (tanādi "
             "08.0010, karoti); kṛñ hiṃsāyām (svādi 05.0007, kṛṇoti) is told apart only by its present stem, which this "
             "form does not have")},
    {"root": "lī", "choose": "04.0034", "over": {"10.0343", "09.0036"}, "construct": True,
     "when": lambda x: (x["stem"] or "").endswith("laya"),
     "why": ("pralaya/vilaya/nilaya: the Kṣīrataraṅgiṇī lists 'nilayaḥ pralayaḥ vilayaḥ' under līṅ śleṣaṇe (divādi "
             "04.0034); SKD 'pra + lī + erac 3.3.56'. Debatable (AUDIT_SANSKRIT §2.1): curādi lī dravīkaraṇe "
             "(10.0343) 'melt' would make the causative stem lāyaya-/līnaya-, whose noun is not pralaya")},
    {"root": "śiṣ", "choose": "07.0014", "over": {"10.0349", "01.0783"},
     "when": lambda x: x["kind"] == "tinanta" and x["prayoga"] in ("karmaṇi", "karmakartari"),
     "why": ("śiṣyate is the passive of śiṣḷ viśeṣaṇe (rudhādi 07.0014); curādi śiṣa asarvopayoge (10.0349) makes "
             "śeṣayati, passive śeṣyate (Dhātupradīpa 07.0014: 'caurādikasya tu viśeṣyata iti'). Debatable in "
             "AUDIT_SANSKRIT §2.1; decided by the form")},
]
# Recorded, not changed (AUDIT_SANSKRIT §2.1 debatable roots):
# - sūtra: the engine's curādi sūtra veṣṭane (10.0450) + ac stays the main derivation, as the Śabdakalpadruma
#   gives it first ('sūtrat ka granthane + ṇic + erac'); its second derivation, √ṣivu tantusantāne (04.0002) +
#   ṣṭran with ū (Uṇ 4.162 sivimucyoṣṭerū ca), is the word's `formation` from the lexicons' etymology.
# - gandha: curādi gandha ardane (10.0204) stays: the Kṣīrataraṅgiṇī and the Dhātupradīpa list 'gandhaḥ' under it
#   and the Dhātupradīpa reads ardane as 'gatau hiṃsāyāṃ yācane vā'; SKD/VCP 'gandha + pacādyac'.


def _plain_dhatu(up: str) -> str:
    """The root of a Dhātupāṭha aupadeśika (IAST, '~' marking a nasalised it-vowel): it-markers removed (1.3.2
    upadeśe 'j anunāsika it, 1.3.3 hal antyam: final ñ/ṅ/ṣ), ṇ- → n- and ṣ- → s- (6.1.65, 6.1.64): ṇīñ → nī, līṅ → lī,
    śiṣḷ~ → śiṣ, yuji~r → yuj, ṣidhu~ → sidh."""
    r = C.nfc(up or "").replace("̐", "~")
    r = re.sub(r"i~r$", "", r)
    r = re.sub(r"[aāiīuūṛṝḷeo]~$", "", r).replace("~", "")
    r = re.sub(r"(?<=[aāiīuūṛṝḷeo])[ñṅ]$", "", r)
    if r.startswith("ṇ"):
        r = "n" + r[1:]
    if r.startswith("ṣ"):
        r = "s" + r[1:].replace("ṭh", "th", 1).replace("ṭ", "t", 1).replace("ṇ", "n", 1) if r[1:2] in ("ṭ", "ṇ") else "s" + r[1:]
    return r


def _dp_root(dp: str, like: dict) -> dict | None:
    """The record root of Dhātupāṭha entry `dp` (from the lexical store's root record), with the prefixes and
    sanādi of the reading it replaces."""
    p = C.PIPE / "sources/lexical/roots" / f"{dp}.json"
    if not p.is_file():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))["dhatupatha"]
    return {"dhatu": d.get("aupadesika"), "root": like.get("root"), "gana": int(dp[:2]), "gana_name": d.get("gana"),
            "dp": dp, "dp_locus": d.get("locus"), "artha": d.get("artha"), "pada": d.get("pada"),
            "upasargas": list(like.get("upasargas") or []), "sanadi": list(like.get("sanadi") or [])}


def host_exists(out: list[dict], x: dict, dec: dict) -> bool:
    return any(y is not x and _fkey(dict(y, linga=None)) == _fkey(dict(x, linga=None))
               and any(o.get("dp") == dec["choose"] for o in [y["root"] or {}] + y["root_options"]) for y in out)


def _root_decisions(out: list[dict], drop) -> list[dict]:
    keep = []
    for x in out:
        rt = x["root"] or {}
        dec = next((d for d in ROOT_DECISIONS if _plain_root(rt) == d["root"] and d["when"](x)), None)
        if dec and rt.get("dp") != dec["choose"]:
            opt = next((o for o in x["root_options"] if o.get("dp") == dec["choose"]), None)
            host = next((y for y in out if y is not x and _fkey(dict(y, linga=None)) == _fkey(dict(x, linga=None))
                         and ((y["root"] or {}).get("dp") == dec["choose"]
                              or any(o.get("dp") == dec["choose"] for o in y["root_options"]))), None)
            if not opt and dec.get("construct") and not host_exists(out, x, dec):
                opt = _dp_root(dec["choose"], rt)
            if opt:
                x["root_options"] = [opt] + [o for o in x["root_options"] if o is not opt]
                x["root"] = opt
                x["root_decision"] = {"chosen": dec["choose"], "over": sorted(o.get("dp") for o in x["root_options"][1:]),
                                      "why": dec["why"]}
            elif host and rt.get("dp") in dec["over"]:
                d0 = next(d for d in ROOT_DECISIONS if d["choose"] == dec["choose"] and d["why"])
                drop([x], f"√{_plain_root(rt)} {rt.get('dp')} gives the same form as {dec['choose']}: {d0['why']}",
                     "root.decision")
                continue
        keep.append(x)
    for x in keep:
        rt = x["root"] or {}
        dec = next((d for d in ROOT_DECISIONS if _plain_root(rt) == d["root"] and d["why"] and d["when"](x)), None)
        if dec and rt.get("dp") == dec["choose"] and "root_decision" not in x and len(x["root_options"]) > 1:
            x["root_decision"] = {"chosen": dec["choose"], "over": sorted(o.get("dp") for o in x["root_options"][1:]),
                                  "why": dec["why"]}
    return keep


VERBAL_KRT = PARTICIPLE_KRT | {"ktvā", "lyap", "tumun"}
_ROOT_WITNESSES = ("Śabdakalpadruma", "Vācaspatya", "Mādhavīya", "Kṣīrataraṅgiṇī", "Dhātupradīpa", "Sarvānanda", "Uṇādi")


@lru_cache(maxsize=8192)
def _lexicon_roots(stem: str) -> tuple:
    """The Dhātupāṭha entries the lexicons name as the stem's root (the lexical store's root candidates witnessed by
    the SKD, VCP, a Dhātuvṛtti's derivative list, Sarvānanda or the Uṇādi vṛtti; not the artha-word heuristic)."""
    e = _lexical_manifest().get(C.nfc(stem or ""))
    if not e or not e.get("file"):
        return ()
    p = C.PIPE / "sources/lexical" / e["file"]
    if not p.is_file():
        return ()
    d = json.loads(p.read_text(encoding="utf-8"))
    out = []
    st = C.nfc(stem or "")
    for c in d.get("root_candidates") or []:
        w = [x for x in c.get("supported_by") or [] if x.startswith(_ROOT_WITNESSES)]
        if w and c.get("dp") and not _prefix_as_root(st, c.get("aupadesika") or ""):
            out.append((c["dp"], tuple(w)))
    return tuple(out)


_UPASARGA_FORMS = ("abhi", "ava", "adhi", "anu", "apa", "api", "ati", "ud", "ut", "upa", "ni", "nir", "nis", "pari", "parā",
                   "pra", "prati", "sam", "su", "dus", "dur", "vi", "ā")


def _prefix_as_root(stem: str, aupadesika: str) -> bool:
    """A lexicon root candidate that is only the stem's own upasarga read as a root: the lexical store matches the
    token 'abhi' of 'abhi + dhā + kta' to abhi~ (01.0448), 'ava' of 'ava + stambha lyap' to ava~ (01.0684), 'su' of
    'su + ṛja--ghañ' to ṣu (bridge review 2026-11-11)."""
    up = C.nfc(aupadesika).replace("~", "").replace("̐", "")
    plain = _plain_dhatu(aupadesika)
    for u in _UPASARGA_FORMS:
        if (up == u or plain == u or up == u + "a" or plain + "i" == u) and stem.startswith(u) and len(stem) > len(u) + 1:
            return True
    return False


def _root_support(out: list[dict]) -> None:
    """A nominal stem gets a root only where a derivation supports it (owner/lead 2026-11-11: no root by surface
    resemblance): a verbal form (finite verb, participle, kṛtya, absolutive, infinitive) is its root's; a noun's
    root must be one the lexicons name (SKD, VCP, the Dhātuvṛttis' derivative lists, Uṇādi). Where they name
    another entry than the engine's, theirs is taken; where they name none, the root is null and `root_status` is
    "underived" (the engine's proposal is kept in `root_unsupported`). Sets x["root_status"]."""
    for x in out:
        rt = x["root"]
        if not rt:
            continue
        k = (x["krt"] or {}).get("name")
        if x["kind"] == "tinanta":
            x["root_status"] = "derived: a finite form of the root"
            continue
        if x.get("root_decision"):
            x["root_status"] = "decided (root_decision)"
            continue
        if k in VERBAL_KRT and not _prefix_as_root(C.nfc(x["stem"] or ""), rt.get("dhatu") or ""):
            # a participle, kṛtya, absolutive or infinitive the engine derives is its root's own form (the lead's
            # rule): the lexicons may choose among the roots the engine derives it from (viśiṣṭa: śiṣḷ, not śās),
            # never replace them with one it does not (abhihita is abhi + √dhā, not the root abh)
            lr = _lexicon_roots(x["stem"] or "")
            top = max((len(w) for _, w in lr), default=0)
            named = [d for d, w in lr if len(w) == top] + [d for d, w in lr if len(w) < top]
            opt = min((o for o in [rt] + x["root_options"] if o.get("dp") in named),
                      key=lambda o: named.index(o["dp"]), default=None)
            if opt and opt is not rt:
                x["root_options"] = [opt] + [o for o in x["root_options"] if o is not opt]
                x["root"] = opt
            x["root_status"] = "derived: a verbal form of the root" + (" (the entry the lexicons name)" if opt else "")
            continue
        cands = _lexicon_roots(x["stem"] or "")
        if cands:                          # the best-witnessed entries only (śiṣḷ 07.0014 over śāsu for viśiṣṭa)
            top = max(len(w) for _, w in cands)
            cands = tuple(c for c in cands if len(c[1]) == top)
        dps = [d for d, _ in cands]
        if cands:
            opt = next((o for o in [rt] + x["root_options"] if o.get("dp") in dps), None)
            if opt:
                x["root_options"] = [opt] + [o for o in x["root_options"] if o is not opt]
                x["root"] = opt
                x["root_status"] = "lexicon: " + ", ".join(dict(cands)[opt["dp"]])
                continue
            new = _dp_root(dps[0], rt)
            if new:
                x["root_unsupported"] = {"root": rt, "krt": x["krt"], "why": "the lexicons name another root"}
                new["root"] = _plain_dhatu(new.get("dhatu") or "") or rt.get("root")
                x["root"], x["root_options"] = new, [new]
                x["root_status"] = "lexicon (replaces the engine's √" + str(rt.get("root")) + "): " + ", ".join(dict(cands)[dps[0]])
                continue
        if k in VERBAL_KRT or (x["source"] or "").startswith("rule"):
            x["root_status"] = "derived: a verbal form of the root"
            continue
        x["root_unsupported"] = {"root": rt, "krt": x["krt"],
                                 "why": "no lexicon names a root for this stem; the engine's root is a surface match"}
        x["root"], x["root_options"], x["krt"] = None, [], None
        x["root_status"] = "underived"


def _lex_gender_check(x: dict) -> list[str] | None:
    """The genders the Sanskrit lexicons give the stem of a nominal reading, where the lexicon decides it: not a
    pronoun, participle or kṛtya (their gender is their head's), not a stem no lexicon genders. A compound is
    checked as the whole stem a lexicon lists (a bahuvrīhi is listed triṣu), never by its last member."""
    if x["kind"] == "tinanta" or x["avyaya"] or (x["stem"] or "") in CLOSED_STEMS | NUMERALS:
        return None
    if x["krt"] and x["krt"]["name"] in PARTICIPLE_KRT:
        return None
    return lexicon_gender(x["stem"])


_STEM_CHECK: dict[tuple, bool] = {}


def _stem_mismatch(x: dict, eng: Engine) -> bool:
    """A derived (kṛt/taddhita) reading whose named stem, declined as a plain stem in the reading's gender,
    case and number, does not give the form. Only vowel-final stems are checked: a consonant stem's kṛt
    (śatṛ num, 7.1.70) declines differently from a plain stem."""
    st, a = x["stem"] or "", x["_a"]
    if not (x["krt"] or x["taddhita"] or x["members"]) or not st or not x["vibhakti"] or x["avyaya"]:
        return False
    if st[-1] not in "aāiīuū":          # consonant stems decline by their own rules (cakṣus, -vat): not checked
        return False
    e = a.get("engine") or {}
    if e.get("pada_type") != "subanta":
        return False
    key = (st, e.get("linga"), e.get("vibhakti"), e.get("vacana"), a.get("pausal"))
    if key not in _STEM_CHECK:
        from indic_transliteration import sanscript as sc
        # the oracle caches derivations by analysis id: the check needs its own
        b = {"id": "check-" + _hash(list(key)), "kind": "subanta", "pausal": a.get("pausal"), "source": "paradigm check",
             "engine": dict(e, pratipadika={"type": "basic", "text": sc.transliterate(st, sc.IAST, sc.SLP1),
                                            "is_avyaya": False, "is_nyap": st[-1] in "āī" and e.get("linga") == "Stri"})}
        d = eng.derive(b) or {}
        _STEM_CHECK[key] = not d.get("matches") and not d.get("error")
    return _STEM_CHECK[key]


# ---------------------------------------------------------------- agreement
# the speaker and the addressee of every Gītā verse are men (Dhṛtarāṣṭra, Saṃjaya, Arjuna, Kṛṣṇa): the
# subject of a first- or second-person verb, and asmad/yuṣmad in the singular, are masculine
PERSON_GENDER = ["puṃliṅga"]


def _is_modifier(r: dict) -> bool:
    """A word that takes its case, number and gender from a head: a participle or kṛtya, a pronominal, a
    compound, or an adjective (every Monier-Williams entry of the stem 'mfn.', none a noun)."""
    if r["kind"] == "tinanta" or r["avyaya"] or not r["vibhakti"]:
        return False
    if r["krt"] and r["krt"]["name"] in PARTICIPLE_KRT:
        return True
    if (r["stem"] or "") in SARVANAMA:
        return True
    if r["kind"] == "samasa":
        return not _compound_can_be_noun(r)
    lx = lexicon_entry(r["stem"]) if not r["members"] else None
    return bool(lx and lx["adj"] and not lx["noun"])


def _compound_can_be_noun(r: dict) -> bool:
    """A tatpuruṣa or dvandva is a noun with its last member's gender (2.4.26 paravalliṅgaṃ dvandvatatpuruṣayoḥ): a
    compound reading in a gender its last member (a lexicon noun) has can stand as a noun; in another gender it
    can only be a bahuvrīhi, which qualifies a head (āsaktamanāḥ: manas is neuter)."""
    ms = r["members"] or []
    if len(ms) < 2:
        return False
    lx = lexicon_entry(ms[-1])
    return bool(lx and lx["noun"] and not (lx["adj"] and not lx["g"]) and set(r.get("genders") or [r.get("linga")]) & set(lx["g"]))


def _needs_head(r: dict) -> bool:
    """A modifier that cannot stand as a noun: not a pronominal, and its stem not listed as a noun in
    Monier-Williams (bhūta 'a being', jñāna, siddha stand alone; yuñjat, samagra do not)."""
    if not _is_modifier(r):
        return False
    if (r["stem"] or "") in SARVANAMA or r["kind"] == "samasa":
        return True
    lx = lexicon_entry(r["stem"])
    return not (lx and lx["noun"])


def _decided(w: dict) -> bool:
    """The word's case and number (or its being a verb) no longer vary."""
    rs = w["readings"]
    if rs and all(r["kind"] == "tinanta" for r in rs):
        return True
    return len({(r["vibhakti"], r["vacana"]) for r in rs if r["kind"] != "tinanta"}) == 1 and \
        not any(r["kind"] == "tinanta" for r in rs)


def _partners(words: list[dict], skip: int) -> list[tuple]:
    """(case, number, genders | None, word index, label, decided) a modifier can agree with: every reading
    of a head-capable word (a noun, a personal pronoun, the unexpressed subject of a finite verb, masculine
    for the first and second person), and a modifier word only when its case and number are decided (two
    undecided modifiers do not license each other)."""
    out = []
    for w in words:
        if w["i"] == skip:
            continue
        dec = _decided(w)
        for r in w["readings"]:
            if r["kind"] == "tinanta":
                g = None if r["purusha"] == "prathama" else PERSON_GENDER
                # a third-person verb whose subject the clause expresses (a decided nominative of its number) has no
                # unexpressed subject for another word to agree with (7.7 anyat … asti: not matta)
                if r["purusha"] == "prathama" and any(
                        o["i"] not in (w["i"], skip) and o.get("half") == w.get("half") and o["readings"]
                        and all(y["kind"] != "tinanta" and not y["avyaya"] and y["vibhakti"] == "prathamā"
                                and y["vacana"] == r["vacana"] for y in o["readings"]) for o in words):
                    continue
                out.append(("prathamā", r["vacana"], g, w["i"], "the unexpressed subject of " + w["pada"], dec))
            elif r["vibhakti"] and not r["avyaya"] and (not _needs_head(r) or dec):
                if r["stem"] in PERSONAL:
                    g = PERSON_GENDER if r["vacana"] == "ekavacana" else None
                else:
                    g = r.get("genders") or None
                out.append((r["vibhakti"], r["vacana"], g, w["i"], w["pada"], dec))
    return out


def _agrees(r: dict, p: tuple) -> bool:
    if p[0] != r["vibhakti"] or p[1] != r["vacana"]:
        return False
    g = r.get("genders") or []
    return p[2] is None or not g or bool(set(p[2]) & set(g))


def _drop_readings(w: dict, rs: list[dict], keep: list[dict], why: str) -> list[dict]:
    rule = ("sutra.3.3.175-mang" if "māṅi" in why else "agreement.karmakartr-instrumental" if "karmakartṛ" in why
            else "agreement.no-partner")
    for r in rs:
        if r not in keep:
            for i in r["ids"]:
                w["disp"][i] = "dropped: " + why
            w.setdefault("elims", []).append({"rule": rule, "premises": [why], "rejected": describe(r)})
    return keep


def _mang_filter(words: list[dict]) -> None:
    """3.3.175 māṅi luṅ (6.4.74): prohibitive mā takes a verb. Where mā is only the particle and exactly one
    word up to the next mā (or the verse end) has a finite-verb reading, that word is the verb: mā
    karmaphalahetur bhūḥ — bhūḥ is √bhū luṅ, not the noun bhū."""
    for w in words:
        if not w["readings"] or not all(r["avyaya"] and _nkey(r["stem"]) == "mā" for r in w["readings"]):
            continue
        clause = []
        for x in words[w["i"] + 1:]:
            if any(r["avyaya"] and _nkey(r["stem"]) == "mā" for r in x["readings"]):
                break
            clause.append(x)
        verbs = [x for x in clause if any(r["kind"] == "tinanta" for r in x["readings"])]
        if len(verbs) == 1:
            x = verbs[0]
            keep = [r for r in x["readings"] if r["kind"] == "tinanta"]
            if len(keep) < len(x["readings"]):
                x["readings"] = _drop_readings(x, x["readings"], keep,
                                               f"prohibitive mā (word {w['i']}) takes this word as its verb "
                                               "(3.3.175 māṅi luṅ, 6.4.74 na māṅyoge)")


def _agreement_filter(words: list[dict]) -> None:
    """Agreement across the verse (method 4), applied until nothing changes: a decision in one word (tat is
    accusative) can remove the only partner of another."""
    has_instr = any(all(r["vibhakti"] == "tṛtīyā" for r in w["readings"]) and w["readings"] for w in words)
    # a neuter singular nominative may be the subject of an impersonal or verbless clause ('it is …') where
    # the verse has no finite verb, or a third-person singular one
    verbs = [r for w in words for r in w["readings"] if r["kind"] == "tinanta"]
    impersonal_ok = not verbs or any(r["purusha"] == "prathama" and r["vacana"] == "ekavacana" for r in verbs)
    _mang_filter(words)
    for _round in range(6):
        changed = False
        for w in words:
            rs = w["readings"]
            if has_instr:
                kk = [r for r in rs if r["prayoga"] == "karmakartari"]
                if kk and len(kk) < len(rs):
                    rs = _drop_readings(w, rs, [r for r in rs if r not in kk],
                                        "karmakartṛ excluded, the verse has an instrumental (agent)")
            if len(rs) > 1:
                ps = _partners(words, w["i"])
                keep = []
                for r in rs:
                    # a nominative states only the stem's meaning (2.3.46): a modifier in the nominative must be
                    # coreferent with a nominative or a verb's subject; an oblique case may stand as a
                    # substantive (tān, siddhānām), so only its gender is narrowed
                    free = (r["vibhakti"] != "prathamā"
                            or (impersonal_ok and r["vacana"] == "ekavacana" and "napuṃsakaliṅga" in (r.get("genders") or [])))
                    # a dual pronoun or participle refers to a pair the verse names: another dual must agree
                    if r["vacana"] == "dvivacana" and r["kind"] != "samasa":
                        free = False
                    ok = [p for p in ps if _agrees(r, p)]
                    if r["kind"] == "tinanta" and r["vacana"] == "dvivacana" and not any(
                            x["vacana"] == "dvivacana" for o in words if o["i"] != w["i"] for x in o["readings"]):
                        continue                          # a dual verb with no pair named in the verse
                    # a nominal homograph of the word's own finite verb (bhavati, yānti, paśya) is read only where
                    # a decided word of the verse agrees with it in case, number and gender
                    if r["kind"] != "tinanta" and any(x["kind"] == "tinanta" for x in rs) and \
                            ((r["krt"] or {}).get("name") in PARTICIPLE_KRT or _is_modifier(r)):
                        # an undecided word of the clause that agrees also counts: the verb reading may not win where
                        # the nominal one has a partner (lead 2026-11-11: jñeyaṃ yat tat 13.12)
                        loose = [(x["vibhakti"], x["vacana"], x.get("genders") or None, o["i"], o["pada"], False)
                                 for o in words if o["i"] != w["i"] and o.get("half") == w.get("half")
                                 for x in o["readings"] if x["kind"] != "tinanta" and not x["avyaya"] and x["vibhakti"]]
                        if not [p for p in ok if p[2] is not None and "unexpressed" not in str(p[4]) and p[5]] and \
                                not ((r["krt"] or {}).get("name") in KRTYA | {"kta"} and any(_agrees(r, p) for p in loose)):
                            continue
                        keep.append(r)
                        continue
                    if not _needs_head(r) or free or ok:
                        keep.append(r)
                        if _is_modifier(r) and ok and all(p[2] for p in ok) and len(r.get("genders") or []) > 1 and not free:
                            g = [x for x in r["genders"] if any(x in p[2] for p in ok)]
                            if g and len(g) < len(r["genders"]):
                                r["genders_dropped"] = (r.get("genders_dropped") or []) + [x for x in r["genders"] if x not in g]
                                r["genders"] = g
                                changed = True
                if keep and len(keep) < len(rs):
                    rs = _drop_readings(w, rs, keep, "no word of the verse agrees with it (a nominative modifier, a "
                                                     "dual, or a nominal homograph of the word's finite verb; 2.3.46)")
            if len(rs) != len(w["readings"]):
                changed = True
            w["readings"] = rs
        if not changed:
            break


def _agreement_of(r: dict, words: list[dict], i: int) -> list[dict]:
    out = []
    if r["kind"] == "tinanta":
        per = {"uttama": "asmad", "madhyama": "yuṣmad"}.get(r["purusha"])
        for w in words:
            if w["i"] == i:
                continue
            for x in w["readings"]:
                if x["vibhakti"] == "prathamā" and x["vacana"] == r["vacana"] and (
                        (per and x["stem"] == per) or (not per and x["stem"] not in PERSONAL)):
                    out.append({"i": w["i"], "pada": w["pada"], "basis": "possible subject (prathamā, same number and person)"})
                    break
        return out
    if not r["vibhakti"] or r["avyaya"] or r["vibhakti"] == "sambodhana":
        return out
    for w in words:
        if w["i"] == i:
            continue
        if any(_agrees(r, (x["vibhakti"], x["vacana"], x.get("genders") or None)) for x in w["readings"] if x["vibhakti"]):
            out.append({"i": w["i"], "pada": w["pada"], "basis": f"same case and number ({r['vibhakti']} {r['vacana']}), gender compatible"})
    return out


# ---------------------------------------------------------------- decode
def _code_tuple(code: str) -> tuple | None:
    m = re.fullmatch(r"(\d)\.(\d)\.(\d+)", code or "")
    return tuple(int(x) for x in m.groups()) if m else None


def _meaningful(code: str, extra: set[str]) -> bool:
    if code in extra:
        return True
    t = _code_tuple(code)
    return bool(t) and any(lo <= t <= hi for lo, hi in MEANING_RANGES)


def _sutra_view(code: str) -> dict:
    s = GS.sutra(code)
    if not s:
        return {"sutra": code, "text": None, "note": "not a sūtra of the Aṣṭādhyāyī table"}
    return {"sutra": code, "text": s["text"], "ashtadhyayi": s["ashtadhyayi"], "kashika": s["kashika"], "sk": s["sk"],
            "lsk": s["lsk"]}


def _affix_rows(r: dict) -> list[dict]:
    rows = []
    rt = r["root"] or {}
    for s in rt.get("sanadi") or []:
        rows += GS.affix_meanings("sanadi", s) or [{"affix": s, "kind": "sanādi", "sutra": None, "note": "no verified meaning row"}]
    if r["krt"]:
        name = r["krt"].get("substitute") or r["krt"]["name"]
        when = "prathamā" if r["vibhakti"] == "prathamā" else None
        got = GS.affix_meanings("krt", name, when)
        if r["krt"]["name"] in ("śatṛ", "śānac") and r["vibhakti"] == "prathamā":
            got = [x for x in got if x["sutra"] != "3.2.124"]  # 3.2.124 needs aprathamāsamānādhikaraṇe
        if name == "ac" and _plain_root(rt)[-1:] in ("i", "ī") and any(
                "3.3.56" in e["sutras"] for e in _lexicon_etymology(r["stem"] or "")):
            s = GS.sutra("3.3.56") or {}       # erac: the ac of bhāva/akartari kāraka after i/ī-final roots (pralaya)
            got = [{"affix": "ac", "kind": "kṛt", "sutra": "3.3.56", "artha": "bhāve, akartari kārake (after i/ī-final roots)",
                    "text": s.get("text"), "kashika": s.get("kashika"), "verified": "the lexicons' etymology (SKD 3.3.56)"}]
        rows += got or [{"affix": name, "kind": "kṛt", "sutra": None, "note": "no verified meaning row"}]
    if r["taddhita"]:
        nm = r["taddhita"]["name"]
        rows += GS.affix_meanings("taddhita", nm) or [{"affix": nm, "kind": "taddhita", "sutra": None, "note": "no verified meaning row"}]
    if r["lakara"] and r["kind"] == "tinanta":
        rows += GS.affix_meanings("lakara", r["lakara"])
    if r["kind"] == "tinanta":
        rows += GS.affix_meanings("prayoga", r["prayoga"] or "kartari")
    if r["vibhakti"] and not r["avyaya"]:
        rows += GS.affix_meanings("vibhakti", r["vibhakti"])
    return rows


def _decode(r: dict, eng: Engine) -> dict:
    rows = _affix_rows(r)
    extra = {x["sutra"] for x in rows if x.get("sutra")}
    out = {"steps": [], "affix_meanings": rows, "derivation": None}
    rule = r.get("rule")
    if r["source"] and r["source"].startswith("rule"):
        codes = list(rule.get("steps") or [])
        if rule.get("standard_id") or rule.get("same_form_as"):
            sid = rule.get("standard_id") or rule.get("same_form_as")
            base = r["_a"] if rule.get("same_form_as") else None
            d = eng.derive(base) if base else None
            if d:
                codes += [s["sutra"] for s in d.get("steps") or [] if _meaningful(s["sutra"], extra)]
            out["derivation"] = {"rule": rule["name"], "standard_form": rule.get("standard_form"), "of_analysis": sid,
                                 "note": "a rule reading: the engine does not derive this form; the steps are the rule's sūtras"}
        else:
            out["derivation"] = {"rule": rule["name"], "note": "a rule reading: the engine does not derive this form"}
        if r["source"] == "rule: karmakartṛ":
            codes = ["3.1.87"] + codes
        seen = []
        for c in codes:
            if c not in seen:
                seen.append(c)
        out["steps"] = [_sutra_view(c) for c in seen]
        return out
    d = eng.derive(r["_a"])
    if not d:
        out["derivation"] = {"error": "the engine returned no derivation"}
        return out
    steps = list(d.get("steps") or [])
    fm = d.get("final_member_derivation")
    if fm:
        steps = steps + list(fm.get("steps") or [])
    kept, last = [], None
    for s in steps:
        code = s.get("sutra") or ""
        if not _meaningful(code, extra) or code == last:
            continue
        last = code
        v = _sutra_view(code)
        v["result"] = s.get("result")
        kept.append(v)
    out["steps"] = kept
    # ac introduced by 3.3.56 erac (i/ī-final roots, bhāve and akartari kārake: pralaya, laya) means what that sūtra
    # says, not the agent of 3.1.134 pacādi, which shares its name
    if (r["krt"] or {}).get("name") == "ac" and any(s.get("sutra") == "3.3.56" for s in steps) and \
            not any(x.get("sutra") == "3.3.56" for x in rows):
        s356 = GS.sutra("3.3.56") or {}
        rows[:] = [x for x in rows if not (x.get("affix") == "ac" and x.get("sutra") == "3.1.134")] + [
            {"affix": "ac", "kind": "kṛt", "sutra": "3.3.56", "artha": "bhāve, akartari kārake (after i/ī-final roots)",
             "text": s356.get("text"), "kashika": s356.get("kashika"), "verified": "the derivation's own sūtra (3.3.56 erac)"}]
    out["derivation"] = {"analysis_id": r["id"], "matches": d.get("matches"), "steps_total": len(steps),
                         "steps_shown": len(kept), "engine": d.get("engine"),
                         **({"scope": d["scope"]} if d.get("scope") else {}),
                         **({"error": d["error"]} if d.get("error") else {}),
                         "omitted": "it-saṃjñā, sandhi and phonological steps (chapters 1, 6–8) are in the analysis store by id"}
    if r["krt"] and r["krt"]["name"] in ("śatṛ", "śānac") and r["vibhakti"] == "prathamā" \
            and any(s.get("sutra") == "3.2.124" for s in steps):
        out["route_note"] = ("the engine introduces the affix by 3.2.124, whose condition aprathamāsamānādhikaraṇe a "
                             "prathamā contradicts; 3.2.126 lakṣaṇahetvoḥ kriyāyāḥ licenses it")
    return out


def _meaning_forks(r: dict) -> list[dict]:
    out = []
    k = (r["krt"] or {}).get("name")
    if k in ("śatṛ", "śānac") and r["vibhakti"] == "prathamā":
        s = GS.sutra("3.2.126") or {}
        out.append({"kind": "meaning", "reading": "lakṣaṇa: the action marks the time of the main action ('while …')",
                    "warrant": "3.2.126 lakṣaṇahetvoḥ kriyāyāḥ; Kāśikā 'lakṣaṇe — śayānā bhuñjate yavanāḥ'",
                    "locus": (s.get("kashika") or {}).get("locus")})
        out.append({"kind": "meaning", "reading": "hetu: the action is the cause of the main action ('by …')",
                    "warrant": "3.2.126; Kāśikā 'hetau — arjayan vasati'; SK 'hariṃ paśyan mucyate'",
                    "locus": (s.get("sk") or {}).get("locus")})
    if k in KRTYA:
        for code, reading in (("3.4.70", "karmaṇi: 'to be …-ed'"), ("3.3.169", "arhe: 'worthy of being …-ed'"),
                              ("3.3.172", "śaki: 'able to be …-ed'")):
            s = GS.sutra(code) or {}
            out.append({"kind": "meaning", "reading": reading, "warrant": f"{code} {s.get('text')}",
                        "locus": (s.get("kashika") or {}).get("locus")})
    return out


def _root_choice(stem: str | None, options: list[dict], decided: str | None, nominal: bool) -> dict | None:
    """Which Dhātupāṭha entry is the root, and on what authority (lead 2026-11-11): every entry the engine derives the
    form from, each with its sources (engine; the lexicons that name it for the stem; a recorded decision). The main
    entry is 'stated' only where exactly one option has a source beyond the engine; else the choice is 'open' and the
    understanding call decides."""
    seen, opts = set(), []
    for o in options:
        if isinstance(o, dict) and o.get("dp") and o["dp"] not in seen:
            seen.add(o["dp"])
            opts.append(o)
    if not opts:
        return None
    lex = {dp: w for dp, w in _lexicon_roots(stem or "")} if nominal else {}
    out = []
    for o in opts:
        src = ["engine"]
        if o["dp"] in lex:
            src.append("lexicon:" + "+".join(w.split(" (")[0] for w in lex[o["dp"]]))
        if decided and o["dp"] == decided:
            src.append("decision (ROOT_DECISIONS)")
        out.append({"dp": o["dp"], "root": o.get("root") or _plain_dhatu(o.get("dhatu") or ""), "artha": o.get("artha"),
                    "source": src})
    if len(out) == 1:
        return {"status": "single", "options": out}
    stated = [x for x in out if len(x["source"]) > 1]
    if decided:
        return {"status": "decided", "main": decided, "options": out}
    # stated: one entry the lexicons name, or name with more witnesses than any other (viśiṣṭa: śiṣḷ by three works)
    wit = {x["dp"]: len(lex.get(x["dp"]) or ()) for x in out}
    top = max(wit.values())
    best = [x for x in out if wit[x["dp"]] == top and top > 0]
    if len(stated) == 1 or len(best) == 1:
        return {"status": "stated", "main": (stated[0] if len(stated) == 1 else best[0])["dp"], "options": out}
    return {"status": "open", "options": out,
            "why_open": ("the form derives from each of these entries and " +
                         ("no source names one of them" if not stated else "the lexicons name more than one") +
                         "; the Dhātuvṛttis' meanings decide, at the understanding call")}


def _public(r: dict) -> dict:
    a = {k: r[k] for k in ("id", "ids", "kind", "stem", "root", "vibhakti", "vacana", "linga", "lakara", "purusha",
                           "voice", "prayoga", "krt", "taddhita", "members", "avyaya", "pausal", "source", "derivable")}
    g = r.get("genders") or []
    a["linga"] = g[0] if len(g) == 1 else None
    if len(g) > 1:
        a["linga_options"] = g
        a["linga_note"] = "the form is the same in these genders; the noun's gender is the lexicon's, a modifier's its head's"
    if r.get("genders_dropped"):
        a["genders_excluded_by_agreement"] = r["genders_dropped"]
    if len(r["root_options"]) > 1:
        a["root_homonyms"] = [o for o in r["root_options"] if o is not r["root"]]
        a["root_note"] = ("the form derives from each of these Dhātupāṭha entries; "
                          + ("the entry is decided (root_decision)" if r.get("root_decision") else
                             "the entry (and so the root's meaning) is chosen at stage 2 from the Dhātuvṛttis"))
    if r.get("root_decision"):
        a["root_decision"] = r["root_decision"]
    rc = _root_choice(r["stem"], [r["root"]] + list(r["root_options"]) + [d.get("root") for d in r.get("derivations") or []],
                      (r.get("root_decision") or {}).get("chosen") if isinstance(r.get("root_decision"), dict) else None,
                      r["kind"] != "tinanta")
    if rc and rc["status"] != "single":
        a["root_choice"] = rc
    if r.get("affix_not_member"):
        a["affix_not_member"] = r["affix_not_member"]
    if r.get("root_status") or (r["kind"] != "tinanta" and not r["avyaya"] and r["stem"] not in CLOSED_STEMS):
        a["root_status"] = r.get("root_status") or ("underived" if not r["root"] else None)
    if r.get("root_unsupported"):
        ru = r["root_unsupported"]
        a["root_unsupported"] = {"root": (ru["root"] or {}).get("root"), "dp": (ru["root"] or {}).get("dp"),
                                 "krt": (ru.get("krt") or {}).get("name"), "why": ru["why"]}
    if r.get("enclitic"):
        a["enclitic"] = r["enclitic"]
    if r.get("derivations"):
        a["derivations"] = r["derivations"]
    if r.get("also_from"):
        a["also_from"] = r["also_from"]
    if r.get("rule"):
        a["rule"] = {k: v for k, v in r["rule"].items() if k != "steps"}
    return a


# ---------------------------------------------------------------- clause rules (government, coordination, lists)
# The clause unit is the half-verse (BORI '|'); words before an iti in it belong to the quoted clause and are
# exempt. A governor is a word every reading of which is a finite verb (a word with nominal readings too is not
# a governor). Each rule removes a reading only when its premises hold, records them on the word
# (`eliminated`), and leaves the word open otherwise.
COPULA = {"as", "bhū"}
TELLING = {"vac", "brū", "kath", "dā", "śaṃs", "khyā", "vad", "kīrt"}
# indeclinables that govern an accusative (2.3.2–5, 1.4.83–98 karmapravacanīya; the dhik/ubhayataḥ vārttika)
ACC_INDECL = ("anu", "prati", "pari", "abhi", "antarā", "antareṇa", "vinā", "dhik", "upari", "adhas", "adhaḥ", "samayā",
              "nikaṣā", "ubhayataḥ", "sarvataḥ", "abhitaḥ", "paritaḥ")
_GANA_RX = re.compile(r"(भ्वा|अदा|जुहो|ह्वा|दिवा|दि|स्वा|तुदा|तु|रुधा|रु|तना|तन|क्र्या|क्य्रा|चुरा|चु)[०ं]")
_SAK_RX = re.compile(r"(द्विक|सक|अक)[०ं]")
_GANA_NO = {"भ्वा": 1, "अदा": 2, "जुहो": 3, "ह्वा": 3, "दिवा": 4, "दि": 4, "स्वा": 5, "तुदा": 6, "तु": 6, "रुधा": 7, "रु": 7,
            "तना": 8, "तन": 8, "क्र्या": 9, "क्य्रा": 9, "चुरा": 10, "चु": 10}


def _build_root_transitivity() -> dict[str, str]:
    """root|gaṇa → 'sak' / 'ak' / 'sak ak': the sakarmaka (or dvikarmaka) and akarmaka marks of the Vācaspatya and
    Śabdakalpadruma root entries ('ज्ञा बोधे क्र्या० प्र० सक० अनिट्'; '(क्र्यां-परं-सकं-अनिट् ।)')."""
    import lexical as L
    out: dict[str, set] = {}

    def add(head: str, text: str) -> None:
        g = _GANA_RX.search(text)
        marks = {"ak" if m == "अक" else "sak" for m in _SAK_RX.findall(text)}
        if g and marks:
            r = L.iast(head)
            # a root is written without virāma (दृश = dṛś): both shapes are keys (adanta roots keep the a)
            for k in {r, r[:-1]} if re.search("[क-ह]$", head) else {r}:
                out.setdefault(f"{k}|{_GANA_NO[g.group(1)]}", set()).update(marks)
    for tw in L._dict("vcp")["text"].values():
        t = tw[0]
        toks = t.split()
        if len(toks) < 3 or toks[1] in _VCP_G or not _GANA_RX.search(t[:100]):
            continue
        add(toks[0], t[:100])
    for tw in L._dict("skd")["text"].values():
        t = tw[0]
        if "कविकल्पद्रुमः" not in t[:250]:
            continue
        m = re.search(r"\([^()]{0,40}?(?:भ्वा|अदा|जुहो|ह्वा|दि|स्वा|तु|रु|तन|क्र्या|चु)[^()]{0,60}\)", t[:450])
        if m:
            add(t.split(",")[0].strip(), m.group(0))
    return {k: " ".join(sorted(v, reverse=True)) for k, v in out.items()}


@lru_cache(maxsize=1)
def _root_transitivity() -> dict[str, str]:
    p = OUT_DIR / "root_transitivity.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    d = _build_root_transitivity()
    tmp = p.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)
    return d


def transitive(rt: dict | None) -> bool | None:
    """True when the lexicons mark the root (by its shape and gaṇa) sakarmaka only, False when akarmaka only,
    None when they do not say or say both."""
    if not rt:
        return None
    v = _root_transitivity().get(f"{_plain_root(rt)}|{rt.get('gana')}")
    return {"sak": True, "ak": False}.get(v or "")


def _half_of_token(iast_text: str) -> list[int]:
    out = []
    for h, half in enumerate(x for x in re.split(r"\|+", iast_text) if x.strip()):
        out += [h] * len([t for t in re.split(r"\s+", half.replace(";", " ")) if t])
    return out


def _all(w: dict, pred) -> bool:
    return bool(w["readings"]) and all(pred(r) for r in w["readings"])


def _is_verb_word(w: dict) -> bool:
    return _all(w, lambda r: r["kind"] == "tinanta")


def _nom(r: dict) -> bool:
    return r["kind"] != "tinanta" and not r["avyaya"] and r["vibhakti"] == "prathamā"


def _avy(w: dict, *keys: str) -> bool:
    return _all(w, lambda r: r["avyaya"]) and _nkey(w["pada"]) in {_nkey(k) for k in keys}


def _eliminate(w: dict, bad: list[dict], rule: str, premises: list[str]) -> bool:
    """Remove `bad` readings of w (never all of them) and record the elimination."""
    bad = [r for r in w["readings"] if any(r is b for b in bad)]
    if not bad or len(bad) == len(w["readings"]):
        return False
    for r in bad:
        for i in r["ids"]:
            w["disp"][i] = f"dropped: {rule}: " + "; ".join(premises)
        w["elims"].append({"rule": rule, "premises": premises, "rejected": describe(r)})
    w["readings"] = [r for r in w["readings"] if not any(r is b for b in bad)]
    return True


_CLAUSE_LINKS = {"ca", "vā", "atha", "tathā", "iti", "cet", "yadi", "yadā", "yathā", "yatra", "yataḥ", "tadā", "uta",
                 "athavā", "api"}


def _verb_or_nominal(hw: list[dict]) -> bool:
    """A word read both as a finite verb and as a nominal (pañca, tāta, vara): the verb reading goes only by rule
    (lead 2026-11-11), else both stay and the word is a fork.
    - clause.one-finite-verb: the half-verse already has its finite verb (a word read only as one) and no
      coordinator, relative or quotation that would open a second clause;
    - coordination.ca-like-items: the word stands before or after ca in a list whose decided member is a nominal of
      the case and number of the word's nominal reading — ca joins like items, not a verb with nouns."""
    changed = False
    for k, w in enumerate(hw):
        rs = w["readings"]
        vb = [r for r in rs if r["kind"] == "tinanta"]
        nm = [r for r in rs if r["kind"] != "tinanta" and not r["avyaya"]]
        if not vb or not nm:
            continue
        others = [x for x in hw if x is not w]
        fin = [x for x in others if _is_verb_word(x)]
        links = [x for x in others if _avy(x, *_CLAUSE_LINKS) or any((r["stem"] or "") == "yad" for r in x["readings"])]
        # the clause's verb is third person with its nominative subject expressed; the word's verb reading is first or
        # second person: one clause has one finite verb (tāta 6.40, beside kaś cid … gacchati)
        third = [x for x in fin if _all(x, lambda r: r["purusha"] == "prathama")
                 and any(_all(o, _nom) and o is not w for o in others)]
        vb12 = [r for r in vb if r["purusha"] in ("madhyama", "uttama")]
        if third and not links and vb12 and len(vb12) == len(vb):
            changed |= _eliminate(w, vb, "clause.one-finite-verb", [
                f"the half-verse has its finite verb {third[0]['pada']} (third person, its subject in the nominative)",
                "no coordinator, relative word or iti in it opens a second clause",
                f"{w['pada']}'s verb reading is first/second person; its nominal reading ({describe(nm[0])}) stays"])
            continue
        near_ca = any(_avy(x, "ca") for x in hw[max(0, k - 1):k + 2] if x is not w)
        if not near_ca:
            continue
        like = [x for x in others if x["readings"] and _decided(x) and _all(x, lambda r: r["kind"] != "tinanta"
                                                                             and not r["avyaya"])
                and any((x["readings"][0]["vibhakti"], x["readings"][0]["vacana"]) == (r["vibhakti"], r["vacana"]) for r in nm)]
        if like and not fin:
            changed |= _eliminate(w, vb, "coordination.ca-like-items", [
                f"{w['pada']} stands beside ca in a list with {like[0]['pada']} ({like[0]['readings'][0]['vibhakti']} "
                f"{like[0]['readings'][0]['vacana']})",
                "ca joins like items: a nominal of that case and number, not a finite verb",
                "the half-verse has no finite verb of its own"])
    return changed


def _clause_rules(words: list[dict]) -> bool:
    changed = False
    halves = sorted({w["half"] for w in words})
    for h in halves:
        hw = [w for w in words if w["half"] == h]
        changed |= _verb_or_nominal(hw)
        # G1 a clause governed by a first- or second-person verb: a nominative that cannot be that verb's subject
        # (asmad/yuṣmad, masculine in the Gītā) nor agree with it, where nothing else in the clause could take a
        # nominative, is not a nominative: the accusative of the same form remains
        verbs = [w for w in hw if _is_verb_word(w)]
        vr = [r for w in verbs for r in w["readings"]]
        third = any(r["kind"] == "tinanta" and r["purusha"] == "prathama" for w in hw for r in w["readings"])
        pred = any(_nom(r) and (r["krt"] or {}).get("name") in KRTYA | {"kta", "ktavatu"} for w in hw for r in w["readings"])
        copula = any(_plain_root(r["root"]) in COPULA and r["prayoga"] in ("kartari", None) for r in vr)
        if verbs and not third and not pred and not copula:
            iti = max([k for k, w in enumerate(hw) if _avy(w, "iti")], default=-1)
            names = ", ".join(f"{w['pada']} ({w['readings'][0]['purusha']})" for w in verbs)
            for k, w in enumerate(hw):
                if k <= iti:
                    continue
                noms = [r for r in w["readings"] if _nom(r) and r["stem"] not in PERSONAL and r.get("genders")
                        and "puṃliṅga" not in r["genders"]]
                if noms and any(r["vibhakti"] == "dvitīyā" for r in w["readings"]):
                    g = "/".join(sorted({x for r in noms for x in r["genders"]}))
                    changed |= _eliminate(w, noms, "government.person-verb", [
                        f"the clause (half-verse {h + 1}) is governed by {names}: first/second person, not the copula",
                        "no third-person verb, participle or kṛtya in the clause could take a nominative",
                        f"a {g} nominative can be neither the subject of that verb (asmad/yuṣmad, masculine) nor agree with it",
                        "no iti before the word closes a quotation"])
        # G1b a verbless half-verse whose nominative present participle (śatṛ/śānac, decided) qualifies the subject of
        # the verse's first/second-person verbs belongs to their clause: its nominatives are that subject's
        # appositions, so one of another number, or not masculine, is not a nominative (yuñjan madāśrayaḥ: not madāśri pl.)
        vw = [x for x in words if _is_verb_word(x)]
        allv = [r for x in vw for r in x["readings"]]
        if not verbs and allv and all(r["purusha"] in ("uttama", "madhyama") for r in allv) and len({r["vacana"] for r in allv}) == 1 \
                and not any(_plain_root(r["root"]) in COPULA for r in allv) \
                and not any(r["kind"] == "tinanta" and r["purusha"] == "prathama" for x in words for r in x["readings"]):
            num = allv[0]["vacana"]
            ptc = [x for x in hw if _all(x, lambda r: _nom(r) and (r["krt"] or {}).get("name") in ("śatṛ", "śānac")
                                            and r["vacana"] == num)]
            if ptc:
                for x in hw:
                    bad = [r for r in x["readings"] if _nom(r) and r["stem"] not in PERSONAL and (
                        r["vacana"] != num or (r.get("genders") and "puṃliṅga" not in r["genders"]))]
                    if bad:
                        changed |= _eliminate(x, bad, "government.participle-clause", [
                            f"half-verse {h + 1} has no finite verb; its nominative participle {ptc[0]['pada']} qualifies "
                            f"the subject of {', '.join(v['pada'] for v in vw)} ({allv[0]['purusha']}, {num})",
                            "the verse has no third-person verb: a nominative in this clause is that subject's apposition",
                            f"this reading is not masculine {num}"])
        # G2 an absolutive or infinitive of a root the lexicons mark sakarmaka takes the accusative of the neuter
        # nom./acc. form standing right before it (yaj jñātvā)
        for k, w in enumerate(hw[:-1]):
            nx = hw[k + 1]
            if not _all(nx, lambda r: (r["krt"] or {}).get("name") in ("ktvā", "lyap", "tumun")):
                continue
            if not all(transitive(r["root"]) for r in nx["readings"]):
                continue
            noms = [r for r in w["readings"] if _nom(r) and r.get("genders") == ["napuṃsakaliṅga"]]
            if noms and any(r["vibhakti"] == "dvitīyā" for r in w["readings"]):
                rt = nx["readings"][0]["root"] or {}
                changed |= _eliminate(w, noms, "government.absolutive-object", [
                    f"{nx['pada']} is the {(nx['readings'][0]['krt'] or {}).get('name')} of √{_plain_root(rt)} "
                    f"(gaṇa {rt.get('gana')}), which the Vācaspatya/Śabdakalpadruma mark sakarmaka",
                    f"{w['pada']} stands right before it, a neuter form that is nominative or accusative",
                    "the absolutive shares the main verb's agent (3.4.21 samānakartṛkayoḥ pūrvakāle): a neuter "
                    "word before it is its object, not its agent"])
        # G2b the absolutive's object is decided (G2) and the clause has no other governor (its finite verbs are
        # passive; no other absolutive, infinitive or active participle): another neuter nom./acc. word there is not an
        # accusative (yaj jñātvā … anyaj jñātavyam avaśiṣyate)
        objs = [k for k, w in enumerate(hw[:-1]) if any(e["rule"] == "government.absolutive-object" for e in w["elims"])]
        gov = [x for x in hw if any(r["kind"] == "tinanta" and r["prayoga"] not in ("karmaṇi", "bhāve", "karmakartari") for r in x["readings"])
               or any((r["krt"] or {}).get("name") in ("ktvā", "lyap", "tumun", "śatṛ", "śānac") for r in x["readings"])]
        if objs and gov and all(any(x is hw[k + 1] for k in objs) for x in gov) and any(_is_verb_word(x) for x in hw):
            for x in hw:
                if any(x is hw[k] for k in objs):
                    continue
                accs = [r for r in x["readings"] if r["vibhakti"] == "dvitīyā" and not r["avyaya"]]
                if accs and any(_nom(r) for r in x["readings"]):
                    changed |= _eliminate(x, accs, "government.object-filled", [
                        f"the only governors in half-verse {h + 1} are {', '.join(g['pada'] for g in gov)}, whose object is "
                        f"{', '.join(hw[k]['pada'] for k in objs)} (government.absolutive-object)",
                        "the clause's finite verbs are passive and take no object",
                        "an accusative reading has no other governor"])
        # G3 a nominative coordinated (ca/tathā/vā) with a decided singular nominative, both predicated of a singular
        # subject, is singular (prabhavaḥ pralayas tathā: prabhava, not prabhu pl.)
        sg_subject = any(_all(w, lambda r: _nom(r) and r["vacana"] == "ekavacana" and r["stem"] in PERSONAL) for w in hw) \
            or any(r["vacana"] == "ekavacana" for r in vr)
        plural_else = any(r["kind"] == "tinanta" and r["vacana"] != "ekavacana" for w in hw for r in w["readings"])
        for k, w in enumerate(hw):
            pl = [r for r in w["readings"] if _nom(r) and r["vacana"] == "bahuvacana"]
            if not pl or not any(_nom(r) and r["vacana"] == "ekavacana" for r in w["readings"]) or not sg_subject \
                    or plural_else:
                continue
            for j in (k - 1, k + 1):
                if not 0 <= j < len(hw) or not _all(hw[j], lambda r: _nom(r) and r["vacana"] == "ekavacana"):
                    continue
                if not any(_avy(hw[m], "ca", "tathā", "vā") for m in range(min(j, k), min(len(hw), max(j, k) + 3))):
                    continue
                changed |= _eliminate(w, pl, "coordination.number", [
                    f"{w['pada']} is coordinated with {hw[j]['pada']} (prathamā ekavacana, decided) by ca/tathā/vā",
                    "both are predicated of a singular subject in the clause (aham, or a singular verb)",
                    "no plural verb in the clause: coordinated predicates of one subject share its number"])
                break
        # G6 a relative clause (from a yad form to the end of the half-verse) whose only finite verbs are passive, with
        # no absolutive, infinitive, active participle or accusative-governing indeclinable in it: an accusative
        # reading there has no governor (yayedaṃ dhāryate jagat: idam, jagat are nominative)
        rel = next((k for k, w in enumerate(hw) if _all(w, lambda r: r["stem"] == "yad")), None)
        if rel is not None:
            span = hw[rel:]
            sv = [x for x in span if _is_verb_word(x)]
            if sv and all(r["prayoga"] in ("karmaṇi", "bhāve", "karmakartari") for x in sv for r in x["readings"]) \
                    and not any(r["kind"] == "tinanta" and r["prayoga"] not in ("karmaṇi", "bhāve", "karmakartari") for x in span for r in x["readings"]) \
                    and not any((r["krt"] or {}).get("name") in ("ktvā", "lyap", "tumun", "śatṛ", "śānac", "ktavatu")
                                for x in span for r in x["readings"]) \
                    and not any(_avy(x, *ACC_INDECL) for x in span):
                for x in span:
                    accs = [r for r in x["readings"] if r["vibhakti"] == "dvitīyā" and not r["avyaya"]]
                    if accs and any(_nom(r) for r in x["readings"]):
                        changed |= _eliminate(x, accs, "government.relative-clause-passive", [
                            f"the relative clause from {hw[rel]['pada']} to the end of half-verse {h + 1} has only the "
                            f"passive verb {', '.join(v['pada'] for v in sv)}",
                            "no absolutive, infinitive, active participle or accusative-governing indeclinable in it",
                            "a passive verb takes no accusative object: the accusative reading has no governor"])
        # G4 a list of nominatives closed by ca/iti: a member's finite-verb reading has no subject of its person and
        # number in the verse (outside the list), so it is not a verb (bhūmir āpo 'nalo vāyuḥ … eva ca)
        k = 0
        while k < len(hw):
            m = k
            while m < len(hw) and any(_nom(r) for r in hw[m]["readings"]):
                m += 1
            run = hw[k:m]
            after = [x for x in hw[m:m + 3] if not _avy(x, "eva")]
            if len(run) >= 3 and sum(_all(x, _nom) for x in run) >= 2 and after and _avy(after[0], "ca", "iti"):
                out_run = [x for x in words if all(x is not y for y in run)]
                for w in run:
                    bad = []
                    for r in w["readings"]:
                        if r["kind"] != "tinanta":
                            continue
                        if r["purusha"] == "uttama":
                            subj = any(_nom(x) and x["stem"] == "asmad" for o in out_run for x in o["readings"])
                        elif r["purusha"] == "madhyama":
                            subj = any(_nom(x) and x["stem"] == "yuṣmad" for o in out_run for x in o["readings"])
                        else:
                            subj = any(_nom(x) and x["vacana"] == r["vacana"] for o in out_run for x in o["readings"])
                        if not subj:
                            bad.append(r)
                    if bad:
                        changed |= _eliminate(w, bad, "list.verb-reading", [
                            f"{w['pada']} stands in a list of nominatives ({' '.join(x['pada'] for x in run)}) closed by "
                            f"{after[0]['pada']}",
                            "its finite-verb reading has no subject of its person and number in the verse outside the list"])
            k = max(m, k + 1)
    # G8 a compound no lexicon lists takes its last member's gender as a tatpuruṣa or dvandva (2.4.26 paravalliṅgaṃ
    # dvandvatatpuruṣayoḥ); a reading of another gender is a bahuvrīhi and needs a word of the verse of its case,
    # number and gender (or a verb's unexpressed subject) to qualify
    for w in words:
        bad = []
        sib = {_okey(r["stem"] or ""): r["members"] for r in w["readings"] if r["members"]}
        for r in w["readings"]:
            ms = r["members"] or sib.get(_okey(r["stem"] or "")) or []
            if len(ms) < 2 or lexicon_entry(r["stem"]) or not r.get("genders") or r["vibhakti"] == "sambodhana":
                continue
            lg = lexicon_gender(ms[-1])
            if not lg or (lexicon_entry(ms[-1]) or {}).get("adj"):
                continue
            other = [g for g in r["genders"] if g not in lg]
            if not other or any(_agrees(dict(r, genders=other), p) for p in _partners(words, w["i"])):
                continue
            if set(r["genders"]) & set(lg):          # the genders outside the last member's: only as a bahuvrīhi
                r["genders_dropped"] = (r.get("genders_dropped") or []) + other
                r["genders"] = [g for g in r["genders"] if g in lg]
                w["elims"].append({"rule": "compound.gender", "rejected": describe(dict(r, genders=other)), "premises": [
                    f"2.4.26: as a tatpuruṣa or dvandva {r['stem']} has the gender of {ms[-1]} ({'/'.join(lg)}); as a "
                    "bahuvrīhi of another gender no word of the verse agrees with it"]})
                continue
            bad.append(r)
        if bad:
            last = (bad[0]["members"] or sib.get(_okey(bad[0]["stem"] or "")))[-1]
            changed |= _eliminate(w, bad, "compound.gender", [
                f"{bad[0]['stem']} is in no lexicon; as a tatpuruṣa or dvandva it has the gender of its last member "
                f"{last} ({'/'.join(lexicon_gender(last))}) by 2.4.26",
                "as a bahuvrīhi of another gender it needs a word of its case, number and gender, and none in the verse agrees"])
    return changed


def _case_meaning(w: dict, words: list[dict]) -> dict | None:
    """The kāraka/case meaning the grammar fixes for the word's decided case, with its premises, or an open choice."""
    rs = w["readings"]
    if not rs or not all(r["kind"] != "tinanta" and not r["avyaya"] for r in rs):
        return None
    cases = {(r["vibhakti"], r["vacana"]) for r in rs}
    if len(cases) != 1:
        return None
    vib, vac = next(iter(cases))
    hw = [x for x in words if x["half"] == w["half"]]
    k = next(i for i, x in enumerate(hw) if x is w)
    if vib in ("ṣaṣṭhī", "saptamī") and vac == "bahuvacana":
        pick = [x for i, x in enumerate(hw[:-1]) if _all(x, lambda r: r["stem"] == "kim" and _nom(r))
                and _avy(hw[i + 1], "cit", "cid", "cin", "cana")] + \
               [x for x in hw if _all(x, lambda r: r["stem"] == "eka" and _nom(r))]
        nxt = hw[k + 1] if k + 1 < len(hw) else None
        dependent = nxt is not None and _all(nxt, lambda r: r["vibhakti"] in ("ṣaṣṭhī", "saptamī") and not r["avyaya"]
                                             and r["vacana"] == "bahuvacana")
        if pick and not dependent:
            s = GS.sutra("2.3.41") or {}
            return {"meaning": "nirdhāraṇa: the group one is picked out of", "sutra": "2.3.41", "text": s.get("text"),
                    "governor": {"i": pick[0]["i"], "pada": pick[0]["pada"]},
                    "premises": [f"{pick[0]['pada']} (one of a group) in the same clause",
                                 f"{w['pada']} is {vib} plural and no genitive/locative plural follows it that it depends on"]}
    if vib == "caturthī" and vac == "ekavacana" and any((r["krt"] or {}).get("name") in ("ktin", "ghañ", "lyuṭ", "ap", "aṅ", "a")
                                                         for r in rs) and any(_is_verb_word(x) for x in hw):
        gov = next(x for x in hw if _is_verb_word(x))
        return {"meaning": "tādarthya: the purpose of the action", "sutra": "2.3.13",
                "text": "caturthī sampradāne; vārttika 'tādarthye caturthī vaktavyā'",
                "governor": {"i": gov["i"], "pada": gov["pada"]},
                "premises": [f"{w['pada']} is the dative of an action noun", "a finite verb in the clause"]}
    if vib == "tṛtīyā":
        passive = [x for x in words if _is_verb_word(x) and all(r["prayoga"] == "karmaṇi" for r in x["readings"])]
        if passive:
            return {"open": [{"meaning": "kartṛ: the agent of the passive", "sutra": "2.3.18 + 1.4.54"},
                             {"meaning": "karaṇa: the means", "sutra": "2.3.18 + 1.4.42"}],
                    "governor": {"i": passive[0]["i"], "pada": passive[0]["pada"]},
                    "why_open": (f"with the passive {passive[0]['pada']} the instrumental is its agent or its means "
                                 "(2.3.18 kartṛkaraṇayos tṛtīyā covers both); the verse names no other agent, and which "
                                 "one it is is a judgement of meaning")}
    return None


# ---------------------------------------------------------------- compounds and formations
_PERSON_FIRST = {"mat", "mad", "tvat", "tvad", "asmat", "asmad", "yuṣmat", "yuṣmad", "tad", "tat", "etad", "etat", "yad", "yat"}


def _member_records(a: dict | None, members: list[str], eng: Engine | None = None) -> list[dict]:
    """Each member with its own root and affix, from the engine's analysis of the member stem, and its
    `derivation` (stem_derivation: engine, else the lexicon's stated derivation, else unknown)."""
    by = {}
    for m in (a or {}).get("members") or []:
        if isinstance(m, dict) and m.get("stem"):
            by[C.nfc(m["stem"])] = m
    out = []
    for m in members:
        d = by.get(C.nfc(m)) or {}
        sa = None if m in _PERSON_FIRST or m in CLOSED_STEMS or m in ("a", "an", "sa") else next(
            (x for x in d.get("stem_analyses") or [] if x.get("dhatu")
             and _nm(x.get("krt")) not in ROOT_NOUN_KRT | NAME_ONLY_KRT | set(KRT_UPAPADA)), None)
        rec = {"stem": m}
        if sa:
            r = _root(sa["dhatu"])
            rec["root"] = {k: r[k] for k in ("dhatu", "root", "gana_name", "dp", "artha", "upasargas") if r and r.get(k)}
            if _nm(sa.get("krt")):
                rec["krt"] = _nm(sa.get("krt"))
        lx = lexicon_entry(m)
        if lx:
            rec["lexicon_gender"] = lx["g"] or None
        elif m in ("a", "an"):
            rec["note"] = "nañ (2.2.6 nañ)"
        if eng is not None:
            rec["derivation"] = stem_derivation(m, eng)
            dr = rec["derivation"].get("root") if rec["derivation"].get("kind") in ("kṛt", "uṇādi") else None
            if rec.get("root") and (not dr or dr.get("dp") != rec["root"].get("dp")):
                # the member's root is the one its derivation (engine kṛt with a lexicon-named root, or a lexicon's
                # stated derivation) gives; the engine's surface match is kept aside
                rec["root_unsupported"] = {"root": rec.pop("root"), "krt": rec.pop("krt", None),
                                           "why": "no derivation of the member supports this root"}
            if dr and not rec.get("root"):
                rec["root"] = {k: v for k, v in dr.items() if v}
                if rec["derivation"].get("kind") == "kṛt":
                    rec["krt"] = rec["derivation"].get("affix")
        out.append(rec)
    return out


def _compound(rec: dict, w: dict, a: dict | None, eng_a: dict | None, eng: Engine | None = None) -> dict | None:
    """Compound type candidates from the members and the word's own case and gender. Settled where a rule fixes
    it (sa- 2.2.28; a dual of two nouns, dvandva 2.2.29; an aluk -aṃ upapada, 3.2.46 + 6.3.67; a word whose gender
    the last member's lexicon gender excludes is a bahuvrīhi, which takes its head's gender), else the open
    candidates with why_open."""
    ms = rec.get("members") or []
    if len(ms) < 2 or not a:
        return None
    first, last = ms[0], ms[-1]
    g = a.get("linga_options") or ([a["linga"]] if a.get("linga") else [])
    lg = lexicon_gender(last)
    cands, settled, basis = [], None, []
    if first == "sa":
        settled, basis = "bahuvrīhi", ["sa- (saha) + noun: 2.2.28 tena saheti tulyayoge"]
    elif a.get("vacana") == "dvivacana" and len(ms) == 2 and not any(
            (lexicon_entry(m) or {}).get("adj") for m in ms) and first not in _PERSON_FIRST:
        settled, basis = "dvandva (itaretara)", ["two nouns in the dual: 2.2.29 cārthe dvandvaḥ, 2.4.2 the dual of the pair"]
    elif re.search("[ṃm]$", first) or C.nfc(w.get("pada") or "").startswith(first[:-1] + "ṃ") and first.endswith("a"):
        settled, basis = "upapada-tatpuruṣa (aluk)", ["first member keeps -aṃ: 3.2.46 saṃjñāyāṃ bhṛtṛvṛjidhāri…, 6.3.67 mum"]
    elif lg and g and not set(g) & set(lg) and not (lexicon_entry(last) or {}).get("adj"):
        settled, basis = "bahuvrīhi", [f"the word is {'/'.join(g)}, the last member {last} is {'/'.join(lg)} in the lexicons: "
                                       "the compound takes another word's gender (2.2.24 anekam anyapadārthe)"]
    if not settled:
        if first in ("a", "an"):
            cands = ["nañ-tatpuruṣa (2.2.6)", "bahuvrīhi (nañ, 2.2.24)"]
        elif first in _PERSON_FIRST:
            cands = ["ṣaṣṭhī-tatpuruṣa (2.2.8)", "bahuvrīhi (2.2.24)"]
        elif first in ("sarva", "eka", "pūrva", "apara", "mahā", "mahat", "parama", "sat"):
            cands = ["karmadhāraya (2.1.49, 2.1.61)", "bahuvrīhi (2.2.24)"]
        elif any(r.get("krt") in ("kta", "ktavatu") for r in _member_records(eng_a, [last])) or (
                re.search("(?:ta|na)$", last) and ((lexicon_entry(last) or {}).get("adj") or not lexicon_entry(last))):
            cands = ["tatpuruṣa with a participle (2.1.24 dvitīyā, 2.1.32 tṛtīyā, 2.1.40 saptamī…)", "bahuvrīhi (2.2.24)"]
        else:
            cands = ["ṣaṣṭhī-tatpuruṣa (2.2.8)", "karmadhāraya (2.1.57)", "dvandva (2.2.29)", "bahuvrīhi (2.2.24)"]
    mrecs = _member_records(eng_a, ms, eng)
    out = {"members": mrecs}
    out["compound_type_candidates"] = _type_candidates(ms, mrecs, g, a.get("vacana"), eng, a.get("stem") or "", settled)
    live = [x for x in out["compound_type_candidates"] if "excluded" not in x]
    if not settled and len(live) == 1:
        settled = live[0]["type"]
        basis = [x["excluded"] for x in out["compound_type_candidates"] if "excluded" in x]
    if settled and not any(x["type"].split(" ")[0] == settled.split(" ")[0] for x in live):
        out["compound_type_candidates"].insert(0, {"type": settled, "sutra": re.search(r"\d\.\d\.\d+", " ".join(basis)).group(0)
                                                   if re.search(r"\d\.\d\.\d+", " ".join(basis)) else None,
                                                   "vigraha": None, "basis": basis})
    if settled:
        out.update(type=settled, basis=basis)
    else:
        out.update(type_candidates=cands, why_open=(
            "the members' cases are not written in a compound; each candidate's vigraha is grammatical, and the word's "
            "gender, number and agreement do not exclude any of them: the type is a judgement of meaning"))
    if not settled:
        out["type_candidates"] = [f"{x['type']} ({x['sutra'].split(' ')[0]})" for x in live]
    if len(ms) > 2:
        out["inner"] = {"members": ms[:-1], "type_candidates": ["dvandva (2.2.29)", "tatpuruṣa"],
                        "why_open": "the relation of the first members to each other is not written"}
    return out


# taddhita patterns code can read off a stem whose base a lexicon lists (the meaning sūtra from affix_meanings)
_TADDHITA = [("vat", "matup", "5.2.94 + 8.2.9"), ("mat", "matup", "5.2.94"), ("tara", "tarap", "5.3.57"),
             ("tama", "tamap", "5.3.55"), ("dhā", "dhā", "5.3.42"), ("thā", "thāl", "5.3.23"), ("tas", "tasi", "5.4.44"),
             ("vin", "vini", "5.2.121"), ("in", "ini", "5.2.115")]
_TADDHITA_BASE = {"itas": ("idam", "tasil", "5.3.7 + 5.3.3"), "yathā": ("yad", "thāl", "5.3.23"),
                  "tathā": ("tad", "thāl", "5.3.23"), "tapasvin": ("tapas", "vini", "5.2.102"),
                  "aṣṭadhā": ("aṣṭan", "dhā", "5.3.42")}


def _taddhita_of(stem: str) -> dict | None:
    """A taddhita read off a plain stem whose base a lexicon lists (bala-vat, buddhi-mat, para-tara, śaś-in ← śaśa,
    tattva-tas, tejas-vin), or one of the fixed formations of _TADDHITA_BASE."""
    st = C.nfc(stem or "")
    if st in _TADDHITA_BASE:
        b, aff, code = _TADDHITA_BASE[st]
        return {"base": b, "affix": aff, "sutra": code}
    for suf, aff, code in _TADDHITA:
        if not st.endswith(suf) or len(st) <= len(suf) + 1:
            continue
        if aff in ("tarap", "tamap") and lexicon_entry(st):
            continue                      # antara, uttama are words of their own
        b = st[:-len(suf)]
        for base in ([b + "a", b] if aff == "ini" else [b, b + "a"]):
            if lexicon_entry(base) and base not in ("a", "an"):
                return {"base": base, "affix": aff, "sutra": code}
    return None


_KNOWN_AFFIXES = {"ac", "ap", "aṅ", "aṇ", "ghañ", "gha", "ka", "kta", "ktin", "kvip", "lyuṭ", "yuc", "ṇvul", "tṛc", "ṇini",
                  "asun", "ṣṭran", "mi", "ṣivan", "un", "uṇ", "u", "nak", "ḍu", "ḍa", "itnuc", "ini", "vini", "matup",
                  "tarap", "tamap", "ḍhak", "ṭhak", "ṭhañ", "yat", "ṇyat", "kyap", "ṅīp", "ṅīṣ", "ṭāp", "ṇic", "khac", "khaś",
                  "mum", "na", "nan", "naṅ", "man", "manin", "tra", "ṣṭran", "kan", "aṇ", "iñ", "ṇya", "tal", "tva", "ḍīp"}


@lru_cache(maxsize=4096)
def _lexicon_etymology(stem: str) -> tuple:
    """The lexicons' own derivation of a stem (the lexical store's SKD and VCP etymology clauses and the Uṇādi
    vṛtti rows), each with the affixes and sūtras it names: ({source, text, locus, affixes, sutras}, ...)."""
    man = _lexical_manifest()
    e = man.get(C.nfc(stem or ""))
    if not e or not e.get("file"):
        return ()
    p = C.PIPE / "sources/lexical" / e["file"]
    if not p.is_file():
        return ()
    d = json.loads(p.read_text(encoding="utf-8"))
    out = []
    for x in d.get("derivations") or []:
        src = x.get("source") or ""
        if not (x.get("kind") == "etymology" and src in ("Śabdakalpadruma", "Vācaspatya") or src.startswith("Uṇādi")):
            continue
        t = x.get("text") or ""
        un = list(re.finditer(r"uṇā\S*\s*\|?\s*(\d)\s*\|\s*(\d{1,3})", t))
        rest = t
        for m in reversed(un):
            rest = rest[:m.start()] + " " + rest[m.end():]
        sutras = [f"{a}.{b}.{c}" for a, b, c in re.findall(r"\b([1-8])\s*\|\s*([1-4])\s*\|\s*(\d{1,3})\b", rest)]
        sutras += [f"Uṇ {m.group(1)}.{m.group(2)}" for m in un]
        if x.get("sutra"):
            sutras.append(x["sutra"])
        toks = re.findall(r"[a-zāīūṛṝḷṅñṭḍṇśṣṃḥ]+", re.sub(r"“[^”]*”", " ", t))
        affixes = []
        for tk in toks:
            tk = re.sub("^(?:iti|ity|pacādy|pacādi)", "", tk)
            if tk in _KNOWN_AFFIXES and tk not in affixes:
                affixes.append(tk)
        out.append({"source": src, "text": t[:300], "locus": x.get("locus"), "affixes": affixes,
                    "sutras": list(dict.fromkeys(sutras))})
    return tuple(out)


@lru_cache(maxsize=1)
def _lexical_manifest() -> dict:
    p = C.PIPE / "sources/lexical/manifest.json"
    return json.loads(p.read_text(encoding="utf-8")).get("lemmas", {}) if p.is_file() else {}


def _formation(a: dict | None, dec: dict | None) -> list[dict]:
    """How the word's stem is formed: the engine's or a rule's kṛt/taddhita with its sūtra, a taddhita read off
    the stem, and the lexicons' own etymology (SKD, VCP, Uṇādi) of the stem."""
    if not a or a.get("kind") == "tinanta" or a.get("stem") in CLOSED_STEMS or (
            a.get("avyaya") and not a.get("taddhita") and not _taddhita_of(a.get("stem") or "")):
        return []
    out = []
    rt = a.get("root") or {}
    if a.get("krt"):
        rows = [x for x in (dec or {}).get("affix_meanings") or [] if x.get("kind") == "kṛt" and x.get("sutra")]
        out.append({"kind": "kṛt", "root": {k: rt.get(k) for k in ("dhatu", "root", "dp", "artha", "upasargas") if rt.get(k)},
                    "affix": a["krt"].get("name"), "sutras": [x["sutra"] for x in rows] or None,
                    "by": "rule" if (a.get("source") or "").startswith("rule") else "engine"})
    tad = a.get("taddhita")
    if tad and tad.get("name"):
        out.append({"kind": "taddhita", "base": tad.get("base"), "affix": tad["name"],
                    "sutras": [tad["sutra"]] if tad.get("sutra") else
                    [x["sutra"] for x in GS.affix_meanings("taddhita", tad["name"]) if x.get("sutra")] or None,
                    "by": "rule" if (a.get("source") or "").startswith("rule") or tad.get("sutra") else "engine"})
    elif not a.get("krt") and not a.get("members"):
        t = _taddhita_of(a.get("stem") or "")
        if t:
            out.append({"kind": "taddhita", "base": t["base"], "affix": t["affix"], "sutras": [t["sutra"]],
                        "by": "stem pattern; base listed in the lexicons"})
    for e in _lexicon_etymology(a.get("stem") or ""):
        if e["affixes"] or e["sutras"]:          # a clause that names an affix or a sūtra (not a bare root list)
            out.append({"kind": "lexicon etymology", **e})
    return out


# ---------------------------------------------------------------- derivations (DESIGN §2.1 follow-up, 2026-11-11)
# Every noun and every compound member: how its stem is formed, by whom it is stated, and with which sūtras.
#   derivation = {kind: kṛt|taddhita|uṇādi|samāsa|none|unknown, base, root {dp, root, artha, upasargas} | None,
#                 affix, sutras [{id, text}], meaning_sutra [{id, text, artha}], source: engine | rule | lexicon:<work>
#                 | unknown, agrees? [lexicon:<work>], base_derivation?, alternatives? [derivation], lexicon_other?
#                 [{source, affixes, roots, text}], note?}
# Order of evidence: the engine (Vidyut through the kit) where it derives the stem exactly (`_stem_of_args` gives the
# stem; the prakriyā's own steps give the sūtras); else the derivation a Sanskrit lexicon states (SKD, VCP, the Uṇādi
# vṛtti: root, affix and any sūtra it names); else unknown. A noun's root is one a lexicon names (`_lexicon_roots`,
# the lead's rule); a verbal kṛt (participle, kṛtya, absolutive) is its root's. Nothing is read from a commentary.

_NAN = {"a", "an"}
_CLOSED_NONE = {"a": "nañ (2.2.6 nañ; na → a 6.3.73 nalopo nañaḥ)", "an": "nañ (2.2.6 nañ; an before a vowel 6.3.74 tasmān nuḍ aci)",
                "sa": "saha → sa before the final member (6.3.82 vopasarjanasya)",
                "mat": "asmad, mad before a final member (7.2.98 pratyayottarapadayoś ca)",
                "mad": "asmad, mad before a final member (7.2.98 pratyayottarapadayoś ca)",
                "tvat": "yuṣmad, tvad before a final member (7.2.98 pratyayottarapadayoś ca)",
                "tvad": "yuṣmad, tvad before a final member (7.2.98 pratyayottarapadayoś ca)"}
# Uṇādi affixes (Uṇādisūtra; 3.3.1 uṇādayo bahulam) that the engine's kṛt list lacks
_UNADI_AFFIXES = {"asun", "ran", "rak", "un", "uṇ", "u", "ḍu", "nak", "itnuc", "ṣivan", "mi", "ni", "kvan", "kan",
                  "ḍi", "ḍau", "sa", "kru", "tu", "tun", "atac", "aṭan", "kvun", "ūṅ", "īran", "ūran", "ac", "manin",
                  "man", "ṣṭran", "tra", "kmin", "ini", "ka", "ukan", "ruk", "illac", "san", "isi", "isin", "ku"}
# taddhita meaning sections (adhikāra sūtras) an introducing sūtra may fall in: (from, to, the adhikāra)
_TADDHITA_ADHIKARA = [((4, 1, 92), (4, 1, 178), "4.1.92"), ((4, 3, 120), (4, 3, 168), "4.3.120"),
                      ((5, 1, 119), (5, 1, 136), "5.1.119"), ((5, 3, 1), (5, 3, 26), "5.3.1"),
                      ((5, 3, 55), (5, 3, 64), "5.3.55")]
# compound-type statements in the lexicons' etymology lines (VCP/SKD abbreviations and vigrahas)
_LEX_TYPE = [(r"na0\s*ta0|nañtatpuruṣa|nañsamāsa", "nañ-tatpuruṣa"), (r"ba0\s*vrī0|bahuvrīhi", "bahuvrīhi"),
             (r"ṣa0\s*ta0|ṣaṣṭhītatpuruṣa", "ṣaṣṭhī-tatpuruṣa"), (r"sa0\s*ta0|saptamītatpuruṣa", "saptamī-tatpuruṣa"),
             (r"tṛ0\s*ta0|tṛtīyātatpuruṣa", "tṛtīyā-tatpuruṣa"), (r"dvi0\s*ta0|dvitīyātatpuruṣa", "dvitīyā-tatpuruṣa"),
             (r"ca0\s*ta0|caturthītatpuruṣa", "caturthī-tatpuruṣa"), (r"pa0\s*ta0|pañcamītatpuruṣa", "pañcamī-tatpuruṣa"),
             (r"karma0|karmadhāraya", "karmadhāraya"), (r"dva0|dvandva", "dvandva"), (r"avyayī0|avyayībhāva", "avyayībhāva"),
             (r"upa0\s*sa0|upapadasamāsa", "upapada-tatpuruṣa"), (r"prā0\s*sa0|prādisamāsa|prāditatpuruṣa", "prādi-tatpuruṣa"),
             (r"\byasy(?:a|e|ā|o)|\byasmin|\byena\b|\byeneti|\byasmāt|\byatra\b", "bahuvrīhi")]
# affixes the lexicons write only after '+' or '--' (too short to read off a bare token)
_SHORT_AFFIXES = {"ra", "ku", "ka", "u", "a", "ni", "mi", "tu", "man", "na", "ya", "in", "ha", "tra", "sa"}


def _slp(s: str) -> str:
    from indic_transliteration import sanscript as sc
    return sc.transliterate(C.nfc(s or ""), sc.IAST, sc.SLP1)


def _from_slp(s: str) -> str:
    from indic_transliteration import sanscript as sc
    return C.nfc(sc.transliterate(s or "", sc.SLP1, sc.IAST))


def _sid(code: str) -> dict:
    """{id, text} of a sūtra (Aṣṭādhyāyī from the sūtra index; an Uṇādi sūtra from the Uṇādi text)."""
    if code.startswith("Uṇ"):
        return {"id": code, "text": _unadi_text(code)}
    return {"id": code, "text": (GS.sutra(code) or {}).get("text")}


@lru_cache(maxsize=1)
def _unadi_rows() -> list[tuple]:
    """(pāda, number, sūtra text IAST, vṛtti IAST, line) of the Uṇādisūtra with vṛtti (prakriya primary source;
    lines from 770 on are a modern Uṇādikoṣa and are not read)."""
    p = C.PRAKRIYA / "sources/primary/panini/unadi/unadi_wikisource_clean.txt"
    if not p.is_file():
        return []
    out = []
    dd = str.maketrans("०१२३४५६७८९", "0123456789")
    for ln, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if ln >= 770:
            break
        m = re.match(r"^([०-९]+)-([०-९]+)\s+(.*?)॥(.*)$", line.strip())
        if m:
            out.append((int(m.group(1).translate(dd)), int(m.group(2).translate(dd)), GS.iast(m.group(3)).strip(),
                        GS.iast(m.group(4)).strip(), ln))
    return out


def _unadi_text(code: str) -> str | None:
    m = re.match(r"Uṇ (\d)\.(\d+)", code)
    return next((t for p, n, t, _, _ in _unadi_rows() if m and (p, n) == (int(m.group(1)), int(m.group(2)))), None)


def _unadi_general(pada: int, affix: str) -> str | None:
    """The Uṇādi pāda's general sūtra for `affix` (sarvadhātubhyaḥ <affix>), when the lexicon cites only the pāda."""
    for p, n, t, _, _ in _unadi_rows():
        tt = t.replace("'", "").replace("’", "")
        if p == pada and tt.startswith("sarvadhātubhyo") and tt.rstrip(" |").endswith(affix.lstrip("a")):
            return f"Uṇ {p}.{n}"
    return None


@lru_cache(maxsize=8192)
def _lexicon_lines(stem: str) -> tuple:
    """Every etymology line the lexical store holds for the stem (SKD, VCP, the Uṇādi vṛtti), with the affixes,
    sūtras and root tokens it names: ({source, text, locus, affixes, sutras, tokens, unadi_pada}, ...)."""
    e = _lexical_manifest().get(C.nfc(stem or ""))
    if not e or not e.get("file"):
        return ()
    p = C.PIPE / "sources/lexical" / e["file"]
    if not p.is_file():
        return ()
    d = json.loads(p.read_text(encoding="utf-8"))
    known = _KNOWN_AFFIXES | _UNADI_AFFIXES | _SHORT_AFFIXES | set(GS._affix_table().get("krt") or {}) | \
        set(GS._affix_table().get("taddhita") or {})
    out = []
    for x in d.get("derivations") or []:
        src = x.get("source") or ""
        if not (x.get("kind") == "etymology" and src in ("Śabdakalpadruma", "Vācaspatya") or src.startswith("Uṇādi")):
            continue
        t = C.nfc(x.get("text") or "")
        up = re.search(r"uṇā\S*\s*\|?\s*(\d)\b", t)
        sutras = [f"{a}.{b}.{c}" for a, b, c in re.findall(r"\b([1-8])\s*\|\s*([1-4])\s*\|\s*(\d{1,3})\b", t)]
        if x.get("sutra"):
            sutras.append(x["sutra"])
        toks = [re.sub("^(?:iti|ity|pacādy|pacādi)", "", tk) for tk in
                re.findall(r"[a-zāīūṛṝḷṅñṭḍṇśṣṃḥ0]+", re.sub(r"“[^”]*”", " ", t))]
        affixes = []
        for tk in toks:
            c = re.sub("[ḥṃ]$", "", tk)
            for c in (tk, c):
                if c in known and c not in _SHORT_AFFIXES and c not in affixes:
                    affixes.append(c)
                    break
        for c in re.findall(r"(?:\+|--)\s*([a-zāīūṛṝḷṅñṭḍṇśṣṃḥ]+)", t):      # a short name only where written as an affix
            c = re.sub("[ḥṃ]$", "", c)
            if c in known and c not in affixes:
                affixes.append(c)
        out.append({"source": src, "text": t[:300], "locus": x.get("locus"), "affixes": affixes,
                    "sutras": list(dict.fromkeys(sutras)), "tokens": toks,
                    "unadi_pada": int(up.group(1)) if up else None})
    return tuple(out)


def _work(src: str) -> str:
    return "lexicon:" + ("Uṇādisūtra" if src.startswith("Uṇādi") else src)


@lru_cache(maxsize=4096)
def _root_by_dp(dp: str) -> dict | None:
    p = C.PIPE / "sources/lexical/roots" / f"{dp}.json"
    if not p.is_file():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))["dhatupatha"]
    up = d.get("aupadesika") or ""
    return {"dp": dp, "root": _plain_dhatu(up), "dhatu": up, "artha": d.get("artha")}


def _root_view(rt: dict | None) -> dict | None:
    if not rt or not (rt.get("dp") or rt.get("root")):
        return None
    out = {"dp": rt.get("dp"), "root": rt.get("root") or _plain_dhatu(rt.get("dhatu") or ""), "artha": rt.get("artha")}
    if rt.get("upasargas"):
        out["upasargas"] = list(rt["upasargas"])
    if rt.get("sanadi"):
        out["sanadi"] = list(rt["sanadi"])
    return out


def _lexicon_root_dps(stem: str, src: str | None = None, line: dict | None = None) -> list[str]:
    """The Dhātupāṭha entries the lexicons name as the stem's root: those the line itself names (its root token,
    'man', 'graha', 'śiṣa'), else the best-witnessed of the lexical store's candidates (of `src` when given)."""
    cands = list(_lexicon_roots(stem))
    if src:
        own = [c for c in cands if any(w.startswith(src) for w in c[1])]
        cands = own or cands
    if line:
        named = []
        for dp, w in cands:
            r = _root_by_dp(dp) or {}
            up = C.nfc(r.get("dhatu") or "").replace("~", "").replace("̐", "")
            plain = r.get("root") or ""
            forms = {up, re.sub("n(?=[kgh])", "ṅ", up), plain, plain + "a", plain + "i"}
            if re.search("i~?$", C.nfc(r.get("dhatu") or "").replace("̐", "~")) and plain:     # idit: num (7.1.58)
                nasal = {"k": "ṅ", "g": "ṅ", "c": "ñ", "j": "ñ", "ṭ": "ṇ", "ḍ": "ṇ", "t": "n", "d": "n", "p": "m", "b": "m"}
                m = re.match(r"^(.*?)([kgcjṭḍtdpb]h?)$", plain)
                if m:
                    nu = m.group(1) + nasal[m.group(2)[0]] + m.group(2)
                    forms |= {nu, nu + "a", nu + "i"}
            toks = set(line.get("tokens") or [])
            toks |= {re.sub("(?:er|eḥ)$", "i", t) for t in toks} | {re.sub("(?:or|oḥ)$", "u", t) for t in toks}
            if toks & forms:
                named.append((dp, w))
        if named:
            cands = named
    if not cands:
        return []
    top = max(len(w) for _, w in cands)
    return [dp for dp, w in cands if len(w) == top]


def _type_statements(stem: str) -> list[tuple[str, str]]:
    """(compound type, lexicon:<work>) the lexicons' etymology lines of the whole compound state."""
    out = []
    for ln in _lexicon_lines(stem):
        for rx, typ in _LEX_TYPE:
            if re.search(rx, ln["text"]) and (typ, _work(ln["source"])) not in out:
                out.append((typ, _work(ln["source"])))
                break
    return out


def _intro_range(code: str, kind: str) -> bool:
    t = _code_tuple(code)
    if not t:
        return False
    return (3, 1, 91) <= t <= (3, 4, 117) if kind == "kṛt" else (4, 1, 76) <= t <= (5, 4, 160)


def _stem_steps(eng: Engine, prati: dict, target: str, kind: str, affix: str | None = None) -> dict | None:
    """The engine's derivation of the prātipadika `prati` (kit argument dict): None unless the engine derives
    exactly `target`; else {intro, sutras, varttikas}: the sūtra that introduces the affix and every later sūtra that
    changes the stem (chapter 1 saṃjñās, it-lopa and the case ending's own steps left out)."""
    pj = json.dumps(prati, sort_keys=True, ensure_ascii=False)
    got = eng.kit("_stem_of_args", pj)
    if not got or C.nfc(got) != _slp(target):
        return None
    d = None
    for linga in ("Pum", "Napumsaka", "Stri"):
        a = {"id": "stem-" + _hash([pj, linga]), "kind": "subanta", "pausal": target, "source": "stem derivation",
             "engine": {"pada_type": "subanta", "pratipadika": prati, "linga": linga, "vibhakti": "Prathama", "vacana": "Eka"}}
        d = eng.derive(a)
        if d and d.get("steps"):
            break
    if not d or not d.get("steps"):
        return {"intro": None, "sutras": [], "note": "the engine derives the stem but returned no steps"}
    # the stem is complete at the first step after the affix where some leading run of terms spells it (the
    # case ending, added by 4.1.2, follows); every step before that which changes the form is the stem's
    prev_terms, out, intro, first_add, done, sup = [], [], None, None, False, False
    tgt = C.nfc(target)
    for s in d["steps"]:
        code, src = s.get("sutra") or "", str(s.get("source") or "")
        terms = [C.nfc(t) for t in (s.get("result") or "").replace("m̐", "").split(" + ") if t]
        if code == "4.1.2":
            sup = True
            prev_terms = terms
            continue
        # after the case ending is added a step counts only where it changes the stem (a change of the ending
        # alone, 8.2.66 s → ru, is the ending's)
        changed = (len(terms) != len(prev_terms) or "".join(terms[:-1]) != "".join(prev_terms[:-1])) if sup else \
            "".join(terms) != "".join(prev_terms)
        ok_src = "aṣṭādhyāyī" in src or "rttik" in src
        t = _code_tuple(code)
        if changed and ok_src and t and t[0] >= 2:
            if _intro_range(code, kind):
                if intro is None and affix and C.nfc(affix) in terms:
                    intro = code
                if first_add is None and len(terms) > len(prev_terms):
                    first_add = code
            if code not in out:
                out.append(code)
        prev_terms = terms
        if (intro or first_add) and any("".join(terms[:k]) == tgt for k in range(1, len(terms) + 1)):
            done = True
            break
    intro = intro or first_add or next((c for c in out if _intro_range(c, kind)), None)
    res = {"intro": intro, "sutras": out}
    if not done:
        res["note"] = "the steps after the stem's last visible change are not separated from the case ending's"
    return res


def _meaning_rows(kind: str, affix: str | None, intro: str | None) -> list[dict]:
    """The meaning sūtra of the affix as the derivation introduced it: the introducing sūtra's own row where the
    affix table has it; a taddhita's adhikāra section (4.1.92 tasyāpatyam …) where the introducing sūtra lies in one;
    else every row of the affix (the meaning is then open among them)."""
    rows = GS.affix_meanings("krt" if kind in ("kṛt", "uṇādi") else "taddhita", affix) if affix else []
    if intro:
        own = [r for r in rows if r.get("sutra") == intro]
        if own:
            rows = own + [r for r in rows if r.get("sutra") != intro]
        elif kind == "taddhita":
            t = _code_tuple(intro)
            adh = next((a for lo, hi, a in _TADDHITA_ADHIKARA if t and lo <= t <= hi), None)
            if adh:
                s = GS.sutra(adh) or {}
                sel = GS.sutra(intro) or {}
                return [{"id": intro, "text": sel.get("text"), "artha": "the introducing sūtra's own condition"},
                        {"id": adh, "text": s.get("text"), "artha": "the adhikāra the sūtra stands under"}]
            s = GS.sutra(intro) or {}
            return [{"id": intro, "text": s.get("text"), "artha": "the introducing sūtra itself"}]
        elif intro == "3.3.56":
            s = GS.sutra("3.3.56") or {}
            return [{"id": "3.3.56", "text": s.get("text"), "artha": "bhāve, akartari kārake (3.3.18–19 run on)"}]
    return [{"id": r["sutra"], "text": r.get("text"), "artha": r.get("artha")} for r in rows if r.get("sutra")]


def _varttikas(code: str | None) -> list[str]:
    s = GS.sutra(code or "") or {}
    return [v.strip(" |") for v in s.get("varttikas") or []]


def _krt_engine_name(name: str) -> str:
    return _slp(name)


def _engine_krt(eng: Engine, stem: str) -> list[dict]:
    """The engine's kṛt derivations of the stem (kosha kṛdantas, else the kit's kṛt search): [{prati, root, affix}]."""
    out = []
    for r in eng.kit("stem_analyses", _slp(stem)) or []:
        if r.get("kind") == "krdanta" and r.get("krt") and r.get("dhatu"):
            out.append({"prati": r["engine"]["pratipadika"], "root": _root(r["dhatu"]), "affix": _nm(r["krt"])})
    if not out:
        for p in eng.kit("_krdanta_stem_args", _slp(stem)) or []:
            dv = eng.kit("_dhatu_view", p["dhatu"], p.get("artha_sa"))
            out.append({"prati": p, "root": _root(dv), "affix": _from_slp(p["krt"].rstrip("_"))})
    seen, uniq = set(), []
    for x in out:
        k = ((x["root"] or {}).get("dp"), tuple((x["root"] or {}).get("upasargas") or []),
             tuple((x["root"] or {}).get("sanadi") or []), x["affix"])
        if k not in seen and x["root"]:
            seen.add(k)
            uniq.append(x)
    return uniq


def _base_candidates(stem: str, line: dict) -> list[str]:
    """Bases a taddhita line may name: its own tokens (case ending removed: bahuḥ → bahu) and the stem with the
    affix's shape and the first syllable's vṛddhi undone (pārtha → pṛthā) where a line token begins with it."""
    toks = [t for t in line.get("tokens") or [] if len(t) > 1 and "0" not in t]
    out = []
    for t in toks:
        for b in (t, re.sub("[ḥṃm]$", "", t)):
            if len(b) > 1 and b != C.nfc(stem) and lexicon_entry(b) and b not in out:
                out.append(b)
    pres = {C.nfc(stem)[:-k] for k in range(1, 4) if len(stem) > k + 1}
    undone = set()
    for pre in pres:
        undone.add(pre)
        m = re.match(r"^([^aāiīuūṛṝeo]*)(ār|ai|au|ā)(.*)$", pre)
        if m:
            for rep in {"ā": ["a"], "ai": ["i", "e"], "au": ["u", "o"], "ār": ["ṛ"]}[m.group(2)]:
                undone.add(m.group(1) + rep + m.group(3))
    guesses = []
    for pre in undone:
        for v in ("", "a", "ā", "i", "ī", "u", "ū"):
            b = pre + v
            if len(b) > 1 and b != C.nfc(stem) and any(t.startswith(b) for t in toks) and lexicon_entry(b):
                guesses.append(b)
    return sorted(set(guesses), key=lambda b: -len(b)) + [b for b in out if b not in guesses]


# the taddhitas that make vṛddhi of the first vowel (7.2.117–118) and the shape each adds after the base
_VRDDHI_TADDHITA = [("aṇ", "a"), ("añ", "a"), ("iñ", "i"), ("ḍhak", "eya"), ("ḍhañ", "eya"), ("yañ", "ya"), ("ṇya", "ya"),
                    ("ṣyañ", "ya"), ("ṭhak", "ika"), ("ṭhañ", "ika")]


def _vrddhi_taddhita_search(eng: Engine, stem: str) -> list[tuple]:
    """(base, affix, steps) for each vṛddhi taddhita the engine derives to exactly `stem` on a base the lexicons
    list: the first vowel's vṛddhi undone (ā → a, ai → i/e, au → u/o, ār → ṛ; an ā may be the base's own), the
    affix's shape removed, a final av/āv read as u/ū (6.4.146 orguṇaḥ)."""
    st = C.nfc(stem)
    m = re.match(r"^([^aāiīuūṛṝeo]*)(ār|ai|au|ā)(.*)$", st)
    if not m:
        return []
    firsts = {"ār": ["ṛ"], "ai": ["i", "e"], "au": ["u", "o"], "ā": ["a", "ā"]}[m.group(2)]
    out, seen = [], set()
    for aff, tail in _VRDDHI_TADDHITA:
        if not st.endswith(tail) or len(st) - len(tail) < 2:
            continue
        for f in firsts:
            pre = m.group(1) + f + m.group(3)[:len(m.group(3)) - len(tail)] if len(m.group(3)) >= len(tail) else None
            if not pre:
                continue
            bases = {pre + v for v in ("", "a", "ā", "i", "ī", "u", "ū")}
            if pre.endswith("av"):
                bases |= {pre[:-2] + "u", pre[:-2] + "ū"}
            for b in sorted(bases, key=len, reverse=True):
                if (b, aff) in seen or b == st or len(b) < 2 or not lexicon_entry(b):
                    continue
                seen.add((b, aff))
                got = _engine_taddhita(eng, st, b, aff)
                if got:
                    out.append((b, aff, got))
    return out


def _engine_taddhita(eng: Engine, stem: str, base: str, affix: str) -> dict | None:
    """The engine's derivation of `stem` as taddhita `affix` on `base` (base as a plain stem, then as a ṭāp/ṅīp
    feminine), or None."""
    for nyap in (False, True):
        if nyap and base[-1:] not in "āī":
            continue
        prati = {"type": "taddhitanta", "taddhita": _slp(affix),
                 "base": {"type": "basic", "text": _slp(base), "is_avyaya": False, "is_nyap": nyap}}
        st = _stem_steps(eng, prati, stem, "taddhita", affix)
        if st:
            return st
    return None


def _drv(kind: str, *, base=None, root=None, affix=None, sutras=(), meaning=(), source="unknown", **extra) -> dict:
    d = {"kind": kind, "base": base, "root": _root_view(root) if isinstance(root, dict) else root, "affix": affix,
         "sutras": [_sid(c) for c in dict.fromkeys(sutras) if c], "meaning_sutra": list(meaning), "source": source}
    d.update({k: v for k, v in extra.items() if v not in (None, [], {})})
    return d


def _agreeing_lines(stem: str, affix: str | None) -> list[str]:
    return list(dict.fromkeys(_work(l["source"]) for l in _lexicon_lines(stem) if affix and affix in l["affixes"]))


def _other_lines(stem: str, used: set) -> list[dict]:
    """The lexicons' derivations of the stem that the chosen one does not cover (another affix or root): shown, not
    chosen (tattva: √tan + kvip beside tad + tva)."""
    out = []
    for l in _lexicon_lines(stem):
        aff = [a for a in l["affixes"] if a not in used]
        if not aff:
            continue
        dps = _lexicon_root_dps(stem, l["source"], l)
        out.append({"source": _work(l["source"]), "affixes": aff, "roots": dps, "text": l["text"][:120]})
    return out


_DERIV_CACHE: dict = {}


def stem_derivation(stem: str, eng: Engine | None, depth: int = 0) -> dict:
    """How a nominal stem is formed (a compound member, or a word whose reading names no affix). See the section
    comment for the order of evidence; a stem nothing derives is {kind: unknown, source: unknown}."""
    st = C.nfc(stem or "")
    key = (st, depth)
    if key in _DERIV_CACHE:
        return _DERIV_CACHE[key]
    _DERIV_CACHE[key] = d = _stem_derivation(st, eng, depth)
    return d


def _stem_derivation(st: str, eng: Engine | None, depth: int) -> dict:
    if st == "mahā" and depth < 3:
        d = dict(stem_derivation("mahat", eng, depth + 1))
        d["note"] = ("mahā is mahat as the first member of a compound whose members agree (6.3.46 ān mahataḥ "
                     "samānādhikaraṇajātīyayoḥ); the derivation is mahat's")
        d["base"] = d.get("base")
        d["of"] = "mahat"
        return d
    if st in _TADDHITA_BASE:
        b, aff, code = _TADDHITA_BASE[st]
        return _drv("taddhita", base=b, affix=aff, sutras=[c for c in re.findall(r"\d\.\d\.\d+", code)],
                    meaning=_meaning_rows("taddhita", aff, code.split(" ")[0]), source="rule",
                    note="a fixed formation of the grammar (the engine is not asked)")
    if st in _CLOSED_NONE:
        return _drv("none", source="rule", note=_CLOSED_NONE[st])
    if st in CLOSED_STEMS or st in NIPATA or st in FUNC or st in NUMERALS and not lexicon_entry(st):
        return _drv("none", source="rule", note="a pronoun, numeral or particle (sarvādi 1.1.27, cādi 1.4.57): no affix forms it")
    if st in PREFIX_MEMBERS:
        return _drv("none", source="rule", note="an upasarga / prādi (1.4.58–59)")
    lines = _lexicon_lines(st)
    lex_aff = {a for l in lines for a in l["affixes"]}
    # 1. a taddhita a lexicon states, verified by the engine (manu + yat 4.1.161, pṛthā + aṇ 4.1.112, bahu + īyasun)
    if eng is not None:
        for l in lines:
            for aff in l["affixes"]:
                if aff not in (GS._affix_table().get("taddhita") or {}) and aff not in ("aṇ", "añ", "iñ", "ḍhak", "yat", "ya",
                                                                                         "ṭhak", "ṭhañ", "tva", "tal", "ṣyañ"):
                    continue
                for b in _base_candidates(st, l)[:6]:
                    got = _engine_taddhita(eng, st, b, aff)
                    if got:
                        return _drv("taddhita", base=b, affix=aff, sutras=got["sutras"],
                                    meaning=_meaning_rows("taddhita", aff, got["intro"]), source="engine",
                                    agrees=_agreeing_lines(st, aff), intro=got["intro"],
                                    varttikas=_varttikas(got["intro"]),
                                    base_derivation=_short(stem_derivation(b, eng, depth + 1)) if depth < 2 else None,
                                    lexicon_other=_other_lines(st, {aff}), note=got.get("note"))
    # 2. the engine's kṛt derivations, a noun's root only where a lexicon names it, the lexicon's affix preferred
    if eng is not None:
        ks = _engine_krt(eng, st)
        dps = set(_lexicon_root_dps(st)) if lines or _lexicon_roots(st) else set()
        allroots = {dp for dp, _ in _lexicon_roots(st)}
        named = [k for k in ks if (k["root"] or {}).get("dp") in allroots or k["affix"] in VERBAL_KRT]
        excluded = []
        if named:
            pick = [k for k in named if k["affix"] in lex_aff] or named
            for k in named:
                if k not in pick:
                    excluded.append({"affix": k["affix"], "root": (k["root"] or {}).get("dp"),
                                     "why": "the lexicons derive the stem with " + "/".join(sorted(lex_aff & {x["affix"] for x in pick}))})
            for k in list(pick):
                why = None
                if k["affix"] == "khal" and not re.match("^(?:īṣat|dus|dur|duḥ|duṣ|su)", st):
                    why = "khal needs the upapada īṣat, dus or su (3.3.126 īṣadduḥsuṣu kṛcchrākṛcchrārtheṣu khal)"
                elif k["affix"] == "gha" and "puṃliṅga" not in (lexicon_gender(st) or ["puṃliṅga"]):
                    why = "gha makes masculine nouns (3.3.118 puṃsi saṃjñāyām); the lexicons give the stem no masculine"
                if why and len(pick) > 1:
                    pick.remove(k)
                    excluded.append({"affix": k["affix"], "root": (k["root"] or {}).get("dp"), "why": why})
            order = [dp for dp, _ in _lexicon_roots(st)]       # the lexical store's own ranking breaks a tie
            pick.sort(key=lambda k: ((k["root"] or {}).get("dp") not in dps, k["affix"] not in lex_aff,
                                     bool((k["root"] or {}).get("sanadi")),
                                     order.index((k["root"] or {}).get("dp")) if (k["root"] or {}).get("dp") in order else 99))
            outs = []
            for k in pick:
                steps = _stem_steps(eng, k["prati"], st, "kṛt", k["affix"]) or {}
                outs.append(_drv("kṛt", root=k["root"], affix=k["affix"], sutras=steps.get("sutras") or [],
                                 meaning=_meaning_rows("kṛt", k["affix"], steps.get("intro")), source="engine",
                                 agrees=_agreeing_lines(st, k["affix"]), intro=steps.get("intro")))
            if outs:
                main = outs[0]
                rc = _root_choice(st, [o["root"] for o in outs], None, True)
                if rc:
                    main["root_choice"] = rc
                if len(outs) > 1:
                    main["alternatives"] = [_short(o) for o in outs[1:]]
                    main["why_open"] = ("the form derives by each of these; " +
                                        ("the lexicons name " + ", ".join(sorted(lex_aff & {o['affix'] for o in outs}))
                                         if lex_aff & {o["affix"] for o in outs} else "no lexicon names the affix") +
                                        "; which entry and affix the word has is not decided by the grammar")
                used = {o["affix"] for o in outs}
                main["lexicon_other"] = _other_lines(st, used)
                if excluded:
                    main["excluded"] = excluded
                return main
    # 3. the lexicon's own derivation (uṇādi asun for manas; ḍa for samagra; ran for agra)
    stri = {"ṭāp", "ḍāp", "cāp", "ṅīp", "ṅīṣ", "ṅīn", "ūṅ"}
    for l in sorted(lines, key=lambda l: (not l["source"].startswith("Uṇādi"), not l["affixes"])):
        aff = next((x for x in l["affixes"] if x not in stri), None)
        if not aff and not l["source"].startswith("Uṇādi"):
            continue
        dps = _lexicon_root_dps(st, l["source"], l)
        root = _root_by_dp(dps[0]) if dps else None
        sutras = list(l["sutras"])
        note = None
        if aff and l["unadi_pada"] and not any(s.startswith("Uṇ") for s in sutras):
            g = _unadi_general(l["unadi_pada"], aff)
            if g:
                sutras.append(g)
                note = (f"the lexicon cites Uṇādi pāda {l['unadi_pada']} without a number; {g} is that pāda's "
                        f"general sūtra for {aff} (sarvadhātubhyaḥ)")
        unadi = l["source"].startswith("Uṇādi") or bool(l["unadi_pada"]) or (aff in _UNADI_AFFIXES and aff not in
                                                                              (GS._affix_table().get("krt") or {}))
        kind = "uṇādi" if unadi else ("kṛt" if root else "taddhita" if aff else "unknown")
        base = None
        if kind == "taddhita":
            pre = l["text"].split(aff)[0] if aff else ""
            base = next((b for b in reversed(re.findall(r"[a-zāīūṛṝḷṅñṭḍṇśṣṃḥ]+", pre)) if len(b) > 1 and lexicon_entry(b)
                         and b != st and b not in NIPATA | FUNC | SARVANAMA), None)
            if base is None:
                kind = "unknown"
        if kind == "unknown":
            continue                          # the line names an affix but neither a root nor a base: not a derivation
        meaning = [{"id": "3.3.1", "text": (GS.sutra("3.3.1") or {}).get("text"), "artha": "uṇādayo bahulam (an Uṇādi affix)"}] \
            if kind == "uṇādi" else _meaning_rows(kind, aff, None)
        d = _drv(kind, base=base, root=dict(root, upasargas=[]) if root and kind != "taddhita" else None, affix=aff,
                 sutras=sutras, meaning=meaning,
                 source=_work(l["source"]), text=l["text"][:160], root_options=dps[1:] or None, note=note,
                 agrees=[w for w in _agreeing_lines(st, aff) if w != _work(l["source"])] if aff else None)
        if l["source"].startswith("Uṇādi") and not aff:
            d["note"] = "the Uṇādi vṛtti derives the word under this sūtra; the affix is the sūtra's (see its text)"
        elif not sutras:
            d["note"] = "the lexicon names the root and affix but no sūtra; the engine does not derive the stem"
        d["lexicon_other"] = [o for o in _other_lines(st, {aff} if aff else set()) if o["text"] != l["text"][:120]]
        return d
    # 4. a nañ compound the lexicons list as a word (aśeṣa = a + śeṣa)
    m = re.match(r"^(an)(?=[aāiīuūṛeo])|^(a)(?=[^aāiīuūṛeo])", st)
    if m and depth < 3:
        rest = st[len(m.group(1) or m.group(2)):]
        if lexicon_entry(rest):
            neg = m.group(1) or m.group(2)
            mem = [{"stem": neg, "derivation": stem_derivation(neg, eng, depth + 1)},
                   {"stem": rest, "derivation": _short(stem_derivation(rest, eng, depth + 1))}]
            return _drv("samāsa", base=[neg, rest], source="rule", note="nañ + a word the lexicons list (2.2.6 nañ)",
                        members=mem, compound_type_candidates=[
                            {k: v for k, v in x.items() if k != "sutra_text"}
                            for x in _type_candidates([neg, rest], mem, lexicon_gender(st) or [], None, eng, st, None)])
    # 5. a taddhita the engine finds on a base a lexicon lists (pāṇḍu + aṇ, kuntī + ḍhak; tattva + tasi; no lexicon line)
    if eng is not None:
        found = _vrddhi_taddhita_search(eng, st)
        if found:
            outs = []
            for b, aff, steps in found:
                outs.append(_drv("taddhita", base=b, affix=aff, sutras=steps["sutras"],
                                 meaning=_meaning_rows("taddhita", aff, steps["intro"]), source="engine", intro=steps["intro"],
                                 varttikas=_varttikas(steps["intro"]),
                                 base_derivation=_short(stem_derivation(b, eng, depth + 1)) if depth < 2 else None,
                                 note="the engine's derivation on a base the lexicons list (found by undoing the first "
                                      "syllable's vṛddhi, 7.2.117); no lexicon states it"))
            main = outs[0]
            if len(outs) > 1:
                main["alternatives"] = [_short(o) for o in outs[1:]]
            return main
        for bj, t in eng.kit("_taddhita_candidates", _slp(st)) or []:
            b = _from_slp(json.loads(bj).get("text") or "")
            if not lexicon_entry(b):
                continue
            aff = _from_slp(t)
            steps = _stem_steps(eng, {"type": "taddhitanta", "base": json.loads(bj), "taddhita": t}, st, "taddhita", aff)
            if steps:
                return _drv("taddhita", base=b, affix=aff, sutras=steps["sutras"],
                            meaning=_meaning_rows("taddhita", aff, steps["intro"]), source="engine", intro=steps["intro"],
                            varttikas=_varttikas(steps["intro"]),
                            base_derivation=_short(stem_derivation(b, eng, depth + 1)) if depth < 2 else None,
                            note="the engine's taddhita search on a base the lexicons list; no lexicon states it")
    t = _taddhita_of(st)
    if t and (t["affix"] in ("matup", "vini", "ini", "tarap", "tamap") or t["base"] in SARVANAMA | NUMERALS | PERSONAL):
        return _drv("taddhita", base=t["base"], affix=t["affix"], sutras=[t["sutra"]],
                    meaning=_meaning_rows("taddhita", t["affix"], t["sutra"]), source="rule",
                    note="the affix's shape on a base the lexicons list; the engine does not derive it")
    d = _drv("unknown", source="unknown")
    other = _other_lines(st, set())
    if other:
        d["lexicon_other"] = other
    elif lines:
        d["note"] = "the lexicons' etymology names no affix: " + "; ".join(l["text"][:80] for l in lines[:2])
    return d


def _short(d: dict | None) -> dict | None:
    """A nested derivation without its own nesting (one level is shown)."""
    if not d:
        return d
    return {k: v for k, v in d.items() if k not in ("alternatives", "base_derivation", "lexicon_other", "members")} | (
        {"members": [{"stem": m["stem"], "derivation": _short(m["derivation"])} for m in d["members"]]} if d.get("members") else {})


def reading_derivation(r: dict, g: list[dict], dec: dict | None, eng: Engine | None, members: list[str] | None) -> dict | None:
    """The derivation of a word's reading `r` (its group `g` of same-form derivations): a kṛt/taddhita the reading
    names (with the engine's own steps for its stem), a compound (members each derived), or the stem's derivation."""
    if r["kind"] == "tinanta":
        return None
    stem = C.nfc(r["stem"] or "")
    if members and len(members) > 1:
        return _drv("samāsa", base=list(members), source="engine" if r["members"] else "split word list",
                    note="each member's derivation is in compound.members")
    a = r.get("_a") or {}
    prati = (a.get("engine") or {}).get("pratipadika") or {}
    rule = (r.get("source") or "").startswith("rule")
    outs = []
    for x in [r] + [y for y in g or [] if y.get("id") != r.get("id")]:
        k = (x["krt"] or {}).get("name")
        t = (x["taddhita"] or {}).get("name")
        xa = x.get("_a") or {}
        xp = (xa.get("engine") or {}).get("pratipadika") or {}
        xrule = (x.get("source") or "").startswith("rule")
        if k and x["root"]:
            steps = None if xrule or xp.get("type") != "krdanta" else _stem_steps(eng, xp, stem, "kṛt", k) if eng else None
            ek = _from_slp((xp.get("krt") or "").rstrip("_")) if xp.get("type") == "krdanta" else None
            mism = None
            if steps and ek and ek != k:
                rows = GS.affix_meanings("krt", k)
                mism = (f"the engine derives the stem with {ek} ({steps.get('intro')}); the reading's {k} is introduced "
                        f"by {rows[0]['sutra'] if rows else 'a sūtra the affix table does not give'}")
                steps = {"intro": rows[0]["sutra"] if rows else None, "sutras": [rows[0]["sutra"]] if rows else []}
            if not steps and not xrule:            # no stem derivation from the engine: the affix table's introducing row
                rows = GS.affix_meanings("krt", k)
                steps = {"intro": rows[0]["sutra"], "sutras": [rows[0]["sutra"]]} if rows else None
                mism = mism or ("the engine gives no derivation of the stem alone; the sūtra is the affix table's"
                                if rows else None)
            sut = (steps or {}).get("sutras") or []
            if xrule and x.get("rule"):
                sut = [c for c in x["rule"].get("steps") or [] if _code_tuple(c)] or sut
            dm = [{"id": y["sutra"], "text": y.get("text"), "artha": y.get("artha")} for y in (dec or {}).get("affix_meanings") or []
                  if y.get("kind") == "kṛt" and y.get("sutra")] if x is r else []
            outs.append(_drv("kṛt", root=x["root"], affix=k, sutras=sut,
                             meaning=dm or _meaning_rows("kṛt", (x["krt"] or {}).get("substitute") or k, (steps or {}).get("intro")),
                             source="rule" if xrule else "engine", agrees=_agreeing_lines(stem, k),
                             intro=(steps or {}).get("intro"), rule=(x.get("rule") or {}).get("name") if xrule else None,
                             note=mism))
        elif t:
            base = (x["taddhita"] or {}).get("base")
            steps = None if xrule or xp.get("type") != "taddhitanta" else _stem_steps(eng, xp, stem, "taddhita", t) if eng else None
            if xrule and x.get("rule"):
                sut = [c for c in x["rule"].get("steps") or [] if _code_tuple(c)]
            else:
                sut = (steps or {}).get("sutras") or []
            if isinstance(base, dict):
                base = _from_slp(base.get("text") or "")
            outs.append(_drv("taddhita", base=base, affix=t, sutras=sut,
                             meaning=_meaning_rows("taddhita", t, (steps or {}).get("intro") or (sut[0] if sut else None)),
                             source="rule" if xrule else "engine", agrees=_agreeing_lines(stem, t),
                             intro=(steps or {}).get("intro"), varttikas=_varttikas((steps or {}).get("intro")),
                             rule=(x.get("rule") or {}).get("name") if xrule else None))
    if outs:
        main = outs[0]
        if len(outs) > 1:
            main["alternatives"] = [_short(o) for o in outs[1:]]
        main["lexicon_other"] = _other_lines(stem, {o["affix"] for o in outs})
        return main
    if r["avyaya"] and not stem:
        return None
    _ = (prati, rule)
    return stem_derivation(stem, eng)


# ---------------------------------------------------------------- compound types with their vigraha
_DECL: dict = {}
_VIB_ENG = {"prathamā": "Prathama", "dvitīyā": "Dvitiya", "tṛtīyā": "Trtiya", "caturthī": "Caturthi", "pañcamī": "Panchami",
            "ṣaṣṭhī": "Sasthi", "saptamī": "Saptami"}
_LING_ENG = {"puṃliṅga": "Pum", "strīliṅga": "Stri", "napuṃsakaliṅga": "Napumsaka"}
_PRON_BASE = {"mat": "asmad", "mad": "asmad", "tvat": "yuṣmad", "tvad": "yuṣmad", "tat": "tad", "yat": "yad", "etat": "etad"}


def _decline(eng: Engine | None, stem: str, linga: str | None, vib: str) -> str:
    """The stem in a case (singular) by the engine, for a vigraha; the bare stem with the case named where the
    engine gives no form."""
    st = _PRON_BASE.get(stem, stem)
    lg = linga or "puṃliṅga"
    key = (st, lg, vib)
    if st == "mahat" and vib == "prathamā":     # an ugit stem: num and the long vowel (7.1.70, 6.4.10)
        return {"puṃliṅga": "mahān", "strīliṅga": "mahatī", "napuṃsakaliṅga": "mahat"}[lg]
    if key not in _DECL:
        form = None
        if eng is not None:
            a = {"id": "decl-" + _hash(list(key)), "kind": "subanta", "pausal": st, "source": "vigraha",
                 "engine": {"pada_type": "subanta", "pratipadika": {"type": "basic", "text": _slp(st), "is_avyaya": False,
                                                                    "is_nyap": st[-1:] in "āī" and lg == "strīliṅga"},
                            "linga": _LING_ENG[lg], "vibhakti": _VIB_ENG[vib], "vacana": "Eka"}}
            d = eng.derive(a) or {}
            form = d.get("form_derived") if not d.get("error") else None
        _DECL[key] = C.nfc(form) if form else f"{st} ({vib})"
    return _DECL[key]


_ADJ_FIRST = {"mahā": "mahat", "mahat": "mahat", "sarva": "sarva", "eka": "eka", "pūrva": "pūrva", "apara": "apara",
              "parama": "parama", "sat": "sat"}


def _mkrt(mrec: dict) -> str | None:
    """A member's kṛt: the engine member record's, else its derivation's."""
    d = mrec.get("derivation") or {}
    return mrec.get("krt") or (d.get("affix") if d.get("kind") == "kṛt" else None)


def _gender_of(m: str, prefer: list[str] | None = None) -> str | None:
    g = lexicon_gender(m) or []
    for p in prefer or []:
        if p in g:
            return p
    return g[0] if g else None


def _is_adj(m: str, mrec: dict) -> bool:
    lx = lexicon_entry(m) or {}
    return bool(mrec.get("krt") in PARTICIPLE_KRT or lx.get("adj") and not lx.get("noun"))


def _type_candidates(ms: list[str], mrecs: list[dict], g: list[str], vac: str | None, eng: Engine | None,
                     stem: str, settled: str | None) -> list[dict]:
    """Each compound type the members allow, with the vigraha it implies and its sūtra; `excluded` with the reason
    where the word's gender or form rules it out (2.4.26), `stated_by` where a lexicon names the type."""
    first, last = (_joinv(ms[:-1]) if len(ms) > 2 else ms[0]), ms[-1]
    lg = _gender_of(last, g)
    whole = g[0] if g else None
    rel = {"puṃliṅga": "saḥ", "strīliṅga": "sā", "napuṃsakaliṅga": "tat"}.get(whole or "", "saḥ")
    mfirst = {} if len(ms) > 2 else (mrecs[0] if mrecs else {})
    adj1 = _is_adj(first, mfirst) or first in _ADJ_FIRST
    own = {first: (_gender_of(ms[-2]) if len(ms) > 2 else _gender_of(first)), last: lg}

    def d(m, case, gg=None):
        return _decline(eng, _ADJ_FIRST.get(m, m), gg or own.get(m) or _gender_of(m), case)
    c = []
    if first == "sa":
        c.append({"type": "bahuvrīhi (saha)", "sutra": "2.2.28", "vigraha": f"{d(last, 'tṛtīyā')} saha vartate yat {rel}",
                  "gloss": f"together with {last}"})
    elif first in _NAN:
        c.append({"type": "nañ-tatpuruṣa", "sutra": "2.2.6", "vigraha": f"na {d(last, 'prathamā')}",
                  "gloss": f"not {last}, the absence or opposite of {last}"})
        c.append({"type": "bahuvrīhi (nañ)", "sutra": "2.2.24 + vārttika 'naño 'styarthānāṃ vācyo vā cottarapadalopaḥ'",
                  "vigraha": f"avidyamānaḥ {d(last, 'prathamā')} yasya {rel}", "gloss": f"one who has no {last}"})
    elif first in _PRON_BASE or first in PERSONAL:
        c.append({"type": "ṣaṣṭhī-tatpuruṣa", "sutra": "2.2.8", "vigraha": f"{d(first, 'ṣaṣṭhī')} {d(last, 'prathamā')}",
                  "gloss": f"{first}'s {last}"})
        c.append({"type": "bahuvrīhi", "sutra": "2.2.24", "vigraha": f"{d(first, 'prathamā')} {d(last, 'prathamā')} yasya {rel}",
                  "gloss": f"one whose {last} is {first}"})
    else:
        if adj1:
            c.append({"type": "bahuvrīhi", "sutra": "2.2.24",
                      "vigraha": f"{d(first, 'prathamā', lg)} {d(last, 'prathamā')} yasya {rel}",
                      "gloss": f"one whose {last} is {first}"})
            c.append({"type": "karmadhāraya", "sutra": "2.1.57", "vigraha": f"{d(first, 'prathamā', lg)} {d(last, 'prathamā')}",
                      "gloss": f"{first} {last}"})
        elif _mkrt(mrecs[-1] if mrecs else {}) in ("kta", "ktavatu"):
            for case, sut in (("dvitīyā", "2.1.24"), ("tṛtīyā", "2.1.32"), ("saptamī", "2.1.40")):
                c.append({"type": f"{case}-tatpuruṣa", "sutra": sut, "vigraha": f"{d(first, case)} {last}",
                          "gloss": f"{last} ({case} of {first})"})
            c.append({"type": "bahuvrīhi", "sutra": "2.2.24", "vigraha": f"{d(first, 'prathamā')} {last} yasya {rel}",
                      "gloss": f"one by whom/for whom {first} is {last}"})
        else:
            c.append({"type": "ṣaṣṭhī-tatpuruṣa", "sutra": "2.2.8", "vigraha": f"{d(first, 'ṣaṣṭhī')} {d(last, 'prathamā')}",
                      "gloss": f"{first}'s {last}"})
            c.append({"type": "karmadhāraya", "sutra": "2.1.57", "vigraha": f"{d(first, 'prathamā')} {d(last, 'prathamā')}",
                      "gloss": f"{last} that is {first}"})
            c.append({"type": "dvandva", "sutra": "2.2.29", "vigraha": f"{d(first, 'prathamā')} ca {d(last, 'prathamā')} ca",
                      "gloss": f"{first} and {last}"})
            c.append({"type": "bahuvrīhi", "sutra": "2.2.24", "vigraha": f"{d(first, 'prathamā')} {d(last, 'prathamā')} yasya {rel}",
                      "gloss": f"one whose {last} is {first}"})
    if first in _ADJ_FIRST and first != _ADJ_FIRST[first]:
        for x in c:
            if not (x["type"].startswith("bahuvrīhi") or x["type"] == "karmadhāraya"):
                x["excluded"] = (f"{first} is {_ADJ_FIRST[first]} as a first member only in a compound whose members "
                                 "agree (6.3.46 ān mahataḥ samānādhikaraṇajātīyayoḥ)")
    lgs = lexicon_gender(last) or []
    last_adj = bool((lexicon_entry(last) or {}).get("adj"))
    for x in c:
        if x["type"].startswith("bahuvrīhi"):
            continue
        if g and lgs and not set(g) & set(lgs) and not last_adj and not x["type"].startswith("nañ") \
                and not (x["type"].endswith("tatpuruṣa") and _mkrt(mrecs[-1] if mrecs else {})):
            x["excluded"] = (f"2.4.26 paravalliṅgaṃ dvandvatatpuruṣayoḥ: a {x['type']} has {last}'s gender "
                             f"({'/'.join(lgs)}); the word is {'/'.join(g)}")
        elif x["type"] == "dvandva" and vac == "ekavacana" and not (lexicon_entry(stem) or {}):
            pass
    for typ, w in _type_statements(stem):
        for x in c:
            if x["type"].split(" ")[0] == typ.split(" ")[0] or (typ == "nañ-tatpuruṣa" and x["type"] == "nañ-tatpuruṣa"):
                x.setdefault("stated_by", []).append(w)
    if settled:
        for x in c:
            if not x["type"].startswith(settled.split(" ")[0]) and "excluded" not in x:
                x["excluded"] = f"the type is settled as {settled}"
    for x in c:
        x["sutra_text"] = (GS.sutra(x["sutra"].split(" ")[0]) or {}).get("text")
    return c


# ---------------------------------------------------------------- case roles with their governor
_ACTION_KRT = {"ktin", "ghañ", "lyuṭ", "ap", "aṅ", "a", "yuc", "ac"}
_VERBAL_GOV = {"ktvā", "lyap", "śatṛ", "śānac", "tumun"}


def _role(role: str, sutra: str, gov: dict | None, case: str, basis: str, text: str | None = None) -> dict:
    s = GS.sutra(sutra.split(" ")[0]) or {}
    out = {"case": case, "role": role, "sutra": sutra, "text": text or s.get("text"), "basis": basis}
    if gov is not None:
        out["governor"] = {"i": gov["i"], "pada": gov["pada"]} | ({"member": gov["member"]} if gov.get("member") else {})
    return out


def _verbals(clause: list[dict], w: dict) -> list[dict]:
    """Words of the clause every reading of which is a finite verb or a verbal kṛt (absolutive, present participle,
    infinitive), with the root and voice that reading has."""
    out = []
    for x in clause:
        if x is w or not x["readings"]:
            continue
        rs = x["readings"]
        if all(r["kind"] == "tinanta" for r in rs) or all((r["krt"] or {}).get("name") in _VERBAL_GOV for r in rs):
            out.append(x)
    return out


def _case_role(w: dict, words: list[dict]) -> dict | None:
    """case_role: for each case the word's readings have, the kāraka or upapada role a rule assigns, with the
    sūtra or vārttika and the governor where code identifies it (one candidate per governor otherwise). Settled when
    one candidate remains."""
    rs = [r for r in w["readings"] if r["kind"] != "tinanta" and not r["avyaya"] and r["vibhakti"]]
    if not rs or any(r["kind"] == "tinanta" for r in w["readings"]):
        return None
    clause = [x for x in words if x["half"] == w["half"]]
    cm = w.get("case_meaning") or {}
    verbs = _verbals(clause, w)
    finite = [x for x in verbs if all(r["kind"] == "tinanta" for r in x["readings"])]
    cands = []
    for vib in dict.fromkeys(r["vibhakti"] for r in rs):
        rv = [r for r in rs if r["vibhakti"] == vib]
        if cm.get("sutra") == "2.3.41" and vib in ("ṣaṣṭhī", "saptamī"):
            cands.append(_role("nirdhāraṇa: the group the one is singled out from", "2.3.41", cm.get("governor"), vib,
                               "; ".join(cm.get("premises") or [])))
            continue
        if vib == "caturthī":
            act = any((r["krt"] or {}).get("name") in _ACTION_KRT for r in rv)
            tell = [x for x in finite if any(_plain_root(y["root"]) in TELLING for y in x["readings"])]
            for x in tell:
                tr = sorted({_plain_root(y["root"]) for y in x["readings"] if _plain_root(y["root"]) in TELLING})
                cands.append(_role("sampradāna: the one addressed or given to", "1.4.32 + 2.3.13", x, vib,
                                   f"{x['pada']} is a verb of telling or giving (√{'/'.join(tr)}"
                                   + (" reading)" if len(x["readings"]) > 1 and len(tr) < len({_plain_root(y["root"]) for y in x["readings"]}) else ")"),
                                   text="karmaṇā yam abhipraiti sa sampradānam; caturthī sampradāne; vārttika "
                                        "'kriyayā yam abhipraiti sa sampradānam'"))
            if act and finite:
                for x in finite:
                    cands.append(_role("tādarthya: the purpose of the action", "2.3.13 vārttika", x, vib,
                                       f"{w['pada']} is the dative of an action noun; {x['pada']} the clause's verb",
                                       text="vārttika under 2.3.13 caturthī sampradāne: 'tādarthye caturthī vaktavyā'"))
        elif vib == "tṛtīyā":
            passive = [x for x in words if _is_verb_word(x) and all(r["prayoga"] == "karmaṇi" for r in x["readings"])]
            saha = [x for x in clause if _avy(x, "saha", "sārdham", "sākam", "samam")]
            for x in passive:
                cands.append(_role("kartṛ: the agent of the passive", "2.3.18 + 1.4.54", x, vib,
                                   f"{x['pada']} is passive (karmaṇi)"))
                cands.append(_role("karaṇa: the means", "2.3.18 + 1.4.42", x, vib, f"{x['pada']} is passive (karmaṇi)"))
            for x in saha:
                cands.append(_role("sahayukta: the one accompanied (upapada)", "2.3.19", x, vib, f"with {x['pada']}"))
        elif vib == "dvitīyā":
            for x in verbs:
                ok = [r for r in x["readings"] if transitive(r["root"]) and not (r["kind"] == "tinanta" and r["prayoga"] != "kartari")
                      and not (r.get("source") or "").startswith("rule: karmakartṛ")]
                if not ok:
                    continue
                roots = "/".join(sorted({_plain_root(r["root"]) for r in ok}))
                part = len(ok) < len(x["readings"])
                cands.append(_role("karman: the object", "1.4.49 + 2.3.2", x, vib,
                                   f"{x['pada']} (√{roots}) is transitive (root_transitivity) and active"
                                   + (" in one of its readings" if part else "")))
            for x in clause:
                if x is not w and _avy(x, *ACC_INDECL):
                    cands.append(_role(f"upapada: governed by {x['pada']}", "2.3.2 vārttika / 2.3.8", x, vib,
                                       f"{x['pada']} governs the accusative"))
        elif vib == "saptamī":
            for x in verbs:
                cands.append(_role("adhikaraṇa: the locus of the action", "1.4.45 + 2.3.36", x, vib,
                                   f"{x['pada']} is a verbal word of the clause"))
            for x in clause:
                if x is w:
                    continue
                for k, m in enumerate(_compound_kta_members(x)):
                    cands.append(_role("adhikaraṇa: the locus of the action", "1.4.45 + 2.3.36",
                                       {"i": x["i"], "pada": x["pada"], "member": m}, vib,
                                       f"the member {m} of {x['pada']} is a past participle (kta)"))
        elif vib == "ṣaṣṭhī":
            k = next((j for j, x in enumerate(clause) if x is w), None)
            nxt = clause[k + 1] if k is not None and k + 1 < len(clause) else None
            if nxt is not None and nxt["readings"] and not _is_verb_word(nxt) and not any(
                    r["avyaya"] or r["kind"] == "tinanta" or (r["stem"] or "") in CLOSED_STEMS for r in nxt["readings"]):
                cands.append(_role("śeṣa: a relation to the noun", "2.3.50", nxt, vib,
                                   f"{nxt['pada']} is the next noun of the clause; ṣaṣṭhī śeṣe names the relation, not its kind"))
        elif vib == "pañcamī":
            for x in clause:
                if x is not w and any((r["stem"] or "") in ("anya", "itara") for r in x["readings"]) or _avy(x, "ṛte", "ārāt"):
                    cands.append(_role(f"upapada: with {x['pada']}", "2.3.29", x, vib,
                                       f"{x['pada']} (anya/itara/ṛte/ārāt) governs the ablative"))
    if not cands:
        return None
    one_case = len({r["vibhakti"] for r in rs}) == 1 and not any(r["avyaya"] for r in w["readings"])
    return {"candidates": cands, "settled": len(cands) == 1 and one_case}


def _compound_kta_members(x: dict) -> list[str]:
    """The kta-participle members (not the last) of a compound word of the clause: āsakta in āsaktamanāḥ."""
    out = []
    for r in x["readings"]:
        for m in (r.get("_a") or {}).get("members") or []:
            if isinstance(m, dict) and any(_nm(s.get("krt")) == "kta" for s in m.get("stem_analyses") or []):
                st = C.nfc(m.get("stem") or "")
                if st and st not in out:
                    out.append(st)
    return out


# ---------------------------------------------------------------- root echoes across the verse
def _roots_of(rec: dict) -> list[tuple]:
    """(dp, plain root, where) of every root in a word record: its reading(s), its derivation and base derivation,
    its compound members' derivations."""
    out = []

    def add(rt, where):
        if isinstance(rt, dict) and rt.get("dp"):
            out.append((rt["dp"], rt.get("root") or _plain_dhatu(rt.get("dhatu") or ""), where))

    def walk(d, where):
        if not isinstance(d, dict):
            return
        add(d.get("root"), where)
        if d.get("base_derivation"):
            walk(d["base_derivation"], f"{where} ← {d.get('base')}")
        for m in d.get("members") or []:
            walk(m.get("derivation"), f"{where}: {m.get('stem')}")
    analyses = [rec.get("analysis")] if rec.get("analysis") else [f.get("analysis") for f in rec.get("forks") or []]
    for a in analyses:
        if not a:
            continue
        add(a.get("root"), rec["pada"])
        walk(a.get("derivation"), rec["pada"])
        for m in (a.get("compound") or {}).get("members") or []:
            walk(m.get("derivation"), f"{rec['pada']}: {m.get('stem')}")
    return out


def _root_echoes(out_words: list[dict]) -> None:
    """On each word's analysis (or fork options): `root_echoes` — another word of the verse with the same root
    (same Dhātupāṭha entry, or the same root from another entry), e.g. aśeṣataḥ (śeṣa ← √śiṣ 07.0014) and
    avaśiṣyate."""
    per = [_roots_of(r) for r in out_words]
    for k, rec in enumerate(out_words):
        ech = []
        for dp, root, where in per[k]:
            for j, other in enumerate(per):
                if j == k:
                    continue
                for dp2, root2, where2 in other:
                    if dp2 == dp or root2 and root2 == root:
                        e = {"root": root, "dp": dp, "here": where, "with": out_words[j]["pada"], "there": where2,
                             "same_entry": dp2 == dp}
                        if dp2 != dp:
                            e["dp_there"] = dp2
                        if e not in ech:
                            ech.append(e)
        if not ech:
            continue
        targets = [rec["analysis"]] if rec.get("analysis") else [f["analysis"] for f in rec.get("forks") or [] if f.get("analysis")]
        for a in targets:
            a["root_echoes"] = ech


# ---------------------------------------------------------------- verse
def _bori(ch: int, v: int) -> dict:
    lk = C.import_lookup()
    rows = [r for r in lk.bori_lines() if r["ch"] == ch and r["v"] == v and r["half"]]
    if not rows:
        raise ValueError(f"no BORI verse {ch}.{v}")
    return {"iast": " |\n".join(r["text"] for r in rows) + " ||", "loci": [f"{lk.rel(lk.BORI)}:{r['line']}" for r in rows]}


def verse_grammar(locus: str, engine: Engine | None = None) -> dict:
    ch, v = _parse_locus(locus)
    locus = f"{ch}.{v}"
    t0 = time.perf_counter()
    eng = engine or _default_engine()
    bori = _bori(ch, v)
    cands = [_clean_gg(c) for c in eng.split(locus)]
    if not cands:
        raise GrammarError(f"{locus}: the grammar engine returned no split candidate")
    builder = C.import_builder()
    toks = [t for t in re.split(r"\s+", bori["iast"].replace("|", " ").replace(";", " ")) if t]
    per_tok = _token_options(locus, bori["iast"], cands, eng)
    if len(per_tok) != len(toks):
        raise GrammarError(f"{locus}: {len(per_tok)} aligned tokens for {len(toks)} BORI tokens")
    words, split_tokens = [], []
    for t, (tok, po) in enumerate(zip(toks, per_tok)):
        if not po["options"]:
            raise GrammarError(f"{locus}: no split candidate covers BORI token {t} {tok!r}")
        best = po["options"][0]
        split_tokens.append({"bori": tok, "padas": best["padas"], "sources": best["sources"], "basis": _basis(best),
                             "rejected": [{"padas": o["padas"], "sources": o["sources"]} for o in po["options"][1:]]})
        same_cls = [o for o in po["options"] if _lskel_key(o["key"]) == _lskel_key(best["key"]) and len(o["padas"]) == len(best["padas"])]
        if len(best["padas"]) == 1 and _okey(best["padas"][0]) == _okey(_pausal_token(tok, toks[t + 1] if t + 1 < len(toks) else None)):
            best = dict(best, padas=[_pausal_token(tok, toks[t + 1] if t + 1 < len(toks) else None)]
                        if "-" not in best["padas"][0] and best["padas"][0][-1:] == _pausal_token(tok, None)[-1:] else best["padas"])
        ptok = _pausal_token(tok, toks[t + 1] if t + 1 < len(toks) else None)
        if len(best["padas"]) == 1 and "-" not in ptok and (
                C.nfc(best["padas"][0]) == C.nfc(ptok) + "ḥ" and C.nfc(ptok)[-1:] in "iīuūeo"
                or _lskel_key((best["padas"][0],)) == _lskel_key((ptok,))
                and best["padas"][0].endswith("ḥ") == ptok.endswith("ḥ") and best["padas"][0][-1:] == ptok[-1:]
                and C.nfc(best["padas"][0]) != C.nfc(ptok) and "-" not in best["padas"][0]):
            # one pada for the token, spelled otherwise by a source (jirṇāni, sanśaya, praśāntātmāḥ): the text's own
            # spelling stands; a visarga it lost is restored from the readings below
            best = dict(best, padas=[ptok])
        for j, p in enumerate(best["padas"]):
            alts = sorted({vv[j] for o in same_cls for vv in o["variants"] if len(vv) == len(best["padas"])} - {p})
            hint = next((vv[j].split("-") for vv in best["variants"] if len(vv) == len(best["padas"]) and "-" in vv[j]), None)
            words.append({"i": len(words), "form": tok, "pada": p, "bori_token": t, "alts": alts, "hint": hint})
    starts = _pada_starts(bori["iast"])
    halves = _half_of_token(bori["iast"])
    for w in words:
        prev = " ".join(x["pada"] for x in words[max(0, w["i"] - 3):w["i"]])
        nxt = words[w["i"] + 1]["pada"] if w["i"] + 1 < len(words) else None
        first_of_token = w["i"] == 0 or words[w["i"] - 1]["bori_token"] != w["bori_token"]
        w["elims"] = []
        t = w["bori_token"]
        last_of_token = w["i"] + 1 >= len(words) or words[w["i"] + 1]["bori_token"] != t
        pausa = last_of_token and (t + 1 >= len(toks) or t + 1 >= len(halves) or halves[t + 1] != halves[t])
        hiatus = last_of_token and not pausa and t + 1 < len(toks) and C.nfc(toks[t + 1])[:1] in _VOWELS
        w["readings"], w["disp"] = _readings(w["pada"], w["alts"], w["hint"], eng, prev, nxt,
                                             pada_initial=first_of_token and w["bori_token"] in starts, elims=w["elims"],
                                             pausa=pausa, hiatus=hiatus)
        ps = [re.sub("n(?=[cjñ])", "ṃ", C.nfc(r["pausal"])) for r in w["readings"] if r["pausal"]]
        if "-" in w["pada"]:
            w["members_written"] = w["pada"]
            w["pada"] = max(set(ps), key=ps.count) if ps else _joinv(w["pada"].split("-"))
        stems = {r["stem"] for r in w["readings"]}
        if w["readings"] and all(r["avyaya"] for r in w["readings"]) and len(stems) == 1 and \
                _okey(next(iter(stems)) or "") == _okey(w["pada"]) and w["pada"] != next(iter(stems)):
            w["pada"] = next(iter(stems))       # the particle's citation form (cid, cin → cit)
        elif ps and len(set(ps)) == 1 and ps[0] != w["pada"] and ps[0][:-1] == w["pada"][:-1] and \
                (w["pada"][-1:], ps[0][-1:]) in (("d", "t"), ("g", "k"), ("b", "p"), ("ḍ", "ṭ")):
            w["pada"] = ps[0]                   # a final stop in pausa is voiceless (8.4.56 vāvasāne): tad → tat
        elif ps and len(set(ps)) == 1 and _okey(ps[0]) != _okey(w["pada"]) and not any(r["source"].startswith("rule") for r in w["readings"]):
            w["pada"] = ps[0]                    # the citation form (vimūḍhā → vimūḍhāḥ; sa → saḥ)
    for w in words:
        w["half"] = halves[w["bori_token"]] if w["bori_token"] < len(halves) else halves[-1]
    for _round in range(3):              # agreement and the clause rules feed each other
        _agreement_filter(words)
        if not _clause_rules(words):
            break
    for w in words:
        w["case_meaning"] = _case_meaning(w, words)
    for w in words:
        w["case_role"] = _case_role(w, words)
    out_words = [_word_record(w, words, eng) for w in words]
    _root_echoes(out_words)
    for rec in out_words:              # the citation form is the main reading's (śūrā → śūrāḥ, nom. pl.)
        a = rec.get("analysis")
        pz = C.nfc((a or {}).get("pausal") or "")
        pzs = {C.nfc(x.get("pausal") or "") for x in [a] + [v["analysis"] for v in rec.get("variants") or []] if x}
        if pz and pz == C.nfc(rec["pada"]) + "ḥ" and not (a.get("source") or "").startswith("rule") \
                and all(z.endswith("ḥ") for z in pzs):
            rec["pada"] = pz
        elif rec["pada"][-1:] in ("d", "g", "b", "ḍ") and len(rec["pada"]) > 1:
            # in pausa a final stop is voiceless (8.4.56 vāvasāne): tad → tat, yad → yat
            rec["pada"] = rec["pada"][:-1] + {"d": "t", "g": "k", "b": "p", "ḍ": "ṭ"}[rec["pada"][-1]]
    _ = builder
    sutra_texts = _hoist_sutra_texts(out_words)
    return {"schema": SCHEMA, "locus": locus, "text": bori["iast"], "bori_loci": bori["loci"],
            "split": {"padas": [w["pada"] for w in out_words], "tokens": split_tokens,
                      "gita_gita": next((c["tokens"] for c in cands if GG in (c.get("sources") or [])), None)},
            "words": out_words,
            "sutra_texts": sutra_texts,
            "provenance": {"engine": "prakriya scripts/gita_kit/grammar.py (Vidyut 0.4.0, non-authoritative), "
                                     "through the gitapipe venv worker",
                           "sutra_index": GS.rel(GS.ASHT_JSON) + " + clean readings (grammar_sutras.py)",
                           "affix_meanings": str(GS.AFFIX_MEANINGS.relative_to(GITA.parents[1])),
                           "commentaries": "not consulted: commentaries reach nothing before the witness stage",
                           "lexicon_genders": "Amarakośa, Śabdakalpadruma, Vācaspatya (Halāyudha, Vaijayantī where "
                                              "those give none); no Monier-Williams",
                           "seconds": round(time.perf_counter() - t0, 2)}}


_SYL = re.compile("ai|au|[aāiīuūṛṝḷeo]")


def _pada_starts(iast_text: str) -> set[int]:
    """BORI token indices that begin a pāda: each half-line (|) begins one; a ';' inside a half-line
    separates the triṣṭubh pādas; a 16-syllable half-line without ';' (anuṣṭubh) has its second pāda at
    the 9th syllable, when a token begins there."""
    out: set[int] = set()
    k = 0
    for half in [h for h in re.split(r"\|+", iast_text) if h.strip()]:
        for seg in half.split(";"):
            toks = [t for t in seg.split() if t]
            if not toks:
                continue
            out.add(k)
            sy = [len(_SYL.findall(t)) for t in toks]
            if ";" not in half and sum(sy) == 16:
                acc = 0
                for j, n in enumerate(sy):
                    if acc == 8:
                        out.add(k + j)
                    acc += n
            k += len(toks)
    return out


_GG_TV = re.compile("(?<=[dsś])ṭ")


def _clean_gg(c: dict) -> dict:
    """The gita/gita list writes v as ṭ after d, s, ś (sṭa-dharmaḥ, dṭija, viśṭa-rūpa, aiśṭaram: an encoding
    defect of that source; ṭ never follows those letters in Sanskrit). Its tokens are read with v."""
    if GG not in (c.get("sources") or []):
        return c
    return dict(c, tokens=[_GG_TV.sub("v", t) for t in c["tokens"]])


def _forms_of(r: dict) -> list[str]:
    return (r.get("rule") or {}).get("gloss_forms") or _gloss_forms(r)


def _hoist_sutra_texts(words: list[dict]) -> dict[str, dict]:
    """Each sūtra's Kāśikā, SK and LSK text once per verse: in the decodes, `kashika`, `sk` and `lsk`
    become the locus, and `sutra_texts[code]` holds {text, ashtadhyayi, kashika, sk, lsk} with the texts."""
    table: dict[str, dict] = {}

    def fix(rows: list[dict]) -> None:
        for x in rows:
            code = x.get("sutra")
            if not code:
                continue
            s = GS.sutra(code)
            if s and code not in table:
                table[code] = {k: s[k] for k in ("text", "ashtadhyayi", "kashika", "sk", "lsk")}
            for k in ("kashika", "sk", "lsk"):
                if isinstance(x.get(k), dict):
                    x[k] = x[k].get("locus")

    for w in words:
        decs = [w["decode"]] + [f.get("decode") for f in w["forks"]]
        for d in decs:
            if d:
                fix(d.get("steps") or [])
                fix(d.get("affix_meanings") or [])
    return dict(sorted(table.items(), key=lambda kv: tuple(int(x) for x in kv[0].split("."))))


def _order(rs: list[dict]) -> list[dict]:
    def k(r):
        return (bool(r["source"] and r["source"].startswith("rule") and not r.get("affix_rule")), r["kind"] == "samasa")
    return sorted(rs, key=k)


def _gloss_forms(r: dict) -> list[str]:
    if r.get("enclitic") or (r["stem"] in PERSONAL and (r["pausal"] or "") in ENCLITICS):
        return ENCLITIC_FULL.get((r["stem"], r["vibhakti"], r["vacana"]), [])
    return []


def _warrant(r: dict) -> str:
    """The grammatical warrant of a reading, without engine ids: a rule's own warrant, else the reading and the
    sūtras of its affixes, else what makes the form (a lexicon headword, a regular case form)."""
    if (r.get("rule") or {}).get("warrant"):
        return r["rule"]["warrant"]
    rows = [x for x in _affix_rows(r) if x.get("sutra") and x.get("kind") in ("kṛt", "taddhita", "sanādi")]
    if rows:
        return describe(r) + ": " + "; ".join(f"{x['sutra']} {x.get('artha') or ''}".strip() for x in rows[:3])
    if r["kind"] == "tinanta":
        rt = r["root"] or {}
        return f"{describe(r)}: Dhātupāṭha {rt.get('dp')} {rt.get('artha') or ''}".strip()
    lx = lexicon_entry(r["stem"])
    if lx:
        return f"{describe(r)}: a stem the lexicons list ({', '.join(w for w, v in lx['src'].items())})"
    if r["members"]:
        return f"{describe(r)}: a compound of words"
    return f"{describe(r)}: a regular form of the stem"


def _why_open(kind: str, opts: list[dict]) -> str:
    if kind == "root":
        roots = sorted({f"√{_plain_root(o['root'])}" for o in opts if o.get("root")})
        return (f"one form from {' and '.join(roots)}: both roots make it and the clause excludes neither by person, "
                "number, voice or government")
    if kind == "derivation":
        return ("the affixes make the same form with different meanings (their sūtras below); the form does not show "
                "which, and the lexicons do not exclude either")
    if kind == "meaning":
        return "the affix's sūtras allow each meaning; which one the verse means is a judgement of meaning"
    if any(o.get("kind") == "tinanta" for o in opts) and any(o.get("kind") != "tinanta" for o in opts):
        return ("a finite verb and a nominal read the same surface; the clause has no other finite verb that would "
                "exclude the verb, and no list joined by ca, agreement or sūtra condition excludes either")
    return ("different words or forms read the same surface; no agreement, government, sūtra condition or lexicon "
            "rule in the verse excludes one")


def _word_record(w: dict, words: list[dict], eng: Engine) -> dict:
    rs = _order(w["readings"])
    rec = {"i": w["i"], "form": w["form"], "pada": w["pada"], "bori_token": w["bori_token"], "analysis": None,
           "agreement": [], "decode": None, "forks": [], "status": "unresolved", "reason": None,
           "dispositions": w["disp"]}
    if not rs:
        rec["reason"] = "the engine gives no analysis and no rule applies"
        _extras(rec, w, None, None)
        return rec
    # one option per form reading; readings of the same form that differ only in how the stem is
    # derived (√yuj + ghañ or + gha) are its derivations
    groups: list[list[dict]] = []
    for r in rs:
        g = next((g for g in groups if _fkey(dict(g[0], linga=None)) == _fkey(dict(r, linga=None))), None)
        (g.append(r) if g else groups.append([r]))
    # one form from different roots (vac or vah; śiṣ or śās): one option per root
    root_split = False
    for k in range(len(groups) - 1, -1, -1):
        g = groups[k]
        if g[0]["kind"] == "tinanta" and len(_roots(g)) > 1:
            groups[k:k + 1] = [[r] for r in g]
            root_split = True
    groups = [_dedup_derivations(g) for g in groups]
    options = [_with_derivations(g) for g in groups]
    # readings of one meaning (the same stem and root, or the same verb) that differ only in case, number
    # or gender are one option; the others are recorded as its variants, not as forks
    mk = _meaning_keys(options, w["pada"])
    order: list = []
    for key in mk:
        if key not in order:
            order.append(key)
    mgroups = [[(o, g) for o, g, key in zip(options, groups, mk) if key == want] for want in order]
    agreement = {id(o): _agreement_of(o, words, w["i"]) for o in options}

    # the verse's verbs: words read only as finite verbs (a noun's verb homograph, āpaḥ ← √āp, does not count)
    vr = [r for x in words if x["readings"] and all(y["kind"] == "tinanta" for y in x["readings"]) for r in x["readings"]]
    verbs = [(r["purusha"], r["vacana"]) for r in vr]
    copula = [r for r in vr if (r["root"] or {}).get("root") in ("as", "bhū") and r["prayoga"] in ("kartari", None)]
    instrumental = any(x["readings"] and all(y["vibhakti"] == "tṛtīyā" for y in x["readings"]) for x in words)
    governs = any(r not in copula for r in vr) or any(
        (r["krt"] or {}).get("name") in ("ktvā", "lyap", "tumun", "śatṛ", "śānac") for x in words for r in x["readings"])

    def construable(o) -> bool:
        """The case has a construction in the verse: a nominative is the subject of a third-person verb of its
        number, or agrees with the subject of a first- or second-person verb (masculine), or is the predicate
        of a first- or second-person copula (balam … aham asmi); an accusative has a governor. Any reading
        where the verse has no verb."""
        if o["vibhakti"] == "dvitīyā":
            return governs
        if o["vibhakti"] == "caturthī":       # a dative needs an action in its clause (sampradāna, tādarthya)
            return any(x.get("half") == w.get("half") and any(y["kind"] == "tinanta" or (y["krt"] or {}).get("name")
                                                               in ("śatṛ", "śānac", "ktvā", "lyap", "tumun") for y in x["readings"])
                       for x in words if x is not w)
        if not verbs:
            return True
        if o["vibhakti"] != "prathamā":
            return True
        g = o.get("genders") or []
        if (o["krt"] or {}).get("name") in KRTYA | {"kta"} and instrumental:
            return True                  # a passive participle or kṛtya is the predicate (jñānam ākhyātaṃ mayā)
        return ("prathama", o["vacana"]) in verbs or any(r["purusha"] != "prathama" for r in copula) or (
            any(p != "prathama" and v == o["vacana"] for p, v in verbs) and (not g or bool(set(g) & set(PERSON_GENDER))))

    def salience(o) -> int:
        return (lexicon_entry(o["stem"]) or {}).get("n", 0) if not o["avyaya"] else 0

    def mod_like(o) -> bool:
        return _is_modifier(o) or bool((lexicon_entry(o["stem"]) or {}).get("adj")) and not o["avyaya"]

    def decided_agreement(o, modifier: bool) -> int:
        if mod_like(o) != modifier:
            return 0
        # a partner in the word's own clause (half-verse): agreement does not cross the clause
        return sum(1 for a in agreement[id(o)] if _decided(words[a["i"]]) and words[a["i"]].get("half") == w.get("half")
                   and not all((y["stem"] or "") in CLOSED_STEMS for y in words[a["i"]]["readings"])
                   and (modifier or any(_is_modifier(y) for y in words[a["i"]]["readings"])))

    def basic_of_doublet(o, mg) -> bool:
        return len({_okey(x["stem"] or "") for x, _ in mg}) > 1 and not o["krt"] and not o["avyaya"]

    telling = any(x.get("half") == w.get("half") and any(y["kind"] == "tinanta" and _plain_root(y["root"]) in TELLING
                                                          for y in x["readings"]) for x in words)

    def main_of(mg):
        # the main reading: of two stems, the plain one; a modifier a decided word agrees with; one whose case has a
        # construction in the verse; the stem the lexicons say most about (tejas over teja, kha over khā); a noun a
        # decided modifier agrees with; the engine's order
        best = max(range(len(mg)), key=lambda k: (basic_of_doublet(mg[k][0], mg),
                                                  decided_agreement(mg[k][0], True) > 0, construable(mg[k][0]),
                                                  mod_like(mg[k][0]) and bool(agreement[id(mg[k][0])]),
                                                  salience(mg[k][0]), decided_agreement(mg[k][0], False) > 0,
                                                  # of an enclitic's dative and genitive, the genitive (2.3.50 śeṣe, the
                                                  # residual relation) is listed first; the dative stays a case option
                                                  # — unless the clause has a verb of telling or giving, whose
                                                  # addressee is the sampradāna (1.4.32): vakṣyāmi te
                                                  not (mg[k][0]["stem"] in PERSONAL and mg[k][0]["vibhakti"] == "caturthī"
                                                       and not telling),
                                                  -k))
        return mg[best], [x for k, x in enumerate(mg) if k != best]

    def prune(head, rest):
        # a double of the head's stem (manas/mana, tejas/teja, pṛthivī/pṛthivi, jīvabhūta/jīvabhūtā) in the head's own
        # case and number, or one no lexicon lists, is no second reading of the word
        keep = []
        for o, g in rest:
            double = _okey(o["stem"] or "") != _okey(head["stem"] or "") and not o["avyaya"] \
                and _stem_meaning_key(o["stem"] or "") == _stem_meaning_key(head["stem"] or "")
            same_case = (o["vibhakti"], o["vacana"]) == (head["vibhakti"], head["vacana"])
            if double and (same_case or not lexicon_entry(o["stem"])):
                why = (f"{o['stem']} is a double of the stem {head['stem']} in its own case" if same_case else
                       f"{o['stem']} is a shortened double of {head['stem']} that no lexicon lists")
                for i in o["ids"]:
                    w["disp"][i] = f"dropped: {why}"
                w["elims"].append({"rule": "lexicon.stem-double", "premises": [why], "rejected": describe(o)})
                continue
            keep.append((o, g))
        return keep

    def variants_of(rest):
        return [{"reading": describe(o), "analysis": _public(o), "agreement": agreement[id(o)]} for o, _ in rest]

    def with_case_options(pub: dict, rest) -> dict:
        # the lexeme is decided, the case is not: every case the form allows, the main one first, each once
        if rest:
            opts, seen = [], {}
            for x in [pub] + [_public(o) for o, _ in rest]:
                c = {k: x.get(k) for k in ("stem", "vibhakti", "vacana", "linga", "linga_options", "avyaya")
                     if x.get(k) not in (None, False)}
                key = (c.get("stem"), c.get("vibhakti"), c.get("vacana"), c.get("avyaya"))
                if key in seen:
                    g = seen[key].setdefault("linga_options", [seen[key].pop("linga")] if seen[key].get("linga") else [])
                    for z in c.get("linga_options") or ([c["linga"]] if c.get("linga") else []):
                        if z not in g:
                            g.append(z)
                    continue
                seen[key] = c
                opts.append(c)
            if len(opts) > 1:
                pub["case_options"] = opts
        return pub

    heads = []
    for mg in mgroups:
        (head, hg), rest = main_of(mg)
        rest = prune(head, rest)
        heads.append(((head, hg), rest))
        for o, _ in rest:
            for i in o["ids"]:
                w["disp"][i] = (f"merged into {head['id']}: the same stem and meaning, another case, number or gender "
                                "of the form (a variant)")
    if len(heads) == 1:
        (r, g), rest = heads[0]
        rec.update(status="checked", analysis=with_case_options(_public(r), rest), decode=_decode(r, eng), agreement=agreement[id(r)],
                   reason="one reading remains" + (f" ({len(g)} derivations of it)" if len(g) > 1 else "")
                   + (f"; {len(rest)} other case/number/gender reading(s) of the same word are its variants" if rest else ""))
        rec["forks"] = _meaning_forks(r) + _derivation_forks(g)
        if rest:
            rec["variants"] = variants_of(rest)
        _set_members(rec, w, eng)
        drv = reading_derivation(r, g, rec["decode"], eng, rec.get("members"))
        if drv:
            rec["analysis"]["derivation"] = drv
        if w.get("case_role"):
            rec["case_role"] = rec["analysis"]["case_role"] = w["case_role"]
        _extras(rec, w, r, eng)
        return rec
    kind = "root" if root_split and all(o["kind"] == "tinanta" for o in options) else "analysis"
    for (r, g), rest in heads:
        fk = {"kind": kind, "reading": describe(r), "warrant": _warrant(r), "analysis": with_case_options(_public(r), rest),
              "decode": _decode(r, eng), "agreement": agreement[id(r)], "meaning_forks": _meaning_forks(r)}
        drv = reading_derivation(r, g, fk["decode"], eng, r["members"])
        if drv:
            fk["analysis"]["derivation"] = drv
        if rest:
            fk["variants"] = variants_of(rest)
        rec["forks"].append(fk)
    why = _why_open(kind, [h[0][0] for h in heads])
    for fk in rec["forks"]:
        fk["why_open"] = why
    rec.update(status="fork", reason=f"{len(heads)} readings of different meaning remain ({kind}: "
                                     + ("different words or forms" if kind == "analysis" else "one form from different roots") + ")")
    _set_members(rec, w, eng)
    _extras(rec, w, heads[0][0][0], eng)
    return rec


def _extras(rec: dict, w: dict, r: dict | None, eng: Engine | None) -> None:
    """The fields that settle or explain the word: eliminations with their premises, the ārṣa flag, the case
    meaning, the compound type, the formation, and every judgement left open (`open`, each with why_open)."""
    seen, el = set(), []
    for e in w.get("elims") or []:
        k = (e["rule"], e["rejected"])
        if k not in seen:
            seen.add(k)
            el.append(e)
    rec["eliminated"] = el
    a = rec.get("analysis") or next((f["analysis"] for f in rec["forks"] if f.get("analysis")), None)
    rules = [x.get("rule") for x in [rec.get("analysis")] + [f.get("analysis") for f in rec["forks"]] if x and x.get("rule")]
    ar = next((x for x in rules if (x.get("name") or "").startswith("ārṣa")), None)
    if ar:
        rec["arsha"] = {"name": ar["name"], "standard_form": ar.get("standard_form"), "warrant": ar.get("warrant")}
    if w.get("case_meaning"):
        rec["case_meaning"] = w["case_meaning"]
    if r is not None:
        comp = _compound(rec, w, a, r["_a"], eng)
        if comp:
            rec["compound"] = comp
            if rec.get("analysis"):
                rec["analysis"]["compound"] = comp
        rec["formation"] = _formation(a, rec.get("decode"))
    if a and a.get("root_decision"):
        rec["root_decision"] = a["root_decision"]
    for f in rec["forks"]:
        if f["kind"] in ("derivation", "meaning") and "why_open" not in f:
            f["why_open"] = _why_open(f["kind"], [])
    op = []
    if rec["status"] == "fork":
        op.append({"kind": rec["forks"][0]["kind"], "options": [f["reading"] for f in rec["forks"]],
                   "why_open": rec["forks"][0]["why_open"]})
    for x in [rec.get("analysis")] if rec.get("analysis") else []:
        if x.get("case_options"):
            op.append({"kind": "case", "options": [" ".join(str(c.get(k)) for k in ("stem", "vibhakti", "vacana") if c.get(k))
                                                   + (" avyaya" if c.get("avyaya") else "") for c in x["case_options"]],
                       "why_open": "the form is each of these; no governing verb, agreement or rule in the clause decides it"})
    for kind in ("derivation", "meaning"):
        fs = [f for f in rec["forks"] if f["kind"] == kind]
        if fs:
            op.append({"kind": kind, "options": [f["reading"] for f in fs], "why_open": fs[0]["why_open"]})
    if (rec.get("compound") or {}).get("type_candidates"):
        op.append({"kind": "compound type", "options": rec["compound"]["type_candidates"],
                   "why_open": rec["compound"]["why_open"]})
    if (rec.get("case_meaning") or {}).get("open"):
        op.append({"kind": "case meaning", "options": [x["meaning"] for x in rec["case_meaning"]["open"]],
                   "why_open": rec["case_meaning"]["why_open"]})
    rec["open"] = op


def _meaning_keys(options: list[dict], pada: str) -> list[tuple]:
    """What an option means: a verb by its root, prefixes, sanādi, tense/mood, person, number and voice
    (active, passive or middle); a noun by its stem (its derivations and root homonyms are listed on it). An indeclinable that is the surface itself and
    another option's case form (asaṃśayam beside asaṃśaya acc., sukham beside sukha) or verb form (asti
    beside √as) means what that option means."""
    def key(r):
        if (r.get("rule") or {}).get("name", "").startswith("ena-"):
            return ("n", "ena")              # enam of idam or of etad: the same anaphoric 'him, it' (2.4.34)
        rt = r["root"] or {}
        root = (rt.get("root"), tuple(rt.get("upasargas") or []), tuple(rt.get("sanadi") or []))
        if r["kind"] == "tinanta":       # dur-/dus-, nir-/nis- are one prefix
            ups = tuple({"dur": "dus", "nir": "nis"}.get(u, u) for u in root[1])
            return ("v", (root[0], ups, root[2]), r["lakara"], r["purusha"], r["vacana"], r["prayoga"])
        return ("n", _stem_meaning_key(r["stem"] or r["pausal"] or ""))
    out = []
    for r in options:
        k = key(r)
        if r["avyaya"] and not any((r["krt"], r["taddhita"], r["root"])):
            surf = {_nkey(pada), _nkey(pada + "ḥ")}          # sa, eṣa for saḥ, eṣaḥ (6.1.132)
            host = next((o for o in options if not o["avyaya"] and o is not r
                         and _nkey(r["stem"] or "") in surf and _nkey(o["pausal"] or "") in surf), None)
            k = key(host) if host else ("a", _nkey(r["stem"]))
        out.append(k)
    return out


def _stem_meaning_key(st: str) -> str:
    """Spellings of one stem: a + ṛ as ar (bharataṛṣabha), the feminine ā/ī as a/i (prabha f. = prabhā,
    pṛthivī/pṛthivi), the thematic double of a consonant stem (teja = tejas, tapa = tapas, janma = janman,
    pada = pad in Monier-Williams)."""
    k = _okey(C.nfc(st).replace("aṛ", "ar").replace("āṛ", "ār"))
    k = re.sub("(?:aH|as|an)$", "a", k)                  # tejas/teja, janman/janma
    k = re.sub("ā$", "a", re.sub("ī$", "i", k))
    return k + "a" if k[-1:] and k[-1] not in "aiuṛeo" else k      # pad/pada, sampad/saṃpada


def _set_members(rec: dict, w: dict, eng: Engine) -> None:
    """`members`: the member stems of a compound word, from the engine's samāsa analysis of the reading, else
    from the members the gita/gita list writes (āsakta-manāḥ → āsakta, manas), analysed by the engine."""
    a = rec.get("analysis") or next((f["analysis"] for f in rec["forks"] if f.get("analysis")), None) or {}
    mem = [m.replace("-", "") for m in a.get("members") or [] if m]
    if not mem and w.get("hint") and len(w["hint"]) > 1:
        cands = [x for x in eng.analyze("-".join(w["hint"])) if x.get("kind") == "samasa" and x.get("members")]
        best = next((x for x in cands if x.get("vibhakti") == a.get("vibhakti") and x.get("vacana") == a.get("vacana")),
                    cands[0] if cands else None)
        if best:
            mem = [C.nfc(m.get("stem") or "") for m in best["members"] if isinstance(m, dict) and m.get("stem")]
    mem = [m for m in mem if m]
    if mem and mem[-1] in AFFIX_MEMBERS:          # bala-vat, buddhi-mat, para-tara: a taddhita, not a compound
        mem = []
    # an aluk pronoun first member read as a stem in -an (ahan + kāra for ahaṃkāra): the -am form the word writes
    if mem and mem[0].endswith("an") and mem[0][:-1] + "m" in ("aham", "tvam") and \
            C.nfc(w.get("pada") or "").startswith(mem[0][:-1] + "ṃ"):
        mem[0] = mem[0][:-1] + "m"
        if a.get("members"):
            a["members"] = mem
    if len(mem) > 1:
        rec["members"] = mem


def _roots(g: list[dict]) -> set:
    return {((r["root"] or {}).get("root"), tuple((r["root"] or {}).get("upasargas") or [])) for r in g if r["root"]}


def _dedup_derivations(g: list[dict]) -> list[dict]:
    """One derivation per (root, prefixes, sanādi, affix, members): byte-identical twins (rasa √rasa + ac twice) and
    the plain-stem twin of a compound reading (asaṃśaya beside a + saṃśaya) are one derivation."""
    out, keys = [], {}
    for r in g:
        k = _dkey(r)
        if k in keys:
            keys[k]["ids"] += [i for i in r["ids"] if i not in keys[k]["ids"]]
            continue
        keys[k] = r
        out.append(r)
    # a plain stem beside its compound reading: one reading. A stem a lexicon lists as a headword (anala, ahaṃkāra,
    # asaṃśaya) stays the plain word and carries the members; one no lexicon lists (savijñāna) is the compound
    drop = []
    for r in out:
        if any((r["root"], r["krt"], r["taddhita"], r["members"])) or r in drop:
            continue
        comp = [y for y in out if y is not r and y["members"] and _okey(y["stem"] or "") == _okey(r["stem"] or "")]
        if not comp:
            continue
        if lexicon_entry(r["stem"]):
            r["members"] = comp[0]["members"]
            for y in comp:
                r["ids"] += y["ids"]
            drop += comp
        else:
            comp[0]["ids"] += r["ids"]
            drop.append(r)
    return [r for r in out if not any(r is d for d in drop)]


def _with_derivations(g: list[dict]) -> dict:
    """The group's first reading (engine or sūtra rule before a fallback rule, the affix the lexicons' etymology of
    the stem names, a verified affix, no sanādi), with the others as its derivations."""
    table = GS._affix_table().get("krt") or {}

    def named(r):
        k = (r["krt"] or {}).get("name") or (r["taddhita"] or {}).get("name")
        return bool(k) and any(k in e["affixes"] for e in _lexicon_etymology(r["stem"] or ""))

    def lrank(r):
        lr = sorted(_lexicon_roots(r["stem"] or ""), key=lambda c: -len(c[1]))
        dps = [d for d, _ in lr]
        dp = (r["root"] or {}).get("dp")
        return dps.index(dp) if dp in dps else 99

    def pref(r):
        return (bool(r["source"] and r["source"].startswith("rule") and not r.get("affix_rule")), not named(r), lrank(r),
                bool(r["krt"]) and r["krt"]["name"] not in table, bool((r["root"] or {}).get("sanadi")))
    g.sort(key=pref)
    head = dict(g[0])
    gs = []
    for r in g:
        gs += [x for x in (r.get("genders") or []) if x not in gs]
    head["genders"] = gs
    if len(g) > 1:
        head["derivations"] = [{"id": r["id"], "ids": r["ids"], "reading": describe(r), "root": r["root"], "krt": r["krt"],
                                "taddhita": r["taddhita"], "members": r["members"], "source": r["source"],
                                "lexicon_names_affix": named(r),
                                "affix_meanings": [{k: v for k, v in x.items() if k != "kashika"} for x in _affix_rows(r)
                                                   if x.get("kind") in ("kṛt", "taddhita", "sanādi")]}
                               for r in g]
    return head


def _derivation_forks(g: list[dict]) -> list[dict]:
    if len(g) < 2:
        return []
    return [{"kind": "derivation", "reading": describe(r), "warrant": _warrant(r)} for r in g]


# ---------------------------------------------------------------- build
_ENGINE: Engine | None = None


def _default_engine() -> Engine:
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = Engine()
    return _ENGINE


def all_loci() -> list[str]:
    return [f"{ch}.{v}" for ch in sorted(C.VERSE_COUNTS) for v in range(1, C.VERSE_COUNTS[ch] + 1)]


def record_path(locus: str) -> Path:
    return VERSES_DIR / f"{locus}.json"


def _build_one(locus: str) -> tuple[str, float, str | None]:
    t = time.perf_counter()
    try:
        rec = verse_grammar(locus)
    except Exception as e:  # noqa: BLE001 - recorded per verse, never silent
        return locus, time.perf_counter() - t, f"{type(e).__name__}: {e}"
    record_path(locus).write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
    return locus, time.perf_counter() - t, None


def build(loci: list[str] | None = None, workers: int = 0, log=print) -> dict:
    loci = loci or all_loci()
    VERSES_DIR.mkdir(parents=True, exist_ok=True)
    if not GS.INDEX_PATH.is_file():
        GS.build_index()
    t0 = time.perf_counter()
    workers = workers or min(8, os.cpu_count() or 2)
    res = []
    if workers <= 1:
        for l in loci:
            res.append(_build_one(l))
    else:
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("spawn")) as ex:
            for r in ex.map(_build_one, loci, chunksize=4):
                res.append(r)
                if len(res) % 50 == 0:
                    log(f"  {len(res)}/{len(loci)} verses, {time.perf_counter() - t0:.0f}s")
    errors = {l: e for l, _, e in res if e}
    manifest = {"schema": SCHEMA, "verses": len(loci), "built": len(loci) - len(errors), "errors": errors,
                "wall_seconds": round(time.perf_counter() - t0, 1), "workers": workers,
                "verse_seconds_sum": round(sum(s for _, s, _ in res), 1),
                "slowest": sorted(((l, round(s, 2)) for l, s, _ in res), key=lambda x: -x[1])[:5]}
    if loci == all_loci():
        manifest.update(summary(loci))
        (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def load(locus: str) -> dict:
    """The built record of `locus` (verse_grammar's output, written by build)."""
    ch, v = _parse_locus(locus)
    p = record_path(f"{ch}.{v}")
    if not p.is_file():
        raise FileNotFoundError(f"{p} missing: run `grammar.py build`")
    return json.loads(p.read_text(encoding="utf-8"))


# disposition texts that name a stem, grouped by rule for the manifest's summary
_DISP_CLASSES = [(r"^dropped: \S+ is \S+ in the lexicons .*", "dropped: a gender the lexicons do not give the stem"),
                 (r"^dropped: the stem \S+ is in no lexicon .*",
                  "dropped: a stem no lexicon lists and no productive rule forms (unavailable), beside a listed reading"),
                 (r"^dropped: the compound stem \S+ is in no lexicon.*",
                  "dropped: a compound no lexicon lists with a member that is no word, beside a listed or derived reading"),
                 (r"^dropped: \S+ is a rare word .*", "dropped: a rare word beside an absolutive or infinitive"),
                 (r"^dropped: \S+ is a (shortened )?double of .*", "dropped: a double of the head stem (lexicon.stem-double)"),
                 (r"^dropped: \S+ is written without the visarga.*", "dropped: a visarga form the sandhi excludes (8.2.66, 8.3.15)"),
                 (r"^dropped: gha makes a masculine noun.*", "dropped: gha makes masculine nouns only (3.3.118)"),
                 (r"^dropped: kṛt aṇ is introduced.*", "dropped: kṛt aṇ needs an upapada (3.2.1)"),
                 (r"^dropped: \S+ shows vṛddhi of .*", "dropped: vṛddhi needs a ñit/ṇit affix (7.2.115–116)"),
                 (r"^dropped: after √\S+ \(ṛ/u-final\) ap replaces ghañ.*", "dropped: ap replaces ghañ (3.3.57)"),
                 (r"^dropped: √\S+ \S+ gives the same form as .*", "dropped: root.decision (the Dhātuvṛttis' entry)"),
                 (r"^dropped: ([a-z]+\.[\w.-]+): .*", r"dropped: \1"),
                 (r"(a stem equal to the surface, which is a case form of) \S+", r"\1 another stem"),
                 (r"prohibitive mā \(word \d+\)", "prohibitive mā")]


def summary(loci: list[str]) -> dict:
    st = {"checked": 0, "fork": 0, "unresolved": 0}
    kinds: dict[str, int] = {}
    n = 0
    dropped: dict[str, int] = {}
    for l in loci:
        p = record_path(l)
        if not p.is_file():
            continue
        r = json.loads(p.read_text(encoding="utf-8"))
        for w in r["words"]:
            n += 1
            st[w["status"]] += 1
            for f in w["forks"]:
                if f["kind"] != "meaning":
                    kinds[f["kind"]] = kinds.get(f["kind"], 0) + 1
            for d in w["dispositions"].values():
                k = "merged: " + d.split(": ", 1)[1] if d.startswith("merged") else d
                for pat, by in _DISP_CLASSES:
                    k = re.sub(pat, by, k)
                dropped[k] = dropped.get(k, 0) + 1
    return {"words": n, "status": st, "fork_options_by_kind": kinds, "dispositions": dict(sorted(dropped.items(), key=lambda kv: -kv[1]))}


# ---------------------------------------------------------------- split measure (study measure700c.py)
_MFUNC = {"ca", "eva", "iti", "iva", "api", "na", "iha", "tu", "hi", "vā", "cit", "cana", "aham", "idam", "iyam", "ayam",
          "asmi", "asi", "u", "atha", "tat", "yat", "te", "me", "sa", "saḥ", "tvam", "evam", "yaḥ", "kaḥ", "kim", "ha",
          "punaḥ", "ataḥ", "nu", "khalu", "vai", "etat", "enam", "imam", "mām", "tam", "tām"}


def split_flags(padas: list[str], gg: list[str] | None, unanalysed: set[int] = frozenset()) -> dict[int, str]:
    """The study's implausible-split flags (measure700c.py, unchanged method): each pada of a split
    compared with the gita/gita word list after normalising nasals and final t/d/n, joining hyphenated
    members by vowel sandhi, and treating gita/gita's splitting of compounds and particles as benign.
    Kinds: over-split, under-split (vowel fusion with a particle), visarga, form, unanalysed."""
    def smod(t: str) -> str:              # measure700c.py `mod` (keeps compound hyphens)
        t = C.nfc(t).lower().replace("'", "").replace("’", "")
        t = re.sub("[ṃṅñṇnm](?=[kgcjṭḍtdpbśṣsyrlvh-])", "M", t)
        t = re.sub("[mṃ]$", "M", t)
        t = re.sub("[dn]$", "t", t)
        return re.sub("[gṅ]$", "k", t)
    fn = {smod(x) for x in _MFUNC}
    fl = {i: "unanalysed" for i in unanalysed}
    if not gg:
        return fl
    a = [smod(x).replace("-", "") for x in padas]
    b = [smod(x) for x in gg]
    import difflib
    sm = difflib.SequenceMatcher(a=a, b=[x.replace("-", "") for x in b], autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        n1, n2 = i2 - i1, j2 - j1
        A, B = a[i1:i2], b[j1:j2]
        if n1 == 0:
            continue
        if n1 < n2:
            fused = _joinv([x.replace("-", "") for x in B]) != "".join(x.replace("-", "") for x in B)
            if fused and any(x.replace("-", "") in fn for x in B) and _skel("".join(A)) == _skel("-".join(x.replace("-", "") for x in B)):
                for i in range(i1, i2):
                    fl.setdefault(i, "under-split (gg: %s)" % " ".join(gg[j1:j2]))
        elif n1 > n2:
            content = [x for x in A if x not in fn]
            if len(content) <= 1 and _skel("-".join(A)) == _skel("-".join(B)):
                continue
            for i in range(i1, i2):
                fl.setdefault(i, "over-split (gg: %s)" % " ".join(gg[j1:j2]))
        else:
            for k in range(n1):
                x, y = A[k], B[k]
                if x == y.replace("-", ""):
                    continue
                if _skel(x) == _skel(y) and "-" in y:
                    continue
                if x + "ḥ" == y.replace("-", "") and x in ("sa", "eṣa"):
                    continue
                if _skel(x) == _skel(y) and x.replace("ḥ", "") == y.replace("ḥ", "").replace("-", ""):
                    fl.setdefault(i1 + k, "visarga (gg: %s)" % gg[j1 + k])
                    continue
                fl.setdefault(i1 + k, "form (gg: %s)" % gg[j1 + k])
    return fl


def measure_splits(source: str = "records") -> dict:
    """Implausible-split count over the 700 verses: `records` (this module's splits) or `packets`
    (the stage-A primary split, the study's baseline: 379 verses, 819 padas)."""
    counts = {"verses": 0, "padas": 0, "verses_flagged": 0, "padas_flagged": 0}
    kinds: dict[str, int] = {}
    per: dict[str, list] = {}
    for l in all_loci():
        if source == "packets":
            d = json.loads((C.PIPE / "packets/verses" / f"{l}.json").read_text(encoding="utf-8"))
            prim = next(s for s in d["split_candidates"] if s["id"] == d["primary_split"])
            padas = prim["tokens"]
            gg = next((s["tokens"] for s in d["split_candidates"] if GG in s["sources"]), None)
            if gg and GG in prim["sources"]:
                gg = None                      # the study did not compare a primary split that is gita/gita's
            un = {i for i, t in enumerate(padas)
                  if not ((d["forms"].get(t) or d["forms"].get(t.replace("-", "")) or {}).get("all_ids"))}
        else:
            r = load(l)
            padas = [w["pada"] for w in r["words"]]
            gg = r["split"].get("gita_gita")
            un = {w["i"] for w in r["words"] if w["status"] == "unresolved"}
        fl = split_flags(padas, gg, un)
        counts["verses"] += 1
        counts["padas"] += len(padas)
        counts["padas_flagged"] += len(fl)
        counts["verses_flagged"] += bool(fl)
        for why in fl.values():
            k = why.split(" ")[0]
            kinds[k] = kinds.get(k, 0) + 1
        if fl:
            per[l] = sorted({(padas[i], why) for i, why in fl.items()})
    return {**counts, "kinds": kinds, "flagged": per}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Gītā grammar records (spec §2.1).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("verse", help="compute and print one verse's record")
    s.add_argument("locus")
    s.add_argument("--brief", action="store_true", help="one line per word")
    s = sub.add_parser("show", help="print a built record")
    s.add_argument("locus")
    s.add_argument("--brief", action="store_true")
    s = sub.add_parser("measure", help="implausible-split count over 700 verses (study method)")
    s.add_argument("--source", choices=("records", "packets"), default="records")
    s = sub.add_parser("build", help="build records into internal/gita_pipeline/sources/grammar/verses/")
    s.add_argument("--loci", help="comma-separated loci (default: all 700)")
    s.add_argument("--chapters", help="comma-separated chapters")
    s.add_argument("--workers", type=int, default=0)
    a = ap.parse_args(argv)
    if a.cmd == "measure":
        r = measure_splits(a.source)
        print(json.dumps({k: v for k, v in r.items() if k != "flagged"}, ensure_ascii=False, indent=1))
        return
    if a.cmd in ("verse", "show"):
        rec = verse_grammar(a.locus) if a.cmd == "verse" else load(a.locus)
        print(brief(rec) if a.brief else json.dumps(rec, ensure_ascii=False, indent=1))
        return
    loci = None
    if a.loci:
        loci = [x.strip() for x in a.loci.split(",") if x.strip()]
    elif a.chapters:
        chs = {int(x) for x in a.chapters.split(",")}
        loci = [l for l in all_loci() if int(l.split(".")[0]) in chs]
    print(json.dumps(build(loci, a.workers), ensure_ascii=False, indent=1))


def brief(rec: dict) -> str:
    lines = [f"{rec['locus']}  {' '.join(rec['split']['padas'])}"]
    for w in rec["words"]:
        if w["status"] == "checked":
            from_ = describe_public(w["analysis"])
            lines.append(f"  {w['i']:2d} {w['pada']:22s} checked  {from_}" + (f"  [+{len(w['forks'])} meaning]" if w["forks"] else ""))
        elif w["status"] == "fork":
            lines.append(f"  {w['i']:2d} {w['pada']:22s} FORK     " + " | ".join(f"{f['kind'][0]}:{f['reading']}" for f in w["forks"]))
        else:
            lines.append(f"  {w['i']:2d} {w['pada']:22s} UNRESOLVED {w['reason']}")
    return "\n".join(lines)


def describe_public(a: dict) -> str:
    r = dict(a)
    r.setdefault("rule", None)
    return describe(r)


if __name__ == "__main__":
    main()
