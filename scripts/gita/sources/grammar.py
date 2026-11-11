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
              "status": "checked"|"fork"|"unresolved", "reason", "gloss_decision"?,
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
   where no reading has the -n form (8.4.45: yuñjan); the noun's gender from Monier-Williams
   (`lexicon_entry`; an adjective, compound or participle by its own entry, the adverbial neuter accusative
   kept); stems MW lacks yield to listed or derived ones; a rare MW word yields to an absolutive or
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
import unicodedata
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


# ---------------------------------------------------------------- lexicon genders (Monier-Williams)
MW_JSON = C.PRAKRIYA / "sources/raw/upstream_data/kosha/mw.json"
MW_INDEX = OUT_DIR / "mw_genders.json"
_MW_HEAD = re.compile(r"^\s*(?:\d+\.\s*)?(\S+)\s+(?:[a-z]\s+)?(?:\(\S*\)\s*)?"
                      r"(mfn|mf\([^)]*\)n|m\.?f\.?n|mf|mn|fn|m|f|n|ind)\.")
_MW_GENDER = {"m": "puṃliṅga", "f": "strīliṅga", "n": "napuṃsakaliṅga"}


def _lex_key(stem: str) -> str:
    """A stem's lexicon key: NFC, hyphens dropped, a nasal before a consonant as anusvāra (MW writes अंश,
    the engine aṅśa or aṃśa)."""
    s = C.nfc(stem or "").replace("-", "")
    return re.sub("[ṃṅñṇnm](?=[kgcjṭḍtdpbśṣsyrlvh])", "ṃ", s)


@lru_cache(maxsize=1)
def _mw_genders() -> dict[str, dict]:
    """Monier-Williams headwords (prakriya sources/raw/upstream_data/kosha/mw.json) → the genders its
    entries give: {"g": [liṅga ...], "adj": an entry 'mfn.', "noun": an entry m./f./n., "ind": an
    'ind.' entry, "n": the number of its entry lines (how much MW has to say: tejas 30, teja 3)}.
    Built once into the grammar store (mw_genders.json)."""
    if MW_INDEX.is_file():
        return json.loads(MW_INDEX.read_text(encoding="utf-8"))
    d = json.loads(MW_JSON.read_text(encoding="utf-8"))["data"]
    text = d["text"]
    out: dict[str, dict] = {}
    for hw, ids in d["words"].items():
        rec = {"g": set(), "adj": False, "noun": False, "ind": False, "n": len(ids.split(","))}
        for i in ids.split(","):
            t = (text.get(i) or [""])[0]
            m = _MW_HEAD.match(t) if t[:1] != " " else None
            if not m:
                continue
            tag = m.group(2).replace(".", "")
            if tag == "ind":
                rec["ind"] = True
            elif tag.startswith("mf") and tag.endswith("n") or tag == "mfn":
                rec["adj"] = True
                rec["g"].update(_MW_GENDER.values())
            else:
                rec["noun"] = True
                rec["g"].update(_MW_GENDER[c] for c in tag)
        if rec["g"] or rec["ind"]:
            k = _lex_key(GS.iast(hw))
            o = out.setdefault(k, {"g": [], "adj": False, "noun": False, "ind": False, "n": 0})
            o["g"] = sorted(set(o["g"]) | rec["g"])
            o["n"] += rec["n"]
            for f in ("adj", "noun", "ind"):
                o[f] = o[f] or rec[f]
    MW_INDEX.parent.mkdir(parents=True, exist_ok=True)
    tmp = MW_INDEX.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, MW_INDEX)
    return out


def lexicon_entry(stem: str | None) -> dict | None:
    """The MW gender record of a stem, or None when MW has no gendered or 'ind.' entry for it."""
    return _mw_genders().get(_lex_key(stem or "")) if stem else None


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
        return self.o.split(locus)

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


# ---------------------------------------------------------------- commentary evidence
@lru_cache(maxsize=64)
def _commentary(ch: int, v: int) -> dict:
    """Per author: the normalised tokens of his comment on CH.V outside his quotation of the verse
    (lookup.py clause splitter and mūla test), their sandhi signatures, and the words he addresses
    with 'he'."""
    lk = C.import_lookup()
    half: dict[str, list[str]] = {}
    for p in lk.verse_padas(ch, v):
        half.setdefault(p["half"], []).append(p["pada"])
    authors: dict[str, dict] = {}
    for src in lk._commentary_sources(ch, v):
        a = authors.setdefault(src["author"], {"tokens": set(), "sigs": set(), "all_tokens": set(), "he": set()})
        for _, text in src["segments"]:
            norm = lk.norm_sa(text)
            toks = lk.sa_tokens(norm)
            a["all_tokens"].update(toks)
            for i, t in enumerate(toks[:-1]):
                if t == "he":
                    a["he"].add(lk.sa_sig(toks[i + 1])[0])
            for x, y in lk.clauses_of(text):
                cn = lk.norm_sa(text[x:y])
                ct = lk.sa_tokens(cn)
                if lk._quotes_mula(cn, ct, half):
                    continue
                a["tokens"].update(ct)
                a["sigs"].update(lk.sa_sig(t) for t in ct)
    by_token: list[dict[str, set]] = []
    try:
        gl = lk.gloss_lookup(f"{ch}.{v}")
        for p in gl.get("padas") or []:
            d: dict[str, set] = {}
            for g in p.get("glosses") or []:
                d.setdefault(g["author"], set()).update(lk.sa_tokens(lk.norm_sa(g.get("clause") or "")))
            by_token.append(d)
    except BaseException:  # noqa: BLE001 - lookup raises SystemExit for a verse without commentary
        by_token = []
    return {"authors": authors, "by_token": by_token}


def _writers(pada: str, comm: dict) -> set[str]:
    lk = C.import_lookup()
    sig = lk.sa_sig(pada.replace("-", ""))
    return {name for name, a in comm["authors"].items() if sig in a["sigs"]}


def _gloss_hits(forms: list[str], comm: dict, token: int) -> list[str]:
    """Authors whose gloss clauses on BORI token `token` (lookup.py gloss) contain one of `forms`."""
    lk = C.import_lookup()
    keys = {lk.norm_sa(f) for f in forms}
    bt = comm["by_token"][token] if 0 <= token < len(comm["by_token"]) else {}
    return sorted(name for name, toks in bt.items() if keys & toks)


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
        if _nm(a.get("krt")) in ROOT_NOUN_KRT or a.get("source") == "vidyut-kosha-members" or a.get("kind") == "tinanta":
            return False
        if a.get("avyaya"):                # naiva, nāpi: particle groups the lexicon lists stay splittable
            return False
        lx = lexicon_entry(a.get("stem"))
        return bool(lx and lx["g"]) or (_nm(a.get("krt")) in PARTICIPLE_KRT and bool(a.get("dhatu")))
    return any(known(a) for a in eng.analyze(pada))


def _analysable(pada: str, eng: Engine) -> bool:
    rs = _all_readings(pada, eng)
    return any(_nm(a.get("krt")) not in ROOT_NOUN_KRT for a in rs) or _arsha_candidates(pada, eng) != []


def _token_options(locus: str, iast_text: str, cands: list[dict], eng: Engine, comm: dict) -> list[dict]:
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
                # a joined form some candidate keeps whole and a commentator writes (karmānubandhīni)
                single = {k[0] for k, o_ in opts[t].items() if len(k) == 1
                          and any(_writers(v[0], comm) for v in o_["variants"] if len(v) == 1)}
                for p in pieces[1:]:
                    left = merged[-1].split("-")[-1]
                    content = _okey(left) not in func and _okey(p) not in func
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
            wcount = [len(_writers(p, comm)) for p in spell]
            writers = min(wcount, default=0)
            # gita/gita decides the segmentation; among spellings of one segmentation (purāṇī/purāṇi,
            # oṣadhīḥ/auṣadhīḥ, yathā/yathāḥ) the commentators' spelling decides, gita/gita only on a tie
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
            score = (ok, cls_gg, nf, valid, closed, sum(wcount), o["gg"], -len(spell), -o["rank"])
            scored.append({"key": k, "padas": spell, "variants": o["variants"], "sources": sorted(o["sources"]),
                           "gg": o["gg"], "analysable": ok, "particles": nf, "writers": writers, "score": score})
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
    if o["writers"]:
        return f"written by {o['writers']} commentators"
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
            bits.append(f"from {pre + '-' if pre else ''}√{rt['root']}" + (f" + {r['krt']['name']}" if r["krt"] else ""))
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


def _readings(pada: str, variants: list[str], member_hint: list[str] | None, eng: Engine,
              comm: dict, prev: str | None = None, nxt: str | None = None,
              pada_initial: bool = False) -> tuple[list[dict], dict]:
    """The pada's readings after the per-word rules (method 2–3); dispositions of every id."""
    raw: dict[str, dict] = {}
    from_members: set[str] = set()          # readings of a spelling with the members marked (mat-āśrayaḥ)
    for v in [pada] + [x for x in variants if x != pada]:
        for a in eng.analyze(v):
            raw.setdefault(a["id"], a)
            if "-" in v:
                from_members.add(a["id"])
    disp: dict[str, str] = {}
    rs = [_reading(a) for a in raw.values()]
    rules = [_reading(b) for b in _tasil(pada) + _arsha_candidates(pada, eng) + _mang(pada, prev, eng)
             + _gana_avyaya(pada, [raw[i] for i in raw]) + _ena(pada, [raw[i] for i in raw])]
    for x in rules:
        x["rule"] = x["_a"]["rule"]
    rs += [_reading(dict(_karmakartr(r["_a"]))) for r in rs if r["kind"] == "tinanta" and r["prayoga"] == "karmaṇi"]
    for x in rs:
        if x["_a"].get("rule"):
            x["rule"] = x["_a"]["rule"]
    rs += rules

    def drop(xs, why):
        for x in xs:
            disp[x["id"]] = f"dropped: {why}"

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

        def same(x):
            pz = pk(x["pausal"])
            return (pz in spellings or x["id"] in from_members
                    or (x["stem"] in ("tad", "etad") and pz == pk(pada) + "ḥ"))   # sa, eṣa before a consonant (6.1.132)
        other = [x for x in rs if x["pausal"] and not same(x) and not x["source"].startswith("rule")]
        if len(other) < len(rs):
            drop(other, "a reading of another word form than the split's pada")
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
            drop(alt, "a reading of a spelling the split did not choose (another vowel length or junction)")
            rs = [x for x in rs if x not in alt]
    # the gender an affix fixes
    badg = [x for x in rs if x["krt"] and x["krt"]["name"] in KRT_GENDER and x["linga"]
            and x["linga"] != KRT_GENDER[x["krt"]["name"]][0] and not x["members"]]
    for x in badg:
        disp[x["id"]] = f"dropped: {x['krt']['name']} makes a {KRT_GENDER[x['krt']['name']][0]} noun ({KRT_GENDER[x['krt']['name']][1]})"
    rs = [x for x in rs if x not in badg]
    # a ṭāp/ṅīp stem (4.1.4 ajādyataṣ ṭāp, 4.1.5 ṛnnebhyo ṅīp …) makes a feminine word: ādityā, śaṅkhā, devā
    # read as masculine, hastinī, sakhī, dehī as neuter are not forms of anything
    ny = [x for x in rs if x["nyap"] and x["linga"] and x["linga"] != "strīliṅga"]
    if ny and len(ny) < len(rs):
        drop(ny, "a ṭāp/ṅīp (feminine) stem read in another gender (4.1.3 striyām)")
        rs = [x for x in rs if x not in ny]
    # the stem a derived reading names must produce the form in its case: mugdha (√muh + kta) does not
    # give mūḍhāḥ, pralā (pra-√lī + gha) does not give pralayaḥ; the engine's derivation went another way
    bad_stem = [x for x in rs if not x["source"].startswith("rule") and _stem_mismatch(x, eng)]
    covered = [x for x in bad_stem if any(y not in bad_stem and y["vibhakti"] == x["vibhakti"] and y["vacana"] == x["vacana"]
                                          for y in rs)]
    if covered:
        drop(covered, "the named stem does not produce this form in this case (paradigm check); another stem does")
        rs = [x for x in rs if x not in covered]
    # a bare stem that is the surface itself, where the surface is a regular case form of the word's other
    # stem: karmaṇi is the locative of karman, not a stem karmaṇi
    bare = [x for x in rs if x["kind"] == "subanta" and not any((x["root"], x["krt"], x["taddhita"], x["members"]))
            and _okey(x["stem"] or "") == _okey(pada) and x["vibhakti"]]
    infl = [y for y in rs if y not in bare and y["stem"] and _okey(y["stem"]) != _okey(pada) and not y["avyaya"]
            and y["kind"] != "tinanta" and _okey(y["pausal"] or "") == _okey(pada)]
    if bare and infl:
        drop(bare, f"a stem equal to the surface, which is a case form of {infl[0]['stem']}")
        rs = [x for x in rs if x not in bare]
    # 8.1.17 padāt, 8.1.18 anudāttaṃ sarvam apādādau: the enclitics me, te, mā, naḥ, vaḥ, nau, vām, tvā
    # never begin a pāda (mā karmaphalahetur bhūḥ: mā is the particle)
    if pada_initial:
        enc = [x for x in rs if x["enclitic"] or (x["stem"] in PERSONAL and (x["pausal"] or "") in ENCLITICS)]
        if enc and len(enc) < len(rs):
            drop(enc, "an enclitic at the start of a pāda (8.1.18 apādādau)")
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
            drop(openc, "an open-class homograph of a nipāta or pronoun (1.4.57, 1.1.27)")
            rs = [x for x in rs if x not in openc]
    # an affix that needs an upapada the word lacks
    up = [x for x in rs if x["krt"] and x["krt"]["name"] in KRT_UPAPADA
          and not any((x["stem"] or "").startswith(u) for u in KRT_UPAPADA[x["krt"]["name"]][0])]
    for x in up:
        disp[x["id"]] = f"dropped: {x['krt']['name']} needs an upapada ({KRT_UPAPADA[x['krt']['name']][1]})"
    rs = [x for x in rs if x not in up]
    # root nouns and name-only affixes only when nothing else fits
    rn = [x for x in rs if x["krt"] and x["krt"]["name"] in ROOT_NOUN_KRT]
    if len(rn) < len(rs):
        drop(rn, "kvip/vic root noun while another reading fits")
        rs = [x for x in rs if x not in rn]
    nm = [x for x in rs if x["krt"] and x["krt"]["name"] in NAME_ONLY_KRT]
    if len(nm) < len(rs):
        drop(nm, "ktic forms names only (3.3.174 ktic ktau ca saṃjñāyām) and another reading fits")
        rs = [x for x in rs if x not in nm]
    # a derivation that does not reproduce the form, when one that does exists (engine readings)
    nd = [x for x in rs if x["derivable"] is False and not x["source"].startswith("rule")]
    if len(nd) < len(rs):
        drop(nd, "the engine's derivation does not reproduce the form")
        rs = [x for x in rs if x not in nd]
    # vocatives only at an address
    voc = [x for x in rs if x["vibhakti"] == "sambodhana"]
    addressed = bool(_writers_he(pada, comm))
    if voc and len(voc) < len(rs) and not addressed:
        drop(voc, "vocative where no commentator addresses the word and another reading fits")
        rs = [x for x in rs if x not in voc]
    elif voc and addressed:
        nonvoc = [x for x in rs if x["vibhakti"] != "sambodhana" and x["kind"] != "tinanta" and not x["avyaya"]]
        drop(nonvoc, "the commentators address this word (he …): vocative")
        rs = [x for x in rs if x not in nonvoc]
    # an address is to a person: a neuter vocative yields to a masculine or feminine one of the stem
    nv = [x for x in rs if x["vibhakti"] == "sambodhana" and x["linga"] == "napuṃsakaliṅga"
          and any(y["vibhakti"] == "sambodhana" and y["stem"] == x["stem"] and y["linga"] != "napuṃsakaliṅga" for y in rs)]
    if nv:
        drop(nv, "neuter vocative beside a masculine/feminine one of the same stem")
        rs = [x for x in rs if x not in nv]
    # compound segmentations: keep those whose members the gita/gita list or a commentator writes
    comps = [x for x in rs if x["members"]]
    if comps:
        def mkey(m: str) -> str:
            return re.sub("[ḥrs]$", "H", _okey(m))
        hint = [mkey(h) for h in member_hint or []]
        toks = set().union(*[a["tokens"] for a in comm["authors"].values()]) if comm["authors"] else set()

        def written(m: str) -> bool:
            k = _mod(m)
            k = k[:-1] if k[-1:] and k[-1] not in _VOWELS else k
            return len(k) < 3 or any(t.startswith(k) for t in toks)

        def supported(x) -> bool:
            ms = [m.replace("-", "") for m in x["members"]]
            if hint and len(hint) == len(ms) and [mkey(m) for m in ms][:-1] == hint[:-1]:
                return True
            return all(written(m) for m in ms[:-1])
        def shape_ok(x) -> bool:
            # every member is a word: two letters at least (a- only first), and a stem the lexicon lists
            # (or a pronoun's compound form, mat-, tvat-) — not tṛ (para + tṛ), ba (mahā + ba)
            ms = [m.replace("-", "") for m in x["members"]]
            return all((len(m) >= 2 or m == "a" and k == 0) and
                       (k == 0 and m in ("a", "an") or (lexicon_entry(m) or {}).get("g") or m in CLOSED_STEMS
                        or _nkey(m) in {"mat", "mad", "tvat", "tvad", "asmat", "yuṣmat"})
                       for k, m in enumerate(ms))
        bad = [x for x in comps if not shape_ok(x)]
        if len(bad) < len(rs):
            drop(bad, "compound segmentation with a member that is not a listed stem")
            rs = [x for x in rs if x not in bad]
            comps = [x for x in comps if x not in bad]
        sup = [x for x in comps if supported(x)]
        hinted = [x for x in sup if hint and len(hint) == len(x["members"])
                  and [mkey(m.replace("-", "")) for m in x["members"]][:-1] == hint[:-1]]
        if hinted:                                # the members the gita/gita list writes (nir-māna-mohāḥ)
            sup = hinted
        plain = [x for x in rs if not x["members"]]
        weak = [x for x in comps if x not in sup] if (sup or plain) else []
        drop(weak, "compound segmentation whose members neither the gita/gita list nor the commentators write")
        rs = [x for x in rs if x not in weak]
    # a karmakartṛ reading stands on its karmaṇi reading: where the rules above dropped that (api is not √āp
    # luṅ), it goes too
    orphan = [x for x in rs if x["source"] == "rule: karmakartṛ" and (x.get("rule") or {}).get("same_form_as")
              and str(disp.get(x["rule"]["same_form_as"], "")).startswith("dropped")]
    if orphan:
        drop(orphan, "its karmaṇi reading was dropped")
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
    # the noun's gender is the lexicon's (Monier-Williams): yogam is the masculine accusative, not a neuter
    # nominative; an adjective (mfn.) takes any gender
    lex_drop = []
    for x in merged:
        lx = _lex_gender_check(x)
        if lx is None:
            continue
        # an adverb is a neuter accusative singular whatever the noun's gender (vārttika 'kriyāviśeṣaṇānāṃ
        # karmatvaṃ napuṃsakaliṅgatā ca'): asaṃśayam, sukham
        # (an adjective's, or a word whose -am MW lists as 'ind.': asaṃśayam, sukham; not yogam)
        adverb = ["napuṃsakaliṅga"] if (x["vibhakti"], x["vacana"]) == ("dvitīyā", "ekavacana") \
            and (x["stem"] or "").endswith("a") and (
                (lexicon_entry(x["stem"]) or {}).get("adj") or (lexicon_entry(x["stem"] + "m") or {}).get("ind")) else []
        keep = [g for g in x["genders"] if g in lx or g in adverb]
        if not keep:
            lex_drop.append(x)
        elif len(keep) < len(x["genders"]):
            x["genders_not_in_lexicon"] = [g for g in x["genders"] if g not in keep]
            x["genders"] = keep
    if lex_drop and len(lex_drop) < len(merged):
        for x in lex_drop:
            for i in x["ids"]:
                disp[i] = (f"dropped: {x['stem']} is {'/'.join(_lex_gender_check(x))} in Monier-Williams, "
                           f"not {'/'.join(x['genders'])}")
        merged = [x for x in merged if x not in lex_drop]
    # a noun stem the lexicon lacks (a plain stem, or a noun of a non-participial kṛt: viddhi n., yogas n.,
    # khā ← √khai + ac), beside a verb or a listed stem reading the same surface
    def noun_like(x):
        return x["kind"] != "tinanta" and not x["avyaya"] and not x["members"] and x["kind"] != "samasa" \
            and (x["stem"] or "") not in CLOSED_STEMS | NUMERALS and not x["taddhita"] \
            and not (x["krt"] and (x["krt"]["name"] in PARTICIPLE_KRT or x["krt"]["name"] in ROOT_NOUN_KRT))
    def has_noun_entry(x):
        return bool((lexicon_entry(x["stem"]) or {}).get("g"))
    listed = [x for x in merged if x["kind"] == "tinanta" or x["avyaya"] or has_noun_entry(x)]
    unlisted = [x for x in merged if noun_like(x) and not has_noun_entry(x)]
    if listed and unlisted and len(unlisted) < len(merged):
        for x in unlisted:
            for i in x["ids"]:
                disp[i] = (f"dropped: the stem {x['stem']} is not in Monier-Williams; "
                           f"{describe(listed[0])} reads the same surface")
        merged = [x for x in merged if x not in unlisted]
    # a rare word beside the regular one: a noun stem Monier-Williams gives at most three lines (kartu, hitvan,
    # jitvan), beside an absolutive or infinitive of the same surface (kartum, hitvā, jitvā). Not beside a finite
    # verb (duratyaya, 3 lines, is the word of 7.14) nor beside another noun (MW treats hṛd under hṛdaya).
    def sal(x):
        return (lexicon_entry(x["stem"]) or {}).get("n", 0)
    rare = []
    for x in merged:
        if not noun_like(x) or sal(x) > 3:
            continue
        if any((y["krt"] or {}).get("name") in ("ktvā", "lyap", "tumun") for y in merged if y is not x):
            rare.append(x)
    if rare and len(rare) < len(merged):
        for x in rare:
            for i in x["ids"]:
                disp[i] = (f"dropped: {x['stem']} is a rare word (Monier-Williams gives it {sal(x)} line(s)) "
                           "beside the regular reading of the form")
        merged = [x for x in merged if x not in rare]
    # a compound segmentation whose stem the lexicon lacks, beside a reading of the same surface whose stem it
    # has: āsakta + mana (f., acc. pl.) beside āsaktamanas
    attested = [x for x in merged if x["kind"] != "tinanta" and not x["avyaya"] and x["kind"] != "samasa"
                and (lexicon_entry(x["stem"]) or x["taddhita"] or (x["krt"] and x["root"]))]
    unatt = [x for x in merged if x["kind"] == "samasa" and not lexicon_entry(x["stem"])]
    if attested and unatt and len(unatt) < len(merged):
        for x in unatt:
            for i in x["ids"]:
                disp[i] = (f"dropped: the compound stem {x['stem']} is not in Monier-Williams; "
                           f"{attested[0]['stem']} (listed, or a regular derivation) reads the same surface")
        merged = [x for x in merged if x not in unatt]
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
            for x in fv:
                for i in x["ids"]:
                    disp[i] = "dropped: a feminine or neuter vocative; the Gītā's addressees are men"
            merged = [x for x in merged if x not in fv]
    for x in merged:
        for i in x["ids"]:
            disp.setdefault(i, "kept")
    return merged, disp


def _lex_gender_check(x: dict) -> list[str] | None:
    """The genders Monier-Williams gives the stem of a nominal reading, where the lexicon decides it: not a
    pronoun, participle or kṛtya (their gender is their head's), not a stem MW lacks. A compound is checked
    as the whole stem MW lists (a-saṃśaya m.; a bahuvrīhi is listed mfn.), never by its last member."""
    if x["kind"] == "tinanta" or x["avyaya"] or (x["stem"] or "") in CLOSED_STEMS | NUMERALS:
        return None
    if x["krt"] and x["krt"]["name"] in PARTICIPLE_KRT:
        return None
    lx = lexicon_entry(x["stem"])
    return lx["g"] if lx and lx["g"] else None


_STEM_CHECK: dict[tuple, bool] = {}


def _stem_mismatch(x: dict, eng: Engine) -> bool:
    """A derived (kṛt/taddhita) reading whose named stem, declined as a plain stem in the reading's gender,
    case and number, does not give the form. Only vowel-final stems are checked: a consonant stem's kṛt
    (śatṛ num, 7.1.70) declines differently from a plain stem."""
    st, a = x["stem"] or "", x["_a"]
    if not (x["krt"] or x["taddhita"]) or not st or st[-1] not in "aāiīuū" or not x["vibhakti"] or x["avyaya"]:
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


def _writers_he(pada: str, comm: dict) -> set[str]:
    lk = C.import_lookup()
    s = lk.sa_sig(pada.replace("-", ""))[0]
    return {n for n, a in comm["authors"].items() if s in a["he"]}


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
        return True
    lx = lexicon_entry(r["stem"]) if not r["members"] else None
    return bool(lx and lx["adj"] and not lx["noun"])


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
    for r in rs:
        if r not in keep:
            for i in r["ids"]:
                w["disp"][i] = "dropped: " + why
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
                        if not [p for p in ok if p[2] is not None and "unexpressed" not in str(p[4]) and p[5]]:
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
        a["root_note"] = ("the form derives from each of these Dhātupāṭha entries; the entry (and so the root's "
                          "meaning) is chosen at stage 2 from the Dhātuvṛttis")
    if r.get("enclitic"):
        a["enclitic"] = r["enclitic"]
    if r.get("derivations"):
        a["derivations"] = r["derivations"]
    if r.get("also_from"):
        a["also_from"] = r["also_from"]
    if r.get("rule"):
        a["rule"] = {k: v for k, v in r["rule"].items() if k != "steps"}
    return a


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
    comm = _commentary(ch, v)
    cands = [_clean_gg(c) for c in eng.split(locus)]
    if not cands:
        raise GrammarError(f"{locus}: the grammar engine returned no split candidate")
    builder = C.import_builder()
    toks = [t for t in re.split(r"\s+", bori["iast"].replace("|", " ").replace(";", " ")) if t]
    per_tok = _token_options(locus, bori["iast"], cands, eng, comm)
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
        for j, p in enumerate(best["padas"]):
            alts = sorted({vv[j] for o in same_cls for vv in o["variants"] if len(vv) == len(best["padas"])} - {p})
            hint = next((vv[j].split("-") for vv in best["variants"] if len(vv) == len(best["padas"]) and "-" in vv[j]), None)
            words.append({"i": len(words), "form": tok, "pada": p, "bori_token": t, "alts": alts, "hint": hint})
    starts = _pada_starts(bori["iast"])
    for w in words:
        prev = " ".join(x["pada"] for x in words[max(0, w["i"] - 3):w["i"]])
        nxt = words[w["i"] + 1]["pada"] if w["i"] + 1 < len(words) else None
        first_of_token = w["i"] == 0 or words[w["i"] - 1]["bori_token"] != w["bori_token"]
        w["readings"], w["disp"] = _readings(w["pada"], w["alts"], w["hint"], eng, comm, prev, nxt,
                                             pada_initial=first_of_token and w["bori_token"] in starts)
        ps = [r["pausal"] for r in w["readings"] if r["pausal"]]
        if "-" in w["pada"]:
            w["members_written"] = w["pada"]
            w["pada"] = max(set(ps), key=ps.count) if ps else w["pada"].replace("-", "")
        elif ps and len(set(ps)) == 1 and _okey(ps[0]) != _okey(w["pada"]) and not any(r["source"].startswith("rule") for r in w["readings"]):
            w["pada"] = ps[0]                    # the citation form (vimūḍhā → vimūḍhāḥ; sa → saḥ)
    _agreement_filter(words)
    out_words = [_word_record(w, words, comm, eng) for w in words]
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
                           "commentators": sorted(comm["authors"]), "seconds": round(time.perf_counter() - t0, 2)}}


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


def _order(rs: list[dict], comm: dict, token: int) -> list[dict]:
    def k(r):
        hits = _gloss_hits(_forms_of(r), comm, token) if _forms_of(r) else []
        return (-len(hits), bool(r["source"] and r["source"].startswith("rule")), r["kind"] == "samasa")
    return sorted(rs, key=k)


def _gloss_forms(r: dict) -> list[str]:
    if r.get("enclitic") or (r["stem"] in PERSONAL and (r["pausal"] or "") in ENCLITICS):
        return ENCLITIC_FULL.get((r["stem"], r["vibhakti"], r["vacana"]), [])
    return []


def _word_record(w: dict, words: list[dict], comm: dict, eng: Engine) -> dict:
    rs = _order(w["readings"], comm, w["bori_token"])
    rec = {"i": w["i"], "form": w["form"], "pada": w["pada"], "bori_token": w["bori_token"], "analysis": None,
           "agreement": [], "decode": None, "forks": [], "status": "unresolved", "reason": None,
           "dispositions": w["disp"]}
    if not rs:
        rec["reason"] = "the engine gives no analysis and no rule applies"
        return rec
    # gloss decision: readings with a standard equivalent the commentators write
    # a commentator's gloss names the standard form of some readings (te → tubhyam; yatatām → yatamānānām):
    # those readings stay; readings of another kind, or whose own standard form nobody writes, go
    hits = {r["id"]: _gloss_hits(_forms_of(r), comm, w["bori_token"]) for r in rs if _forms_of(r)}
    win = [r for r in rs if hits.get(r["id"])]
    if len(rs) > 1 and win:
        kinds = {r["kind"] for r in win}
        lose = [r for r in rs if r not in win and (r["id"] in hits or r["kind"] not in kinds)]
        if lose:
            for r in lose:
                for i in r["ids"]:
                    w["disp"][i] = ("dropped: the commentators gloss the word as "
                                    + ", ".join(sorted({f for x in win for f in _forms_of(x)})))
            rec["gloss_decision"] = [{"analysis": r["id"], "forms": _forms_of(r), "by": hits[r["id"]]} for r in win]
            rs = [r for r in rs if r not in lose]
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
    # an accusative needs a governor: a finite verb other than the copula, or an absolutive, infinitive or
    # present participle (which take objects)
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
        # a modifier's (or an adjective's: sāttvika) agreement with a decided word; a noun's with a decided
        # modifier (kṛtsnasya jagataḥ)
        if mod_like(o) != modifier:
            return 0
        return sum(1 for a in agreement[id(o)] if _decided(words[a["i"]])
                   and (modifier or any(_is_modifier(y) for y in words[a["i"]]["readings"])))

    def basic_of_doublet(o, mg) -> bool:
        # stems of one meaning that differ (tapas and tapa ← √tap + gha): the lexicon's plain stem, not the
        # engine's kṛt formation of the same surface
        return len({_okey(x["stem"] or "") for x, _ in mg}) > 1 and not o["krt"] and not o["avyaya"]

    def main_of(mg):
        # the main reading: of two stems, the plain one; a modifier a decided word agrees with; one whose case has a construction in the
        # verse; the stem Monier-Williams says most about (tejas over teja, kha over khā); a noun a decided
        # modifier agrees with; the engine's order
        best = max(range(len(mg)), key=lambda k: (basic_of_doublet(mg[k][0], mg),
                                                  decided_agreement(mg[k][0], True) > 0, construable(mg[k][0]),
                                                  mod_like(mg[k][0]) and bool(agreement[id(mg[k][0])]),
                                                  salience(mg[k][0]), decided_agreement(mg[k][0], False) > 0, -k))
        return mg[best], [x for k, x in enumerate(mg) if k != best]

    def variants_of(rest):
        return [{"reading": describe(o), "analysis": _public(o), "agreement": agreement[id(o)]} for o, _ in rest]

    def with_case_options(pub: dict, rest) -> dict:
        # the lexeme is decided, the case is not: every case the form allows, the main one first
        if rest:
            opts = [pub] + [_public(o) for o, _ in rest]
            pub["case_options"] = [{k: x.get(k) for k in ("stem", "vibhakti", "vacana", "linga", "linga_options", "avyaya")
                                    if x.get(k) not in (None, False)} for x in opts]
        return pub

    for mg in mgroups:
        (head, _), rest = main_of(mg)
        for o, _ in rest:
            for i in o["ids"]:
                w["disp"][i] = (f"merged into {head['id']}: the same stem and meaning, another case, number or gender "
                                "of the form (a variant)")
    if len(mgroups) == 1:
        (r, g), rest = main_of(mgroups[0])
        rec.update(status="checked", analysis=with_case_options(_public(r), rest), decode=_decode(r, eng), agreement=agreement[id(r)],
                   reason="one reading remains" + (f" ({len(g)} derivations of it)" if len(g) > 1 else "")
                   + (f"; {len(rest)} other case/number/gender reading(s) of the same word are its variants" if rest else ""))
        rec["forks"] = _meaning_forks(r) + _derivation_forks(g)
        if rest:
            rec["variants"] = variants_of(rest)
        _set_members(rec, w, eng)
        return rec
    kind = "root" if root_split and all(o["kind"] == "tinanta" for o in options) else "analysis"
    for mg in mgroups:
        (r, g), rest = main_of(mg)
        warrant = (r.get("rule") or {}).get("warrant") or (
            f"engine analysis {r['id']}" + (", its derivation reproduces the form" if r["derivable"] else ""))
        fk = {"kind": kind, "reading": describe(r), "warrant": warrant, "analysis": with_case_options(_public(r), rest),
              "decode": _decode(r, eng), "agreement": agreement[id(r)], "meaning_forks": _meaning_forks(r)}
        if rest:
            fk["variants"] = variants_of(rest)
        rec["forks"].append(fk)
    rec.update(status="fork", reason=f"{len(mgroups)} readings of different meaning remain ({kind}: "
                                     + ("different words or forms" if kind == "analysis" else "one form from different roots") + ")")
    _set_members(rec, w, eng)
    return rec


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
    if len(mem) > 1:
        rec["members"] = mem


def _roots(g: list[dict]) -> set:
    return {((r["root"] or {}).get("root"), tuple((r["root"] or {}).get("upasargas") or [])) for r in g if r["root"]}


def _with_derivations(g: list[dict]) -> dict:
    """The group's first reading (gloss match, engine before rule, verified affix, no sanādi), with
    the others as its derivations."""
    table = GS._affix_table().get("krt") or {}

    def pref(r):
        return (bool(r["source"] and r["source"].startswith("rule")),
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
                                "affix_meanings": [{k: v for k, v in x.items() if k != "kashika"} for x in _affix_rows(r)
                                                   if x.get("kind") in ("kṛt", "taddhita", "sanādi")]}
                               for r in g]
    return head


def _derivation_forks(g: list[dict]) -> list[dict]:
    if len(g) < 2:
        return []
    return [{"kind": "derivation", "reading": describe(r),
             "warrant": "; ".join(f"{x['sutra']} {x.get('artha') or ''}".strip() for x in _affix_rows(r)
                                  if x.get("kind") in ("kṛt", "taddhita") and x.get("sutra"))
                        or f"engine analysis {r['id']}"}
            for r in g]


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
_DISP_CLASSES = [(r"^dropped: \S+ is \S+ in Monier-Williams, not .*", "dropped: a gender Monier-Williams does not give the stem"),
                 (r"^dropped: the stem \S+ is not in Monier-Williams; .*", "dropped: a noun stem Monier-Williams lacks, beside a listed reading"),
                 (r"^dropped: the compound stem \S+ is not in Monier-Williams; .*",
                  "dropped: a compound stem Monier-Williams lacks, beside a listed or derived reading"),
                 (r"^dropped: \S+ is a rare word .*", "dropped: a rare word beside an absolutive or infinitive"),
                 (r"(a stem equal to the surface, which is a case form of) \S+", r"\1 another stem"),
                 (r"(the commentators gloss the word as) .*", r"\1 a standard form"),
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
    return {"words": n, "status": st, "fork_options_by_kind": kinds, "dispositions": dropped}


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
