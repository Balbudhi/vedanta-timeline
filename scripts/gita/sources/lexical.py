"""Lexical and morpheme records for the Gītā translation (DESIGN §2.2-2.3; spec §2.2, build B3).

What the session reads (2026-11-11, clean material only):

``root_record(dp, upasargas=())`` -- the COMPACT morpheme record of one root: the Dhātupāṭha entry and artha,
    each Dhātuvṛtti's tagged artha clause (never its paradigms), the Upasargārthacandrikā's glosses of the
    prefixed verb (Gītā examples left out), the homonyms as one line `not_this_root`, `status`, and counts of
    what was left out. The full evidence is ``root_record_full`` (documented below as the old root_record).
``affix_record(affix, kind=None, sutra=None)`` -- the meaning sūtras of an affix or case ending
    (affix_meanings.json via grammar_sutras) with the sūtra text and the Kāśikā's defining sentence and
    udāharaṇas as text; `status` 'ok' | 'empty'.
``lexical_record(lemma, members=None, base=None, compact=True)`` -- compact=True gives ``compact_record``:
    each distinct sense once with every work that gives it, the gender, the kośa synonym line once per
    synonym group, the nirvacana whole, naming passages only for names (NAMES), member records only when
    the compound has no sense of its own, `status` 'ok' | 'empty' and the number of items left out
    (by kind: ``compact_omitted(lemma)``). compact=False gives the full evidence record described below.
``lexicon_gender(stem) -> frozenset`` of 'puṃ' | 'strī' | 'napuṃ' -- the gender the Sanskrit lexicons give:
    the liṅga labels of the stem's headword entries in the Amarakośa, Halāyudha and Vaijayantī and the head
    gender of its own Śabdakalpadruma and Vācaspatya entries (an adjective, triṣu / tri0, has all three); empty
    when no lexicon gives one -- then the caller must not assume a gender. For the grammar layer, in place of
    Monier-Williams. ``lexicon_gender_evidence(stem)`` gives the same with every source, `avyaya` and `status`.
``is_withheld(text)`` -- 'commentary' | 'gita' | None: text that may not enter any record before the witnesses
    (a Gītā commentary or commentator named, Gītā text or a citation of the Gītā). Every lexical record is
    passed through it in all its fields (derivations, senses, reverse senses, naming passages and their
    verses); each drop is counted in `excluded`.
Kośa matching is headword-exact: an entry counts when the JSON's own analysis names the lemma as a word of
the verse; an unanalysed verse counts only for a whole-word nominative of four letters or more, never for a
sarvādi stem. SKD/VCP entries count only when the entry's own stem is the lemma (VCP head as written; SKD
nominative head with its bracketed final: 'मनः, [स्]' = manas, 'मनः, पुं' = mana); each sense keeps its
defining clause (quotations, examples and Gītā or commentary sentences removed, SENSE_CHARS at most).

The evidence layer (full records):

``root_record_full(dp_number, upasargas=())`` -- the full morpheme record of ONE Dhātupāṭha root.
    Input:  a Dhātupāṭha baseindex ``"GG.NNNN"`` (e.g. ``"07.0007"`` for yujir yoge) and, optionally,
            the upasargas the verse uses with it, in IAST, outermost first (``("vi",)``).
    Output: dict with
      - ``dhatupatha``: the entry (aupadeśika, artha, gaṇa, pada) quoted from the Dhātupāṭha;
      - ``dhatuvrtti``: the Mādhavīya, Kṣīrataraṅgiṇī and Dhātupradīpa entries joined to THIS number from
        the raw samsaadhanii XML (gaṇa + aupadeśika + artha, else gaṇa + aupadeśika when unique);
      - ``akhyatacandrika``: the verb groups whose own ``dhatu_id`` is this number, listed with exactly these
        upasargas or as the bare root (groups with other upasargas, or with a gati the JSON does not record
        such as urarī-karoti, are only counted);
      - ``upasargarthacandrika``: the examples for this number with exactly these upasargas;
      - ``homonyms``: every other Dhātupāṭha entry of the same root shape, with its artha and the
        discrimination sentences the vṛttis themselves write (a sentence of one root's entry naming the
        other's gaṇa or artha), plus Deva's Daiva kārikā where the Dhātupāṭha data quotes it;
      - ``missing`` and ``excluded``: what is absent and why, what was dropped and how much.
    Invariants: every quotation is IAST (NFC) transliterated by code from the Devanāgarī source, verbatim
    except for Vedic accent marks; every quotation has a ``locus`` ``path:line`` (paths relative to the
    prakriya repository) or ``path#id`` for JSON sources; no entry of a homonym appears under
    ``dhatuvrtti``; no English or Hindi gloss appears anywhere.
    Failure: ``ValueError`` for a malformed number, ``KeyError`` for a number not in the Dhātupāṭha.

``name_passages(name)`` -- the Mahābhārata's own derivations of a name, found by code in the BORI
    constituted text (the Gītā excluded): verses that name the stem (nominative/accusative, or with iti)
    near a naming word (nāma, viduḥ, āhuḥ, ucyate, smṛtaḥ …) with a cause (tena, tasmāt, yasmāt, an
    ablative of reason) or a word of the name's own parts, grouped into passages with their loci. Verified
    by hand for the Gītā's 20 main names (tests/fixtures/name_passages_20_names.json).

``split_compound(lemma)`` -- members of a compound stem; a stem a source files as a headword is split only
    into plain kośa words (sahasra, vāyu, anala, yathā are not split).

``lexical_record(lemma, members=None, base=None)`` -- the lexical record of ONE lemma (stem).
    Input:  the stem in IAST (``"anala"``, ``"śaśin"``, ``"vijñāna"``); for a compound, ``members`` the
            member stems; for a derived word, ``base`` the stem it is derived from (pauruṣa -> puruṣa,
            aśeṣatas -> aśeṣa).
    Output: dict with
      - ``derivations``: what the tradition says the word comes from -- the Uṇādi vṛtti (lines 1-769
        only; the modern Uṇādikoṣa after line 770 is excluded), the SKD and VCP etymology, the Kāśikā
        udāharaṇa (the word as the last word of a short example sentence), the Nirukta nirvacana head,
        and the Dhātuvṛtti entries that list the word among a root's derivatives; root candidates are
        given with their Dhātupāṭha numbers and the sources that support each, none chosen by code;
      - ``senses``: by source -- the headword-keyed kośas (amara.json, halayudha.json, yaadavakosha.json
        = the Vaijayantī, one copy) with gender and concept, nānārtha marked, Amara verses also numbered by
        their GRETIL half-verse serials (``Amara 1.5.342–343``); a verse that names the word in the
        nominative where the JSON has no analysis of it is shown with ``match`` saying so; SKD and VCP records whose
        own head is the lemma, with VCP's numbered senses; Nirukta (nirvacana, gloss and doctrinal
        sentences) and Nighaṇṭu groups; Kṣīrasvāmin and Sarvānanda glosses cut from the commentary unit
        aligned to the lemma's Amara verse. Each SKD/VCP entry is kept whole: `etymology`, `preamble` (the
        text before sense 1) and every sense in source order with its full `text`, a short `gloss` (its
        defining words, ≤ 160 characters) and `locus`; VCP senses by their numbers (a first sense left
        unnumbered before २ is sense 1; '१ऋद्धि' with no space counts), SKD senses by its '॥'-closed groups
        (kind 'note' after '॥ * ॥'); a head with a bracketed variant (तत्त्व(त्व), त(त्व)त्त्वं) is matched
        without it; each entry carries its own `naming` passages;
      - ``naming``: the passages that say why the word or name means what it does -- the SKD/VCP
        passages labelled as its nirukti or naming ('asya niruktir yathā', 'tannāmatākāraṇaṃ') or quoted
        verses that name it with a naming word and a cause, and the Mahābhārata's own derivations
        (``name_passages``, best 6), each with its locus;
      - ``reverse_senses``: nānārtha entries in which the lemma is the sense of another word;
      - ``members`` / ``base``: the records of the members and of the base (one level, not recursive);
      - ``excluded``: counts of what was found and not shown, by reason (mentions in verse text that are
        not headword entries, compound-member hits, modern Uṇādikoṣa hits, …);
      - ``missing``: sources that cannot answer, with the reason (absent from the library, partial).
    Matching is by whole word only: a source token counts when it equals one of the lemma's nominal forms
    after restoring the initial a that an avagraha stands for (``पावकोऽनलः`` -> ``पावको अनलः``) and
    splitting ``इत्य``+vowel. MW, AP90, PW and every English gloss (``artha_english``) are never read.
    Failure: ``ValueError`` for an empty or non-IAST lemma. An empty field carries ``empty_reason``.

CLI::

    python lexical.py root 07.0007 [--upasarga vi]
    python lexical.py lemma anala [--members a b] [--base x]
    python lexical.py build            # every Gītā lemma and member, every root -> internal/.../lexical
    python lexical.py eval             # relevance on the 221 hand-labelled items of study/lexical
"""
from __future__ import annotations

import argparse
import bisect
import collections
import difflib
import functools
import gzip
import hashlib
import html as htmlmod
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

PRAKRIYA = Path("/Users/eeshan/Dev/prakriya")
VT = Path(__file__).resolve().parents[3]
PIPE = VT / "internal" / "gita_pipeline"
OUT_DIR = PIPE / "sources" / "lexical"
SCHEMA_LEMMA = "gita-lexical-record-v1"
SCHEMA_ROOT = "gita-morpheme-root-record-v1"

S = PRAKRIYA / "sources"
P_DP_JSON = S / "raw/panini/lexica/dhatupatha.json"
P_DP_LINES = S / "primary/panini/dhatupatha/dhatupatha_vidyut_accented_clean.txt"
P_DV_XML = S / "raw/etymology/dhatu_commentaries"
P_DV_CLEAN = {
    "madhaviya_dhatuvrtti": S / "primary/etymology/madhaviya_dhatuvrtti/madhaviya_dhatuvrtti_samsaadhanii_clean.txt",
    "kshiratarangini": S / "primary/etymology/kshiratarangini/kshiratarangini_samsaadhanii_clean.txt",
    "dhatupradipa": S / "primary/etymology/dhatupradipa/dhatupradipa_samsaadhanii_clean.txt",
}
DV_TITLE = {"madhaviya_dhatuvrtti": "Mādhavīya Dhātuvṛtti", "kshiratarangini": "Kṣīrataraṅgiṇī",
            "dhatupradipa": "Dhātupradīpa"}
P_AC_JSON = S / "raw/lexica/akhyata_chandrika.json"
P_AC_CLEAN = S / "primary/lexica/akhyata_chandrika/akhyata_chandrika_wikisource_clean.txt"
P_UC_JSON = S / "raw/lexica/upasargartha_chandrika.json"
KOSHA = {  # work -> (json, collated clean copy, title)
    "amara": (S / "raw/lexica/amara.json",
              S / "primary/lexica/amarakosha/amarakosha_collated_vs_sanskrit_kosha_clean.txt", "Amarakośa"),
    "halayudha": (S / "raw/lexica/halayudha.json",
                  S / "primary/lexica/halayudha/halayudha_collated_clean.txt", "Halāyudha, Abhidhānaratnamālā"),
    "yaadavakosha": (S / "raw/lexica/yaadavakosha.json",
                     S / "primary/lexica/yaadavakosha/yaadavakosha_collated_clean.txt",
                     "Vaijayantī (Yādavaprakāśa)"),
}
P_AMARA_GRETIL = S / "primary/lexica/amarakosha/amarakosha_gretil_clean.txt"
P_KSHIRA = S / "raw/etymology/amarakoshodghatana/amarakoshodghatana_kshirasvamin.txt"
P_SARVA = S / "raw/lexica/amarakosha/amaratikasarvasva_sarvananda.html"
P_SKD = S / "raw/upstream_data/kosha/skd.json"
P_VCP = S / "raw/upstream_data/kosha/vcp.json"
P_NIRUKTA = S / "primary/etymology/nirukta/nirukta_wikisource_13_chapters_clean.txt"
P_NIGHANTU = S / "primary/etymology/nighantu/nighantu_wikisource_clean.txt"
P_UNADI = S / "primary/panini/unadi/unadi_wikisource_clean.txt"
UNADI_CUT = 770  # lines >= 770 are Dayānanda's modern Uṇādikoṣa (study/lexical §1)
P_KASHIKA = S / "primary/panini/kashika/kashika_collated_clean.txt"
P_KASHIKA_UP = S / "primary/panini/kashika/kashika_upstream.txt"
P_KASHIKA_PROJ = PRAKRIYA / "corpus/apparatus/structured-core-projection-v1/panini__kashika/projection.json.gz"

ALWAYS_MISSING = {
    "Bhānujī, Vyākhyāsudhā": "not in the library (whole-disk search, study/lexical §1)",
}
SARVANANDA_SCOPE = "Sarvānanda's Ṭīkāsarvasva stops after kāṇḍa 3 varga 2 (saṅkīrṇa): no nānārtha, avyaya or liṅgādisaṃgraha"
KSHIRA_LACUNA = "Kṣīrasvāmin has a lacuna at III.3.34-44 (source_scope.toml:949)"


def rel(p: Path) -> str:
    try:
        return str(p.relative_to(PRAKRIYA))
    except ValueError:
        return str(p)


# ------------------------------------------------------------------ script and tokens
DEVA_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
ASCII_TO_DEVA = str.maketrans("0123456789", "०१२३४५६७८९")
ACCENTS = re.compile("[॒॑॓॔᳐-᳿꣠-ꣿ]")
VOWEL_SIGNS = {"ा": "आ", "ि": "इ", "ी": "ई", "ु": "उ", "ू": "ऊ", "ृ": "ऋ", "ॄ": "ॠ", "े": "ए", "ै": "ऐ",
               "ो": "ओ", "ौ": "औ"}
_TOKEN_SPLIT = re.compile(r"[\s।॥,;:!?\.\(\)\[\]\{\}“”‘’'\"`/|=*†‡^_<>~–—…॰0-9०-९]+")


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


@functools.lru_cache(maxsize=None)
def _sanscript():
    from indic_transliteration import sanscript
    return sanscript


@functools.lru_cache(maxsize=400_000)
def iast(deva: str) -> str:
    """Devanāgarī -> IAST, NFC, Vedic accent marks removed."""
    sc = _sanscript()
    return nfc(sc.transliterate(ACCENTS.sub("", nfc(deva)), sc.DEVANAGARI, sc.IAST)).replace("॰", "°")


@functools.lru_cache(maxsize=200_000)
def deva(iast_text: str) -> str:
    sc = _sanscript()
    return nfc(sc.transliterate(nfc(iast_text), sc.IAST, sc.DEVANAGARI))


def tokens(text: str) -> list[str]:
    """Whole-word tokens of a Devanāgarī text. The avagraha is the elided initial a and is restored
    (``पावकोऽनलः`` -> ``पावको``, ``अनलः``); ``इत्य`` + vowel is split into ``इति`` and the vowel-initial
    word; single hyphens are line-break or compound hyphens and join their halves."""
    t = nfc(text).replace("‌", "").replace("‍", "")
    t = ACCENTS.sub("", t).replace("ऽ", " अ")
    t = re.sub(r"(?<=\S)-(?=\S)", "", t)
    out = []
    for tok in _TOKEN_SPLIT.split(t):
        if not tok:
            continue
        if tok.startswith("इत्य") and len(tok) > 4:
            rest = tok[4:]
            if rest[0] in VOWEL_SIGNS:
                out += ["इति", VOWEL_SIGNS[rest[0]] + rest[1:]]
                continue
            if "क" <= rest[0] <= "ह":
                out += ["इति", "अ" + rest]
                continue
        out.append(tok)
    return out


_NASAL_BEFORE_CONS = re.compile(r"[ङञणनम]्(?=[क-ह])")


def letters(text: str) -> str:
    """Devanāgarī letters only (for aligning two copies of a verse): no spaces, punctuation, digits,
    avagraha or accents; a nasal consonant before a consonant becomes anusvāra."""
    t = ACCENTS.sub("", nfc(text))
    t = _NASAL_BEFORE_CONS.sub("ं", t)
    return re.sub(r"[^ँ-हा-्ॐॠ-ॣ]", "", t)


def nominal_forms(stem: str) -> set[str]:
    """IAST whole-word forms by which a source names the stem: the stem itself, its nominative singular
    in each gender, and the sandhi variants that stay separate words (-o for -aḥ, -ṃ for -m)."""
    s = nfc(stem)
    out = {s}
    if s.endswith("tas"):
        out |= {s[:-1] + "ḥ"}
    elif s.endswith("as"):
        out |= {s[:-2] + "āḥ", s[:-1] + "ḥ", s[:-2] + "o"}
    elif s.endswith(("is", "us")):
        out |= {s[:-1] + "ḥ"}
    elif s.endswith("in"):
        out |= {s[:-2] + "ī", s[:-1]}
    elif s.endswith("an"):
        out |= {s[:-2] + "ā", s[:-1]}
    elif s.endswith(("vat", "mat")):
        out |= {s[:-2] + "ān", s[:-1] + "d"}
    elif s.endswith("at"):
        out |= {s[:-2] + "ān", s[:-1] + "n"}
    elif s.endswith("a"):
        out |= {s + "ḥ", s + "m", s + "ṃ", s[:-1] + "o"}
    elif s.endswith(("i", "u", "ī", "ū")):
        out |= {s + "ḥ"}
    elif s.endswith("ṛ"):
        out |= {s[:-1] + "ā"}
    return out


@functools.lru_cache(maxsize=100_000)
def deva_forms(stem: str) -> frozenset[str]:
    return frozenset(deva(f) for f in nominal_forms(stem))


def _validate_lemma(lemma: str) -> str:
    if not isinstance(lemma, str) or not lemma.strip():
        raise ValueError("lemma must be a non-empty IAST string")
    lemma = nfc(lemma.strip())
    if any("ऀ" <= ch <= "ॿ" for ch in lemma):
        raise ValueError(f"lemma must be IAST, not Devanāgarī: {lemma!r}")
    if not re.fullmatch(r"[a-zāīūṛṝḷḹēōṃḥṅñṭḍṇśṣ'-]+", lemma):
        raise ValueError(f"lemma has characters outside IAST: {lemma!r}")
    return lemma


def _lines(path: Path) -> list[str]:
    if not path.exists():
        raise FileNotFoundError(path)
    return path.read_text(encoding="utf-8").split("\n")


def _ratio(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if sm.real_quick_ratio() < 0.5 or sm.quick_ratio() < 0.5:
        return 0.0
    return sm.ratio()


def _quote(deva_text: str, limit: int | None = None) -> dict:
    """Verbatim IAST of a Devanāgarī passage; a cut is recorded, never silent."""
    t = re.sub(r"\s+", " ", deva_text).strip()
    q = {"text": iast(t if limit is None or len(t) <= limit else t[:limit])}
    if limit is not None and len(t) > limit:
        q["truncated_chars"] = len(t) - limit
    return q


# ------------------------------------------------------------------ Dhātupāṭha
GANA_NAME = {"1": "bhvādi", "2": "adādi", "3": "juhotyādi", "4": "divādi", "5": "svādi", "6": "tudādi",
             "7": "rudhādi", "8": "tanādi", "9": "kryādi", "10": "curādi"}
GANA_DEVA = {"भ्वादिगणः": "1", "अदादिगणः": "2", "जुहोत्यादिगणः": "3", "दिवादिगणः": "4", "स्वादिगणः": "5",
             "तुदादिगणः": "6", "रुधादिगणः": "7", "तनादिगणः": "8", "क्र्यादिगणः": "9", "चुरादिगणः": "10"}
GANA_MARKERS = {"1": ("भ्वादौ", "भ्वादि", "दण्डके", "शपि"), "2": ("अदादौ", "अदादि", "लुग्विकरण"),
                "3": ("जुहोत्यादौ", "ह्वादौ", "जुहोत्यादि"), "4": ("दिवादौ", "दिवादि", "श्यनि"),
                "5": ("स्वादौ", "स्वादि"), "6": ("तुदादौ", "तुदादि"), "7": ("रुधादौ", "रुधादि", "श्नमि"),
                "8": ("तनादौ", "तनादि"), "9": ("क्र्यादौ", "क्र्यादि", "श्नि"),
                "10": ("चुरादौ", "चुरादि", "युजादि", "णिचि")}
PADA = {"P": "parasmaipada", "A": "ātmanepada", "U": "ubhayapada"}
DP_RE = re.compile(r"^\d\d\.\d{4}$")


@functools.lru_cache(maxsize=None)
def dhatupatha() -> dict[str, dict]:
    data = json.loads(P_DP_JSON.read_text(encoding="utf-8"))["data"]
    lines = _lines(P_DP_LINES)
    out = {}
    for i, r in enumerate(sorted(data, key=lambda r: r["baseindex"])):
        ln = i + 1
        line = ACCENTS.sub("", lines[i]).strip() if i < len(lines) else ""
        aup = ACCENTS.sub("", r["aupadeshik"])
        ok = letters(line).startswith(letters(aup)[:max(1, len(letters(aup)) - 1)])
        out[r["baseindex"]] = {**{k: r[k] for k in ("baseindex", "dhatu", "aupadeshik", "gana", "pada", "artha",
                                                     "dhaturoopnandini_note")},
                               "line": ln if ok else None, "line_text": line if ok else None}
    return out


@functools.lru_cache(maxsize=None)
def dp_by_shape() -> dict[str, list[str]]:
    """Root shape (Devanāgarī dhatu, and aupadeśika without nasalisation marks) -> DP numbers."""
    m = collections.defaultdict(list)
    for bi, r in dhatupatha().items():
        keys = {r["dhatu"], r["dhatu"].rstrip("्"), r["aupadeshik"].replace("ँ", "").replace("ॢ", "")}
        for k in keys:
            m[nfc(k)].append(bi)
    return {k: sorted(set(v)) for k, v in m.items()}


def _check_dp(dp: str) -> dict:
    if not isinstance(dp, str) or not DP_RE.match(dp):
        raise ValueError(f"Dhātupāṭha number must look like '07.0007', got {dp!r}")
    rec = dhatupatha().get(dp)
    if rec is None:
        raise KeyError(f"{dp} is not in the Dhātupāṭha")
    return rec


def _dp_brief(dp: str) -> dict:
    r = dhatupatha()[dp]
    return {"dp": dp, "aupadesika": iast(r["aupadeshik"]), "artha": iast(r["artha"]),
            "gana": GANA_NAME.get(r["gana"], r["gana"]), "pada": PADA.get(r["pada"], r["pada"])}


# ------------------------------------------------------------------ Dhātuvṛttis (raw XML -> DP number)
def _norm_key(s: str) -> str:
    return nfc(re.sub(r"\s+", "", s or "")).replace("ँ", "")


@functools.lru_cache(maxsize=None)
def dhatuvrtti_index() -> dict:
    """{'entries': {work: [entry]}, 'by_dp': {dp: [(work, k)]}, 'stats': {work: Counter}}.
    entry = {id, gana, dhatus [(serial, aupadeśika)], meanings, artha_analysis, dps, join, line, deva}."""
    dp = dhatupatha()
    by_ga, by_gaa = collections.defaultdict(list), collections.defaultdict(list)
    for r in dp.values():
        by_ga[(r["gana"], _norm_key(r["aupadeshik"]))].append(r["baseindex"])
        by_gaa[(r["gana"], _norm_key(r["aupadeshik"]), _norm_key(r["artha"]))].append(r["baseindex"])
    entries, by_dp, stats = {}, collections.defaultdict(list), {}
    for work, clean_path in P_DV_CLEAN.items():
        xml = (P_DV_XML / f"{work}.xml").read_text(encoding="utf-8")
        gnames = [(m.start(), m.group(1).replace(" ", "").strip()) for m in
                  re.finditer(r"<gaNa_name>(.*?)</gaNa_name>", xml)]
        gpos = [p for p, _ in gnames]
        clean = _lines(clean_path)
        clean_keys = [letters(l.translate(DEVA_DIGITS))[:40] for l in clean]
        by_key = collections.defaultdict(list)
        for j, ck in enumerate(clean_keys):
            if len(ck) >= 6:
                by_key[ck[:20]].append(j)
        ptr, st, out = 0, collections.Counter(), []
        for m in re.finditer(r'<entry id="(\d+)">(.*?)</entry>', xml, re.S):
            body = m.group(2)
            gi = bisect.bisect_right(gpos, m.start()) - 1
            gana = GANA_DEVA.get(gnames[gi][1]) if gi >= 0 else None
            dh = re.findall(r'<XAwu_with_iw no="(\d+)" mAnaka_rUpa="([^"]*)">', body)
            mn = re.findall(r'<meaning count="\d+" mngs="([^"]*)">', body)
            av = [re.sub(r"<[^>]+>", "", x).strip() for x in
                  re.findall(r"<arWa_viSleRaNa[^>]*>(.*?)</arWa_viSleRaNa>", body, re.S)]
            dps, joins = [], []
            for _no, aup in dh:
                c = []
                for a in mn:
                    c = by_gaa.get((gana, _norm_key(aup), _norm_key(a)), [])
                    if c:
                        break
                if len(c) == 1:
                    dps.append(c[0]); joins.append("gana+aupadesika+artha"); continue
                c2 = by_ga.get((gana, _norm_key(aup)), [])
                if len(c2) == 1:
                    dps.append(c2[0]); joins.append("gana+aupadesika"); continue
                if len(c2) > 1:  # several roots of this shape in the gaṇa: choose by artha containment
                    hit = [b for b in c2 for a in mn if a and (_norm_key(a)[:4] in _norm_key(dp[b]["artha"])
                                                             or _norm_key(dp[b]["artha"])[:4] in _norm_key(a))]
                    if len(set(hit)) == 1:
                        dps.append(hit[0]); joins.append("gana+aupadesika+artha-prefix"); continue
                    dps.append(None); joins.append("ambiguous"); continue
                dps.append(None); joins.append("unmatched")
            for j in joins:
                st[j] += 1
            text = re.sub(r"<[^>]+>", "", body).strip()
            key = letters(text.translate(DEVA_DIGITS))[:40]
            line = None
            if key:
                cands = [j for j in by_key.get(key[:20], []) if j >= ptr - 5]
                if cands:
                    line, ptr = cands[0] + 1, cands[0] + 1
                else:
                    for j in range(max(0, ptr - 5), min(len(clean), ptr + 80)):
                        if clean_keys[j] and _ratio(key, clean_keys[j]) > 0.8:
                            line, ptr = j + 1, j + 1
                            break
            st["line_aligned" if line else "line_unaligned"] += 1
            e = {"id": m.group(1), "gana": gana, "dhatus": dh, "meanings": mn, "artha_analysis": av, "dps": dps,
                 "join": joins, "line": line,
                 "deva": clean[line - 1].strip() if line else text.translate(ASCII_TO_DEVA)}
            k = len(out)
            out.append(e)
            for b in set(x for x in dps if x):
                by_dp[b].append((work, k))
        entries[work], stats[work] = out, st
    return {"entries": entries, "by_dp": dict(by_dp), "stats": stats}


@functools.lru_cache(maxsize=None)
def dhatuvrtti_tokens() -> dict[str, list[tuple[str, int]]]:
    """Whole-word token -> [(work, entry index)] over the Dhātuvṛtti entries that are joined to a root."""
    idx = collections.defaultdict(list)
    for work, ents in dhatuvrtti_index()["entries"].items():
        for k, e in enumerate(ents):
            if not any(e["dps"]):
                continue
            for t in set(tokens(e["deva"])):
                idx[t].append((work, k))
    return dict(idx)


def _dv_item(work: str, e: dict, dp: str, limit: int = 3000) -> dict:
    i = e["dps"].index(dp) if dp in e["dps"] else 0
    item = {"work": DV_TITLE[work], "entry_id": e["id"], "serial": e["dhatus"][i][0] if e["dhatus"] else None,
            "aupadesika": iast(e["dhatus"][i][1]) if e["dhatus"] else None,
            "artha": [iast(a) for a in e["meanings"]], "join": e["join"][i] if e["join"] else None,
            **_quote(e["deva"], limit),
            "locus": f"{rel(P_DV_CLEAN[work])}:{e['line']}" if e["line"]
            else f"{rel(P_DV_XML / (work + '.xml'))}#entry{e['id']}"}
    if e["artha_analysis"]:
        item["artha_analysis"] = [iast(a) for a in e["artha_analysis"]]
    others = sorted(set(x for x in e["dps"] if x and x != dp))
    if others:
        item["shared_with"] = others
    return item


# ------------------------------------------------------------------ Ākhyātacandrikā, Upasargārthacandrikā
@functools.lru_cache(maxsize=None)
def akhyata_index() -> dict[str, list[dict]]:
    """DP number -> verb groups of the Ākhyātacandrikā JSON whose own dhatu_id is that number. A group is
    located in the clean text by its label line 'k.v.n. ARTHA –' whose listed forms overlap the group's."""
    d = json.loads(P_AC_JSON.read_text(encoding="utf-8"))["data"]
    clean = _lines(P_AC_CLEAN)
    labels = collections.defaultdict(list)  # (k, v, artha letters) -> [(line, label, forms)]
    cur = None
    for i, l in enumerate(clean, 1):
        m = re.match(r"^([०-९]+)\.([०-९]+)\.([०-९]+)\.\s*(\S+)", l.strip())
        if m:
            k, v, n = (x.translate(DEVA_DIGITS) for x in m.groups()[:3])
            cur = {"line": i, "label": f"{k}.{v}.{n}", "forms": set()}
            labels[(k, v, letters(m.group(4)))].append(cur)
        elif cur is not None and l.strip():
            cur["forms"] |= set(tokens(l))
    out = collections.defaultdict(list)
    for K in d:
        for V in K["vargas"]:
            for s in V["shlokas"]:
                for v in s["verbs"]:
                    forms = {nfc(e["form"]) for e in v["entries"]}
                    cands = labels.get((str(K["kanda_id"]), str(V["varga_id"]), letters(v["artha"])), [])
                    best = max(cands, key=lambda c: len(c["forms"] & forms), default=None)
                    if best is not None and not best["forms"] & forms:
                        best = None
                    for e in v["entries"]:
                        if e["dhatu_id"] in ("", "Not Found", None):
                            continue
                        for bi in str(e["dhatu_id"]).split(","):
                            out[bi.strip()].append({
                                "group": best["label"] if best else f"{K['kanda_id']}.{V['varga_id']}.śloka{s['num']}",
                                "artha": iast(v["artha"]), "form": iast(e["form"]),
                                "upasargas": tuple(iast(x.strip()) for x in re.split(r"[+,]", e.get("gati") or "")
                                                   if x.strip()),
                                "synonyms": [{"form": iast(x["form"]), "dp": iast(str(x["dhatu_id"]))} for x in v["entries"]],
                                "sloka": iast(s["text"]), "varga": iast(V["varga_name"]),
                                "locus": (f"{rel(P_AC_CLEAN)}:{best['line']}" if best else
                                          f"{rel(P_AC_JSON)}#{K['kanda_id']}.{V['varga_id']}.{s['num']}"),
                                "json": f"{rel(P_AC_JSON)}#{K['kanda_id']}.{V['varga_id']}.{s['num']}"})
    return dict(out)


@functools.lru_cache(maxsize=None)
def upasarga_index() -> dict[tuple[str, tuple[str, ...]], list[dict]]:
    d = json.loads(P_UC_JSON.read_text(encoding="utf-8"))["data"]
    out = collections.defaultdict(list)
    for u in d:
        ups = tuple(iast(x.strip()) for x in u["name"].split("+"))
        for r in u["data"]:
            for bi in str(r["baseindex"]).split(","):
                out[(bi.strip(), ups)].append({
                    "upasargas": ups, "dhatu": iast(r["dhatu"]), "dp_entry": iast(r["artha"]),
                    "examples": [{"text": iast(re.sub(r"<hl>.*?</hl>", "", x, flags=re.S).strip()),
                                  "explanation": iast(" ".join(re.findall(r"<hl>(.*?)</hl>", x, re.S)).strip())}
                                 for x in r["examples"]],
                    "locus": f"{rel(P_UC_JSON)}#{u['num']}/{r['dhatu']}"})
    return dict(out)


def _norm_upasargas(ups) -> tuple[str, ...]:
    if ups is None:
        return ()
    if isinstance(ups, str):
        ups = [x for x in re.split(r"[\s+,-]+", ups) if x]
    out = []
    for u in ups:
        u = nfc(str(u).strip())
        if any("ऀ" <= ch <= "ॿ" for ch in u):
            u = iast(u)
        out.append({"ā": "āṅ", "ud": "ud", "sam": "sam", "nis": "nir", "dus": "dur"}.get(u, u))
    return tuple(out)


# ------------------------------------------------------------------ homonym discrimination
def _artha_variants(artha_deva: str) -> set[str]:
    a = nfc(artha_deva.strip())
    v = {a}
    if a.endswith("म्"):
        v.add(a[:-2] + "ं")
    return {x for x in v if len(x) >= 3}


def _excerpt(text: str, pos: int, before: int = 110, after: int = 170) -> str:
    s, e = max(0, pos - before), min(len(text), pos + after)
    while s > 0 and not text[s - 1].isspace():
        s -= 1
    while e < len(text) and not text[e].isspace():
        e += 1
    return ("… " if s > 0 else "") + text[s:e].strip() + (" …" if e < len(text) else "")


def _discriminations(a: str, b: str) -> list[dict]:
    """Sentences in the vṛtti entries of root a that name homonym b by its gaṇa or its artha, and the
    converse. Each is an excerpt around the mention, quoted verbatim with its line."""
    dv = dhatuvrtti_index()
    dp = dhatupatha()
    out, seen = [], set()
    for x, y in ((a, b), (b, a)):
        ry = dp[y]
        shapes = {ry["dhatu"].rstrip("्"), ry["aupadeshik"].replace("ँ", "").replace("ॢ", "").rstrip("्")}
        arthas = _artha_variants(ry["artha"])
        markers = GANA_MARKERS.get(ry["gana"], ())
        for work, k in dv["by_dp"].get(x, []):
            e = dv["entries"][work][k]
            if y in e["dps"]:
                continue  # a shared entry is not a discrimination
            t = e["deva"]
            hits = []
            for art in arthas:
                for m in re.finditer(re.escape(art), t):
                    if m.start() < len(e["dhatus"][0][1]) + len(e["meanings"][0] if e["meanings"] else "") + 3:
                        continue  # the entry's own heading
                    hits.append(m.start())
            for mk in markers:
                for m in re.finditer(re.escape(mk), t):
                    win = t[max(0, m.start() - 60): m.end() + 60]
                    if any(sh and sh in win for sh in shapes) or any(ar in win for ar in arthas):
                        hits.append(m.start())
            for p in sorted(hits)[:3]:
                ex = _excerpt(t, p)
                key = (work, k, p // 80)
                if key in seen or (work, ex) in seen:
                    continue
                seen.add(key)
                seen.add((work, ex))
                out.append({"about": y, "in_entry_of": x, "work": DV_TITLE[work],
                            "text": iast(ex),
                            "locus": f"{rel(P_DV_CLEAN[work])}:{e['line']}" if e["line"]
                            else f"{rel(P_DV_XML / (work + '.xml'))}#entry{e['id']}"})
    return out


def _starts_like_root(form: str, root: str) -> bool:
    """A verb form listed without upasarga is the bare root when it begins with the root's first consonant
    (or, for a vowel-initial root, with a vowel); urarīkaroti or tiraskaroti carry an unrecorded gati."""
    vowels = "aāiīuūṛṝḷeo"
    if not form or not root:
        return False
    if root[0] in vowels:
        return form[0] in vowels
    c = re.match(r"[^aāiīuūṛṝḷeoṃḥ]+", root).group(0)
    return form.startswith(c[:2]) or form.startswith(c[0])


def _daiva_note(dp: str) -> dict | None:
    note = dhatupatha()[dp].get("dhaturoopnandini_note") or ""
    m = re.search(r"[\"“]([^\"”]+)[\"”]\s*\(श्लो\.\s*([0-9०-९]+)\)\s*इति देवः", note)
    if not m:
        return None
    return {"work": "Deva, Daiva (as quoted in the Dhātupāṭha data)", "karika": m.group(2).translate(DEVA_DIGITS),
            "text": iast(m.group(1).strip()), "locus": f"{rel(P_DP_JSON)}#{dp}/dhaturoopnandini_note"}


def root_record_full(dp_number: str, upasargas=()) -> dict:
    """The full morpheme record of one root (every joined entry whole, with loci and bookkeeping): the
    evidence layer behind root_record, used by the evaluation and the store's audit copy."""
    r = _check_dp(dp_number)
    ups = _norm_upasargas(upasargas)
    dv = dhatuvrtti_index()
    rec = {"schema": SCHEMA_ROOT, "dp": dp_number, "upasargas": list(ups),
           "dhatupatha": {**_dp_brief(dp_number),
                          **({"text": iast(r["line_text"]), "locus": f"{rel(P_DP_LINES)}:{r['line']}"} if r["line"]
                             else {"text": iast(f"{r['aupadeshik']} {r['artha']}"),
                                   "locus": f"{rel(P_DP_JSON)}#{dp_number}"})},
           "dhatuvrtti": [], "akhyatacandrika": [], "upasargarthacandrika": [], "homonyms": [],
           "missing": {}, "excluded": collections.Counter()}
    dn = _daiva_note(dp_number)
    if dn:
        rec["daiva"] = dn
    for work, k in dv["by_dp"].get(dp_number, []):
        rec["dhatuvrtti"].append(_dv_item(work, dv["entries"][work][k], dp_number))
    have = {i["work"] for i in rec["dhatuvrtti"]}
    for work, title in DV_TITLE.items():
        if title not in have:
            rec["missing"][title] = "no entry of this work is joined to this Dhātupāṭha number (unmatched or ambiguous tag, or the work omits the root)"
    root_iast = iast(r["dhatu"]).rstrip("्")
    for g in akhyata_index().get(dp_number, []):
        bare_ok = not g["upasargas"] and _starts_like_root(g["form"], root_iast)
        if (ups and g["upasargas"] == ups) or bare_ok:
            rec["akhyatacandrika"].append({k: (list(v) if isinstance(v, tuple) else v) for k, v in g.items()})
        else:
            rec["excluded"]["akhyatacandrika_groups_with_other_upasargas_or_gati"] += 1
    if not rec["akhyatacandrika"]:
        rec["empty_reason_akhyatacandrika"] = ("no group lists this root bare or with exactly these upasargas"
                                               if akhyata_index().get(dp_number) else
                                               "the Ākhyātacandrikā links no verb to this Dhātupāṭha number")
    if ups:
        rec["upasargarthacandrika"] = [{**u, "upasargas": list(u["upasargas"])}
                                       for u in upasarga_index().get((dp_number, ups), [])]
        if not rec["upasargarthacandrika"]:
            rec["empty_reason_upasargarthacandrika"] = "no entry for this upasarga combination with this root"
    else:
        rec["upasargarthacandrika_available"] = sorted(
            "+".join(k[1]) for k in upasarga_index() if k[0] == dp_number)
    shapes = {r["dhatu"], r["dhatu"].rstrip("्")}
    homs = sorted({b for s in shapes for b in dp_by_shape().get(nfc(s), []) if b != dp_number})
    for h in homs:
        rec["homonyms"].append({**_dp_brief(h), "discrimination": _discriminations(dp_number, h),
                                **({"daiva": _daiva_note(h)} if _daiva_note(h) else {})})
    rec["excluded"] = dict(rec["excluded"])
    return rec


SCHEMA_ROOT_COMPACT = "gita-morpheme-root-v2"
UC_MAX_GLOSSES = 4


def _gita_ref(text: str) -> bool:
    """A citation of the Bhagavad-Gītā (gītā 7|6, bhagavadgītāyām, gī0)."""
    return bool(re.search(r"gītā|gīta\s*\d|gī0|bhagavadgīt", text))


def root_record(dp_number: str, upasargas=()) -> dict:
    """The compact morpheme record of ONE root, as a scholar reads it (DESIGN §2.2).

    Input: a Dhātupāṭha number 'GG.NNNN' and the upasargas the verse uses with it (IAST, outermost first).
    Output: {"schema", "status": "ok", "dp", "root", "upasargas", "dhatupatha" (the entry's text),
      "artha", "gana", "pada", "locus" (the Dhātupāṭha line), and only when the sources have them:
      "dhatuvrtti": [{"work", "clause"}] -- each Dhātuvṛtti's artha clause (the sentence its editors tag
          as the artha analysis, arWa_viSleRaNa: 'samādhiś cittavṛttinirodhaḥ'), never its paradigms or rules;
      "upasarga": {"upasargas", "filed_under", "glosses": [{"example", "gloss"}]} -- the
          Upasargārthacandrikā's glosses of the prefixed verb (examples without a gloss, and Gītā examples,
          left out; at most UC_MAX_GLOSSES);
      "not_this_root": one line naming every other Dhātupāṭha entry of the same shape;
      "omitted": what the full record has that this one leaves out, by count}.
    Invariants: IAST NFC; no file path except `locus`; no entry_id, serial, join or schema bookkeeping
    besides `schema`; no whole Dhātuvṛtti text. The full evidence is root_record_full.
    Failure: ValueError for a malformed number, KeyError for a number not in the Dhātupāṭha."""
    full = root_record_full(dp_number, upasargas)
    d = full["dhatupatha"]
    out = {"status": "ok", "dp": dp_number,
           "root": iast(dhatupatha()[dp_number]["dhatu"]).rstrip("्"), "upasargas": full["upasargas"],
           "dhatupatha": d["text"], "artha": d["artha"], "gana": d["gana"], "pada": d["pada"], "locus": d["locus"]}
    clauses = []
    for e in full["dhatuvrtti"]:
        for c in e.get("artha_analysis") or []:
            c = c.strip(" ,।|")
            if c and (e["work"], c) not in clauses:
                clauses.append((e["work"], c))
    if clauses:
        out["dhatuvrtti"] = [{"work": w, "clause": c} for w, c in clauses]
    omitted = {"dhatuvrtti_entries_without_artha_clause": sum(1 for e in full["dhatuvrtti"] if not e.get("artha_analysis")),
               "akhyatacandrika_groups": len(full["akhyatacandrika"]),
               "homonym_discrimination_passages": sum(len(h["discrimination"]) for h in full["homonyms"])}
    if full["upasargarthacandrika"]:
        gl, dropped = [], 0
        for u in full["upasargarthacandrika"]:
            for x in u["examples"]:
                g = x["explanation"].strip(" |")
                if not g or _gita_ref(x["text"]):
                    dropped += 1
                    continue
                if len(gl) < UC_MAX_GLOSSES:
                    gl.append({"example": x["text"].strip(" |"), "gloss": g})
                else:
                    dropped += 1
        out["upasarga"] = {"upasargas": "+".join(full["upasargas"]),
                           "filed_under": sorted({u["dp_entry"] for u in full["upasargarthacandrika"]}),
                           "glosses": gl}
        omitted["upasarga_examples_without_gloss_or_gita_or_beyond_limit"] = dropped
    elif upasargas:
        out["upasarga_note"] = "the Upasargārthacandrikā has no entry for this root with these upasargas"
    if full["homonyms"]:
        out["not_this_root"] = "; ".join(f"{h['aupadesika']} {h['artha']} ({h['dp']}, {h['gana']})" for h in full["homonyms"])
    out["omitted"] = {k: v for k, v in omitted.items() if v}
    return out


_KASHIKA_DEFINES = re.compile(r"(?:bhavati|bhavataḥ|bhavanti|vidhīyate|vidhīyante|ucyate|sañjñā|saṃjñā)\s*$")


def _kashika_definition(text: str) -> tuple[str, list[str]]:
    """(the Kāśikā's defining sentence of a sūtra -- with the anuvṛtti notes before it, 'karaṇādhikaraṇayor
    ity eva' -- and up to three udāharaṇas after it). The defining sentence is the first daṇḍa-closed
    sentence that ends in bhavati/bhavataḥ/bhavanti/vidhīyate (or contains 'pratyayo bhavati'); when none
    does, the first sentence."""
    segs = [x.strip() for x in re.split(r"\|+", text) if x.strip()]
    if not segs:
        return "", []
    k = next((i for i, x in enumerate(segs) if "bhavati" in x or "bhavataḥ" in x or "bhavanti" in x
              or _KASHIKA_DEFINES.search(x)), 0)
    pre = [x for x in segs[:k] if re.search(r"ity\s*eva$|ityeva$|iti vartate$|anuvartate$", x)]
    ex = [x for x in segs[k + 1:k + 8] if len(x.split()) <= 3 and not x.endswith("?")
          and not re.search(r"iti|artha|pavād|grahaṇ|karaṇa|kāraḥ|dṛśyate|ucyate|vartate|—", x)][:3]
    return " | ".join(pre + [segs[k]]), ex


def affix_record(affix: str, kind: str | None = None, sutra: str | None = None) -> dict:
    """The meaning of ONE affix (kṛt, taddhita, lakāra, prayoga, sanādi or case ending) as the grammar states
    it: the verified meaning rows of scripts/gita/translate/affix_meanings.json (through grammar_sutras), each
    with the sūtra's text and the Kāśikā's defining sentence and udāharaṇas -- text, not paths.

    Input: the affix as the grammar layer names it ('ghañ', 'ap', 'kta', 'matup', 'dvitīyā', 'laṭ');
    optionally its kind ('krt', 'taddhita', 'lakara', 'prayoga', 'sanadi', 'vibhakti') and one sūtra to keep.
    Output: {"affix", "status": "ok" | "empty", "meanings": [{"kind", "sutra", "sutra_text", "artha",
    "kashika", "examples"}]} ("empty" with `empty_reason` when no verified row names the affix).
    Failure: ValueError for an empty affix name."""
    if not isinstance(affix, str) or not affix.strip():
        raise ValueError("affix must be a non-empty string")
    affix = nfc(affix.strip())
    GS = _grammar_sutras()
    kinds = [kind] if kind else [k for k in ("krt", "taddhita", "lakara", "prayoga", "sanadi", "vibhakti")
                                 if affix in (GS._affix_table().get(k) or {})]
    rows = [r for k in kinds for r in GS.affix_meanings(k, affix)]
    if sutra:
        rows = [r for r in rows if r["sutra"] == sutra]
    out = {"affix": affix, "status": "ok" if rows else "empty", "meanings": []}
    for r in rows:
        k = r.get("kashika") or {}
        d, ex = _kashika_definition(k.get("text") or "")
        m = {"kind": r["kind"], "sutra": r["sutra"], "sutra_text": r.get("text"), "artha": r.get("artha")}
        if d:
            m["kashika"] = d
        if ex:
            m["examples"] = ex
        if not k:
            m["kashika_missing"] = "the sūtra index has no Kāśikā span for this sūtra"
        out["meanings"].append(m)
    if not rows:
        out["empty_reason"] = (f"no verified meaning row for {affix!r}" + (f" of kind {kind}" if kind else "")
                               + " in affix_meanings.json or the grammar study's additions")
    return out


@functools.lru_cache(maxsize=1)
def _grammar_sutras():
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.append(here)
    import grammar_sutras
    return grammar_sutras


# ------------------------------------------------------------------ kośas (headword-keyed JSON)
LINGA = {"P": "puṃ", "M": "puṃ", "m": "puṃ", "PUM": "puṃ", "पुं": "puṃ", "पुंल्लिङ्ग": "puṃ",
         "S": "strī", "F": "strī", "STRI": "strī", "Stri": "strī", "स्त्री": "strī",
         "N": "napuṃ", "NAP": "napuṃ", "नपुं": "napuṃ", "नपुंसक": "napuṃ",
         "V": "triṣu (vācyaliṅga)", "Tri": "triṣu (vācyaliṅga)", "T": "triṣu (vācyaliṅga)",
         "A": "avyaya", "Avyaya": "avyaya", "avyaya": "avyaya", "Indec": "avyaya", "Ind": "avyaya",
         "PN": "puṃ/napuṃ", "पुंनपुंसक": "puṃ/napuṃ", "PS": "puṃ/strī", "पुंस्त्री": "puṃ/strī",
         "SN": "strī/napuṃ", "PB": "puṃ bahuvacana", "SB": "strī bahuvacana", "PD": "puṃ dvivacana",
         "SD": "strī dvivacana", "NA": "napuṃ/avyaya", "पुंस्त्रीनपुंसक": "puṃ/strī/napuṃ"}


def _linga(code: str) -> str:
    code = (code or "").strip()
    if code in LINGA:
        return LINGA[code]
    parts = [p for p in re.split(r"[,/ ]+", code) if p]
    if parts and all(p in LINGA for p in parts):
        return "/".join(LINGA[p] for p in parts)
    return f"unnormalised:{iast(code) if code else ''}"


def _section(work: str, num: str) -> str:
    if work == "amara":
        return {"3.3": "nānārtha", "3.4": "avyaya", "3.5": "liṅgādisaṃgraha"}.get(num[:3], "paryāya")
    if work == "halayudha":
        return "nānārtha" if num.startswith("5.") else "paryāya"
    if num.startswith("8.7."):
        return "avyaya"
    return "nānārtha" if num[:2] in ("6.", "7.", "8.") else "paryāya"


def _align_lines(texts: list[str], lines: list[str], window: int = 25, threshold: float = 0.72) -> list[int | None]:
    """Monotone alignment of verses to the lines of a copy: verse i -> 1-based line or None."""
    keys = [letters(l) for l in lines]
    out, ptr = [], 0
    for t in texts:
        k = letters(t)
        best, bj = 0.0, None
        for j in range(max(0, ptr - 5), min(len(lines), ptr + window)):
            if not keys[j]:
                continue
            r = 1.0 if keys[j] == k else _ratio(k, keys[j])
            if r > best:
                best, bj = r, j
                if r == 1.0:
                    break
        if bj is not None and best >= threshold:
            out.append(bj + 1)
            ptr = bj + 1
        else:
            out.append(None)
    return out


@functools.lru_cache(maxsize=None)
def amara_gretil() -> dict[int, dict]:
    """amara.json index -> {'numbers': 'k.v.a–b' (GRETIL half-verse serials), 'line': gretil line}."""
    lines = _lines(P_AMARA_GRETIL)
    halves = []  # (k, v, n, line, letters)
    for ln, l in enumerate(lines, 1):
        for m in re.finditer(r"\(([०-९]+)\.([०-९]+)\.([०-९]+)\)\s*([^(]*)", l):
            k, v, n = (int(x.translate(DEVA_DIGITS)) for x in m.groups()[:3])
            halves.append((k, v, n, ln, letters(m.group(4))))
    by_text = collections.defaultdict(list)
    for i, h in enumerate(halves):
        if h[4]:
            by_text[h[4]].append(i)
    data = json.loads(KOSHA["amara"][0].read_text(encoding="utf-8"))["data"]
    out, ptr = {}, 0
    for i, x in enumerate(data):
        parts = [letters(p) for p in re.split(r"[।॥]", x["text"]) if letters(p)]
        hits = []
        for p in parts:
            cand = [j for j in by_text.get(p, []) if j >= ptr - 3]
            if cand:
                j = cand[0]
            else:
                best, j = 0.0, None
                for jj in range(max(0, ptr - 3), min(len(halves), ptr + 30)):
                    rr = _ratio(p, halves[jj][4])
                    if rr > best:
                        best, j = rr, jj
                if best < 0.7:
                    j = None
            if j is not None:
                hits.append(j)
                ptr = j + 1
        if hits:
            a, b = halves[min(hits)], halves[max(hits)]
            num = f"{a[0]}.{a[1]}.{a[2]}" + (f"–{b[2]}" if b[2] != a[2] else "")
            out[i] = {"numbers": num, "line": a[3]}
    return out


@functools.lru_cache(maxsize=None)
def kosha_index() -> dict:
    """{'data': {work: entries}, 'lines': {work: [line|None]}, 'head': {work: {headword: [(i, wordrec)]}},
    'artha': {work: {artha: [(i, wordrec)]}}, 'tok': {token: [(work, i)]}}"""
    data, lines, head, artha, tok = {}, {}, {}, {}, collections.defaultdict(list)
    for work, (jp, cp, _t) in KOSHA.items():
        d = json.loads(jp.read_text(encoding="utf-8"))["data"]
        data[work] = d
        lines[work] = _align_lines([x["text"] for x in d], _lines(cp))
        h, a = collections.defaultdict(list), collections.defaultdict(list)
        for i, x in enumerate(d):
            for w in x["words"]:
                h[nfc(w["word"])].append((i, w))
                if w.get("artha"):
                    a[nfc(w["artha"])].append((i, w))
            for t in set(tokens(x["text"])):
                tok[t].append((work, i))
        head[work], artha[work] = dict(h), dict(a)
    return {"data": data, "lines": lines, "head": head, "artha": artha, "tok": dict(tok)}


def _kosha_locus(work: str, i: int) -> dict:
    ki = kosha_index()
    x = ki["data"][work][i]
    ln = ki["lines"][work][i]
    cp = KOSHA[work][1]
    q = {"num": x["num"], "locus": f"{rel(cp)}:{ln}" if ln else f"{rel(KOSHA[work][0])}#{x['num']}",
         "json": f"{rel(KOSHA[work][0])}#{x['num']}"}
    text = _lines(cp)[ln - 1] if ln else x["text"]
    q.update(_quote(text))
    if work == "amara":
        g = amara_gretil().get(i)
        if g:
            q["gretil"] = f"Amara {g['numbers']}"
            q["gretil_locus"] = f"{rel(P_AMARA_GRETIL)}:{g['line']}"
    return q


@functools.lru_cache(maxsize=300_000)
def _lemma_keys(lemma: str) -> frozenset[str]:
    """Devanāgarī keys under which a stem may be filed: stem, nominatives, and the consonant stem written
    with and without its final virāma."""
    ks = set(deva_forms(lemma))
    d = deva(lemma)
    ks |= {d, d.rstrip("्")}
    ks |= {_anusvara_to_nasal(k) for k in ks} | {_NASAL_BEFORE_CONS.sub("ं", k) for k in ks}
    return frozenset(nfc(k) for k in ks)


_NASAL_OF = {**dict.fromkeys("कखगघ", "ङ्"), **dict.fromkeys("चछजझ", "ञ्"), **dict.fromkeys("टठडढ", "ण्"),
             **dict.fromkeys("तथदध", "न्"), **dict.fromkeys("पफबभ", "म्")}


def _anusvara_to_nasal(k: str) -> str:
    return re.sub(r"ं(?=([क-भ]))", lambda m: _NASAL_OF.get(m.group(1), "ं"), k)


@functools.lru_cache(maxsize=None)
def _sorted_kosha_tokens() -> list[str]:
    return sorted(kosha_index()["tok"])


@functools.lru_cache(maxsize=300_000)
def _head_keys(lemma: str) -> frozenset[str]:
    """Devanāgarī keys under which a kośa JSON files the stem as a HEADWORD: the stem as written (with and
    without a final virāma, either nasal spelling) and, for a consonant stem only, its nominative singular
    (मनस् / मनः, आत्मन् / आत्मा), which some entries use as the headword. An -a/-i/-u stem's nominative is not a
    key: 'paraḥ', 'param' are other words' forms as often as this stem's."""
    d = deva(lemma)
    ks = {d, d.rstrip("्")}
    if lemma[-1] not in "aāiīuūṛṝeo":
        ks |= set(deva_forms(lemma))
    ks |= {_anusvara_to_nasal(k) for k in ks} | {_NASAL_BEFORE_CONS.sub("ं", k) for k in ks}
    return frozenset(nfc(k) for k in ks)


MENTION_MIN = 4
# sarvādi (1.1.27 with the gaṇapāṭha): the kośas' own metalanguage uses their forms ('param' = next, 'anyat')
SARVADI = frozenset("sarva viśva ubha ubhaya anya anyatara itara katara katama eka dvi tva sva para pūrva apara "
                    "avara dakṣiṇa uttara adhara nema sama sima".split())


def kosha_senses(lemma: str) -> tuple[list[dict], list[dict], collections.Counter]:
    """(senses, reverse senses, excluded) from the headword-keyed kośas, headword-exact: an entry counts only
    when the JSON's own analysis of the verse names the lemma as one of its words (`word`), never because a
    form of the lemma occurs in the verse text (nṛ's 'nā' is the Amarakośa's gender label in 134 verses).
    Each sense item: {"work", "ref" (Amara k.v.half-verses, else the JSON number), "section", "headword",
    "gender" (the kośa's liṅga label), "concept" (the group's artha / the nānārtha senses), "text" (the
    verse: the synonym line itself), "locus"}."""
    ki = kosha_index()
    keys = _head_keys(lemma)
    senses, reverse, excl = [], [], collections.Counter()
    for work in KOSHA:
        hits = collections.OrderedDict()
        for k in keys:
            for i, w in ki["head"][work].get(k, []):
                hits.setdefault(i, []).append(w)
        for i, ws in sorted(hits.items()):
            num = ki["data"][work][i]["num"]
            loc = _kosha_locus(work, i)
            item = {"work": KOSHA[work][2], "ref": loc.get("gretil") or f"{KOSHA[work][2].split(',')[0].split(' ')[0]} {num}",
                    "num": num, "section": _section(work, num), "headword": iast(ws[0]["word"]),
                    "gender": sorted({_linga(w["linga"]) for w in ws}),
                    "concept": sorted({iast(w["artha"]) for w in ws if w.get("artha")}),
                    "text": loc["text"], "locus": loc["locus"]}
            senses.append(item)
        rev = collections.OrderedDict()
        for k in keys:
            for i, w in ki["artha"][work].get(k, []):
                if nfc(w["word"]) in keys or _section(work, ki["data"][work][i]["num"]) != "nānārtha":
                    continue
                rev.setdefault((i, w["word"]), w)
        for (i, word), w in rev.items():
            loc = _kosha_locus(work, i)
            reverse.append({"work": KOSHA[work][2], "num": ki["data"][work][i]["num"], "headword": iast(word),
                            "gender": _linga(w["linga"]), "sense": iast(w["artha"]), "text": loc["text"],
                            "locus": loc["locus"]})
        shown = set(hits) | {i for i, _ in rev}
        # a verse the JSON leaves unanalysed may still name the word: kept only for a whole-word nominative of
        # at least MENTION_MIN letters ('pumbhāve tatkriyāyāṃ ca pauruṣaṃ', Amara 3.3); a shorter form is
        # another word as often as this one (nṛ's 'nā' is the Amarakośa's gender label in 134 verses)
        nom = set(deva_forms(lemma)) - {deva(lemma)} if lemma[-1] not in "āīū" else set(deva_forms(lemma))
        ment = {}
        for f in (nom if lemma not in SARVADI else ()):
            for w2, i in ki["tok"].get(f, []):
                if w2 == work and i not in shown:
                    ment.setdefault(i, set()).add(f)
        for i, fs in sorted(ment.items()):
            if max(_phonemes(iast(f)) for f in fs) < MENTION_MIN:
                excl["kosha_short_form_mentions_dropped"] += 1
                continue
            if any(len(ki["data"][work][i]["words"]) and nfc(w["word"]) in fs for w in ki["data"][work][i]["words"]):
                continue
            num = ki["data"][work][i]["num"]
            loc = _kosha_locus(work, i)
            senses.append({"work": KOSHA[work][2], "ref": loc.get("gretil") or f"{KOSHA[work][2].split(',')[0].split(' ')[0]} {num}",
                           "num": num, "section": _section(work, num), "headword": lemma,
                           "match": "whole-word nominative in a verse the JSON leaves unanalysed",
                           "text": loc["text"], "locus": loc["locus"]})
            excl["kosha_unanalysed_nominative_mentions_kept"] += 1
    stem = deva(lemma)
    toks = _sorted_kosha_tokens()
    lo = bisect.bisect_left(toks, stem)
    hi = bisect.bisect_left(toks, stem + "\U0010ffff")
    keys_ = _lemma_keys(lemma)
    excl["kosha_compound_tokens_beginning_with_the_stem"] = sum(
        len(ki["tok"][t]) for t in toks[lo:hi] if t not in keys_ and len(t) > len(stem) + 1)
    return senses, reverse, excl


# ------------------------------------------------------------------ SKD / VCP
@functools.lru_cache(maxsize=None)
def _dict(name: str) -> dict:
    path = P_SKD if name == "skd" else P_VCP
    return json.loads(path.read_text(encoding="utf-8"))["data"]


def _degeminate(s: str) -> str:
    return re.sub(r"र्([क-ह])्\1", r"र्\1", s)


_VCP_GENDER = re.compile(r"^(\S+)\s+((?:पु०|स्त्री०|स्त्री(?=\s)|न०|त्रि०|अव्य०|क्ली०)(?:\s*(?:पु०|स्त्री०|न०|त्रि०|क्ली०))*)")
_VCP_ROOT = re.compile(r"^\S+\s+[^०।]{1,60}?\s+(भ्वा|अदा|जुहो|ह्वा|दि|स्वा|तु|रु|तना|क्र्या|चु)०")
# a VCP sense number: one or two Devanāgarī digits after a space, daṇḍa or comma, followed by a space or a
# letter (१ऋद्धि…), never by another digit (१०६ is a chapter number)
_VCP_NUM = re.compile(r"(?:^|[\s।,|])([०-९]{1,2})(?=\s|[ऀ-ॣ])")
GLOSS_CHARS = 160


def _head_key(head_deva: str) -> str:
    """A dictionary head as a lookup key: a bracketed variant dropped (तत्त्व(त्व), त(त्व)त्त्वं), spaces and
    a final visarga/anusvāra/comma removed, an r-doubled consonant undoubled."""
    h = re.sub(r"\([^)]*\)", "", nfc(head_deva)).replace(" ", "")
    return _degeminate(h).rstrip("ःं,")


def _mask_quotes(t: str) -> str:
    return re.sub(r"“[^“”]*”", lambda m: " " * len(m.group(0)), t)     # an unclosed “ masks nothing


def _sense(n, seg_deva: str, locus: str, kind: str | None = None) -> dict:
    """One numbered sense: `gloss` is its defining words (up to the first quotation or example, at most
    GLOSS_CHARS characters, the cut recorded), `text` the whole segment, verbatim IAST."""
    seg = re.sub(r"\s+", " ", seg_deva).strip(" ।,॥")
    cut = re.search(r"“|\(\s*(?:यथा|तथा)|(?:यथा|तथा च)\s*[,।]", seg)
    g = _quote(seg[:cut.start()].strip(" ,।-") if cut and cut.start() > 1 else seg, GLOSS_CHARS)
    out = {"n": n, "gloss": g["text"], "text": iast(seg), "locus": locus}
    if "truncated_chars" in g:
        out["gloss_cut_chars"] = g["truncated_chars"]
    if kind:
        out["kind"] = kind
    return out


def _vcp_parse(t: str, locus: str) -> dict:
    """A Vācaspatya entry, whole: head, gender, the etymology sentence, the preamble before sense 1, and
    every numbered sense with its full text. VCP numbers its senses १ २ ३ …; when the first sense is left
    unnumbered (कर्मन्: the grammatical sense, then २ वैशेषिक…), the text between the etymology and २ is
    sense 1. An entry with no numbering is one sense (n None) holding the whole body."""
    m = _VCP_GENDER.match(t)
    head = m.group(1) if m else t.split()[0]
    gender = m.group(2) if m else ""
    body0 = m.end() if m else len(head)
    after = t[body0:]
    first_danda = after.find("।")
    etym = after[:first_danda].strip() if 0 <= first_danda < 300 else ""
    masked = _mask_quotes(t)
    seq, k = [], 1
    for x in _VCP_NUM.finditer(masked, body0):
        n = int(x.group(1).translate(DEVA_DIGITS))
        if re.match(r"\s*(त०|अ०|पु०\s*\d)", masked[x.end(1):x.end(1) + 4]):
            continue
        if n == k or (k == 1 and n == 2 and not seq):
            seq.append((n, x.start(1), x.end(1)))
            k = n + 1
    senses = []
    pre_end = seq[0][1] if seq else len(t)
    etym_end = body0 + (first_danda + 1 if etym else 0)
    if seq and seq[0][0] == 2:
        if t[etym_end:pre_end].strip(" ।,"):
            senses.append(_sense(1, t[etym_end:pre_end], locus, "unnumbered in the source"))
        pre_end = etym_end
    preamble = t[body0:pre_end]
    for j, (n, a, b) in enumerate(seq):
        e = seq[j + 1][1] if j + 1 < len(seq) else len(t)
        senses.append(_sense(n, t[b:e], locus))
    if not seq:
        body = t[etym_end:] if etym else after
        if body.strip(" ।,"):
            senses.append(_sense(None, body, locus))
        preamble = t[body0:etym_end]
    return {"head": head, "gender": gender, "etym": etym, "preamble": preamble.strip(" ।,"), "senses": senses,
            "numbered": bool(seq)}


def _split_outside_quotes(t: str, sep: str) -> list[str]:
    out, cur, depth = [], [], 0
    for ch in t:
        if ch in "“‘(":
            depth += 1
        elif ch in "”’)" and depth:
            depth -= 1
        if ch == sep and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


def _skd_parse(t: str, locus: str) -> dict:
    """A Śabdakalpadruma entry, whole: head (the words before the first comma), gender, the bracketed
    etymology, and every '॥'-closed group as one sense with its full text (SKD does not number senses; a
    group is a sense or a set of senses closed by its source, 'इति मेदिनी ॥'). Groups after the '॥ * ॥'
    rule are the encyclopedic notes (kind 'note')."""
    m = re.match(r"^([^,]+),\s*(?:\[[^\]]*\]\s*)?([^,(]{0,25}?),\s*", t)
    head = m.group(1).strip() if m else t.split()[0]
    gender = m.group(2).strip() if m else ""
    rest = t[m.end():] if m else t[len(head):]
    etym = None
    if rest.startswith("("):
        depth, j = 0, 0
        for j, ch in enumerate(rest):
            depth += ch == "("
            depth -= ch == ")"
            if depth == 0:
                break
        etym, rest = rest[1:j], rest[j + 1:]
    senses, note = [], False
    for seg in _split_outside_quotes(rest, "॥"):
        s = seg.strip(" ।")
        if not s:
            continue
        if s == "*":
            note = True
            continue
        senses.append(_sense(len(senses) + 1, s, locus, "note" if note else None))
    return {"head": head, "gender": gender, "etym": etym, "senses": senses}


# ------------------------------------------------------------------ naming passages
# Why a word or name means what it does, in the sources' own words: the dictionaries' labelled nirukti
# passages and quotations, and the Mahābhārata's own name derivations (name_passages).
NAMING_LABEL = re.compile(r"niruktiḥ|niruktir|niruktiś|nāmatā|nāmanirukt|nāmakāraṇ|nāmanirvacan|saṃjñākāraṇ|"
                          r"nāmahetu")
_L = "a-zāīūṛṝḷṃḥṅñṭḍṇśṣ"
# naming words; the lookbehinds admit a cause fused before them (tenāhur, tato'sau)
# naming words, matched against a whole folded token (a cause may be fused before: tenāhur)
NAMING_RX = re.compile(r"(?:ten|tasmān|tasmād|m)?(?:nām(?:a|nā|ata[ḥsś]?|ato|adheya[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*|ā[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*|"
                       r"ai[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*)|vidu[ḥrsś]|āhu[ḥrsś]|ucyate|ucyase|ucyante|procyate|procyase|"
                       r"smṛta[ḥsś]?|smṛto|smṛtā[ḥsś]?|smṛtam|smṛtaṃ|smṛtau|abhidhīyate|kīrtyate|"
                       r"(?:abhi)?saṃjñit[aoā][ḥsśṃm]?|(?:vi|pra)?khyāt[aoā][ḥsśṃm]?|prathit[aoā][ḥsśṃm]?|pracakṣate|"
                       r"vedy[aoā][ḥsśṃm]?)")
# 'śrutaḥ' (heard) names only after iti: 'vāsudeva iti śrutaḥ'
ITI_NAMING_RX = re.compile(r"(?:vi)?śrut[aoā][ḥsśṃm]?")
# causes, matched against a whole folded token; tataḥ/tato (also 'then') counts only beside the name
CAUSE_RX = re.compile(r"(?:tena|tenā[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*|tenai[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*|teno|tasmā[tdcjnl]|yasmā[tdcjnl]|"
                      r"asmā[tdcjnl]|ata[ḥsś]|ato|yata[ḥsś]|yato|[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*hetu[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*|"
                      r"kāraṇ[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*)")
THEN_RX = re.compile(r"tata[ḥsś]|tato")
BY_NAME_RX = re.compile(r"nāmata[ḥsś]?|nāmato|nāmnā")
INTERROGATIVE = {"kathaṃ", "katham", "kiṃ", "kim", "kva", "ko", "kaḥ", "kā", "kas", "kaś"}
ITI_RX = re.compile(r"(?:iti|ity)")
# an ablative of reason by its formation: action noun (vasanāt, vikramaṇād), abstract (vasutvād), -bhāvāt,
# -yogāt; other ablatives count only in pairs ('maunād dhyānāc ca yogāc ca')
STRICT_REASON = re.compile(r".*(?:an|aṇ|tv|bhāv|yog)ā[tdcjn]")
# ablatives that are adverbs, not reasons
_NOT_REASON = {"paścāt", "paścād", "sākṣāt", "sākṣād", "akasmāt", "akasmād", "kasmāt", "kasmād", "sakāśāt", "sakāśād",
               "purastāt", "purastād", "adhastāt", "adhastād", "upariṣṭāt", "upariṣṭād", "dūrāt", "dūrād", "ārāt",
               "samantāt", "samantād", "balāt", "balād", "tasmāt", "tasmād", "yasmāt", "yasmād", "asmāt", "asmād",
               "antikāt", "antikād", "sthānāt", "sthānād", "śāsanāt", "śāsanād", "vacanāt", "vacanād", "niyogāt",
               "niyogād", "nideśāt", "nideśād", "ādeśāt", "ādeśād"}


def _fold(s: str) -> str:
    """IAST for matching only: lower case, no hyphens, a nasal before a consonant written ṃ, a consonant
    doubled after r undoubled (SKD's sarvva, arjjuna), tt before r single (puttra)."""
    t = nfc(s).lower().replace("-", "").replace("ṁ", "ṃ").replace("~", "")
    t = re.sub(r"[ṅñṇnm](?=[kgcjṭḍtdpbśṣsh])", "ṃ", t)
    t = re.sub(r"(?<=r)(kh|gh|ch|jh|ṭh|ḍh|th|dh|ph|bh|[kgcjṭḍtdpbmyvlśṣsn])\1", r"\1", t)
    return t.replace("ttr", "tr")


def _ftokens(text: str) -> list[str]:
    return [("a" + w[1:]) if w.startswith("'") else w for w in re.findall(rf"[{_L}']+", _fold(text))]


_NOM_ACC = {  # stem class -> endings of the nominative and accusative, and the vocative fused with iti
    "a": "aḥ o as aś aṣ ar am aṃ eti ā āḥ ās āś au ān āṃ",
    "ā": "ā ām āṃ eti āḥ",
    "i": "iḥ ir is iś iṣ im iṃ īti ayaḥ ayo",
    "ī": "ī īm īṃ īti yaḥ",
    "u": "uḥ ur us uś uṣ um uṃ ūti",
    "in": "ī īti inam inaṃ inaḥ ino inau",
    "an": "ā ānam ānaṃ",
}


_VOC = {"a": "a", "ā": "e", "i": "e", "ī": "i", "u": "o", "in": "in", "an": "an"}


@functools.lru_cache(maxsize=20_000)
def _name_rx(lemma: str) -> tuple[re.Pattern, frozenset[str]] | None:
    """(a regex for a folded token that names the stem in the nominative or accusative, iti fused or not,
    or as the first member of '…-nāma-' or of its abstract in -tva/-tā (pāṇḍutvam); the vocative forms, which
    name only before iti). None for a stem too short to search (under four letters)."""
    f = _fold(lemma)
    if len(f) < 4:
        return None
    if f.endswith(("in", "an")) and len(f) > 4:
        base, cls = f[:-2], f[-2:]
    elif f[-1] in "aāiīu":
        base, cls = f[:-1], f[-1]
    else:
        base, cls = f, None
    ends = "|".join(sorted(map(re.escape, _NOM_ACC[cls].split()), key=len, reverse=True)) if cls else ""
    whole = rf"{re.escape(base)}(?:{ends})" if cls else re.escape(f)
    voc = frozenset({base + _VOC[cls]} if cls else {f})
    return re.compile(rf"(?:{whole}|{re.escape(f)}(?:nām|tv|tā)[{_L}]*)"), voc


def _is_reason(tok: str) -> bool:
    """An ablative (-āt/-ād/-āc/-āj) of five letters or more: not an adverb (paścāt) nor a short optative
    in -yāt (syāt, dadyāt, kuryāt)."""
    return len(tok) >= 5 and tok[-2:] in ("āt", "ād", "āc", "āj") and tok not in _NOT_REASON \
        and not (len(tok) <= 6 and tok.endswith(("yāt", "yād", "yāc", "yāj")))


_PRONOUN_INSTR = ("ena", "eṇa", "inā", "iṇā", "unā", "uṇā", "anā", "aṇā", "ayā", "ā")


@functools.lru_cache(maxsize=20_000)
def _echo_keys(lemma: str) -> tuple[str, ...]:
    """Beginnings of the name's own parts, to find the words a derivation explains it by: each member of
    its compound split (dhana, jaya), or the stem itself, cut to all but its last two letters (at least
    four: keśa, bībhat); a privative's stem without its a- (acyuta -> cyut); a vṛddhi derivative's
    base (pāñcajanya -> pañcajan)."""
    parts = list(split_compound(lemma) or ()) or [lemma]
    keys = set()
    for m in parts:
        f = _fold(m)
        if len(f) >= 4 and m not in CLOSED_FIRST_MEMBERS:
            keys.add(f[:max(4, len(f) - 2)])
    f = _fold(lemma)
    if f.startswith("a") and len(f) >= 5:
        keys.add(f[1:5])
    for k in list(keys):                     # a vṛddhi derivative echoes its base: pāñcajanya <- pañcajana
        m = re.match(r"([^aāiīuūṛeo]*)(ā|ai|au|ār)(.*)", k)
        if m:
            for b in {"ā": ("a",), "ai": ("i", "e"), "au": ("u", "o"), "ār": ("ṛ",)}[m.group(2)]:
                keys.add(m.group(1) + b + m.group(3))
    return tuple(sorted(keys))


def _initial_variants(w: str) -> tuple[str, ...]:
    """A folded token and its form before an initial consonant sandhi: dhṛṣīkeśa (after -d) -> hṛṣīkeśa,
    ch- -> ś-."""
    if w.startswith("dh"):
        return w, w[1:]
    if w.startswith("ch"):
        return w, "ś" + w[2:]
    return (w,)


def _naming_score(tokens: list[str], lemma: str) -> tuple[int, str]:
    """How plainly a passage (its folded tokens) says why a name is given.
    3: a token names the stem (nominative or accusative, or with iti) within four tokens of a naming word
       (nāma, viduḥ, āhuḥ, ucyate, smṛtaḥ, saṃjñitaḥ, vedyaḥ …), and the passage gives a reason: a cause
       within six tokens (tena — not the pronoun of a following instrumental —, tasmāt, yasmāt, ataḥ, yataḥ,
       hetu, kāraṇa, an action-noun or abstract ablative, tataḥ beside both; or any ablative of reason up
       to eight tokens before the naming word: 'tasya vadhād … madhusūdanam ity āhuḥ'), a word echoing the name's own
       parts (karma bībhatsaṃ … bībhatsuḥ; keśa-saṃjñitāḥ … keśavam), or iti on the name
       ('tena mām arjunaṃ viduḥ', 'keśavaṃ tasmān mām āhuḥ', 'vāsudevas tato vedyaḥ'); the naming word
       may be four tokens away ('kṛṣṇa ity eva daśamaṃ nāma');
       or a cause up to four tokens before the name with an echo earlier ('tasmān na cyutapūrvo 'ham
       acyutaḥ'; 'āpo nārā iti proktā … ato nārāyaṇaḥ').
    2: the name with iti and a naming word, without a reason ('vāsudeva iti śrutaḥ': known as); the name
       beside 'by name' ('saṃjayo nāmataś ca tvaṃ na ca paśyāmi tat tvayi', 5.132.7);
       or ablatives of reason by the name ('tadbhāvāt puṇḍarīkākṣo dasyutrāsāj janārdanaḥ': two of them, or
       one action noun, abstract, -bhāva or -yoga; an ablative within four tokens of the name), kind
       'ablatives', which name_passages keeps only in a chapter of names.
    0 otherwise. A bare vocative (pārtha, keśava) is not a name mention: addresses are not namings."""
    n = len(tokens)
    nr = _name_rx(lemma)
    if nr is None:
        return 0, ""
    rx, voc = nr
    pos = [k for k, w in enumerate(tokens) if any(rx.fullmatch(x) for x in _initial_variants(w))
           or (w in voc and k + 1 < n and ITI_RX.fullmatch(tokens[k + 1]))]
    if not pos:
        return 0, ""
    iti_at = {k for k in pos if tokens[k].endswith(("īti", "eti", "ūti")) or
              (k + 1 < n and ITI_RX.fullmatch(tokens[k + 1]))}
    namings = [k for k, w in enumerate(tokens)
               if (NAMING_RX.fullmatch(w) and not (w.startswith("nām") and k and tokens[k - 1] in INTERROGATIVE))
               or (k >= 1 and (k - 1 in iti_at or k - 2 in iti_at) and ITI_NAMING_RX.fullmatch(w))]
    reasons = [k for k, w in enumerate(tokens) if _is_reason(w) and k not in pos]
    strict = [k for k in reasons if STRICT_REASON.fullmatch(tokens[k])]
    causes = [k for k, w in enumerate(tokens)
              if (CAUSE_RX.fullmatch(w) and not (w == "tena" and k + 1 < n and tokens[k + 1].endswith(_PRONOUN_INSTR)))
              or (THEN_RX.fullmatch(w) and any(abs(k - p) <= 2 for p in pos) and any(abs(k - x) <= 2 for x in namings))]
    causes += strict
    keys = _echo_keys(lemma)
    base = _fold(lemma)[:-1] if _fold(lemma)[-1:] in "aāiīuū" else _fold(lemma)
    echoes = [k for k, w in enumerate(tokens) if k not in pos and not w.startswith(base)
              and any(w.startswith(x) for x in keys)]
    for p in pos:
        for w in namings:
            if abs(w - p) > 4:
                continue
            if any(min(abs(c - p), abs(c - w)) <= 6 for c in causes if c not in (p, w)) or \
                    any(r < w and w - r <= 8 for r in reasons):
                return 3, "the name, a naming word and a cause"
            if any(abs(e - p) <= 8 for e in echoes):
                return 3, "the name, a naming word and a word of its own parts"
        if any(0 < p - c <= 4 for c in causes) and any(e < p for e in echoes):
            return 3, "a word of the name's own parts, a cause, then the name"
    if any(abs(w - p) <= 3 for p in iti_at for w in namings):
        return 2, "known by the name (iti and a naming word, no reason given)"
    if any(abs(k - p) <= 1 and BY_NAME_RX.fullmatch(tokens[k]) for p in pos for k in range(max(p - 1, 0), min(p + 2, n))):
        return 2, "the name with 'by name' (nāmataḥ, nāmnā): the name taken at its word"
    if (strict or len(reasons) >= 2) and any(abs(r - p) <= 4 for r in reasons for p in pos):
        return 2, "ablatives"
    return 0, ""


def _naming_in_entry(text_iast: str, lemma: str) -> list[dict]:
    """Passages of a dictionary entry that say why the word means what it does: a labelled one ('asya
    niruktir yathā', 'tannāmatākāraṇañ ca uktaṃ yathā', 'nāmaniruktyādikaṃ'), from the sentence of its label
    to the end of the first quotation after it that holds a naming verse (else the first quotation; at most
    3,000 characters); and any verse of a quotation “…” that names the lemma as _naming_score scores 3 (a
    naming word near the name, and a cause or iti). Definitions without a naming word are senses."""
    out, covered = [], []
    t = text_iast
    rx = _name_rx(lemma)
    for m in NAMING_LABEL.finditer(t):
        if any(a <= m.start() < b for a, b in covered):
            continue
        a = max(t.rfind("|", 0, m.start()), t.rfind("(", 0, m.start()), t.rfind("”", 0, m.start())) + 1
        end = None
        for q in re.finditer(r"“([^“”]*)”", t[m.end():m.end() + 3000]):
            qb = m.end() + q.end()
            if end is None:
                end = qb
            if rx and any(_naming_score(_ftokens(h), lemma)[0] >= 2 for h in _verses_of(q.group(1))):
                end = qb
                break
        if end is None:
            nxt = t.find("|", m.end())
            end = nxt if nxt > 0 else min(len(t), m.end() + 400)
        out.append({"text": t[a:end].strip(" |"), "why": f"labelled '{m.group(0)}'"})
        covered.append((a, end))
    if rx is None:
        return out
    for q in re.finditer(r"“([^“”]*)”", t):
        if any(a <= q.start() < b for a, b in covered):
            continue
        halves = [h.strip() for h in re.split(r"\|+", q.group(1)) if h.strip()]
        hit = [k for k in range(len(halves)) if _naming_score(_ftokens(" ".join(halves[k:k + 3])), lemma)[0] >= 3]
        if not hit:
            continue
        if len(halves) <= 6:
            text = q.group(0)
        else:
            a, b = max(hit[0] - 1, 0), min(hit[-1] + 4, len(halves))
            text = ("… " if a else "") + " | ".join(halves[a:b]) + (" …" if b < len(halves) else "")
        tail = re.match(r"[^|“(]{0,40}", t[q.end():]).group(0).rstrip()
        out.append({"text": (text + " " + tail).strip(), "why": "a quotation that names the word and says why"})
        covered.append((q.start(), q.end()))
    return out


def _verses_of(quote: str) -> list[str]:
    halves = [h.strip() for h in re.split(r"\|+", quote) if h.strip()]
    return [" ".join(halves[k:k + 3]) for k in range(len(halves))] or [quote]


P_MBH = PRAKRIYA / "corpus/acquisition-20261109/itihasa/mahabharata_bori_gretil/mahabharata_bori_constituted_iast.txt"
_MBH_LINE = re.compile(r"^(\d+)\.(\d+)\.(\d+)([a-f]?)\t(.*)$")


@functools.lru_cache(maxsize=1)
def _mbh() -> dict:
    """The BORI constituted Mahābhārata by verse, the Gītā (6.23–6.40) left out: verses [(locus, [(line_no,
    half_locus, text)])], their folded tokens, and an index token -> verse numbers."""
    verses, toks, index = [], [], collections.defaultdict(list)
    cur = None
    for no, line in enumerate(_lines(P_MBH), 1):
        m = _MBH_LINE.match(line)
        if not m or not m.group(4):            # speaker lines ('arjuna uvāca') and prose headers
            continue
        p, a, v = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if p == 6 and 23 <= a <= 40:
            continue
        loc = f"{p}.{a}.{v}"
        if cur is None or verses[cur][0] != loc:
            verses.append((loc, []))
            toks.append([])
            cur = len(verses) - 1
        verses[cur][1].append((no, loc + m.group(4), m.group(5)))
        toks[cur] += _ftokens(m.group(5))
    for k, ts in enumerate(toks):
        for w in set(ts):
            index[w].append(k)
    return {"verses": verses, "tokens": toks, "index": dict(index), "vocab": sorted(index)}


NAMES_CHAPTER = re.compile(r"nām(?:anirvacan|ahetav|akarm|adheyāni|āni)[a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]*")


@functools.lru_cache(maxsize=1)
def _naming_chapters() -> frozenset[str]:
    """Adhyāyas that announce a list of names or their reasons (5.68 'nāmanirvacanaṃ', 4.39 'nāmahetavaḥ',
    'nāmāni', 'nāmadheyāni'): there a name beside ablatives of reason is a derivation."""
    M = _mbh()
    return frozenset(M["verses"][k][0].rsplit(".", 1)[0] for w, ks in M["index"].items()
                     if NAMES_CHAPTER.fullmatch(w) for k in ks)


def name_passages(name: str, context: int = 1, merge_gap: int = 8, limit: int | None = None) -> dict:
    """The Mahābhārata's own derivations of a name (its nirvacana), found by code in the BORI constituted
    text (the Gītā excluded).

    Input: a stem in IAST ("arjuna", "dhanaṃjaya", "pāṇḍu", "savyasācin"). A stem under four letters is not
    searched.
    Output: {"name", "source", "method", "passages": [{"ref": "MBh 4.39.17–19", "locus": "path:line-line",
    "score", "hits", "verses": [{"ref": "MBh 4.39.18", "text", "locus": "path:line-line", "hit": bool,
    "why"}]}]}, best first. A verse is a hit when it
    names the stem in the nominative, accusative or vocative (or as '…nāma…', or its abstract -tva) and
    _naming_score gives it 2 or 3 (scored with the first line of the next verse, where a sentence may end:
    1.100.17–18): a naming word (nāma, viduḥ, āhuḥ, ucyate, smṛtaḥ, iti śrutaḥ …) near
    the name with a cause (tena, tasmāt, yasmāt, ataḥ, hetu, an ablative of reason) or iti, or the name
    beside an ablative of reason (5.68: 'dasyutrāsāj janārdanaḥ'). Hits of one adhyāya within `merge_gap`
    verses of each other form one passage, with `context` verses around it. Passages are ranked by their
    best score, then by their number of hits.
    Failure: ValueError for an empty or non-IAST name; FileNotFoundError when the BORI text is absent."""
    name = _validate_lemma(name)
    rx = _name_rx(name)
    out = {"name": name, "source": rel(P_MBH), "passages": [],
           "method": "name (nom/acc/voc, iti-fused, -nāma-, -tva) + naming word + cause or iti in one verse; "
                     "or the name beside an ablative of reason"}
    if rx is None:
        out["empty_reason"] = "a stem under four letters is not searched (too many unrelated words)"
        return out
    M = _mbh()
    pat, voc = rx
    chapters = _naming_chapters()
    f = _fold(name)
    prefixes = {f[:4]} | ({"d" + f[:4]} if f.startswith("h") else set()) | ({"ch" + f[1:4]} if f.startswith("ś") else set())
    vocab = M["vocab"]
    words = set()
    for pre in prefixes:
        i = bisect.bisect_left(vocab, pre)
        while i < len(vocab) and vocab[i].startswith(pre):
            words.add(vocab[i])
            i += 1
    cand = sorted({k for w in words if any(pat.fullmatch(x) for x in _initial_variants(w)) or w in voc
                   for k in M["index"][w]})
    hits = {}
    for k in cand:
        win = M["tokens"][k]
        nxt = k + 1 < len(M["verses"]) and M["verses"][k + 1][0].rsplit(".", 1)[0] == M["verses"][k][0].rsplit(".", 1)[0]
        if nxt:                      # a naming sentence may run into the next verse (1.100.17–18)
            win = win + _ftokens(M["verses"][k + 1][1][0][2])
        sc, why = _naming_score(win, name)
        if why == "ablatives":
            if M["verses"][k][0].rsplit(".", 1)[0] not in chapters:
                continue
            why = "the name with ablatives of reason, in a chapter of names"
        if sc >= 2:
            hits[k] = (sc, why)
    groups = []
    for k in sorted(hits):
        sec = M["verses"][k][0].rsplit(".", 1)[0]
        if groups and groups[-1]["sec"] == sec and k - groups[-1]["last"] <= merge_gap:
            groups[-1]["last"] = k
            groups[-1]["hits"].append(k)
        else:
            groups.append({"sec": sec, "first": k, "last": k, "hits": [k]})
    for g in groups:
        sec = g["sec"]
        lo, hi = g["first"], g["last"]
        while lo > 0 and g["first"] - lo < context and M["verses"][lo - 1][0].rsplit(".", 1)[0] == sec:
            lo -= 1
        while hi + 1 < len(M["verses"]) and hi - g["last"] < context and M["verses"][hi + 1][0].rsplit(".", 1)[0] == sec:
            hi += 1
        vs = []
        for k in range(lo, hi + 1):
            loc, lines = M["verses"][k]
            v = {"ref": f"MBh {loc}", "text": " / ".join(x[2] for x in lines),
                 "locus": f"{rel(P_MBH)}:{lines[0][0]}" + (f"-{lines[-1][0]}" if len(lines) > 1 else ""),
                 "hit": k in hits}
            if k in hits:
                v["why"] = hits[k][1]
            vs.append(v)
        a, b = M["verses"][lo][0], M["verses"][hi][0]
        first, last = M["verses"][lo][1][0][0], M["verses"][hi][1][-1][0]
        out["passages"].append({"ref": f"MBh {a}" + (f"–{b.rsplit('.', 1)[1]}" if b != a else ""),
                                "locus": f"{rel(P_MBH)}:{first}-{last}",
                                "score": max(hits[k][0] for k in g["hits"]), "hits": len(g["hits"]), "verses": vs})
    out["passages"].sort(key=lambda p: (-p["score"], -p["hits"]))
    if limit is not None:
        out["passages_found"] = len(out["passages"])
        out["passages"] = out["passages"][:limit]
    if not out["passages"]:
        out["empty_reason"] = "no verse of the epic names this stem with a naming word and a cause"
    return out


# ------------------------------------------------------------------ what never enters a record before the witnesses
# The session's order (rulebook W1; DESIGN §1) keeps the Gītā's commentaries out of everything before M4, and the
# Gītā's own verses out of the evidence about its words. The dictionaries quote both (the SKD under prakṛti quotes
# Gītā 7.4-5 and Śrīdhara's ṭīkā on them). These detectors find them; the records drop what they find.
COMMENTARY_RX = re.compile(
    r"ṭīk[āa](?!sarvasv)|(?<!mahā)bhāṣy|śrīdharasvām|śrīdharī|madhusūdanasarasvat|ānandagir|rāmānujācāry|śaṅkarācāry|"
    r"śāṅkarabhāṣ|abhinavagupt|vallabhācāry|madhvācāry|ānandatīrth|veṅkaṭanāth|vedāntadeśik|jayatīrth|"
    r"keśavakāśmīr|dhanapatisūr|"
    r"\bity?\s*(?:śrīdhar|madhusūdan|nīlakaṇṭh|śaṅkar|rāmānuj|ānandagir|abhinav|vallabh|madhv)",
    re.I)
GITA_SHINGLE = 20


@functools.lru_cache(maxsize=1)
def _gita_shingles() -> frozenset[str]:
    """Every run of GITA_SHINGLE letters of a Gītā half-verse (BORI MBh 6.23-6.40), folded."""
    out = set()
    for line in _lines(P_MBH):
        m = _MBH_LINE.match(line)
        if not m or not m.group(4) or not (m.group(1) == "6" and 23 <= int(m.group(2)) <= 40):
            continue
        L = _letters_iast(m.group(5))
        out |= {L[i:i + GITA_SHINGLE] for i in range(len(L) - GITA_SHINGLE + 1)}
    return frozenset(out)


def _letters_iast(t: str) -> str:
    return re.sub(r"[^a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]", "", _fold(t).replace("ḥ", "").replace("ṃ", "m"))


def has_gita_text(text: str) -> bool:
    """The text holds a run of GITA_SHINGLE letters of some Gītā half-verse (a quotation of the Gītā)."""
    L = _letters_iast(text)
    sh = _gita_shingles()
    return any(L[i:i + GITA_SHINGLE] in sh for i in range(len(L) - GITA_SHINGLE + 1))


def is_withheld(text: str) -> str | None:
    """Why a passage may not enter a record before the witnesses: 'commentary' (a Gītā commentary or a
    commentator named: Śrīdhara, a ṭīkā, a bhāṣya ...), 'gita' (Gītā text or a citation of the Gītā), or None."""
    if COMMENTARY_RX.search(text):
        return "commentary"
    if _gita_ref(text) or has_gita_text(text):
        return "gita"
    return None


SENSE_CHARS = 400
NAMING_CHARS = 900


def clean_dict_text(t: str) -> tuple[str, collections.Counter]:
    """The defining words of an SKD/VCP passage (IAST): quotations “…” removed (an unclosed one to the end),
    parentheses removed unless they hold an etymology ('pra + kṛ + ktin'), 'yathā' introducers and bare
    number references ('| 2 | 8 | 18') removed; then every '|'-sentence that names a commentary or cites or
    quotes the Gītā is dropped. Returns (text, counts of what was removed)."""
    c = collections.Counter()
    n0 = len(t)
    t = re.sub(r"“[^”]*(?:”|$)", " ", t)
    t = re.sub(r"\(([^()]*)\)", lambda m: m.group(0) if "+" in m.group(1) else " ", t)
    t = re.sub(r"\((?:[^()]*)$", " ", t)
    t = re.sub(r"\b(?:tad)?yathā\s*,?\s*-*\s*", " ", t)
    t = re.sub(r"(?:[|।]\s*[0-9०-९]+\s*)+(?=[|।]|$)", " ", t)
    t = re.sub(r"(?<=[|।])\s*[0-9०-९]+\s*$", "", t)
    c["quotation_chars_removed"] += max(0, n0 - len(t))
    kept = []
    for sent in re.split(r"\s*[|।]+\s*", t):
        sent = re.sub(r"\s+", " ", sent).strip(" ,;-–")
        if not sent or re.fullmatch(r"[0-9०-९ .,]+", sent):
            continue
        why = is_withheld(sent)
        if why:
            c[f"sentences_dropped_{why}"] += 1
            continue
        kept.append(sent)
    return " | ".join(kept), c


def _norm_stem(d: str) -> str:
    return _NASAL_BEFORE_CONS.sub("ं", _degeminate(nfc(d)))


_SKD_HEAD = re.compile(r"^([^,]+),\s*(?:\[([^\]]*)\]\s*)?")


def _entry_stem(name: str, t: str) -> str:
    """The stem an SKD or VCP entry is about, in Devanāgarī (normalised): VCP heads are stems as written
    (मनस्, अप्, नृ); SKD heads are nominatives, with the stem's final in brackets for a consonant or ṛ stem
    ('मनः, [स्]' = मनस्, 'आत्मा, [न्]' = आत्मन्, 'शशी, [न्]' = शशिन्, 'ना, [ऋ]' = नृ, 'भगवान्, [त्]' =
    भगवत्); an SKD head without a bracket is a vowel stem ('योगः' = योग; 'मनः, पुं' is mana, not manas;
    'ना, व्य' is the particle nā, not nṛ)."""
    if name == "vcp":
        return _norm_stem(_head_key(re.split(r"\s", t, maxsplit=1)[0]))
    m = _SKD_HEAD.match(t)
    head = re.sub(r"\([^)]*\)", "", m.group(1) if m else t.split()[0]).replace(" ", "")
    b = (m.group(2) or "").strip() if m else ""
    if not b:
        return _norm_stem(head.rstrip("ःं"))
    if b == "स्" and head.endswith("ः"):
        st = head[:-1] + "स्"
    elif b == "न्" and head.endswith("ा"):
        st = head[:-1] + "न्"
    elif b == "न्" and head.endswith("ी"):
        st = head[:-1] + "िन्"
    elif b == "न्":
        st = head.rstrip("ःं") + "न्"
    elif b in ("ऋ", "ॠ") and head.endswith("ा"):
        st = head[:-1] + ("ृ" if b == "ऋ" else "ॄ")
    elif b in ("त्", "द्") and head.endswith("ान्"):
        st = head[:-3] + b
    elif b in ("त्", "द्") and head.endswith("न्"):
        st = head[:-2] + b
    elif b.endswith("्") and head.endswith("्"):
        st = head[:-2] + b
    else:
        st = head.rstrip("ःं")
    return _norm_stem(st)


def dictionary_senses(lemma: str) -> tuple[list[dict], list[dict], collections.Counter]:
    """SKD and VCP records whose own head is the lemma, cleaned to what defines the word: each sense's
    defining clause (clean_dict_text, at most SENSE_CHARS characters, the cut recorded) in source order;
    the etymology and preamble cleaned the same way; SKD's encyclopedic notes (after '॥ * ॥') left out;
    the naming passages that name no commentary and quote no Gītā. Returns (records, etymologies,
    excluded); every removal is counted in excluded."""
    keys = _lemma_keys(lemma)
    d0 = deva(lemma)
    stemset = {_norm_stem(x) for x in (d0, _anusvara_to_nasal(d0), _NASAL_BEFORE_CONS.sub("ं", d0))}
    recs, etyms, excl = [], [], collections.Counter()
    for name in ("skd", "vcp"):
        d = _dict(name)
        ids = []
        for k in sorted(keys):
            for i in (d["words"].get(k) or "").split(","):
                if i and i not in ids:
                    ids.append(i)
        for i in ids:
            t, where = d["text"][i][0], d["text"][i][1]
            if name == "vcp" and _VCP_ROOT.match(t):
                excl["vcp_root_entries_left_to_root_record"] += 1
                continue
            if name == "skd" and "कविकल्पद्रुमः" in t[:250]:
                excl["skd_root_entries_left_to_root_record"] += 1
                continue
            if _entry_stem(name, t) not in stemset:
                excl[f"{name}_head_is_another_stem"] += 1
                continue
            locus = f"{rel(P_SKD if name == 'skd' else P_VCP)}#{i} ({where})"
            p = _skd_parse(t, locus) if name == "skd" else _vcp_parse(t, locus)
            rec = {"work": "Śabdakalpadruma" if name == "skd" else "Vācaspatya", "head": iast(_head_key(p["head"])),
                   "gender": iast(p["gender"]), "locus": locus}
            etym_clean = ""
            if p["etym"]:
                etym_clean, c = clean_dict_text(iast(p["etym"]))
                excl.update({f"{name}_etymology_{k}": v for k, v in c.items()})
                if etym_clean:
                    rec["etymology"] = etym_clean
            if p.get("preamble"):
                pre, c = clean_dict_text(iast(p["preamble"]))
                excl.update({f"{name}_preamble_{k}": v for k, v in c.items()})
                if pre and pre != etym_clean:
                    rec["preamble"] = pre[:SENSE_CHARS]
            senses = []
            for x in p["senses"]:
                if x.get("kind") == "note":
                    excl[f"{name}_encyclopedic_notes_left_out"] += 1
                    continue
                txt, c = clean_dict_text(x["text"])
                excl.update({f"{name}_sense_{k}": v for k, v in c.items()})
                if not txt:
                    excl[f"{name}_senses_with_no_defining_words_left"] += 1
                    continue
                sv = {"n": x["n"], "text": txt[:SENSE_CHARS]}
                if len(txt) > SENSE_CHARS:
                    sv["cut_chars"] = len(txt) - SENSE_CHARS
                if x.get("kind"):
                    sv["kind"] = x["kind"]
                senses.append(sv)
            rec["senses"] = senses
            if name == "vcp" and not p["numbered"]:
                rec["unnumbered"] = True
            naming = []
            for nm in _naming_in_entry(iast(t), lemma):
                why = is_withheld(nm["text"])
                if why:
                    excl[f"{name}_naming_passages_dropped_{why}"] += 1
                else:
                    if len(nm["text"]) > NAMING_CHARS:
                        nm = {**nm, "text": nm["text"][:NAMING_CHARS] + " …", "cut_chars": len(nm["text"]) - NAMING_CHARS}
                    naming.append(nm)
            rec["naming"] = naming
            rec["full_chars"] = len(t)
            recs.append(rec)
            if etym_clean and (name == "skd" or len(p["etym"]) < 200):
                etyms.append({"source": "Śabdakalpadruma" if name == "skd" else "Vācaspatya",
                              "text": etym_clean[:SENSE_CHARS], "locus": locus, "_deva": p["etym"]})
    return recs, etyms, excl


# ------------------------------------------------------------------ gender from the Sanskrit lexicons
_GENDER_WORDS = {"puṃ": {"puṃ"}, "pu": {"puṃ"}, "pum": {"puṃ"}, "strī": {"strī"}, "stri": {"strī"}, "strī0": {"strī"},
                 "napuṃ": {"napuṃ"}, "klī": {"napuṃ"}, "na": {"napuṃ"}, "klīṃ": {"napuṃ"},
                 "tri": {"puṃ", "strī", "napuṃ"}, "triṣu": {"puṃ", "strī", "napuṃ"}}


def _genders_of_label(label: str) -> tuple[set[str], bool]:
    """(genders, avyaya) of a lexicon's gender label: a kośa liṅga ('puṃ', 'puṃ/napuṃ', 'triṣu (vācyaliṅga)',
    'strī bahuvacana', 'avyaya'), an SKD label ('puṃ', 'klī', 'tri', 'puṃ klī', 'vya') or a VCP one
    ('pu0', 'strī0', 'na0', 'tri0', 'avya0'). triṣu/tri (an adjective: the gender of what it qualifies)
    gives all three."""
    out, avy = set(), False
    for w in re.split(r"[\s/,()-]+", label.replace("0", " ").replace("°", " ")):
        w = w.strip().lower()
        if not w:
            continue
        if w in ("avyaya", "avya", "vya", "vyaya"):
            avy = True
        out |= _GENDER_WORDS.get(w, set())
    return out, avy


def lexicon_gender_evidence(stem: str) -> dict:
    """The gender the Sanskrit lexicons give a stem, with every source: {"stem", "status": "ok" | "empty",
    "genders": sorted subset of ['napuṃ', 'puṃ', 'strī'], "avyaya": bool, "sources": [{"work", "ref",
    "label"}]}. Sources: the headword entries of the Amarakośa, Halāyudha and Vaijayantī (their liṅga
    labels, headword-exact as in kosha_senses) and the Śabdakalpadruma and Vācaspatya entries whose own head
    is the stem (their head gender). No Sanskrit–English dictionary is read."""
    stem = _validate_lemma(stem)
    srcs = []
    k, _, _ = kosha_senses(stem)
    for x in k:
        for g in x.get("gender") or []:
            srcs.append({"work": x["work"], "ref": x["ref"], "label": g})
    recs, _, _ = dictionary_senses(stem)
    for r in recs:
        if r.get("gender"):
            srcs.append({"work": r["work"], "ref": r["locus"].split("#")[-1], "label": r["gender"]})
    gs, avy = set(), False
    for s_ in srcs:
        g, a = _genders_of_label(s_["label"])
        gs |= g
        avy |= a
    return {"stem": stem, "status": "ok" if (gs or avy) else "empty", "genders": sorted(gs), "avyaya": avy,
            "sources": srcs, **({} if (gs or avy) else
                               {"empty_reason": "no kośa headword entry and no SKD/VCP head entry gives a gender"})}


def lexicon_gender(stem: str) -> frozenset[str]:
    """The genders ('puṃ', 'strī', 'napuṃ') the Sanskrit lexicons give `stem` (lexicon_gender_evidence);
    an adjective (triṣu, tri0) has all three; empty when no lexicon gives one (then the caller must not
    assume any gender)."""
    return frozenset(lexicon_gender_evidence(stem)["genders"])


# ------------------------------------------------------------------ Nirukta, Nighaṇṭu
DOCTRINE_ZONES = [(2, 196, "Nirukta 1: word classes, bhāvavikāras, upasargas, nipātas"),
                  (198, 215, "Nirukta 2.1: rules of nirvacana"),
                  (1423, 1480, "Nirukta 7.1-4: what a devatā is"),
                  (2837, 3052, "Nirukta 13 (pariśiṣṭa): atistuti, the ātman")]
DEFINITIONAL = ("इति", "आहुः", "आचष्टे", "उच्यते", "भवति", "नाम", "इत्यर्थः", "लक्षणः", "कस्मात्")


@functools.lru_cache(maxsize=None)
def nirukta_lines() -> list[tuple[str, str | None]]:
    """[(line text, 'adhyāya.khaṇḍa' or None)]: a khaṇḍa marker closes the lines before it."""
    lines = _lines(P_NIRUKTA)
    marks = [None] * len(lines)
    chapter = 1
    last_b = 0
    for i, l in enumerate(lines):
        s = l.strip()
        m = re.search(r"([०-९0-9]+)\s*[\.।]\s*([०-९0-9]+)\s*$", s)
        b = re.search(r"\s([०-९0-9]+)\s*$", s)
        if m:
            a, k = int(m.group(1).translate(DEVA_DIGITS)), int(m.group(2).translate(DEVA_DIGITS))
            if a <= 13:
                chapter, last_b = a, k
                marks[i] = f"{a}.{k}"
        elif b and 192 < i < 602:
            k = int(b.group(1).translate(DEVA_DIGITS))
            if k < last_b and chapter == 2:
                chapter = 3
            elif chapter == 1:
                chapter = 2
            last_b = k
            marks[i] = f"{chapter}.{k}"
    out, cur = [None] * len(lines), None
    for i in range(len(lines) - 1, -1, -1):
        if marks[i]:
            cur = marks[i]
        out[i] = cur
    return [(lines[i], out[i]) for i in range(len(lines))]


@functools.lru_cache(maxsize=None)
def nirukta_tokens() -> dict[str, list[int]]:
    idx = collections.defaultdict(set)
    for i, (l, _) in enumerate(nirukta_lines()):
        for t in tokens(l):
            idx[t].add(i)
    return {k: sorted(v) for k, v in idx.items()}


def _segments(line: str) -> list[str]:
    return [s.strip() for s in re.split(r"[।॥]", line) if s.strip()]


def nirukta_senses(lemma: str) -> tuple[list[dict], list[dict], collections.Counter]:
    """(sense items, nirvacana derivations, excluded). Kinds: nirvacana head ('X कस्मात्', 'X …-तेः'),
    gloss sentence (≤ 6 words ending in भवति/उच्यते/नाम), doctrinal sentence in Nirukta 1, 2.1, 7.1-4, 13."""
    forms = deva_forms(lemma)
    nl = nirukta_lines()
    idx = nirukta_tokens()
    lines = sorted({i for f in forms for i in idx.get(f, [])})
    senses, ders, excl = [], [], collections.Counter()
    for i in lines:
        line, kh = nl[i]
        segs = _segments(line)
        kinds = []
        for j, seg in enumerate(segs):
            st = tokens(seg)
            if not any(t in forms for t in st):
                continue
            nxt = [t for s2 in segs[j:j + 4] for t in tokens(s2)]
            if st and st[0] in forms and (any(t == "कस्मात्" for t in st[:3])
                                           or any(re.search(r"तेः$|तेर्वा$|तेर्$", t) for t in nxt[1:12])):
                kinds.append(("nirvacana", j))
            elif len(st) <= 6 and st[-1] in ("भवति", "उच्यते", "इत्यर्थः") or (len(st) <= 6 and st[-1].endswith("नाम")):
                kinds.append(("gloss", j))
            elif len(st) >= 3 and any(a <= i + 1 <= b for a, b, _ in DOCTRINE_ZONES) and (
                    st[0] in forms or any(t in forms and any(u in DEFINITIONAL for u in st[k + 1:k + 3])
                                          for k, t in enumerate(st))):
                kinds.append(("doctrine", j))
        if not kinds:
            excl["nirukta_mentions"] += 1
            continue
        kind, j = kinds[0]
        a = max(0, j - 1) if kind != "nirvacana" else j
        excerpt = " । ".join(segs[a: j + 4 if kind == "nirvacana" else j + 2])
        item = {"work": "Nirukta", "source": "Nirukta", "kind": kind, "khanda": kh, **_quote(excerpt, 700),
                "locus": f"{rel(P_NIRUKTA)}:{i + 1}"}
        if kind == "doctrine":
            item["zone"] = next(z for a2, b2, z in DOCTRINE_ZONES if a2 <= i + 1 <= b2)
        (ders if kind == "nirvacana" else senses).append(item)
    return senses, ders, excl


@functools.lru_cache(maxsize=None)
def nighantu_groups() -> list[dict]:
    lines = _lines(P_NIGHANTU)
    groups, cur, adh, n_in_adh = [], [], 0, 0
    ORD = {"प्रथमः": 1, "द्वितीयः": 2, "तृतीयः": 3, "चतुर्थः": 4, "पञ्चमः": 5}
    for ln, l in enumerate(lines, 1):
        s = l.strip()
        if not s:
            continue
        m = re.match(r"अथ (\S+) अध्यायः", s)
        if m:
            adh, n_in_adh, cur = ORD.get(m.group(1), adh + 1), 0, []
            continue
        if " इति " in s and ("[" in s or re.search(r"।\s*[०-९]+\s*।", s)):
            first = s.split(" इति ")[0].strip()
            name = s.split(" इति ")[1].split()[0].strip("[]।")
            cnt = re.search(r"\[[^\]]*?([^\s\]]+)\s+[^\]]*\]", s)
            n_in_adh += 1
            num = re.search(r"।\s*([०-९]+)\s*।", s)
            members = cur + [(first, ln)]
            groups.append({"khanda": f"{adh}.{num.group(1).translate(DEVA_DIGITS) if num else n_in_adh}",
                           "name": name, "closer": s, "closer_line": ln, "members": members,
                           "first_line": members[0][1]})
            cur = []
            continue
        if len(s.split()) <= 3:
            cur.append((s.strip(",। "), ln))
    return groups


def nighantu_senses(lemma: str) -> list[dict]:
    forms = deva_forms(lemma)
    out = []
    for g in nighantu_groups():
        for w, ln in g["members"]:
            ws = set(tokens(w))
            if ws & forms:
                members = ", ".join(m for m, _ in g["members"][:-1])
                out.append({"work": "Nighaṇṭu", "khanda": g["khanda"], "group": iast(g["name"]),
                            "member": iast(w), **_quote(f"{members}, {g['closer']}" if members else g["closer"], 1500),
                            "locus": f"{rel(P_NIGHANTU)}:{ln}",
                            "group_locus": f"{rel(P_NIGHANTU)}:{g['first_line']}-{g['closer_line']}"})
                break
    return out


# ------------------------------------------------------------------ Uṇādi, Kāśikā, Dhātuvṛtti derivative lists
@functools.lru_cache(maxsize=None)
def unadi_index() -> dict:
    lines = _lines(P_UNADI)
    idx, modern = collections.defaultdict(list), collections.defaultdict(int)
    for ln, l in enumerate(lines, 1):
        if ln >= UNADI_CUT:
            for t in set(tokens(l)):
                modern[t] += 1
            continue
        m = re.match(r"^([०-९]+-[०-९]+)\s+(.*?)॥(.*)$", l.strip())
        if not m:
            continue
        for t in set(tokens(m.group(3))):
            idx[t].append(ln)
    return {"idx": dict(idx), "modern": dict(modern), "lines": lines}


@functools.lru_cache(maxsize=None)
def kashika_index() -> dict:
    """token -> [(line, segment)] for udāharaṇa segments (the token is the last word of a short sentence),
    plus line -> sūtra numbers from the structured projection."""
    lines = _lines(P_KASHIKA)
    up_lines = _lines(P_KASHIKA_UP)
    idx = collections.defaultdict(list)
    for ln, l in enumerate(lines, 1):
        for seg in re.split(r"[।॥]", l):
            st = tokens(seg)
            if not 1 <= len(st) <= 6:
                continue
            last = st[-1]
            sk = _skeleton(last)
            if (len(st) == 1 or st[-2] == "इति"
                    or (len(sk) >= 2 and any(_skeleton(t)[:3] == sk[:3] or sk.startswith(_skeleton(t)[:3])
                                             for t in st[:-1] if len(_skeleton(t)) >= 2))):
                idx[last].append((ln, seg.strip()))
    sutra_at = collections.defaultdict(list)
    if P_KASHIKA_PROJ.exists() and len(lines) == len(up_lines):
        up = P_KASHIKA_UP.read_text(encoding="utf-8")
        nls = [i for i, ch in enumerate(up) if ch == "\n"]
        p = json.loads(gzip.open(P_KASHIKA_PROJ, "rt", encoding="utf-8").read())
        for u in p["native_units"]:
            if u["character_end"] <= u["character_start"]:
                continue
            s = bisect.bisect_left(nls, u["character_start"]) + 1
            e = bisect.bisect_left(nls, u["character_end"] - 1) + 1
            i = str(u["native_record_id"])
            ref = f"{i[0]}.{i[1]}.{int(i[2:])}" if i.isdigit() and len(i) >= 3 else i
            for ln in range(s, e + 1):
                sutra_at[ln].append(ref)
    return {"idx": dict(idx), "sutra_at": dict(sutra_at)}


def _skeleton(deva_word: str) -> str:
    """Consonant skeleton of a Devanāgarī word (vowel signs, virāma, anusvāra, visarga removed)."""
    return re.sub(r"[\u093E-\u094D\u0900-\u0903\u0904-\u0914]", "", deva_word)


def _root_core_variants(dp: str) -> set[str]:
    r = iast(dhatupatha()[dp]["dhatu"]).rstrip("्")
    vow = {"i": ("i", "ī", "e", "ay", "ai", "āy"), "ī": ("i", "ī", "e", "ay", "ai", "āy"),
           "u": ("u", "ū", "o", "av", "au", "āv"), "ū": ("u", "ū", "o", "av", "au", "āv"),
           "ṛ": ("ṛ", "ar", "ār", "ir", "ur", "īr", "ūr"), "ṝ": ("ṝ", "ar", "ār", "īr", "ūr"),
           "a": ("a", "ā"), "ā": ("ā", "a", "i", "ī", "")}
    out = {r}
    for i, ch in enumerate(r):
        if ch in vow:
            for alt in vow[ch]:
                out.add(r[:i] + alt + r[i + 1:])
    return {x for x in out if len(x) >= 2}


def _shape_compatible(lemma: str, dp: str) -> bool:
    return any(v in lemma for v in _root_core_variants(dp))


def traditional_derivations(lemma: str) -> tuple[list[dict], collections.Counter]:
    forms = deva_forms(lemma)
    out, excl = [], collections.Counter()
    ui = unadi_index()
    for ln in sorted({ln for f in forms for ln in ui["idx"].get(f, [])}):
        l = ui["lines"][ln - 1].strip()
        vr = l.split("॥", 1)[1] if "॥" in l else l
        if not any(tokens(seg)[:1] and tokens(seg)[0] in forms for seg in re.split(r"[।॥]", vr)):
            excl["unadi_vrtti_mentions_not_the_derived_word"] += 1
            continue
        m = re.match(r"^([०-९]+)-([०-९]+)\s+(.*?)॥", l)
        out.append({"source": "Uṇādisūtra with vṛtti", "sutra": f"Uṇ {m.group(1).translate(DEVA_DIGITS)}."
                    f"{m.group(2).translate(DEVA_DIGITS)}" if m else None, **_quote(l),
                    "locus": f"{rel(P_UNADI)}:{ln}"})
    nm = sum(ui["modern"].get(f, 0) for f in forms)
    if nm:
        excl["unadikosa_modern_hits (Dayānanda, lines ≥ 770)"] += nm
    ki = kashika_index()
    kforms = forms - {deva(lemma)} if lemma[-1] not in "āīū" else forms
    kh = [(ln, seg) for f in kforms for ln, seg in ki["idx"].get(f, [])]
    excl["kashika_bare_stem_list_entries"] += sum(len(ki["idx"].get(f, [])) for f in forms - kforms)
    seen = set()
    for ln, seg in sorted(kh)[:6]:
        if (ln, seg) in seen:
            continue
        seen.add((ln, seg))
        out.append({"source": "Kāśikā (udāharaṇa)", "sutra": ", ".join(sorted(set(ki["sutra_at"].get(ln, [])))) or None,
                    **_quote(seg), "locus": f"{rel(P_KASHIKA)}:{ln}"})
    if len(kh) > 6:
        excl["kashika_udaharana_beyond_6"] += len(kh) - 6
    # Dhātuvṛtti entries that list the word among a root's derivatives
    dv = dhatuvrtti_index()
    dtok = dhatuvrtti_tokens()
    seen = set()
    for f in forms:
        for work, k in dtok.get(f, []):
            e = dv["entries"][work][k]
            for dp in sorted(set(x for x in e["dps"] if x)):
                if (work, k, dp) in seen:
                    continue
                if not _shape_compatible(lemma, dp):
                    excl["dhatuvrtti_mentions_of_incompatible_root_shape"] += 1
                    continue
                seen.add((work, k, dp))
                t = e["deva"]
                pos = [t.find(x) for x in forms if x in t] + [t.find("ऽ" + x[1:]) for x in forms
                                                              if x.startswith("अ") and "ऽ" + x[1:] in t]
                p = min(pos) if pos else 0
                out.append({"source": f"{DV_TITLE[work]} (derivative list)", "root": _dp_brief(dp),
                            "text": iast(_excerpt(t, p, 60, 80)),
                            "locus": f"{rel(P_DV_CLEAN[work])}:{e['line']}" if e["line"] else
                            f"{rel(P_DV_XML / (work + '.xml'))}#entry{e['id']}"})
    return out, excl


TADDHITA = {"इनि", "इनिः", "अण्", "अञ्", "ठक्", "ठञ्", "ढक्", "ढञ्", "मतुप्", "वतुप्", "छ", "छः", "ख", "खः", "घ",
            "घः", "ष्यञ्", "त्व", "त्वम्", "तल्", "इमनिच्", "कन्", "यञ्", "फक्", "इञ्", "ण्य", "ण्यः", "ड्मतुप्",
            "विनि", "विनिः", "इतच्", "टाप्", "ङीप्", "ङीष्", "ङीन्", "डीप्", "ठन्", "ञ्य", "ञ्यः",
            "तसिल्", "तसि", "ततः", "द्वयसच्", "मात्रच्", "दघ्नच्", "अण्प्रत्ययः", "इनिप्रत्ययः"}


UPASARGAS_DEVA = {"प्र", "परा", "अप", "सम्", "अनु", "अव", "निस्", "निर्", "दुस्", "दुर्", "वि", "आ", "आङ्", "नि", "अधि",
                  "अपि", "अति", "सु", "उत्", "उद्", "अभि", "प्रति", "परि", "उप"}


def _affix_after(t: str, end: int) -> str:
    m = re.match(r"\s*[“‘\"]?([^\s।,“”‘’\"]+)", t[end:])
    return m.group(1).rstrip("ः") if m else ""


def _etym_roots(etym_deva: str) -> list[str]:
    """DP candidates named in an SKD/VCP etymology: the word before ' + ' or '--' (a taddhita affix after
    the '+' makes it a nominal base instead)."""
    t = etym_deva.replace("--", " + ")
    out = []
    for m in re.finditer(r"([^\s(+“”'‘’]+)\s*(?:[^\s+]+[ेौ]\s*)?\+", t):
        w = _degeminate(m.group(1).strip("।,"))
        aff = _affix_after(t, m.end())
        if aff in TADDHITA or aff + "ः" in TADDHITA:
            continue
        for key in (w, w.rstrip("्"), w + "्", re.sub(r"ि$", "", w)):
            if key in dp_by_shape():
                out += dp_by_shape()[key]
                break
    toks = [_degeminate(x.strip("।,")) for x in t.split()]
    for i in range(len(toks) - 2):  # 'pra nu ap': upasarga, root, affix
        if toks[i] in UPASARGAS_DEVA and toks[i + 1] in dp_by_shape():
            out += dp_by_shape()[toks[i + 1]]
    return sorted(set(out))


def _quoted_dp(deva_text: str) -> list[str]:
    """DP candidates cited as a quoted Dhātupāṭha entry: ‘अन च’, ‘पूञ् पवने’ (root shape, then artha or च)."""
    out = []
    for m in re.finditer(r"‘([^’]{2,40})’", deva_text):
        ws = m.group(1).split()
        if len(ws) < 2:
            continue
        for key in (ws[0], ws[0].rstrip("्"), ws[0] + "्", ws[0].replace("ँ", "")):
            c = dp_by_shape().get(key)
            if c:
                art = [b for b in c if any(w and w[:3] in dhatupatha()[b]["artha"] for w in ws[1:] if w != "च")]
                out += art or c
                break
    return sorted(set(out))


def _etym_bases(etym_deva: str) -> list[str]:
    """Nominal bases named before ' + ' in an etymology ('शश + इनिः' -> śaśa)."""
    t = etym_deva.replace("--", " + ")
    out = []
    ki = kosha_index()
    for m in re.finditer(r"([^\s(+“”'‘’।,]+)\s*\+", t):
        w = _degeminate(m.group(1))
        if w in UPASARGAS_DEVA:
            continue
        aff = _affix_after(t, m.end())
        if w in dp_by_shape() and not (aff in TADDHITA or aff + "ः" in TADDHITA):
            continue
        if any(w in ki["head"][k] for k in KOSHA) or (_dict("vcp")["words"].get(w)):
            out.append(iast(w))
    return sorted(set(out))


# ------------------------------------------------------------------ Kṣīrasvāmin and Sarvānanda
class _NgramFinder:
    """Best fuzzy match of a verse among many: candidates by shared letter trigrams, then difflib."""

    def __init__(self, keys: list[str]):
        self.keys = keys
        self.grams = collections.defaultdict(set)
        for i, k in enumerate(keys):
            for g in {k[j:j + 3] for j in range(len(k) - 2)}:
                self.grams[g].add(i)

    def best(self, q: str, top: int = 5) -> tuple[int | None, float]:
        votes = collections.Counter()
        for g in {q[j:j + 3] for j in range(len(q) - 2)}:
            ids = self.grams.get(g, ())
            if len(ids) < 400:
                votes.update(ids)
        best, bj = 0.0, None
        for i, _ in votes.most_common(top):
            k = self.keys[i]
            r = difflib.SequenceMatcher(None, q, k, autojunk=False).ratio()
            # a Kṣīrasvāmin verse block may hold one śloka of a longer amara.json entry or vice versa
            r = max(r, difflib.SequenceMatcher(None, q, k[:len(q) + 5], autojunk=False).ratio() if len(k) > len(q) else 0)
            if r > best:
                best, bj = r, i
        return bj, best


@functools.lru_cache(maxsize=None)
def kshira_units() -> dict:
    """Kṣīrasvāmin: amara.json index -> {'commentary': [(line, text)], 'mula_line'}."""
    lines = _lines(P_KSHIRA)
    blocks, cur, kind, start = [], [], None, 0
    for ln, l in enumerate(lines, 1):
        s = l
        while s:
            if kind is None:
                m = re.search(r"<(v|c)>", s)
                if not m:
                    break
                kind, start, s, cur = m.group(1), ln, s[m.end():], []
                continue
            m = re.search(rf"</{kind}>", s)
            if m:
                cur.append((ln, s[:m.start()]))
                blocks.append((kind, start, cur))
                kind, s = None, s[m.end():]
            else:
                cur.append((ln, s))
                s = ""
    pairs = []
    for j, (k, st, body) in enumerate(blocks):
        if k == "v":
            com = blocks[j + 1][2] if j + 1 < len(blocks) and blocks[j + 1][0] == "c" else []
            pairs.append((st, " ".join(t for _, t in body), com))
    data = json.loads(KOSHA["amara"][0].read_text(encoding="utf-8"))["data"]
    halves, owner = [], []
    for i, x in enumerate(data):
        for h in re.split(r"[।॥]", x["text"]):
            if len(letters(h)) > 6:
                halves.append(letters(h))
                owner.append(i)
    finder = _NgramFinder(halves)
    out = {}
    for b, (st, vtext, com) in enumerate(pairs):
        for h in re.split(r"[।॥]", re.sub(r"॥\s*[०-९]+\s*॥", "॥", vtext)):
            if len(letters(h)) <= 6:
                continue
            j, r = finder.best(letters(h))
            if j is not None and r >= 0.7:
                u = out.setdefault(owner[j], {"blocks": {}, "ratio": 1.0})
                u["blocks"][b] = {"mula_line": st, "commentary": com}
                u["ratio"] = min(u["ratio"], round(r, 2))
    return {i: {"ratio": u["ratio"], "units": list(u["blocks"].values())} for i, u in out.items()}


def _sentences_with(lines_text: list[tuple[int, str]], forms: frozenset[str], extend_short: bool,
                    stop_forms: frozenset[str] = frozenset()) -> list[dict]:
    """Sentences (split at daṇḍa) of a commentary unit that contain a form as a whole word."""
    sents = []
    for ln, t in lines_text:
        for part in re.split(r"(?<=[।॥])", t):
            if part.strip():
                sents.append((ln, part.strip()))
    joined = []  # merge sentences that run across lines
    for ln, s in sents:
        if joined and not re.search(r"[।॥]\s*$", joined[-1][1]):
            joined[-1] = (joined[-1][0], joined[-1][1] + " " + s)
        else:
            joined.append((ln, s))
    out = []
    used = set()
    for j, (ln, s) in enumerate(joined):
        if j in used or not (set(tokens(s)) & forms):
            continue
        text = s
        used.add(j)
        if extend_short and len(tokens(s)) <= 3:
            for k in range(j + 1, min(len(joined), j + 3)):
                if re.search(r"\S+ इति\s*[।॥]", joined[k][1]):
                    break
                text += " " + joined[k][1]
                used.add(k)
                if set(tokens(joined[k][1])) & stop_forms:
                    break
        if len(tokens(text)) <= 1:
            continue
        out.append({"text": text, "line": ln})
    return out[:3]


@functools.lru_cache(maxsize=None)
def sarvananda_groups() -> list[dict]:
    raw = _lines(P_SARVA)
    groups = []
    cur = None
    for ln, l in enumerate(raw, 1):
        m = re.search(r'<span id="(\d+)"></span><div class="syns">(.*?)</div>', l)
        if m:
            cur = {"span": m.group(1), "line": ln, "syns": [], "text": []}
            for x in m.group(2).split(","):
                if "-" in x:
                    w, g = x.rsplit("-", 1)
                    cur["syns"].append((nfc(w.strip()), g.strip()))
            groups.append(cur)
            continue
        if cur is None or 'class="data"' not in l:
            continue
        body = re.sub(r'^.*?<div class="data">', "", l)
        if not cur["text"] and not cur.get("in_mula") and body.startswith("<b>"):
            cur["in_mula"] = True
        if cur.get("in_mula"):
            if "</b>" in body:
                cur["in_mula"] = False
                cur["mula_end"] = ln
            continue
        t = re.sub(r"<f id=.*?</f>", "", l)
        t = re.sub(r"<[^>]+>", "", t)
        t = htmlmod.unescape(t)
        if re.match(r"\s*[*†‡+]", t):
            continue  # editorial footnote
        t = re.sub(r"\[\^\d+\]|[*†‡]", "", t).strip()
        if not t or t.startswith(";"):
            continue
        cur["text"].append((ln, t))
    for g in groups:  # join hyphenated line breaks
        out = []
        for ln, t in g["text"]:
            if out and out[-1][1].endswith("-"):
                out[-1] = (out[-1][0], out[-1][1][:-1] + t)
            else:
                out.append((ln, t))
        g["text"] = out
    return groups


@functools.lru_cache(maxsize=None)
def sarvananda_by_head() -> dict[str, list[int]]:
    m = collections.defaultdict(list)
    for i, g in enumerate(sarvananda_groups()):
        for w, _ in g["syns"]:
            m[w].append(i)
    return dict(m)


def amara_commentaries(lemma: str, amara_idx: list[int]) -> tuple[list[dict], collections.Counter]:
    forms = deva_forms(lemma)
    out, excl = [], collections.Counter()
    ku = kshira_units()
    for i in amara_idx:
        u = ku.get(i)
        num = kosha_index()["data"]["amara"][i]["num"]
        if not u:
            excl["kshirasvamin_unit_not_aligned"] += 1
            continue
        hits = [h for unit in u["units"] for h in _sentences_with(unit["commentary"], forms, extend_short=False)]
        if not hits:
            excl["kshirasvamin_unit_without_gloss_of_lemma"] += 1
        for h in hits:
            out.append({"work": "Kṣīrasvāmin, Amarakośodghāṭana", "amara": num, "_dp": _quoted_dp(h["text"]),
                        **_quote(h["text"], 900),
                        "locus": f"{rel(P_KSHIRA)}:{h['line']}"})
    keys = _lemma_keys(lemma)
    gi = sorted({g for k in keys for g in sarvananda_by_head().get(k, [])})
    for g in gi:
        grp = sarvananda_groups()[g]
        stop = frozenset(f for w, _ in grp["syns"] if w not in keys for f in deva_forms(iast(w)))
        hits = _sentences_with(grp["text"], forms, extend_short=True, stop_forms=stop)
        gender = [gg for w, gg in grp["syns"] if w in keys]
        if not hits:
            excl["sarvananda_group_without_gloss_of_lemma"] += 1
        for h in hits:
            h["dp"] = _quoted_dp(h["text"])
            out.append({"work": "Sarvānanda, Ṭīkāsarvasva", "group": grp["span"], "_dp": h["dp"],
                        "gender": [iast(x) for x in gender], **_quote(h["text"], 900),
                        "locus": f"{rel(P_SARVA)}:{h['line']}"})
    return out, excl


# ------------------------------------------------------------------ the lexical record
def _clean_internal(items: list[dict]) -> list[dict]:
    return [{k: v for k, v in x.items() if not k.startswith("_")} for x in items]


EPIC_NAMING_LIMIT = 6   # epic naming passages kept in a record (best first); name_passages() gives all


def _lexical_core(lemma: str) -> dict:
    lemma = _validate_lemma(lemma)
    excl = collections.Counter()
    k_senses, reverse, e1 = kosha_senses(lemma)
    d_recs, d_etyms, e2 = dictionary_senses(lemma)
    n_senses, n_ders, e3 = nirukta_senses(lemma)
    gh = nighantu_senses(lemma)
    ders, e4 = traditional_derivations(lemma)
    amara_idx = []
    ki = kosha_index()
    for k in _lemma_keys(lemma):
        amara_idx += [i for i, _ in ki["head"]["amara"].get(k, [])]
    comm, e5 = amara_commentaries(lemma, sorted(set(amara_idx)))
    for e in (e1, e2, e3, e4, e5):
        excl.update(e)
    root_cands = collections.defaultdict(list)
    bases = set()
    for et in d_etyms:
        for dp in _etym_roots(et["_deva"]):
            root_cands[dp].append(et["source"])
        bases |= set(_etym_bases(et["_deva"]))
    for d in ders:
        if "root" in d:
            root_cands[d["root"]["dp"]].append(d["source"])
    for c in comm:
        for dp in c.get("_dp", []):
            if _shape_compatible(lemma, dp):
                root_cands[dp].append(c["work"])
    comm = _clean_internal(comm)
    texts = " ".join(x.get("text", "") for x in derivations_pre(d_etyms, n_ders, ders) + comm)
    for dp in list(root_cands):
        for st in _artha_stems(dp):
            if st in texts:
                root_cands[dp].append(f"artha '{st}' named in the derivations or commentaries")
                break
    derivations = (_clean_internal([{**x, "kind": "etymology"} for x in d_etyms]) + n_ders + ders)
    naming = [{"source": r["work"], "locus": r["locus"], **x} for r in d_recs for x in r.get("naming", [])]
    epic = name_passages(lemma, limit=EPIC_NAMING_LIMIT)
    naming += [{"source": "Mahābhārata (BORI constituted text)", "ref": p["ref"], "locus": p["locus"], "score": p["score"],
                "why": "; ".join(sorted({v["why"] for v in p["verses"] if v["hit"]})), "verses": p["verses"]}
               for p in epic["passages"]]
    rec = {
        "schema": SCHEMA_LEMMA, "lemma": lemma, "devanagari": deva(lemma),
        "derivations": derivations,
        "root_candidates": [{**_dp_brief(dp), "supported_by": sorted(set(src))}
                            for dp, src in sorted(root_cands.items(), key=lambda kv: -len(set(kv[1])))],
        "base_candidates": sorted(b for b in bases if b != lemma),
        "senses": {"kosha": k_senses, "skd_vcp": d_recs, "nirukta": n_senses, "nighantu": gh,
                   "amara_commentaries": comm},
        "reverse_senses": reverse,
        "naming": naming,
        "excluded": {k: v for k, v in sorted(excl.items()) if v},
        "missing": dict(ALWAYS_MISSING),
    }
    if any(s["work"] == "Amarakośa" and s["num"][:3] in ("3.3", "3.4", "3.5") for s in k_senses):
        rec["missing"]["Sarvānanda on the nānārtha/avyaya verses"] = SARVANANDA_SCOPE
    if any(s["work"] == "Amarakośa" and s["num"].startswith("3.3.") and 34 <= int(s["num"].split(".")[2]) <= 44
           for s in k_senses):
        rec["missing"]["Kṣīrasvāmin on III.3.34-44"] = KSHIRA_LACUNA
    reasons = {
        "kosha": "not a headword in amara.json, halayudha.json or yaadavakosha.json",
        "skd_vcp": "no SKD or VCP record whose own head is this lemma",
        "nirukta": "no nirvacana, gloss or doctrinal sentence with this word (plain mentions are only counted)",
        "nighantu": "not a member of a Nighaṇṭu group",
        "amara_commentaries": ("not an Amara headword" if not amara_idx else
                               "the aligned commentary units do not gloss this word"),
    }
    rec["empty_reason"] = {k: v for k, v in reasons.items() if not rec["senses"][k]}
    if not derivations:
        rec["empty_reason"]["derivations"] = "no Uṇādi vṛtti, SKD/VCP etymology, Kāśikā udāharaṇa, nirvacana or Dhātuvṛtti derivative list names it"
    if not reverse:
        rec["empty_reason"]["reverse_senses"] = "no nānārtha entry gives this word as the sense of another"
    if not naming:
        rec["empty_reason"]["naming"] = ("no SKD/VCP passage labelled or quoted as the word's nirukti, and " +
                                         epic.get("empty_reason", "no epic naming verse"))
    if epic.get("passages_found", 0) > EPIC_NAMING_LIMIT:
        rec["excluded"]["epic_naming_passages_beyond_limit"] = epic["passages_found"] - EPIC_NAMING_LIMIT
    _withhold(rec)
    rec["status"] = "ok" if has_own_entries(rec) else "empty"
    return rec


def _withhold(rec: dict) -> None:
    """Drop from every field of a lexical record (derivations, every sense source, reverse senses, naming
    passages and their verses) each item whose text names a Gītā commentary or quotes or cites the Gītā
    (is_withheld); count each drop in rec['excluded'] by field and reason."""
    ex = rec["excluded"]

    def keep(items, field):
        out = []
        for x in items:
            texts = [x.get("text") or ""] + [v.get("text") or "" for v in x.get("verses") or [] if isinstance(v, dict)]
            why = next((w for w in map(is_withheld, texts) if w), None)
            if why:
                ex[f"withheld_{field}_{why}"] = ex.get(f"withheld_{field}_{why}", 0) + 1
            else:
                out.append(x)
        return out
    rec["derivations"] = keep(rec["derivations"], "derivations")
    rec["reverse_senses"] = keep(rec["reverse_senses"], "reverse_senses")
    rec["naming"] = keep(rec["naming"], "naming")
    for src in ("kosha", "nirukta", "nighantu", "amara_commentaries"):
        rec["senses"][src] = keep(rec["senses"][src], f"senses_{src}")


def derivations_pre(d_etyms, n_ders, ders) -> list[dict]:
    return list(d_etyms) + list(n_ders) + list(ders)


def _artha_stems(dp: str) -> list[str]:
    """IAST stems of a root's artha words without their locative ending (avabodhane -> avabodh)."""
    out = []
    for w in iast(dhatupatha()[dp]["artha"]).split():
        st = re.sub(r"(anāyām|ane|aṇe|āyām|eṣu|ayoḥ|yoḥ|au|e|ām|m|ṃ)$", "", w)
        if len(st) >= 4:
            out.append(st)
    return out


def has_own_entries(rec: dict) -> bool:
    return bool(rec["derivations"] or any(rec["senses"].values()) or rec["reverse_senses"])


def is_empty(rec: dict) -> bool:
    """No entry for the lemma itself, nor for its members or base."""
    return not (has_own_entries(rec) or any(has_own_entries(m) for m in rec.get("members", []))
                or (rec.get("base") and has_own_entries(rec["base"])))


def lexical_record(lemma: str, members=None, base=None, compact: bool = True) -> dict:
    """See the module docstring. compact=True (the default, what the session sends) gives compact_record;
    compact=False the full evidence record (studies, the evaluation, the store)."""
    rec = _lexical_core(lemma)
    if members:
        rec["members"] = [_lexical_core(m) for m in members]
    if base:
        rec["base"] = _lexical_core(base)
    return compact_record(rec) if compact else rec


# ------------------------------------------------------------------ the compact (scholar's) view
SCHEMA_COMPACT = "gita-lexical-compact-v1"
# names and epithets: their naming passages are sent (owner: names are never collapsed; the name says why)
NAMES = frozenset("""arjuna dhanaṃjaya pārtha kaunteya guḍākeśa savyasācin kirīṭin bhārata kṛṣṇa vāsudeva keśava mādhava
madhusūdana janārdana hṛṣīkeśa govinda acyuta pāṇḍu dhṛtarāṣṭra saṃjaya mahābāhu bharatarṣabha bharataṛṣabha paraṃtapa
kurunandana kurusattama kurupravīra kuruśreṣṭha pāṇḍava puruṣarṣabha puruṣavyāghra anagha bharatasattama dehabhṛtāṃvara
yādava keśiniṣūdana arisūdana jagannivāsa deveśa hari viṣṇu prajāpati bhīma bhīṣma droṇa duryodhana vibhāvasu""".split())
CK_SENSE_CHARS = 160
CK_NIRVACANA_CHARS = 900
CK_COMMENTS = 2
CK_SYNONYM_LINES = 2
CK_MAX_SENSES = 16
CK_MEMBER_SENSES = 8


def _sense_key(text: str) -> str:
    """The sense's head word folded and cut to its stem's first letters, so the same sense in several works
    meets: 'svabhāvaḥ' (SKD), 'sva-bhāve' (VCP) and 'svabhāva' (a kośa concept) share 'svabhā'."""
    w = re.split(r"[\s|,;]+", text.strip(" |"))[0] if text.strip(" |") else ""
    L = _letters_iast(w)
    for e in ("ini", "inī", "āyām", "eṣu", "ani", "āni", "in", "āḥ", "aḥ", "am", "au", "e", "ā", "ī", "i", "u", "ū", "a"):
        if L.endswith(e) and len(L) - len(e) >= 3:
            return L[:-len(e)]
    return L


def _short_ref(x: dict) -> str:
    w = x.get("work", "")
    if w.startswith("Śabdakalpadruma"):
        return "SKD"
    if w.startswith("Vācaspatya"):
        return "VCP"
    r = x.get("ref") or w
    return r.replace("Vaijayantī", "Vaij").replace("Halāyudha", "Halā")


_LAST_OMITTED: dict[str, dict] = {}


def compact_omitted(lemma: str) -> dict:
    """By kind, what the last compact record of `lemma` left out of the full record (counts)."""
    return dict(_LAST_OMITTED.get(lemma, {}))


def compact_record(rec: dict, with_members: bool = True, brief: bool = False) -> dict:
    """What a scholar reads in the lexicons for ONE lemma (DESIGN §2.3; lead 2026-11-11): each distinct sense
    once, with every work that gives it (the kośas' concepts and nānārtha senses, the SKD/VCP defining
    clauses, the Nighaṇṭu group, the Nirukta gloss); the gender the lexicons give; the kośa synonym line once
    per synonym group; the nirvacana whole (SKD/VCP etymology, Uṇādi vṛtti, Nirukta nirvacana, the passages the
    dictionaries label as the word's nirukti); at most CK_COMMENTS Amarakośa commentators' glosses; the
    naming passages only for names (NAMES); member records only when the compound has no sense of its own.
    Output: {"schema", "lemma", "status", "gender", "senses": [{"sense", "works"}], "synonym_lines":
    [{"text", "works"}], "nirvacana": [{"text", "source"}], "commentators"?, "naming"?, "members"?,
    "base"?, "base_candidates", "omitted": the number of items of the full record left out (by kind:
    compact_omitted(lemma))}. Empty fields are left out; `status` 'empty' says when there is nothing."""
    S = rec["senses"]
    out = {"schema": SCHEMA_COMPACT, "lemma": rec["lemma"], "status": rec.get("status", "ok")}
    omitted = collections.Counter()
    gs, avy = set(), False
    for x in S["kosha"]:
        for g in x.get("gender") or []:
            g2, a = _genders_of_label(g)
            gs |= g2
            avy |= a
    for r in S["skd_vcp"]:
        g2, a = _genders_of_label(r.get("gender") or "")
        gs |= g2
        avy |= a
    out["gender"] = sorted(gs) + (["avyaya"] if avy else [])
    senses = collections.OrderedDict()

    def add(text, ref):
        text = re.sub(r"\s+", " ", text).strip(" |,")
        if not text:
            return
        k = _sense_key(text) or text
        if k in senses:
            if ref not in senses[k]["works"]:
                senses[k]["works"].append(ref)
            omitted["sense_repeats_merged"] += 1
        else:
            senses[k] = {"sense": text[:CK_SENSE_CHARS], "works": [ref]}
            if len(text) > CK_SENSE_CHARS:
                omitted["sense_chars_cut"] += len(text) - CK_SENSE_CHARS
    lines = collections.OrderedDict()
    for x in S["kosha"]:
        ref = _short_ref(x)
        for c in x.get("concept") or ([x["headword"]] if "match" in x else []):
            if _letters_iast(c) != _letters_iast(rec["lemma"]):
                add(c, ref)
        if x["section"] == "nānārtha" or "match" in x:
            omitted["nanartha_verses_given_as_senses"] += 1
            continue
        key = tuple(sorted(_sense_key(c) for c in x.get("concept") or []))
        if key in lines:
            lines[key]["works"].append(ref)
            omitted["synonym_lines_of_the_same_group"] += 1
        elif len(lines) >= CK_SYNONYM_LINES:
            omitted["synonym_lines_beyond_2"] += 1
        else:
            lines[key] = {"text": x["text"], "works": [ref]}
    for r in S["skd_vcp"]:
        ref = _short_ref(r)
        for sv in r["senses"]:
            r2 = f"{ref} {sv['n']}" if sv.get("n") else ref
            pieces, cite = [], []
            if re.match(r"\s*(?:tat|asya)?\s*paryy?āy", sv["text"]):
                omitted["synonym_lists_given_by_the_kosa_line"] += 1     # 'tatparyyāyaḥ | śvasanaḥ …': synonyms
                continue
            body = re.sub(r"\([^()]*\+[^()]*\)", " ", sv["text"])          # an etymology in brackets: nirvacana
            for piece in re.split(r"\s*\|\s*|\s+\d{1,2}\s+", body):
                piece = re.sub(r"\s*\b\S+0(?=\s|$)", "", piece).strip(" ,")      # VCP source abbreviations: hema0
                piece = re.sub(r"\s+\d+$", "", piece)
                if (not piece or len(piece) < 2 or "+" in piece
                        or re.match(r"(?:tat)?paryy?āyaḥ|tasyā nāmāntarāṇi|sa ca|sā ca", piece)):
                    continue
                if (len(piece) > 60 or len(piece.split()) > 4
                        or re.search(r"yathā|tantr|sāre\b|iti\b|ity\b|--|vyañjana|varṇaḥ|kāraḥ$", piece)):
                    omitted["dictionary_discussion_left_out"] += 1            # discussion, not a defining clause
                    continue
                m = re.match(r"(?:iti|ity)\s*(\S+)", piece)
                if m:
                    cite.append(m.group(1))
                    continue
                pieces.append(re.sub(r"\s+(?:amaraḥ|medinī|hemacandraḥ|dharaṇiḥ)$", "", piece))
            if not cite and len(pieces) > 1:            # an uncited group: its first clause defines, the rest explain
                omitted["dictionary_explanation_after_the_defining_clause"] += len(pieces) - 1
                pieces = pieces[:1]
            for piece in pieces:
                add(piece, r2 + (f" ({', '.join(cite)})" if cite else ""))
    for x in S["nighantu"]:
        add(f"{x['group']} (Nighaṇṭu group)", f"Nighaṇṭu {x['khanda']}")
    for x in S["nirukta"]:
        add(x["text"], f"Nirukta {x.get('khanda')}")
    ss = list(senses.values())
    cap = CK_MEMBER_SENSES if brief else CK_MAX_SENSES
    if len(ss) > cap:                            # keep the senses most works give, in source order
        keep = set(id(x) for x in sorted(ss, key=lambda x: -len(x["works"]))[:cap])
        omitted["senses_given_by_fewest_works_beyond_cap"] += len(ss) - cap
        ss = [x for x in ss if id(x) in keep]
    out["senses"] = ss
    out["synonym_lines"] = list(lines.values())
    nirv, seen = [], set()
    for d in rec["derivations"]:
        src = d.get("source", "")
        if src.startswith("Kāśikā") or "derivative list" in src:
            omitted["derivations_examples_and_root_lists"] += 1      # the root record carries the root
            continue
        t = d.get("text", "")
        if _letters_iast(t)[:40] in seen:
            omitted["nirvacana_repeats"] += 1
            continue
        seen.add(_letters_iast(t)[:40])
        nirv.append({"source": src + (f" {d['sutra']}" if d.get("sutra") else ""), "text": t[:CK_NIRVACANA_CHARS]})
    is_name = rec["lemma"] in NAMES
    naming = []
    for n in rec["naming"]:
        if n.get("why", "").startswith("labelled"):
            nirv.append({"source": n["source"] + " (nirukti)", "text": n["text"][:CK_NIRVACANA_CHARS]})
        elif is_name:
            if n.get("verses"):
                hits = [v for v in n["verses"] if v.get("hit")]
                naming.append({"source": n["source"], "ref": n.get("ref"), "why": n.get("why"),
                               "text": " / ".join(v["text"] for v in hits)})
            else:
                naming.append({"source": n["source"], "text": n["text"][:CK_NIRVACANA_CHARS]})
        else:
            omitted["naming_passages_not_a_name"] += 1
    out["nirvacana"] = nirv
    if naming:
        out["naming"] = naming[:4]
        omitted["naming_beyond_4"] += max(0, len(naming) - 4)
    com, seen_c = [], set()
    for c in S.get("amara_commentaries") or []:
        k = _letters_iast(c["text"])
        if k not in seen_c:
            seen_c.add(k)
            com.append(c)
    if com and not brief:
        out["commentators"] = [{"work": c["work"].split(",")[0], "text": c["text"][:300]} for c in com[:CK_COMMENTS]]
        omitted["amara_commentary_glosses_beyond_2"] += max(0, len(com) - CK_COMMENTS)
    if brief:
        out.pop("synonym_lines", None)
    omitted["reverse_senses"] += len(rec.get("reverse_senses") or [])
    own = bool(out["senses"])
    if rec.get("members"):
        if own or not with_members:
            out["members"] = [m["lemma"] for m in rec["members"]]
            omitted["member_records_the_compound_covers"] += len(rec["members"])
        else:
            out["members"] = [compact_record(m, with_members=False, brief=True) for m in rec["members"]]
    if rec.get("base"):
        if own:
            out["base"] = rec["base"]["lemma"]
            omitted["base_record_the_word_covers"] += 1
        else:
            out["base"] = compact_record(rec["base"], with_members=False, brief=True)
    out["base_candidates"] = rec.get("base_candidates") or []
    if not (out["senses"] or out["nirvacana"]):
        out["status"] = "empty"
        out["empty_reason"] = "no kośa, SKD/VCP, Nighaṇṭu or Nirukta sense and no nirvacana for this stem"
    # what was left out, by kind, is in compact_omitted(); the record carries the total so nothing is silent
    out["omitted"] = sum(omitted.values())
    _LAST_OMITTED[rec["lemma"]] = dict(omitted)
    for k in ("synonym_lines", "nirvacana", "base_candidates", "omitted", "gender"):
        if not out.get(k):
            out.pop(k, None)                     # nothing there: the key says nothing (status says empty)
    if brief:
        out.pop("omitted", None)
        out.pop("schema", None)
    return out


# ------------------------------------------------------------------ Gītā-wide build
def _slug(lemma: str) -> str:
    a = unicodedata.normalize("NFKD", lemma).encode("ascii", "ignore").decode() or "x"
    return re.sub(r"[^a-z0-9]+", "", a.lower())[:40] + "-" + hashlib.sha1(lemma.encode()).hexdigest()[:8]


@functools.lru_cache(maxsize=None)
def attested_keys() -> frozenset[str]:
    """Devanāgarī keys that some lexical source files as a headword (attestation for candidate lemmas)."""
    ks = set()
    for w in KOSHA:
        ks |= set(kosha_index()["head"][w])
    for n in ("skd", "vcp"):
        ks |= set(_dict(n)["words"])
    return frozenset(ks)


@functools.lru_cache(maxsize=300_000)
def is_attested(lemma: str) -> bool:
    return bool(_lemma_keys(lemma) & attested_keys())


def exact_stem_attested(stem: str) -> bool:
    """The stem itself, written as a stem (with virāma for a consonant stem), is a key of some source."""
    d = deva(stem)
    return d in attested_keys() or _anusvara_to_nasal(d) in attested_keys()


@functools.lru_cache(maxsize=None)
def _kosha_heads() -> frozenset[str]:
    return frozenset(k for w in KOSHA for k in kosha_index()["head"][w])


@functools.lru_cache(maxsize=None)
def _root_shapes_iast() -> frozenset[str]:
    return frozenset(iast(r["dhatu"]).rstrip("्") for r in dhatupatha().values())


INFLECTED = ("ānām", "ām", "ān", "am", "āḥ", "āni", "ena", "eṣu", "ebhyaḥ")


def reject_reason(lemma: str) -> str | None:
    """Why a candidate stem from the analyses is not a lemma, or None. Code cannot choose the analysis
    (the grammar layer does), but it can drop what no analysis should have produced."""
    if not re.search(r"[aāiīuūṛṝḷeo]", lemma):
        return "no vowel: an analysis fragment (m, c, t)"
    heads = _kosha_heads()
    if deva(lemma) in heads:
        return None
    if lemma in _root_shapes_iast():
        return "a bare root shape (kvip/root-noun analysis): the root has its own root record"
    if len(lemma) <= 2:
        return "one or two letters and not a kośa headword (pronoun or particle form)"
    for end in INFLECTED:
        if lemma.endswith(end) and len(lemma) > len(end) + 1:
            b = lemma[: -len(end)] + "a"
            if exact_stem_attested(b):
                return f"an inflected form of {b}"
    if not exact_stem_attested(lemma):
        return "the stem as written is not a key of any kośa, SKD or VCP"
    return None


def _member_stem_candidates(form: str, stems: list[str]) -> list[str]:
    """Stem candidates for a compound-member form: the analyses' stems, plus the n/in stems that drop
    their final n in a compound (ātma -> ātman, śaśi -> śaśin) when a source files that n-stem."""
    c = list(dict.fromkeys(stems + [form]))
    if form.endswith(("a", "i")) and exact_stem_attested(form + "n"):
        c.append(form + "n")
    if form.endswith("d"):
        c.append(form[:-1] + "t")
    if form.endswith("t"):
        c.append(form[:-1] + "d")
    return list(dict.fromkeys(nfc(x) for x in c if x))


def _part_candidates(left: str) -> list[str]:
    c = [left]
    if left.endswith(("a", "i")) and exact_stem_attested(left + "n"):
        c.append(left + "n")
    if left.endswith("d"):
        c.append(left[:-1] + "t")
    if left.endswith("ā"):
        c.append(left[:-1] + "a")
    if left.endswith("aṃ") and len(left) > 3:          # aluk: dhanaṃ-jaya, paraṃ-tapa
        c.append(left[:-1])
    return c


VOWELS_IAST = "aāiīuūṛṝḷeo"
# closed-class first members (pronominal compound stems and nominal prefixes); no kośa files them
CLOSED_FIRST_MEMBERS = {"mad", "mat", "tvad", "tvat", "asmad", "yuṣmad", "tad", "tat", "yad", "yat", "etad", "etat",
                        "sa", "a", "an", "su", "dus", "dur", "nis", "nir", "sva"}
PRIVATIVE = {"a", "an"}


def _phonemes(s: str) -> int:
    """Letters of an IAST word, an aspirate counting as one (gha is two, hasra five)."""
    return len(re.sub(r"([kgcjṭḍtdpb])h", r"\1", s))


def _kosha_head(stem: str) -> bool:
    return bool(_lemma_keys(stem) & _kosha_heads())


def _plain_member(m: str, first: bool) -> bool:
    """A member a split of a headword may have: a kośa headword (Amarakośa, Halāyudha, Vaijayantī) of at
    least three letters, or a privative a-/an- before a kośa headword of five (checked by the caller)."""
    return (first and m in PRIVATIVE) or (m not in CLOSED_FIRST_MEMBERS and _phonemes(m) >= 3 and _kosha_head(m))


@functools.lru_cache(maxsize=50_000)
def split_compound(lemma: str, max_parts: int = 4) -> tuple[str, ...] | None:
    """Members of a compound stem, by splitting it into attested stems. Among all splits into at most
    ``max_parts`` attested stems the one with fewest parts wins, then the one with fewest sandhi changes,
    then the one whose shortest part is longest, then the longest total (sandhi undone). Vowel sandhi at
    the junction is undone for a long ā (a+a, a+ā) and for e/o (a+ī, a+u: hṛṣīk-eśa -> hṛṣīka, īśa);
    n-stems are tried for a first member in -a/-i (ātma -> ātman) and an aluk -aṃ is read as -a (dhanaṃjaya
    -> dhana, jaya).
    A stem that a source files as a headword (sahasra, vāyu, anala, yathā) is split only into plain words:
    every member a kośa headword of three letters or more, a closed pronominal stem never, a privative a-/an-
    only before a kośa headword of five letters or more (asaṃśaya -> a, saṃśaya; akarman -> a, karman; never
    sa-hasra, va-ayu, an-ala, a-nala, a-para, yat-hā). Returns None when no split qualifies, and for an
    inflected form (final ḥ or ṃ)."""
    if max_parts < 2 or len(lemma) < 4 or lemma[-1] in "ḥṃ":
        return None
    strict = exact_stem_attested(lemma)
    options = []
    for i in range(1, len(lemma) - 1):
        left, right = lemma[:i], lemma[i:]
        pairs = [(lc, right, int(lc != left)) for lc in _part_candidates(left)]
        if left.endswith("ā"):
            pairs += [(left[:-1] + "a", "a" + right, 1), (left[:-1] + "a", "ā" + right, 1)]
        if right[:1] in ("e", "o") and left[-1:] not in VOWELS_IAST and len(right) > 2:
            for v in (("ī", "i") if right[0] == "e" else ("u", "ū")):
                pairs.append((left + "a", v + right[1:], 1))
        for lc, rc, changed in pairs:
            if lc not in CLOSED_FIRST_MEMBERS and (len(lc) < 2 or reject_reason(lc)):
                continue
            if len(rc) >= 2 and not reject_reason(rc):
                options.append(((lc, rc), changed))
            elif max_parts > 2:
                sub = split_compound(rc, max_parts - 1)
                if sub:
                    options.append(((lc,) + sub, changed + 1))
    if strict:
        options = [(o, ch) for o, ch in options
                   if all(_plain_member(m, k == 0) for k, m in enumerate(o))
                   and not (o[0] in PRIVATIVE and _phonemes(o[1]) < 5)]
    if not options:
        return None
    return max(options, key=lambda o: (-len(o[0]), -o[1], min(len(x) for x in o[0]), sum(len(x) for x in o[0]),
                                       len(o[0][0])))[0]


def _base_of(lemma: str) -> str | None:
    for suf in ("tas", "tā", "tva"):
        if lemma.endswith(suf) and len(lemma) > len(suf) + 2:
            b = lemma[: -len(suf)]
            if not reject_reason(b):
                return b
    return None


def gita_lemmas() -> dict:
    """{lemma: {'occurrences': [...], 'members': [...]|None, 'base': str|None, 'status': ...}} from the
    inventory, the concordance and every compound member of every verse packet (provisional: the grammar
    layer, built in parallel, will choose among the analyses)."""
    P = PIPE / "packets"
    inv = json.loads((P / "inventory.json").read_text(encoding="utf-8"))
    conc = json.loads((P / "concordance.json").read_text(encoding="utf-8"))
    cand = collections.defaultdict(lambda: {"occurrences": [], "members": None, "sources": set()})
    for e in inv["lemmas"]:
        lem = e["lemma"]
        if "√" in lem or not e["content"]:
            continue
        cand[lem]["sources"].add("inventory")
        cand[lem]["occurrences"] += [{"at": o["at"], "form": o["form"]} for o in e["occurrences"]][:50]
    for lem in conc:
        if "√" not in lem:
            cand[lem]["sources"].add("concordance")
    for f in sorted((P / "verses").glob("*.json")):
        v = json.loads(f.read_text(encoding="utf-8"))
        loc = v["locus"]
        forms = v["forms"]
        for form, d in forms.items():
            stems = [a["stem"] for a in d["analyses"] if a.get("stem")]
            if "member" in d["roles"]:
                for s in _member_stem_candidates(form.rstrip("ḥṃm") if form.endswith(("ḥ",)) else form, stems):
                    cand[s]["sources"].add("member")
                    cand[s]["occurrences"].append({"at": loc, "form": form, "role": "member"})
            for a in d["analyses"]:
                if a.get("kind") == "samasa" and a.get("stem") and a.get("members"):
                    ms = []
                    for mf in a["members"]:
                        md = forms.get(mf, {"analyses": []})
                        mst = [x["stem"] for x in md["analyses"] if x.get("stem")]
                        ok = [s for s in _member_stem_candidates(mf, mst) if not reject_reason(s)]
                        ms.append(ok[0] if ok else (mst[0] if mst else mf))
                    c = cand[nfc(a["stem"])]
                    c["sources"].add("compound")
                    c["occurrences"].append({"at": loc, "form": form, "role": "compound"})
                    if c["members"] is None:
                        c["members"] = ms
    out = {}
    for lem, c in cand.items():
        try:
            lem = _validate_lemma(lem)
        except ValueError:
            out[lem] = {"status": "rejected: not an IAST stem", "sources": sorted(c["sources"])}
            continue
        why = reject_reason(lem)
        att = why is None
        base = _base_of(lem)
        # an attested headword keeps its own record; analysis members are kept only as candidates
        mem = [m for m in (c["members"] or []) if not reject_reason(m)] if c["members"] and not att else None
        if not att and not base and not mem and why.startswith("the stem as written"):
            sp = split_compound(lem)
            mem = list(sp) if sp else None
        if not att and not base and not mem:
            out[lem] = {"status": f"rejected: {why} (no record built)",
                        "sources": sorted(c["sources"]), "occurrences": c["occurrences"][:10]}
            continue
        seen = set()
        occ = [o for o in c["occurrences"] if not ((o["at"], o["form"]) in seen or seen.add((o["at"], o["form"])))]
        out[lem] = {"status": "provisional", "sources": sorted(c["sources"]), "occurrences": occ,
                    "members": mem or None, "base": base, "attested": att,
                    "member_candidates_from_analyses": c["members"] if att and c["members"] else None}
    return out


def build(out_dir: Path = OUT_DIR, limit: int | None = None) -> dict:
    t0 = time.time()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "lemmas").mkdir(exist_ok=True)
    (out_dir / "roots").mkdir(exist_ok=True)
    timing = {}
    t = time.time()
    for f in (dhatupatha, dhatuvrtti_index, akhyata_index, upasarga_index, kosha_index, amara_gretil,
              kshira_units, sarvananda_groups, nirukta_lines, nighantu_groups, unadi_index, kashika_index):
        f()
    _dict("skd"), _dict("vcp")
    timing["load_and_index_s"] = round(time.time() - t, 1)
    t = time.time()
    lemmas = gita_lemmas()
    timing["lemma_set_s"] = round(time.time() - t, 1)
    manifest = {"schema": "gita-lexical-manifest-v1", "provisional": True,
                "note": ("Lemma set = inventory + concordance + every compound member and compound of the verse "
                         "packets, filtered by headword attestation. PROVISIONAL: the grammar layer (B1), built in "
                         "parallel, will choose the analysis of each occurrence and may add or drop lemmas."),
                "lemmas": {}, "roots": {}}
    t = time.time()
    n = 0
    stats = collections.Counter()
    for lem, info in sorted(lemmas.items()):
        if info["status"] != "provisional":
            manifest["lemmas"][lem] = {k: v for k, v in info.items() if k != "occurrences"}
            stats["not_built"] += 1
            continue
        if limit and n >= limit:
            break
        rec = lexical_record(lem, members=info["members"], base=info["base"], compact=False)
        rec["lemma_status"] = "provisional"
        rec["gita_occurrences"] = info["occurrences"][:60]
        slug = _slug(lem)
        (out_dir / "lemmas" / f"{slug}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1),
                                                         encoding="utf-8")
        empty = is_empty(rec)
        manifest["lemmas"][lem] = {"status": "provisional", "file": f"lemmas/{slug}.json",
                                   "sources": info["sources"], "members": info["members"], "base": info["base"],
                                   "empty": empty, "own_entries": has_own_entries(rec),
                                   "counts": {"derivations": len(rec["derivations"]),
                                              **{k: len(v) for k, v in rec["senses"].items()},
                                              "reverse_senses": len(rec["reverse_senses"])}}
        stats["built"] += 1
        stats["empty"] += empty
        stats["own_entries"] += has_own_entries(rec)
        stats["compound_records_via_members"] += bool(rec.get("members")) and not has_own_entries(rec) and not empty
        for k, v in rec["senses"].items():
            stats[f"with_{k}"] += bool(v)
        stats["with_derivations"] += bool(rec["derivations"])
        n += 1
    timing["lemma_records_s"] = round(time.time() - t, 1)
    t = time.time()
    for dp in sorted(dhatupatha()):
        rr = root_record_full(dp)
        (out_dir / "roots" / f"{dp}.json").write_text(json.dumps(rr, ensure_ascii=False, indent=1), encoding="utf-8")
        manifest["roots"][dp] = {"file": f"roots/{dp}.json", "dhatuvrtti": len(rr["dhatuvrtti"]),
                                 "akhyatacandrika": len(rr["akhyatacandrika"]), "homonyms": len(rr["homonyms"]),
                                 "discriminations": sum(len(h["discrimination"]) for h in rr["homonyms"])}
        stats["roots"] += 1
        stats["roots_with_dhatuvrtti"] += bool(rr["dhatuvrtti"])
    timing["root_records_s"] = round(time.time() - t, 1)
    timing["total_s"] = round(time.time() - t0, 1)
    dvs = {w: dict(c) for w, c in dhatuvrtti_index()["stats"].items()}
    al = {w: sum(1 for x in kosha_index()["lines"][w] if x) for w in KOSHA}
    manifest["stats"] = {**dict(stats), "timing": timing, "dhatuvrtti_join": dvs,
                         "kosha_lines_aligned": al,
                         "kosha_entries": {w: len(kosha_index()["data"][w]) for w in KOSHA},
                         "amara_gretil_aligned": len(amara_gretil()),
                         "kshirasvamin_units_aligned": len(kshira_units()),
                         "sarvananda_groups": len(sarvananda_groups())}
    keep = {e["file"] for e in manifest["lemmas"].values() if e.get("file")} | {e["file"] for e in manifest["roots"].values()}
    stale = [f for d in ("lemmas", "roots") for f in (out_dir / d).glob("*.json") if f"{d}/{f.name}" not in keep]
    for f in stale:  # records of an earlier build whose lemma is no longer in the set
        f.unlink()
    manifest["stats"]["stale_files_removed"] = len(stale)
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest["stats"]


# ------------------------------------------------------------------ evaluation on the hand-labelled items
LABELS = Path(__file__).resolve().parent / "tests" / "fixtures" / "lexical_labels_7_1-12.json"
DROPPED_BY_INSTRUCTION = {"amaraviveka": "Amaraviveka (OCR; not in the build list)",
                          "daiva_purushakara": "Daiva OCR text (only the Daiva kārikā quoted in the Dhātupāṭha data is used)"}


def _iast_letters(s: str) -> str:
    t = re.sub(r"[^a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ]", "", nfc(s).lower().replace("ṁ", "ṃ"))
    return re.sub(r"[ṅñṇnm](?=[kgcjṭḍtdpbśṣsyrlvhnm])", "ṃ", t)


def _quotes(obj) -> list[tuple[str, str]]:
    """(text, locus) of every quotation in a record, recursively."""
    out = []
    if isinstance(obj, dict):
        t = obj.get("text") if isinstance(obj.get("text"), str) else None
        if t and "locus" in obj:
            out.append((t, obj["locus"]))
        for k, v in obj.items():
            if k != "text":
                out += _quotes(v)
    elif isinstance(obj, list):
        for v in obj:
            out += _quotes(v)
    return out


def _contains_text(old_deva: str, quotes: list[str]) -> bool:
    a = _iast_letters(iast(old_deva))
    if len(a) < 6:
        return False
    for q in quotes:
        b = _iast_letters(q)
        if not b:
            continue
        m = difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
        if m.size >= 24 or (min(len(a), len(b)) >= 20 and m.size >= 0.7 * min(len(a), len(b))):
            return True
    return False


def evaluate_labels(path: Path = LABELS) -> dict:
    """Relevance and recall of the records on the 221 items labelled in study/lexical (precision.py).
    An old item is 'shown' when the new unit for its lemma -- the lexical record (with the base the
    gold names) plus the root records of the gold roots -- quotes the same passage: for Dhātuvṛtti and
    Ākhyātacandrikā items the same file, a line inside the old span and the same Dhātupāṭha number; for
    the rest a shared run of ≥ 24 IAST letters (or 70% of the shorter). Relevance = labelled-1 shown /
    shown; recall = labelled-1 shown / labelled-1."""
    fx = json.loads(path.read_text(encoding="utf-8"))
    gold = fx["gold_roots"]
    units = {}
    for lem, g in gold.items():
        rec = None if lem == "śiṣ" else lexical_record(lem, base=g.get("base"), compact=False)
        roots = [root_record_full(dp, g.get("ups", ())) for dp in g["dp"]]
        units[lem] = {"quotes": [t for t, _ in _quotes(rec)] if rec else [],
                      "root_items": [(x, r["dp"]) for r in roots for k in ("dhatuvrtti", "akhyatacandrika")
                                     for x in r[k]]}
    rows = []
    for it in fx["items"]:
        u = units[it["lemma"]]
        work = (it["work"] or "").lower()
        file_, _, span = it["locus"].rpartition(":")
        a, _, b = span.partition("-")
        lo, hi = int(a), int(b or a)
        if it["dp"] and (work in ("akhyata_chandrika", "madhaviya_dhatuvrtti", "kshiratarangini", "dhatupradipa")):
            shown = any(x["locus"].rpartition(":")[0] == file_ and x["locus"].rpartition(":")[2].isdigit()
                        and lo <= int(x["locus"].rpartition(":")[2]) <= hi and dp == it["dp"]
                        for x, dp in u["root_items"])
        elif work == "daiva_purushakara":
            shown = False
        else:
            shown = _contains_text(it["text"], u["quotes"])
        why = None
        if not shown and it["label"] == 1:
            lem = it["lemma"] if it["lemma"] != "śiṣ" else None
            if DROPPED_BY_INSTRUCTION.get(work):
                why = DROPPED_BY_INSTRUCTION[work]
            elif it["dp"]:
                why = "root item keyed to another Dhātupāṭha number or upasarga than the gold root"
            elif work == "vaijayanti" and not _contains_text(it["text"], [x["text"] for x in kosha_index()["data"]["yaadavakosha"]]):
                why = "verse only in the sanskrit_kosha copy; yaadavakosha.json (the one copy used) lacks it"
            elif lem and not (set(tokens(it["text"])) & set(deva_forms(lem))):
                why = "the word occurs only inside a compound or in an oblique case (whole-word rule)"
            else:
                why = "other"
        rows.append({**{k: it[k] for k in ("lemma", "section", "k", "label", "work", "locus", "dp")}, "shown": shown,
                     "dropped_source": DROPPED_BY_INSTRUCTION.get(work), "lost_because": why})
    shown = [r for r in rows if r["shown"]]
    rel = [r for r in rows if r["label"] == 1]
    rel_kept = [r for r in rel if not r["dropped_source"]]
    res = {"items": len(rows), "shown": len(shown), "shown_relevant": sum(r["label"] for r in shown),
           "relevance": round(sum(r["label"] for r in shown) / len(shown), 4) if shown else None,
           "relevant_total": len(rel), "recall": round(sum(r["shown"] for r in rel) / len(rel), 4),
           "relevant_from_sources_kept": len(rel_kept),
           "recall_sources_kept": round(sum(r["shown"] for r in rel_kept) / len(rel_kept), 4),
           "lost_by_reason": dict(collections.Counter(r["lost_because"] for r in rel if not r["shown"])),
           "by_section": {}, "lost_relevant": [r for r in rel if not r["shown"]],
           "shown_junk": [r for r in shown if r["label"] == 0]}
    for sec in sorted({r["section"] for r in rows}):
        sr = [r for r in rows if r["section"] == sec]
        ss = [r for r in sr if r["shown"]]
        res["by_section"][sec] = {"shown": len(ss), "relevant_shown": sum(r["label"] for r in ss),
                                  "relevant_total": sum(r["label"] for r in sr)}
    return res


# ------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("root")
    a.add_argument("dp")
    a.add_argument("--upasarga", nargs="*", default=[])
    b = sub.add_parser("lemma")
    b.add_argument("lemma")
    b.add_argument("--members", nargs="*")
    b.add_argument("--base")
    b.add_argument("--full", action="store_true", help="the full evidence record, not the compact view")
    c = sub.add_parser("build")
    c.add_argument("--out", default=str(OUT_DIR))
    c.add_argument("--limit", type=int)
    sub.add_parser("eval")
    args = ap.parse_args(argv)
    if args.cmd == "root":
        print(json.dumps(root_record(args.dp, args.upasarga), ensure_ascii=False, indent=1))
    elif args.cmd == "lemma":
        print(json.dumps(lexical_record(args.lemma, args.members, args.base, compact=not args.full), ensure_ascii=False, indent=1))
    elif args.cmd == "eval":
        print(json.dumps(evaluate_labels(), ensure_ascii=False, indent=1))
    elif args.cmd == "build":
        print(json.dumps(build(Path(args.out), args.limit), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
