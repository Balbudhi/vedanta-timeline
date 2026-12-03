#!/usr/bin/env python3
"""Score and rank versions of one English line for sound as well as shape (plan §7.1 T4).

The translate step offers several versions of each line; this module measures each against the line
pass (ENGLISH_CRAFT §2, L1–L9) and Sri Aurobindo's criteria (§1.2–§1.4), combines the measurements
into one number, and ranks the versions. A model then judges among the top ones: the score never
checks meaning, so a version that drops or changes a word can outrank a faithful one. Fidelity is
the slot check's and the reviewer's job (standard §5.1).

    check(line, sanskrit=None, repeats=None) -> {"metrics": {...}, "flags": [...]}   (no total)
    score(line, sanskrit=None, repeats=None) -> {"total": float, "metrics": {...}, "flags": [...]}
    rank(lines, sanskrit=None, repeats=None) -> [(line, score), ...] best first

`check` is what the model's line stage receives (spec §2.5): the measured facts and the flags, without
the total, whose largest term is length in 43 of 48 lines of the 2026-11-10 English study. `score` and
`rank` remain for the old pipeline until it is retired. Flag repairs from that study: a stop meeting a
stop at the onset of an unstressed function word is not a collision ('opposed to'); a gerund used as a
noun ('the living being'), a conjunction or a subject pronoun before a comma (a vocative, a gapped verb:
'but, O mighty-armed one, know'; 'I, the tejas …') do not end a clause; a litany ('Earth, waters, fire,
wind …') is not telegraphese; a word's register is its lemma's ('jewels' is not slang).

`sanskrit` is the verse in IAST (the card's `iast`). Without it, length is measured against the
shortest version being ranked (rank) or not at all (score). `repeats` lists groups of English words
that should echo because the Sanskrit repeats a root (L4), e.g. [["deluded", "undeluded"]].

Weights are fitted by `calibrate` on a labelled set of better/worse line pairs (pairwise logistic
regression, penalty weights constrained ≥ 0) and written into WEIGHTS below.

    benchenv/bin/python line_score.py score "line" --sanskrit "iast verse"
    benchenv/bin/python line_score.py eval internal/gita_pipeline/eval/lines.json
    benchenv/bin/python line_score.py calibrate internal/gita_pipeline/eval/lines.json
"""
from __future__ import annotations

import argparse
import functools
import json
import re
import sqlite3
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import english_bench as B  # noqa: E402

# ---------------------------------------------------------------- weights (fitted by `calibrate`)
# Penalty per unit of each feature (total = -Σ w·feature); echo_kept enters with a minus sign, so a
# kept echo raises the total. Fitted 2026-11-09 on internal/gita_pipeline/eval/lines.json (93 pairs,
# λ = 0.01), except the FIXED weights (latinate_share, telegraphic, echo_kept, echo_lost), which are
# set by principle (see FIXED). A weight of 0 means the labelled set gave the feature no support:
# under_length, end_pp_excess and clashes are measured and flagged but do not move the total.
WEIGHTS: dict[str, float] = {
    "expansion": 1.193,
    "syll_ratio": 1.775,
    "wpw_excess": 0.117,
    "under_length": 0.0,
    "weak_ends": 0.237,
    "end_pp_excess": 0.0,
    "clashes": 0.0,
    "lapses": 0.182,
    "of_excess": 0.349,
    "of_count": 0.162,
    "excess_relatives": 0.036,
    "perfect_passives": 0.06,
    "passives": 0.097,
    "aux_per_word": 1.684,
    "function_ratio": 0.549,
    "telegraphic": 3.0,
    "sibilant_excess": 0.188,
    "sibilant_contacts": 0.079,
    "collisions": 0.13,
    "register_mix": 0.412,
    "stock_switches": 0.051,
    "latinate_share": 0.0,
    "dash_excess": 0.155,
    "hyphen_excess": 0.007,
    "echo_kept": 0.5,
    "echo_lost": 0.5,
    "sanskrit_left": 0.608,
    "head_delay": 0.047,
}
R0 = 1.15  # syllable ratio above which a line counts as expanded: between the medians of the better (1.03)
           # and current pipeline lines (1.25) in the labelled set; accuracy moved ≤ 1 pair over 1.0–1.3
W0 = 2.4   # English words per Sanskrit word above which a line counts as expanded (insensitive over 2.0–2.8)
FLOOR = 0.65  # syllable ratio below which a line has probably dropped words English needs (L6)

# ---------------------------------------------------------------- lexicon
IAST_CHARS = set("āīūṛṝḷḹṅñṭḍṇśṣṃḥĀĪŪṚṜḶṄÑṬḌṆŚṢṂḤ")
FUNCTION_TAGS = {"DT", "PDT", "IN", "CC", "TO", "PRP", "PRP$", "WP", "WP$", "WDT", "MD", "POS", "EX"}
# Closed-class words that carry stress in speech: negation and quantifiers ("do NOT see", "of ALL").
STRESSED_CLOSED = {"not", "no", "nor", "neither", "never", "all", "both", "each", "every", "any", "none",
                   "naught", "nothing", "whatsoever"}
DEMONSTRATIVES = {"this", "that", "these", "those"}
WH_EXTRA = {"whoever", "whomever", "whatever", "whichever", "wherein", "whereby", "whence"}
NP_TAGS = {"DT", "PDT", "PRP", "PRP$", "CD", "POS", "CC", "HYPH"}
SIBILANTS = {"S", "Z", "SH", "ZH", "CH", "JH"}
STOP_PLACE = {"P": "lab", "B": "lab", "T": "alv", "D": "alv", "K": "vel", "G": "vel"}
COLLOQUIAL = {"informal", "colloquial", "slang"}
LATINATE_LANGS = re.compile(r"Latin|French|Anglo-Norman|Norman|Greek|Italian|Spanish|Portuguese|Provençal|Occitan")
NATIVE_LANGS = re.compile(r"Old English|Proto-Germanic|Old Norse|Old Saxon|Middle Dutch|Old Frisian|Germanic")
# Sanskrit relative (ya-) and interrogative/indefinite (ka-) pronoun forms, with sandhi variants: an
# English relative clause that renders one of these is the Sanskrit's own, not translationese.
SK_WH = set("""yaḥ yas yo yaś yaṣ ye yam yaṃ yān yāṃs yena yair yaiḥ yasmai yebhyaḥ yasmāt yasmād yasmān yasya
yeṣām yeṣāṃ yasmin yasmiṃs yeṣu yā yāḥ yās yām yāṃ yayā yasyāḥ yāsām yat yad yac yaj yan yal yāni yataḥ yatas
yato yatra yadā kaḥ kas ko ke kim kiṃ kena kasya kasmāt kasmin kā kāḥ""".split())


TERM_TABLES = (HERE / "seed_terms.json", HERE.parents[2] / "data/glossary/term_policy.json")


@functools.lru_cache(maxsize=1)
def kept_terms() -> frozenset[str]:
    """Sanskrit terms kept in the English: every 'preserve' sense in the owner's term table and the
    plan's seed decisions (the tables pipeline.py reads)."""
    out = set()
    for path in TERM_TABLES:
        if not path.exists():
            continue
        for row in json.loads(path.read_text(encoding="utf-8"))["terms"].values():
            for s in row["senses"].values():
                if s.get("policy") == "preserve":
                    out.update(f.lower() for f in (s.get("iast_forms") or []) + [s.get("iast") or ""] if f)
    return frozenset(out)


_nlp_lock = threading.Lock()


@functools.lru_cache(maxsize=1)
def _nlp():
    import spacy
    return spacy.load("en_core_web_lg", disable=["ner"])


def _parse(line: str):
    nlp = _nlp()
    with _nlp_lock:  # the pipeline scores from worker threads; spaCy's pipeline is not thread-safe
        return nlp(line)


# ---------------------------------------------------------------- word-level sound
def _bare(w: str) -> str:
    return re.sub(r"(['’]s|['’])$", "", w.lower())


def is_sanskrit(w: str) -> bool:
    b = _bare(w)
    return bool(set(w) & IAST_CHARS) or b in kept_terms() or (b.endswith("s") and b[:-1] in kept_terms())


@functools.lru_cache(maxsize=None)
def sanskrit_stress(w: str) -> str:
    """Stress digits for an IAST word as an English reader says it: the classical rule (penult if
    heavy, else antepenult), heavy = long vowel or closed syllable."""
    w = _bare(w)
    v = re.compile(r"ai|au|[aāiīuūṛṝḷḹeo]")
    nuclei = list(v.finditer(w))
    if not nuclei:
        return "1"
    n = len(nuclei)
    heavy = []
    for k, m in enumerate(nuclei):
        long_v = m.group() in ("ā", "ī", "ū", "ṝ", "e", "o", "ai", "au")
        nxt = nuclei[k + 1].start() if k + 1 < n else len(w)
        cons = re.sub(r"h", "", w[m.end():nxt])  # aspirates are one consonant
        heavy.append(long_v or len(cons) >= 2 or (k + 1 == n and len(cons) >= 1) or "ṃ" in cons or "ḥ" in cons)
    if n == 1:
        i = 0
    elif n == 2 or heavy[-2]:
        i = n - 2
    else:
        i = n - 3
    return "".join("1" if k == i else "0" for k in range(n))


@functools.lru_cache(maxsize=None)
def english_stress(w: str) -> str:
    """Stress digits for an English word: CMUdict, else Wiktionary IPA or a compound split
    (english_bench.stress), else the stem of a regular derivative, else one stress per vowel group."""
    w = _bare(w)
    s = B.stress(w)
    if s:
        return s
    if w.startswith("un") and B.stress(w[2:]):
        return "2" + B.stress(w[2:])
    for suf, extra in (("ness", "0"), ("less", "0"), ("ful", "0"), ("ly", "0"), ("ing", "0"), ("ed", ""),
                       ("s", ""), ("er", "0")):
        if w.endswith(suf) and len(w) > len(suf) + 2:
            st = B.stress(w[: -len(suf)]) or B.stress(w[: -len(suf)] + "e")
            if st:
                return st + extra
    groups = re.findall(r"[aeiouy]+", w) or ["x"]
    return "1" + "0" * (len(groups) - 1)


@functools.lru_cache(maxsize=None)
def phones(w: str) -> tuple[str, ...]:
    """CMUdict phones without stress digits; for unknown words a letter approximation that keeps the
    sibilants and stops (all this module uses phones for)."""
    import pronouncing
    w = _bare(w)
    p = pronouncing.phones_for_word(w)
    if p:
        return tuple(re.sub(r"\d", "", x) for x in p[0].split())
    out, i = [], 0
    table = {"sh": "SH", "ch": "CH", "th": "TH", "ph": "F", "kh": "K", "gh": "G", "dh": "D", "bh": "B", "jh": "JH"}
    single = {"s": "S", "z": "Z", "x": "S", "ś": "SH", "ṣ": "SH", "j": "JH", "c": "CH", "t": "T", "ṭ": "T", "d": "D",
              "ḍ": "D", "p": "P", "b": "B", "k": "K", "g": "G", "q": "K"}
    while i < len(w):
        two = w[i:i + 2]
        if two in table:
            out.append(table[two])
            i += 2
            continue
        ch = w[i]
        out.append(single.get(ch, "V" if ch in "aeiouyāīūṛṝeo" else ch.upper()))
        i += 1
    return tuple(out)


def _is_vowel(p: str) -> bool:
    return p[0] in "AEIOUV"


ARCHAIC_FORMS = re.compile(r"^(thou|thee|thy|thine|ye|hath|doth|unto|whereof|wherefore|\w{3,}eth|\w{3,}est)$")
COLLOQUIAL_FORMS = {"gonna", "wanna", "kinda", "okay", "ok", "yeah", "gotta"}


@functools.lru_cache(maxsize=None)
def register_of(w: str) -> str | None:
    """'elevated' or 'colloquial' when the word is marked in use, else None. Wiktionary tags (main
    sense or most senses) count only below a frequency cap, because common words often carry an old
    first sense ('ever' archaic, 'self' obsolete); archaic verb and pronoun forms count always."""
    w = w.lower()
    if ARCHAIC_FORMS.match(w) and w not in ("best", "rest", "test", "west", "nest", "jest", "lest", "chest",
                                            "guest", "quest", "honest", "earnest", "forest", "interest",
                                            "modest", "harvest", "highest", "greatest", "breath", "death"):
        return "elevated"
    if w in COLLOQUIAL_FORMS:
        return "colloquial"
    try:
        p = B.profile(w)
    except Exception:  # the definitions table is local and optional; without it, no register evidence
        return None
    tags = set(p["register"])
    if tags & {"archaic", "literary", "poetic", "biblical"} and p["zipf"] < 4.5:
        return "elevated"
    if tags & COLLOQUIAL and "formal" not in tags:
        return "colloquial"
    return None


_TL = threading.local()


def _etym():
    if not hasattr(_TL, "etym"):
        _TL.etym = sqlite3.connect(str(B.ETYM), check_same_thread=False) if B.ETYM.exists() else None
    return _TL.etym


@functools.lru_cache(maxsize=None)
def stock(lemma: str) -> str | None:
    """'native' or 'latinate' from the etymology table (the whole etymon chain, not only the nearest
    etymon: 'pleasure' is Middle English < Old French < Latin), or None when unknown."""
    c = _etym()
    if c is None:
        return None
    r = c.execute("select id, native from entry where word=? and form_of=0 order by n_senses desc limit 1",
                  (lemma.lower(),)).fetchone()
    if not r:
        return None
    if r[1]:
        return "native"
    langs = " ".join(x[0] or "" for x in c.execute("select lang from etymon where entry_id=? order by ord", (r[0],)))
    if LATINATE_LANGS.search(langs):
        return "latinate"
    if NATIVE_LANGS.search(langs):
        return "native"
    return None


# ---------------------------------------------------------------- Sanskrit side
def sanskrit_measures(iast: str) -> dict:
    """Syllables, words and relative/interrogative pronoun forms of an IAST verse."""
    text = re.sub(r"[|।॥;,.\d]", " ", iast.lower()).replace("'", " ").replace("’", " ")
    words = [w for w in text.split() if re.search(r"[a-zāīūṛṝḷḹeo]", w)]
    syll = len(re.findall(r"ai|au|[aāiīuūṛṝḷḹeo]", " ".join(words)))
    return {"syllables": syll, "words": len(words), "wh": sum(w in SK_WH for w in words)}


# ---------------------------------------------------------------- the measurements
def _function(t) -> bool:
    w = t.lower_
    if w in STRESSED_CLOSED or t.tag_ == "RP" or is_sanskrit(t.text):
        return False
    if w in DEMONSTRATIVES and t.dep_ != "det":
        return False  # a demonstrative pronoun is stressed: "whoever knows THAT"
    if t.lower_ == "being" and t.tag_ == "VBG" and t.dep_ in ("pobj", "dobj", "nsubj", "nsubjpass", "attr", "appos", "conj") \
            and any(c.dep_ in ("det", "amod", "compound", "poss") for c in t.children):
        return False                                          # 'the living being': a noun
    if t.dep_ in ("aux", "auxpass") or (t.lemma_ == "be" and t.tag_.startswith("VB")):
        return True
    return t.tag_ in FUNCTION_TAGS


def _stress_of(t, func: bool) -> str:
    s = sanskrit_stress(t.text) if is_sanskrit(t.text) else english_stress(t.text)
    if func:  # function words are unstressed in connected speech; polysyllables keep a weak beat
        return "0" if len(s) == 1 else s.replace("1", "2")
    return s


def _stems_match(a: str, b: str) -> bool:
    """Same root in English: equal after removing a negative prefix, or a shared stem of ≥ 4 letters
    ('delusion' ~ 'undeluded', 'relinquishment' ~ 'relinquishing')."""
    def strip(x):
        x = _bare(x)
        for p in ("un", "non", "in", "im", "ir", "il", "dis"):
            if x.startswith(p) and len(x) - len(p) >= 4:
                return x[len(p):]
        return x
    a, b = strip(a), strip(b)
    if a == b:
        return True
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n >= 4 and n >= min(len(a), len(b)) - 4


def _segments(doc) -> list[list]:
    """Clauses for end-weight and rhythm: word tokens between punctuation marks."""
    segs, cur = [], []
    for t in doc:
        if t.is_punct or t.text in ("—", "–", "--"):
            if t.text in ("'", "’", "‘", '"', "“", "”"):
                continue
            if cur:
                segs.append(cur)
            cur = []
        elif not t.is_space:
            cur.append(t)
    if cur:
        segs.append(cur)
    return segs


def measure(line: str, sk: dict | None = None, repeats: list[list[str]] | None = None) -> tuple[dict, list[str]]:
    """Raw measurements and flags for one line. `sk` is sanskrit_measures() of the verse (or a
    reference with only 'syllables', from rank)."""
    doc = _parse(line)
    words = [t for t in doc if not t.is_punct and not t.is_space and re.search(r"\w", t.text)
             and t.text not in ("'s", "’s")]
    flags: list[str] = []
    func = {t.i: _function(t) for t in words}
    stresses = {t.i: _stress_of(t, func[t.i]) for t in words}
    n_words = len(words)
    syll = sum(len(stresses[t.i]) for t in words)
    m: dict = {"syllables": syll, "words": n_words}

    # Length (L6; "no word in excess", LPA 6207–6209): English syllables per Sanskrit syllable.
    if sk and sk.get("syllables"):
        ratio = syll / sk["syllables"]
        m["sanskrit_syllables"] = sk["syllables"]
        m["syll_ratio"] = round(ratio, 3)
        m["expansion"] = round(max(0.0, ratio - R0), 3)
        m["under_length"] = round(10 * max(0.0, FLOOR - ratio), 3)  # tenths below the floor
        if ratio > 1.5:
            flags.append(f"expanded: {syll} syllables for the Sanskrit's {sk['syllables']} ({ratio:.2f}×)")
        if ratio < FLOOR:
            flags.append(f"very short: {syll} syllables for the Sanskrit's {sk['syllables']}; check nothing was dropped")
        if sk.get("words"):
            wpw = n_words / sk["words"]
            m["words_per_sanskrit_word"] = round(wpw, 2)
            m["wpw_excess"] = round(max(0.0, wpw - W0), 3)
    else:
        m.update(syll_ratio=0.0, expansion=0.0, under_length=0.0, wpw_excess=0.0)

    # End-weight (L2; LPA 1980–1981): each clause ends on a stressed content word, not on a function
    # word or a run of stacked prepositional phrases.
    segs = _segments(doc)
    ends, weak, pp_excess = [], [], 0
    for seg in segs:
        ws = [t for t in seg if t.i in func]
        if not ws:
            continue
        last = ws[-1]
        ends.append(last.text)
        nxt = doc[last.i + 1].text if last.i + 1 < len(doc) else ""
        interrupted = nxt == "," and (last.head.i > last.i  # "those who, …, attend": not a clause end
                                      or last.dep_ == "cc"  # "but, O mighty-armed one, know"
                                      or (last.tag_ == "PRP" and last.dep_ in ("nsubj", "appos")))  # "I, the tejas"
        object_pronoun = last.tag_ == "PRP" and last.dep_ in ("pobj", "dobj", "dative", "obj")
        if func[last.i] and not interrupted and not object_pronoun:  # "dear to me" is accepted (§3, 12.15)
            weak.append(" ".join(t.text for t in ws[-3:]))
        # The clause's closing run of prepositional phrases; only sibling phrases count (attached
        # outside the run): "out of the sea of death" is one phrase, "with hardship by the embodied"
        # two. The lead's own 12.5 revision ends on two, so the penalty starts at the third.
        tail: list = []
        for t in reversed(ws):
            if t.tag_ in NP_TAGS or t.tag_.startswith(("NN", "JJ")) or is_sanskrit(t.text) \
                    or (t.tag_ in ("IN", "TO", "RB", "RP") and t.dep_ in ("prep", "agent", "dative", "pcomp", "advmod")):
                tail.append(t)
                continue
            break
        ids = {t.i for t in tail}
        run = sum(1 for t in tail if t.tag_ in ("IN", "TO") and t.dep_ in ("prep", "agent", "dative") and t.head.i not in ids)
        if run >= 3:
            flags.append(f"clause ends on {run} stacked prepositional phrases: '…{' '.join(t.text for t in ws[-10:])}'")
        pp_excess += max(0, run - 2)
    m["clause_ends"] = ends
    m["weak_ends"] = len(weak)
    m["end_pp_excess"] = pp_excess
    for w in weak:
        flags.append(f"clause ends on a function word: '…{w}'")

    # Rhythm (§1.3; FP 902–905): stress clashes and lapses (≥ 4 unstressed syllables in a row).
    clashes = lapses = 0
    for seg in segs:
        seq = "".join(stresses[t.i] for t in seg if t.i in stresses)
        clashes += len(re.findall(r"(?=11)", seq))
        lapses += len(re.findall(r"0{4,}", seq))
    m["clashes"] = clashes
    m["lapses"] = lapses

    # "Of"-chains (L3): at most two "of" phrases in sequence; a chain continues while the next "of"
    # comes within four words.
    of_pos = [k for k, t in enumerate(words) if t.lower_ == "of"
              and not (k and words[k - 1].lower_ in ("out", "because", "instead", "ahead", "outside", "inside"))]
    major = {k for k, t in enumerate(words)
             if any(x.text in ("—", "–", ";", ":", ".") for x in doc[t.i + 1: (words[k + 1].i if k + 1 < len(words) else len(doc))])}
    chains, cur = [], []
    for k in of_pos:
        if cur and (k - cur[-1] > 4 or any(cur[-1] <= j < k for j in major)):
            chains.append(cur)
            cur = []
        cur.append(k)
    if cur:
        chains.append(cur)
    m["of_count"] = len(of_pos)
    m["max_of_chain"] = max((len(c) for c in chains), default=0)
    m["of_excess"] = sum(max(0, len(c) - 2) for c in chains)
    for c in chains:
        if len(c) >= 3:
            span = " ".join(t.text for t in words[max(0, c[0] - 2): c[-1] + 3])
            flags.append(f"of-chain of {len(c)} (L3): '{span}'")

    # Relative-clause density (standard §7.16 translationese: compounds unpacked into "who/whom/
    # which/that … has been" chains). Relatives that render the Sanskrit's own ya-/ka- pronouns are
    # not counted.
    wh = [t.text for t in words if t.tag_ in ("WDT", "WP", "WP$") or t.lower_ in WH_EXTRA]
    sk_wh = sk.get("wh") if sk and "wh" in sk else None
    m["relatives"] = len(wh)
    m["excess_relatives"] = max(0, len(wh) - (sk_wh or 0))
    if sk_wh is not None and m["excess_relatives"] >= 2:
        flags.append(f"{m['excess_relatives']} relative clauses beyond the Sanskrit's {sk_wh}: {', '.join(wh)}")

    # Passive and auxiliary load: "has been conquered" for a compound member is translationese;
    # passives that render Sanskrit passives must stay (§7.8–§7.9), so the weight is small.
    passives = [t for t in doc if t.dep_ == "auxpass" and t.head.tag_ == "VBN"]
    perfect = [t for t in passives if t.lower_ == "been"
               and any(x.lower_ in ("has", "have", "had") for x in doc[max(0, t.i - 3): t.i])]
    aux = [t for t in doc if t.dep_ in ("aux", "auxpass")]
    m["passives"] = len(passives)
    m["perfect_passives"] = len(perfect)
    m["aux_per_word"] = round(len(aux) / max(1, n_words), 3)
    for t in perfect:
        flags.append(f"perfect passive: '{doc[max(0, t.i - 2): t.head.i + 1].text}'")

    # Function-word ratio: high in glossing English; very low means telegraphese (L6: compactness
    # never from dropping function words English needs).
    fr = sum(func.values()) / max(1, n_words)
    m["function_ratio"] = round(fr, 3)
    # A litany ("Earth, waters, fire, wind, space …") is not telegraphese: its items (segments of at most
    # three words without a verb, or single words, which the tagger may call verbs: 'waters'; three or
    # more of them) are left out of the telegraphic measure.
    items = [seg for seg in _segments(doc) if len(seg) == 1 or (len(seg) <= 3 and not any(t.tag_.startswith(("VB", "MD"))
                                                                                         for t in seg))]
    listed = {t.i for seg in items for t in seg} if len(items) >= 3 else set()
    rest = [t for t in words if t.i not in listed]
    fr_rest = sum(func[t.i] for t in rest) / max(1, len(rest))
    m["litany_words"] = len(listed)
    # Condensation made constant is "a mannerism or artifice" (§1.6; LPA 5822–5828): hyphenated
    # formations beyond the first, and any of three or more members.
    hyph = re.findall(r"[\w'’]+(?:-[\w'’]+)+", line)
    m["hyphenated"] = len(hyph)
    m["hyphen_excess"] = max(0, len(hyph) - 1) + sum(h.count("-") >= 2 for h in hyph)
    if m["hyphen_excess"] >= 2:
        flags.append(f"condensed: {len(hyph)} hyphenated formations ({', '.join(hyph)})")
    m["telegraphic"] = round(10 * max(0.0, 0.28 - fr_rest), 3)  # tenths below 28% (accepted lines: ≥ 30%)
    if fr_rest < 0.2 and len(rest) >= 6:
        flags.append(f"telegraphic: only {fr_rest:.0%} function words")

    # Sound dispersal (L5; LPA 1984–1985, 23689): sibilant clusters and consonant collisions at
    # word boundaries (no pause between the words).
    boundaries = []  # (coda phones of A, onset phones of B, "A B")
    for seg in segs:
        ws = [t for t in seg if t.i in func]
        for a, b in zip(ws, ws[1:]):
            if not a.whitespace_ or a.lower_ == "and":  # "can|not": one word; "and" is said /ən/
                continue
            pa, pb = phones(a.text), phones(b.text)
            coda = []
            for p in reversed(pa):
                if _is_vowel(p):
                    break
                coda.insert(0, p)
            onset = []
            for p in pb:
                if _is_vowel(p):
                    break
                onset.append(p)
            boundaries.append((coda, onset, f"{a.text} {b.text}", func[b.i]))
    # Sibilants per syllable (each consonant belongs to the next vowel's syllable; a word's final
    # consonants to its last), then the most in any five consecutive syllables.
    per_syl: list[int] = []
    for t in words:
        ph = phones(t.text)
        counts, pending = [], 0
        for p in ph:
            if _is_vowel(p):
                counts.append(pending)
                pending = 0
            elif p in SIBILANTS:
                pending += 1
        if counts:
            counts[-1] += pending
        else:
            counts = [pending]
        per_syl.extend(counts)
    sib_peak = max((sum(per_syl[k:k + 5]) for k in range(max(1, len(per_syl) - 4))), default=0)
    contacts = [s for c, o, s, _weak in boundaries if c and o and c[-1] in SIBILANTS and o[0] in SIBILANTS]
    # Aurobindo's example is stops ("three d's so near together that they collide"): a stop meeting
    # a stop of the same place, or a pile of five consonants across the boundary. A stop released into an
    # unstressed function word ('opposed to', 'and the') runs on in speech and is not counted; a pile of
    # five is ('distinct from').
    collisions = [s for c, o, s, weak in boundaries if c and o and (
        (STOP_PLACE.get(c[-1]) and STOP_PLACE.get(c[-1]) == STOP_PLACE.get(o[0]) and not weak)
        or len(c) + len(o) >= 5)]
    m["sibilant_peak"] = sib_peak
    m["sibilant_excess"] = max(0, sib_peak - 4)  # natural lines in the labelled set: 1–4
    m["sibilant_contacts"] = len(contacts)
    m["collisions"] = len(collisions)
    if sib_peak >= 6 or len(contacts) >= 2:
        flags.append(f"sibilant cluster (L5): {sib_peak} sibilants in five syllables; contacts {contacts}")
    for s in collisions:
        flags.append(f"consonants collide (L5): '{s}'")

    # Register (L8; LPA 6993, 23454): an archaism and a colloquialism in one line. Stock (§1.4) is
    # measured but carries no rule: Latinate share is reported only.
    content = [t for t in words if not func[t.i] and t.text.isascii() and t.text.isalpha()]
    def reg(t) -> str | None:  # a marked form by itself ('hath'); otherwise its lemma ('jewels' -> jewel)
        lem = (t.lemma_ or t.lower_).lower()
        return register_of(t.lower_) if ARCHAIC_FORMS.match(t.lower_) or t.lower_ in COLLOQUIAL_FORMS \
            or not lem.isalpha() else register_of(lem)
    elev = [t.text for t in words if t.text.isascii() and (not func[t.i] or ARCHAIC_FORMS.match(t.lower_))
            and reg(t) == "elevated"]
    coll = [t.text for t in words if t.text.isascii() and (not func[t.i] or t.lower_ in COLLOQUIAL_FORMS)
            and reg(t) == "colloquial"]
    m["register_mix"] = int(bool(elev and coll))
    m["register_words"] = {"elevated": elev, "colloquial": coll}
    if elev and coll:
        flags.append(f"register mix (L8): {', '.join(elev)} with {', '.join(coll)}")
    stocks = [s for s in (stock(t.lemma_) or stock(t.lower_) for t in content) if s]
    m["latinate_share"] = round(stocks.count("latinate") / len(stocks), 3) if stocks else 0.0
    m["stock_switches"] = round(sum(a != b for a, b in zip(stocks, stocks[1:])) / max(1, len(stocks) - 1), 3)

    # Dashes (L7): one dash for the main break; no mid-line dash when the line ends with one.
    dashes = len(re.findall(r"—|–|--| - ", line))
    ends_dash = bool(re.search(r"(—|–|--)\s*$", line))
    m["dashes"] = dashes
    m["dash_excess"] = max(0, dashes - 1) + int(ends_dash and dashes >= 2)
    if m["dash_excess"]:
        flags.append(f"{dashes} dashes (L7: one dash for the main break)")

    # Echoes (L4; LPA 10068–10070): where the Sanskrit repeats a root, the English keeps the echo.
    kept = lost = 0
    for group in repeats or []:
        hits = [t.text for t in words if any(_stems_match(t.text, g) for g in group)]
        if len(hits) >= 2:
            kept += 1
        else:
            lost += 1
            flags.append(f"root echo lost (L4): expected two of {group}, found {hits}")
    m["echo_kept"] = kept
    m["echo_lost"] = lost

    # Sanskrit left in the line: preserved terms (seed decisions) and proper names are neutral.
    left = [t.text for t in words if set(t.text) & IAST_CHARS and _bare(t.text) not in kept_terms()
            and not (_bare(t.text).endswith("s") and _bare(t.text)[:-1] in kept_terms())
            and not (t.text[0].isupper() and t.i > 0)]
    m["sanskrit_left"] = len(left)
    if left:
        flags.append(f"Sanskrit left untranslated (not a kept term): {', '.join(left)}")

    # L1 (parses on first hearing; standard §7.16): the listener holds a subject until its verb
    # arrives. Words between each subject and its verb, beyond six (a litany between "Who" and
    # "is my bhakta" is the brief's example).
    gaps = []
    for t in doc:
        if t.dep_ in ("nsubj", "nsubjpass") and t.head.i > t.i:
            span = [x for x in doc[t.i + 1: t.head.i] if not x.is_punct and x.i not in {c.i for c in t.subtree}]
            gaps.append((len(span), t.text, t.head.text))
    worst = max(gaps, default=(0, "", ""))
    m["subject_verb_gap"] = worst[0]
    m["head_delay"] = max(0, worst[0] - 6)
    if worst[0] > 10:
        flags.append(f"L1: {worst[0]} words between the subject '{worst[1]}' and its verb '{worst[2]}'")
    return m, flags


FEATURES = list(WEIGHTS)


def features(m: dict) -> dict[str, float]:
    """The weighted features from the measurements (echo_kept as a negative penalty)."""
    f = {k: float(m.get(k, 0.0)) for k in FEATURES}
    f["echo_kept"] = -f["echo_kept"]
    return f


def _total(m: dict, weights: dict[str, float] = WEIGHTS) -> float:
    return -sum(weights[k] * v for k, v in features(m).items())


def check(line: str, sanskrit: str | None = None, repeats: list[list[str]] | None = None) -> dict:
    """{"metrics": measurements, "flags": problems a reader can act on}: the line checks without a
    ranking total (module docstring). Raises ValueError on an empty line."""
    if not isinstance(line, str) or not line.strip():
        raise ValueError("check: the line must be a non-empty string")
    m, flags = measure(line, sanskrit_measures(sanskrit) if sanskrit else None, repeats)
    return {"metrics": m, "flags": flags}


def score(line: str, sanskrit: str | None = None, repeats: list[list[str]] | None = None) -> dict:
    """{"total": higher is better, "metrics": measurements, "flags": problems a reader can act on}."""
    sk = sanskrit_measures(sanskrit) if sanskrit else None
    return _score(line, sk, repeats)


def _score(line: str, sk: dict | None, repeats) -> dict:
    m, flags = measure(line, sk, repeats)
    f = features(m)
    m["penalties"] = {k: round(WEIGHTS[k] * v, 3) for k, v in f.items() if WEIGHTS[k] and v}
    return {"total": round(_total(m), 4), "metrics": m, "flags": flags}


def rank(lines: list[str], sanskrit: str | None = None, repeats: list[list[str]] | None = None
         ) -> list[tuple[str, dict]]:
    """Versions of one line, best first. Without the Sanskrit, length is measured against the
    shortest version (L6: of two exact versions, the shorter)."""
    if sanskrit:
        sk = sanskrit_measures(sanskrit)
    else:
        shortest = min((sum(len(english_stress(w)) for w in re.findall(r"[\w'’āīūṛṝḷṅñṭḍṇśṣṃḥ]+", x))
                        for x in lines), default=0)
        sk = {"syllables": shortest} if shortest else None
    scored = [(x, _score(x, sk, repeats)) for x in lines]
    return sorted(scored, key=lambda p: -p[1]["total"])


# ---------------------------------------------------------------- calibration and evaluation
def load_pairs(path: Path) -> list[dict]:
    """Labelled set -> pairs {group, verse, better, worse, sanskrit, repeats}. Each item lists
    versions best first ("ranked"), optionally with explicit "pairs" [[better_i, worse_i], ...]."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for it in data["items"]:
        v = it["ranked"]
        pairs = it.get("pairs") or [[i, j] for i in range(len(v)) for j in range(i + 1, len(v))]
        for i, j in pairs:
            out.append({"group": it.get("group", ""), "verse": it["verse"], "better": v[i], "worse": v[j],
                        "sanskrit": it.get("sanskrit"), "repeats": it.get("repeats")})
    return out


def _pair_features(pairs: list[dict]):
    import numpy as np
    cache: dict = {}

    def feat(line, sk, rep):
        key = (line, sk, json.dumps(rep))
        if key not in cache:
            m, _ = measure(line, sanskrit_measures(sk) if sk else None, rep)
            cache[key] = m
        return cache[key]
    rows = []
    for p in pairs:
        a = feat(p["better"], p["sanskrit"], p["repeats"])
        b = feat(p["worse"], p["sanskrit"], p["repeats"])
        fa, fb = features(a), features(b)
        rows.append([fb[k] - fa[k] for k in FEATURES])  # positive where the worse line is worse
    return np.asarray(rows, dtype=float)


# Weights set by principle, not fitted: no rule by stock (§1.4); a line that is not English loses to
# any wordy line (L6, "never from dropping function words English needs"; LPA 23641 "they are not
# English") — 3 per tenth below 28% function words, more than the largest length penalty measured;
# an echo the Sanskrit's repeated root asks for (L4) outweighs length, because L6 prefers the shorter
# of two exact versions "unless the longer keeps a feature the shorter drops" — 0.5 kept and 0.5
# lost, a swing of 1.0 per echo, about fifteen syllables on a 44-syllable verse.
FIXED = {"latinate_share": 0.0, "telegraphic": 3.0, "echo_kept": 0.5, "echo_lost": 0.5}


def fit(X, lam: float = 0.01, fixed: dict[str, float] = FIXED, iters: int = 4000) -> dict[str, float]:
    """Pairwise logistic regression: P(better ranks first) = σ(w·x), x = f(worse) − f(better);
    w ≥ 0 (each feature is a penalty by construction), L2 penalty lam·|w|² on features scaled to
    [−1, 1]; the FIXED weights enter as an offset."""
    import numpy as np
    free = np.array([k not in fixed for k in FEATURES])
    wf = np.array([fixed.get(k, 0.0) for k in FEATURES])
    offset = X @ wf
    scale = np.maximum(np.abs(X).max(axis=0), 1e-9)[free]
    Z = X[:, free] / scale
    w = np.full(Z.shape[1], 0.1)
    for _ in range(iters):
        s = Z @ w + offset
        g = -(Z * (1 / (1 + np.exp(s)))[:, None]).mean(axis=0) + 2 * lam * w
        w = np.maximum(0.0, w - 0.5 * g)
    out = wf.copy()
    out[free] = w / scale
    return dict(zip(FEATURES, out.tolist()))


def evaluate(pairs: list[dict], weights: dict[str, float] | None = None) -> dict:
    """Pairwise accuracy (ties count as wrong) overall and per group, with the misranked pairs."""
    import numpy as np
    X = _pair_features(pairs)
    w = np.array([(weights or WEIGHTS)[k] for k in FEATURES])
    s = X @ w
    ok = s > 0
    groups: dict[str, list[int]] = {}
    for p, k in zip(pairs, ok):
        groups.setdefault(p["group"], []).append(int(k))
    wrong = [{"verse": p["verse"], "better": p["better"][:90], "worse": p["worse"][:90], "margin": round(float(x), 3)}
             for p, x, k in zip(pairs, s, ok) if not k]
    return {"pairs": len(pairs), "accuracy": round(float(ok.mean()), 3),
            "by_group": {g: f"{sum(v)}/{len(v)}" for g, v in groups.items()}, "wrong": wrong}


def cross_validate(pairs: list[dict], lam: float = 0.01) -> dict:
    """Leave-one-verse-out: weights fitted without a verse's pairs, then tested on them."""
    import numpy as np
    X = _pair_features(pairs)
    verses = sorted({p["verse"] for p in pairs})
    ok = np.zeros(len(pairs), dtype=bool)
    for v in verses:
        test = np.array([p["verse"] == v for p in pairs])
        w = fit(X[~test], lam)
        ok[test] = X[test] @ np.array([w[k] for k in FEATURES]) > 0
    groups: dict[str, list[int]] = {}
    for p, k in zip(pairs, ok):
        groups.setdefault(p["group"], []).append(int(k))
    return {"accuracy": round(float(ok.mean()), 3), "by_group": {g: f"{sum(v)}/{len(v)}" for g, v in groups.items()}}


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("score", "check"):
        s = sub.add_parser(name)
        s.add_argument("line")
        s.add_argument("--sanskrit")
        s.add_argument("--repeats", help="JSON list of word groups")
    for name in ("eval", "calibrate"):
        e = sub.add_parser(name)
        e.add_argument("path")
        e.add_argument("--lam", type=float, default=0.01)
    a = ap.parse_args()
    if a.cmd in ("score", "check"):
        fn = score if a.cmd == "score" else check
        print(json.dumps(fn(a.line, a.sanskrit, json.loads(a.repeats) if a.repeats else None),
                         ensure_ascii=False, indent=1))
        return 0
    pairs = load_pairs(Path(a.path))
    if a.cmd == "eval":
        t = time.time()
        print(json.dumps(evaluate(pairs), ensure_ascii=False, indent=1))
        print(json.dumps({"seconds": round(time.time() - t, 2)}))
        return 0
    w = fit(_pair_features(pairs), a.lam)
    print(json.dumps({"weights": {k: round(v, 3) for k, v in w.items()},
                      "train": evaluate(pairs, w), "loo_verse": cross_validate(pairs, a.lam)},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
