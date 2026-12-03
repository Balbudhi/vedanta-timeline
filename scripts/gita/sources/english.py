#!/usr/bin/env python3
"""English options for one sense: the source layer of stage 5 (pipeline spec §2.5, build step B5;
rulebook R1, R2, R6, R9; record "English options", spec §3).

The model never searches the English dictionaries itself. For each new sense it receives one record built
here by code: the candidate English words, each with the one definition that matches the sense and the
sense a reader hears first; the constructions (phrases and formations) that carry a compound or a
derived word; what was considered and rejected; and what no dictionary supplies. Per verse it receives
the repeated roots with English pairs that keep the echo.

    options(sense, k=6)          -> the English options record for one sense
    define_sense(word, text, pos=None) -> the matching definition, the modern first sense, a mishearing flag
    root_echoes(verse_words)     -> the repeated roots of a verse, with English pairs that keep the echo
    line_checks(line, sanskrit=None, repeats=None) -> line_score.check: measured facts and flags, no total

    PY scripts/gita/sources/english.py options SENSE.json        (a sense record, or a list of them)
    PY scripts/gita/sources/english.py define stay "that on which one leans for support" --pos noun
    PY scripts/gita/sources/english.py echoes VERSE_WORDS.json
    PY scripts/gita/sources/english.py build                     (every available input; writes BUILT)
PY is prakriya/tmp/english/benchenv/bin/python (wordfreq, lemminflect, pronouncing, spaCy, numpy, ollama).

------------------------------------------------------------------------------------------------ inputs
sense (dict; validate_sense() raises SenseError, a ValueError, on any violation):
    locus        "C.V#i" (verse and word index; "#i/mJ" for compound member J), required
    lemma        the Sanskrit lemma in IAST (NFC; no Devanāgarī), required
    form         the inflected form in IAST, optional
    description  the sense in plain English, as the meaning stage committed it, required
    senses       [{"words": "<2–6 plain English words>", "pos": noun|verb|adjective|adverb|participle}], ≥ 1
                 (closed classes — particle, pronoun, conjunction … — have no English word to find: SenseError)
    remembered   [str], words the model remembers; each is checked like every other candidate (≤ 8 used)
    image        the root image in English, optional;  root  the Sanskrit root in IAST, optional
    construction optional {"members": [formations member], "relation": formations relation,
                 "compound_type": str, "referent": English noun the word names ("moon" for śaśin)}
k: 1 ≤ k ≤ 12 candidates (int).

------------------------------------------------------------------------------------------------ output
options() -> {"sense": the validated input,
              "candidates": [{"word", "pos", "kind", "matches": {"text", "source", "locus"},
                              "hears_first": {"text", "source", "locus", "risk", "example"?},
                              "register", "zipf", "stress", "fit", "found_by"}],
              "constructions": [{"form", "with_referent", "kind", "pattern", "models", "collision",
                                 "ngram", "register", "score", "paraphrase", "why"}],
              "rejected": [{"word", "reason"}], "not_found": [{"query", "reason"}],
              "sources": {"shown", "hidden", "deduplicated"}, "seconds"}
    kind         a  an exact current word;  b  an uncommon but real word (Zipf < 3, a register-tagged sense,
                 or a sense a reader does not hear first: risk HIGH);  c  a phrase;  d  a formation
                 (rulebook R1.1–R1.4).
    fit          how well a definition fits the sense: ½ cosine with the description + ½ the best cosine with
                 a sense row read in the description's context (english_select.contexts), on the qwen3
                 embeddings english_select uses; a bad-register or technical-domain definition ('(nautical)')
                 the sense does not name costs 0.06 / 0.05.
    matches      the word's best-fitting definition in the sense's parts of speech, over every shown
                 dictionary, verbatim, with its `path:line` or `file#id` locus; the first sense instead when it
                 fits within PREFER_FIRST (a reader hears it, and it fits: 'radiant', "radiating light").
    hears_first  the word's first sense in the matched part of speech as a reader hears it now: a proper
                 sense that is the one thing the bare word names ('Moon': the Earth's moon), else
                 Wiktionary's first (its editors put the current main sense first; OEWN rows are in synset
                 order, not by frequency), else OEWN's, else Webster's. risk: none (it is the matched sense,
                 the same sense in other words, or fits nearly as well), HIGH (a common word, Zipf ≥ 3, whose
                 first sense fits worse by RISK_GAP and below RISK_ABS in itself), low otherwise. `example`:
                 that sense in OEWN with its usage example ("a lengthy hospital stay").
    register     the register tags of the matched sense only (never the headword's).
Invariants: options() is never emptier than english_select.select(): select()'s own list (called as the old
pipeline calls it) is the floor; it is annotated and filtered only for a stated cause, and when nothing else
survives its first word is shown. No candidate is in a bad register or the opposite of the sense; every
quoted text is verbatim from english.db with its locus; Moby is never shown; Roget appears only as category
names; a GCIDE row that repeats Webster 1913, and a WordNet 3.1 row that repeats OEWN (same synset offset or
same text), is dropped, as are stubs ('(Naut.)', 'pl.') and Wiktionary names other than the word's own
thing. Every remembered word or select() word that is not shown is in `rejected` or `not_found` with its
reason.
Failure: a malformed sense raises SenseError; a missing English index or embedding server raises
RuntimeError (no silent empty list); a word no dictionary has is listed in not_found with the reason.

The candidates, in this order (rules chosen on the 15 labelled words of the English study and on the dev
half of the labelled chapter-15 sample; the test half is held out):
1. Remembered words: a remembered word survives if any of its senses in the sense's parts of speech fits
   at FLOOR_FIT; a remembered phrase that is no headword but is made of attested words is shown as a phrase
   (kind c, no definition); "X by/with/to …" also offers X ('accompanied by' → accompanied).
2. select()'s own list, kept unless: a form of the sense's own word ('firing' for "fire"); a compound on it
   ('moonlight' for "moon"); under 15% of its Wiktionary senses in the sense's parts of speech ('remainder'
   for "remains"); a first sense a reader hears instead (risk HIGH: rulebook R6); a fit worse than the best
   by FLOOR_DELTA; or, when remembered words survive, a fit below the best of them by REM_EPS.
3. Words code found beyond select()'s list: english_select p ≥ FOUND_P with a fit ≥ min(FOUND_FIT, best −
   FOUND_REL), never below FOUND_FIT_MIN, or two or more Roget categories named by the sense's own words
   ('refuge', 'support' → #666 Refuge, #215 Support: mainstay) with fit ≥ ROGET_FIT; the same vetoes.
4. Fewer than MIN_SHOWN candidates: backfill from select()'s scored words (p ≥ BACKFILL_P) that pass the
   vetoes and the remembered-word bar.
At most 8 remembered words, then max(MIN_FOUND, k − remembered) of 2–3, then at most 2 Roget words of step 3
(not crowded out); a participle sense gets participles.

root_echoes(verse_words): verse_words = [{"i": int, "form": IAST, "root": IAST | None, "roots": [IAST]?,
"english": [str]?}], ≥ 1. Words sharing a root (√, homonym numbers and case ignored) form a group when at
least two distinct word indices share it. -> [{"root", "words": [{"i", "form"}], "pairs": [{"words",
"english", "shared"}]}]: each pair takes one English option from each of two words of the group that share
an English stem ("without remainder" … "remains": remain). Raises SenseError on malformed input.
"""
from __future__ import annotations

import functools
import json
import re
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRANSLATE = HERE.parent / "translate"
if str(HERE) in sys.path:            # run as a script: this file must not shadow translate/english.py
    sys.path.remove(str(HERE))
sys.path.insert(0, str(TRANSLATE))
import english_bench as B  # noqa: E402
import english_select as S  # noqa: E402
import formations as F  # noqa: E402

ROOT = HERE.parents[2]
BUILT = ROOT / "internal/gita_pipeline/sources/english"

# ---------------------------------------------------------------- constants (module docstring)
POS_ALLOWED = {"noun", "verb", "adjective", "adj", "adverb", "adv", "participle"}
CLOSED = {"particle", "pronoun", "conjunction", "preposition", "interjection", "indeclinable", "det", "determiner"}
SHOWN = ("wiktionary", "oewn2025", "webster1913", "gcide", "wordnet3.1")   # definitions shown
HIDDEN = ("moby",)                                                         # never shown
REGISTER = ("archaic", "obsolete", "rare", "literary", "poetic", "dated", "biblical", "formal", "uncommon",
            "historical", "figurative")
UNCOMMON = {"archaic", "obsolete", "rare", "literary", "poetic", "dated", "biblical", "uncommon"}
BAD = set(S.BAD)
POOL_P = 0.6       # english_select probability for a pool word to be checked at all
POOL_N = 30        # at most this many of them, best first
FOUND_P = 0.9      # a word code found (not remembered) is shown only at this english_select probability …
FOUND_FIT = 0.6    # … and this fit of its matched definition (Roget words in two named categories: ROGET_FIT),
FOUND_REL = 0.06   # … or a fit ≥ FOUND_FIT_MIN within FOUND_REL of the best pool fit (descriptions differ in scale)
FOUND_FIT_MIN = 0.5
ROGET_FIT = 0.55
MIN_FOUND = 2      # found words shown beside the remembered ones, at least (up to k in all)
FLOOR_FIT = 0.38   # a remembered word survives at this fit (0.45 lost 'yogis'-like words on chapter 15)
KEEP_TOP = 0       # english_select's first KEEP_TOP words are kept unvetoed (none: the final fallback keeps one)
FLOOR_DELTA = 0.12 # its other words are kept unless vetoed or fitting worse than the best by more than this
REM_EPS = 0.02     # … and, when remembered words survive, fit within this of the best of them
MIN_SHOWN = 2      # fewer shown: backfill from english_select's scored words (p ≥ BACKFILL_P) that pass the vetoes
BACKFILL_P = 0.45
RISK_GAP = 0.08    # first sense fits this much worse than the matched one …
RISK_ABS = 0.52    # … and fits the sense this badly in itself: a reader hears another word (risk HIGH)
PREFER_FIRST = 0.035  # the first sense within this of the best fit is the match (a reader hears it, and it fits)
SAME_SENSE = 0.86  # two definitions this close (cosine) are one sense
NOT_FOUND_FIT = 0.5
LOCUS = re.compile(r"^\d{1,2}\.\d{1,2}#\d{1,3}(?:/m\d{1,2})?$")
IAST_OK = re.compile(r"^[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ'’ -]+$")


class SenseError(ValueError):
    """A malformed input to this module."""


# ---------------------------------------------------------------- validation
def _nfc(x: str) -> str:
    return unicodedata.normalize("NFC", x).strip()


def _iast(x, field: str, required: bool = True) -> str | None:
    if x is None and not required:
        return None
    if not isinstance(x, str) or not x.strip():
        raise SenseError(f"{field}: a non-empty IAST string is required")
    v = _nfc(x).lower().lstrip("√").strip()
    if not IAST_OK.match(v):
        raise SenseError(f"{field}: {x!r} is not IAST (Devanāgarī, digits or other characters)")
    return v


def _text(x, field: str, required: bool = True) -> str | None:
    if x is None and not required:
        return None
    if not isinstance(x, str) or not x.strip():
        raise SenseError(f"{field}: a non-empty string is required")
    return re.sub(r"\s+", " ", _nfc(x))


def validate_sense(sense) -> dict:
    """The sense, checked and normalised (NFC, one script), or SenseError naming the first violation."""
    if not isinstance(sense, dict):
        raise SenseError(f"sense must be a dict, not {type(sense).__name__}")
    unknown = set(sense) - {"locus", "lemma", "form", "description", "senses", "remembered", "image", "root",
                            "construction"}
    if unknown:
        raise SenseError(f"unknown fields {sorted(unknown)}")
    locus = sense.get("locus")
    if not isinstance(locus, str) or not LOCUS.match(locus.strip()):
        raise SenseError(f"locus: {locus!r} is not C.V#i (or C.V#i/mJ)")
    rows = sense.get("senses")
    if not isinstance(rows, list) or not rows:
        raise SenseError("senses: a non-empty list of {words, pos} is required")
    senses = []
    for j, r in enumerate(rows):
        if not isinstance(r, dict) or set(r) - {"words", "pos", "heads"}:
            raise SenseError(f"senses[{j}]: a dict with words and pos is required")
        w = _text(r.get("words"), f"senses[{j}].words")
        pos = (r.get("pos") or "").strip().lower()
        if pos in CLOSED:
            raise SenseError(f"senses[{j}].pos: {pos!r} is a closed class; it has no English word to find")
        if pos not in POS_ALLOWED:
            raise SenseError(f"senses[{j}].pos: {pos!r} is not one of {sorted(POS_ALLOWED)}")
        senses.append({"words": w, "pos": {"adj": "adjective", "adv": "adverb"}.get(pos, pos)})
    rem = sense.get("remembered") or []
    if not isinstance(rem, list) or not all(isinstance(x, str) and x.strip() for x in rem):
        raise SenseError("remembered: a list of non-empty strings is required")
    out = {"locus": locus.strip(), "lemma": _iast(sense.get("lemma"), "lemma"),
           "form": _iast(sense.get("form"), "form", required=False),
           "description": _text(sense.get("description"), "description"), "senses": senses,
           "remembered": [_text(x, "remembered") for x in rem],
           "image": _text(sense.get("image"), "image", required=False),
           "root": _iast(sense.get("root"), "root", required=False), "construction": None}
    c = sense.get("construction")
    if c is not None:
        if not isinstance(c, dict) or not isinstance(c.get("members"), list) or not c["members"]:
            raise SenseError("construction: {members: [...], relation} is required")
        if c.get("relation") not in F.PATTERNS:
            raise SenseError(f"construction.relation: {c.get('relation')!r} is not one of {sorted(F.PATTERNS)}")
        for j, m in enumerate(c["members"]):
            if not isinstance(m, dict) or not isinstance(m.get("words", []), list):
                raise SenseError(f"construction.members[{j}]: a dict with stem and words is required")
            _iast(m.get("stem"), f"construction.members[{j}].stem")
        out["construction"] = {"members": c["members"], "relation": c["relation"],
                               "compound_type": c.get("compound_type"),
                               "referent": _text(c.get("referent"), "construction.referent", required=False)}
    return out


# ---------------------------------------------------------------- dictionary rows, de-duplicated
def _db() -> sqlite3.Connection:
    if not B.DB.exists():
        raise RuntimeError(f"English index {B.DB} is missing: build it with prakriya lookup.py english-build")
    return S._db()


def _norm_def(d: str) -> str:
    d = re.sub(r"\(e\.g\..*$|\s*;\s*\".*$", "", d or "")
    return re.sub(r"[^a-z ]", "", d.lower()).strip()


_ONOMASTIC = re.compile(r"surname|given name|place ?name|community|\btown|township|hamlet|village|\bcity\b|county|"
                        r"\briver\b|newspaper|station code|\bsura\b|dialect|language|^synonym of|personification|"
                        r"reified|abbreviation|initialism|acronym|brand|company|band\b|film|novel|album", re.I)
_STUB = re.compile(r"^\W*(?:\([A-Z][a-z.]*(?:\s[A-Za-z.]+)*\)|pl|sing|n|v|a)\W*$")
_SYNSET = re.compile(r"(?:oewn-|wordnet:3\.1:([nvars]):)(\d{8})(?:-([nvars]))?")
_ROGET = re.compile(r"^\[Roget #(\d+)\s*(?:\[[^\]]*\]\s*)?([^,\]]+),\s*([a-z.]+)\]")


@functools.lru_cache(maxsize=20000)
def entries(word: str) -> dict:
    """The word's dictionary rows as shown: {"rows": [...], "roget": ["#215 Support (n)", …],
    "deduplicated": {"gcide": n, "wordnet3.1": n, "stub": n}, "hidden": {"moby": n}}. Rows are dicts
    {id, hw, headword, pos, code, source, tags, definition, locus}, in source order then id."""
    w = word.strip().lower()
    rs = _db().execute("select id, hw, headword, pos, source, tags, definition, locus from defs where hw=? "
                       "order by id", (w,)).fetchall()
    rows, stats, hidden, roget = [], {"gcide": 0, "wordnet3.1": 0, "stub": 0}, {"moby": 0}, []
    proper = None             # the first Wiktionary proper sense that is the word's thing ('Moon': the Earth's moon)
    oewn_keys, oewn_text, web_text = set(), set(), []
    for r in rs:
        if r[4] == "oewn2025":
            m = _SYNSET.search(r[7] or "")
            if m:
                oewn_keys.add((m.group(2), m.group(3)))
            oewn_text.add(_norm_def(r[6]))
        elif r[4] == "webster1913":
            web_text.append(_norm_def(r[6]))
    for r in rs:
        rid, hw, head, pos, src, tags, d, loc = r
        if src in HIDDEN:
            hidden[src] += 1
            continue
        if src == "roget1911":
            m = _ROGET.match(d or "")
            if m:
                roget.append(f"#{m.group(1)} {m.group(2).strip()} ({m.group(3).rstrip('.')})")
            continue
        if src not in SHOWN:
            continue
        if pos == "name" and src == "wiktionary":
            if proper is None and d and not _ONOMASTIC.search(d):
                proper = {"id": rid, "hw": hw, "headword": head, "pos": "name", "code": S.N, "source": src,
                          "tags": tags or "", "definition": d, "locus": loc or ""}
            if proper is None or proper["id"] != rid:
                stats["stub"] += 1
            continue
        if not d or len(d.strip()) < 6 or _STUB.match(d) or B.FORM_OF.match(d) or pos == "name" \
                or "form-of" in (tags or ""):
            stats["stub"] += 1
            continue
        nd = _norm_def(d)
        if src == "wordnet3.1":
            m = _SYNSET.search(loc or "")
            if (m and (m.group(2), m.group(1)) in oewn_keys) or nd in oewn_text:
                stats["wordnet3.1"] += 1
                continue
        if src == "gcide" and nd and any(x.startswith(nd[:60]) or nd.startswith(x[:60]) for x in web_text if x):
            stats["gcide"] += 1
            continue
        rows.append({"id": rid, "hw": hw, "headword": head, "pos": pos or "", "code": S.pos_code(pos),
                     "source": src, "tags": tags or "", "definition": d, "locus": loc or ""})
    if proper is not None:    # the bare word evokes the one thing first ('moon', 'sun'): it leads the noun rows
        rows.insert(0, proper)
    return {"rows": rows, "roget": list(dict.fromkeys(roget)), "deduplicated": stats, "hidden": hidden}


def _lemma_entries(word: str) -> tuple[str, dict]:
    """The word's own rows, else its lemma's (a regular inflection: 'remains' → remain)."""
    e = entries(word)
    if e["rows"]:
        return word.lower(), e
    for lem in S.lemmas_of(word.lower()):
        if S.regular_form(word.lower(), lem):
            e2 = entries(lem)
            if e2["rows"]:
                return lem, e2
    return word.lower(), e


# ---------------------------------------------------------------- vectors
@functools.lru_cache(maxsize=1)
def _did_index() -> dict[int, int]:
    return {int(d): i for i, d in enumerate(S._meta()["did"])}


def _vectors(rows: list[dict], embed_missing: bool = True):
    """Unit vectors for rows: the semantic index's when it has the row, else embedded like the index's
    documents ("hw (pos): definition"), cached. Rows with no vector (embed_missing False) get None."""
    import numpy as np
    m, idx = S._meta(), _did_index()
    out: list = [None] * len(rows)
    todo = []
    for k, r in enumerate(rows):
        i = idx.get(r["id"])
        if i is not None:
            out[k] = m["mat"][i]
        elif embed_missing:
            todo.append(k)
    if todo:
        vecs = S._embed([f"{rows[k]['hw']} ({rows[k]['pos']}): {rows[k]['definition'][:300]}" for k in todo], query=False)
        for k, v in zip(todo, vecs):
            out[k] = v
    return [None if v is None else np.asarray(v, dtype=np.float32) for v in out]


# ---------------------------------------------------------------- define_sense
def _codes(pos: str | None) -> frozenset | None:
    if not pos:
        return None
    p = pos.lower()
    if p not in POS_ALLOWED:
        raise SenseError(f"pos: {pos!r} is not one of {sorted(POS_ALLOWED)}")
    return frozenset(S.SENSE_POS[{"adjective": "adj", "adverb": "adv"}.get(p, p)])


def _first(rows: list[dict], code: int) -> dict | None:
    """The sense a reader hears first in this part of speech (module docstring)."""
    for src in ("wiktionary", "oewn2025", "webster1913", "gcide", "wordnet3.1"):
        for r in rows:
            if r["source"] == src and r["code"] == code:
                return r
    return None


def _tags(r: dict) -> list[str]:
    return [t for t in REGISTER if t in set((r["tags"] or "").split(","))]


def _quote(r: dict) -> dict:
    return {"text": r["definition"], "source": r["source"], "locus": r["locus"]}


class _Q:
    """The sense's query vectors: the description, and each sense row blended with the description
    (english_select.contexts), so a one-word row such as "support" is read in the sense's context."""

    def __init__(self, s: dict):
        import numpy as np
        texts = [s["description"]] + [r["words"] for r in s["senses"]]
        self.text = " ".join(texts)
        v = S._embed(texts, query=True)
        self.desc = v[0]
        self.rows = S.contexts(v[1:], v[:1])
        self.np = np

    def fit(self, vec) -> float:
        """0.5 · fit to the description + 0.5 · best fit to a sense row in context."""
        return 0.5 * float(vec @ self.desc) + 0.5 * float((self.rows @ vec).max())


_TECH = re.compile(r"^\((?:[A-Z][a-z]+\.\s*)+\)|^\((?:Naut|Law|Med|Bot|Zool|Chem|Mech|Engin|Arch|Mil|Math|Mus|Physics)\b")


def _technical(r: dict, Q: "_Q") -> bool:
    """The definition opens with a domain label ('(nautical) brace …', Webster '(Naut.)') that the sense
    itself does not name."""
    m = S.DOMAIN.match(r["definition"]) or _TECH.match(r["definition"])
    return bool(m) and m.group(0).strip("() .").lower()[:5] not in Q.text.lower()


def _score_rows(word: str, Q: _Q, codes: frozenset | None, embed_missing: bool = True) -> dict | None:
    """The best-fitting row of `word` for the sense (_Q.fit; a bad register or a technical domain the sense
    does not name costs), its fit, the first sense a reader hears, the risk and an OEWN example of it."""
    hw, e = _lemma_entries(word)
    rows = e["rows"]
    if not rows:
        return None
    pool = [r for r in rows if codes is None or r["code"] in codes]
    if not pool:
        return {"hw": hw, "entries": e, "best": None, "pos_mismatch": True}
    vecs = _vectors(pool, embed_missing)
    have = [(r, v) for r, v in zip(pool, vecs) if v is not None]
    if not have:
        return None
    fits = [Q.fit(v) - (0.06 if set(r["tags"].split(",")) & BAD else 0.0) - (0.05 if _technical(r, Q) else 0.0)
            for r, v in have]
    k = max(range(len(have)), key=lambda i: fits[i])
    best, bvec = have[k]
    fit = Q.fit(bvec)
    first = _first(rows, best["code"])
    risk, example, ffit = "none", None, None
    if first is not None and first["id"] != best["id"]:
        fv = _vectors([first])[0]
        ffit = Q.fit(fv)
        if ffit >= fit - PREFER_FIRST and not set(first["tags"].split(",")) & BAD:
            best, bvec, fit = first, fv, ffit       # 'radiant': "radiating light", not "beaming with vivacity"
        elif float(fv @ bvec) < SAME_SENSE and ffit < fit - 0.03:
            z = B.profile(hw)["zipf"] if " " not in hw else 0.0
            risk = "HIGH" if (z >= 3.0 and ffit <= fit - RISK_GAP and ffit < RISK_ABS) else "low"
        if risk != "none":
            oe = [r for r in rows if r["source"] == "oewn2025" and r["code"] == first["code"] and "(e.g." in r["definition"]]
            if oe:
                ov = _vectors(oe)
                j = max(range(len(oe)), key=lambda i: float(ov[i] @ fv))
                if float(ov[j] @ fv) >= 0.7:
                    example = _quote(oe[j])
    return {"hw": hw, "entries": e, "best": best, "fit": fit, "first": first, "risk": risk, "example": example,
            "pos_mismatch": False, "bad": bool(set(best["tags"].split(",")) & BAD), "first_fit": ffit}


def define_sense(word: str, sense_text: str, pos: str | None = None) -> dict:
    """The definition of `word` that matches `sense_text`, the sense a reader hears first, and the risk
    that the reader hears that one instead (module docstring). -> {"word", "sense", "pos", "attested",
    "via", "matches", "fit", "hears_first", "register", "roget", "deduplicated", "hidden", "senses_shown"}.
    `attested` False (and matches None) when no shown dictionary has the word or its lemma; matches None
    with `pos_mismatch` when it has no sense in that part of speech."""
    w = _text(word, "word")
    t = _text(sense_text, "sense_text")
    codes = _codes(pos)
    m = _score_rows(w, _Q({"description": t, "senses": [{"words": t}]}), codes)
    base = {"word": w, "sense": t, "pos": pos, "attested": False, "via": None, "matches": None, "fit": None,
            "hears_first": None, "register": [], "roget": [], "deduplicated": {}, "hidden": {}, "senses_shown": 0}
    if m is None:
        return base
    e = m["entries"]
    base.update(attested=True, via=None if m["hw"] == w.lower() else m["hw"], roget=e["roget"],
                deduplicated=e["deduplicated"], hidden=e["hidden"], senses_shown=len(e["rows"]))
    if m["pos_mismatch"]:
        base["pos_mismatch"] = True
        return base
    hf = _quote(m["first"]) | {"risk": m["risk"]} if m["first"] else None
    if hf and m["example"]:
        hf["example"] = m["example"]
    base.update(matches=_quote(m["best"]) | {"pos": m["best"]["pos"]}, fit=round(m["fit"], 3), hears_first=hf,
                register=_tags(m["best"]))
    return base


# ---------------------------------------------------------------- options
def _roget_members(s: dict, limit: int = 60) -> dict[str, list[str]]:
    """Words of the Roget categories named by the sense's own one-word rows ('refuge' → #666 Refuge,
    'support' → #215 Support), with the categories that hold them; words in two or more first."""
    names = set()
    for r in s["senses"]:
        w = r["words"].lower()
        if re.fullmatch(r"[a-z]+", w):
            names.add(w)
            names.update(S.lemmas_of(w))
    if not names:
        return {}
    cats: dict[str, set[str]] = {}
    for (d,) in _db().execute("select definition from defs where source='roget1911'"
                                " and lower(hw) in (%s)" % ",".join("?" * len(names)), sorted(names)):
        m = _ROGET.match(d or "")
        if not m or m.group(2).strip().lower() not in names:
            continue
        cat = f"#{m.group(1)} {m.group(2).strip()}"
        for (x,) in _db().execute("select distinct lower(hw) from defs where source='roget1911' and definition like ?",
                                  (f"[Roget #{m.group(1)} %",)):        # every row's own headword is a member
            if re.fullmatch(r"[a-z][a-z' -]*[a-z]", x or "") and len(x) < 30:
                cats.setdefault(x, set()).add(cat)
    ranked = sorted(cats.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return {w: sorted(c) for w, c in ranked[:limit]}


@functools.lru_cache(maxsize=20000)
def _chiefly(word: str, codes: frozenset, share: float = 0.15) -> bool:
    """At least `share` of the word's Wiktionary senses are in the sense's parts of speech ('remainder' is a
    verb in 1 of 7: not offered for "remains"); a word Wiktionary lacks passes."""
    rows = _db().execute("select pos from defs where hw=? and source='wiktionary' and pos != 'name'",
                         (word.lower(),)).fetchall()
    if not rows:
        return True
    return sum(S.pos_code(r[0]) in codes for r in rows) / len(rows) >= share


def _participle(word: str, sense_words: str) -> str:
    """A bare verb in the participle the sense asks for: present for "-ing …" senses, else past
    ('cease' → 'ceased' for "having ceased"; 'leave off' → 'left off'). A form already inflected is kept."""
    from lemminflect import getInflection, getLemma
    head, _, rest = word.partition(" ")
    if head not in getLemma(head, upos="VERB"):
        return word
    tag = "VBG" if re.match(r"^\s*(?!having\b)\w+ing\b", sense_words) else "VBN"
    inf = getInflection(head, tag=tag)
    return (inf[0] + (" " + rest if rest else "")) if inf else word


def _kind(word: str, sc: dict, z: float) -> str:
    if " " in word:
        return "c"
    tags = set(_tags(sc["best"]))
    return "b" if z < 3.0 or tags & UNCOMMON or sc["risk"] == "HIGH" else "a"


def options(sense: dict, k: int = 6) -> dict:
    """The English options record for one sense (module docstring)."""
    if not isinstance(k, int) or isinstance(k, bool) or not 1 <= k <= 12:
        raise SenseError(f"k: {k!r} is not an integer in 1..12")
    s = validate_sense(sense)
    t0 = time.time()
    Q = _Q(s)
    sel_in = {"senses": [{"words": r["words"], "pos": r["pos"]} for r in s["senses"]], "image": s["image"],
              "remembered": s["remembered"]}
    floor = [r["word"] for r in S.select(sel_in, s["root"], k=k)]   # the old list: options() never loses it
    scored = S.select(sel_in, s["root"], k=k, debug=True)
    codes = frozenset().union(*[_codes(r["pos"]) for r in s["senses"]])
    remembered = S._remembered(sel_in)
    by_word = {r["word"]: r for r in scored}
    pool: dict[str, dict] = {}
    for r in scored:
        if r["p"] >= POOL_P and len([w for w in pool if "select" in pool[w]]) < POOL_N:
            pool.setdefault(r["word"], {})["select"] = r
    for rank, w in enumerate(floor):
        pool.setdefault(w, {})["floor"] = rank
        if w in by_word:
            pool[w].setdefault("select", by_word[w])
    for w in list(remembered):
        m = re.fullmatch(r"([a-z][a-z' -]*?)\s+(?:by|with|to|in|on|of|from|for|into|upon)", w)
        if m and m.group(1) not in remembered:          # 'accompanied by': the word is 'accompanied'
            remembered.append(m.group(1))
    for w in remembered:
        pool.setdefault(w, {})["remembered"] = True
        if w in by_word:
            pool[w].setdefault("select", by_word[w])
    for w, cats in _roget_members(s).items():
        if len(cats) >= 2 or w in pool:
            pool.setdefault(w, {})["roget"] = cats
    own = {r["words"].lower() for r in s["senses"] if re.fullmatch(r"[a-z-]+", r["words"].lower())}
    scores = {w: _score_rows(w, Q, codes, embed_missing=bool(info.get("remembered") or info.get("select")))
              for w, info in pool.items()}
    top = max((x["fit"] for w, x in scores.items() if x and not x["pos_mismatch"]
               and ("floor" in pool[w] or (pool[w].get("select") or {}).get("p", 0) >= FOUND_P)), default=FOUND_FIT)
    fit_bar = max(FOUND_FIT_MIN, min(FOUND_FIT, top - FOUND_REL))

    def veto(w: str, sc: dict) -> str | None:
        """Why a word code proposes (not the model) is set aside: a form of the sense's own word, rarely in
        this part of speech, or misheard (rulebook R6)."""
        if w not in own and own & set(S.lemmas_of(w)):
            return "a form of the sense's own word"
        if any(o != w and len(o) >= 3 and re.fullmatch(rf"{re.escape(o)}[a-z]{{3,}}|[a-z]{{3,}}{re.escape(o)}", w)
               for o in own):
            return "a compound on the sense's own word names another thing ('moonlight' for \"moon\")"
        if " " not in w and not _chiefly(w, codes):
            return f"rarely a {S.POS_NAME.get(sc['best']['code'])} (its matched sense: \"{sc['best']['definition'][:70]}\")"
        if sc["risk"] == "HIGH":
            return (f"a reader hears \"{sc['first']['definition'][:70]}\" first (rulebook R6); matched: "
                    f"\"{sc['best']['definition'][:60]}\"")
        return None

    rejected, not_found, rem_ok, kept, found = [], [], [], [], []
    rem_fits = [x["fit"] for w, x in scores.items() if pool[w].get("remembered") and x and not x["pos_mismatch"]
                and not x["bad"] and x["fit"] >= FLOOR_FIT]
    rem_bar = max(rem_fits) - REM_EPS if rem_fits else None   # floor words must fit about as well as the model's
    for w, info in pool.items():
        sel, sc = info.get("select") or {}, scores[w]
        if sel.get("_antonym") and not info.get("remembered"):
            continue
        if sel.get("_antonym"):
            rejected.append({"word": w, "reason": "the opposite of the sense"})
            continue
        if sc is None:
            if info.get("remembered") and " " in w and all(entries(t)["rows"] or S.lemmas_of(t)
                                                          for t in re.findall(r"[a-z]+", w) if t not in _ENG_STOP):
                rem_ok.append((0.0, w, info, None))      # the model's own phrase, of attested words (kind c)
            elif info.get("remembered"):
                not_found.append({"query": w, "reason": "in no shown dictionary (english.db: Wiktionary, OEWN, "
                                                        "Webster 1913, GCIDE, WordNet 3.1)"})
            continue
        if sc["pos_mismatch"] or sc["bad"]:
            if info.get("remembered") or "floor" in info:
                rejected.append({"word": w, "reason": "no sense in the part of speech asked for" if sc["pos_mismatch"]
                                 else f"bad register: {sc['best']['tags']}"})
            continue
        fit = sc["fit"]
        why = f"its closest sense fits at {fit:.2f}: \"{sc['best']['definition'][:90]}\""
        if info.get("remembered"):              # the recall floor: it survives if any of its senses fits
            if fit >= FLOOR_FIT:
                rem_ok.append((fit, w, info, sc))
            else:
                rejected.append({"word": w, "reason": why + f" (floor {FLOOR_FIT})"})
            continue
        if "floor" in info:                     # english_select's own list: kept, annotated, filtered only by cause
            v = veto(w, sc) if info["floor"] >= KEEP_TOP else None
            if v is None and info["floor"] >= KEEP_TOP and fit < top - FLOOR_DELTA:
                v = why + f" (the best fits at {top:.2f})"
            if v is None and rem_bar is not None and fit < rem_bar:
                v = why + f" (below the model's own words, best {rem_bar + REM_EPS:.2f})"
            if v:
                rejected.append({"word": w, "reason": "english_select's word, set aside: " + v})
            else:
                kept.append((-info["floor"], w, info, sc))
            continue
        strong = (sel.get("p", 0) >= FOUND_P and fit >= fit_bar) or \
            (len(info.get("roget", [])) >= 2 and fit >= ROGET_FIT)
        v = veto(w, sc) if strong else None
        if strong and v:
            rejected.append({"word": w, "reason": v})
        elif strong:
            found.append((sel.get("p", FOUND_P) + fit, w, info, sc))
    shown, seen = [], set()
    # a word in two Roget categories the sense itself names ('mainstay': Support and Refuge) is not crowded out
    roget2 = [c for c in found if len(c[2].get("roget", [])) >= 2 and "select" not in c[2]]
    found = [c for c in found if c not in roget2]
    for group, cap in ((sorted(rem_ok, key=lambda c: -c[0]), 8),
                       (sorted(kept, key=lambda c: -c[0]) + sorted(found, key=lambda c: -c[0]),
                        max(MIN_FOUND, k - len(rem_ok))),
                       (sorted(roget2, key=lambda c: -c[0]), 2)):
        n = 0
        for c in group:
            key = S._lemma_key(c[1])
            if key in seen or n >= cap:
                continue
            seen.add(key)
            shown.append((c[3]["fit"] if c[3] else None,) + c[1:])
            n += 1
    # backfill: fewer than MIN_SHOWN words — the next of english_select's scored words that pass the vetoes
    for r in scored:
        if len(shown) >= MIN_SHOWN or r["p"] < BACKFILL_P:
            break
        w = r["word"]
        if S._lemma_key(w) in seen or r.get("_antonym") or not re.fullmatch(r"[a-z][a-z' -]*[a-z]", w):
            continue
        sc = scores.get(w) or _score_rows(w, Q, codes)
        if sc is None or sc["pos_mismatch"] or sc["bad"] or veto(w, sc) or sc["fit"] < FOUND_FIT_MIN \
                or (rem_bar is not None and sc["fit"] < rem_bar):
            continue
        seen.add(S._lemma_key(w))
        shown.append((sc["fit"], w, {"select": r, "backfill": True}, sc))
    if not shown and floor:                    # never emptier than english_select: its first word, annotated
        w = floor[0]
        shown.append((scores[w]["fit"] if scores.get(w) and scores[w].get("best") else None, w, pool[w],
                      scores[w] if scores.get(w) and scores[w].get("best") else None))
    part = next((r for r in s["senses"] if r["pos"] == "participle"), None)
    if part:              # a verb shown for a participle sense is given as the participle ('cease' → 'ceased')
        shown = [(f, _participle(w, part["words"]) if sc and sc["best"]["code"] == S.V else w, i, sc)
                 for f, w, i, sc in shown]
    out = []
    for fit, w, info, sc in shown:
        z = B.profile(w)["zipf"]
        if sc is None:                          # a remembered phrase that is no headword
            out.append({"word": w, "pos": "phrase", "kind": "c", "matches": None, "hears_first": None, "register": [],
                        "zipf": z, "stress": B.profile(w)["stress"], "fit": None, "found_by": "remembered",
                        "note": "the model's phrase: not a dictionary headword; its words are"})
            continue
        hf = (_quote(sc["first"]) | {"risk": sc["risk"]}) if sc["first"] else None
        if hf and sc["example"]:
            hf["example"] = sc["example"]
        out.append({"word": w, "pos": S.POS_NAME.get(sc["best"]["code"], "other"), "kind": _kind(w, sc, z),
                    "matches": _quote(sc["best"]), "hears_first": hf, "register": _tags(sc["best"]),
                    "zipf": z, "stress": B.profile(w)["stress"], "fit": round(fit, 3),
                    "found_by": "remembered" if info.get("remembered") else "english_select" if "floor" in info
                    else "backfill" if info.get("backfill") else "roget" if "select" not in info else "meaning"})
    # a sense row no shown word fits: the constructions or the model must supply it
    for j, r in enumerate(s["senses"]):
        best = 0.0
        for fit, w, info, sc in shown:
            if sc is None:
                continue
            v = _vectors([sc["best"]])[0]
            best = max(best, float(Q.rows[j] @ v))
        if best < NOT_FOUND_FIT:
            not_found.append({"query": r["words"], "reason": f"no shown word's sense fits it (best {best:.2f})"})
    cons = _constructions(s)
    rem_set = set(remembered)
    rejected = [r for r in rejected if r["word"] in rem_set] + [r for r in rejected if r["word"] not in rem_set][:8]
    return {"sense": s, "candidates": out, "constructions": cons, "rejected": rejected, "not_found": not_found,
            "sources": {"shown": list(SHOWN), "hidden": list(HIDDEN), "roget": "category names only",
                        "deduplicated": "GCIDE against Webster 1913; WordNet 3.1 against OEWN"},
            "seconds": round(time.time() - t0, 2)}


def _constructions(s: dict, k: int = 6) -> list[dict]:
    c = s["construction"]
    if not c:
        return []
    out = []
    for e in F.formations(c["members"], c["relation"], k, c.get("compound_type"), c.get("referent")):
        kind = {"formation": "d", "phrase": "c"}.get(e["kind"]) or ("b" if B.profile(e["form"])["zipf"] < 3.0 else "a")
        out.append({"form": e["form"], "with_referent": e.get("with_referent"), "kind": kind, "pattern": e["pattern"],
                    "models": e["models"], "collision": e["collision"], "ngram": e.get("ngram"),
                    "register": e.get("register"), "score": e["score"], "paraphrase": e.get("paraphrase"),
                    "why": e["why"]})
    return out


# ---------------------------------------------------------------- root echoes (rulebook R9, L5)
_ENG_STOP = {"the", "a", "an", "of", "to", "in", "on", "by", "with", "from", "for", "and", "or", "not", "no", "without",
             "free", "is", "be", "are", "was", "being", "been", "it", "its", "as", "at", "that", "which", "who"}


def _english_stems(phrase: str) -> set[str]:
    """Porter stems of a phrase's content words, a negative prefix or -less stripped ('without remainder'
    → remaind; 'remains' → remain; 'unknowing' → know)."""
    from english import porter            # translate/english.py
    out = set()
    for t in re.findall(r"[a-z]+", phrase.lower()):
        if t in _ENG_STOP or len(t) < 3:
            continue
        for pre in ("un", "non", "in", "im"):
            if t.startswith(pre) and len(t) - len(pre) >= 4 and S._known(t[len(pre):]):
                t = t[len(pre):]
                break
        if t.endswith("less") and len(t) > 6:
            t = t[:-4]
        out.add(porter(t))
    return out


def _shared_stem(a: str, b: str) -> str | None:
    """A stem the two English options share: equal Porter stems, or a common beginning of at least four
    letters that is all of the shorter stem but at most its last letter ('remain'/'remaind',
    'known'/'knowledg' → know)."""
    for x in _english_stems(a):
        for y in _english_stems(b):
            n = 0
            for c1, c2 in zip(x, y):
                if c1 != c2:
                    break
                n += 1
            if x == y or (n >= 4 and n >= min(len(x), len(y)) - 1):
                return x[:n]
    return None


def _root_key(r: str) -> str:
    """'√śiṣ 7' / 'śiṣ' / 'Śiṣ' → 'śiṣ' (homonym numbers and gaṇa names dropped)."""
    return _nfc(r).lower().lstrip("√").split()[0]


def validate_verse_words(verse_words) -> list[dict]:
    if not isinstance(verse_words, list) or not verse_words:
        raise SenseError("verse_words: a non-empty list of {i, form, root|roots, english?} is required")
    out = []
    for j, w in enumerate(verse_words):
        if not isinstance(w, dict) or not isinstance(w.get("i"), int) or isinstance(w.get("i"), bool) or w["i"] < 0:
            raise SenseError(f"verse_words[{j}]: a dict with a non-negative int 'i' is required")
        form = _iast(w.get("form"), f"verse_words[{j}].form")
        roots = list(w.get("roots") or [])
        if w.get("root"):
            roots.insert(0, w["root"])
        if not all(isinstance(r, str) and r.strip() for r in roots):
            raise SenseError(f"verse_words[{j}]: roots must be non-empty strings")
        keys = sorted({_root_key(_iast(r.split()[0], f"verse_words[{j}].root")) for r in roots})
        eng = w.get("english") or []
        if not isinstance(eng, list) or not all(isinstance(e, str) and e.strip() for e in eng):
            raise SenseError(f"verse_words[{j}].english: a list of non-empty strings is required")
        out.append({"i": w["i"], "form": form, "roots": keys, "english": [_text(e, "english") for e in eng]})
    return out


def root_echoes(verse_words: list[dict], max_pairs: int = 5) -> list[dict]:
    """The verse's repeated roots with English pairs that keep the echo (module docstring), groups in the
    order of their first word; pairs best first (the earliest options of each word)."""
    words = validate_verse_words(verse_words)
    by_root: dict[str, list[dict]] = {}
    for w in words:
        for r in w["roots"]:
            if not any(x["i"] == w["i"] for x in by_root.get(r, [])):
                by_root.setdefault(r, []).append(w)
    groups = []
    for root, ws in by_root.items():
        if len({w["i"] for w in ws}) < 2:
            continue
        ws = sorted(ws, key=lambda w: w["i"])
        pairs = []
        for a_i in range(len(ws)):
            for b_i in range(a_i + 1, len(ws)):
                a, b = ws[a_i], ws[b_i]
                for ra, ea in enumerate(a["english"]):
                    for rb, eb in enumerate(b["english"]):
                        st = _shared_stem(ea, eb)
                        if st:
                            pairs.append((ra + rb, {"words": [a["form"], b["form"]], "english": [ea, eb], "shared": st}))
        pairs.sort(key=lambda x: x[0])
        seen, best = set(), []
        for _r, p in pairs:
            key = (tuple(p["words"]), p["shared"], p["english"][0])
            if key not in seen:
                seen.add(key)
                best.append(p)
        groups.append({"root": root, "words": [{"i": w["i"], "form": w["form"]} for w in ws],
                       "pairs": best[:max_pairs],
                       "note": None if any(w["english"] for w in ws) else "no English options supplied"})
    groups.sort(key=lambda g: g["words"][0]["i"])
    return groups


# ---------------------------------------------------------------- line checks
def line_checks(line: str, sanskrit: str | None = None, repeats: list[list[str]] | None = None) -> dict:
    """line_score.check: the line's measured facts and flags, without the ranking total (spec §2.5)."""
    import line_score
    return line_score.check(line, sanskrit, repeats)


# ---------------------------------------------------------------- build: every available input
GOLD = HERE / "tests/data/english_gold.json"
EVAL = ROOT / "internal/gita_pipeline/eval/ch15v5_sample.json"
PACKETS = ROOT / "internal/gita_pipeline/packets/verses"
CH7 = ROOT / "internal/gita_pipeline/experiments/ch7"
VIDYUT_PY = Path.home() / "Dev/prakriya/tmp/vidyut-venv/bin/python"
KIT = Path.home() / "Dev/prakriya/scripts/gita_kit"
# Roots of every content word of the 700 verses, from the verse packets' unchecked analyses (B1 has not yet
# built the checked analysis): a tiṅanta or kṛdanta root as given; for a nominal stem, compound member or
# indeclinable without one, the kṛdanta roots Vidyut's kosha gives for the stem, after removing a final
# -tas (tasil) and, failing that, a privative a-/an- (aśeṣatas → aśeṣa → śeṣa → √śiṣ). Analyses that agree
# with a commentator's gloss are used when any do. Runs in the Vidyut venv.
ROOTS_CODE = r"""
import json, re, sys, glob, os
sys.path.insert(0, sys.argv[1])
import grammar as G
out = {}
memo = {}
def stem_roots(stem):
    if stem in memo: return memo[stem]
    tries = [stem]
    if stem.endswith("tas"): tries.append(stem[:-3])
    for t in list(tries):
        if t.startswith("an") and len(t) > 4: tries.append(t[2:])
        elif t.startswith("a") and len(t) > 3: tries.append(t[1:])
    roots = []
    for t in tries:
        try:
            recs = G.stem_analyses(G.to_slp1(t))
        except Exception:
            recs = ()
        roots = sorted({r["dhatu"]["root"] for r in recs if r.get("kind") == "krdanta" and r.get("dhatu")})
        if roots: break
    memo[stem] = roots
    return roots
for f in sorted(glob.glob(os.path.join(sys.argv[2], "*.json"))):
    d = json.load(open(f))
    toks = d["split_candidates"][0]["tokens"] if d.get("split_candidates") else []
    words = []
    for i, form in enumerate(toks):
        an = (d["forms"].get(form) or {}).get("analyses") or []
        good = [a for a in an if a.get("agrees_with_gloss")] or an
        if not good or all(a.get("word_class") != "content" for a in good):
            continue
        roots, via = set(), set()
        for a in good:
            if a.get("root"):
                roots.add(a["root"].lstrip("√").split()[0]); via.add("analysis")
            else:
                for st in (a.get("members") or [a.get("stem")]):
                    if st:
                        r = stem_roots(st)
                        roots.update(r)
                        if r: via.add("stem")
        words.append({"i": i, "form": form, "roots": sorted(roots), "via": sorted(via)})
    out[d["locus"]] = words
json.dump(out, sys.stdout, ensure_ascii=False)
"""


# Indeclinables and pronominal forms the unchecked packet analyses give a root ('ca' as √ci): never echo words.
STOP_FORMS = set("""ca eva hi tu api vā na iti iva atha tathā yathā tadā yadā ha sma vai nu khalu kim kiṃ ced cet
yadi tatra yatra atra iha sarvaḥ sarvam sarve mā mām me mayā mayi aham tvam te tvām tava vaḥ naḥ saḥ sā tat tad
tam tān tena tasya tasmāt tasmin yaḥ yat yad yam yena yasya yasmāt yasmin idam ayam imam anena asya asmin
etat etad eṣaḥ ete etam enam katham kutaḥ kva punaḥ bhūyaḥ""".split())


def verse_roots(cache: Path) -> dict:
    """{locus: [{i, form, roots, via}]} for the 700 verses (ROOTS_CODE), cached at `cache`."""
    import subprocess
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    if not VIDYUT_PY.exists():
        raise RuntimeError(f"Vidyut venv {VIDYUT_PY} is missing")
    r = subprocess.run([str(VIDYUT_PY), "-c", ROOTS_CODE, str(KIT), str(PACKETS)], capture_output=True, text=True,
                       timeout=3600)
    if r.returncode:
        raise RuntimeError("root resolution failed: " + r.stderr[-800:])
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(r.stdout, encoding="utf-8")
    return json.loads(r.stdout)


def _gold_sense(g: dict, remembered: bool) -> dict:
    out = {k: g[k] for k in ("locus", "lemma", "form", "senses", "root", "image", "description", "construction")
           if k in g}
    out["remembered"] = g["remembered"] if remembered else []
    return out


def gold_metrics(results: dict, gold: dict) -> dict:
    """Junk among the shown candidates of the labelled words: a word labelled junk, or shown with a
    definition its wrong_sense pattern names. Unlabelled words are listed, not counted as either."""
    shown = junk = 0
    unlabelled, junk_words, hits = [], [], 0
    for name, rec in results.items():
        g = gold[name]
        acc, jk, ws = {x.lower() for x in g["accept"]}, {x.lower() for x in g["junk"]}, g.get("wrong_sense", {})
        found = False
        for c in rec["candidates"]:
            w = c["word"].lower()
            shown += 1
            bad = w in jk or (w in ws and re.search(ws[w], c["matches"]["text"], re.I))
            if bad:
                junk += 1
                junk_words.append(f"{name}:{w}")
            elif w not in acc:
                unlabelled.append(f"{name}:{w}")
            else:
                found = True
        hits += found
    return {"shown": shown, "junk": junk, "junk_rate": round(junk / shown, 3) if shown else 0.0,
            "junk_words": junk_words, "unlabelled": unlabelled, "words_with_a_right_word": hits, "words": len(results)}


CH15_LABELS = HERE / "tests/data/ch15_labels_b5.json"


def ch15_metrics(out: Path | None = None) -> dict:
    """options() and the old english_select.select() on every content item of the labelled chapter-15 sample,
    per half of eval_candidates.split_of (dev: used to tune this module; test: held out), judged by the
    sample's labels plus CH15_LABELS with eval_candidates.metrics. select() is called exactly as the old
    evaluation calls it."""
    import eval_candidates as EC
    extra = json.loads(CH15_LABELS.read_text(encoding="utf-8"))
    items = json.loads(EVAL.read_text(encoding="utf-8"))["items"]
    res: dict = {}
    for half in ("dev", "test"):
        recs, new, old, skipped, t0 = {}, {}, {}, [], time.time()
        judged = []
        for it in items:
            if EC.split_of(it["key"]) != half:
                continue
            rows = [x for x in it["input"]["senses"] if (x.get("pos") or "").lower() not in CLOSED and x.get("words")]
            if it.get("none") or not rows:
                skipped.append({"id": it["id"], "reason": "closed class or no English word to find (label 'none')"})
                continue
            try:
                root = _iast(it.get("root"), "root", required=False)
            except SenseError:
                root = None
            sense = {"locus": it["id"], "lemma": it.get("lemma") or "",
                     "description": it.get("literal") or rows[0]["words"],
                     "senses": [{"words": x["words"], "pos": x["pos"]} for x in rows], "image": it["input"].get("image"),
                     "root": root, "remembered": [x for x in it["input"].get("remembered") or []
                                                  if isinstance(x, str) and x.strip()]}
            try:
                recs[it["id"]] = options(sense, it.get("k", 6))
            except SenseError as e:
                skipped.append({"id": it["id"], "reason": f"SenseError: {e}"})
                continue
            new[it["id"]] = [c["word"] for c in recs[it["id"]]["candidates"]]
            old[it["id"]] = [r["word"] for r in S.select(it["input"], root=it.get("root"), k=it.get("k", 6))]
            lab = extra.get(half, {}).get(it["id"], {})
            judged.append({**it, **{c: sorted(set(it.get(c, [])) | set(lab.get(c, [])))
                                    for c in ("acceptable", "plausible", "junk")}})
        secs = time.time() - t0
        keys = ("shown", "junk", "junk_rate", "recall", "empty_rate", "mean_shown")
        mo, mn = EC.metrics(old, judged), EC.metrics(new, judged)
        res[half] = {"items": len(judged), "skipped": skipped, "seconds_per_item": round(secs / max(1, len(judged)), 2),
                     "old_select": {k: mo[k] for k in keys} | {"unlabelled": len(mo["unlabelled"])},
                     "options": {k: mn[k] for k in keys} | {"unlabelled": len(mn["unlabelled"])},
                     "options_unlabelled": mn["unlabelled"], "options_missing": mn["no_acceptable"],
                     "options_empty_where_select_is_not": [i for i in new if old[i] and not new[i]]}
        if out:
            (out / f"ch15_{half}_options.json").write_text(json.dumps(recs, ensure_ascii=False, indent=1, default=str),
                                                           encoding="utf-8")
    return res


def _lines(out: Path) -> dict:
    """line_checks over the four chapter-7 runs; flag counts by kind."""
    import line_score
    runs = {"A": "out_A_text_only.txt", "I": "out_I_inline_sources.txt", "T": "out_T_desk_tools.txt",
            "S2": "out_S2_english.txt"}
    iast = {}
    for ln in (CH7 / "desk/text/gita_bori_iast.txt").read_text(encoding="utf-8").splitlines():
        if "\t" in ln:
            a, b = ln.split("\t", 1)
            iast[a] = b
    res, counts, t0 = {}, {}, time.time()
    for k, f in runs.items():
        for v in json.loads((CH7 / f).read_text(encoding="utf-8"))["verses"]:
            r = line_score.check(v["line"], iast.get(v["locus"]))
            res[f"{k}:{v['locus']}"] = {"line": v["line"], "flags": r["flags"], "telegraphic": r["metrics"]["telegraphic"],
                                        "register_words": r["metrics"]["register_words"]}
            for fl in r["flags"]:
                kind = fl.split(":")[0].split("(")[0].strip()
                counts[kind] = counts.get(kind, 0) + 1
    (out / "lines_ch7.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"lines": len(res), "flags": counts, "seconds": round(time.time() - t0, 1),
            "telegraphic_penalised": sum(1 for r in res.values() if r["telegraphic"] > 0),
            "colloquial_words": sorted({w for r in res.values() for w in r["register_words"]["colloquial"]})}


def build(out: Path = BUILT) -> dict:
    """Run every function over every available input; write the records and a summary to `out`."""
    out.mkdir(parents=True, exist_ok=True)
    summary: dict = {"built": time.strftime("%Y-%m-%d %H:%M"), "out": str(out)}
    gold = json.loads(GOLD.read_text(encoding="utf-8"))["words"]
    # 1. the 15 labelled words of the English study, as the pipeline passes them and without remembered words
    for mode, rem in (("with_remembered", True), ("without_remembered", False)):
        t0 = time.time()
        res = {n: options(_gold_sense(g, rem)) for n, g in gold.items()}
        (out / f"study15_{mode}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str),
                                                  encoding="utf-8")
        summary[f"study15_{mode}"] = gold_metrics(res, gold) | {"seconds": round(time.time() - t0, 1)}
    # 2. define_sense on the worked example (7.1 madāśrayaḥ) and the study's misheard words
    asr = gold["asraya"]["description"]
    ex = {w: define_sense(w, asr, "noun") for w in ("stay", "mainstay", "prop", "refuge", "resort", "support")}
    ex["take to heart"] = define_sense("take to heart", "to keep firmly in mind and act on", "verb")
    ex["moon"] = define_sense("moon", gold["sasin"]["description"], "noun")
    (out / "define_examples.json").write_text(json.dumps(ex, ensure_ascii=False, indent=1), encoding="utf-8")
    # 3. the chapter-15 labelled sample (every content word and compound member of a real run)
    summary["ch15"] = ch15_metrics(out)
    # 4. root echoes over the 700 verses (roots only: English options exist for the labelled words alone)
    t0 = time.time()
    roots = verse_roots(out / "roots_700.json")
    t_roots = time.time() - t0
    t0 = time.time()
    echoes, n_words, n_rooted = {}, 0, 0
    # English options of the labelled words, matched by verse and form (the packet split's word indices differ
    # from the gold's where the unchecked split differs)
    study = json.loads((out / "study15_with_remembered.json").read_text(encoding="utf-8"))
    eng = {(g["locus"].split("#")[0], g.get("form")): [c["word"] for c in study[n]["candidates"]]
           + [c["form"] for c in study[n]["constructions"]] for n, g in gold.items()}
    for locus, words in roots.items():
        n_words += len(words)
        n_rooted += sum(1 for w in words if w["roots"])
        vw = [{"i": w["i"], "form": w["form"], "roots": w["roots"], "english": eng.get((locus, w["form"]), [])}
              for w in words if w["roots"] and w["form"] not in STOP_FORMS]
        # a root echo needs two different words: the same form repeated is a repetition, not an echo
        echoes[locus] = [g for g in (root_echoes(vw) if vw else []) if len({x["form"] for x in g["words"]}) >= 2]
    (out / "echoes_700.json").write_text(json.dumps(echoes, ensure_ascii=False, indent=1), encoding="utf-8")
    summary["echoes_700"] = {"verses": len(roots), "content_words": n_words, "with_root": n_rooted,
                             "verses_with_echo": sum(1 for v in echoes.values() if v),
                             "groups": sum(len(v) for v in echoes.values()),
                             "seconds_roots": round(t_roots, 1), "seconds_echoes": round(time.time() - t0, 1),
                             "7.2": echoes.get("7.2")}
    # 5. line checks over the chapter-7 runs
    summary["lines_ch7"] = _lines(out)
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return summary


# ---------------------------------------------------------------- CLI
def _load(arg: str):
    return json.load(sys.stdin) if arg == "-" else json.loads(Path(arg).read_text(encoding="utf-8"))


def main(argv: list[str]) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("options", help="the options record for a sense (or a list of senses) in JSON")
    o.add_argument("path", help="JSON file, or - for stdin")
    o.add_argument("-k", type=int, default=6)
    d = sub.add_parser("define", help="the matching definition and the modern first sense")
    d.add_argument("word")
    d.add_argument("sense")
    d.add_argument("--pos")
    e = sub.add_parser("echoes", help="repeated roots of a verse: JSON list of {i, form, root, english}")
    e.add_argument("path")
    ln = sub.add_parser("line", help="line checks (flags, no total)")
    ln.add_argument("line")
    ln.add_argument("--sanskrit")
    b = sub.add_parser("build", help="run over every available input and write the built data")
    b.add_argument("--out", type=Path, default=BUILT)
    a = ap.parse_args(argv)
    if a.cmd == "options":
        data = _load(a.path)
        res = [options(x, a.k) for x in data] if isinstance(data, list) else options(data, a.k)
    elif a.cmd == "define":
        res = define_sense(a.word, a.sense, a.pos)
    elif a.cmd == "echoes":
        res = root_echoes(_load(a.path))
    elif a.cmd == "line":
        res = line_checks(a.line, a.sanskrit)
    else:
        res = build(a.out)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
