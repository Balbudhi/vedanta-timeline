"""The sūtra index and the meaning sūtras of affixes and cases, for the grammar records
(docs/GITA_PIPELINE_SPEC.md §2.1 item 6). Replaces the scratchpad prototypes
`survey/grammar/sutra_index.json` and `meaning_index.json`.

Interface
---------
``sutra(code) -> dict | None``
    Pre: ``code`` is 'A.P.N' (adhyāya, pāda, number). Post: ``{"sutra", "text", "ashtadhyayi",
    "kashika": {"text", "locus"} | None, "sk": {"number", "text", "locus"} | None,
    "lsk": {"number", "text", "locus"} | None, "mahabhashya": locus | None, "varttikas": [str],
    "type"}``; every text IAST NFC, read verbatim from the prakriya clean readings (loci are
    ``path:line`` or ``path:first-last`` relative to the prakriya root). None for a code that is not
    a sūtra of the Aṣṭādhyāyī table (a vārttika, Dhātupāṭha or Liṅgānuśāsana code).
``affix_meanings(kind, name) -> list[dict]``
    The sūtras that state the meaning of one affix, lakāra, prayoga or case: the verified rows of
    vt-gita-fix ``scripts/gita/translate/affix_meanings.json`` plus the rows the grammar study
    found missing (``EXTRA_MEANINGS``, each checked against the sūtra text by ``check``). Each row
    ``{"affix", "kind", "sutra", "artha", "text", "kashika", "verified": "affix_meanings.json" |
    "grammar study"}``. [] for an affix neither table names (the caller records the gap).
``build_index(out) -> dict``
    Builds the whole index from the sources (3,983 sūtras) and writes it to ``out``; the index is
    loaded from that file afterwards. Fails on a source whose shape changed (no silent gaps).
``meaning_index_check() -> dict``
    Precision and recall of the generated prototype ``meaning_index.json`` against the verified
    table (survey REPORT §5 item 8), when the prototype is present.

Sources (prakriya): ``sources/raw/panini/sutrapatha/ashtadhyayi.json`` (sūtra records, SK number);
the clean Aṣṭādhyāyī (one sūtra per line); the Kāśikā vṛtti spans through ``lookup.kashika_span``
(projection offsets); the Wikisource SK (paragraph ``(N)`` to the next number); the LSK (markers
``लसक_N = पा_a,p.n॥`` with Devanāgarī digits, to the next marker); the Wikisource Mahābhāṣya headers.
"""
from __future__ import annotations

import bisect
import json
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
GITA = HERE.parent
if str(GITA) not in sys.path:
    sys.path.append(str(GITA))  # after the standard library: scripts/gita/queue.py shadows `queue`

from gitapipe import common as C  # noqa: E402

PRAKRIYA = C.PRAKRIYA
PR = "sources/primary/panini/"
ASHT_JSON = PRAKRIYA / "sources/raw/panini/sutrapatha/ashtadhyayi.json"
ASHT_CLEAN = PRAKRIYA / PR / "ashtadhyayi/ashtadhyayi_collated_clean.txt"
KASHIKA_CLEAN = PRAKRIYA / PR / "kashika/kashika_collated_clean.txt"
SK_WS = PRAKRIYA / PR / "siddhantakaumudi/siddhantakaumudi_wikisource_clean.txt"
LSK = PRAKRIYA / PR / "laghusiddhantakaumudi/laghusiddhantakaumudi_collated_clean.txt"
MB_WS = PRAKRIYA / PR / "mahabhashya/mahabhashya_wikisource_clean.txt"
VARTTIKA = PRAKRIYA / "sources/raw/panini/commentary/varttika/katyayana_varttika.json"
AFFIX_MEANINGS = GITA / "translate/affix_meanings.json"
OUT_DIR = C.PIPE / "sources/grammar"
INDEX_PATH = OUT_DIR / "sutra_index.json"
PROTOTYPE_MEANING_INDEX = Path("/private/tmp/claude-501/-Users-eeshan-Dev-prakriya/"
                               "d17505e7-cee7-49c2-815a-5183c68df89d/scratchpad/survey/grammar/meaning_index.json")

_DEVA_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_ACCENTS = re.compile("[॒॑᳐-᳿꣠-꣱]")


def iast(s: str | None) -> str | None:
    """Devanāgarī → IAST NFC (Vedic accent marks dropped, candrabindu as m̐, daṇḍas as | and ||).
    Latin input is returned NFC."""
    if s is None:
        return None
    s = unicodedata.normalize("NFC", s)
    if not any("ऀ" <= ch <= "ॿ" for ch in s):
        return s
    from indic_transliteration import sanscript as sc
    out = sc.transliterate(_ACCENTS.sub("", s), sc.DEVANAGARI, sc.IAST)
    return unicodedata.normalize("NFC", out.replace("~", "m̐"))


def rel(p: Path) -> str:
    return str(p.relative_to(PRAKRIYA))


def _lines(p: Path) -> list[str]:
    return p.read_text(encoding="utf-8").split("\n")


def _span_text(lines: list[str], a: int, b: int) -> str:
    return "\n".join(l.strip() for l in lines[a - 1:b] if l.strip())


# ---------------------------------------------------------------- build
def _sk_paragraphs(lines: list[str]) -> dict[int, tuple[int, int]]:
    num = [(i + 1, int(m.group(1).translate(_DEVA_DIGITS))) for i, l in enumerate(lines)
           for m in [re.match(r"^\(([०-९]+)\)", l)] if m]
    starts = [i for i, _ in num]
    out = {}
    for k, (i, n) in enumerate(num):
        end = (starts[k + 1] - 1) if k + 1 < len(starts) else len(lines)
        out.setdefault(n, (i, end))
    return out


_LSK_MARK = re.compile(r"लसक_([०-९]+) = पा_([०-९]),([०-९])\.([०-९]+)")


def _lsk_spans(lines: list[str]) -> dict[str, tuple[int, int, int]]:
    """sūtra → (LSK number, first line, last line): the marker line to the line before the next
    marker (blank lines and the closing 'iti …' headings trimmed by _span_text's caller)."""
    marks = []
    for i, l in enumerate(lines, 1):
        for m in _LSK_MARK.finditer(l):
            ref = f"{m.group(2).translate(_DEVA_DIGITS)}.{m.group(3).translate(_DEVA_DIGITS)}.{int(m.group(4).translate(_DEVA_DIGITS))}"
            marks.append((i, ref, int(m.group(1).translate(_DEVA_DIGITS))))
    out = {}
    for k, (i, ref, n) in enumerate(marks):
        end = (marks[k + 1][0] - 1) if k + 1 < len(marks) else min(len(lines), i + 12)
        out.setdefault(ref, (n, i, end))
    return out


def _mb_spans(lines: list[str]) -> dict[str, tuple[int, int]]:
    heads = []
    for i, l in enumerate(lines, 1):
        m = re.match(r"^-([०-९])-([०-९])-([०-९]+)-", l)
        if m:
            heads.append((i, f"{m.group(1).translate(_DEVA_DIGITS)}.{m.group(2).translate(_DEVA_DIGITS)}."
                             f"{int(m.group(3).translate(_DEVA_DIGITS))}"))
    out = {}
    for k, (i, ref) in enumerate(heads):
        end = (heads[k + 1][0] - 1) if k + 1 < len(heads) else len(lines)
        out.setdefault(ref, (i, end))
    return out


def build_index(out: Path = INDEX_PATH) -> dict:
    lk = C.import_lookup()
    recs = json.loads(ASHT_JSON.read_text(encoding="utf-8"))["data"]
    clean = _lines(ASHT_CLEAN)
    if len(recs) != 3983 or len(clean) < len(recs):
        raise RuntimeError(f"Aṣṭādhyāyī sources changed shape: {len(recs)} records, {len(clean)} clean lines")
    kash = _lines(KASHIKA_CLEAN)
    skl = _lines(SK_WS)
    sk = _sk_paragraphs(skl)
    lskl = _lines(LSK)
    lsk = _lsk_spans(lskl)
    mb = _mb_spans(_lines(MB_WS))
    var: dict[str, list[str]] = {}
    for x in json.loads(VARTTIKA.read_text(encoding="utf-8"))["data"]:
        var.setdefault(x["sutra"], []).append(iast(x["vartika"]))
    index: dict[str, dict] = {}
    cov = {"kashika": 0, "sk": 0, "lsk": 0, "mahabhashya": 0}
    for idx, r in enumerate(recs):
        code = f"{r['a']}.{r['p']}.{r['n']}"
        e = {"sutra": code, "text": iast(clean[idx].strip()), "ashtadhyayi": f"{rel(ASHT_CLEAN)}:{idx + 1}",
             "type": r.get("type") or "", "kashika": None, "sk": None, "lsk": None, "mahabhashya": None,
             "varttikas": var.get(code, [])}
        span = lk.kashika_span(r["i"])
        if span and span.get("clean_start"):
            a, b = span["clean_start"], span["clean_end"]
            e["kashika"] = {"text": iast(_span_text(kash, a, b)), "locus": f"{rel(KASHIKA_CLEAN)}:{a}-{b}"}
            cov["kashika"] += 1
        n = int(r["skn"]) if str(r.get("skn", "")).isdigit() else None
        if n is not None and n in sk:
            a, b = sk[n]
            e["sk"] = {"number": n, "text": iast(_span_text(skl, a, b)), "locus": f"{rel(SK_WS)}:{a}-{b}"}
            cov["sk"] += 1
        if code in lsk:
            ln, a, b = lsk[code]
            txt = _span_text(lskl, a, b).replace("'''", "")
            e["lsk"] = {"number": ln, "text": iast(txt), "locus": f"{rel(LSK)}:{a}-{b}"}
            cov["lsk"] += 1
        if code in mb:
            a, b = mb[code]
            e["mahabhashya"] = f"{rel(MB_WS)}:{a}-{b}"
            cov["mahabhashya"] += 1
        index[code] = e
    meta = {"built_from": {k: rel(v) for k, v in (("ashtadhyayi_json", ASHT_JSON), ("ashtadhyayi", ASHT_CLEAN),
                                                   ("kashika", KASHIKA_CLEAN), ("sk", SK_WS), ("lsk", LSK),
                                                   ("mahabhashya", MB_WS))},
            "sutras": len(index), "coverage": cov}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"meta": meta, "sutras": index}, ensure_ascii=False), encoding="utf-8")
    _index.cache_clear()
    return meta


@lru_cache(maxsize=1)
def _index() -> dict[str, dict]:
    if not INDEX_PATH.is_file():
        build_index()
    return json.loads(INDEX_PATH.read_text(encoding="utf-8"))["sutras"]


def sutra(code: str) -> dict | None:
    if not re.fullmatch(r"[1-8]\.[1-4]\.\d{1,3}", code or ""):
        return None
    return _index().get(code)


# ---------------------------------------------------------------- meaning sūtras
# Rows the grammar study (study/grammar/REPORT.md §4–5) found missing from affix_meanings.json.
# `check` must occur in the sūtra's clean text (Devanāgarī), as in that file's own test.
EXTRA_MEANINGS = {
    ("krt", "śatṛ"): [{"sutra": "3.2.126", "artha": "lakṣaṇahetvoḥ kriyāyāḥ (sign or cause of an action)",
                      "check": "लक्षणहेत्वोः", "when": "prathamā"}],
    ("krt", "śānac"): [{"sutra": "3.2.126", "artha": "lakṣaṇahetvoḥ kriyāyāḥ (sign or cause of an action)",
                       "check": "लक्षणहेत्वोः", "when": "prathamā"}],
    ("krt", "tavya"): [{"sutra": "3.3.169", "artha": "arhe (worthy)", "check": "अर्हे"},
                       {"sutra": "3.3.172", "artha": "śaki liṅ ca (able)", "check": "शकि"}],
    ("krt", "tavyat"): [{"sutra": "3.3.169", "artha": "arhe (worthy)", "check": "अर्हे"},
                        {"sutra": "3.3.172", "artha": "śaki liṅ ca (able)", "check": "शकि"}],
    ("krt", "anīyar"): [{"sutra": "3.3.169", "artha": "arhe (worthy)", "check": "अर्हे"},
                        {"sutra": "3.3.172", "artha": "śaki liṅ ca (able)", "check": "शकि"}],
    ("krt", "yat"): [{"sutra": "3.3.172", "artha": "śaki liṅ ca (able)", "check": "शकि"}],
    ("krt", "ṇyat"): [{"sutra": "3.3.169", "artha": "arhe (worthy)", "check": "अर्हे"},
                      {"sutra": "3.3.172", "artha": "śaki liṅ ca (able)", "check": "शकि"}],
    ("krt", "kyap"): [{"sutra": "3.3.169", "artha": "arhe (worthy)", "check": "अर्हे"},
                      {"sutra": "3.3.172", "artha": "śaki liṅ ca (able)", "check": "शकि"}],
    ("prayoga", "karmakartari"): [{"sutra": "3.1.87", "artha": "karmavat karmaṇā tulyakriyaḥ (the agent treated as object)",
                                   "check": "कर्मवत्कर्मणा"}],
    ("taddhita", "tasil"): [{"sutra": "7.2.98", "artha": "pratyayottarapadayoś ca (tva/ma for yuṣmad/asmad of one, before an affix)",
                             "check": "प्रत्ययोत्तरपदयोश्च"}],
}

_KINDS = {"krt": "kṛt", "taddhita": "taddhita", "lakara": "lakāra", "prayoga": "prayoga", "sanadi": "sanādi",
          "vibhakti": "vibhakti", "case_uses": "case use"}


@lru_cache(maxsize=1)
def _affix_table() -> dict:
    return json.loads(AFFIX_MEANINGS.read_text(encoding="utf-8"))


def affix_meanings(kind: str, name: str | None, when: str | None = None) -> list[dict]:
    """Meaning sūtras of affix `name` of `kind` (krt, taddhita, lakara, prayoga, sanadi, vibhakti).
    `when` selects conditional extra rows (e.g. 'prathamā' for śatṛ by 3.2.126)."""
    if not name:
        return []
    rows = []
    for r in (_affix_table().get(kind) or {}).get(name, []):
        rows.append((r, "affix_meanings.json"))
    for r in EXTRA_MEANINGS.get((kind, name), []):
        if r.get("when") and r["when"] != when:
            continue
        rows.append((r, "grammar study"))
    out = []
    for r, ver in rows:
        s = sutra(r["sutra"]) or {}
        out.append({"affix": name, "kind": _KINDS.get(kind, kind), "sutra": r["sutra"], "artha": r.get("artha"),
                    "text": s.get("text"), "ashtadhyayi": s.get("ashtadhyayi"),
                    "kashika": s.get("kashika"), "verified": ver})
    return out


def check_extra_meanings() -> list[str]:
    """Each EXTRA_MEANINGS row's `check` token occurs in the clean Devanāgarī sūtra text."""
    clean = _lines(ASHT_CLEAN)
    recs = json.loads(ASHT_JSON.read_text(encoding="utf-8"))["data"]
    line = {f"{r['a']}.{r['p']}.{r['n']}": clean[i] for i, r in enumerate(recs)}
    bad = []
    for key, rows in EXTRA_MEANINGS.items():
        for r in rows:
            if r["check"].replace(" ", "") not in line.get(r["sutra"], "").replace(" ", ""):
                bad.append(f"{key} {r['sutra']}: {r['check']!r} not in {line.get(r['sutra'])!r}")
    return bad


def meaning_index_check(path: Path = PROTOTYPE_MEANING_INDEX) -> dict:
    """Prototype meaning_index.json against the verified table, per affix both name: precision =
    share of the prototype's sūtras the verified table also cites; recall = the converse."""
    if not path.is_file():
        return {"missing": str(path)}
    proto = json.loads(path.read_text(encoding="utf-8"))
    from indic_transliteration import sanscript as sc
    table = _affix_table()
    tp = fp = fn = 0
    per = {}
    for kind in ("krt", "taddhita", "lakara", "sanadi"):
        pk = {iast(sc.transliterate(k.replace("~", ""), sc.SLP1, sc.DEVANAGARI)): v for k, v in proto.get(kind, {}).items()}
        for name, rows in (table.get(kind) or {}).items():
            if name not in pk:
                continue
            got = {r["sutra"] for r in pk[name]}
            ref = {r["sutra"] for r in rows}
            a, b, c = len(got & ref), len(got - ref), len(ref - got)
            tp, fp, fn = tp + a, fp + b, fn + c
            per[f"{kind}:{name}"] = {"prototype": len(got), "verified": len(ref), "shared": a}
    return {"compared": len(per), "precision": round(tp / max(1, tp + fp), 3), "recall": round(tp / max(1, tp + fn), 3),
            "per_affix": per}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    s = sub.add_parser("sutra")
    s.add_argument("code")
    sub.add_parser("check-meaning-index")
    a = ap.parse_args()
    if a.cmd == "build":
        print(json.dumps(build_index(), ensure_ascii=False, indent=1))
    elif a.cmd == "sutra":
        print(json.dumps(sutra(a.code), ensure_ascii=False, indent=1))
    else:
        r = meaning_index_check()
        print(json.dumps({k: v for k, v in r.items() if k != "per_affix"}, ensure_ascii=False, indent=1))
