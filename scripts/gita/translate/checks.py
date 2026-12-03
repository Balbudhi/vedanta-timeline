"""Code checks of the passage loop (DESIGN v2 §4 'Code: line checks', §5.2; CRITIQUE_1_engineering 5-6; CRITIQUE_2).

Specification
-------------
Inputs. A *prepared verse* (session.prepare): {"locus", "text", "words": [Word], "forks": [{fork_id, ref, options:
[{option_id, reading}], why_open}], "form_facts": {"emphatic": [{ref, position}], "echoes": [{id, root, refs}]}}
with Word = {ref, form, pada, stem, kind, root_id, lexeme_id, construction, closed, members: [{ref, stem,
lexeme_id, closed}]}. A *verse state*: {"primary", "second", "decisions"} (contracts.VERSE without locus).
A `Ctx` holds what code knows: prepared verses, M1's forks, M4's readings and their placements, owner rows,
row roots, precedents, Turn A's words, and the Lookups (english_facts records).

hard_errors(states, ctx) -> [Finding]; writer_facts(states, ctx) -> [Finding]. Finding = {id, kind, locus, ref,
msg}. Ids are 'E<n>' / 'F<n>' in a stable order (verse order, then check order).
Hard errors: slotted parsing on both lines; a second line only for a fork M1 resolved 'both' (CRITIQUE_2 N5);
reading ids resolve and every chosen fork option and required M4 reading is held; each decision's span is its
word's aligned text; owner rows on the aligned rendering of each governed word (the word, a compound member, or
a same-root lemma [forbidden words only]) on both lines; a translate decision cites a sense that exists in the
record of its English word; a form/keep decision (not under an owner row) carries candidates_checked, each
looked up, each cite an existing sense of that candidate, and at least one cite when the candidate was found.
Facts (not blocking): a cited sense not the first listed in its POS (with the first sense's text); two Sanskrit
lexemes given one English; a root echo not kept; an emphatic position not kept; a closed-class word without a
slot; a declared register that the cited sense's tags contradict; a departure from a fixed precedent (R4).

apply_edits(states, edits, ctx) -> (states', results): decisions the edit does not give follow their words' new
aligned slots (resync: span re-derived; english kept, cited by the writer, or replaced and marked needs_cite);
every edit is checked against the current state (locus,
base_sha256, `old` equal to the current bundle's keys, no two edits on one key of one verse, the reason names
every recorded item it removes: cited senses, readings, root images 'image:<ref>', root echoes 'echo:<id>');
the valid edits are applied to a copy and every hard check re-run; if any hard error results, no edit is
applied (atomic) and each is reported rejected with the errors. The input is never mutated.
"""
from __future__ import annotations

import copy
import re
import unicodedata

import contracts as K

STOP = frozenset("the a an of to in on at by for with from and or but that this these those which who whom what "
                 "is are was were be been being it its as so not no nor you your yours he him his she her they "
                 "them their we us our i me my mine o".split())
MARKED_TAGS = ("archaic", "obsolete", "dated", "dialect", "slang", "rare", "poetic", "literary", "colloquial")


# ------------------------------------------------------------------ dictionary records
SENSE_LINE = re.compile(r"^\s*(\d+)\s*(?:\[([^\]]*)\])?\s*(.*)$", re.S)


def sense_index(record) -> dict:
    """{sense_id: {pos, order, text, tags, source, head, entry}} of an english_facts record. Two shapes:
    english_facts' {"senses": {entry_id: ["n [tags] text", ...]}} (sense id = entry_id#n, entry_id =
    'source:headword/pos[.k]'), and a list of sense dicts with an 'id' containing '#' and a text field."""
    out = {}

    def add(sid, pos, order, text, tags):
        entry, _, _ = sid.rpartition("#")
        src, _, rest = entry.partition(":")
        head, _, p = rest.partition("/")
        out[sid] = {"pos": pos or (p.split(".")[0] if p else None), "order": order, "text": text,
                    "tags": [t.strip() for t in (tags.split(",") if isinstance(tags, str) else tags or []) if t.strip()],
                    "source": src, "head": head, "entry": entry}

    def walk(x, pos, k):
        if isinstance(x, dict):
            pos = x["pos"] if isinstance(x.get("pos"), str) else pos
            if isinstance(x.get("senses"), dict):
                for eid, lines in x["senses"].items():
                    for line in lines if isinstance(lines, list) else []:
                        m = SENSE_LINE.match(line) if isinstance(line, str) else None
                        if m:
                            add(f"{eid}#{m.group(1)}", None, int(m.group(1)), m.group(3), m.group(2))
            sid = x.get("sense_id") or x.get("id")
            text = next((x[t] for t in ("text", "gloss", "definition", "def") if isinstance(x.get(t), str)), None)
            if isinstance(sid, str) and "#" in sid and text is not None:
                order = next((x[o] for o in ("order", "n", "number") if isinstance(x.get(o), int)), k)
                add(sid, pos, order, text, x.get("tags"))
            for key, v in x.items():
                if key != "senses" or not isinstance(v, dict):
                    walk(v, pos, None)
        elif isinstance(x, list):
            for n, v in enumerate(x, 1):
                walk(v, pos, n)

    walk(record, None, None)
    return out


def family_words(record) -> set[str]:
    """The English words of a root_family record: english_facts' "members"/"closure" lines ("word [pos] ...")
    and any {"word": ...} inside a list."""
    out = set()

    def walk(x, in_list):
        if isinstance(x, dict):
            if in_list and isinstance(x.get("word"), str):
                out.add(x["word"].lower())
            for k, v in x.items():
                if k in ("members", "closure") and isinstance(v, list):
                    out.update(t.split()[0].lower() for t in v if isinstance(t, str) and t.split())
                walk(v, False)
        elif isinstance(x, list):
            for v in x:
                walk(v, True)

    walk(record, False)
    return out


class Lookups:
    """english_facts answers by key, as code retrieved them (forward lookup only; P4)."""

    def __init__(self, data: dict | None = None):
        d = data or {}
        self.dictionary = d.get("dictionary", {})      # word (lower) -> {"pos|form": record}
        self.family = d.get("family", {})              # ref_str -> record
        self.formation = d.get("formation", {})        # form -> record
        self.phrase = d.get("phrase", {})              # text -> record

    def to_json(self) -> dict:
        return {"dictionary": self.dictionary, "family": self.family, "formation": self.formation,
                "phrase": self.phrase}

    def has_word(self, w: str) -> bool:
        return (w or "").lower() in self.dictionary

    def records_of(self, w: str) -> list:
        return list(self.dictionary.get((w or "").lower(), {}).values())

    def found(self, w: str) -> bool:
        return any(r.get("status") == "ok" for r in self.records_of(w) if isinstance(r, dict))

    def heads_of(self, w: str) -> set:
        """The headwords a word's records speak for: the word and the lemma it inflects ('yoking' -> 'yoke')."""
        out = {(w or "").lower()}
        for r in self.records_of(w):
            if isinstance(r, dict) and isinstance(r.get("lemma"), str):
                out.add(r["lemma"].lower())
        return out

    def senses_of(self, w: str) -> dict:
        out = {}
        for r in self.records_of(w):
            out.update(sense_index(r))
        return out

    def all_senses(self) -> dict:
        out = {}
        for recs in self.dictionary.values():
            for r in recs.values():
                out.update(sense_index(r))
        return out


# ------------------------------------------------------------------ owner rows
def owner_rows(policy: dict) -> list[dict]:
    """Rows of data/glossary/term_policy.json: one per (term, sense)."""
    rows = []
    for key, r in (policy.get("terms") or {}).items():
        for sid, s in (r.get("senses") or {}).items():
            rows.append({"row_id": f"{key}.{sid}", "key": key, "sense_id": sid, "match": r.get("match"),
                         "policy": s.get("policy"),
                         "forms": s.get("iast_forms") or ([s["iast"]] if s.get("iast") else []),
                         "english": s.get("english") or [],
                         "forbidden": s.get("forbidden_english") or s.get("forbidden") or []})
    return rows


def _ascii(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()


def _row_hits(row: dict, texts) -> str | None:
    """'exact' when a text is the row's term (its key or one of its forms); 'pattern' when only the row's `match`
    pattern hits (siddh… also hits siddha, a different word); None otherwise."""
    hit = None
    for t in texts:
        if not t:
            continue
        if t in row["forms"] or t == row["key"] or _ascii(t) in {_ascii(row["key"])} | {_ascii(f) for f in row["forms"]}:
            return "exact"   # the policy file keys some terms in ASCII (jnana for jñāna)
        if row["match"] and re.search(row["match"], t):
            hit = "pattern"
    return hit


def governing(verse: dict, rows: list[dict], row_roots: dict | None = None) -> list[dict]:
    """[{row, word_i, via: word|member|same_root, ref}] for each word of the verse an owner row governs. Same
    root: a row's roots are those of row_roots[key] and of the words in this verse it governs directly."""
    out, roots = [], {k: set(v) for k, v in (row_roots or {}).items()}
    for w in verse["words"]:
        for r in rows:
            h = _row_hits(r, (w.get("stem"), w.get("pada"), w.get("form")))
            if h == "exact":
                out.append({"row": r, "word_i": w["ref"]["i"], "via": "word", "ref": w["ref"]})
                if w.get("root_id"):
                    roots.setdefault(r["key"], set()).add(w["root_id"])
                continue
            hm = [(m, _row_hits(r, (m.get("stem"),))) for m in w.get("members") or []]
            exact = [m for m, x in hm if x == "exact"]
            for m in exact:
                out.append({"row": r, "word_i": w["ref"]["i"], "via": "member", "ref": m["ref"]})
            if not exact and (h == "pattern" or any(x == "pattern" for _, x in hm)):
                # a word that only resembles the term: its forbidden English is still forbidden, nothing is required
                out.append({"row": r, "word_i": w["ref"]["i"], "via": "pattern", "ref": w["ref"]})
    direct = {(g["row"]["row_id"], g["word_i"]) for g in out}
    for w in verse["words"]:
        for r in rows:
            if w.get("root_id") and w["root_id"] in roots.get(r["key"], ()) and (r["row_id"], w["ref"]["i"]) not in direct:
                out.append({"row": r, "word_i": w["ref"]["i"], "via": "same_root", "ref": w["ref"]})
    return out


# ------------------------------------------------------------------ text helpers
def _fold(s: str) -> str:
    return unicodedata.normalize("NFC", s or "").lower()


def _tokens(s: str) -> list[str]:
    return re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", _fold(s))


def stem(tok: str) -> str:
    t = tok.lower()
    for suf in ("ings", "ing", "edly", "ed", "ers", "er", "ness", "es", "s", "e"):
        if len(t) - len(suf) >= 3 and t.endswith(suf):
            return t[: -len(suf)]
    return t


def contains_word(text: str, word: str) -> bool:
    return re.search(rf"(?<![^\W_]){re.escape(_fold(word))}(?![^\W_])", _fold(text)) is not None


def has_rendering(text: str, english: str) -> bool:
    """The rendering, or the same English in another grammatical form (R4): every content token's stem."""
    want = [stem(t) for t in _tokens(english) if t not in STOP] or [stem(t) for t in _tokens(english)]
    have = {stem(t) for t in _tokens(text)}
    return bool(want) and all(w in have for w in want)


def shares_stem(texts: list[str]) -> bool:
    """Two of the texts share a word of four letters or more by a common prefix of four or more (a root echo
    heard in English: remainder / remains, know / knowledge)."""
    toks = [{t for t in _tokens(x) if len(t) >= 4 and t not in STOP} for x in texts]
    for a in range(len(toks)):
        for b in range(a + 1, len(toks)):
            for x in toks[a]:
                for y in toks[b]:
                    n = 0
                    while n < min(len(x), len(y)) and x[n] == y[n]:
                        n += 1
                    if n >= 4:
                        return True
    return False


# ------------------------------------------------------------------ the context
class Ctx:
    def __init__(self, prepared: dict, *, m1: dict | None = None, owner: list | None = None, row_roots=None,
                 lookups: Lookups | None = None, precedents: dict | None = None, writer_words: dict | None = None,
                 readings: list | None = None, required_readings: dict | None = None, resolve=None):
        self.prepared = prepared
        self.resolve = resolve                     # english_facts.resolve_sense: a sense beyond a capped record
        self.verses = {v["locus"]: v for v in prepared["verses"]}
        self.m1 = m1 or {"forks": [], "words": []}
        self.owner = owner or []
        self.row_roots = row_roots or {}
        self.lookups = lookups or Lookups()
        self.precedents = precedents or {}         # ref_str -> fixed precedent {english, how, sense_cited}
        self.writer_words = writer_words or {}     # ref_str -> Turn A word
        self.readings = readings or []             # M4 readings
        self.required_readings = required_readings or {}   # reading id -> "primary" | "any"
        self.governed = {loc: governing(v, self.owner, self.row_roots) for loc, v in self.verses.items()}

    def words(self, loc):
        return self.verses[loc]["words"]

    def sense_info(self, sid: str) -> dict | None:
        info = self.lookups.all_senses().get(sid)
        if info is None and self.resolve is not None:
            r = self.resolve(sid)
            if r:
                tags = r.get("tags") or []
                info = {"pos": r.get("pos"), "order": int(sid.rpartition("#")[2]) if sid.rpartition("#")[2].isdigit()
                        else None, "text": r.get("text"), "tags": tags.split(",") if isinstance(tags, str) else list(tags),
                        "head": r.get("headword"), "entry": sid.rpartition("#")[0]}
        return info

    def sense_of_word(self, sid: str, word: str) -> dict | None:
        """The cited sense, if it exists and belongs to the word (or the lemma it inflects)."""
        if sid in self.lookups.senses_of(word):
            return self.lookups.senses_of(word)[sid]
        info = self.sense_info(sid)
        if info and (info.get("head") or "").lower() in self.lookups.heads_of(word):
            return info
        return None

    def needs_citation(self, rs: str) -> bool:
        rich = {K.ref_str(K.ref_key(w["ref"])) for w in self.m1.get("words", []) if w.get("rich")}
        return rs in rich or bool((self.writer_words.get(rs) or {}).get("candidates"))

    def fork_options(self) -> dict:
        return {f["fork_id"]: {o["option_id"] for o in f["options"]} for v in self.verses.values() for f in v["forks"]}

    def fork_locus(self) -> dict:
        return {f["fork_id"]: v["locus"] for v in self.verses.values() for f in v["forks"]}

    def both_forks(self) -> set:
        return {f["fork_id"] for f in self.m1.get("forks", []) if len(f["chosen_option_ids"]) >= 2}

    def chosen(self) -> dict:
        return {f["fork_id"]: list(f["chosen_option_ids"]) for f in self.m1.get("forks", [])}

    def reading_ids(self) -> set:
        return {o for opts in self.fork_options().values() for o in opts} | {r["id"] for r in self.readings}

    def word_of(self, ref: dict) -> dict | None:
        for w in self.words(ref["locus"]):
            if w["ref"]["i"] == ref["i"]:
                if not ref.get("member_path"):
                    return w
                for m in w.get("members") or []:
                    if m["ref"]["member_path"] == ref["member_path"]:
                        return m
        return None


def _slots(loc: str, rend: dict | None, ctx: Ctx) -> tuple[dict, list[str]]:
    if rend is None:
        return {}, []
    ws = ctx.words(loc)
    content = {w["ref"]["i"] for w in ws if not w.get("closed")}
    closed = {w["ref"]["i"] for w in ws if w.get("closed")}
    return K.parse_slotted(rend.get("slotted"), rend.get("line"), content, closed)


def aligned(loc: str, st: dict, ctx: Ctx) -> dict:
    """{"primary": {i: text}, "second": {i: text}} — the English aligned to each word."""
    return {"primary": _slots(loc, st["primary"], ctx)[0], "second": _slots(loc, st.get("second"), ctx)[0]}


def _f(kind, loc, ref, msg):
    return {"id": "", "kind": kind, "locus": loc, "ref": K.ref_str(K.ref_key(ref)) if ref else None, "msg": msg}


def _number(items, prefix):
    for n, x in enumerate(items, 1):
        x["id"] = f"{prefix}{n}"
    return items


# ------------------------------------------------------------------ hard checks
def verse_errors(loc: str, st: dict, ctx: Ctx) -> list[dict]:
    errs = []
    al = {}
    for which in ("primary", "second"):
        rend = st.get(which)
        slots, es = _slots(loc, rend, ctx)
        al[which] = slots
        errs += [_f("slots", loc, None, f"{which} line: {e}") for e in es]
    sec = st.get("second")
    both, flocus = ctx.both_forks(), ctx.fork_locus()
    if sec is not None:
        if not sec["fork_ids"]:
            errs.append(_f("second_line", loc, None, "a second line without a fork id (only a grammatical fork M1 "
                                                     "resolved as both may have one)"))
        for f in sec["fork_ids"]:
            if f not in both or flocus.get(f) != loc:
                errs.append(_f("second_line", loc, None, f"second line names {f!r}, which is not a fork of this "
                                                         f"verse that M1 resolved as both"))
    known = ctx.reading_ids()
    held = set(st["primary"]["reading_ids"]) | set((sec or {}).get("reading_ids") or [])
    for r in sorted(held - known):
        errs.append(_f("reading", loc, None, f"reading id {r!r} does not resolve"))
    for fid, opts in ctx.chosen().items():
        if flocus.get(fid) == loc:
            for o in opts:
                if o not in held:
                    errs.append(_f("reading", loc, None, f"fork {fid}: chosen option {o!r} is held by neither line"))
    for rid, where in ctx.required_readings.items():
        r = next((x for x in ctx.readings if x["id"] == rid), None)
        if r is None or r["ref"]["locus"] != loc:
            continue
        if where == "primary" and rid not in st["primary"]["reading_ids"]:
            errs.append(_f("reading", loc, r["ref"], f"reading {rid} (no grammatical fork) is not held by the primary line"))
        elif rid not in held:
            errs.append(_f("reading", loc, r["ref"], f"reading {rid} is held by neither line"))
    # owner rows on the aligned rendering of each governed word, both lines
    for g in ctx.governed.get(loc, []):
        row, i = g["row"], g["word_i"]
        for which in ("primary", "second"):
            if st.get(which) is None or i not in al[which]:
                continue
            text = al[which][i]
            for bad in row["forbidden"]:
                if contains_word(text, bad):
                    errs.append(_f("owner_row", loc, g["ref"], f"{which} line: '{bad}' in the rendering {text!r} of "
                                   f"word {i} breaks owner row {row['row_id']} ({row['policy']}, via {g['via']})"))
            if g["via"] in ("same_root", "pattern"):
                continue
            if row["policy"] == "preserve" and row["forms"] and not any(contains_word(text, f) for f in row["forms"]):
                errs.append(_f("owner_row", loc, g["ref"], f"{which} line: owner row {row['row_id']} keeps "
                               f"{row['forms'][0]!r}, absent from the rendering {text!r} of word {i}"))
            if row["policy"] == "translate" and row["english"] and not any(has_rendering(text, e) for e in row["english"]):
                errs.append(_f("owner_row", loc, g["ref"], f"{which} line: owner row {row['row_id']} renders "
                               f"{row['english']}, absent from the rendering {text!r} of word {i}"))
    # decisions
    owner_by_ref = {}
    for g in ctx.governed.get(loc, []):
        if g["via"] not in ("same_root", "pattern"):
            owner_by_ref.setdefault(K.ref_str(K.ref_key(g["ref"])), []).append(g["row"])
    for d in st["decisions"]:
        rs = K.ref_str(K.ref_key(d["ref"]))
        ref = d["ref"]
        slot = al["primary"].get(ref["i"])
        if not ref["member_path"]:
            if slot is not None and K.norm_ws(d["span"]) != K.norm_ws(slot):
                errs.append(_f("span", loc, ref, f"decision span {d['span']!r} is not the aligned text {slot!r}"))
        elif slot is not None and _fold(K.norm_ws(d["span"])) not in _fold(K.norm_ws(slot)):
            errs.append(_f("span", loc, ref, f"member decision span {d['span']!r} is not inside its word's text {slot!r}"))
        rows = owner_by_ref.get(rs, [])
        prec = ctx.precedents.get(rs)
        follows = prec is not None and _fold(prec.get("english")) == _fold(d["english"]) and prec.get("how") == d["how"]
        if d["how"] == "translate":
            if any(r["policy"] == "translate" and any(_fold(e) == _fold(d["english"]) for e in r["english"]) for r in rows):
                continue
            if follows and d["sense_cited"] == prec.get("sense_cited"):
                continue
            if not d["sense_cited"]:
                # a citation is required where the dictionary was in the choosing: a word M1 found rich, or one the
                # writer named candidates for in Turn A. A plain word ('thousand') needs none.
                if ctx.needs_citation(rs):
                    errs.append(_f("sense", loc, ref, f"translate decision {d['english']!r} cites no dictionary sense"))
            elif ctx.sense_of_word(d["sense_cited"], d["english"]) is None:
                errs.append(_f("sense", loc, ref, f"cited sense {d['sense_cited']!r} is not a sense of "
                               f"{d['english']!r} in the dictionary records code retrieved"))
        else:
            if d["how"] == "keep" and any(r["policy"] == "preserve" for r in rows):
                continue
            if follows:
                continue
            if not d["candidates_checked"]:
                errs.append(_f("candidates", loc, ref, f"a {d['how']} decision with no English candidates checked "
                               f"(P5: show the candidates and the sense each lacks)"))
            for c in d["candidates_checked"]:
                if not ctx.lookups.has_word(c["word"]):
                    errs.append(_f("candidates", loc, ref, f"candidate {c['word']!r} was not looked up"))
                    continue
                errs += [_f("candidates", loc, ref, f"candidate {c['word']!r}: cited sense {s!r} does not exist")
                         for s in c["cites"] if ctx.sense_of_word(s, c["word"]) is None]
                if ctx.lookups.found(c["word"]) and not c["cites"]:
                    errs.append(_f("candidates", loc, ref, f"candidate {c['word']!r} is in the dictionary: cite the "
                                   f"senses that show what it lacks"))
                if not (c["sense_lacking"] or c["wrong_sense_brought"]):
                    errs.append(_f("candidates", loc, ref, f"candidate {c['word']!r}: neither the sense it lacks nor "
                                   f"the wrong sense it brings is stated"))
    return errs


def hard_errors(states: dict, ctx: Ctx) -> list[dict]:
    out = []
    for loc in ctx.verses:
        if loc not in states:
            out.append(_f("coverage", loc, None, "verse has no rendering"))
            continue
        out += verse_errors(loc, states[loc], ctx)
    return _number(out, "E")


# ------------------------------------------------------------------ facts for the writer / reviewer
def writer_facts(states: dict, ctx: Ctx) -> list[dict]:
    out = []
    by_english = {}
    for loc, v in ctx.verses.items():
        st = states.get(loc)
        if st is None:
            continue
        al = aligned(loc, st, ctx)["primary"]
        for d in st["decisions"]:
            ref = d["ref"]
            if d["how"] == "translate" and d["sense_cited"]:
                s = ctx.sense_of_word(d["sense_cited"], d["english"])
                if s and isinstance(s.get("order"), int) and s["order"] > 1:
                    first = ctx.sense_info(f"{s['entry']}#1") or {}
                    out.append(_f("sense_order", loc, ref, f"{d['english']!r}: the cited sense {d['sense_cited']} is "
                                  f"number {s['order']} in its entry; the first listed is {first.get('text')!r} "
                                  f"(R6: what a reader hears)"))
                if s:
                    tags = {t.lower() for t in s.get("tags") or []}
                    reg = _fold((ctx.writer_words.get(K.ref_str(K.ref_key(ref))) or {}).get("register", ""))
                    for t in MARKED_TAGS:
                        if t in tags and t not in reg:
                            out.append(_f("register", loc, ref, f"{d['english']!r}: the cited sense is tagged {t!r}; "
                                          f"the declared register is {reg!r}"))
            prec = ctx.precedents.get(K.ref_str(K.ref_key(ref)))
            if prec and (_fold(prec.get("english")) != _fold(d["english"]) or prec.get("how") != d["how"]):
                out.append(_f("precedent", loc, ref, f"{d['english']!r} ({d['how']}) departs from the library's "
                              f"{prec.get('english')!r} ({prec.get('how')}) for the same lexeme, sense and construction "
                              f"(R4: only for a different sense, recorded)"))
            if d["how"] == "translate":
                w = ctx.word_of(ref) or {}
                ident = w.get("root_id") or w.get("lexeme_id")
                if ident:
                    by_english.setdefault(_fold(d["english"]), []).append((ident, loc, ref))
        for e in v["form_facts"].get("echoes") or []:
            texts = [al.get(r["i"], "") for r in e["refs"]]
            if not shares_stem(texts):
                out.append(_f("echo", loc, None, f"root echo {e['id']} (√{e['root']}, words "
                              f"{[r['i'] for r in e['refs']]}) is not heard in the English {texts}"))
        order = [int(m.group(1)) for m in K.SLOT.finditer(st["primary"]["slotted"] or "")]
        for x in v["form_facts"].get("emphatic") or []:
            i = x["ref"]["i"]
            if x["position"] == "verse_initial" and order and order[0] != i:
                out.append(_f("emphatic", loc, x["ref"], f"word {i} is verse-initial in the Sanskrit, not first in the line"))
            if x["position"] == "verse_final" and order and order[-1] != i:
                out.append(_f("emphatic", loc, x["ref"], f"word {i} is verse-final in the Sanskrit, not last in the line"))
        for w in v["words"]:
            if w.get("closed") and w["ref"]["i"] not in al:
                out.append(_f("closed_unslotted", loc, w["ref"], f"word {w['ref']['i']} ({w.get('pada')}) has no slot "
                              f"(R10: every particle carried)"))
    for eng, xs in by_english.items():
        if len({x[0] for x in xs}) >= 2:
            out.append(_f("one_english", xs[0][1], None, f"{eng!r} renders different Sanskrit roots/lexemes "
                          f"{sorted({x[0] for x in xs})} at {[K.ref_str(K.ref_key(x[2])) for x in xs]} (R3)"))
    return _number(out, "F")


# ------------------------------------------------------------------ edits
def protected(loc: str, st: dict, ctx: Ctx) -> set[str]:
    """Items recorded on purpose in a verse state: cited senses, readings, root images, root echoes kept."""
    out = {d["sense_cited"] for d in st["decisions"] if d.get("sense_cited")}
    out |= set(st["primary"]["reading_ids"]) | set((st.get("second") or {}).get("reading_ids") or [])
    for d in st["decisions"]:
        rs = K.ref_str(K.ref_key(d["ref"]))
        fam = family_words(ctx.lookups.family.get(rs) or {})
        if fam and any(stem(t) in {stem(f) for f in fam} for t in _tokens(d["english"])):
            out.add(f"image:{rs}")
    al = aligned(loc, st, ctx)["primary"]
    for e in ctx.verses[loc]["form_facts"].get("echoes") or []:
        if shares_stem([al.get(r["i"], "") for r in e["refs"]]):
            out.add(f"echo:{e['id']}")
    return out


def _apply_one(st: dict, new: dict, loc: str | None = None, ctx: Ctx | None = None, cites: dict | None = None,
               notes: list | None = None) -> dict:
    """The edit's new keys replace the current ones; then (with ctx) every decision the edit did not itself give
    follows its word's new aligned slot (resync)."""
    out = copy.deepcopy(st)
    if "primary" in new:
        out["primary"] = copy.deepcopy(new["primary"])
    if "second" in new:
        out["second"] = copy.deepcopy(new["second"])
    given = set()
    if "decisions" in new:
        repl = {K.ref_str(K.ref_key(d["ref"])): d for d in new["decisions"]}
        given = set(repl)
        out["decisions"] = [copy.deepcopy(repl.get(K.ref_str(K.ref_key(d["ref"])), d)) for d in out["decisions"]]
    if ctx is not None and loc is not None and "primary" in new:
        resync(st, out, loc, ctx, given, cites or {}, notes if notes is not None else [])
    return out


def resync(old: dict, new: dict, loc: str, ctx: Ctx, given: set, cites: dict, notes: list) -> None:
    """After an edit of the line, each decision's span is re-derived from its word's new aligned slot (a member's
    span stays if it is still inside the slot). Where the slot's English changed: the writer's cite for that ref
    (M5V `cites`) sets english and sense_cited; else, if the old headword is still heard in the new slot (R4: the
    same English in another form), english and the cited sense stay; else english becomes the first content word
    the edit added, sense_cited is cleared and the decision is noted needs_cite. Mutates `new`; appends notes."""
    a_old = _slots(loc, old["primary"], ctx)[0]
    a_new = _slots(loc, new["primary"], ctx)[0]
    for d in new["decisions"]:
        rs = K.ref_str(K.ref_key(d["ref"]))
        i = d["ref"]["i"]
        if rs in given or i not in a_new:
            continue
        slot, before = a_new[i], a_old.get(i)
        if d["ref"]["member_path"]:
            if _fold(K.norm_ws(d["span"])) in _fold(K.norm_ws(slot)):
                continue
        elif K.norm_ws(d["span"]) == K.norm_ws(slot):
            continue
        note = {"ref": rs, "span_from": d["span"], "span_to": K.norm_ws(slot)}
        d["span"] = K.norm_ws(slot)
        if rs in cites:
            d["english"], d["sense_cited"] = cites[rs]["english"], cites[rs]["sense_cited"]
            note["english"] = "cited by the writer"
        elif d["how"] != "translate" or has_rendering(slot, d["english"]):
            note["english"] = "kept"
        else:
            old_toks = set(_tokens(before or ""))
            added = [t for t in _tokens(slot) if t not in old_toks and t not in STOP]
            note["english"] = f"{d['english']!r} -> {(added[0] if added else d['span'])!r}"
            d["english"] = added[0] if added else d["span"]
            d["sense_cited"] = None
            note["needs_cite"] = True
        notes.append(note)


def edit_errors(e: dict, st: dict | None, ctx: Ctx, cites: dict | None = None) -> list[str]:
    if st is None:
        return [f"edit {e['id']}: unknown verse {e['locus']!r}"]
    errs = []
    if e["base_sha256"] != K.bundle_sha(st):
        errs.append(f"edit {e['id']}: base_sha256 is not the current state of {e['locus']}")
    if not e["new"]:
        errs.append(f"edit {e['id']}: changes nothing")
    for k in e["new"]:
        if k not in e["old"]:
            errs.append(f"edit {e['id']}: new.{k} without old.{k}")
    for k in ("primary", "second"):
        if k in e["old"] and e["old"][k] != st[k]:
            errs.append(f"edit {e['id']}: old.{k} is not the current {k}")
    if "decisions" in e["old"]:
        cur = {K.ref_str(K.ref_key(d["ref"])): d for d in st["decisions"]}
        old = {K.ref_str(K.ref_key(d["ref"])): d for d in e["old"]["decisions"]}
        for r, d in old.items():
            if cur.get(r) != d:
                errs.append(f"edit {e['id']}: old decision {r} is not the current one")
        if "decisions" in e["new"] and {K.ref_str(K.ref_key(d["ref"])) for d in e["new"]["decisions"]} != set(old):
            errs.append(f"edit {e['id']}: new decisions must replace exactly the old ones")
    if not errs:
        removed = protected(e["locus"], st, ctx) - protected(e["locus"], _apply_one(st, e["new"], e["locus"], ctx, cites), ctx)
        for item in sorted(removed):
            if item not in e["reason_ids"]:
                errs.append(f"edit {e['id']}: removes {item!r}, recorded on purpose, without naming it in reason_ids")
    return errs


def apply_edits(states: dict, edits: list[dict], ctx: Ctx) -> tuple[dict, list[dict]]:
    """Atomic application (see the module docstring). edits: [{"edit": EDIT, "finding_id": str | None,
    "cites": {ref_str: {english, sense_cited}} (optional, the writer's M5V cites)}]. Each result carries the
    decisions code re-synced to the new slots (`resynced`, with needs_cite where no sense is cited yet)."""
    results, touched, valid = [], {}, []
    cites_of = {}
    for x in edits:
        e = x["edit"]
        cites_of[e["id"]] = x.get("cites") or {}
        errs = edit_errors(e, states.get(e["locus"]), ctx, cites_of[e["id"]])
        for k in e["new"]:
            if (e["locus"], k) in touched:
                errs.append(f"edit {e['id']}: conflicts with edit {touched[(e['locus'], k)]} on {e['locus']}.{k}")
        for k in e["new"]:
            touched.setdefault((e["locus"], k), e["id"])
        results.append({"edit_id": e["id"], "finding_id": x.get("finding_id"), "applied": False, "errors": errs,
                        "resynced": []})
        if not errs:
            valid.append(e)
    # a conflict found later invalidates the earlier edit of the pair too
    conflicted = {r["edit_id"] for r in results for m in r["errors"] if "conflicts with edit" in m}
    conflicted |= {m.split("conflicts with edit ")[1].split(" ")[0] for r in results for m in r["errors"]
                   if "conflicts with edit" in m}
    for r in results:
        if r["edit_id"] in conflicted and not any("conflicts" in m for m in r["errors"]):
            r["errors"].append(f"edit {r['edit_id']}: conflicts with another edit on the same key")
    valid = [e for e in valid if e["id"] not in conflicted]
    new = copy.deepcopy(states)
    res_of = {r["edit_id"]: r for r in results}
    for e in valid:
        new[e["locus"]] = _apply_one(new[e["locus"]], e["new"], e["locus"], ctx, cites_of[e["id"]],
                                     res_of[e["id"]]["resynced"])
    if valid:
        after = hard_errors(new, ctx)
        before = {(x["locus"], x["msg"]) for x in hard_errors(states, ctx)}
        introduced = [x for x in after if (x["locus"], x["msg"]) not in before]
        if introduced:
            msg = [f"the edits together leave hard errors: {x['locus']}: {x['msg']}" for x in introduced]
            for r in results:
                if not r["errors"]:
                    r["errors"] = msg
            return copy.deepcopy(states), results
    for r in results:
        if not r["errors"]:
            r["applied"] = True
    return new, results
