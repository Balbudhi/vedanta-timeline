#!/usr/bin/env python3
"""Formation candidates for one Sanskrit compound or derived word, each compared with short phrases
(plan §7.1 T2; ENGLISH_CRAFT §2 step 3c–3d; standard §7.16–§7.17; bhakti RULES on coinage).

    formations(members, relation, k=3, compound_type=None, referent=None) -> [candidate, ...]  ≤ k, best first
    candidates(members, relation, compound_type=None, referent=None, ngram=True) -> every candidate, rejected included
    relation_of(compound_type)          -> relation for a construal's compound.type string
    case_role(compound_type)            -> the English preposition a case-named tatpuruṣa implies

Code only; no model. Reads english.db (seven dictionaries), wordfreq, CMUdict and lemminflect.

members, in Sanskrit order:
    {"stem": "māna", "words": ["pride", "proud"], "pos": "noun", "negative": False, "role": None, "gloss": None}
  words     English candidates for this member, best first. The member's `pos` (the Sanskrit category)
            picks the pattern family; each word's dictionary part of speech decides where that word
            can stand: a noun member offers its nouns to N-less and its pure adjectives and
            participles ("proud", "wasting") to un-; an adjective member's words go to un-, ADJ-N-ed …
  pos       noun | adj | participle | verb | adv | particle; the long names the meaning step writes
            ("adjective", "adverb", "pronoun", "numeral" …) are accepted (POS_ALIASES).
  negative  a privative. A member with no words (nañ, a-, nir-) negates the next member when that is a
            participle or adjective (a-kṛta-ātman), otherwise, in a bahuvrīhi or a nañ word, every
            following noun (nir-māna-moha); in a tatpuruṣa, karmadhāraya or upapada only the next member
            (a-saṅga-śastra: the weapon is not negated). A negative member WITH words is one of:
            - a negated member whose English already carries the negation ("nonattachment",
              "imperishable"), or whose stem is itself the privative word (a-saṅga, nir-mama): the
              words are used as given;
            - a negated noun whose English is the positive sense ("attachment"): negated by attested
              words only ("nonattachment", "unattachment": non-/un- headwords and words a dictionary
              defines as "lack of attachment");
            - a privative predicate ("ceased", vinivṛtta-kāma): a participle whose following nouns are
              what is absent; the participle can head an absolute phrase.
  role      optional: the modifier's relation to the head — "of", "by", "with", "through", "in", "on",
            "to", "from", "object" (upapada), "as" (apposition), "and" (coordinated with the previous).
  gloss     optional: words naming the member's sense, used only when testing an existing word's sense.
  possessive  a possessive affix (-in, -mat, -vat …: 5.2.94, 5.2.115) given as a member with no words
            ({"stem": "in", "pos": "suffix", "possessive": True}): the word means "having N". It yields the
            possessive formations N-bearing, N-marked, N-rich and the phrase "rich in N" (śaśin: hare-bearing).

referent: optional English noun the word names (śaśin: "moon"; vibhāvasu: "fire"). Every adjectival
candidate then also carries `with_referent` ("hare-bearing moon", "radiance-rich fire", "fire rich in
radiance"), so a name that is also a meaning can be rendered whole (rulebook R2).

relation: bahuvrihi | tatpurusa | kta-tatpurusa | karmadharaya | dvandva | upapada | nan | derivative.

Nested members (three or more). The modifiers before the head of a tatpuruṣa, karmadhāraya or upapada
form one noun phrase: coordinated ("breath and breath" -> "breath", prāṇa-apāna-samāyukta) when the
compound_type names an internal dvandva, a member has role "and", or the members' English is the same
word; otherwise a genitive chain (veda-anta-kṛt: "the Veda's end", "Vedanta" when the joined stems are
an English headword). In a bahuvrīhi an internal dvandva joins the first two content members
(sukha-duḥkha-saṃjñā: "named pleasure and pain"). compound_type is the construal's compound.type string.

A candidate: {form, kind, pattern, parts, models, attested, collision, syllables, stress, words,
paraphrase, score, why}. kind: "attested" (the whole form is an existing word in this sense: kind a/b of
ENGLISH_CRAFT step 3, not a formation), "formation" (kind d), "phrase" (kind c).

ENGLISH_CRAFT §2 step 3d by code:
  1 attested     hyphenated, closed and spaced variants looked up, with the result's part of speech.
  2 well formed  whole real English words; no Sanskrit–English hybrid (§7.16: diacritics, a Sanskrit
                 loanword, or the member's own stem); two attested models of the same pattern and
                 part-of-speech combination (affix models defined compositionally, "unkind: not
                 kind"); an N-ed head needs an attested possessive sense ("minded: having a mind";
                 "desired" has none).
  3 not ugly     collision: no definition of the existing word covers every member it renders, a
                 parenthesis restricts it to another sense ("mineless: without mines (places for
                 digging minerals)"), it exists only as another part of speech ("unwaste", a verb), or
                 its usual modern sense is another ("lossless"). Sound: CMUdict syllables, consonant
                 pile-up at a joint, sibilants, a repeated "un-un".
  4 intelligible a rare part costs (wordfreq Zipf < 3); commonness earns nothing (the gloam rule), so the
                 caller's best-first order decides among common words; a new formation with a part
                 below Zipf 1.5 is rejected ('shooted', 'boughed'). A formation scoring below FLOOR is
                 not put on the card merely to fill a slot.
  5/6 one thing, adds nothing  a pattern is built only for relations whose English reading matches
                 (PATTERNS); N-PART only where English reads N as agent, means or place; a
                 present participle for a completed Sanskrit participle is an aspect change.
  7 compared     every candidate carries the ordinary paraphrase; phrases compete with their word counts.
  8 budget       the line's business; two new formations coordinated in one expression are marked.
Ranking (owner's ruling 2026-11-10, standard §7.17): an existing word in this sense first; a phrase
before a formation only when it is short (≤ 3 words) and sounds well; a phrase of four or more
words does not pre-empt a good formation. formations() always shows the best of each kind.
Phrases are also scored by use and register (2026-11-10, English study: every "with N for N" phrase got
the same 0.28–0.40, and "sweet savour", about 30× as frequent in books as "pure scent", ranked last):
their Google Books frequency (`ngram`, english_bench.phrase_freq, cached; NGRAM_WEIGHT per decade
above NGRAM_REF, unattested -NGRAM_WEIGHT, unknown recorded and not scored) and their register (a
colloquial word costs). A privative participle head takes its own preposition ("rid of", "free from",
never the inverted "rid by"); a negated head inside a tatpuruṣa keeps its negation ("not contrary to
right", "unopposed to right").
"""
from __future__ import annotations

import functools
import math
import re
import sqlite3
import sys
import threading
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import english_bench as bench  # noqa: E402

SOURCES = ("wiktionary", "oewn2025", "webster1913", "gcide", "wordnet3.1")
NEG_STEMS = {"a", "an", "nan", "nir", "nis", "nih"}
PRIVATIVE_PREFIXES = ("an", "a", "nir", "nis", "niḥ", "vi")   # a stem that is itself the privative word (a-saṅga)
POS_ALIASES = {"adjective": "adj", "adverb": "adv", "pronoun": "noun", "numeral": "adj", "number": "adj",
               "cardinal": "adj", "ordinal": "adj", "past participle": "participle", "present participle": "participle",
               "gerundive": "participle", "conjunction": "particle", "indeclinable": "particle",
               "preposition": "particle", "prefix": "particle", "interjection": "particle", "n": "noun", "a": "adj"}
NUMBERS = ("two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "hundred", "thousand")
# English -fold makes "of N kinds or parts" (Webster 'fourfold division'; Wiktionary fourfold 'comprised of four
# individual members'): a number + a head member meaning kind/part (catur-vidha) is "fourfold".
FOLD_HEADS = {"kind", "sort", "type", "variety", "form", "part", "way", "manner", "fold", "division", "class", "mode"}
FOLD_DEF = "-fold: of N kinds or parts (fourfold division: Webster; comprised of four members: Wiktionary)"
SANSKRIT_ORIGINS = {"Sanskrit", "Pali", "Prakrit", "Hindi", "Vedic Sanskrit", "Classical Sanskrit"}
TECH_TAGS = ("computing", "mathematics", "physics", "chemistry", "biology", "medicine", "law",
             "philosophy", "linguistics", "electronics", "finance", "sports", "military")
ARTICLES = {"the", "a", "an"}
GLUE = {"of", "and", "for", "with", "in", "on", "by", "to", "from", "through", "the", "not", "free", "without",
        "un", "less", "non"}
MODEL_STOP = {"would", "could", "should", "be", "make", "do", "so", "well", "must", "will", "can", "may", "might",
              "let", "go", "get", "self", "non", "all", "one", "two", "ill", "half", "over", "under", "out", "off",
              "up", "down", "after", "fore", "by", "in", "on", "near", "far", "much", "ever", "never", "free", "with",
              "based", "red", "bred", "led", "fed", "shed", "used", "bound", "related", "sized", "styled"}

# relation -> {pattern: prior}. A pattern absent here is never built for the relation: its English reading
# would add or change a relation the Sanskrit lacks (ENGLISH_CRAFT 3d tests 5–6).
PATTERNS: dict[str, dict[str, float]] = {
    "nan": {"un-ADJ": 1.0, "in-ADJ": 1.0, "word": 1.0, "N-less": 0.95, "non-N": 0.6, "not ADJ": 1.0, "free of N": 0.9,
            "without N": 0.85},
    "bahuvrihi": {"un-ADJ": 1.0, "in-ADJ": 1.0, "word": 1.0, "N-less": 1.0, "non-N": 0.5, "not ADJ": 0.9,
                  "free of N": 0.95, "without N": 0.85,
                  "ADJ-N-ed": 1.0, "N-N-ed": 0.95, "ADJ of N": 1.0, "of ADJ N": 0.9, "absolute": 1.0,
                  "N-ed ADV": 1.05, "N-ed N": 1.0, "with N for N": 0.85, "N-fold": 1.0,
                  "N-rich": 1.0, "rich in N": 0.95, "N-marked": 1.0},
    "tatpurusa": {"N-N": 0.75, "N's N": 1.0, "N of N": 0.95, "ADJ N": 1.0, "ADJ of N": 0.9, "N-ADJ": 0.9,
                  "ADJ PREP N": 0.95, "not ADJ PREP N": 0.95, "un-ADJ PREP N": 1.0},
    "kta-tatpurusa": {"N-PART": 1.0, "PART PREP N": 1.0, "PART N": 1.0},
    "karmadharaya": {"ADJ N": 1.0, "N-N": 0.8, "N's N": 0.9, "N of N": 0.95, "PART N": 0.9},
    "upapada": {"N-VERB-er": 0.9, "N-VERB-ing": 1.0, "agent of N": 1.0, "VERB-ing PREP N": 0.95, "VERB-ing N": 0.85,
                "ADJ PREP N": 0.95},
    "dvandva": {"N and N": 1.0, "N-N": 0.6},
    "derivative": {"un-ADJ": 1.0, "in-ADJ": 1.0, "word": 1.0, "N-less": 0.95, "non-N": 0.6, "not ADJ": 1.0,
                   "free of N": 0.9, "without N": 0.85,
                   "N-bearing": 1.0, "N-marked": 0.95, "N-rich": 0.9, "rich in N": 0.9},
}
RESULT_POS = {"un-ADJ": "adj", "in-ADJ": "adj", "N-less": "adj", "ADJ-N-ed": "adj", "N-N-ed": "adj", "N-PART": "adj",
              "N-VERB-ing": "adj", "N-ADJ": "adj", "non-N": "noun", "N-N": "noun", "N-VERB-er": "noun", "N-fold": "adj",
              "N-bearing": "adj", "N-marked": "adj", "N-rich": "adj"}
# Possessive formations: the English head word of each pattern (attested models: fruit-bearing, oil-rich …).
POSSESSIVE_HEADS = {"N-bearing": "bearing", "N-marked": "marked", "N-rich": "rich"}
POSSESSIVE_AFFIXES = {"in", "ini", "vin", "min", "mat", "vat", "matup", "vatup", "ika", "than"}
WEALTH = {"wealth", "riches", "treasure", "treasures", "abundance", "fortune", "store"}   # vasu, dhana: N-rich
MARK = {"mark", "sign", "emblem", "token", "marking", "badge"}                          # aṅka, lakṣaṇa: N-marked
# Phrase patterns whose result qualifies a noun (they take `referent` after it: "fire rich in radiance").
ADJ_PHRASES = {"rich in N", "ADJ of N", "free of N", "without N", "not ADJ", "of ADJ N", "with N for N", "N-ed ADV",
               "PART PREP N", "ADJ PREP N", "not ADJ PREP N", "un-ADJ PREP N", "absolute"}
PRIVATIVE_PREPS = ("of", "from")                                         # rid of, free from, devoid of
PREPS = ("to", "with", "from", "of", "in", "by", "on", "for")
# English constructions the standard names as not devices (§7.16; ENGLISH_CRAFT 3c), cited as models.
CONSTRUCTION_MODELS = {"ADJ of N": ["steady of thought", "pure of heart"], "absolute": ["his trembling gone"],
                       "N's N": ["action's fruit"], "rich in N": ["rich in mercy"]}
PART_ROLES = {"by", "with", "through", "from", "in", "of"}   # English N-PART reads N as agent, means or place


# ---------------------------------------------------------------- lexicon
_TL = threading.local()


def _con() -> sqlite3.Connection:
    """One read-only connection per thread: the pipeline calls from worker threads, and a connection
    shared across threads failed in ch15-v4 (unit 15.14)."""
    if not hasattr(_TL, "con"):
        _TL.con = bench.con()
    return _TL.con


def _norm_pos(p: str | None) -> set[str]:
    out = set()
    for t in re.split(r"\s*[&,]\s*", (p or "").lower().strip()):
        t = t.strip(" .")
        if t in ("noun", "n", "n. pl", "n pl"):
            out.add("noun")
        elif t in ("adj", "a", "s", "p. p", "p. a", "p. pr"):
            out.add("adj")
        elif t in ("verb", "v", "v. t", "v. i", "t", "i", "v. t. & i", "v. i. & t"):
            out.add("verb")
        elif t in ("adv", "r"):
            out.add("adv")
        elif t in ("pron", "det", "num", "prep", "conj"):
            out.add(t)
    return out


@functools.lru_cache(maxsize=1)
def _lexicon() -> dict[str, frozenset]:
    """Every headword (lower case) -> its parts of speech across the seven sources (~840k words)."""
    lex: dict[str, set] = {}
    for hw, pos in _con().execute("select hw, pos from defs where pos not in ('name', 'prop. n.', 'symbol', "
                                  "'character', 'prefix', 'suffix', 'phrase', 'proverb')"):
        if hw:
            lex.setdefault(hw.lower(), set()).update(_norm_pos(pos))
    return {k: frozenset(v) for k, v in lex.items()}


@functools.lru_cache(maxsize=1)
def _participles() -> tuple[dict[str, str], dict[str, str]]:
    """Past and present participle forms -> verb lemma (Wiktionary and GCIDE inflections)."""
    pp, prp = {}, {}
    for form, lemma, tags in _con().execute("select form, lemma, tags from inflections where tags like '%participle%'"):
        f = (form or "").lower()
        if "past" in tags:
            pp.setdefault(f, lemma.lower())
        elif "present" in tags:
            prp.setdefault(f, lemma.lower())
    return pp, prp


def _ing_lemma(w: str) -> str:
    base = w[:-3]
    for c in (base, base + "e", base[:-1] if len(base) > 2 and base[-1] == base[-2] else base):
        if "verb" in _lexicon().get(c, ()):
            return c
    return base


@functools.lru_cache(maxsize=65536)
def pos_of(word: str) -> frozenset:
    """Categories one English word can fill: noun adj verb adv prep num …, plus pp / prp (participles)."""
    w = word.lower()
    cats = set(_lexicon().get(w, ()))
    pp, prp = _participles()
    if w in pp:
        cats.add("pp")
    if w in prp or (w.endswith("ing") and "verb" in _lexicon().get(_ing_lemma(w), ())):
        cats.add("prp")
    return frozenset(cats)


@functools.lru_cache(maxsize=16384)
def chiefly(word: str, pos: str, share: float = 0.3) -> bool:
    """At least `share` of the word's Wiktionary senses (names excluded) are this part of speech
    ('human' is an adjective as well as a noun; 'world' is not an adjective)."""
    rows = _con().execute("select pos from defs where hw=? and source='wiktionary' and pos != 'name'",
                          (word.lower(),)).fetchall()
    if not rows:
        return pos in pos_of(word)
    return sum(pos in _norm_pos(r[0]) for r in rows) / len(rows) >= share


@functools.lru_cache(maxsize=1)
def _plurals() -> frozenset:
    return frozenset(f.lower() for (f,) in _con().execute(
        "select form from inflections where source='wiktionary' and tags like '%plural%' and form != lemma"))


def plural(word: str) -> bool:
    return word.lower() in _plurals()


_NO_ARTICLE = {"all", "everything", "each", "both", "none", "nothing", "something", "anything", "oneself", "itself"}


@functools.lru_cache(maxsize=8192)
def the(noun: str) -> str:
    """'the ' before a singular count noun in a phrase slot ('gone to the sun', 'constant in the self');
    nothing before a plural, a mass noun ('nature', 'knowledge'), a pronoun or several words. A capitalised
    name takes 'the' only when Wiktionary defines it as one of a class ('Veda: Any of a large body of
    texts' -> 'knower of the Veda'; 'Krishna: A deity …' and 'Vedanta: A Hindu system …' take none)."""
    w = noun.lower()
    if noun[:1].isupper() and " " not in w:
        r = _con().execute("select definition from defs where hw=? and source='wiktionary' and pos in ('name', 'noun') "
                           "order by id limit 1", (w,)).fetchone()
        return "the " if r and re.match(r"\W*any of\b", r[0] or "", re.I) else ""
    if " " in w or plural(w) or w in _NO_ARTICLE or "noun" not in pos_of(w):
        return ""
    r = _con().execute("select tags from defs where hw=? and source='wiktionary' and pos='noun' order by id limit 1",
                       (w,)).fetchone()
    tags = (r[0] or "") if r else ""
    return "" if "uncountable" in tags and not re.search(r"(?<!un)countable", tags) else "the "


def a_(noun: str) -> str:
    """'a ' / 'an ' where the() gives 'the ' (a singular count noun): 'become a soul', 'become an animal'."""
    if the(noun) != "the " or noun[:1].isupper():
        return ""
    import pronouncing
    p = pronouncing.phones_for_word(noun.lower())
    vowel = p[0][0] in "AEIOU" if p else noun[:1].lower() in "aeiou"
    return "an " if vowel else "a "


@functools.lru_cache(maxsize=4096)
def plural_of(noun: str) -> str:
    """The attested plural of a singular count noun ('kind' -> 'kinds'); the word itself otherwise."""
    import lemminflect
    w = noun.lower()
    if " " in w or plural(w) or not _single(w):
        return noun
    for f in lemminflect.getInflection(w, "NNS") or ():
        if f != w and (plural(f) or attested(f)):
            return f
    return noun


@functools.lru_cache(maxsize=4096)
def singular_of(noun: str) -> str:
    import lemminflect
    w = noun.lower()
    if not plural(w):
        return noun
    return next(iter(lemminflect.getLemma(w, "NOUN") or ()), noun)


@functools.lru_cache(maxsize=4096)
def transitive(verb: str) -> bool:
    """The verb has transitive Wiktionary senses at least half as many as intransitive ones ('reach' 9:4,
    'attain' 6:9 -> 'reached the sun'; 'arrive' 1:6, 'go' 11:46, 'come' 1:18 take a preposition)."""
    rows = [set((r[0] or "").split(",")) for r in _con().execute(
        "select tags from defs where hw=? and source='wiktionary' and pos='verb'", (verb.lower(),))]
    tr, intr = sum("transitive" in t for t in rows), sum("intransitive" in t for t in rows)
    return tr >= 2 and 2 * tr >= intr


@functools.lru_cache(maxsize=4096)
def goal_preposition(verb: str) -> str:
    """The preposition of goal a dictionary attests with the verb ('arrive at', 'go to', 'fall into'); 'to'."""
    for p in ("to", "at", "into"):
        f = f"{verb.lower()} {p}"
        if _con().execute("select 1 from defs where hw=? union select 1 from phrases where lower(phrase)=? limit 1",
                          (f, f)).fetchone():
            return p
    return "to"


@functools.lru_cache(maxsize=4096)
def adj_preposition(word: str, choices: tuple[str, ...] = PREPS) -> str | None:
    """The preposition the dictionaries' own definitions use most after this adjective or participle
    ('contrary to' 550, 'contrary with' 1; 'rid of' 439, 'rid from' 0); None below three uses."""
    best, n = None, 0
    for prep in choices:
        q = f'definition:"{word.lower()} {prep}"'
        c = _con().execute("select count(*) from defs_fts where defs_fts match ?", (q,)).fetchone()[0]
        if c > n:
            best, n = prep, c
    return best if n >= 3 else None


PRIVATIVE_WORDS = {"rid", "free", "devoid", "bereft", "void", "destitute", "deprived", "empty", "quit"}


def privative(word: str) -> bool:
    """The English word names the absence of what follows it ('rid of', 'free from', 'devoid of'). A closed
    list: a definition test also caught 'dried' ("free of moisture"), whose agent reading is right."""
    return word.lower() in PRIVATIVE_WORDS


def possessive_member(m: dict) -> bool:
    """A possessive affix given as a member with no words (śaśa + in: śaśin, 'having a hare')."""
    stem = _fold(m.get("stem") or "").strip("-")
    return bool(m.get("possessive")) or (not [w for w in m.get("words") or [] if w and w.strip()]
                                         and pos_name(m.get("pos")) in ("suffix", "affix", "taddhita")
                                         and stem in POSSESSIVE_AFFIXES)


@functools.lru_cache(maxsize=4096)
def collective_number(noun: str) -> str | None:
    """The number in a collective noun's first definition ('triad: A grouping of three' -> 'three')."""
    for _s, pos, _t, d in _defs(noun)[:2]:
        m = re.match(r"\W*(?:a |an )?(?:group|grouping|set|union|collection|combination|body|aggregate)"
                     r"\s+of\s+(%s)\b" % "|".join(NUMBERS), d, re.I)
        if m and "noun" in _norm_pos(pos):
            return m.group(1).lower()
    return None


def attested(word: str) -> bool:
    return word.lower() in _lexicon()


_NEG_DEF = re.compile(r"^\W*(?:not|lack|lacking|absence|without|free from|freedom from|devoid|"
                      r"the (?:quality|state|condition) of being (?:un|non|in|im|dis)\w+)\b", re.I)


@functools.lru_cache(maxsize=8192)
def negative_english(word: str) -> bool:
    """The English word itself carries a negation: non-X / X-less on an attested base, or a first
    definition that negates ('imperishable: Not perishable'; 'unattachment: The quality of being unattached')."""
    w = word.lower()
    if " " in w:
        return bool(re.match(r"(?:not|without|free (?:of|from)|non)\b", w))
    m = re.fullmatch(r"non-?([a-z]{3,})|([a-z]{3,})less(?:ness|ly)?", w)
    if m and attested(m.group(1) or m.group(2)):
        return True
    firsts = [d for d in _defs(w) if d[0] in ("wiktionary", "oewn2025")][:2]
    return bool(firsts) and bool(_NEG_DEF.match(firsts[0][3]))


@functools.lru_cache(maxsize=4096)
def negations(word: str, pos: str = "noun") -> tuple[str, ...]:
    """Attested words that negate `word` in its sense, never made ones: for a noun, non-/un- headwords and
    words a dictionary defines as 'lack of N' / 'absence of N' / 'freedom from N' ('attachment' ->
    'nonattachment', 'unattachment'); for an adjective, un-/in-/im-/il-/ir- headwords defined 'not ADJ'."""
    w = word.lower()
    if not _single(w):
        return ()
    out: list[str] = []
    if pos == "noun":
        for f in ("non" + w, "non-" + w, "un" + w):
            if attested(f) and "noun" in pos_of(f) and negative_english(f):
                out.append(f)
        q = " OR ".join(f'"{p} {w}"' for p in ("lack of", "absence of", "freedom from"))
        for hw, d in _con().execute("select d.hw, d.definition from defs_fts f join defs d on d.id = f.rowid "
                                    "where defs_fts match ? limit 40", (f"definition:({q})",)):
            hw = (hw or "").lower()
            if (_single(hw) and hw not in out and hw != w and "noun" in pos_of(hw)
                    and re.search(r"(?:^|;\s*)\W*(?:the )?(?:lack|absence|freedom) (?:of|from) %s\b" % re.escape(w), d, re.I)):
                out.append(hw)
    else:
        for pre in ("un", "in", "im", "il", "ir"):
            f = pre + w
            if attested(f) and "adj" in pos_of(f) and any(re.match(r"\W*not\b", d[3], re.I) for d in _defs(f)[:3]):
                out.append(f)
    return tuple(out)


@functools.lru_cache(maxsize=8192)
def _defs(word: str) -> tuple[tuple[str, str, str, str], ...]:
    """(source, pos, tags, definition) for a headword, modern sources first, form-of rows dropped."""
    order = {s: i for i, s in enumerate(SOURCES)}
    rows = _con().execute("select source, pos, tags, definition, id from defs where hw=? and source in (%s)"
                          % ",".join("?" * len(SOURCES)), (word.lower(), *SOURCES)).fetchall()
    rows = sorted(rows, key=lambda r: (order[r[0]], r[4]))
    return tuple((r[0], r[1] or "", r[2] or "", r[3] or "") for r in rows
                 if r[3] and not bench.FORM_OF.match(r[3]) and "form-of" not in (r[2] or ""))


@functools.lru_cache(maxsize=65536)
def zipf(word: str) -> float:
    from wordfreq import zipf_frequency
    return round(zipf_frequency(word.lower(), "en"), 2)


# ---------------------------------------------------------------- English morphology (attested forms only)
def _regular(stem: str, suffix: str) -> list[str]:
    s = stem.lower()
    out = []
    if suffix in ("ed", "er"):
        if s.endswith("e"):
            out.append(s + suffix[1:])
        if re.search(r"[^aeiou]y$", s):
            out.append(s[:-1] + "i" + suffix)
        out.append(s + suffix)
        if re.search(r"[^aeiou][aeiou][bdgklmnprt]$", s):
            out.append(s + s[-1] + suffix)
    elif suffix == "ing":
        if s.endswith("ie"):
            out.append(s[:-2] + "ying")
        if s.endswith("e") and not s.endswith("ee"):
            out.append(s[:-1] + "ing")
        out.append(s + "ing")
        if re.search(r"[^aeiou][aeiou][bdgklmnprt]$", s):
            out.append(s + s[-1] + "ing")
    return out


def verb_lemma(word: str) -> str | None:
    """The verb behind a verb, participle or agent noun ('knower' -> 'know'), if attested."""
    w = word.lower()
    lex = _lexicon()
    if "verb" in lex.get(w, ()):
        return w
    pp, prp = _participles()
    if w in pp:
        return pp[w]
    if w in prp:
        return prp[w]
    if w.endswith("ing"):
        lem = _ing_lemma(w)
        return lem if "verb" in lex.get(lem, ()) else None
    for suf in ("er", "r"):
        if w.endswith(suf):
            b = w[: -len(suf)]
            for c in (b, b[:-1] if len(b) > 2 and b[-1] == b[-2] else b):
                if "verb" in lex.get(c, ()):
                    return c
    return None


@functools.lru_cache(maxsize=4096)
def present_participle(verb: str) -> str | None:
    import lemminflect
    got = lemminflect.getInflection(verb, "VBG") or ()
    for f in list(got) + _regular(verb, "ing"):
        if attested(f) or f in _participles()[1]:
            return f
    return None


@functools.lru_cache(maxsize=4096)
def agent_noun(verb: str) -> str | None:
    """An attested agent noun of the verb ('know' -> 'knower'), never a made one."""
    agentive = re.compile(r"\W*(?:one|someone|a person|he|that which|something|anything)\b.*\b%s" % re.escape(verb[:4]), re.I)
    for f in _regular(verb, "er"):
        firsts = [next((d for d in _defs(f) if d[0] == src and "noun" in _norm_pos(d[1])), None)
                  for src in ("wiktionary", "oewn2025")]
        firsts = [d for d in firsts if d]
        if firsts and all(agentive.match(d[3]) for d in firsts):   # the usual sense is the agent ('tier': a layer)
            return f
    return None


_POSSESSIVE = re.compile(r"^\W*(?:having|heaving|possessing|furnished with|provided with|with)\b|used in (?:composition|combination)",
                         re.I)


@functools.lru_cache(maxsize=8192)
def is_possessive_ed(word: str) -> bool:
    """A dictionary gives this '-ed' adjective the sense 'having N' ('minded', 'eyed', 'rooted')."""
    return any(_POSSESSIVE.search(d) for _s, pos, _t, d in _defs(word) if "adj" in _norm_pos(pos) or pos == "")


def possessive_ed(noun: str) -> str | None:
    """The noun's possessive '-ed' adjective ('mind' -> 'minded'); 'desired' (wished for) is refused."""
    for f in _regular(noun, "ed"):
        if is_possessive_ed(f):
            return f
    return None


# ---------------------------------------------------------------- models: attested words of the same pattern
@functools.lru_cache(maxsize=1)
def _shapes() -> dict[str, list]:
    lex = _lexicon()
    hy, un, less, non = [], [], [], []
    for w in lex:
        if re.fullmatch(r"[a-z]{2,}-[a-z]{2,}", w):
            x, y = w.split("-")
            if x not in MODEL_STOP and y not in MODEL_STOP:
                hy.append((x, y, w))
        elif re.fullmatch(r"un[a-z]{3,}", w) and w[2:] in lex:
            un.append((w[2:], w))
        elif re.fullmatch(r"[a-z]{3,}less", w) and w[:-4] in lex:
            less.append((w[:-4], w))
        elif re.fullmatch(r"non-?[a-z]{3,}", w) and re.sub(r"^non-?", "", w) in lex:
            non.append((re.sub(r"^non-?", "", w), w))
    return {"hy": hy, "un": un, "less": less, "non": non}


def _cat(w: str, want: str) -> bool:
    c = pos_of(w)
    if want == "noun!":                       # a noun that is not also an adjective
        return "noun" in c and "adj" not in c
    if want == "adj!":                        # a plain adjective, not a participle
        return "adj" in c and not ({"pp", "prp"} & c)
    return want in c


def _plain(w: str) -> int:
    """0 for a word that is only adjective/noun, 1 when it is also a preposition, adverb or verb
    ('like', 'regardless'): such words make poor models of an adjective pattern."""
    return int(bool({"prep", "conj", "adv", "verb"} & _lexicon().get(w, frozenset())))


_COMPOSITIONAL = {"un-ADJ": re.compile(r"^\W*not\b", re.I),
                  "N-less": re.compile(r"^\W*(?:without|lacking|free from|having no|destitute of|devoid of)\b", re.I),
                  "non-N": re.compile(r"^\W*(?:absence|lack|not|failure|refusal)\b", re.I)}


def _rank(cands: list[tuple[int, str]], exclude: str, pattern: str, n: int = 2) -> list[str]:
    """The most frequent candidates; for an affix pattern only words a dictionary defines
    compositionally ('unkind': not kind), so the model shows the pattern, not an idiom ('unlike')."""
    seen, out = set(), []
    comp = _COMPOSITIONAL.get(pattern)
    for _pri, w in sorted(cands, key=lambda t: (t[0], -zipf(t[1]))):
        if w == exclude or w in seen or zipf(w) < 1.5:
            continue
        if comp and not any(comp.search(d[3]) for d in _defs(w)[:3]):
            continue
        seen.add(w)
        out.append(w)
        if len(out) == n:
            break
    return out


@functools.lru_cache(maxsize=2048)
def models(pattern: str, x: str, y: str = "", form: str = "") -> tuple[str, ...]:
    """Two attested words built by the same pattern with the same part-of-speech combination,
    preferring ones that share the candidate's head ('steady-minded' -> 'single-minded')."""
    sh = _shapes()
    c: list[tuple[int, str]] = []
    if pattern == "un-ADJ":
        kind = "prp" if x.endswith("ing") and "prp" in pos_of(x) else "pp" if "pp" in pos_of(x) else "adj!"
        c = [(_plain(b) + _plain(w), w) for b, w in sh["un"] if _cat(b, kind) and "adj" in pos_of(w)]
    elif pattern == "N-less":
        c = [(_plain(w), w) for b, w in sh["less"] if _cat(b, "noun!") and "adj" in pos_of(w)]
    elif pattern == "non-N":
        c = [(0, w) for b, w in sh["non"] if _cat(b, "noun")]
    elif pattern in ("ADJ-N-ed", "N-N-ed"):
        first = "adj" if pattern == "ADJ-N-ed" else "noun!"
        for a, b, w in sh["hy"]:
            if b.endswith("ed") and (b == y or zipf(w) >= 1.5) and _cat(a, first) and "prep" not in pos_of(a) \
                    and any("noun" in pos_of(t) for t in (b[:-2], b[:-1], b[:-3]) if len(t) >= 3) \
                    and is_possessive_ed(b):
                c.append((0 if b == y else 1, w))
    elif pattern == "N-PART":
        c = [(0 if b == y else 1, w) for a, b, w in sh["hy"] if _cat(a, "noun!") and "pp" in pos_of(b)
             and not b.endswith("ing") and "adj" in pos_of(w)]
    elif pattern == "N-VERB-ing":
        c = [(0 if b == y else 1, w) for a, b, w in sh["hy"] if b.endswith("ing") and _cat(a, "noun!") and _cat(b, "prp")]
    elif pattern == "N-VERB-er":
        c = [(0 if b == y else 1, w) for a, b, w in sh["hy"] if re.search(r"(?:er|or)$", b) and _cat(a, "noun!")
             and verb_lemma(b) and "noun" in pos_of(w)]
    elif pattern == "N-ADJ":
        c = [(0 if b == y else 1, w) for a, b, w in sh["hy"] if _cat(a, "noun!") and _cat(b, "adj!") and "adj" in pos_of(w)]
    elif pattern == "N-fold":
        c = [(0, w) for w in _lexicon() if re.fullmatch(r"(?:%s)fold" % "|".join(NUMBERS), w)]
    elif pattern == "N-N":
        c = [(0 if b == y else 1, w) for a, b, w in sh["hy"] if _cat(a, "noun!") and _cat(b, "noun!") and "noun" in pos_of(w)]
    elif pattern in POSSESSIVE_HEADS:                  # fruit-bearing, oil-rich, pock-marked
        c = [(0, w) for a, b, w in sh["hy"] if b == POSSESSIVE_HEADS[pattern] and _cat(a, "noun!") and "adj" in pos_of(w)]
    return tuple(_rank(c, form, pattern))


# ---------------------------------------------------------------- sound
_SIB = {"S", "Z", "SH", "ZH", "CH", "JH"}
_AFFIX_PHONES = {"un": ["AH0", "N"], "less": ["L", "AH0", "S"], "non": ["N", "AA1", "N"]}


def _phones(tok: str) -> list[str] | None:
    import pronouncing
    t = tok.lower()
    if t in _AFFIX_PHONES:
        return _AFFIX_PHONES[t]
    if t.endswith("'s"):
        p = pronouncing.phones_for_word(t[:-2])
        return (p[0].split() + ["Z"]) if p else None
    p = pronouncing.phones_for_word(t)
    return p[0].split() if p else None


def sound(tokens: list[str], compound: bool) -> dict:
    """Syllables, stress (compound stress for a formation: the first element keeps the primary), the
    longest consonant run at a word joint, sibilant count. Tokens: whole words or un / less / non."""
    stresses, joint, sib = [], 0, 0
    prev: list[str] | None = None
    for t in tokens:
        ph = _phones(t)
        if ph is None:
            stresses.append(bench.stress(t) or "1")
            prev = None
            continue
        stresses.append("".join(p[-1] for p in ph if p[-1].isdigit()))
        sib += sum(p in _SIB for p in ph)
        if prev is not None:
            tail = next((i for i, p in enumerate(reversed(prev)) if p[-1].isdigit()), len(prev))
            head = next((i for i, p in enumerate(ph) if p[-1].isdigit()), len(ph))
            joint = max(joint, tail + head)
        prev = ph
    if compound:
        out, seen = [], False
        for t, st in zip(tokens, stresses):
            if t in ("un", "less", "and"):
                out.append("0")
                continue
            out.append(st.replace("1", "2") if seen else st)
            seen = seen or "1" in st
        stresses = out
    return {"syllables": sum(len(s) for s in stresses), "stress": "-".join(stresses), "joint": joint, "sibilants": sib}


# ---------------------------------------------------------------- senses: attested, collision
_STOP = set(bench.FUNCTION) | {"one", "being", "having", "something", "someone", "person", "state", "quality",
                                "etc", "esp", "especially", "used", "also", "very", "any", "kind", "type", "does",
                                "that", "such"}
_NEG = re.compile(r"\b(?:not|without|free|lack\w*|devoid|void|destitute|no|never|none|absence|un\w+|\w+less)\b", re.I)


def _stems(text: str) -> set[str]:
    from english import porter
    out = set()
    for w in re.findall(r"[a-z]+", text.lower()):
        if w in _STOP or len(w) <= 2:
            continue
        out.add(porter(w))
        if w.startswith("un") and len(w) > 5:          # 'Undecaying' also covers 'decay'
            out.add(porter(w[2:]))
        for pre in ("non", "im", "in", "dis"):         # 'imperishable' covers 'perishable'
            if w.startswith(pre) and len(w) - len(pre) >= 4 and attested(w[len(pre):]):
                out.add(porter(w[len(pre):]))
        if w.endswith("less") and len(w) > 6:
            out.add(porter(w[:-4]))
    return out


def _match(a: set[str], b: set[str]) -> bool:
    return any(x == y or (min(len(x), len(y)) >= 4 and (x.startswith(y) or y.startswith(x))) for x in a for y in b)


def _covers(defn: str, groups: list[dict]) -> bool:
    """A definition expresses the intended form when every member group is present in it — negation by
    a negative word, a content member by one of its words — and no parenthesis right after the
    matched word restricts it to another sense ('Without mines (places for digging minerals)')."""
    for g in groups:
        if g["neg"]:
            if _NEG.search(defn):
                continue
            return False
        hit = False
        inside = [(p.start(), p.end()) for p in re.finditer(r"\([^)]*\)", defn)]
        for m in re.finditer(r"[A-Za-z]+", defn):
            if any(a <= m.start() < b for a, b in inside):                 # a parenthesis glosses, never matches
                continue
            if not _match(_stems(m.group()), g["stems"]):
                continue
            par = re.match(r"\s*\(([^)]*)\)", defn[m.end():])
            if par and not (_stems(par.group(1)) & (g["stems"] | g["gloss"])):    # exact: 'mine' is not 'miner(al)'
                continue
            hit = True
            break
        if not hit:
            return False
    return True


def _short(d: str, n: int = 90) -> str:
    d = re.sub(r"\s+", " ", d).strip()
    return d if len(d) <= n else d[: n - 1].rstrip() + "…"


def existing(form: str, groups: list[dict], want_pos: str | None = None) -> dict:
    """Is the whole form a word already, and in which sense?
    -> {attested, collision, dominant, tech, def}. A collision is an existing word that never has the
    intended sense; `dominant` names a usual modern sense that differs although a rarer one fits."""
    variants = [form, form.replace("-", ""), form.replace("-", " ")] if "-" in form else [form]
    rows = [r for v in dict.fromkeys(variants) for r in _defs(v)]
    none = {"attested": False, "collision": None, "dominant": None, "tech": None, "def": None}
    if not rows:
        return none
    cite = lambda r: f"{r[0]}: {_short(r[3])}"  # noqa: E731
    same = [r for r in rows if not want_pos or want_pos in _norm_pos(r[1]) or not r[1]]
    if not same:
        return {**none, "attested": True, "collision": f"exists only as another part of speech: {cite(rows[0])}"}
    good = [r for r in same if _covers(r[3], groups)]
    if not good:
        return {**none, "attested": True, "collision": cite(same[0])}
    first = next((r for r in same if r[0] == "oewn2025"), same[0])
    tech = next((t for t in TECH_TAGS if t in good[0][2]), None)
    return {"attested": True, "collision": None, "dominant": None if _covers(first[3], groups) else cite(first),
            "tech": tech, "def": cite(good[0])}


# ---------------------------------------------------------------- members
def _fold(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(ch))


def _hybrid(word: str, stems: set[str]) -> str | None:
    """A Sanskrit word in English dress inside a formation (standard §7.16)."""
    for t in re.split(r"[-\s]", word):
        if not t:
            continue
        if not t.isascii():
            return f"'{t}' is not an English word (diacritics)"
        f = _fold(t)
        if f in stems or any(len(s) >= 4 and f.startswith(s) for s in stems):
            return f"'{t}' is the Sanskrit member itself"
        if bench.origin(t) in SANSKRIT_ORIGINS:
            return f"'{t}' is a Sanskrit loanword"
    return None


def _single(w: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z]+", w))


def pos_name(pos: str | None) -> str:
    """The member category: the meaning step's long names folded to the short ones ('adjective' -> 'adj')."""
    p = (pos or "noun").strip().lower()
    return POS_ALIASES.get(p, p)


def _whole_privative(stem: str) -> bool:
    """The member's stem is itself a privative word (a-saṅga, nir-mama), not a bare particle."""
    s = unicodedata.normalize("NFC", stem or "").lower()
    return any(s.startswith(p) and len(s) - len(p) >= 3 for p in PRIVATIVE_PREFIXES)


def _normalize(members: list[dict], relation: str = "bahuvrihi") -> list[dict]:
    """Drop bare privative particles, marking what they negate: in a bahuvrīhi or a nañ word every following
    noun up to a participle or adjective; in a tatpuruṣa, karmadhāraya or upapada the next member only."""
    out: list[dict] = []
    pending = False
    scope_one = relation in ("tatpurusa", "karmadharaya", "kta-tatpurusa", "upapada", "dvandva")
    for m in members:
        words = [w.strip() for w in (m.get("words") or []) if w and w.strip()]
        pos = pos_name(m.get("pos"))
        particle = (m.get("negative") or _fold(m.get("stem") or "") in NEG_STEMS) and not words
        if particle:
            pending = True
            continue
        neg = bool(m.get("negative"))
        carried = neg and bool(words) and (any(negative_english(w) for w in words) or
                                           (pos == "noun" and _whole_privative(m.get("stem") or "")))
        g = {"stem": m.get("stem") or "", "words": words, "pos": pos,
             "negative": neg, "role": m.get("role"), "gloss": m.get("gloss") or "",
             "predicate": neg and bool(words) and not carried and pos in ("participle", "verb", "adj"),
             "carried": carried}
        if pending and not g["predicate"]:
            g["negative"] = True
            if g["pos"] in ("participle", "adj", "verb") or scope_one:
                pending = False              # a-kṛta-ātman, a-saṅga-śastra: the particle negates one member
        if g["predicate"]:
            g["negative"] = False
            pending = True                   # vinivṛtta-kāma: the desires are what is absent
        out.append(g)
    return out


def _negated(m: dict, n: int = 4) -> list[str]:
    """English for a negated member. A member that carries its own negation (negative with words): its
    words that already negate as given, then the attested negations of the others, then (a stem that is
    itself the privative word) the rest as given. A member negated by a particle: the attested negations
    of its words only — its English is the positive sense, even when it looks negative ('impermanent' for
    kṣara: a-kṣara is not 'impermanent')."""
    out: list[str] = []
    for w in m["words"]:
        if m.get("carried") and negative_english(w):
            out.append(w)
            continue
        found = negations(w, "noun" if m["pos"] == "noun" else "adj")
        out += found if found else ([w] if m.get("carried") else [])
    return list(dict.fromkeys(out))[:n]


def _w(m: dict, cats: set[str], n: int = 4, exclude: set[str] = frozenset()) -> list[str]:
    """The member's single English words that can stand in one of `cats`."""
    return [w for w in m["words"] if _single(w) and cats & pos_of(w) and not exclude & pos_of(w)][:n]


def _nouns(m: dict, n: int = 3) -> list[str]:
    return _w(m, {"noun"}, n, exclude={"prp", "pp"})


def _stems_first(m: dict, n: int = 3) -> list[str]:
    """Nouns for a compound's first element: singular ('man-made', not 'men-made'); a collapsed nested
    modifier names its own ('_firsts': 'breath' for prāṇa-apāna, 'veda-end' for veda-anta)."""
    if "_firsts" in m:
        return m["_firsts"][:n]
    return [w for w in _nouns(m, 6) if not plural(w)][:n]


def _phr(m: dict, n: int = 3) -> list[str]:
    """Words for a phrase slot: any of the member's words (multi-word ones too)."""
    return m["words"][:n]


def _adjectival(m: dict) -> list[str]:
    """Words of a member that can take un- or stand as an adjective. For an adjective or participle
    member: its adjectives and participles. For a noun member: pure adjectives ('proud') and
    participles ('wasting'), then the -ing of a pure verb given ('perish' -> 'perishing')."""
    if m["pos"] in ("adj", "participle", "adv"):
        return [w for w in _w(m, {"adj", "pp", "prp"}, 5) if not negative_english(w)]   # not 'unimpermanent'
    out = [w for w in m["words"] if _single(w) and not negative_english(w)
           and ({"pp", "prp"} & pos_of(w) or ("adj" in pos_of(w) and not {"noun", "verb"} & pos_of(w)))]
    for w in m["words"]:
        if _single(w) and "verb" in pos_of(w) and not {"noun", "adj"} & pos_of(w):
            p = present_participle(w.lower())
            if p and p not in out:
                out.append(p)
    return out[:5]


def _cand(pattern: str, form: str, tokens: list[str], parts: list[str], used: dict[int, list[str]], **kw) -> dict:
    return {"pattern": pattern, "form": form, "tokens": tokens, "parts": parts, "used": used, **kw}


# ---------------------------------------------------------------- generators
def _privatives(ms: list[dict]) -> list[dict]:
    """un-ADJ, N-less, non-N on each negated member, coordinated when several are negated
    (nir-māna-moha); 'free of', 'without', 'not' phrases."""
    neg = [(i, m) for i, m in enumerate(ms) if m["negative"]]
    per: list[list[dict]] = []
    for i, m in neg:
        opts = []
        for w in _negated(m) if m.get("carried") else []:   # the member's English already negates: 'imperishable'
            if _single(w):
                opts.append(_cand("word", w.lower(), [w.lower()], [w.lower()], {i: [w]}))
        if m.get("carried"):                      # never negate it again ('detachmentless')
            per.append(opts)
            continue
        for a in _adjectival(m):
            opts.append(_cand("un-ADJ", "un" + a.lower(), ["un", a.lower()], [a.lower()], {i: [a]},
                              aspect="prp" in pos_of(a) and m["pos"] == "participle"))
            for f in negations(a.lower(), "adj"):  # only attested in-/im- words: in- is not productive
                if not f.startswith("un"):
                    opts.append(_cand("in-ADJ", f, [f], [f], {i: [a]}))
        if m["pos"] == "noun":
            for n in [x for x in _nouns(m) if not negative_english(x)]:
                opts.append(_cand("N-less", n.lower() + "less", [n.lower(), "less"], [n.lower()], {i: [n]}))
                opts.append(_cand("non-N", "non" + n.lower(), ["non", n.lower()], [n.lower()], {i: [n]}))
        per.append(opts)
    out = list(per[0]) if len(per) == 1 else []
    if len(per) >= 2:
        firsts = [[o for o in opts if o["pattern"] in ("un-ADJ", "N-less")][:3] for opts in per]
        for a in firsts[0]:
            for b in firsts[1]:
                out.append(_cand(f"{a['pattern']} and {b['pattern']}", f"{a['form']} and {b['form']}",
                                 a["tokens"] + ["and"] + b["tokens"], a["parts"] + b["parts"],
                                 {**a["used"], **b["used"]}, coordinated=[a, b]))
    nouns = [(i, [w for w in m["words"] if "noun" in pos_of(w.split()[-1])][:2]) for i, m in neg
             if m["pos"] == "noun" and not m.get("carried")]
    if nouns and len(nouns) == len(neg) and all(ns for _i, ns in nouns):
        for pick in range(2):
            heads = [ns[min(pick, len(ns) - 1)] for _i, ns in nouns]
            body = " and ".join(heads)
            used = {i: [h] for (i, _ns), h in zip(nouns, heads)}
            out.append(_cand("free of N", f"free of {body}", ["free", "of"] + body.split(), [], used, phrase=True))
            out.append(_cand("without N", f"without {body}", ["without"] + body.split(), [], used, phrase=True))
    if len(neg) == 1 and neg[0][1]["pos"] in ("adj", "participle") and not neg[0][1].get("carried"):
        i, m = neg[0]
        for a in _w(m, {"adj", "pp"}, 2):
            out.append(_cand("not ADJ", f"not {a}", ["not", a], [], {i: [a]}, phrase=True))
    return out


def _possessive_forms(i: int, m: dict, patterns: tuple[str, ...], used_extra: dict | None = None) -> list[dict]:
    """N-bearing / N-marked / N-rich on a noun member, and the phrase "rich in N" with N-rich."""
    out = []
    for pat in patterns:
        head = POSSESSIVE_HEADS[pat]
        for n in _stems_first(m):
            x = n.lower()
            out.append(_cand(pat, f"{x}-{head}", [x, head], [x, head], {i: [n], **(used_extra or {})}, x=x, y=head))
        if pat == "N-rich":
            for n in _phr(m):
                out.append(_cand("rich in N", f"rich in {n}", ["rich", "in"] + n.split(), [], {i: [n], **(used_extra or {})},
                                 phrase=True))
    return out


def _possessives(ms: list[dict]) -> list[dict]:
    """A word with a possessive affix (śaśin 'having a hare', 5.2.115): the possessive formations on its
    one noun; privative ones too when the noun is negated."""
    out = _privatives(ms) if any(m["negative"] for m in ms) else []
    content = [(i, m) for i, m in enumerate(ms) if m["pos"] == "noun" and not m["negative"]]
    if len(content) == 1 and len(ms) == 1:
        i, m = content[0]
        out += _possessive_forms(i, m, ("N-bearing", "N-marked", "N-rich"))
    return out


def _bahuvrihi(ms: list[dict]) -> list[dict]:
    """The attribute is the first member (with any joined to it by 'and'); the possessed part is the
    rest: 'whose eye is knowledge', 'whose sixth is mind', 'whose clinging's fault is conquered'."""
    out: list[dict] = []
    if any(m["negative"] for m in ms):
        out += _privatives(ms)
    if all(m["negative"] and m["pos"] == "noun" for m in ms) or len(ms) < 2:
        return out                           # nir-māna-moha, a-vyaya: only the privative forms apply
    n_attr = 1
    while n_attr < len(ms) - 1 and ms[n_attr].get("role") == "and":
        n_attr += 1
    attr, ai = ms[0], 0
    attr_used = lambda x: {i: [x] for i in range(n_attr)}  # noqa: E731  (sukha-duḥkha: both members rendered)
    heads, head_idx = ms[n_attr:], list(range(n_attr, len(ms)))
    hi = head_idx[-1]
    # the possessed noun phrase: one noun, or two (internal karmadhāraya/tatpuruṣa: "clinging's fault")
    nps: list[tuple[str, dict, bool]] = []      # (text, used, has its own determiner)
    if len(heads) == 1:
        nps = [(n, {hi: [n]}, False) for n in _phr(heads[0])]
    elif len(heads) == 2:
        for x in _phr(heads[0], 2):
            for y in _phr(heads[1], 2):
                if heads[1].get("role") == "and":
                    nps.append((f"{x} and {y}", {head_idx[0]: [x], hi: [y]}, False))
                else:
                    nps.append((f"{x}'s {y}", {head_idx[0]: [x], hi: [y]}, True))
                    nps.append((f"{y} of {x}", {head_idx[0]: [x], hi: [y]}, False))
    # the attribute's English, by the Sanskrit member's category
    nominal = attr["pos"] == "noun" and not attr["negative"]
    if attr["pos"] == "noun" and n_attr > 1:                         # sukha-duḥkha: one coordinated attribute
        attr_nouns = [" and ".join(_phr(m, 1)[0] for m in ms[:n_attr])]
    else:
        attr_nouns = _nouns(attr) if nominal else []
    if attr.get("carried"):
        adjs, advs, nums = _w(attr, {"adj", "pp"}, 3), [], []
    elif attr["negative"]:
        adjs = ["un" + a.lower() for a in _w(attr, {"adj", "pp"}, 3)]
        advs, nums = [], []
    elif attr["pos"] in ("adj", "participle", "adv") or attr["predicate"]:
        adjs = _w(attr, {"adj", "pp"}, 4, exclude={"prep", "num"})
        advs = _w(attr, {"adv", "prep"}, 4, exclude={"pp"}) if attr["pos"] == "adv" else []
        nums = _w(attr, {"num"}, 2)
    else:
        adjs, advs, nums = [], [], []
    # formations: ADJ-N-ed, N-N-ed on a single possessed noun with a possessive -ed
    if len(heads) == 1:
        for n in _nouns(heads[0]):
            ed = possessive_ed(n)
            if not ed:
                if adjs or attr_nouns or nums:
                    out.append(_cand("N-N-ed" if attr_nouns else "ADJ-N-ed", f"*-{n}+ed", [], [n], {hi: [n]},
                                     reject=f"'{n}' has no attested possessive '-ed' adjective ('having a {n}')"))
                continue
            for a in adjs + nums:
                out.append(_cand("ADJ-N-ed", f"{a.lower()}-{ed}", [a.lower(), ed], [a.lower(), ed],
                                 {ai: [a], hi: [n, ed]}, x=a.lower(), y=ed))
            for an in attr_nouns:
                if _single(an) and not plural(an):
                    out.append(_cand("N-N-ed", f"{an.lower()}-{ed}", [an.lower(), ed], [an.lower(), ed],
                                     {ai: [an], hi: [n, ed]}, x=an.lower(), y=ed))
    # vibhā-vasu "whose wealth is radiance": radiance-rich, rich in radiance; śaśa-aṅka "whose mark is a
    # hare": hare-marked (the head noun is rendered by the possessive head word)
    if len(heads) == 1 and nominal and n_attr == 1:
        for pat, keys in (("N-rich", WEALTH), ("N-marked", MARK)):
            hit = next((w for w in heads[0]["words"] if w.lower() in keys), None)
            if hit:
                out += _possessive_forms(ai, attr, (pat,), {hi: [hit]})
    # N-fold: a number and a head meaning kind or part (catur-vidha: "fourfold"); attested words only
    if len(heads) == 1 and nums:
        for n in [w for w in heads[0]["words"] if _single(w) and singular_of(w).lower() in FOLD_HEADS][:1]:
            for a in nums:
                f = a.lower() + "fold"
                if a.lower() != "one" and attested(f):
                    out.append(_cand("N-fold", f, [f], [f], {ai: [a], hi: [n]}, construction_def=FOLD_DEF))
    # phrases
    for np_, used, has_det in nps[:4]:
        det = 0 if has_det else 1                       # an absolute needs "its/his/their" in the line
        for a in (adjs if attr["pos"] == "participle" or attr["negative"] or attr["predicate"] else []) + advs:
            out.append(_cand("absolute", f"{np_} {a}", np_.split() + [a], [], {**used, ai: [a]}, phrase=True,
                             extra_words=det, note=None if has_det else "the line supplies its/his/their"))
        if len(heads) == 1 and attr["pos"] in ("adj",) or (len(heads) == 1 and attr["negative"]):
            for a in adjs[:3]:
                out.append(_cand("ADJ of N", f"{a} of {np_}", [a, "of"] + np_.split(), [], {**used, ai: [a]}, phrase=True))
                out.append(_cand("of ADJ N", f"of {a} {np_}", ["of", a] + np_.split(), [], {**used, ai: [a]}, phrase=True))
        for a in nums:                                              # catur-vidha: "of four kinds"
            pl = np_ if a.lower() == "one" or np_.endswith("s") or not _single(np_) else plural_of(np_)
            if pl.endswith("s") or a.lower() == "one":
                out.append(_cand("of ADJ N", f"of {a} {pl}", ["of", a] + pl.split(), [], {**used, ai: [a]}, phrase=True))
        if len(heads) == 1 and _single(np_):
            ed = possessive_ed(np_)
            for a in advs[:4] if ed else []:
                if not attested(f"{np_} {a}") and not attested(f"{verb_lemma(ed) or np_} {a}"):
                    out.append(_cand("N-ed ADV", f"{ed} {a}", [ed, a], [], {**used, ai: [a]}, phrase=True))
            if np_.lower() in ("name", "names"):
                for an in attr_nouns:
                    out.append(_cand("N-ed N", f"named {an}", ["named"] + an.split(), [], {**used, **attr_used(an)},
                                     phrase=True))
        for an in attr_nouns[:2]:
            out.append(_cand("with N for N", f"with {an} for {np_}", ["with"] + an.split() + ["for"] + np_.split(), [],
                             {**used, **attr_used(an)}, phrase=True))
    return out


def _tatpurusa(ms: list[dict], relation: str) -> list[dict]:
    """Modifier(s) first, head last (Sanskrit order). Genitive: N's N, N of N, ADJ N, N-N; an adjective
    head: N-ADJ, ADJ PREP N (locative), ADJ N / ADJ of N (genitive: loka-traya, puruṣa-uttama);
    karmadhāraya: ADJ N, apposition (N of N, N's N, N-N), a participle head (PART N)."""
    out: list[dict] = []
    if len(ms) < 2:
        return out
    mi, hi = len(ms) - 2, len(ms) - 1
    mod, head = ms[mi], ms[hi]
    role = mod.get("role") or ("of" if relation == "tatpurusa" else "as" if mod["pos"] == "noun" else None)
    if head["pos"] == "noun" and mod["pos"] == "noun":
        head_q = [w for w in head["words"] if _single(w) and ("num" in pos_of(w) or not chiefly(w, "noun", 0.5))]
        head_n = [w for w in _phr(head) if w not in head_q]
        for n in [w for w in _nouns(head) if w not in head_q]:
            for x in _stems_first(mod):
                out.append(_cand("N-N", f"{x.lower()}-{n.lower()}", [x.lower(), n.lower()], [x.lower(), n.lower()],
                                 {mi: [x], hi: [n]}, x=x.lower(), y=n.lower()))
        for n in head_n:
            num = collective_number(n) if _single(n) else None      # loka-traya: 'triad' is a group of three
            for x in _phr(mod):
                nested = "'s " in x                                    # "the Veda's end": its own determiner
                if num and _single(x):
                    pl = plural_of(singular_of(x))
                    out.append(_cand("N of N", f"{n} of {pl}", [n, "of", pl], [], {mi: [x], hi: [n]}, phrase=True))
                    out.append(_cand("ADJ N", f"{num} {pl}", [num, pl], [], {mi: [x], hi: [n]}, phrase=True,
                                     note=f"'{num}' is the number '{n}' names ({_short(_defs(n)[0][3], 40)})"))
                    continue
                if not chiefly(x.split()[-1], "adj") and not nested:
                    g = x + ("'" if x.endswith("s") else "'s")
                    out.append(_cand("N's N", f"{g} {n}", g.split() + [n], [], {mi: [x], hi: [n]}, phrase=True))
                out.append(_cand("N of N", f"{n} of {the(x)}{x}", [n, "of"] + x.split(), [], {mi: [x], hi: [n]},
                                 phrase=True))
            for a in [w for w in _w(mod, {"adj"}, 3, exclude={"pp"}) if chiefly(w, "adj")]:
                out.append(_cand("ADJ N", f"{a} {n}", [a, n], [], {mi: [a], hi: [n]}, phrase=True))
        for q in head_q:                                                    # loka-traya: "three worlds"
            for x in _phr(mod):
                if "num" in pos_of(q) and q.lower() != "one":
                    x = plural_of(x)
                    if not x.endswith("s"):
                        continue
                elif q.lower().endswith("fold"):                            # "threefold world", not "worlds"
                    x = singular_of(x)
                out.append(_cand("ADJ N", f"{q} {x}", [q] + x.split(), [], {mi: [x], hi: [q]}, phrase=True))
    elif mod["pos"] in ("adj", "participle") and head["pos"] == "noun":       # parama-ātman, sarva-bhāva
        for a in _w(mod, {"adj", "pp"}, 3):
            for n in _phr(head):
                out.append(_cand("ADJ N", f"{a} {n}", [a] + n.split(), [], {mi: [a], hi: [n]}, phrase=True))
    elif head["pos"] == "participle" and relation == "karmadharaya":          # jīva-bhūta: become a soul
        for p in _w(head, {"pp", "verb"}, 2):
            for x in _phr(mod):
                out.append(_cand("PART N", f"{p} {a_(x)}{x}", [p] + x.split(), [], {mi: [x], hi: [p]}, phrase=True))
    elif head["pos"] in ("adj", "participle") and mod["pos"] == "noun" and (head["negative"] or head["pos"] == "participle"):
        # dharma-a-viruddha: the negation stays on its head ("not contrary to right", "unopposed to right");
        # the preposition is the one the adjective takes (contrary to, opposed to), unless a role is given
        for a in _w(head, {"adj", "pp"}, 3):
            p = mod.get("role") if mod.get("role") in PREPS else adj_preposition(a) or "to"
            for x in _phr(mod):
                np_ = [p] + (the(x) + x).split()
                if not head["negative"]:
                    out.append(_cand("ADJ PREP N", f"{a} {' '.join(np_)}", [a] + np_, [], {mi: [x], hi: [a]}, phrase=True))
                    continue
                out.append(_cand("not ADJ PREP N", f"not {a} {' '.join(np_)}", ["not", a] + np_, [], {mi: [x], hi: [a]},
                                 phrase=True))
                for f in negations(a.lower(), "adj"):
                    out.append(_cand("un-ADJ PREP N", f"{f} {' '.join(np_)}", [f] + np_, [], {mi: [x], hi: [a]},
                                     phrase=True))
    elif head["pos"] == "adj" and mod["pos"] == "noun":
        if role == "of":                                                       # loka-traya, puruṣa-uttama
            for a in _w(head, {"adj", "num"}, 3, exclude={"pp", "prp"}):
                for x in _phr(mod):
                    num = "num" in pos_of(a)
                    if num and a.lower() != "one":
                        x = plural_of(x)
                        if not x.endswith("s"):
                            continue
                    elif a.lower().endswith("fold"):
                        x = singular_of(x)
                    out.append(_cand("ADJ N", f"{a} {x}", [a] + x.split(), [], {mi: [x], hi: [a]}, phrase=True))
                    xs = plural_of(x)                                   # puruṣa-uttama: "highest of persons"
                    if not num and xs.endswith("s"):
                        out.append(_cand("ADJ of N", f"{a} of {xs}", [a, "of"] + xs.split(), [], {mi: [x], hi: [a]},
                                         phrase=True))
        else:                                                                  # adhyātma-nitya: constant in the self
            for a in _w(head, {"adj"}, 3, exclude={"pp", "prp"}):
                for x in _stems_first(mod):
                    out.append(_cand("N-ADJ", f"{x.lower()}-{a.lower()}", [x.lower(), a.lower()], [x.lower(), a.lower()],
                                     {mi: [x], hi: [a]}, x=x.lower(), y=a.lower(),
                                     note=("'self-' reads reflexively in English (self-reliant: relying on oneself)"
                                           if x.lower() == "self" else None)))
                for x in _phr(mod):
                    p = role if role in ("in", "on", "to", "with", "by", "through", "from") else "in"
                    out.append(_cand("ADJ PREP N", f"{a} {p} {the(x)}{x}", [a, p] + x.split(), [], {mi: [x], hi: [a]},
                                     phrase=True))
    return out


def _kta(ms: list[dict]) -> list[dict]:
    """A participle head with an instrumental/accusative modifier: N-PART only where English reads the
    noun as agent, means or place ('sun-dried'); otherwise the participle phrase."""
    out: list[dict] = []
    if len(ms) < 2:
        return out
    mi, hi = len(ms) - 2, len(ms) - 1
    mod, head = ms[mi], ms[hi]
    role = mod.get("role") or "by"
    # vi-varjita, rahita, mukta: what the modifier names is absent; English says "rid of", "free from",
    # never "rid by" (2026-11-10 English study: "rid by desire and passion" inverted the sense)
    priv = bool(head.get("predicate")) or any(privative(w) for w in head["words"][:3] if _single(w))
    if priv:
        for p in [w for w in head["words"] if _single(w) and ({"adj", "pp"} & pos_of(w))][:3]:
            prep = adj_preposition(p, PRIVATIVE_PREPS) or "of"
            for x in _phr(mod):
                out.append(_cand("PART PREP N", f"{p} {prep} {the(x)}{x}", [p, prep] + x.split(), [], {mi: [x], hi: [p]},
                                 phrase=True))
        return out
    for p in _w(head, {"pp"}, 3):
        for x in _stems_first(mod):
            c = _cand("N-PART", f"{x.lower()}-{p.lower()}", [x.lower(), p.lower()], [x.lower(), p.lower()],
                      {mi: [x], hi: [p]}, x=x.lower(), y=p.lower())
            if role not in PART_ROLES:
                c["reject"] = f"English N-PART reads '{x}' as agent, means or place, not '{role}' (adds a relation)"
            out.append(c)
        v = verb_lemma(p)
        for x in _phr(mod):
            if role == "to" and v and transitive(v):                  # āditya-gata: "reached the sun", not "reached to"
                out.append(_cand("PART N", f"{p} {the(x)}{x}", [p] + x.split(), [], {mi: [x], hi: [p]}, phrase=True))
                continue
            # the instrumental (tṛtīyā) reads as agent or as accompaniment: "joined by" / "joined with";
            # the accusative of goal takes the verb's attested preposition ("arrived at", "gone to")
            roles = [role] + (["with"] if role == "by" else [])
            if role == "to" and v:
                roles = [goal_preposition(v)]
            for k, r in enumerate(roles):
                out.append(_cand("PART PREP N", f"{p} {r} {the(x)}{x}", [p, r] + x.split(), [], {mi: [x], hi: [p]},
                                 phrase=True, order=k))
    return out


def _upapada(ms: list[dict]) -> list[dict]:
    """A verbal head with its object or place: N-VERB-ing ('law-abiding', 'cave-dwelling'), an attested
    agent noun (N-VERB-er, 'agent of N') for an object; 'VERB-ing PREP N' for a place."""
    out: list[dict] = []
    if len(ms) < 2:
        return out
    mi, hi = len(ms) - 2, len(ms) - 1
    mod, head = ms[mi], ms[hi]
    role = mod.get("role") or "object"
    # a past participle or adjective given for the head stays one ('situated in nature'): its -ing form
    # would change the voice ('situating')
    stative = [w for w in head["words"] if _single(w) and ("pp" in pos_of(w) or "adj" in pos_of(w))
               and "prp" not in pos_of(w) and not w.lower().endswith("ing") and "verb" not in pos_of(w)
               and not re.search(r"(?:er|or)$", w.lower())]
    verbs = list(dict.fromkeys(v for v in (verb_lemma(w) for w in head["words"] if _single(w) and w not in stative)
                               if v))[:3]
    xs = mod.get("_firsts") if "_firsts" in mod else \
        [w for w in mod["words"] if _single(w) and {"noun", "pron", "det"} & pos_of(w) and not plural(w)][:3]
    if role != "object":
        for a in stative[:2]:
            for x in _phr(mod):
                out.append(_cand("ADJ PREP N", f"{a} {role} {the(x)}{x}", [a, role] + x.split(), [], {mi: [x], hi: [a]},
                                 phrase=True))
    for v in verbs:
        ing, er = present_participle(v), agent_noun(v)
        for x in xs:
            first = x.lower().split("-")                    # a nested first element: 'veda-end'
            if ing:
                out.append(_cand("N-VERB-ing", f"{x.lower()}-{ing}", first + [ing], first + [ing],
                                 {mi: [x], hi: [ing]}, x=first[-1], y=ing))
            if er and role == "object":
                out.append(_cand("N-VERB-er", f"{x.lower()}-{er}", first + [er], first + [er],
                                 {mi: [x], hi: [er]}, x=first[-1], y=er))
        for x in _phr(mod):
            if role == "object":
                if er:
                    out.append(_cand("agent of N", f"{er} of {the(x)}{x}", [er, "of"] + x.split(), [], {mi: [x], hi: [er]},
                                     phrase=True))
                if ing:
                    out.append(_cand("VERB-ing N", f"{ing} {the(x)}{x}", [ing] + x.split(), [], {mi: [x], hi: [ing]},
                                     phrase=True))
            elif ing:
                out.append(_cand("VERB-ing PREP N", f"{ing} {role} {the(x)}{x}", [ing, role] + x.split(), [],
                                 {mi: [x], hi: [ing]}, phrase=True))
    return out


def _dvandva(ms: list[dict]) -> list[dict]:
    ns = [_phr(m, 1) for m in ms]
    if not all(ns):
        return []
    body = " and ".join(n[0] for n in ns)
    out = [_cand("N and N", body, body.split(), [], {i: [n[0]] for i, n in enumerate(ns)}, phrase=True)]
    if len(ms) == 2 and all(_single(n[0]) for n in ns):
        x, y = ns[0][0].lower(), ns[1][0].lower()
        out.append(_cand("N-N", f"{x}-{y}", [x, y], [x, y], {0: [x], 1: [y]}, x=x, y=y))
    return out


# ---------------------------------------------------------------- the ordinary paraphrase
def paraphrase(ms: list[dict], relation: str) -> str:
    """The ordinary English paraphrase every candidate competes with (ENGLISH_CRAFT 3d test 7)."""
    w = lambda m: (m["words"] or [m["stem"]])[0]  # noqa: E731
    neg = [m for m in ms if m["negative"]]
    pred = next((m for m in ms if m["predicate"]), None)
    if relation in ("nan", "derivative") and neg:
        a = _w(neg[0], {"adj", "pp", "prp"}, 1)
        return f"not {a[0]}" if a and neg[0]["pos"] != "noun" else f"having no {w(neg[0])}"
    if relation == "bahuvrihi":
        if neg and all(m["negative"] or m["predicate"] for m in ms):
            body = " and ".join(w(m) for m in neg)
            plural = len(neg) > 1 or body.endswith("s")
            return f"whose {body} {'have' if plural else 'has'} {w(pred)}" if pred else f"having no {body}"
        n_attr = 1
        while n_attr < len(ms) - 1 and ms[n_attr].get("role") == "and":
            n_attr += 1
        attr = " and ".join(w(m) for m in ms[:n_attr])
        if ms[0]["negative"]:
            attr = "not " + attr
        heads = ms[n_attr:]
        h = f"{w(heads[1])} of {w(heads[0])}" if len(heads) == 2 and heads[1].get("role") != "and" else \
            " and ".join(w(m) for m in heads)
        return f"whose {h} {'are' if h.endswith('s') else 'is'} {attr}"
    if len(ms) < 2:
        return w(ms[0])
    mod, head = ms[-2], ms[-1]
    if relation == "upapada":
        v = next((verb_lemma(x) for x in head["words"] if _single(x) and verb_lemma(x)), w(head))
        role = mod.get("role") or "object"
        if role == "object":
            import lemminflect
            vz = next(iter(lemminflect.getInflection(v, "VBZ") or ()), v + "s") if _single(v) else v
            return f"one who {vz} {the(w(mod))}{w(mod)}"
        return f"{present_participle(v) or v} {role} {the(w(mod))}{w(mod)}"
    if relation == "kta-tatpurusa":
        if head.get("predicate") or (_single(w(head)) and privative(w(head))):
            return f"{w(head)} {adj_preposition(w(head), PRIVATIVE_PREPS) or 'of'} {w(mod)}"
        return f"{w(head)} {mod.get('role') or 'by'} {w(mod)}"
    if relation == "karmadharaya":
        if mod["pos"] in ("adj", "participle"):
            return f"{w(mod)} {w(head)}"
        if head["pos"] == "participle":
            return f"having {w(head)} {w(mod)}"
        return f"{w(head)} that is {w(mod)}"
    if relation == "tatpurusa":
        role = mod.get("role") or "of"
        if head["pos"] == "adj":
            return f"{w(head)} {'of' if role == 'of' else role} {w(mod)}"
        return f"{w(head)} of {w(mod)}"
    if relation == "dvandva":
        return " and ".join(w(m) for m in ms)
    return " ".join(w(m) for m in ms)


# ---------------------------------------------------------------- checking and scoring
def _groups(ms: list[dict], used: dict[int, list[str]]) -> list[dict]:
    """Sense groups for the collision test, over the members this candidate renders: one per
    content member (its words, the English used for it, its gloss) and one for negation."""
    gs = []
    if any(ms[i]["negative"] for i in used):
        gs.append({"neg": True, "stems": set(), "gloss": set()})
    for i, ws in used.items():
        all_w = list(ms[i]["words"]) + list(ws)
        gs.append({"neg": False, "stems": set().union(*[_stems(x) for x in all_w]), "gloss": _stems(ms[i]["gloss"])})
    return gs


def _words(c: dict) -> int:
    toks = [t for t in re.findall(r"[A-Za-z'-]+", c["form"]) if t.lower() not in ARTICLES]
    return len(toks) + c.get("extra_words", 0)


def _evaluate(c: dict, ms: list[dict], stems: set[str], prior: float) -> dict:
    why: list[str] = []
    pattern, form = c["pattern"], c["form"]
    phrase = bool(c.get("phrase"))
    reject = c.get("reject")
    sub = c.get("coordinated") or []
    # 2. whole real English words; no Sanskrit–English hybrid
    for p in (c["parts"] if not phrase else [t for t in c["tokens"] if t.lower() not in GLUE]):
        h = _hybrid(p.replace("'s", ""), stems)
        if h and not phrase:
            reject = reject or f"Sanskrit–English hybrid (standard §7.16): {h}"
        elif h:
            why.append(f"keeps a Sanskrit word: {h}")
    if not phrase and not reject:
        for p in (x for part in c["parts"] for x in part.split("-")):
            if not attested(p):
                reject = f"'{p}' is not a real English word"
    # 1 + 3. attested? in this sense? collision?
    ex = {"attested": False, "collision": None, "dominant": None, "tech": None, "def": None}
    if c.get("construction_def"):                # the English construction fixes the sense (N-fold)
        ex = {**ex, "attested": attested(form), "def": c["construction_def"]}
    elif sub:
        exs = [existing(s["form"], _groups(ms, s["used"]), RESULT_POS.get(s["pattern"])) for s in sub]
        ex = {"attested": all(e["attested"] and not e["collision"] for e in exs),
              "collision": next((f"{s['form']}: {e['collision']}" for s, e in zip(sub, exs) if e["collision"]), None),
              "dominant": next((f"{s['form']}: {e['dominant']}" for s, e in zip(sub, exs) if e["dominant"]), None),
              "tech": None, "def": "; ".join(f"{s['form']}: {e['def']}" for s, e in zip(sub, exs) if e["def"])}
        new = sum(not (e["attested"] and not e["collision"]) for e in exs)
    elif not phrase:
        ex = existing(form, _groups(ms, c["used"]), RESULT_POS.get(pattern))
    # 2. models
    if phrase:
        mods = CONSTRUCTION_MODELS.get(pattern, [])
    elif sub:
        mods = list(dict.fromkeys(m for s in sub for m in models(s["pattern"], s["parts"][0], "", s["form"])))
        if any(len(models(s["pattern"], s["parts"][0], "", s["form"])) < 2 for s in sub) and not ex["attested"]:
            reject = reject or "fewer than two attested models of the pattern"
    else:
        mods = [] if reject else list(models(pattern, c.get("x") or c["parts"][0], c.get("y") or "", form))
        if not reject and len(mods) < 2 and not ex["attested"]:
            reject = f"not a productive pattern here: fewer than two attested models of {pattern}"
    # 5. one thing: the candidate renders every member (a privative predicate is rendered by the affix)
    missing = [i for i, m in enumerate(ms) if i not in c["used"] and not m["predicate"]]
    if missing and not c.get("reject"):
        reject = reject or ("renders only part of the compound; drops " +
                            ", ".join(repr((ms[i]["words"] or [ms[i]["stem"]])[0]) for i in missing))
    s = sound(c["tokens"], compound=not phrase) if c["tokens"] else {"syllables": 0, "stress": "", "joint": 0,
                                                                        "sibilants": 0}
    score = prior
    nwords = _words(c) if phrase or sub else 1
    # kind and length (standard §7.17: only a phrase of ≤ 3 words pre-empts a formation)
    if phrase:
        score += {1: 0.1, 2: 0.08, 3: -0.06}.get(nwords, -0.45 if nwords == 4 else -0.65)
        if nwords >= 4:
            why.append(f"{nwords} words: a phrase this long does not pre-empt a formation (standard §7.17)")
    else:
        if ex["attested"] and not ex["collision"]:
            score += 0.2
            why.append("existing word in this sense (kind a/b, not a formation): " + (ex["def"] or ""))
        if sub:
            score += 0.12 - 0.15 * new
            if new >= 2:
                score -= 0.2
                why.append("two new formations in one expression: over the one-per-line budget")
    # sound
    syl = s["syllables"]
    if not phrase:
        per = syl / max(1, len(sub) or 1)
        score += 0.05 if per <= 3 else 0.0 if per <= 4 else -0.12 if per <= 5 else -0.3
    else:
        score -= max(0, syl - 7) * 0.03
    if s["joint"] >= 4:
        score -= 0.1 if s["joint"] == 4 else 0.25
        why.append(f"consonant pile-up at a joint ({s['joint']} consonants)")
    if s["sibilants"] >= 3:
        score -= 0.08 * (s["sibilants"] - 2)
        why.append(f"{s['sibilants']} sibilants")
    if pattern in ("N-less", "non-N") and re.search(r"(?:ness|ment|tion|sion|ity|ance|ence|ism|ing)$", c["parts"][0]):
        score -= 0.2
        why.append("an affix stacked on an abstract suffix (-nessless, -mentless): ugly (LPA 10640)")
    if re.search(r"\bunun|\bnonnon", form):
        score -= 0.25
        why.append("'un-un' stammers")
    # 4. intelligibility: every content part a common word; an attested non-/un- word is heard through its
    # base ('nonattachment', Zipf 0, is understood as 'attachment' negated)
    content = [x for t in (c["parts"] or c["tokens"]) for x in t.replace("'s", "").split("-") if x.lower() not in GLUE]
    zmin = min((_heard(t) for t in content), default=0.0)
    score += 0.08 * max(-2.0, min(0.0, zmin - 3.0))     # rare parts cost; commonness earns nothing (gloam rule)
    if zmin < 2.5:
        why.append(f"a rare part (Zipf {zmin})")
    if not phrase and not ex["attested"] and zmin < 1.5:
        reject = reject or f"unintelligible on first hearing: a part is rare (Zipf {zmin})"
    score -= 0.04 * c.get("order", 0)
    # the caller's order: each member's words come best first
    for i, ws in c["used"].items():
        order = [x.lower() for x in ms[i]["words"]]
        lemmas = [verb_lemma(x) if _single(x) else None for x in order]
        ranks = [order.index(x.lower()) if x.lower() in order else
                 lemmas.index(verb_lemma(x)) if _single(x) and verb_lemma(x) in lemmas else 0 for x in ws]
        score -= 0.04 * min(ranks, default=0)
    # 5/6. relation fidelity notes
    if c.get("aspect"):
        score -= 0.1
        why.append("present participle for a completed Sanskrit participle: aspect changes")
    if c.get("note"):
        why.append(c["note"])
        if "reflexive" in c["note"]:
            score -= 0.15
    if pattern == "non-N":
        why.append("non- is technical in register")
    if ex["collision"]:
        reject = reject or f"collides with an existing sense: {ex['collision']}"
    if ex["dominant"]:
        score -= 0.25
        why.append(f"its usual modern sense is another: {ex['dominant']}")
    if ex["tech"]:
        score -= 0.15
        why.append(f"its existing sense is {ex['tech']} jargon")
    if mods and not phrase and not ex["attested"]:
        if sum(zipf(m) for m in mods) / len(mods) < 2.5:
            score -= 0.08
            why.append("its models are rare: the pattern is weak here")
    kind = "phrase" if phrase else "attested" if ex["attested"] and not ex["collision"] else "formation"
    return {"form": form, "kind": kind, "pattern": pattern, "parts": c["parts"], "models": mods,
            "attested": bool(ex["attested"]), "collision": ex["collision"], "syllables": syl, "stress": s["stress"],
            "words": nwords, "score": round(score, 3), "why": why, "rejected": reject}


def _structure(ms: list[dict], compound_type: str | None) -> str:
    """How the members before the head join: 'coord' (an internal dvandva) or 'chain' (an internal
    tatpuruṣa: the Veda's end). From the construal's compound.type when it names the internal analysis;
    else a member with role 'and', or the same English for every modifier (prāṇa, apāna: 'breath'), is a
    coordination — a genitive chain of a word with itself is not English; else a chain."""
    mods = ms[:-1]
    if any(m.get("role") == "and" for m in mods[1:]):
        return "coord"
    t = _fold(compound_type or "")
    h = _head_analysis(compound_type)
    rest = t[t.find(h) + len(h):] if h and h in t else t
    if "dvandva" in rest:
        return "coord"
    if re.search(r"tatpurusa|karmadharaya", rest):
        return "chain"
    firsts = [(m["words"] or [m["stem"]])[0].lower() for m in mods]
    return "coord" if len(set(firsts)) == 1 and len(firsts) > 1 else "chain"


def _joined(stems: list[str]) -> str | None:
    """The joined stems as an English headword (veda + anta -> 'Vedanta'), vowels merged by sandhi."""
    a, b = (_fold(s).strip("-") for s in stems)
    for f in (a + b, a[:-1] + b if a[-1:] in "aeiou" and b[:1] in "aeiou" else None):
        if f and attested(f) and "noun" in pos_of(f):
            r = _con().execute("select headword from defs where hw=? order by headword limit 1", (f,)).fetchone()
            return (r[0] if r else f)
    return None


def _collapse(ms: list[dict], structure: str) -> tuple[list[dict], dict] | None:
    """The modifiers before the head as one virtual member (its words are noun phrases), so that the
    two-member generators apply: a negated member by its negated English (a-saṅga: 'nonattachment'),
    two members coordinated ('breath', 'pleasure and pain') or chained ("the Veda's end", 'Vedanta').
    Returns ([virtual, head], {phrase: {member index: [English]}}) or None when nothing is to collapse."""
    mods, head = ms[:-1], ms[-1]
    idx = list(range(len(mods)))
    used: dict[str, dict[int, list[str]]] = {}
    firsts: list[str] = []
    fused: dict[str, dict[int, list[str]]] = {}     # formation first elements -> the members they render
    if len(mods) == 1:
        m = mods[0]
        if not m["negative"]:
            return None
        words = _negated(m)
        for w in words:
            used[w] = {0: [w]}
        pos = m["pos"]
        firsts = [w for w in words if _single(w) and "noun" in pos_of(w) and not plural(w)][:3]
    elif len(mods) == 2:
        lists = [(_negated(m) if m["negative"] else m["words"])[:2] for m in mods]
        if not all(lists):
            return None
        pos = "noun"
        if structure == "coord":
            for pick in range(2):
                parts = [ls[min(pick, len(ls) - 1)] for ls in lists]
                if len(set(p.lower() for p in parts)) == 1:     # the same English for both: one word, and its plural
                    for w in dict.fromkeys([parts[0], plural_of(parts[0])]):
                        used[w] = {i: [parts[0]] for i in idx}
                    if _single(parts[0]):
                        firsts.append(parts[0])
                else:
                    used[" and ".join(parts)] = {i: [p] for i, p in zip(idx, parts)}
        else:
            for x in lists[0]:
                for y in lists[1]:
                    used[f"{the(x)}{x}{chr(39) if x.endswith('s') else chr(39) + 's'} {y}"] = {0: [x], 1: [y]}
                    if _single(x) and _single(y) and not plural(x):
                        firsts.append(f"{x.lower()}-{y.lower()}")
                        fused[firsts[-1]] = {0: [x], 1: [y]}
            j = _joined([m["stem"] for m in mods])
            if j:
                used[j] = {0: [j], 1: [j]}
                firsts.append(j.lower())
                fused[j.lower()] = {0: [j], 1: [j]}
    else:
        return None
    vm = {"stem": "-".join(m["stem"] for m in mods), "words": list(dict.fromkeys(used)), "pos": pos,
          "negative": False, "role": next((m.get("role") for m in mods if m.get("role") not in (None, "and")), None),
          "gloss": " ".join(m["gloss"] for m in mods), "predicate": False, "_firsts": list(dict.fromkeys(firsts))[:3]}
    return [vm, head], {**fused, **used}


def _heard(t: str) -> float:
    """Zipf of a part as heard: an attested non-X / unX / in-X word by its base X when that is commoner."""
    z = zipf(t)
    m = re.fullmatch(r"(?:non-?|un|in|im)([a-z]{3,})", t.lower())
    if m and attested(t) and attested(m.group(1)) and negative_english(t):
        z = max(z, zipf(m.group(1)))
    return z


def _head_analysis(compound_type: str | None) -> str:
    """The compound's own analysis without internal ones or rule citations, folded to ASCII:
    'karmadhāraya; … internal asaṅga is nañ-tatpuruṣa' -> 'karmadharaya'."""
    t = _fold(compound_type or "")
    t = re.sub(r"^[\w-]+-pada:\s*", "", t)
    return re.split(r"[;(]|,\s*(?:\d|internal|with|containing|astadhyayi)|\s+(?:in the pada|with)\s", t)[0].strip()


def relation_of(compound_type: str | None) -> str | None:
    """Map a construal's compound.type string to a relation; None when it is not a compound."""
    full = _fold(compound_type or "")
    if not full or "sandhi" in full:
        return None
    t = _head_analysis(compound_type)
    for key, rel in (("bahuvrihi", "bahuvrihi"), ("upapada", "upapada"), ("nan-tatpurusa", "nan"),
                     ("karmadharaya", "karmadharaya"), ("samanadhikarana", "karmadharaya")):
        if key in t:
            return rel
    if re.search(r"(trtiya|dvitiya|caturthi|pancami)-tatpurusa", t):
        return "kta-tatpurusa"
    if "dvandva" in t:
        return "dvandva"
    if "tatpurusa" in t or "pradi" in t:
        return "tatpurusa"
    return None


def case_role(compound_type: str | None) -> str | None:
    """The English preposition a case-named tatpuruṣa implies for its modifier."""
    t = _head_analysis(compound_type)
    for k, v in (("trtiya", "by"), ("dvitiya", "to"), ("saptam", "in"), ("pancami", "from"), ("caturthi", "for"),
                 ("sasthi", "of")):
        if k in t:
            return v
    return None


def candidates(members: list[dict], relation: str, compound_type: str | None = None, referent: str | None = None,
               ngram: bool = True) -> list[dict]:
    """Every candidate built for the compound, scored, best first; rejected ones carry `rejected`.
    `referent` adds `with_referent` to adjectival candidates; `ngram` scores phrases by book frequency
    and register (network, cached; off only for offline callers)."""
    rel = relation if relation in PATTERNS else "tatpurusa"
    possessive = any(possessive_member(m) for m in members)
    if possessive:
        members = [m for m in members if not possessive_member(m)]
    ms = _normalize(members, rel)
    if not ms:
        return []
    gen, used_map = ms, None
    if rel in ("tatpurusa", "karmadharaya", "kta-tatpurusa", "upapada") and len(ms) >= 2:
        col = _collapse(ms, _structure(ms, compound_type))
        if col:
            gen, used_map = col
    elif rel == "bahuvrihi" and len([m for m in ms if not m["negative"]]) >= 3 and \
            _structure(ms, compound_type) == "coord" and ms[1].get("role") is None:
        ms[1] = {**ms[1], "role": "and"}             # sukha-duḥkha-saṃjñā: the internal dvandva is the attribute
        gen = ms
    if possessive and rel in ("nan", "derivative", "bahuvrihi"):
        raw = _possessives(gen)
    elif rel in ("nan", "derivative"):
        raw = _privatives(gen)
    elif rel == "bahuvrihi":
        raw = _bahuvrihi(gen)
    elif rel == "kta-tatpurusa":
        raw = _kta(gen)
    elif rel == "upapada":
        raw = _upapada(gen)
    elif rel == "dvandva":
        raw = _dvandva(gen)
    else:
        raw = _tatpurusa(gen, rel)
    if used_map is not None:                          # back to the real members
        hi = len(ms) - 1
        for c in raw:
            out: dict[int, list[str]] = {}
            for k, ws in c["used"].items():
                if k == 1:
                    out.setdefault(hi, []).extend(ws)
                    continue
                for w in ws:
                    for i, en in (used_map.get(w) or {i: [w] for i in range(hi)}).items():
                        out.setdefault(i, []).extend(en)
            c["used"] = out
    stems = set()
    for m in members:
        f = _fold(m.get("stem") or "")
        if len(f) >= 3:
            stems |= {f, f[:-1]} if len(f) >= 5 else {f}      # guṇa ~ guna, veda ~ ved-
    para = paraphrase(gen, rel)
    out, seen = [], set()
    for c in raw:
        if c["form"] in seen:
            continue
        seen.add(c["form"])
        base = c["pattern"].split(" and ")[0] if c.get("coordinated") else c["pattern"]
        prior = PATTERNS[rel].get(base)
        if prior is None:
            continue
        e = _evaluate(c, ms, stems, prior)
        e["paraphrase"] = para
        if referent and (RESULT_POS.get(base) == "adj" or base in ADJ_PHRASES
                         or (e["kind"] == "attested" and "adj" in pos_of(e["form"]))):
            e["with_referent"] = f"{referent} {e['form']}" if e["kind"] == "phrase" else f"{e['form']} {referent}"
        out.append(e)
    if ngram:
        _use_and_register(out)
    out.sort(key=lambda e: (e["rejected"] is not None, -e["score"]))
    return out


NGRAM_WEIGHT = 0.15   # score per decade of book frequency above NGRAM_REF (a phrase never used: -NGRAM_WEIGHT)
NGRAM_REF = 1e-9      # Google Books mean relative frequency since 1900 ('pure scent' 7.6e-10, 'sweet savour' 2.5e-8)
COLLOQUIAL_TAGS = {"slang", "informal", "colloquial", "nonstandard"}
ELEVATED_TAGS = {"archaic", "literary", "poetic", "dated", "biblical"}


def phrase_register(form: str) -> str | None:
    """'colloquial', 'elevated', 'mixed' or None, from the main-sense register tags of the phrase's content
    words (english_bench.profile)."""
    tags = set()
    for t in re.findall(r"[a-z]+", form.lower()):
        if t in GLUE or t in ARTICLES or len(t) < 3:
            continue
        tags |= set(bench.profile(t)["register"])
    col, ele = bool(tags & COLLOQUIAL_TAGS), bool(tags & ELEVATED_TAGS)
    return "mixed" if col and ele else "colloquial" if col else "elevated" if ele else None


def _use_and_register(out: list[dict]) -> None:
    """Score the unrejected phrases by their Google Books frequency and their register (module docstring)."""
    phrases = [c for c in out if c["kind"] == "phrase" and not c["rejected"]]
    ask = [c["form"] for c in phrases if len(c["form"].split()) <= 5]
    freqs = bench.phrase_freq(ask) if ask else {}
    for c in phrases:
        f = freqs.get(c["form"]) if c["form"] in freqs else None
        c["ngram"] = f
        if c["form"] not in freqs:
            c["why"].append("Ngram: longer than five words, frequency not looked up")
        elif f is None:
            c["why"].append("Ngram: lookup failed, frequency unknown (not scored)")
        elif f <= 0:
            c["score"] = round(c["score"] - NGRAM_WEIGHT, 3)
            c["why"].append("Ngram: never in books since 1900")
        else:
            c["score"] = round(c["score"] + NGRAM_WEIGHT * max(-1.0, min(3.0, math.log10(f / NGRAM_REF))), 3)
            c["why"].append(f"Ngram: {f:.2e} in books since 1900")
        reg = phrase_register(c["form"])
        c["register"] = reg
        if reg in ("colloquial", "mixed"):
            c["score"] = round(c["score"] - 0.3, 3)
            c["why"].append(f"register: {reg}")


FLOOR = 0.75   # a formation scoring below this is not put on the card just to fill a slot


def formations(members: list[dict], relation: str, k: int = 3, compound_type: str | None = None,
               referent: str | None = None) -> list[dict]:
    """≤ k candidates, best first, none rejected. When both exist, the best formation (or existing
    word) and the best phrase are both in the list, so the comparison is always on the card."""
    ok = [c for c in candidates(members, relation, compound_type, referent) if not c["rejected"]
          and (c["kind"] != "formation" or c["score"] >= FLOOR)]
    top = ok[:k]
    if k >= 2:
        for kinds in (("formation", "attested"), ("phrase",)):
            if not any(c["kind"] in kinds for c in top):
                best = next((c for c in ok if c["kind"] in kinds), None)
                if best:
                    top = top[: k - 1] + [best]
    return [{key: v for key, v in c.items() if key != "rejected"} for c in top]


if __name__ == "__main__":
    import json
    demo = [{"stem": "nir", "words": [], "pos": "particle", "negative": True},
            {"stem": "māna", "words": ["pride", "proud"], "pos": "noun"},
            {"stem": "moha", "words": ["delusion", "deluded"], "pos": "noun", "role": "and"}]
    print(json.dumps(formations(demo, "bahuvrihi", 4), ensure_ascii=False, indent=1))
