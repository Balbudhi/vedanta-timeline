#!/usr/bin/env python3
"""English candidates for one sense, generated widely and then judged by code (plan §7.1 T1;
ENGLISH_CRAFT §2 steps 2–4). The model sees only the options that pass.

    select(sense, root=None, k=6) -> [{word, pos, definition, source, locus, score, why, found_by,
                                       zipf, stress, origin, register}]

sense = {"senses": [{"words": "<2–4 plain English words>", "pos": "noun|verb|adjective|adverb|participle|…",
                     "heads": ["<dictionary headword>", …] (optional)}, …],
         "image": "<root image>" | None, "remembered": [str], "search": str (used when "senses" is absent)}

The senses are read as the meaning call writes them (variants()): articles, conjunctions and
auxiliaries dropped ("the moon", "been conquered"); light verbs read through to the noun's verb ("have
knowledge of" → know, "give nourishment" → nourish; the noun itself only searched); "free from X" a
negation of X, while "do not X" for a verb is X (the line carries the negation); "one who X" its
attested agent noun; "X one" the adjective; -ly adverbs dropped; "X and Y" both; the head noun of
"tree leaves" (the modifier of a generic head: "hearing faculty"); the verb of "reached the sun".
Closed-class senses ("and also"/particle) have no English word to find. Each remembered word is a
further query and context, and its normalised words and negations are candidates; `heads` are the
sense's own words. A remembered word or head that is itself in the dictionaries and whose definition
fits the sense in context passes whatever its score (the recall floor; never a bad register, an
obsolete sense of a common word or the opposite of the sense).

Generation (every channel feeds one pool; how a word was found is not evidence that it fits):
  meaning    the semantic index (english_bench: 872k definitions, qwen3-embedding), per sense, restricted
             to definitions of the sense's part of speech; the sense's own words and their lemmas;
  rare       the same search restricted to senses tagged archaic, literary, poetic, dated, biblical,
             rare or obsolete, so an exact uncommon word is not crowded out by common near-misses;
  thesaurus  sense-level synonyms (OEWN synsets, Wiktionary sense synonyms) of the sense's own words and
             of the best hits, taken only from their senses that match; Roget and Moby co-members;
  reverse    english.english_table (reverse dictionary over the definitions, with agent nouns,
             participles and negations derived from attested forms);
  negation   for a negated sense ("not deluded", "free of desire", or one negative word such as
             "unbewildered"), the attested un-/in-/non-/-less formations of what it negates;
  image      the semantic index searched with the root image;
  root-echo  english_roots.by_sanskrit (cognates and shared-PIE-root words);
  remembered the meaning call's remembered words (grammatical wrappers such as "I", "having", "is"
             removed).
A candidate the index lacks (rare words, 'undeluded') is judged from its english.db entries, embedded on
demand like the index's documents (one batched call, cached in bench/select/).

Scoring (every candidate the same way, remembered words included): the candidate's definitions of the
sense's part of speech are compared with each sense query; the best one is the `definition` shown
(the matching sense, not the first). A logistic score (WEIGHTS, fitted on the labelled dev half of
the ch15 sample) combines: that similarity relative to the best definition in the whole index for
the sense; similarity to the sense's context (each sense blended with the senses that paraphrase it,
so a one-word sense such as "course" is read as "flow of activity", not "route"); a sense-matched
thesaurus link and list links; mutual definitional reference (the candidate's definition glosses it
by a sense word, or a sense word's matching definition glosses it by the candidate); being the sense's
own word; current frequency (a word below Zipf 2.5 with no register tag is penalised; archaic,
literary, poetic, dated and biblical senses are allowed); an obsolete sense; the mishearing risk
(ENGLISH_CRAFT step 4: the word's first sense in this part of speech, Wiktionary's first, is far from
the matched one); a root echo only when the cognate's current sense itself fits (Aurobindo, LPA 23731:
"what matters is what the word means"; √bhuj's bight and buy, √muc's meek fail). Rules fixed by design
(FIXED, not fitted): bad registers (slang, informal, derogatory, dialect …) never pass; a technical
domain of an uncommon word, a multiword candidate that merely contains a sense word ("nose job"), and
an obsolete sense of a common word ('arrest' "to stay") are penalised; the root image is a bonus.
Polarity: for a negated sense only a negative word about what is negated passes ('undeluded', never
'naive'); a negative word whose base is the sense ('imperishable' for "perishable") is dropped.
Multiword candidates must be dictionary headwords and occur in books (Google Ngram, cached). Below
THRESHOLD a candidate is dropped (fewer options is better than junk); inflections of a shown word are
merged; a verb shown for a participle sense is given as the participle.

Measured (eval_candidates.py, 2026-11-10) on the meaning call's own output for ch15-v5: every content
word and compound member, 294 inputs, exactly as the pipeline passes them; dev half for fitting and
the threshold, test half held out. See the report printed by `eval_candidates.py run`. About 0.25 s
an input once the index is loaded (about 3 s for the first call).
"""
from __future__ import annotations

import functools
import math
import re
import sqlite3
import sys
import threading
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import english_bench as B  # noqa: E402

CACHE = B.BENCH / "select"
META = CACHE / "meta.npz"
EMB_CACHE = CACHE / "embed_cache.sqlite"
DOC_PREFIX = ""  # index documents are embedded without an instruction ("hw (pos): definition")

# ---------------------------------------------------------------- parts of speech and tags
N, V, A, R, PH = 1, 2, 3, 4, 5
POS_NAME = {N: "noun", V: "verb", A: "adj", R: "adv", PH: "phrase", 0: "other"}
SENSE_POS = {"noun": {N}, "n": {N}, "verb": {V}, "v": {V}, "adj": {A, PH}, "adjective": {A, PH}, "a": {A, PH},
             "adv": {R, PH}, "adverb": {R, PH}, "participle": {V, A}, "part": {V, A}}

TAGS = ("archaic", "obsolete", "rare", "literary", "poetic", "dated", "biblical", "uncommon",
        "slang", "informal", "colloquial", "derogatory", "vulgar", "offensive", "Internet", "nonstandard",
        "euphemistic", "humorous", "childish", "sarcastic", "slur", "proscribed", "neologism", "nonce-word",
        "dialectal", "provincial", "historical", "idiomatic", "figurative", "ethnic", "regional", "scottish")
BIT = {t: 1 << i for i, t in enumerate(TAGS)}
RARE_OK = ("archaic", "literary", "poetic", "dated", "biblical", "rare", "uncommon")  # step 3b: do not disqualify
OBSOLETE = BIT["obsolete"]
BAD = ("slang", "informal", "colloquial", "derogatory", "vulgar", "offensive", "Internet", "nonstandard",
       "euphemistic", "humorous", "childish", "sarcastic", "slur", "proscribed", "neologism", "nonce-word",
       "dialectal", "provincial", "ethnic", "regional", "scottish")
RARE_MASK = sum(BIT[t] for t in RARE_OK)
BAD_MASK = sum(BIT[t] for t in BAD)
SHOWN_TAGS = ("archaic", "obsolete", "rare", "literary", "poetic", "dated", "biblical", "uncommon", "formal")
DOMAIN = re.compile(r"^\((?:[a-z ]*\b(?:anatomy|physics|chemistry|biochemistry|biology|botany|zoology|medicine|"
                    r"pathology|computing|computer science|mathematics|statistics|law|music|geology|astronomy|"
                    r"linguistics|grammar|economics|finance|military|nautical|electronics|genetics|psychology|"
                    r"physiology|sports?|baseball|cricket|football|golf|tennis|chess|card games?|printing|"
                    r"photography|logic|philosophy|theology|mythology|religion|Christianity|Islam|Judaism|"
                    r"Hinduism|Buddhism|biology|ecology|meteorology|mineralogy|architecture|engineering|"
                    r"telecommunication|cosmology|geometry|algebra|trigonometry|optics|acoustics)\b[a-z ]*)\)", re.I)


def pos_code(raw: str | None) -> int:
    p = (raw or "").lower().strip()
    if p in ("n", "noun", "pl.") or p.startswith("n.") or p.startswith("n "):
        return N
    if p in ("v", "verb") or p.startswith("v.") or p.startswith("v "):
        return V
    if p in ("a", "s", "adj", "adj.", "num", "det") or p.startswith("a.") or p.startswith("p. p") or p.startswith("p. a") \
            or p.startswith("p.a") or p.startswith("p. pr"):
        return A
    if p in ("r", "adv") or p.startswith("adv"):
        return R
    if p in ("phrase", "prep_phrase"):
        return PH
    return 0


def tag_bits(tags: str | None) -> int:
    out = 0
    for t in (tags or "").split(","):
        t = t.strip()
        if t in BIT:
            out |= BIT[t]
        elif t.lower() in BIT:
            out |= BIT[t.lower()]
    return out


def tag_names(bits: int, names=TAGS) -> list[str]:
    return [t for t in names if bits & BIT.get(t, 0)]


# ---------------------------------------------------------------- data: index metadata, connections
_TL = threading.local()
_LOCK = threading.Lock()


def _db() -> sqlite3.Connection:
    if not hasattr(_TL, "db"):
        _TL.db = sqlite3.connect(f"file:{B.DB}?mode=ro", uri=True, check_same_thread=False)
    return _TL.db


_META: dict = {}
_META_LOCK = threading.Lock()


def _meta() -> dict:
    """Per index row: part of speech, tag bits, source, definition id, headword; and headword → rows.
    Built once from english.db (a few seconds) and cached next to the index. One thread builds it:
    the pipeline's workers must not load the 3.5 GB matrix twice."""
    if not _META:
        with _META_LOCK:
            if not _META:
                _META.update(_build_meta())
    return _META


def _build_meta() -> dict:
    rows, mat = B._index()
    n = len(rows)
    if META.exists():
        z = np.load(META)
        if int(z["n"]) == n:
            pos, bits, src = z["pos"], z["bits"], z["src"]
        else:
            pos = None
    else:
        pos = None
    if pos is None:
        ids = {r[0]: i for i, r in enumerate(rows)}
        pos = np.zeros(n, np.int8)
        bits = np.zeros(n, np.uint32)
        src = np.zeros(n, np.int8)
        code = {"oewn2025": 0, "webster1913": 1, "wiktionary": 2}
        for did, p, s, t in sqlite3.connect(str(B.DB)).execute(
                "select id, pos, source, tags from defs where source in ('oewn2025','webster1913','wiktionary')"):
            i = ids.get(did)
            if i is not None:
                pos[i], bits[i], src[i] = pos_code(p), tag_bits(t), code[s]
        CACHE.mkdir(parents=True, exist_ok=True)
        np.savez(META, n=n, pos=pos, bits=bits, src=src)
    by_hw: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        by_hw[r[1]].append(i)
    did = np.fromiter((r[0] for r in rows), dtype=np.int64, count=n)
    return {"rows": rows, "mat": mat, "pos": pos, "bits": bits, "src": src, "did": did,
            "by_hw": {k: np.asarray(v, np.int64) for k, v in by_hw.items()}}


@functools.lru_cache(maxsize=32)
def _pos_mask(codes: frozenset) -> np.ndarray:
    pos = _meta()["pos"]
    return np.isin(pos, list(codes))


@functools.lru_cache(maxsize=32)
def _rare_mask(codes: frozenset) -> np.ndarray:
    m = _meta()
    return _pos_mask(codes) & ((m["bits"] & np.uint32(RARE_MASK | OBSOLETE)) != 0)


def _embed(texts: list[str], query: bool) -> np.ndarray:
    """Unit vectors for `texts` (sense queries with the index's instruction, or documents), cached."""
    import ollama
    key = [("Q:" if query else "D:") + t for t in texts]
    out: dict[str, np.ndarray] = {}
    CACHE.mkdir(parents=True, exist_ok=True)
    if not hasattr(_TL, "emb"):
        _TL.emb = sqlite3.connect(str(EMB_CACHE), check_same_thread=False, timeout=30)
        _TL.emb.execute("create table if not exists e(k text primary key, v blob)")
    c = _TL.emb
    for k in key:
        r = c.execute("select v from e where k=?", (k,)).fetchone()
        if r:
            out[k] = np.frombuffer(r[0], dtype=np.float16).astype(np.float32)
    todo = [k for k in dict.fromkeys(key) if k not in out]
    if todo:
        inst = "Instruct: Given a description of a meaning, retrieve dictionary definitions that express it\nQuery: "
        inp = [(inst + k[2:]) if k.startswith("Q:") else DOC_PREFIX + k[2:] for k in todo]
        vecs = np.asarray(ollama.Client().embed(model=B.MODEL, input=inp)["embeddings"], dtype=np.float32)
        vecs /= np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-9
        with _LOCK:
            for k, v in zip(todo, vecs):
                out[k] = v
                c.execute("insert or replace into e values(?,?)", (k, v.astype(np.float16).tobytes()))
            c.commit()
    return np.stack([out[k] for k in key])


# ---------------------------------------------------------------- the sense
WRAP = re.compile(r"^(?:(?:i|we|they|he|she|it|you|one|who|which|that|those|these|this|the|a|an|and|or|but|"
                  r"by|in|with|than|from|as|of|having|has|have|had|been|being|is|are|was|were|be|am|to|"
                  r"do|does|did|will|shall|should|must|may|can|could|would|after|whose)\s+)+", re.I)
NEG_HEAD = re.compile(r"^(?:not|never|no|without|free (?:of|from)|lacking|devoid of)\s+", re.I)
NEG_DEF = re.compile(r"(?:^|[;:,(]\s*|\b(?:that|which|who) (?:is|are|does|do) )(?:not|never|without|free from|free of|"
                     r"lacking|devoid of|incapable of|no longer)\b|\bnot\s+(?:\w+ed|\w+ing|\w+able|\w+ible)\b", re.I)
NEG_PREFIX = re.compile(r"^(?:un|in|im|ir|il|non-?|never-?)(?=[a-z]{3,})")


def strip_wrappers(text: str) -> str:
    t = re.sub(r"\s+", " ", (text or "").strip().strip(".;,")).strip()
    t2 = WRAP.sub("", t).strip()
    return t2 or t


CLOSED_POS = {"particle", "pronoun", "conjunction", "preposition", "prep", "conj", "det", "determiner",
              "interjection", "indeclinable"}
DET = r"(?:the|a|an|this|that|these|those|its|his|her|their|my|our|your|some|any|such)"
LEAD = re.compile(r"^(?:(?:and|also|or|but|nor|in|by|with|as|through|from|among|to|at|on|for|than)\s+|"
                  + DET + r"\s+)+")
AUX = re.compile(r"^(?:(?:been|being|become|becomes|became|becoming|is|are|was|were|be|am|will|shall)\s+)+")
LIGHT = re.compile(r"^(?:have|has|having|had|give|gives|giving|gave|given|make|makes|making|made|take|takes|"
                   r"taking|taken|took|keep|keeps|keeping|kept|get|gets|getting|got|hold|holds|holding|held|"
                   r"feel|feels|feeling|felt|do|does|doing|did)\s+(?:" + DET + r"\s+)?(.+)$")
NEG_LEAD = re.compile(r"^(?:do not|does not|did not|not|never|no|without|free (?:of|from)|lacking|devoid of|"
                      r"absence of|negation of|bereft of|void of)\s+(.+)$")
AGENT_PAT = re.compile(r"^(?:one|someone|he|she|the one|a person|person|something|that|those)\s+"
                       r"(?:who|that|which)\s+(.+)$")
TAIL = re.compile(r"\s+(?:of|to|for|in|on|with|as|by|from|among)\s*$")
GENERIC = {"faculty", "faculties", "organ", "organs", "part", "parts", "thing", "things", "kind", "sort", "state",
           "act", "quality", "power", "powers", "means", "matter"}
PARTICLES = {"away", "up", "out", "off", "in", "on", "back", "down", "over", "forth", "about", "around"}
NOUN_SUFFIX = (("ledge", ""), ("ment", ""), ("ence", "e"), ("ance", "e"), ("ation", "e"), ("ation", ""),
               ("ion", "e"), ("ion", ""), ("ure", "e"), ("al", ""), ("ing", ""), ("ing", "e"))


def _clean(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z'\- ]", " ", (t or "").lower())).strip()


def _known(w: str) -> bool:
    m = _meta()["by_hw"]
    return w in m or any(lem in m for lem in lemmas_of(w))


def _has_pos(w: str, code: int) -> bool:
    m = _meta()
    for hw in (w, *lemmas_of(w)):
        rows = m["by_hw"].get(hw)
        if rows is not None and np.any(m["pos"][rows] == code):
            return True
    return False


def _deadverb(t: str) -> str:
    """Drop -ly adverbs ("thoroughly bewildered", "perceive mentally", "widely known")."""
    out = []
    for w in t.split():
        if len(w) >= 6 and w.endswith("ly") and not _has_pos(w, A) and any(
                _known(b) for b in (w[:-2], w[:-3] + "y", w[:-2] + "e", w[:-1])):
            continue
        out.append(w)
    return " ".join(out) or t


def verbs_of(noun: str) -> list[str]:
    """Verbs a noun is made from ('knowledge' → know, 'nourishment' → nourish, 'residence' → reside)."""
    out = [lem for lem in lemmas_of(noun) if _has_pos(lem, V)]
    for suf, add in NOUN_SUFFIX:
        if noun.endswith(suf) and len(noun) - len(suf) >= 3:
            v = noun[: -len(suf)] + add
            if _has_pos(v, V):
                out.append(v)
    if not out and _has_pos(noun, V):    # 'experience' is its own verb; 'effort', 'knowledge' are not
        try:
            from lemminflect import getAllInflections
            if getAllInflections(noun, upos="VERB"):
                out = [noun]
        except Exception:  # noqa: BLE001
            pass
    return list(dict.fromkeys(out))


def agents_of(verb: str) -> list[str]:
    """Attested agent nouns of a verb ('know' → knower, 'make' → maker, 'rule' → ruler)."""
    cands = {verb + "er", verb + "r", verb + verb[-1] + "er", verb[:-1] + "ier" if verb.endswith("y") else verb + "er"}
    return [c for c in sorted(cands) if _has_pos(c, N)]


def variants(words: str, pos: str) -> list[dict]:
    """The sense as the meaning call wrote it, plus normalised readings, each a scoring row
    {words, pos, neg, own}: articles, conjunctions and auxiliaries dropped ("the moon" → moon,
    "been conquered" → conquered); light verbs read through to their noun and its verb ("have knowledge
    of" → knowledge, know); "free from X" a negation of X (for a verb, "do not X" is X: the line
    carries the negation); "one who X" its attested agent noun; "X one" the adjective X; -ly adverbs
    dropped; "X and Y" both; the head noun of "tree leaves", "shining light". `own`: the row is the
    sense itself, so a candidate equal to it is the sense's own word."""
    pos = (pos or "").lower().strip()
    rows: list[dict] = []

    def add(text, p, neg=None, own=True, gen=False):
        text = text.strip()
        if text and not any(r["words"] == text and r["pos"] == p for r in rows):
            rows.append({"words": text, "pos": p, "neg": neg, "own": own and not gen, "gen": gen})

    t0 = _clean(words)
    if not t0:
        return rows
    neg0 = None
    mm = NEG_LEAD.match(t0)
    if mm and pos not in ("verb",):
        neg0 = mm.group(1)
    elif not mm:
        neg0 = _neg_base(t0)
    add(t0, pos, neg0)

    def walk(t, p, depth=0):
        if depth > 3 or not t:
            return
        t = TAIL.sub("", LEAD.sub("", t)).strip()
        t = re.sub(r"\s+in number$", "", t)
        m = NEG_LEAD.match(t)
        if m:
            core = m.group(1)
            if p == "verb":            # "do not perceive": the candidates are for perceive
                walk(core, p, depth + 1)
            else:
                add(t, p, core)
            return
        m = LIGHT.match(t)
        causative = m and re.match(r"^(?:make|makes|making|made)\s", t) and " " not in m.group(1) \
            and len(t.split()) == 2 and _has_pos(m.group(1), V) and not m.group(1).endswith(("ed", "en"))
        # ("makes shine" is causative; "making an effort", with a determiner, is a light verb)
        if m and not causative and m.group(1).split()[0] not in PARTICLES and _known(m.group(1).split()[0]):
            rest = TAIL.sub("", m.group(1)).strip()
            first = rest.split()[0]
            if p in ("verb", "participle") and " " not in rest and _has_pos(rest, N) \
                    and not rest.endswith(("ed", "en", "ing")):
                for v in verbs_of(rest):      # "have knowledge" → know, "give nourishment" → nourish
                    add(v, "verb")
                add(rest, "noun", gen=True)   # searched and read as context, not offered for a verb
                return
            if p in ("verb", "participle") and rest.endswith(("ed", "en")) and " " not in rest:
                for lem in lemmas_of(rest):    # "keep supported" → support
                    if _has_pos(lem, V):
                        add(lem, "verb")
            walk(rest, p, depth + 1)
            return
        t2 = AUX.sub("", t).strip()
        if t2 != t:
            return walk(t2, p, depth + 1)
        m = AGENT_PAT.match(t)
        if m:
            v = m.group(1).split()[0]
            for lem in (v, *lemmas_of(v)):
                for a in agents_of(lem):
                    add(a, "noun")
            return
        t3 = _deadverb(t)
        if t3 != t:
            return walk(t3, p, depth + 1)
        parts = [x.strip() for x in re.split(r"\s+(?:and|or)\s+|,", t) if x.strip()]
        if len(parts) > 1:
            for x in parts:
                walk(x, p, depth + 1)
            return
        ws = t.split()
        if len(ws) >= 2 and ws[-1] in ("one", "ones", "thing", "things"):
            add(" ".join(ws[:-1]), "adj")      # "perishable one"
            return
        add(t, p)
        if " of " in t or " among " in t:      # "knower of the Vedas" → knower (generation and context)
            head = re.split(r"\s+(?:of|among)\s+", t)[0]
            add(head, p, own=bool(re.search(r"(?:er|or|ist)$", head)))
        elif len(ws) in (2, 3) and p == "noun" and ws[-1] not in ("place", "places", "time", "way"):
            if ws[-1] in GENERIC:               # "hearing faculty" → hearing (not 'faculties')
                add(" ".join(ws[:-1]), "noun")
            else:
                add(ws[-1], "noun")             # "tree leaves" → leaves, "shining light" → light
        elif len(ws) >= 2 and p in ("verb", "participle") and _has_pos(ws[0], V) and ws[1] not in PARTICLES \
                and not LIGHT.match(t):
            add(ws[0], p)                        # "reached the sun" → reached; not "come" for "come back"

    walk(t0, pos)
    return rows[:8]


def _senses(sense: dict) -> list[dict]:
    """Scoring rows for the senses (closed-class senses such as "and also" have no English word to
    find), with `codes` (parts of speech admitted), `neg` (what a negated sense negates) and `own`
    (the forms that count as the sense's own words). A sense's optional `heads` (dictionary-style
    English headwords) are own rows too."""
    out = []
    for s in sense.get("senses") or []:
        w = (s.get("words") or "").strip()
        pos = (s.get("pos") or "").lower().strip()
        if pos in CLOSED_POS:
            continue
        rows = variants(w, pos) if w else []
        for h in s.get("heads") or []:
            h = _clean(h)
            if h and not any(r["words"] == h for r in rows):
                rows.append({"words": h, "pos": pos, "neg": _neg_base(h), "own": True, "head": True})
        out += rows
    if not out and sense.get("search") and not sense.get("senses"):
        out = variants(sense["search"], "")
    seen, rows = set(), []
    for r in out:
        if (r["words"], r["pos"]) in seen:
            continue
        seen.add((r["words"], r["pos"]))
        r["codes"] = _codes(r["pos"])
        r.setdefault("gen", False)
        r["own_forms"] = (_parts(r["words"]) | {lem for x in _parts(r["words"]) for lem in lemmas_of(x)
                                                if regular_form(x, lem)}) if r["own"] else set()
        rows.append(r)
    return rows[:10]


def _remembered(sense: dict) -> list[str]:
    out = []
    for w in (sense.get("remembered") or [])[:8]:
        t = _clean(strip_wrappers(w))
        t = LEAD.sub("", t).strip()
        if t and len(t.split()) <= 4 and t not in ("and", "as", "thus", "also", "not"):
            out.append(t)
    return list(dict.fromkeys(out))


def _codes(pos: str) -> frozenset:
    return frozenset(SENSE_POS.get(pos, {N, V, A, R, PH, 0}))


def negated(text: str) -> bool:
    return bool(NEG_HEAD.match(text.strip())) or bool(re.search(r"\b(?:not|never|without)\b", text, re.I))


def contexts(qs: np.ndarray, extra: np.ndarray | None = None) -> np.ndarray:
    """Each sense's query blended with the other senses (and the remembered words, `extra`) in
    proportion to how close they are: queries that paraphrase one meaning ("course"; "flow of
    activity"; remembered "radiance" for "shining light") disambiguate each other, unrelated senses of
    one word ("maker"; "end of the Vedas") leave each other alone."""
    allq = qs if extra is None or not len(extra) else np.vstack([qs, extra])
    sim = qs @ allq.T
    w = np.clip((sim - 0.35) / 0.65, 0.0, 1.0)
    w[np.arange(len(qs)), np.arange(len(qs))] = 1.0
    c = w @ allq
    return c / (np.linalg.norm(c, axis=1, keepdims=True) + 1e-9)


def _neg_base(text: str) -> str | None:
    """A sense written as one negative word ('unbewildered', 'deathless') negates its base."""
    t = text.strip().lower()
    return negative_word(t) if re.fullmatch(r"[a-z-]+", t) else None


def neg_core(text: str) -> str:
    return re.sub(r"\b(?:not|never|no|without|free (?:of|from)|lacking|devoid of)\s+", "", text, flags=re.I).strip()


# ---------------------------------------------------------------- word facts
@functools.lru_cache(maxsize=200000)
def zipf(word: str) -> float:
    from wordfreq import zipf_frequency
    return zipf_frequency(word, "en")


@functools.lru_cache(maxsize=100000)
def lemmas_of(form: str) -> tuple[str, ...]:
    """Dictionary lemmas a form inflects (released → release), from english.db's inflection table."""
    rs = _db().execute("select distinct lower(lemma) from inflections where form=? limit 6", (form,)).fetchall()
    return tuple(r[0] for r in rs if r[0] and r[0] != form)


class Defs:
    """One word's definitions with their vectors: its index rows, else (fallback) its english.db
    entries embedded on demand like the index's documents. `via_lemma`: the rows are the lemma's
    (released → release)."""
    __slots__ = ("word", "hw", "vec", "pos", "bits", "src", "did", "text", "via_lemma")

    def __init__(self, word, hw, vec, pos, bits, src, did, text, via_lemma):
        self.word, self.hw, self.vec, self.pos, self.bits = word, hw, vec, pos, bits
        self.src, self.did, self.text, self.via_lemma = src, did, text, via_lemma

    def having(self, codes: frozenset) -> np.ndarray:
        return np.nonzero(np.isin(self.pos, list(codes)))[0]

    def dominant(self, codes: frozenset) -> int | None:
        """The first sense in this part of speech as a reader hears it: Wiktionary's first (its
        editors put the main current sense first), else OEWN's, else Webster's or GCIDE's. (OEWN rows
        are in synset order, not by frequency: its first 'duet' is "two items of the same kind".)"""
        ok = self.having(codes)
        if not len(ok):
            return None
        rank = {2: 0, 0: 1, 1: 2, 3: 3}
        return int(min(ok, key=lambda i: (rank[int(self.src[i])], int(self.did[i]))))


SRC_CODE = {"oewn2025": 0, "webster1913": 1, "wiktionary": 2, "gcide": 3}
_FALLBACK: dict[str, Defs | None] = {}


def regular_form(form: str, lemma: str) -> bool:
    """A form lemminflect knows for the lemma ('released' of release); not a stray spelling the
    inflection table carries ('reache', 'taked', 'goe')."""
    try:
        from lemminflect import getAllInflections
        known = getAllInflections(lemma)
    except Exception:  # noqa: BLE001
        return True
    if known:
        return any(form in fs for fs in known.values())
    stem = lemma[:-1] if lemma.endswith("e") else lemma   # a word lemminflect lacks ('vedas', 'befreed')
    return form in (lemma + "s", lemma + "es", lemma + "d", lemma + "ed", stem + "ing", stem + "ed")


def word_defs(word: str) -> Defs | None:
    """The word's definitions from the index (or, for a regular inflection, its lemma's), else from
    the fallback store."""
    m = _meta()
    for hw, via in ((word, False), *((lem, True) for lem in lemmas_of(word) if regular_form(word, lem))):
        rows = m["by_hw"].get(hw)
        if rows is not None and len(rows):
            return Defs(word, hw, m["mat"][rows], m["pos"][rows], m["bits"][rows], m["src"][rows], m["did"][rows],
                        [def_text(int(i)) for i in rows], via)
    return _FALLBACK.get(word)


def prefetch(words: list[str], limit: int = 40) -> None:
    """Embed the english.db entries of candidates the index lacks (rare words, un-/-less formations
    such as 'undeluded'), in one batched and cached call."""
    m = _meta()
    want = [w for w in words if w not in _FALLBACK and not any(
        h in m["by_hw"] for h in (w, *lemmas_of(w)))][:limit]
    if not want:
        return
    db = _db()
    found: dict[str, list] = {}
    for w in want:
        for hw, via in ((w, False), *((lem, True) for lem in lemmas_of(w) if regular_form(w, lem))):
            rs = db.execute("select id, pos, source, tags, definition from defs where hw=? and source in "
                            "('oewn2025','webster1913','wiktionary','gcide') order by id limit 16", (hw,)).fetchall()
            rs = [r for r in rs if r[4] and len(r[4]) >= 8 and not B.FORM_OF.match(r[4])]
            if rs:
                found[w] = (hw, via, rs)
                break
        else:
            _FALLBACK[w] = None
    docs = [f"{hw} ({r[1] or ''}): {r[4][:300]}" for hw, via, rs in found.values() for r in rs]
    if not docs:
        return
    vecs = _embed(docs, query=False)
    k = 0
    for w, (hw, via, rs) in found.items():
        n = len(rs)
        _FALLBACK[w] = Defs(w, hw, vecs[k:k + n], np.array([pos_code(r[1]) for r in rs], np.int8),
                            np.array([tag_bits(r[3]) for r in rs], np.uint32),
                            np.array([SRC_CODE.get(r[2], 3) for r in rs], np.int8),
                            np.array([r[0] for r in rs], np.int64), [r[4] for r in rs], via)
        k += n


def def_text(i: int) -> str:
    return _meta()["rows"][i][2].split(": ", 1)[-1]


def locus_of(did: int) -> tuple[str, str]:
    r = _db().execute("select source, locus from defs where id=?", (int(did),)).fetchone()
    return (r[0], r[1] or "") if r else ("", "")


def negative_word(word: str) -> str | None:
    """The base of a negated word ('imperishable' → 'perishable', 'deathless' → 'death'), if the base
    is itself defined."""
    m = _meta()["by_hw"]
    w = word.lower()
    mm = NEG_PREFIX.match(w)
    if mm:
        base = w[mm.end():].lstrip("-")
        if base in m or lemmas_of(base):
            return base
    if w.endswith("less") and len(w) > 6:
        base = w[:-4]
        if base in m or lemmas_of(base):
            return base
    return None


NEG_FORMS = ("un{}", "in{}", "im{}", "ir{}", "il{}", "non{}", "non-{}", "{}less", "never-{}")


def negations(core: str) -> list[str]:
    """Attested negative formations of the core's content words ('deluded' → undeluded; 'desire' →
    desireless, undesiring …): ENGLISH_CRAFT step 3c, -less or un- on an attested base."""
    toks = [t for t in re.findall(r"[a-z][a-z'-]+", core.lower()) if t not in _STOP and len(t) > 2]
    bases = set(toks)
    for t in toks:
        bases.update(lemmas_of(t))
        try:
            from lemminflect import getAllInflections
            for forms in getAllInflections(t).values():
                bases.update(forms)
        except Exception:  # noqa: BLE001
            pass
    cands = sorted({f.format(b) for b in bases for f in NEG_FORMS})
    if not cands:
        return []
    q = f"select distinct hw from defs where hw in ({','.join('?' * len(cands))})"
    return [r[0] for r in _db().execute(q, cands)]


# ---------------------------------------------------------------- generation
def _top_words(scores: np.ndarray, mask: np.ndarray, k: int) -> list[tuple[str, float]]:
    rows = _meta()["rows"]
    s = np.where(mask, scores, -1.0)
    kk = min(len(s) - 1, k * 8)
    idx = np.argpartition(-s, kk)[:kk]
    idx = idx[np.argsort(-s[idx])]
    out, seen = [], set()
    for i in idx:
        if s[i] <= 0:
            break
        hw = rows[i][1]
        if hw not in seen:
            seen.add(hw)
            out.append((hw, float(s[i])))
            if len(out) >= k:
                break
    return out


def _thesaurus(seeds: list[tuple[str, np.ndarray, frozenset]]) -> dict[str, set[str]]:
    """word → the thesauri that link it to a seed. For OEWN/WordNet only the seed's senses that match
    the sense (cosine within 0.06 of the seed's best) contribute their synset members."""
    m = _meta()
    out: dict[str, set[str]] = defaultdict(set)
    db = _db()
    for seed, q, codes in seeds:
        rows = m["by_hw"].get(seed)
        if rows is not None and len(rows):
            ok = [i for i in rows if m["pos"][i] in codes]
            if ok:
                sims = m["mat"][ok] @ q
                top = float(sims.max())  # q is the sense blended with its context (_channels)
                good = [int(m["did"][i]) for i, s in zip(ok, sims) if s >= top - 0.06]
                for (syn, src) in db.execute(f"select synonyms, source from defs where id in ({','.join('?' * len(good))})",
                                             good):
                    for w in (syn or "").split(","):
                        w = w.strip().lower()
                        if w and w != seed:
                            out[w].add("synset")
        want = {POS_NAME[c] for c in codes}
        for syn, src, p in db.execute("select synonyms, source, pos from defs where hw=? and source in "
                                      "('roget1911','moby')", (seed,)):
            if src == "roget1911" and pos_code(p) not in codes and p:
                continue
            for w in (syn or "").split(","):
                w = w.strip().lower()
                if w and w != seed and len(w) < 40:
                    out[w].add("roget" if src == "roget1911" else "moby")
    return out


def _channels(senses, qs, ctx_q, img_q, sense: dict, root: str | None, rem_q=None):
    """The pool: word → {channel: detail}."""
    m = _meta()
    pool: dict[str, dict] = defaultdict(dict)
    allq = [qs] + ([img_q[None, :]] if img_q is not None else []) + ([rem_q] if rem_q is not None and len(rem_q) else [])
    scores = m["mat"] @ np.concatenate(allq).T  # (rows, senses + image + remembered)
    tops = []
    for j, s in enumerate(senses):
        codes = s["codes"]
        hits = _top_words(scores[:, j], _pos_mask(codes), 30 if s["own"] else 12)
        tops.append(hits[0][1] if hits else 0.0)
        for w, sc in hits:
            pool[w].setdefault("meaning", round(sc, 3))
        for w, sc in _top_words(scores[:, j], _rare_mask(codes), 10):
            pool[w].setdefault("rare", round(sc, 3))
    if img_q is not None:
        codes = frozenset().union(*[s["codes"] for s in senses])
        for w, sc in _top_words(scores[:, len(senses)], _pos_mask(codes), 12):
            pool[w].setdefault("image", round(sc, 3))
    if rem_q is not None and len(rem_q):  # each remembered word is a query too
        codes = frozenset().union(*[s["codes"] for s in senses])
        base = len(senses) + (1 if img_q is not None else 0)
        for r in range(len(rem_q)):
            for w, sc in _top_words(scores[:, base + r], _pos_mask(codes), 8):
                pool[w].setdefault("meaning", round(sc, 3))
    for s in senses:  # the sense's own words and their lemmas are always judged
        if s.get("head"):
            pool[s["words"]].setdefault("heads", s["words"])
        for h in _heads(s["words"]):
            for w in (h, *lemmas_of(h)):
                pool[w].setdefault("meaning", None)
    # thesaurus: the sense's own words (when they are headwords) and the best meaning hits
    seeds = []
    best = sorted(((w, d["meaning"]) for w, d in pool.items() if d.get("meaning")), key=lambda x: -x[1])[:3]
    for j, s in enumerate(senses):
        codes = s["codes"]
        heads = [h for h in _heads(s["words"]) if h in m["by_hw"]]
        qj = ctx_q[j]
        for h in dict.fromkeys(heads + [w for w, _ in best]):
            seeds.append((h, qj, codes))
    for w, srcs in _thesaurus(seeds).items():
        pool[w].setdefault("thesaurus", sorted(srcs))
    # reverse dictionary (a failing tool raises, as in pipeline.candidates: no silent loss of evidence)
    import english
    for s in senses:
        for r in english.english_table(s["words"], sense.get("image"), pos=s["pos"] or None, limit=12):
            pool[r["word"].lower()].setdefault("reverse", r.get("fit"))
    if root:
        import english_roots as er
        for r in er.by_sanskrit(root, limit=15):
            pool[r["word"].lower()].setdefault("root-echo", f"{r['link']}: {r.get('via', '')}"[:90])
    pos0 = next((s["pos"] for s in senses if not s.get("gen")), "")
    for t in _remembered(sense):
        pool[t].setdefault("remembered", t)
        if " " in t:  # "free from desire" → desireless; "has knowledge of" → know
            for r in variants(t, pos0)[1:]:
                if r["neg"]:
                    for w in negations(r["neg"]):
                        pool[w].setdefault("remembered", t)
                elif " " not in r["words"] and not r.get("gen"):
                    pool[r["words"]].setdefault("remembered", t)
    return pool, tops


def _heads(words: str) -> list[str]:
    """The sense's own English words that can seed the thesaurus: the whole phrase and each part
    between commas/'or', and its single content words when the sense is not negated."""
    parts = [p.strip().lower() for p in re.split(r",|;|\bor\b|/", words) if p.strip()]
    out = []
    for p in parts:
        p = strip_wrappers(p)
        out.append(p)
        if not negated(p):
            out += [t for t in re.findall(r"[a-z][a-z'-]+", p) if len(t) > 3 and t not in _STOP]
    return list(dict.fromkeys(out))


def negs_of(words: str) -> str | None:
    return neg_core(words) if negated(words) else _neg_base(words)


def _negates_core(base: str | None, core: str | None) -> bool:
    """un-X / X-less for a sense "not X" is the sense's own word ('undeluded' for "not deluded")."""
    if not base or not core:
        return False
    forms = {base, *lemmas_of(base)}
    return bool(forms & ({core.lower(), *lemmas_of(core.lower())}))


def _parts(words: str) -> set[str]:
    """The sense as written, split only at commas, 'or' and slashes ("sense of touch" stays whole),
    with the lemmas of single words ("is called" → called, call)."""
    out = {strip_wrappers(p.strip().lower()) for p in re.split(r",|;|\bor\b|/", words) if p.strip()}
    return out | {lem for p in out if " " not in p for lem in lemmas_of(p) if regular_form(p, lem)}


def _head_set(senses, qs, ctx_q) -> dict:
    """The sense's own words: as written (`words`), their content tokens and lemmas (`tokens`), and
    the short glosses of their matching definitions (`glossed`: 'release' → free, liberate, set free)."""
    m = _meta()
    words, tokens, glossed = set(), set(), set()
    for j, s in enumerate(senses):
        for h in _heads(s["words"]):
            words.add(h)
            for t in h.split():
                if t not in _STOP and len(t) > 2:
                    tokens.add(t)
                    tokens.update(lemmas_of(t))
        codes = s["codes"]
        qj = ctx_q[j]
        for h in list(words):
            for hw in (h, *lemmas_of(h)):
                rows = m["by_hw"].get(hw)
                if rows is None:
                    continue
                ok = rows[np.isin(m["pos"][rows], list(codes))]
                if not len(ok):
                    continue
                sims = m["mat"][ok] @ qj
                for i, sc in zip(ok, sims):
                    if sc >= float(sims.max()) - 0.05:
                        glossed.update(_glosses(def_text(int(i))))
    return {"words": words, "tokens": tokens, "glossed": glossed}


def _glosses(defn: str) -> set[str]:
    """Short glosses (≤3 words) in a definition's ;/,-list: 'To free or liberate; to set free.'
    → {free, liberate, set free}."""
    d = re.sub(r"\([^)]*\)|\[[^\]]*\]", "", defn.lower())
    out = set()
    for seg in re.split(r"[;,:.]|\bor\b", d):
        seg = strip_wrappers(seg.strip())
        seg = re.sub(r"^(?:to|a|an|the)\s+", "", seg).strip()
        if seg and len(seg.split()) <= 3 and re.fullmatch(r"[a-z][a-z' -]*", seg):
            out.add(seg)
    return out


def _defref(word: str, defn: str, heads: dict) -> float:
    """1 when the candidate's matched definition glosses it by one of the sense's own words, or a
    matching definition of a sense word glosses it by the candidate (mutual definitional reference)."""
    own = _glosses(defn)
    forms = {word, *lemmas_of(word)}
    if own & (heads["words"] | heads["tokens"]) or forms & heads["glossed"]:
        return 1.0
    return 0.0


_STOP = set("""with from into onto upon over under about through within without that this those these
what which whose there their them they thing things something someone person people one ones state
quality act being kind sort part""".split())


# ---------------------------------------------------------------- scoring
# Logistic weights over the features of feats(); fitted on the dev half of the ch15 sample
# (eval_candidates.py pool, then fit; ch15-v5 sample, 1736 labelled rows) and fixed here. THRESHOLD is
# the cut on the probability, chosen on the dev half (junk 10.0%, recall 94.0%, empty lists 4.3%).
WEIGHTS = {"bias": -4.24, "rel": -0.25, "ctx": 6.31, "thes": 0.49, "thes_list": 0.54, "chan": 0.36,
           "defref": 0.57, "low_freq": -0.4, "rare_tag": -0.51, "obsolete": 0.16, "mishear": -2.66,
           "phrase": -0.26, "echo": 0.38, "own": 1.55}
# Not fitted (fixed by design, because the labelled pool cannot estimate them without bias): a bad
# register or a technical domain is never shown; a multiword candidate that only contains a sense word
# ("nose job" for "nose") is a narrower thing; the root image is a bonus among words that already fit;
# an old sense of a common word is misheard (ENGLISH_CRAFT step 4).
FIXED = {"bad": -20.0, "domain": -3.0, "contains_head": -1.5, "image": 2.0, "old_sense": -3.0}
THRESHOLD = 0.81


NEG_FIT = 0.45  # a negated sense: the negative word's base (or its definition) must be about what is negated


def feats(word: str, info: dict, senses, qs, tops, img_q, neg_q, ctx_q, heads) -> dict | None:
    """Features of one candidate, or None when it has no definition of a sense's part of speech (or,
    for a negated sense, is not itself a negation of what the sense negates)."""
    d = word_defs(word)
    if d is None:
        return None
    base = negative_word(word)
    best = None
    for j, s in enumerate(senses):
        if s.get("gen"):
            continue
        codes = s["codes"]
        ok = d.having(codes)
        if not len(ok):
            continue
        sims = d.vec[ok] @ qs[j]
        # a sense in a bad register ('moon' "broadly, informal") gives way to a clean one nearly as close
        k = int(np.argmax(sims - 0.06 * ((d.bits[ok] & np.uint32(BAD_MASK)) != 0)))
        sim, i = float(sims[k]), int(ok[k])
        if neg_q is not None and neg_q[j] is not None:
            # "not deluded": only a negative word (un-/-less/non- on a base, or a definition that
            # negates) whose base or definition is about the negated core; never 'naive' or 'pure'
            word_neg = bool(base) or bool(NEG_DEF.search(d.text[i]))
            if not word_neg:
                continue
            fit = float(d.vec[i] @ neg_q[j])
            if base:
                bd = word_defs(base)
                if bd is not None and len(bd.vec):
                    fit = max(fit, float((bd.vec @ neg_q[j]).max()))
            if fit < NEG_FIT:
                continue
        if best is None or sim > best[0]:
            best = (sim, i, j, codes)
    if best is None:
        return None
    sim, row, j, codes = best
    bits = int(d.bits[row])
    dom = d.dominant(codes)
    dom_sim = float(d.vec[dom] @ qs[j]) if dom is not None else sim
    z = zipf(word) if not d.via_lemma else max(zipf(word), zipf(d.hw))
    if base:  # a transparent formation on a current base reads like its base (step 3c)
        z = max(z, zipf(base) - 1.0)
    phrase = " " in word
    ok_all = d.having(codes)
    ctx = float((d.vec[ok_all] @ ctx_q[j]).max())
    thes = info.get("thesaurus", [])
    f = {"sim": sim, "rel": sim / tops[j] if tops[j] > 0 else 0.0, "ctx": ctx,
         "thes": float("synset" in thes), "thes_list": float(len([t for t in thes if t != "synset"])),
         "contains_head": float(phrase and word not in heads["words"]
                                and any(t in heads["tokens"] for t in word.split())),
         "defref": _defref(word, d.text[row], heads),
         "chan": len([c for c in info if c in ("meaning", "rare", "thesaurus", "reverse", "image", "negation")]),
         "low_freq": 0.0, "rare_tag": 0.0, "obsolete": 0.0, "bad": 0.0, "domain": 0.0, "mishear": 0.0,
         "phrase": float(phrase), "image": 0.0,
         "remembered": float("remembered" in info),
         "own": float(any(len(d.having(r["codes"])) and (bool({word, *(x for x in lemmas_of(word) if regular_form(word, x))}
                                                               & r["own_forms"])
                                                       or (r["own"] and _negates_core(base, r["neg"])))
                          for r in senses))}
    rare_ok = bool(bits & RARE_MASK)
    f["rare_tag"] = float(rare_ok)
    f["obsolete"] = float(bool(bits & OBSOLETE))
    f["bad"] = float(bool(bits & BAD_MASK))
    f["domain"] = float(bool(DOMAIN.match(d.text[row])) and z < 3.5)  # OEWN marks 'plant' (botany) too
    if not rare_ok and not f["obsolete"]:
        f["low_freq"] = max(0.0, 2.5 - z)  # a current word below Zipf 2.5 with no register tag
    f["old_sense"] = 0.0
    if dom is not None and dom != row:
        f["mishear"] = max(0.0, sim - dom_sim - 0.05) * min(1.0, max(0.0, (z - 1.5) / 2.0))
        # step 4: an archaic or obsolete sense of a common word is not what the reader hears
        # ('arrest' "to stay, remain"; 'incontinently' "immediately")
        # (an obsolete sense from Zipf 3.5; an archaic or dated one, often still heard in scriptural
        # English — 'abide' "to stay" — only for the commonest words)
        old = (bits & OBSOLETE and z >= 3.5) or (bits & (BIT["archaic"] | BIT["dated"]) and z >= 4.5)
        if old and dom_sim < sim - 0.05:
            f["old_sense"] = 1.0
    if img_q is not None:
        f["image"] = max(0.0, float(d.vec[row] @ img_q) - 0.5)
    # polarity of a non-negated sense: 'imperishable' for "perishable" is its opposite
    antonym = False
    if base and not (neg_q is not None and neg_q[j] is not None):
        bd = word_defs(base)
        if bd is not None:
            ok = bd.having(codes)
            if len(ok) and float((bd.vec[ok] @ qs[j]).max()) >= sim - 0.02:
                antonym = True
    f["_antonym"] = antonym
    # the root echo counts only for a cognate whose current sense already fits (LPA 23731)
    f["echo"] = float("root-echo" in info and f["rel"] >= 0.85 and f["ctx"] >= 0.6)
    f["_row"], f["_sense"], f["_dom"], f["_dom_sim"], f["_zipf"] = row, j, dom, dom_sim, z
    f["_via_lemma"], f["_hw"], f["_did"], f["_def"] = d.via_lemma, d.hw, int(d.did[row]), d.text[row]
    f["_dom_def"] = d.text[dom] if dom is not None else None
    f["_tags"] = tag_names(bits, SHOWN_TAGS)
    f["_pos"] = int(d.pos[row])
    return f


FLOOR_CTX = 0.55


def floor(word: str, info: dict, f: dict) -> bool:
    """The recall floor: a remembered word or a given headword that is itself in the dictionaries,
    whose definition of the sense's part of speech fits the sense in context, in a good register and
    not the opposite of the sense, is never dropped for scoring low (the obvious word: radiance or
    light for "shining light", leaves, moon, imperishable, know)."""
    if not (set(info) & {"remembered", "heads"}) or f["_antonym"] or f["bad"] or f["old_sense"]:
        return False
    return f["ctx"] >= FLOOR_CTX


def prob(f: dict, w: dict = WEIGHTS) -> float:
    zsum = w["bias"] + sum(w[k] * f[k] for k in w if k != "bias") + sum(v * f[k] for k, v in FIXED.items())
    return 1.0 / (1.0 + math.exp(-zsum))


# ---------------------------------------------------------------- output
def _form(word: str, pos_wanted: str, row_pos: int, sense_words: str) -> str:
    """The form the sense asks for: a verb candidate for a participle sense is given as a participle."""
    if pos_wanted.startswith("part") and row_pos == V and " " not in word:
        try:
            from lemminflect import getAllInflections, getInflection, getLemma
            if word not in getLemma(word, upos="VERB"):
                return word  # already an inflected form (freed, released)
            tag = "VBG" if re.match(r"^\s*\w+ing\b", sense_words) else "VBN"
            known = getAllInflections(word, upos="VERB")
            if tag in known:
                return known[tag][0]
            for n in range(len(word) - 3, 1, -1):  # a rare compound verb inflects as its tail: dispread
                tail = getAllInflections(word[-n:], upos="VERB")
                if tag in tail and n < len(word):
                    return word[:-n] + tail[tag][0]
            inf = getInflection(word, tag=tag)
            if inf:
                return inf[0]
        except Exception:  # noqa: BLE001 — lemminflect absent: the lemma is shown
            pass
    return word


def _lemma_key(word: str) -> str:
    if " " in word:
        return word
    try:
        from lemminflect import getAllLemmas
        ls = getAllLemmas(word)
        for p in ("VERB", "NOUN", "ADJ", "ADV"):
            if p in ls:
                return ls[p][0]
    except Exception:  # noqa: BLE001
        pass
    return word


def _why(word, info, f, senses) -> list[str]:
    out = [f"definition matches \"{senses[f['_sense']]['words']}\" at {f['sim']:.2f}"]
    if info.get("thesaurus"):
        out.append("thesaurus: " + ", ".join(info["thesaurus"]))
    if f["_tags"]:
        out.append("register: " + ", ".join(f["_tags"]))
    if "root-echo" in info:
        out.append("root echo, current sense passes (" + info["root-echo"][:60] + ")")
    if f["image"] > 0.1:
        out.append("carries the root image")
    if (f["mishear"] > 0.0 or f["old_sense"]) and f["_dom_def"]:
        out.append("first sense differs: " + f["_dom_def"][:70])
    if f["_via_lemma"]:
        out.append(f"form of {f['_hw']}")
    if "remembered" in info:
        out.append("remembered, checked like the rest")
    return out


def select(sense: dict, root: str | None = None, k: int = 6, debug: bool = False) -> list[dict]:
    """≤ k English candidates for one sense, best first (module docstring)."""
    senses = _senses(sense)
    if not senses:
        return []
    texts = [s["words"] for s in senses]
    negs = [s["neg"] for s in senses]
    img = (sense.get("image") or "").strip() or None
    rem = _remembered(sense)
    nn = sum(1 for n in negs if n)
    qv = _embed(texts + [n for n in negs if n] + ([img] if img else []) + rem, query=True)
    qs = qv[:len(texts)]
    it = iter(qv[len(texts):len(texts) + nn])
    neg_q = [next(it) if n else None for n in negs] if nn else None
    img_q = qv[len(texts) + nn] if img else None
    rem_q = qv[len(texts) + nn + (1 if img else 0):]
    ctx_q = contexts(qs, rem_q)
    pool, tops = _channels(senses, qs, ctx_q, img_q, sense, root, rem_q)
    for n in negs:
        if n:
            for w in negations(n):
                pool[w].setdefault("negation", n)
    prefetch([w for w, info in pool.items() if set(info) & {"reverse", "remembered", "heads", "negation", "root-echo"}
              or "synset" in info.get("thesaurus", [])])
    heads = _head_set(senses, qs, ctx_q)
    scored = []
    for w, info in pool.items():
        if not w or len(w) > 40 or not re.fullmatch(r"[a-z][a-z' -]*[a-z]", w):
            continue
        f = feats(w, info, senses, qs, tops, img_q, neg_q, ctx_q, heads)
        if f is None:
            continue
        p = 0.0 if f["_antonym"] else prob(f)
        f["floor"] = floor(w, info, f)
        if f["floor"]:
            p = max(p, THRESHOLD + 0.001)
        scored.append((p, w, info, f))
    scored.sort(key=lambda x: -x[0])
    if debug:
        return [{"word": w, "p": round(p, 3), "found": sorted(info), **{k2: (round(v, 3) if isinstance(v, float) else v)
                                                                         for k2, v in f.items()}}
                for p, w, info, f in scored]
    out, keys = [], set()
    phrases = []
    for p, w, info, f in scored:
        if p < THRESHOLD or len(out) >= k * 2:
            break
        key = _lemma_key(w)
        if key in keys:
            continue
        keys.add(key)
        if " " in w:
            phrases.append(w)
        out.append((p, w, info, f))
    if phrases:  # a multiword headword must also occur in books (cached Ngram; unknown keeps it)
        pf = B.phrase_freq(phrases)
        out = [x for x in out if " " not in x[1] or pf.get(x[1]) is None or pf[x[1]] > 0]
    res = []
    for p, w, info, f in out[:k]:
        s = senses[f["_sense"]]
        src, loc = locus_of(f["_did"])
        pr = B.profile(w)
        found = next(c for c in ("meaning", "thesaurus", "rare", "image", "reverse", "negation", "heads", "root-echo",
                                 "remembered") if c in info)
        res.append({"word": _form(w, s["pos"], f["_pos"], s["words"]),
                    "pos": POS_NAME[f["_pos"]], "definition": f["_def"][:160], "source": src,
                    "locus": loc, "score": round(p, 3), "why": _why(w, info, f, senses),
                    "found_by": "meaning" if found in ("reverse", "negation", "heads") else found,
                    "zipf": pr.get("zipf"), "stress": pr.get("stress"), "origin": pr.get("origin"),
                    "register": (f["_tags"][0] if f["_tags"] else None)})
    return res


def main(argv: list[str]) -> int:
    import argparse
    import json
    import time
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("senses", nargs="+", help='"words/pos" …')
    ap.add_argument("--root")
    ap.add_argument("--image")
    ap.add_argument("--remembered", nargs="*", default=[])
    ap.add_argument("-k", type=int, default=6)
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args(argv)
    sense = {"senses": [{"words": s.rsplit("/", 1)[0], "pos": s.rsplit("/", 1)[1] if "/" in s else ""} for s in a.senses],
             "image": a.image, "remembered": a.remembered}
    t = time.time()
    out = select(sense, a.root, a.k, debug=a.debug)
    print(json.dumps(out[:40] if a.debug else out, ensure_ascii=False, indent=1, default=str))
    print(f"{time.time() - t:.2f}s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
