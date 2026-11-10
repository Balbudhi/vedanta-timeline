"""Lexical and morpheme records for the Gītā translation (spec §2.2, build B3).

Two query functions, one module:

``root_record(dp_number, upasargas=())`` -- the morpheme record of ONE Dhātupāṭha root.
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
        aligned to the lemma's Amara verse;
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


def root_record(dp_number: str, upasargas=()) -> dict:
    """See the module docstring."""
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


def kosha_senses(lemma: str) -> tuple[list[dict], list[dict], collections.Counter]:
    ki = kosha_index()
    keys = _lemma_keys(lemma)
    senses, reverse, excl = [], [], collections.Counter()
    for work in KOSHA:
        hits = collections.OrderedDict()
        for k in keys:
            for i, w in ki["head"][work].get(k, []):
                hits.setdefault(i, []).append(w)
        for i, ws in sorted(hits.items()):
            num = ki["data"][work][i]["num"]
            item = {"work": KOSHA[work][2], "section": _section(work, num),
                    "headword": iast(ws[0]["word"]), "gender": sorted({_linga(w["linga"]) for w in ws}),
                    "concept": [iast(w["artha"]) for w in ws if w.get("artha")],
                    "synonyms": [iast(s) for s in ws[0].get("synonyms", [])]}
            item.update(_kosha_locus(work, i))
            senses.append(item)
        rev = collections.OrderedDict()
        for k in keys:
            for i, w in ki["artha"][work].get(k, []):
                if nfc(w["word"]) in keys or _section(work, ki["data"][work][i]["num"]) != "nānārtha":
                    continue
                rev.setdefault((i, w["word"]), w)
        for (i, word), w in rev.items():
            item = {"work": KOSHA[work][2], "headword": iast(word), "gender": _linga(w["linga"]),
                    "sense": iast(w["artha"])}
            item.update(_kosha_locus(work, i))
            reverse.append(item)
        shown = set(hits) | {i for i, _ in rev}
        nom = set(deva_forms(lemma)) - {deva(lemma)} if lemma[-1] not in "āīū" else set(deva_forms(lemma))
        mentioned = sorted({i for f in nom for w2, i in ki["tok"].get(f, []) if w2 == work and i not in shown})
        for i in mentioned:
            num = ki["data"][work][i]["num"]
            item = {"work": KOSHA[work][2], "section": _section(work, num), "headword": lemma,
                    "match": "verse mention in the nominative; the JSON has no analysis of the word in this verse"}
            item.update(_kosha_locus(work, i))
            senses.append(item)
        excl["kosha_verse_mentions_not_nominative"] += sum(
            1 for f in deva_forms(lemma) - nom for w2, i in ki["tok"].get(f, [])
            if w2 == work and i not in shown and i not in mentioned)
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


_VCP_GENDER = re.compile(r"^(\S+)\s+((?:पु०|स्त्री०|न०|त्रि०|अव्य०|क्ली०)(?:\s*(?:पु०|स्त्री०|न०|त्रि०|क्ली०))*)")
_VCP_ROOT = re.compile(r"^\S+\s+[^०।]{1,60}?\s+(भ्वा|अदा|जुहो|ह्वा|दि|स्वा|तु|रु|तना|क्र्या|चु)०")


def _vcp_senses(t: str) -> list[dict]:
    masked = re.sub(r"“[^”]*”", lambda m: " " * len(m.group(0)), t)
    nums = [(int(m.group(1).translate(DEVA_DIGITS)), m.start(1), m.end(1))
            for m in re.finditer(r"(?:^|[\s।,])([०-९]{1,2})(?=\s)", masked)]
    seq, k = [], 1
    for n, a, b in nums:
        if n == k and not re.match(r"\s*(त०|अ०|पु०\s*\d)", masked[b:b + 4]):
            seq.append((n, a, b))
            k += 1
    out = []
    for j, (n, a, b) in enumerate(seq):
        e = seq[j + 1][1] if j + 1 < len(seq) else len(t)
        seg = t[b:e]
        cut = seg.find("“")
        if cut >= 0:
            seg = seg[:cut]
        seg = seg.strip(" ।,")
        q = _quote(seg, 240)
        out.append({"n": n, "gloss": q["text"], **({"truncated_chars": q["truncated_chars"]}
                                                     if "truncated_chars" in q else {})})
    return out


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


def _skd_parse(t: str) -> dict:
    m = re.match(r"^([^,]+),\s*(?:\[[^\]]*\]\s*)?([^,(]{0,25}?),\s*", t)
    head = m.group(1).strip() if m else t.split()[0]
    gender = m.group(2).strip() if m else ""
    rest = t[m.end():] if m else t
    etym = None
    if rest.startswith("("):
        depth, j = 0, 0
        for j, ch in enumerate(rest):
            depth += ch == "("
            depth -= ch == ")"
            if depth == 0:
                break
        etym, rest = rest[1:j], rest[j + 1:]
    senses, dropped = [], 0
    for seg in _split_outside_quotes(rest.split("॥ * ॥")[0], "॥"):
        seg = seg.strip(" ।")
        if not seg or seg == "*":
            continue
        cut = re.search(r"\(\s*(?:यथा|तथा)|(?:यथा|तथा च)\s*[,।]|[‘“]", seg)
        head = seg[:cut.start()].strip(" ,।-") if cut else seg
        if len(senses) < 8 and len(head) >= 2 and not head.startswith("(") and (
                re.search(r"इति\s+\S+", seg) or len(head) < 160):
            q = _quote(head, 260)
            senses.append({"n": len(senses) + 1, "gloss": q["text"],
                           **({"truncated_chars": q["truncated_chars"]} if "truncated_chars" in q else {})})
        else:
            dropped += 1
    return {"head": head, "gender": gender, "etym": etym, "senses": senses, "dropped_segments": dropped}


def dictionary_senses(lemma: str) -> tuple[list[dict], list[dict], collections.Counter]:
    """SKD and VCP records whose own head is the lemma. Returns (records, etymologies, excluded)."""
    keys = _lemma_keys(lemma)
    keyset = {_degeminate(k) for k in keys} | {k.rstrip("ःं") for k in keys}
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
            head0 = re.split(r"[,\s]", t, maxsplit=1)[0]
            h = _degeminate(nfc(head0)).rstrip("ःं,")
            if h not in keyset and _degeminate(nfc(head0)) not in keyset and h.replace(" ", "") not in keyset:
                excl[f"{name}_key_head_mismatch"] += 1
                continue
            locus = f"{rel(P_SKD if name == 'skd' else P_VCP)}#{i} ({where})"
            if name == "skd":
                p = _skd_parse(t)
                rec = {"work": "Śabdakalpadruma", "head": iast(p["head"]), "gender": iast(p["gender"]),
                       "senses": p["senses"], "locus": locus, "full_chars": len(t)}
                if p["dropped_segments"]:
                    excl["skd_quotation_or_encyclopedic_segments"] += p["dropped_segments"]
                if p["etym"]:
                    etyms.append({"source": "Śabdakalpadruma", **_quote(p["etym"], 400), "locus": locus,
                                  "_deva": p["etym"]})
            else:
                m = _VCP_GENDER.match(t)
                head = m.group(1) if m else t.split()[0]
                gender = m.group(2) if m else ""
                after = t[m.end():] if m else t[len(head):]
                first_num = re.search(r"(?:^|\s)१\s", after)
                etym = re.split(r"।", after[: first_num.start()] if first_num else after, maxsplit=1)[0].strip()
                senses = _vcp_senses(t)
                rec = {"work": "Vācaspatya", "head": iast(head), "gender": iast(gender), "senses": senses,
                       "locus": locus, "full_chars": len(t)}
                if not senses:
                    body = after[len(etym):] if etym and after.startswith(etym) else after
                    body = body.split("“")[0].strip(" ।,")
                    if body:
                        q = _quote(body, 240)
                        senses = [{"n": None, "gloss": q["text"],
                                   **({"truncated_chars": q["truncated_chars"]} if "truncated_chars" in q else {})}]
                        rec["senses"] = senses
                        rec["unnumbered"] = True
                if etym and len(etym) < 200:
                    etyms.append({"source": "Vācaspatya", **_quote(etym), "locus": locus, "_deva": etym})
            recs.append(rec)
    return recs, etyms, excl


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
    rec = {
        "schema": SCHEMA_LEMMA, "lemma": lemma, "devanagari": deva(lemma),
        "derivations": derivations,
        "root_candidates": [{**_dp_brief(dp), "supported_by": sorted(set(src))}
                            for dp, src in sorted(root_cands.items(), key=lambda kv: -len(set(kv[1])))],
        "base_candidates": sorted(b for b in bases if b != lemma),
        "senses": {"kosha": k_senses, "skd_vcp": d_recs, "nirukta": n_senses, "nighantu": gh,
                   "amara_commentaries": comm},
        "reverse_senses": reverse,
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
    return rec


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


def lexical_record(lemma: str, members=None, base=None) -> dict:
    """See the module docstring."""
    rec = _lexical_core(lemma)
    if members:
        rec["members"] = [_lexical_core(m) for m in members]
    if base:
        rec["base"] = _lexical_core(base)
    return rec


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
    return c


# closed-class first members (pronominal compound stems and nominal prefixes); no kośa files them
CLOSED_FIRST_MEMBERS = {"mad", "mat", "tvad", "tvat", "asmad", "yuṣmad", "tad", "tat", "yad", "yat", "etad", "etat",
                        "sa", "a", "an", "su", "dus", "dur", "nis", "nir", "sva"}


@functools.lru_cache(maxsize=50_000)
def split_compound(lemma: str, max_parts: int = 4) -> tuple[str, ...] | None:
    """Members of a compound stem that no source files as a headword, by splitting it into attested
    stems. Among all splits into at most ``max_parts`` attested stems the one with fewest parts wins, then
    the one whose shortest part is longest, then the longest total (sandhi undone). Vowel sandhi at the
    junction is undone for a long ā (a+a, a+ā); n-stems are tried for a first member in -a/-i
    (ātma -> ātman). Returns None when no split is attested."""
    if max_parts < 2 or len(lemma) < 4:
        return None
    options = []
    for i in range(1, len(lemma) - 1):
        left, right = lemma[:i], lemma[i:]
        pairs = [(lc, right, int(lc != left)) for lc in _part_candidates(left)]
        if left.endswith("ā"):
            pairs += [(left[:-1] + "a", "a" + right, 1), (left[:-1] + "a", "ā" + right, 1)]
        for lc, rc, changed in pairs:
            if lc not in CLOSED_FIRST_MEMBERS and (len(lc) < 2 or reject_reason(lc)):
                continue
            if len(rc) >= 2 and not reject_reason(rc):
                options.append(((lc, rc), changed))
            elif max_parts > 2:
                sub = split_compound(rc, max_parts - 1)
                if sub:
                    options.append(((lc,) + sub, changed + 1))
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
        rec = lexical_record(lem, members=info["members"], base=info["base"])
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
        rr = root_record(dp)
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
        rec = None if lem == "śiṣ" else lexical_record(lem, base=g.get("base"))
        roots = [root_record(dp, g.get("ups", ())) for dp in g["dp"]]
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
    c = sub.add_parser("build")
    c.add_argument("--out", default=str(OUT_DIR))
    c.add_argument("--limit", type=int)
    sub.add_parser("eval")
    args = ap.parse_args(argv)
    if args.cmd == "root":
        print(json.dumps(root_record(args.dp, args.upasarga), ensure_ascii=False, indent=1))
    elif args.cmd == "lemma":
        print(json.dumps(lexical_record(args.lemma, args.members, args.base), ensure_ascii=False, indent=1))
    elif args.cmd == "eval":
        print(json.dumps(evaluate_labels(), ensure_ascii=False, indent=1))
    elif args.cmd == "build":
        print(json.dumps(build(Path(args.out), args.limit), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
