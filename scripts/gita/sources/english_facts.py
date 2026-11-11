#!/usr/bin/env python3
"""English dictionary facts for the writer, by key only (DESIGN.md v2 §0 P4, §4 "Code answers by key").

The writer states what it is looking for (sense, the English form the Sanskrit requires, the root, the words
it has in mind); code answers each named word, root, formation and phrase with exact entries. Forward lookup
only: no search by description, no ranking by fit, no embeddings, no model of any size. Zipf is a fact,
never a filter. An empty answer means "not found in these dictionaries", never "no such English exists".

    dictionary_record(word, pos=None, form=None, max_senses=4, max_chars=1200)
    root_family(sanskrit_root, pos=None, form=None, cap=25)
    formation_record(form, parts)
    phrase_record(text)
    answer_lookups(requests, total_chars=24000)  -> one deduplicated block for a whole Turn-A payload
    resolve_sense(sense_id)                      -> the full text of one cited sense, or None
    bridge_check()                               -> defects of the bridge table against etym.db ([] = clean)

Every function returns a dict with "status" in {ok, empty, unsupported, ambiguous, missing_source}.

    PY english_facts.py record yoke --pos verb --form present_participle
    PY english_facts.py family yuj --pos verb
    PY english_facts.py formation unyoked un- yoked
    PY english_facts.py phrase "take to heart"
    PY english_facts.py sense wiktionary:yoke/verb#6
    PY english_facts.py lookups TURN_A.json
    PY english_facts.py build-index            (one pass over the raw Wiktionary dump, about 30 s)
    PY english_facts.py bridge-check
PY is prakriya/tmp/english/benchenv/bin/python (wordfreq, pronouncing).

------------------------------------------------------------------------------------------------ sources
english.db  defs (wiktionary, webster1913, gcide, oewn2025), inflections, phrases.
etym.db     entry, etym (text), etymon (ordered chain), pie (root template rows).
INDEX       built here from the raw kaikki dump (english.db's Wiktionary rows point into it by line number):
            ipa, dated quotations per sense, etymology chain templates, affix templates (af/prefix/suffix/
            confix/compound) of every English entry.
BRIDGE      scripts/gita/sources/data/sanskrit_pie_bridge.json: one row per Sanskrit root (the grammar store's
            dhātu and Dhātupāṭha id) with its PIE etymon and evidence, or "no_secure_pie"; and per PIE root a
            family curated by the lead (inherited reflexes and Latin/Greek borrowings that keep the root's
            sense), each member with its etym.db evidence. Code adds only a one-step affix closure.

------------------------------------------------------------------------------------------------ sense ids
"<source>:<headword>/<pos>[.<k>]#<n>": source wiktionary | webster1913 | gcide | oewn2025; pos normalised
(noun, verb, adj, adv, ...); k numbers the separate entries of one headword and POS in source order (a
Wiktionary etymology, a Webster v. t. and v. i. article), omitted for the first; n is the sense's place in
that entry, from 1, in dictionary order (Wiktionary's #sN, Webster's text order; OEWN's is synset order,
which is not a sense rank). A record shows senses as "n [tags] text" under their entry id.
"""
from __future__ import annotations

import argparse
import functools
import gzip
import json
import os
import re
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ENGLISH_DIR = Path(os.environ.get("GITA_ENGLISH_DIR", "/Users/eeshan/Dev/prakriya/tmp/english"))
ENGLISH_DB = ENGLISH_DIR / "english.db"
ETYM_DB = ENGLISH_DIR / "etym.db"
RAW_ROOT = Path("/Users/eeshan/Dev/prakriya")
RAW_WIKT = RAW_ROOT / "sources/raw/upstream_data/english/kaikki-english/kaikki.org-dictionary-English.jsonl.gz"
RAW_WEBSTER = RAW_ROOT / "sources/raw/upstream_data/english/webster1913_pg29765.txt"
INDEX_DIR = REPO / "internal/gita_pipeline/sources/english_facts"
INDEX_DB = INDEX_DIR / "wiktionary_extra.sqlite"
BRIDGE = HERE / "data/sanskrit_pie_bridge.json"

SOURCES = ("wiktionary", "webster1913", "gcide", "oewn2025")

# ------------------------------------------------------------------------------------------- POS and forms
_POS = {
    "noun": "noun", "n": "noun", "n.": "noun", "n. pl.": "noun", "n.pl.": "noun", "n. sing. & pl.": "noun",
    "verb": "verb", "v": "verb", "v.": "verb", "v. t.": "verb", "v. i.": "verb", "v.t.": "verb", "v.i.": "verb",
    "v. t. & i.": "verb", "v. i. & t.": "verb", "transitive verb": "verb", "intransitive verb": "verb",
    "adj": "adj", "adjective": "adj", "a": "adj", "a.": "adj", "s": "adj", "p. a.": "adj", "p. p. & a.": "adj",
    "adv": "adv", "adverb": "adv", "adv.": "adv", "r": "adv",
    "prep": "prep", "prep.": "prep", "preposition": "prep",
    "pron": "pron", "pron.": "pron", "pronoun": "pron",
    "conj": "conj", "conj.": "conj", "conjunction": "conj",
    "intj": "intj", "interj.": "intj", "interjection": "intj",
    "name": "name", "prefix": "prefix", "suffix": "suffix", "phrase": "phrase", "det": "det", "num": "num",
    "particle": "particle", "participle": "participle", "p. p.": "participle", "p. pr.": "participle",
    "vb. n.": "noun",
}
WORD_POS = {"noun", "verb", "adj", "adv"}


def norm_pos(label):
    """A source's POS label → the shared name ('v. t.' → verb, 'a.' → adj, 's' → adj, 'r' → adv), else None."""
    if label is None:
        return None
    s = re.sub(r"\s+", " ", str(label).strip().lower())
    return _POS.get(s)


# A required English form → the inflection tags that attest it (Wiktionary's own tags in english.db).
FORMS = {
    "present_participle": ({"participle", "present"}, "verb"),
    "gerund": ({"participle", "present"}, "verb"),
    "past_participle": ({"participle", "past"}, "verb"),
    "past": ({"past"}, "verb"),
    "third_singular": ({"third-person", "singular", "present"}, "verb"),
    "plural": ({"plural"}, "noun"),
    "comparative": ({"comparative"}, "adj"),
    "superlative": ({"superlative"}, "adj"),
}
BAD_INFL = {"archaic", "obsolete", "misspelling", "alt-of", "nonstandard", "dialectal", "rare", "form-of"}


def _result(status, **kw):
    out = {"status": status}
    out.update({k: v for k, v in kw.items() if v not in (None, [], {}, "")})
    return out


def _fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


# ------------------------------------------------------------------------------------------- connections
@functools.lru_cache(maxsize=None)
def _db(path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
    return con


def _missing():
    gone = [str(p) for p in (ENGLISH_DB, ETYM_DB, INDEX_DB, BRIDGE) if not p.exists()]
    return gone


def _check_sources(*paths):
    gone = [str(p) for p in paths if not Path(p).exists()]
    return _result("missing_source", missing=gone) if gone else None


# ------------------------------------------------------------------------------------------- dictionary rows
_UNDER = re.compile(r"\s*\[under: [^\]]*\]\s*$")
_STUB = re.compile(r"^\(([A-Z][A-Za-z. &]{1,30})\)\.?$")
_EG = re.compile(r"\s*\(e\.g\. .*\)\s*$")


@functools.lru_cache(maxsize=4096)
def _entries(hw, source):
    """All entries of headword `hw` (lowercase) in one source, in source order:
    [(entry_id, pos, headword, [(n, tags, text)])]. Wiktionary and Webster/GCIDE entries are grouped by their
    locus (one dictionary article), OEWN by POS. Webster field-label stubs ('(Math.)') are joined to the next
    sense as a tag; Wiktionary's '[under: …]' heading notes are dropped."""
    rows = _db(str(ENGLISH_DB)).execute(
        "select id, headword, pos, tags, definition, locus from defs where hw=? and source=? and kind='sense' order by id",
        (hw, source)).fetchall()
    groups = []  # (group key, pos, headword, rows)
    index = {}
    for rid, headword, pos, tags, text, locus in rows:
        npos = norm_pos(pos) or (pos or "other")
        if source == "oewn2025":
            key = npos
        else:
            key = locus.split("#")[0] if source == "wiktionary" else locus
        if key not in index:
            index[key] = len(groups)
            groups.append([key, npos, headword, []])
        groups[index[key]][3].append((rid, tags or "", text or "", locus))
    out, count = [], {}
    for key, npos, headword, items in groups:
        if source == "wiktionary":
            items.sort(key=lambda r: int(r[3].rsplit("#s", 1)[1]) if "#s" in r[3] else 0)
        senses, pending = [], None
        for _, tags, text, _ in items:
            m = _STUB.match(text.strip()) if source in ("webster1913", "gcide") else None
            if m:
                pending = m.group(1)
                continue
            text = _UNDER.sub("", text).strip()
            if pending:
                tags = ",".join(t for t in (pending, tags) if t)
                pending = None
            senses.append((len(senses) + 1, tags, text))
        if not senses:
            continue
        name = f"{hw}/{npos}"
        count[name] = count.get(name, 0) + 1
        if count[name] > 1:
            name += f".{count[name]}"
        lines = [int(re.search(r":(\d+)$", key).group(1))] if source == "wiktionary" and re.search(r":(\d+)$", key) else []
        out.append((f"{source}:{name}", npos, headword, senses, lines))
    return out


def resolve_sense(sense_id):
    """'wiktionary:yoke/verb#6' → {"id", "pos", "text", "tags"}; None when the id does not exist."""
    m = re.match(r"^(\w+):(.+?)/(\w+)(?:\.(\d+))?#(\d+)$", sense_id or "")
    if not m or m.group(1) not in SOURCES or not ENGLISH_DB.exists():
        return None
    source, hw, pos, k, n = m.group(1), m.group(2), m.group(3), m.group(4), int(m.group(5))
    want = f"{source}:{hw}/{pos}" + (f".{k}" if k else "")
    for eid, npos, headword, senses, _ in _entries(hw, source):
        if eid == want and 1 <= n <= len(senses):
            _, tags, text = senses[n - 1]
            return {"id": sense_id, "pos": npos, "headword": headword, "tags": tags, "text": text}
    return None


# ------------------------------------------------------------------------------------------- inflections
@functools.lru_cache(maxsize=4096)
def _inflection_of(form):
    """Lemmas of which `form` is an attested inflection: [(lemma, pos, tags)] (Wiktionary rows; misspellings,
    alternative spellings and archaic forms dropped)."""
    out = []
    for lemma, tags in _db(str(ENGLISH_DB)).execute(
            "select lemma, tags from inflections where form=? and source='wiktionary'", (form,)):
        t = set((tags or "").split(","))
        if t & BAD_INFL or not lemma or lemma == form:
            continue
        pos = "verb" if t & {"participle", "past", "third-person", "gerund"} else \
              "adj" if t & {"comparative", "superlative"} else "noun" if "plural" in t else None
        key = (lemma, pos, ",".join(sorted(t)))
        if key not in out:
            out.append(key)
    return out


def _form_name(tags):
    t = set(tags.split(","))
    for name, (need, _) in FORMS.items():
        if name == "gerund":
            continue
        if need <= t and not (name == "past" and "participle" in t):
            return name
    return tags


@functools.lru_cache(maxsize=4096)
def _forms_of(lemma, form):
    """Attested inflections of `lemma` in the required form: (attested, archaic)."""
    need, _ = FORMS[form]
    good, old = [], []
    for f, tags in _db(str(ENGLISH_DB)).execute(
            "select form, tags from inflections where lemma=? and source='wiktionary'", (lemma,)):
        t = set((tags or "").split(","))
        if not need <= t or (form == "past" and "participle" in t) or t & {"misspelling", "alt-of"}:
            continue
        (old if t & {"archaic", "obsolete", "dialectal", "nonstandard"} else good).append(f)
    return sorted(set(good)), sorted(set(old) - set(good))


def _regular_form(lemma, form):
    """The regular English spelling of `form` for `lemma` (a rule, not an attestation): -s/-es/-ies; -ed/-ing
    with silent-e dropping, y→i, and final-consonant doubling for one-syllable consonant-vowel-consonant words;
    -er/-est. Irregular words come out regular; the caller labels the result unattested."""
    w = lemma.lower()
    cvc = bool(re.fullmatch(r"[^aeiou]*[aeiou][^aeiouwxy]", w))
    if form in ("third_singular", "plural"):
        if re.search(r"(s|x|z|ch|sh)$", w):
            return w + "es"
        return w[:-1] + "ies" if re.search(r"[^aeiou]y$", w) else w + "s"
    if form in ("present_participle", "gerund"):
        if w.endswith("ie"):
            return w[:-2] + "ying"
        if w.endswith("e") and not re.search(r"(ee|ye|oe)$", w):
            return w[:-1] + "ing"
        return (w + w[-1] if cvc else w) + "ing"
    if form in ("past", "past_participle", "comparative", "superlative"):
        suf = {"past": "ed", "past_participle": "ed", "comparative": "er", "superlative": "est"}[form]
        if w.endswith("e"):
            return w + suf[1:]
        if re.search(r"[^aeiou]y$", w):
            return w[:-1] + "i" + suf
        return (w + w[-1] if cvc else w) + suf
    return None


# ------------------------------------------------------------------------------------------- etymology
_LANG = {"Middle English": "ME", "Old English": "OE", "Proto-West Germanic": "PWG", "Proto-Germanic": "PG",
         "Proto-Indo-European": "PIE", "Latin": "L.", "Late Latin": "LL", "Medieval Latin": "ML", "New Latin": "NL",
         "Old French": "OF", "Middle French": "MF", "Anglo-Norman": "AN", "French": "F", "Ancient Greek": "Gk",
         "Old Norse": "ON", "Sanskrit": "Skt", "Middle Dutch": "MDu", "Italian": "It.", "Spanish": "Sp.",
         "English": "E.", "Proto-Italic": "PIt", "Old High German": "OHG"}


def _etym_rows(word):
    return _db(str(ETYM_DB)).execute(
        "select e.id, e.pos, e.etym_no, t.text from entry e left join etym t on t.id=e.etym_id where e.word=? and e.form_of=0",
        (word,)).fetchall()


def _pie_named(eid, text):
    """PIE roots of an entry that its own etymology text names (root-template rows can name an affix's root:
    kinase is tagged *steh₂- through -ase; such rows are not shown)."""
    out = []
    for root, rid in _db(str(ETYM_DB)).execute("select root, rid from pie where entry_id=?", (eid,)):
        if root and ("*" + root) in (text or "") and root not in out:
            out.append(root)
    return out


def _pie_gloss(eid, root):
    row = _db(str(ETYM_DB)).execute(
        "select gloss from etymon where entry_id=? and lang='Proto-Indo-European' and term=? and gloss<>'' limit 1",
        (eid, root)).fetchone()
    if row:
        return row[0]
    row = _db(str(ETYM_DB)).execute(
        "select gloss from etymon where lang='Proto-Indo-European' and term=? and gloss<>'' group by gloss order by count(*) desc limit 1",
        (root,)).fetchone()
    return row[0] if row else None


def _first_sentences(text, limit=200):
    head = re.split(r"\n", text or "")[0].strip()
    if len(head) <= limit:
        return head
    cut = head[:limit]
    return cut[: cut.rfind(" ")] + " …"


def etymology(word, pos=None):
    """The etymology of `word` (in `pos` when given): text head, ordered chain, PIE roots it names. When the
    entry names no PIE root, the root is taken one step away: from a same-word entry its chain derives from
    (yoke v. ← OE ġeoc, the noun's chain), or from the base of an English affix derivation (knowable ← know)."""
    rows = _etym_rows(word)
    if pos:
        sel = [r for r in rows if norm_pos(r[1]) == pos] or rows
    else:
        sel = rows
    if not sel:
        return None
    eid, epos, _, text = sel[0]
    chain = [(lang, term) for lang, term in _db(str(ETYM_DB)).execute(
        "select lang, term from etymon where entry_id=? order by ord", (eid,))]
    out = {"text": _first_sentences(text)} if text else {}
    tchain, parts = _template_chain(word, epos)
    if tchain:
        out["chain"] = tchain
    elif chain:
        out["chain"] = " < ".join(f"{_LANG.get(l, l)} {t}" for l, t in chain if l != "Proto-Indo-European")
    if parts:
        out["parts"] = parts
    pies = _pie_named(eid, text)
    via = None
    if not pies:
        terms = {t for _, t in chain}
        for oid, opos, _, otext in rows:
            if oid == eid:
                continue
            oterms = {t for (t,) in _db(str(ETYM_DB)).execute("select term from etymon where entry_id=?", (oid,))}
            if terms & oterms and _pie_named(oid, otext):
                pies, via, eid = _pie_named(oid, otext), f"{word} ({opos})", oid
                break
    if not pies and INDEX_DB.exists():
        base = _affix_base(word)
        if base and base != word:
            for oid, opos, _, otext in _etym_rows(base):
                if _pie_named(oid, otext):
                    pies, via, eid = _pie_named(oid, otext), base, oid
                    break
    if pies:
        out["pie"] = [f"*{r} " + (f"'{g}'" if (g := _pie_gloss(eid, r)) else "") for r in pies]
        out["pie"] = [p.strip() for p in out["pie"]]
        if via:
            out["pie_via"] = via
    return out or None


_CODE = {"enm": "ME", "ang": "OE", "gmw-pro": "PWG", "gem-pro": "PG", "la": "L.", "la-lat": "LL", "la-med": "ML",
         "la-new": "NL", "LL": "LL", "ML.": "ML", "fro": "OF", "frm": "MF", "fr": "F", "xno": "AN", "grc": "Gk",
         "non": "ON", "sa": "Skt", "dum": "MDu", "it": "It.", "es": "Sp.", "en": "E.", "nl": "Du.", "de": "G.",
         "itc-pro": "PIt", "gml": "MLG", "goh": "OHG", "frk": "Frankish", "ine-pro": "PIE"}


@functools.lru_cache(maxsize=4096)
def _template_chain(word, pos):
    """The etymology chain of the Wiktionary entry (word, pos) from its own templates (exact language codes)
    and its affix/compound analysis: ('ME stedefast < OE stedefæst < PG *stadifastuz', 'stead + fast')."""
    if not INDEX_DB.exists():
        return None, None
    db = _db(str(INDEX_DB))
    lines = [l for (l, p) in db.execute("select line, pos from ent where word=? and form_of=0", (word,))
             if not pos or norm_pos(p) == norm_pos(pos)]
    for line in lines:
        chain = [f"{_CODE.get(lang, lang)} {term}" for lang, term in db.execute(
            "select lang, term from chain where line=? order by ord", (line,)) if lang != "ine-pro"]
        aff = db.execute("select parts from aff where line=? and lang='en' limit 1", (line,)).fetchone()
        parts = " + ".join(json.loads(aff[0])) if aff else None
        if chain or parts:
            return " < ".join(dict.fromkeys(chain)) or None, parts
    return None, None


@functools.lru_cache(maxsize=4096)
def _affix_base(word):
    """The single lexical base of an English affix derivation of `word` (index aff rows, lang en), else None."""
    row = _db(str(INDEX_DB)).execute(
        "select base from aff where word=? and lang='en' and base is not null limit 1", (word,)).fetchone()
    return row[0] if row else None


@functools.lru_cache(maxsize=1)
def _webster_lines():
    with open(RAW_WEBSTER, encoding="utf-8", errors="replace") as f:
        return f.read().split("\n")


def _webster_etym(locus):
    """Webster 1913's 'Etym: [...]' for the article at `locus` (path:LINE), from the raw text."""
    m = re.search(r":(\d+)$", locus or "")
    if not m or not RAW_WEBSTER.exists():
        return None
    lines = _webster_lines()
    i = int(m.group(1))
    block = " ".join(lines[max(0, i - 1): i + 8])
    e = re.search(r"Etym: \[([^\]]*)\]", block)
    return re.sub(r"\s+", " ", e.group(1)).strip() if e else None


# ------------------------------------------------------------------------------------------- sound, frequency
def _zipf(word):
    if not re.fullmatch(r"[A-Za-z']+", word):
        return None  # a hyphenated or multiword string gets its parts' frequency: not a fact about it
    try:
        from wordfreq import zipf_frequency
        return round(zipf_frequency(word, "en"), 2)
    except Exception:
        return None


def _stress(word, lines=()):
    out = {}
    try:
        import pronouncing
        pats = []
        for ph in pronouncing.phones_for_word(word.lower()):
            s = pronouncing.stresses(ph)
            if s not in pats:
                pats.append(s)
        if pats:
            out["cmu"] = pats
    except Exception:
        pass
    if INDEX_DB.exists():
        ipas = []
        q = "select ipa from ipa where line in (%s)" % ",".join("?" * len(lines)) if lines else \
            "select ipa from ipa where line in (select line from ent where word=?)"
        for (ipa,) in _db(str(INDEX_DB)).execute(q, tuple(lines) if lines else (word,)):
            if ipa not in ipas and len(ipas) < 2:
                ipas.append(ipa)
        if ipas:
            out["ipa"] = ipas
    return out or None


def _quotations(lines, shown, limit=2):
    """Dated Wiktionary quotations of the shown senses: '[entry#n] YEAR, author: text'."""
    if not INDEX_DB.exists() or not lines:
        return []
    out = []
    for eid, line, ns in shown:
        for n in ns:
            # english.db's #sN is the raw sense index; n is the shown rank of that sense
            row = _db(str(INDEX_DB)).execute(
                "select year, ref, text from quote where line=? and sense=? limit 1", (line, n[1])).fetchone()
            if row:
                year, ref, text = row
                who = ref.split(",")[1].strip() if ref.count(",") >= 1 else ""
                who = re.sub(r"\[[^\]]*\]", "", who).strip()[:40]
                t = text if len(text) <= 150 else text[:150].rsplit(" ", 1)[0] + " …"
                out.append(f"{eid}#{n[0]} {year}{', ' + who if who else ''}: {t}")
                if len(out) >= limit:
                    return out
    return out


# ------------------------------------------------------------------------------------------- dictionary_record
def dictionary_record(word, pos=None, form=None, max_senses=4, max_chars=1200):
    """Everything the dictionaries say about one word the writer named.

    word   the English word as the writer has it (a lemma or an inflected form; case kept for names).
    pos    noun | verb | adj | adv (any source label is accepted: 'v. t.', 'transitive verb', 'n', 'a.').
    form   one of FORMS (present_participle, past_participle, past, third_singular, plural, comparative,
           superlative, gerund): the attested inflection of the lemma in that form is returned.
    Returns {status, word, lemma?, inflection_of?, form?, senses: {entry_id: ["n [tags] text"]}, more?,
             names?, etymology?, zipf?, stress?, quotations?, truncated?}. Senses are those of the word itself
    and, for an inflected form ('yoking'), of its lemma in that POS ('yoke' verb). GCIDE senses appear only
    where they are not already in Webster 1913 word for word. Capitalised Wiktionary entries are listed under
    names. status empty: no dictionary on disk has the word (unknown, not wrong)."""
    gone = _check_sources(ENGLISH_DB, ETYM_DB)
    if gone:
        return gone
    word = unicodedata.normalize("NFC", (word or "").strip())
    if not word:
        return _result("unsupported", reason="empty word")
    npos = norm_pos(pos) if pos else None
    if pos and npos not in WORD_POS | {"prep", "pron", "conj", "intj", "name"}:
        return _result("unsupported", word=word, reason=f"unknown POS {pos!r}")
    if form and form not in FORMS:
        return _result("unsupported", word=word, reason=f"unknown form {form!r}; known: {sorted(FORMS)}")
    hw = word.lower()
    infl = _inflection_of(hw)
    own = {s: _entries(hw, s) for s in SOURCES}
    own_pos = {e[1] for src, es in own.items() for e in es if src != "wiktionary" or e[2][:1].islower()}
    # the lemma whose senses are shown: the word itself, or the lemma of which it is an inflection in pos
    lemma, lemma_pos = hw, npos
    infl_rows = [(l, p, t) for l, p, t in infl if not npos or p == npos]
    if infl_rows and (not npos or npos not in own_pos or form):
        lemma, lemma_pos = infl_rows[0][0], infl_rows[0][1]
    want_pos = npos or (FORMS[form][1] if form else None)

    senses, more, names, shown, lines_all = {}, {}, [], [], []
    seen_text = set()
    for source in SOURCES:
        for src_hw in dict.fromkeys([hw, lemma]):
            for eid, epos, headword, ss, lines in _entries(src_hw, source):
                if source in ("wiktionary", "oewn2025") and headword[:1].isupper() and not word[:1].isupper():
                    if len(names) < 3:
                        names.append(f"{headword} ({epos}): {ss[0][2][:80]}")
                    continue
                if epos == "name" and not word[:1].isupper():
                    if len(names) < 3:
                        names.append(f"{headword}: {ss[0][2][:80]}")
                    continue
                pos_here = want_pos if src_hw == hw or not lemma_pos else lemma_pos
                if pos_here and epos != pos_here:
                    continue
                kept = []
                for n, tags, text in ss:
                    key = re.sub(r"\W+", " ", text.lower()).strip()
                    if source == "gcide" and any(w.startswith(key) for w in seen_text):
                        continue  # GCIDE repeats Webster 1913 (often with the quotation cut off)
                    if source == "webster1913":
                        seen_text.add(key)
                    if source == "oewn2025":
                        text = _EG.sub("", text)
                    kept.append((n, tags, text))
                if not kept:
                    continue
                senses[eid] = [f"{n} [{tags}] {t}" if tags else f"{n} {t}" for n, tags, t in kept[:max_senses]]
                if len(kept) > max_senses:
                    more[eid] = len(kept) - max_senses
                if source == "wiktionary" and lines:
                    lines_all += lines
                    # raw sense index of each shown sense, for quotations
                    raw = _db(str(ENGLISH_DB)).execute(
                        "select locus from defs where hw=? and source='wiktionary' and locus like ? order by id",
                        (src_hw, f"%:{lines[0]}#s%")).fetchall()
                    idx = sorted(int(r[0].rsplit('#s', 1)[1]) for r in raw)
                    shown.append((eid, lines[0], [(k + 1, idx[k]) for k in range(min(len(idx), max_senses))]))
    if not senses and not infl and not names and not any(own.values()):
        return _result("empty", word=word, pos=npos, note="not in Wiktionary, Webster 1913, GCIDE or OEWN "
                       "(unknown to these dictionaries, not wrong)")

    if want_pos and not senses:
        have = sorted({e[1] for src in SOURCES for h in dict.fromkeys([hw, lemma]) for e in _entries(h, src)})
        if have:
            # the word exists in another part of speech: give those senses rather than nothing (a writer asking for
            # 'refuge' as an adjective still needs the noun's senses), saying the requested POS has none
            alt = dictionary_record(word, None, None, max_senses, max_chars)
            if isinstance(alt, dict) and alt.get("status") == "ok":
                alt["requested_pos_absent"] = f"no {want_pos} sense; senses of {', '.join(have)} given"
                return alt
        return _result("empty", word=word, pos=want_pos, other_pos=have,
                       inflection_of=[f"{l} ({p}, {_form_name(t)})" for l, p, t in infl[:4]] or None,
                       note=f"no {want_pos} sense in these dictionaries")
    rec = {"status": "ok", "word": word}
    if npos:
        rec["pos"] = npos
    if infl:
        rec["inflection_of"] = [f"{l} ({p}, {_form_name(t)})" for l, p, t in infl[:4]]
    if lemma != hw:
        rec["lemma"] = lemma
    if form:
        good, old = _forms_of(lemma, form)
        if good:
            rec["form"] = {form: good}
        else:
            reg = _regular_form(lemma, form)
            rec["form"] = {form: [], "regular_unattested": reg, "note": "no attested inflection in this form"}
        if old:
            rec["form"]["archaic"] = old
    rec["senses"] = senses
    if more:
        rec["more"] = more
    if names:
        rec["names"] = names
    ety = etymology(lemma, lemma_pos or npos)
    if not ety:
        for eid, epos, headword, ss, lines in _entries(lemma, "webster1913")[:1]:
            loc = _db(str(ENGLISH_DB)).execute(
                "select locus from defs where hw=? and source='webster1913' order by id limit 1", (lemma,)).fetchone()
            w = _webster_etym(loc[0]) if loc else None
            if w:
                ety = {"webster": w[:160]}
    if ety:
        rec["etymology"] = ety
    z = _zipf(word)
    if z is not None:
        rec["zipf"] = z
    st = _stress(word, () if lemma != hw else tuple(lines_all))
    if st:
        rec["stress"] = st
    q = _quotations(lines_all, shown)
    if q:
        rec["quotations"] = q
    return _fit(rec, max_chars)


def _size(obj):
    return len(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))


def _fit(rec, max_chars):
    """Trim a record to max_chars in a fixed order (GCIDE, OEWN and Webster before Wiktionary; extras before
    sense text), stopping at the first step that fits; `truncated` names the steps taken; `more` counts the
    senses not shown per entry. Every sense id stays resolvable with resolve_sense()."""
    if not max_chars or _size(rec) <= max_chars:
        return rec
    steps = []

    def shorten(n):
        for k, ss in rec["senses"].items():
            rec["senses"][k] = [s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " …" for s in ss]

    def cut(prefix, k):
        for eid in list(rec["senses"]):
            if eid.startswith(prefix) and len(rec["senses"][eid]) > k:
                extra = len(rec["senses"][eid]) - k
                rec["senses"][eid] = rec["senses"][eid][:k]
                rec.setdefault("more", {})[eid] = rec.get("more", {}).get(eid, 0) + extra

    plan = [("GCIDE omitted", lambda: [rec["senses"].pop(k) for k in list(rec["senses"]) if k.startswith("gcide:")]),
            ("OEWN ≤2", lambda: cut("oewn2025:", 2)),
            ("Webster ≤2", lambda: cut("webster1913:", 2)),
            ("1 quotation", lambda: rec.__setitem__("quotations", rec["quotations"][:1]) if rec.get("quotations") else None),
            ("names omitted", lambda: rec.pop("names", None)),
            ("etymology text omitted", lambda: rec.get("etymology", {}).pop("text", None)),
            ("senses ≤140 chars", lambda: shorten(140)),
            ("Wiktionary ≤3", lambda: cut("wiktionary:", 3)),
            ("OEWN, Webster ≤1", lambda: (cut("oewn2025:", 1), cut("webster1913:", 1))),
            ("quotations omitted", lambda: rec.pop("quotations", None)),
            ("senses ≤100 chars", lambda: shorten(100)),
            ("Wiktionary ≤2", lambda: cut("wiktionary:", 2)),
            ("OEWN omitted", lambda: [rec["senses"].pop(k) for k in list(rec["senses"]) if k.startswith("oewn2025:")]),
            ("Webster: first entry per POS", lambda: [rec["senses"].pop(k) for k in list(rec["senses"])
                                                       if k.startswith("webster1913:") and re.search(r"\.\d+$", k)]),
            ("Wiktionary ≤1", lambda: cut("wiktionary:", 1)),
            ("senses ≤70 chars", lambda: shorten(70))]
    for label, fn in plan:
        fn()
        steps.append(label)
        if _size(rec) <= max_chars - 70:
            break
    rec["truncated"] = f"{len(steps)} trim steps (last: {steps[-1]})"
    rec["senses"] = {k: v for k, v in rec["senses"].items() if v}
    return rec


# ------------------------------------------------------------------------------------------- bridge and family
@functools.lru_cache(maxsize=1)
def load_bridge():
    with open(BRIDGE, encoding="utf-8") as f:
        return json.load(f)


# One-step closure affixes, in the order closure words are listed (a fixed order, not a ranking).
AFFIXES = ("un-", "in-", "-able", "-ible", "-er", "-or", "-ing", "-ed", "-ness", "-ful", "-less", "-ly", "-ship", "-hood")
# Which of them attach to a base of each POS (a closure word must use affixes its member's POS takes: this keeps
# 'stabler' (from the noun stable 'stall') out of the adjective stable's closure).
AFFIX_POS = {"verb": {"un-", "in-", "-able", "-ible", "-er", "-or", "-ing", "-ed"},
             "noun": {"un-", "in-", "-ful", "-less", "-ship", "-hood", "-ed"},
             "adj": {"un-", "in-", "-ness", "-ly"}, "adv": {"un-"},
             "participle": {"un-", "in-", "-ly", "-ness"}}


@functools.lru_cache(maxsize=8192)
def _attested_pos(word):
    """POS of `word` as a headword: Wiktionary (lowercase entry, including entries kaikki marks form-of such as
    'agent noun of know'), Webster 1913, GCIDE or OEWN. [] when no dictionary has it."""
    ps = {norm_pos(p) or p for (p,) in _db(str(ENGLISH_DB)).execute(
        "select distinct pos from defs where hw=? and source in ('wiktionary','webster1913','gcide','oewn2025') "
        "and (headword=? or source in ('webster1913','gcide'))", (word, word))}
    if INDEX_DB.exists():
        ps |= {norm_pos(p) or p for (p,) in _db(str(INDEX_DB)).execute("select distinct pos from ent where word=?", (word,))}
    return sorted(p for p in ps if p)


def _closure(members):  # members: a list of curated member dicts (word, pos list, path, native)
    """One affix step from each curated member (and its attested verb forms): English words whose every affix
    analysis (Wiktionary affix templates, or 'From X + -er' in the etymology text) has that single base and only
    AFFIXES, attested as headwords. Listed by member (native first), then affix order; words whose every sense is
    obsolete, archaic, rare or dated come after the rest and are marked. → [(word, pos, formation, old, member)]."""
    out, seen = [], {m["word"] for m in members}
    db = _db(str(INDEX_DB))
    for mi, m in enumerate(members):
        if m.get("closure") is False or _homograph(m["word"], tuple(m["pos"])):
            continue  # another etymology of the same word and POS: a closure word could belong to either
        bases = [m["word"]]
        if "verb" in m["pos"]:
            for f in ("past_participle", "present_participle"):
                bases += _forms_of(m["word"], f)[0]
        for base in dict.fromkeys(bases):
            for (word,) in db.execute("select distinct word from aff where base=? and lang='en'", (base,)):
                if word in seen or not re.fullmatch(r"[a-z]+", word):
                    continue
                analyses = db.execute("select pos, parts, base from aff where word=? and lang='en'", (word,)).fetchall()
                ok, affs, pos, ps = True, [], None, None
                for apos, parts, abase in analyses:
                    pp = json.loads(parts)
                    a = [x for x in pp if x != abase]
                    allowed = set().union(*(AFFIX_POS.get(p, set()) for p in m["pos"])) if abase == m["word"] \
                        else AFFIX_POS["participle"]
                    if abase not in bases or not a or any(x not in allowed for x in a):
                        ok = False
                        break
                    if ps is None:
                        pos, ps, affs = apos, pp, a
                if not ok or not _attested_pos(word):
                    continue
                seen.add(word)
                old = _only_old(word)
                out.append(((old, mi, min(AFFIXES.index(x) for x in affs), word),
                            word, norm_pos(pos) or pos, " + ".join(ps), old, m))
    return [x[1:] for x in sorted(out, key=lambda x: x[0])]


@functools.lru_cache(maxsize=4096)
def _homograph(word, pos):
    """True when Wiktionary has two entries of `word` in one of the member's POS with different etymologies
    ('list' v. 'listen' and 'list' v. 'enumerate')."""
    rows = _db(str(INDEX_DB)).execute("select pos, etym_no from ent where word=? and form_of=0", (word,)).fetchall()
    for p in pos:
        if len({e for q, e in rows if norm_pos(q) == p}) > 1:
            return True
    return False


OLD_TAGS = {"obsolete", "archaic", "rare", "dated", "nonce-word", "hapax"}


@functools.lru_cache(maxsize=8192)
def _only_old(word):
    tags = [set((t or "").split(",")) for (t,) in _db(str(ENGLISH_DB)).execute(
        "select tags from defs where hw=? and headword=? and source='wiktionary'", (word, word))]
    return bool(tags) and all(t & OLD_TAGS for t in tags)


def _bridge_rows(q):
    q = unicodedata.normalize("NFC", (q or "").strip())
    rows = load_bridge()["roots"]
    return [r for r in rows if q in (r["root"], r["dhatu"], r["dp"])]


def root_family(sanskrit_root, pos=None, form=None, cap=25):
    """The English words of the same root and sense as a Sanskrit root.

    sanskrit_root  the root as the grammar store names it ('yuj'), its dhātu ('yujim̐r') or Dhātupāṭha id
                   ('07.0007'); a root whose homonyms have different etyma is ambiguous unless given by dhātu/id.
    pos, form      keep members of that POS; with a form, each verb (or noun, adj) member is replaced by its
                   attested inflection in that form, and members with none are listed in form_not_attested.
    Returns {status, root, bridge: found | no_secure_pie | no_mapping, pie?, verified?, note?, lemmas?,
             members: ["word [pos] path"], closure: ["word [pos] = parts"], more?, form_not_attested?}.
    Members are the lead's curated list (inherited first, then borrowed); closure adds one affix step, each
    word attested. Each list is capped at `cap` in that order (`more` counts the rest); never ranked by fit;
    no Zipf floor."""
    gone = _check_sources(BRIDGE, ENGLISH_DB, INDEX_DB)
    if gone:
        return gone
    npos = norm_pos(pos) if pos else None
    if pos and npos not in WORD_POS:
        return _result("unsupported", root=sanskrit_root, reason=f"unknown POS {pos!r}")
    if form and form not in FORMS:
        return _result("unsupported", root=sanskrit_root, reason=f"unknown form {form!r}")
    rows = _bridge_rows(sanskrit_root)
    if not rows:
        return _result("empty", root=sanskrit_root, bridge="no_mapping",
                       note="root not in the bridge table (not checked; not evidence that no English cognate exists)")
    ids = {(r["pie"][0]["id"] if r["pie"] else None) for r in rows}
    if len(ids) > 1:
        return _result("ambiguous", root=sanskrit_root, options=[
            f"{r['dhatu']} {r['dp']} {r['artha']}: " + (r["pie"][0]["id"] if r["pie"] else "no_secure_pie") for r in rows])
    row = rows[0]
    base = {"root": sanskrit_root, "dp": [r["dp"] for r in rows], "verified": all(r["verified"] for r in rows)}
    notes = [r["note"] for r in rows if r.get("note")]
    if not row["pie"]:
        return _result("ok", bridge="no_secure_pie", members=[], note=" ".join(dict.fromkeys(notes)) or None, **base)
    pid = row["pie"][0]["id"]
    fam = load_bridge()["families"].get(pid, {"members": [], "sense": row["pie"][0]["sense"], "lemmas": ""})
    members = sorted(fam["members"], key=lambda m: not m["native"])  # stable: curated order within each group
    closure = _closure(members)  # members are already native first
    out_m, out_c, no_form = [], [], []

    def keep(word, wpos):
        if npos and npos not in wpos:
            return None
        if not form:
            return word
        fpos = FORMS[form][1]
        if fpos not in wpos:
            return None
        good, _ = _forms_of(word, form)
        if not good:
            no_form.append(word)
            return None
        return good[0]

    for m in members:
        w = keep(m["word"], m["pos"])
        if w:
            label = f"{w} [{' '.join(m['pos']) if not npos else npos}{' ' + form if form else ''}]"
            out_m.append(f"{label} {('of ' + m['word'] + ', ') if w != m['word'] else ''}{m['path']}")
    for word, wpos, parts, old, m in closure:
        w = keep(word, [wpos])
        if w:
            out_c.append(f"{w} [{wpos}{' ' + form if form else ''}] " + (f"of {word} = " if w != word else "= ") + parts
                         + (" (all senses obsolete/archaic/rare)" if old else ""))
    more = {k: n for k, n in (("members", len(out_m) - cap), ("closure", len(out_c) - cap)) if n > 0}
    out_m, out_c = out_m[:cap], out_c[:cap]
    res = _result("ok" if (out_m or out_c) else "empty", bridge="found",
                  pie=f"*{row['pie'][0]['root']} '{fam['sense']}'", lemmas=fam.get("lemmas"),
                  members=out_m, closure=out_c, more=more or None,
                  form_not_attested=sorted(set(no_form)) or None,
                  note=" ".join(dict.fromkeys(notes)) or None, **base)
    if res["status"] == "empty":
        res["note"] = (res.get("note", "") + " No curated member in the requested POS/form.").strip()
    return res


# ------------------------------------------------------------------------------------------- formation
@functools.lru_cache(maxsize=256)
def _affix_count(affix, category):
    """Attested English words formed with `affix` whose base is in `category` (a POS, or a participle form):
    (count, five examples by Zipf). Attestation, not productivity."""
    db = _db(str(INDEX_DB))
    words = set()
    for word, parts, base in db.execute(
            "select word, parts, base from aff where lang='en' and base is not null and parts like ?",
            (f'%"{affix}"%',)):
        if not re.fullmatch(r"[a-z]+", word or "") or not _attested_pos(word):
            continue
        if _base_category(base) == category:
            words.add(word)
    ex = sorted(words, key=lambda w: (-(_zipf(w) or 0), w))[:5]
    return len(words), ex


@functools.lru_cache(maxsize=8192)
def _base_category(base):
    for lemma, pos, tags in _inflection_of(base):
        name = _form_name(tags)
        if name in ("past_participle", "present_participle"):
            return name
    ps = _attested_pos(base)
    for p in ("verb", "adj", "noun", "adv"):
        if p in ps:
            return p
    return ps[0] if ps else None


def formation_record(form, parts):
    """A formed English word: attested or not, its parts, and the attested words with the same affix and base
    category (POS, or past/present participle).

    form   the whole formation ('unyoked'); parts its parts in order (['un-', 'yoked']); an affix has its hyphen.
    Returns {status, form, attested: bool, as?: [entry ids], inflection_of?, parts: [{part, kind, attested,
             category?}], same_affix?: [{affix, base_category, attested_count, examples_by_zipf}], stress?, zipf?}.
    status ok whenever the inputs are valid: an unattested formation is reported (attested false), not judged."""
    gone = _check_sources(ENGLISH_DB, INDEX_DB)
    if gone:
        return gone
    if isinstance(parts, str):
        parts = parts.split()
    parts = [unicodedata.normalize("NFC", p.strip()) for p in parts or [] if p.strip()]
    form = unicodedata.normalize("NFC", (form or "").strip())
    if not form or len(parts) < 2:
        return _result("unsupported", form=form, reason="need the form and at least two parts")
    if _fold(form.replace("-", "").replace(" ", "")) != _fold("".join(p.strip("-") for p in parts)).replace(" ", "") \
            and not any(p.endswith("e") for p in parts):
        note = "the parts do not spell the form exactly (a spelling change at the join?)"
    else:
        note = None
    hw = form.lower()
    as_entries = [eid for s in SOURCES for eid, *_ in _entries(hw, s)]
    infl = _inflection_of(hw)
    out_parts, lexical = [], []
    for p in parts:
        is_affix = p.startswith("-") or p.endswith("-")
        if is_affix:
            att = bool(_db(str(ENGLISH_DB)).execute(
                "select 1 from defs where hw=? and source='wiktionary' limit 1", (p.lower(),)).fetchone())
            out_parts.append({"part": p, "kind": "affix", "attested": att})
        else:
            cat = _base_category(p.lower())
            hw_p = bool(_attested_pos(p.lower())) or bool(_inflection_of(p.lower()))
            out_parts.append({"part": p, "kind": "base", "attested": hw_p, "category": cat})
            lexical.append((p.lower(), cat))
    same = []
    if len(lexical) == 1 and lexical[0][1]:
        for p in parts:
            if p.startswith("-") or p.endswith("-"):
                n, ex = _affix_count(p, lexical[0][1])
                same.append({"affix": p, "base_category": lexical[0][1], "attested_count": n,
                             "examples_by_zipf": ex, "label": "attestation, not productivity"})
    elif len(lexical) > 1:
        same.append({"note": "compound of two lexical parts: no affix count"})
    attested = bool(as_entries or infl)
    rec = _result("ok", form=form, attested=attested, **({"as": as_entries[:4]} if as_entries else {}),
                  inflection_of=[f"{l} ({p}, {_form_name(t)})" for l, p, t in infl[:3]] or None,
                  parts=out_parts, same_affix=same or None, note=note)
    st = _stress(hw)
    if st:
        rec["stress"] = st
    else:
        ps = {p["part"]: _stress(p["part"].strip("-")) for p in out_parts if p["kind"] == "base"}
        ps = {k: v for k, v in ps.items() if v}
        if ps:
            rec["stress_of_parts"] = ps
    z = _zipf(form)
    if z is not None:
        rec["zipf"] = z
    if not attested:
        rec["unattested_note"] = "not attested in these dictionaries; unattested is not ungrammatical"
    return rec


# ------------------------------------------------------------------------------------------- phrase
def phrase_record(text):
    """Attestation of a phrase in english.db: its phrases table (Webster/GCIDE run-in phrases) and multiword
    headwords (Wiktionary, OEWN, Webster). Returns {status: ok, phrase, entries: [...]} or {status: empty,
    note} — empty means unknown to these dictionaries, not wrong."""
    gone = _check_sources(ENGLISH_DB)
    if gone:
        return gone
    t = re.sub(r"\s+", " ", unicodedata.normalize("NFC", (text or "").strip()))
    if not t:
        return _result("unsupported", reason="empty phrase")
    db = _db(str(ENGLISH_DB))
    entries = []
    for source in SOURCES:
        for eid, epos, headword, ss, _ in _entries(t.lower(), source):
            entries.append(f"{eid}: " + " | ".join(f"{n} {x[:120]}" for n, _, x in ss[:3]))
    seen = set()
    for ph, pos, source, definition in db.execute(
            "select phrase, pos, source, definition from phrases where phrase=? collate nocase order by id", (t,)):
        d = re.sub(r"\s*--\s*$", "", (definition or "").strip())
        key = re.sub(r"\W+", " ", d.lower()).strip()
        if not d or d.startswith("See ") or key in seen:  # cross-references; GCIDE repeating Webster
            continue
        seen.add(key)
        entries.append(f"{source} phrase '{ph}': {d[:160]}")
    if not entries:
        return _result("empty", phrase=t, note="not attested as a headword or phrase in these dictionaries "
                       "(unknown, not wrong)")
    return _result("ok", phrase=t, entries=entries[:6])


# ------------------------------------------------------------------------------------------- answer_lookups
def answer_lookups(requests, total_chars=24000, max_senses=4, max_chars=1200):
    """Answer a whole Turn-A payload in one compact block.

    requests  [{ref, root?, english_form?: {pos, form}, candidates: [word], formations: [{form, parts}],
                phrases: [text]}] — one per content word, as the writer declared it.
    Each distinct lookup is made once (dedup across words): records are keyed "word|pos|form", families
    "root|pos|form", formations by form, phrases by text; `by_ref` lists each word's keys. When the running
    size passes total_chars, later records are cut to 2 senses / 600 chars, and past the cap omitted; each
    affected ref gets a `truncated` note naming what was cut. Returns {status, records, families, formations,
    phrases, by_ref, truncated?, chars}."""
    if not isinstance(requests, list):
        return _result("unsupported", reason="requests must be a list")
    out = {"records": {}, "families": {}, "formations": {}, "phrases": {}, "by_ref": {}}
    truncated = {}
    used = 0

    def add(kind, key, fn, ref):
        nonlocal used
        store = out[kind]
        if key in store:
            return key
        full = used <= total_chars * 0.75
        res = fn(full=full)
        size = _size(res)
        if used + size > total_chars:
            truncated.setdefault(ref, []).append(f"{label[kind]} {key} omitted (budget {total_chars} chars)")
            return None
        if not full:
            truncated.setdefault(ref, []).append(f"{label[kind]} {key} cut to the reduced size (budget)")
        store[key] = res
        used += size
        return key

    label = {"records": "record", "families": "family", "formations": "formation", "phrases": "phrase"}
    for req in requests:
        ref = str(req.get("ref", len(out["by_ref"])))
        ef = req.get("english_form") or {}
        pos, form = ef.get("pos"), ef.get("form")
        entry = {}
        for w in req.get("candidates") or []:
            k = add("records", f"{w}|{pos or ''}|{form or ''}",
                    lambda full, w=w: dictionary_record(w, pos, form, max_senses if full else 2,
                                                        max_chars if full else 600), ref)
            if k:
                entry.setdefault("candidates", []).append(k)
        if req.get("root"):
            k = add("families", f"{req['root']}|{pos or ''}|{form or ''}",
                    lambda full: root_family(req["root"], pos, form, 25 if full else 12), ref)
            if k:
                entry["family"] = k
        for f in req.get("formations") or []:
            k = add("formations", f["form"], lambda full, f=f: formation_record(f["form"], f["parts"]), ref)
            if k:
                entry.setdefault("formations", []).append(k)
        for p in req.get("phrases") or []:
            k = add("phrases", p, lambda full, p=p: phrase_record(p), ref)
            if k:
                entry.setdefault("phrases", []).append(k)
        out["by_ref"][ref] = entry
    def assemble():
        r = {"status": "ok", **{k: v for k, v in out.items() if v}}
        if truncated:
            r["truncated"] = truncated
        return r

    res = assemble()
    # by_ref and the notes count too: until the whole block fits, drop phrases, then formations, families and
    # records, the latest-added of each kind first
    order = [(kind, key) for kind in ("phrases", "formations", "families", "records") for key in reversed(list(out[kind]))]
    while _size(res) > total_chars and order:
        kind, key = order.pop(0)
        out[kind].pop(key)
        for ref, entry in out["by_ref"].items():
            for field in list(entry):
                vals = entry[field] if isinstance(entry[field], list) else [entry[field]]
                if key in vals:
                    vals = [v for v in vals if v != key]
                    if vals and isinstance(entry[field], list):
                        entry[field] = vals
                    else:
                        entry.pop(field)
                    truncated.setdefault(ref, []).append(f"{label[kind]} {key} omitted (budget {total_chars} chars)")
        res = assemble()
    res["chars"] = _size(res)
    return res


# ------------------------------------------------------------------------------------------- bridge check
def bridge_check():
    """Defects of the bridge table: schema, statuses, evidence ids that do not resolve in etym.db, a member
    whose evidence entry is another word or whose etymology neither names its path lemma nor carries the PIE
    root, rows pointing to a missing family. [] when clean."""
    b = load_bridge()
    db = _db(str(ETYM_DB))
    errs = []
    for r in b["roots"]:
        for k in ("root", "dhatu", "dp", "artha", "status", "pie", "verified"):
            if k not in r:
                errs.append(f"{r.get('root')} {r.get('dp')}: missing {k}")
        if r.get("status") not in ("found", "no_secure_pie"):
            errs.append(f"{r['root']} {r['dp']}: bad status {r.get('status')}")
        if r.get("status") == "found" and not r.get("pie"):
            errs.append(f"{r['root']} {r['dp']}: found without pie")
        for p in r.get("pie", []):
            if p["id"] not in b["families"]:
                errs.append(f"{r['root']} {r['dp']}: no family {p['id']}")
            for e in p.get("evidence", []):
                eid = int(e["id"].rsplit("/", 1)[1])
                row = db.execute("select e.word, t.text from entry e left join etym t on t.id=e.etym_id where e.id=?",
                                 (eid,)).fetchone()
                if not row or row[0] != e["word"] or "Sanskrit" not in (row[1] or ""):
                    errs.append(f"{r['root']}: evidence {e['id']} does not resolve to {e['word']} naming Sanskrit")
            if r.get("verified") and not p.get("evidence"):
                errs.append(f"{r['root']} {r['dp']}: verified without evidence")
    for pid, f in b["families"].items():
        for m in f["members"]:
            if not m.get("evidence"):
                errs.append(f"{pid} {m['word']}: no evidence")
                continue
            eid = int(m["evidence"].rsplit("/", 1)[1])
            row = db.execute("select e.word, t.text from entry e left join etym t on t.id=e.etym_id where e.id=?",
                             (eid,)).fetchone()
            if not row or row[0] != m["word"]:
                errs.append(f"{pid} {m['word']}: evidence {m['evidence']} is another word")
                continue
            pies = {x for (x,) in db.execute("select root from pie where entry_id=?", (eid,))}
            text = _fold(row[1] or "")
            toks = [_fold(t) for t in re.split(r"[\s<>+()]+", m["path"]) if len(t.strip("-")) >= 2]
            if f["pie_root"] not in pies and not any(t and t != m["word"] and t in text for t in toks):
                errs.append(f"{pid} {m['word']}: etymology names neither {m['path']} nor *{f['pie_root']}")
    return errs


# ------------------------------------------------------------------------------------------- index build
_CHAIN_T = {"inh", "inh+", "der", "der+", "bor", "bor+", "lbor", "lbor+", "slbor", "learned borrowing", "uder", "ubor"}
_AFFIX_T = {"af": "affix", "affix": "affix", "prefix": "prefix", "pre": "prefix", "suffix": "suffix", "suf": "suffix",
            "confix": "confix", "con": "confix", "compound": "compound", "com": "compound", "blend": "blend"}
_YEAR = re.compile(r"\b(1[0-9]{3}|20[0-2][0-9])\b")
# "From know + -er." / "equivalent to un- + witting" in the etymology text (entries without affix templates)
_LEAD = r"(?:From|from|[Ee]quivalent to|By surface analysis,)\s+"
_TEXT_SUF = re.compile(_LEAD + r"([a-z]+) \+ (-[a-z]+)\b(?! \+)")
_TEXT_PRE = re.compile(_LEAD + r"([a-z]+-) \+ ([a-z]+)\b(?! \+)")


def _clean_part(p):
    p = re.sub(r"<[^>]*>", "", p or "").strip()
    if re.match(r"^[a-z-]{2,10}:", p):
        p = p.split(":", 1)[1]
    return p


def _parts_of(name, args):
    kind = _AFFIX_T[name]
    nums = sorted((int(k), v) for k, v in args.items() if k.isdigit() and int(k) >= 2)
    parts = [_clean_part(v) for _, v in nums if _clean_part(v)]
    if kind == "prefix" and len(parts) >= 2:
        parts = [p if p.endswith("-") else p + "-" for p in parts[:-1]] + [parts[-1]]
    elif kind == "suffix" and len(parts) >= 2:
        parts = [parts[0]] + [p if p.startswith("-") else "-" + p for p in parts[1:]]
    elif kind == "confix" and len(parts) >= 2:
        parts = [parts[0] if parts[0].endswith("-") else parts[0] + "-"] + parts[1:-1] + \
                [parts[-1] if parts[-1].startswith("-") else "-" + parts[-1]]
    return kind, parts


def build_index(raw=RAW_WIKT, out=INDEX_DB):
    """One pass over the raw kaikki English dump → INDEX: ent(line, word, pos, etym_no, form_of),
    ipa(line, ipa, tags) ≤3 per entry, quote(line, sense, year, ref, text) the first dated quotation of each of
    the first 16 senses, chain(line, ord, kind, lang, term, gloss) etymology chain templates, aff(line, word,
    pos, kind, lang, parts, base) affix templates (base = the single lexical part, NULL for compounds)."""
    t0 = time.time()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    if tmp.exists():
        tmp.unlink()
    db = sqlite3.connect(tmp)
    db.executescript("""
    create table meta(key text primary key, value text);
    create table ent(line integer primary key, word text, pos text, etym_no text, form_of integer);
    create table ipa(line integer, ipa text, tags text);
    create table quote(line integer, sense integer, year integer, ref text, text text);
    create table chain(line integer, ord integer, kind text, lang text, term text, gloss text);
    create table aff(line integer, word text, pos text, kind text, lang text, parts text, base text);""")
    st = os.stat(raw)
    n = 0
    with gzip.open(raw, "rt", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            d = json.loads(line)
            if d.get("lang_code") != "en":
                continue
            n += 1
            senses = d.get("senses") or []
            fo = int(bool(senses) and all(s.get("form_of") or s.get("alt_of") for s in senses))
            word, pos = d.get("word"), d.get("pos")
            db.execute("insert into ent values(?,?,?,?,?)", (line_no, word, pos, str(d.get("etymology_number") or ""), fo))
            seen = set()
            for s in d.get("sounds") or []:
                ipa = s.get("ipa")
                if ipa and ipa not in seen and len(seen) < 3:
                    seen.add(ipa)
                    db.execute("insert into ipa values(?,?,?)", (line_no, ipa, ",".join(s.get("tags") or [])))
            for si, s in enumerate(senses[:16]):
                for ex in s.get("examples") or []:
                    ref = ex.get("ref") or ""
                    m = _YEAR.search(ref[:40])
                    if ex.get("type") == "quotation" and m and ex.get("text"):
                        db.execute("insert into quote values(?,?,?,?,?)",
                                   (line_no, si, int(m.group(1)), ref[:90], ex["text"][:240]))
                        break
            for m in _TEXT_SUF.finditer(d.get("etymology_text") or ""):
                db.execute("insert into aff values(?,?,?,?,?,?,?)", (line_no, word, pos, "text", "en",
                           json.dumps([m.group(1), m.group(2)]), m.group(1)))
            for m in _TEXT_PRE.finditer(d.get("etymology_text") or ""):
                db.execute("insert into aff values(?,?,?,?,?,?,?)", (line_no, word, pos, "text", "en",
                           json.dumps([m.group(1), m.group(2)]), m.group(2)))
            o = 0
            for t in d.get("etymology_templates") or []:
                name, a = t.get("name"), t.get("args") or {}
                if name in _CHAIN_T and a.get("2") and a.get("3"):
                    o += 1
                    gl = a.get("t") or a.get("gloss") or a.get("5") or ""
                    db.execute("insert into chain values(?,?,?,?,?,?)",
                               (line_no, o, name.rstrip("+"), a["2"], _clean_part(a["3"]), gl[:160]))
                elif name in _AFFIX_T and a.get("1"):
                    kind, parts = _parts_of(name, a)
                    if len(parts) < 2:
                        continue
                    lex = [p for p in parts if not (p.startswith("-") or p.endswith("-"))]
                    base = lex[0] if (len(lex) == 1 and kind not in ("compound", "blend")) else None
                    db.execute("insert into aff values(?,?,?,?,?,?,?)",
                               (line_no, word, pos, kind, a["1"], json.dumps(parts, ensure_ascii=False), base))
    db.executescript("""
    create index ent_word on ent(word); create index ipa_line on ipa(line); create index quote_line on quote(line);
    create index chain_line on chain(line); create index chain_term on chain(term); create index aff_line on aff(line);
    create index aff_base on aff(base); create index aff_word on aff(word);""")
    meta = {"schema": "english-facts-wiktionary-extra/1", "dump": str(raw), "dump_bytes": st.st_size,
            "dump_mtime": int(st.st_mtime), "entries": n, "built": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "seconds": round(time.time() - t0, 1)}
    db.executemany("insert into meta values(?,?)", [(k, str(v)) for k, v in meta.items()])
    db.commit()
    db.close()
    tmp.replace(out)
    _db.cache_clear()
    return meta


# ------------------------------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record"); r.add_argument("word"); r.add_argument("--pos"); r.add_argument("--form")
    r.add_argument("--max-senses", type=int, default=4); r.add_argument("--max-chars", type=int, default=1200)
    f = sub.add_parser("family"); f.add_argument("root"); f.add_argument("--pos"); f.add_argument("--form")
    f.add_argument("--cap", type=int, default=25)
    fo = sub.add_parser("formation"); fo.add_argument("form"); fo.add_argument("parts", nargs="+")
    p = sub.add_parser("phrase"); p.add_argument("text")
    s = sub.add_parser("sense"); s.add_argument("id")
    lk = sub.add_parser("lookups"); lk.add_argument("file"); lk.add_argument("--total-chars", type=int, default=24000)
    sub.add_parser("build-index")
    sub.add_parser("bridge-check")
    a = ap.parse_args(argv)
    if a.cmd == "record":
        res = dictionary_record(a.word, a.pos, a.form, a.max_senses, a.max_chars)
    elif a.cmd == "family":
        res = root_family(a.root, a.pos, a.form, a.cap)
    elif a.cmd == "formation":
        res = formation_record(a.form, a.parts)
    elif a.cmd == "phrase":
        res = phrase_record(a.text)
    elif a.cmd == "sense":
        res = resolve_sense(a.id) or {"status": "empty", "id": a.id}
    elif a.cmd == "lookups":
        res = answer_lookups(json.loads(Path(a.file).read_text(encoding="utf-8")), a.total_chars)
    elif a.cmd == "build-index":
        res = build_index()
    else:
        errs = bridge_check()
        res = {"status": "ok" if not errs else "defects", "defects": errs}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
