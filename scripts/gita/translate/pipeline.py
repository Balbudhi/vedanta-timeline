#!/usr/bin/env python3
"""The owner's translation pipeline (scripts/gita/translate/README.md; design: docs/GITA_FULL_TRANSLATION_PLAN.md §3): the parse is given; one model call per
sentence decides the words in context and writes the line; code checks every mechanical rule; one
review; a chapter consistency pass.

    python3 scripts/gita/translate/pipeline.py translate   --run ch12-qual [--only 12.13] [--jobs 24]
    python3 scripts/gita/translate/pipeline.py consistency --run ch12-qual [ch15-heldout …]   (several runs: the book)
    python3 scripts/gita/translate/pipeline.py sheet       --run ch12-qual
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check  # noqa: E402
import compile as C  # noqa: E402

sys.path.insert(0, str(Path.home() / "Dev/prakriya/scripts/lookup"))

ROOT = HERE.parents[2]
PROMPTS = HERE / "prompts3"
RUNS = ROOT / "internal/gita_pipeline/run"
MAX_REVISIONS = 2
_LOOKUP = threading.Lock()  # the prakriya lookup layer (sqlite) is not thread-safe
_CALLS = threading.BoundedSemaphore(int(os.environ.get("GITA_MAX_CALLS", "32")))
TERM_POLICY = json.loads((ROOT / "data/glossary/term_policy.json").read_text(encoding="utf-8"))["terms"]
SEED_TERMS = json.loads((HERE / "seed_terms.json").read_text(encoding="utf-8"))["terms"]  # plan §6.1 seed defaults


# ---------------------------------------------------------------- prompts
CRAFT = ROOT / "docs/gita_briefs/ENGLISH_CRAFT.md"
STANDARD = ROOT / "docs/SANSKRIT_TRANSLATION_STANDARD.md"


def _between(text: str, start: str, end: str) -> str:
    a = text.index(start)
    return text[a:text.index(end, a)].strip()


def prompt(task: str) -> str:
    """A prompt file with the owner's documents inserted verbatim (never paraphrased)."""
    t = (PROMPTS / f"{task}.md").read_text(encoding="utf-8")
    if "{{" in t:
        craft, std = CRAFT.read_text(encoding="utf-8"), STANDARD.read_text(encoding="utf-8")
        t = (t.replace("{{CRAFT_PRINCIPLES}}", _between(craft, "**The five principles that matter most:**", "**The ten revised lines**"))
              .replace("{{CRAFT_STEPS}}", _between(craft, "### Step 3. Choose the kind of expression", "## 3. Calibration").rstrip("-").strip())
              .replace("{{STANDARD_7}}", _between(std, "### 7.1 Do not collapse meaning", "## 8. Preserve or translate"))
              .replace("{{STANDARD_8}}", _between(std, "### 8.1 The rule: three tests", "### 8.2 Disputed referents")
                       + "\n\n" + _between(std, "### 8.5 The decision procedure", "## 9. Other translations")))
    return t


SLOT = re.compile(r"\{[\d,\s]+:([^{}]*)\}")


def strip_slots(d):
    """The craft brief writes slots as {i:text}; lines are plain English (the slot map is `words`)."""
    if isinstance(d, dict):
        return {k: (v if k == "slotted" else strip_slots(v)) for k, v in d.items()}
    if isinstance(d, list):
        return [strip_slots(x) for x in d]
    if isinstance(d, str):
        return SLOT.sub(r"\1", d)
    return d


# ---------------------------------------------------------------- model call
def call(task: str, card: dict, extra: str = "") -> tuple[dict | None, dict]:
    """One tool-free model call through runner.py (Codex or Claude): prompt + card inline -> (parsed JSON
    or None, stats). One retry when the answer is not JSON."""
    import runner
    text = prompt(task) + extra + "\n\nCARD:\n" + json.dumps(card, ensure_ascii=False, indent=1)
    for attempt in (1, 2):
        with _CALLS:
            r = runner.run(text, RUNS, sandbox="read-only")
        stats = {"task": task, "s": r.seconds, "attempt": attempt, "runner": runner.RUNNER, "model": runner.model_name(),
                 "effort": runner.EFFORT, "card_bytes": len(json.dumps(card, ensure_ascii=False).encode()),
                 "commands": r.commands, "output_tokens": r.usage.get("output_tokens", 0),
                 "input_tokens": r.usage.get("input_tokens", 0)}
        if r.usage.get("error"):
            stats["error"] = r.usage["error"]
        m = re.search(r"\{.*\}", r.raw, re.S)
        try:
            if m:
                return strip_slots(json.loads(m.group(0))), stats
        except json.JSONDecodeError:
            pass
    return None, stats


# ---------------------------------------------------------------- term decisions
def fold(s: str) -> str:
    """Lowercase without diacritics: kūṭastha -> kutastha."""
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower()) if unicodedata.category(c) != "Mn")


def term_rows(lemma: str) -> list[dict]:
    """The owner's standing decisions for a lemma (term_policy.json); where the owner's table has none,
    the plan's seed decisions (§4), marked seed: binding unless the translator records a challenge. An empty
    lemma has none (the default pattern '^$' would match it)."""
    if not lemma:
        return []
    return _rows(lemma, TERM_POLICY) or [dict(r, seed=True) for r in _rows(lemma, SEED_TERMS)]


def _rows(lemma: str, table: dict) -> list[dict]:
    """Rows whose iast_forms name the lemma or whose pattern matches it. A preserve row applies only to
    the forms it names (or their inflections)."""
    out = []
    for key, row in table.items():
        senses = row.get("senses") or {}
        named = any(lemma in (s.get("iast_forms") or []) for s in senses.values())
        if not (named or re.search(row.get("match") or "^$", lemma)):
            continue
        for sid, s in senses.items():
            forms = s.get("iast_forms") or ([s["iast"]] if s.get("iast") else [])
            if s.get("policy") == "preserve" and forms and lemma not in forms and not any(lemma.startswith(f[:-1]) for f in forms):
                continue
            out.append({"term": f"{key}.{sid}", "policy": s.get("policy"), "english": list(s.get("english") or []),
                        "keep": (lemma if lemma in forms else s.get("iast")) if s.get("policy") == "preserve" else None,
                        "forbidden": list(s.get("forbidden_english") or []), "note": (s.get("note") or "")[:300]})
    return out


# ---------------------------------------------------------------- English forms
_SUFFIX = re.compile(r"(ments?|ings?|ers?|ions?|ness|edly|ed|es|s|ly)$")
EN_FUNCTION = set(check.FUNCTION_WORDS) | {"the", "a", "an", "of", "to", "in", "on", "by", "with", "from", "who", "which",
                                           "that", "for", "it", "he", "its", "their", "there",
                                           # auxiliaries: grammar, not content
                                           "am", "is", "are", "was", "were", "be", "been", "being", "do", "does", "did",
                                           "have", "has", "had", "will", "would", "shall", "should", "may", "might",
                                           "can", "could", "must"}


@functools.lru_cache(maxsize=65536)
def en_stem(w: str) -> str:
    """The English word's lemma (irregular forms included: gone/went -> go, men -> man), then its
    derivational stem (relinquishment ~ relinquish)."""
    w = w.lower().strip("’'‘“”\"")
    try:
        from lemminflect import getAllLemmas
        ls = getAllLemmas(w)
        if ls:
            w = sorted({x for v in ls.values() for x in v}, key=len)[0]
    except ImportError:
        pass
    r = _SUFFIX.sub("", w)
    return r if len(r) >= 3 else w


def tokens(text: str) -> list[str]:
    """Lower-cased word tokens; a possessive ending (Veda's, Vedas’) is not part of the word."""
    out = []
    for t in re.findall(r"[\wāīūṛṝḷṅñṭḍṇśṣḥṃ’'-]+", (text or "").lower()):
        t = re.sub(r"[’']s?$", "", t)
        if t:
            out.append(t)
    return out


def renders(text: str, option: str) -> bool:
    """`text` contains `option` in some English form of the same words (relinquish ~ relinquishment)."""
    toks = {en_stem(x) for t in tokens(text) for x in [t, *t.split("-")]}
    need = [en_stem(t) for t in tokens(option) if t not in EN_FUNCTION]
    if not need:
        return bool(option) and option.lower() in (text or "").lower()

    def hit(n):
        return any(t == n or (min(len(t), len(n)) >= 5 and (t.startswith(n) or n.startswith(t))) for t in toks)
    return all(hit(n) for n in need)


def fused_in(text: str, part: str) -> bool:
    """A member's English fused inside one word of a formation: "un-" in "undeluded", "deluded" in
    "undeluded", "knowledge" in "knowledge-eyed", "-less" in "decayless". Without this the member check
    rejected exactly the formations ENGLISH_CRAFT step 3d asks for (ch15-v7)."""
    p = part.strip().lower().strip("-")
    if not p:
        return False
    toks = [t for t in tokens(text)]
    if part.strip().endswith("-"):  # a prefix: un-, non-, in-
        return any(t.startswith(p) and len(t) > len(p) + 2 for t in toks)
    if part.strip().startswith("-"):  # a suffix: -less, -ful, -ed
        return any(t.endswith(p) and len(t) > len(p) + 2 for t in toks)
    stems = {p, en_stem(p)}
    return any(len(x) >= 3 and x in t and t != x for t in toks for x in stems)


def keeps(text: str, iast: str) -> bool:
    """The Sanskrit term is kept in the English (inflected the English way: bhaktas, yogins)."""
    k = fold(iast)
    return any(fold(t).startswith(k[:-1] if len(k) > 3 else k) for t in tokens(text))


# ---------------------------------------------------------------- card
def lemma_map(cons: list[dict]) -> tuple[dict, dict]:
    """(locus, i) -> {word: lemma, members: [lemma], padas: {pada: lemma}, pada_members: {pada: [lemma]}};
    lemma -> evidence entry. Same normalisation as the evidence layer (pari-upa-ās -> paryupās). A place
    is a word's, a member's or a pada's by its own mark (evidence marks member places and pada places),
    never by the lemma's kinds elsewhere: ātman, a member of one compound, is the word itself at 15.11,
    not its member. A sandhi-joined token's word is its main pada's lemma (main_pada); each pada keeps
    its own lemma (upalabh for tathopalabhyate, not the last pada only)."""
    import evidence
    ents = evidence.lemmas_from_construals(cons)
    pos: dict = {}
    for stem, e in ents.items():
        for p in e["places"]:
            d = pos.setdefault((p["locus"], p["i"]), {"word": None, "members": [], "padas": {}, "pada_members": {}})
            if p.get("member"):
                (d["pada_members"].setdefault(p["pada"], []) if p.get("pada") else d["members"]).append(stem)
            elif p.get("pada"):
                d["padas"][p["pada"]] = stem
            else:
                d["word"] = stem
    for c in cons:
        for w in c["words"]:
            d = pos.get((c["locus"], w["i"]))
            if d and d["word"] is None and d["padas"]:
                main = main_pada([{**x, "lemma": d["padas"].get(x["pada"])} for x in sandhi_padas(w)], ents)
                d["word"] = main["lemma"] if main else None
    return pos, ents


SANDHI_JOIN = "two words joined by sandhi"


def has_card(lemma: str | None, cls: str | None) -> bool:
    """A word or pada gets the M1–M5 Sanskrit card: a content word or name, or a closed-class word that
    carries content (evidence.CONTENT_CLOSED: adhas, tatas, sarva, anya, māmaka …). True particles
    (ca, eva, hi, na …) and the personal and demonstrative pronouns do not."""
    import evidence
    return cls in ("content", "name") or (lemma or "").strip("-") in evidence.CONTENT_CLOSED


def gets_candidates(lemma: str | None, cls: str | None) -> bool:
    """English candidates are found for every word outside the closed classes, and for a closed-class
    word that carries content (evidence.CONTENT_CLOSED)."""
    import evidence
    return cls not in CLOSED or (lemma or "").strip("-") in evidence.CONTENT_CLOSED


def sandhi_padas(w: dict) -> list[dict]:
    """The padas of a sandhi-joined token, each read from its own fields or its nested `manual` (older
    runs write `manual.parts` with `form`; a stem 'ca + api' without padas is split on ' + '), as
    [{pada, stem, class, analysis_id, root, upasargas, gram, krt, taddhita, compound, members, relation}];
    [] for any other word. `pada` is the key evidence records on the pada's places."""
    man = w.get("manual") or {}
    given = man.get("padas") or man.get("parts")
    if not given and " + " in (w.get("stem") or ""):
        given = [{"stem": x.strip(), "word_class": w.get("word_class")} for x in w["stem"].split(" + ")]
    out = []
    for p in given or []:
        if not isinstance(p, dict):
            continue
        own = {**p, **(p.get("manual") or {})}
        rel = own.get("relation")
        out.append({"pada": p.get("pada") or p.get("form") or own.get("stem"), "stem": own.get("stem"),
                    "class": p.get("word_class") or own.get("word_class") or "content", "analysis_id": p.get("analysis_id"),
                    "root": own.get("root"), "upasargas": list(own.get("upasargas") or []), "gram": own.get("gram"),
                    "krt": own.get("krt"), "taddhita": own.get("taddhita"), "compound": own.get("compound"),
                    "members": own.get("members"), "relation": rel if isinstance(rel, dict) else None})
    return out


def main_pada(padas: list[dict], ents: dict) -> dict | None:
    """The pada that stands for a sandhi-joined token where one lemma is needed (the token's lemma, its
    `sanskrit` card, the consistency pass): the one content pada with a root, else the last content pada."""
    content = [p for p in padas if p.get("lemma") and has_card(p["lemma"], p.get("class"))]
    rooted = [p for p in content if p.get("root") or (ents.get(p["lemma"]) or {}).get("root")]
    return rooted[0] if len(rooted) == 1 else (content[-1] if content else None)


_ROOTS_CACHE: dict = {}


def root_words(root: str | None) -> list[dict]:
    """English words sharing the Sanskrit root through PIE, or whose etymon pictures it (≤6)."""
    if not root:
        return []
    if root not in _ROOTS_CACHE:
        import english_roots as er
        with _LOOKUP:
            rows = list(er.by_sanskrit(root, limit=6))
        _ROOTS_CACHE[root] = [{"word": r["word"], "modern": (r.get("modern") or "")[:80], "link": (r.get("link") or "")[:60]}
                              for r in rows]
    return _ROOTS_CACHE[root]


def sanskrit_at(entry: dict | None, locus: str, word: dict) -> dict:
    """The M1–M5 Sanskrit card for one word at one place (sanskrit_card.py), with its coverage audit."""
    if not entry:
        return {}
    import sanskrit_card as S
    with _LOOKUP:
        card = S.word_card(entry, locus, word)
        errs = S.audit(entry, card)
    if errs:
        card["coverage_errors"] = errs
    return card


def member_at(entry: dict | None) -> dict:
    if not entry:
        return {}
    import sanskrit_card as S
    with _LOOKUP:
        return S.member_card(entry)


_DEF: dict = {}
MODERN_FIRST = {"oewn2025": 0, "wiktionary": 1, "webster1913": 2, "gcide": 3}


def define(word: str) -> dict:
    """The word's own entries in the English dictionaries (modern sources first), compact."""
    w = word.strip().lower()
    if w not in _DEF:
        import lookup
        with _LOOKUP:
            r = lookup.english_define_report(w, limit=10)
        ents = [e for g in r.get("groups", []) for e in g.get("entries", [])]
        ents.sort(key=lambda e: MODERN_FIRST.get(e.get("source"), 9))
        _DEF[w] = {"attested": bool(r.get("attested")),
                   "entries": [f"{e.get('source')} {e.get('pos') or ''}{' [' + e['tags'] + ']' if e.get('tags') else ''}: "
                               f"{re.sub(chr(10), ' ', e.get('definition') or '')[:120]}" for e in ents[:4]],
                   "loci": [e["locus"] for e in ents[:4] if e.get("locus")]}
    return _DEF[w]


def attested(text: str) -> bool:
    """Every content word of an English rendering is a real English word (or a form of one)."""
    toks = [t for t in tokens(text) if t not in EN_FUNCTION and not re.search(r"[āīūṛṝḷṅñṭḍṇśṣḥṃ]", t)]
    return all(define(x)["attested"] for t in toks for x in t.split("-") if x)


def candidates(sense: dict, root: str | None, limit: int = 12) -> list[dict]:
    """ENGLISH_CRAFT step 2: words found in the English dictionaries by the sense description and the
    root image first (semantic search, then keyword search), then words the translator remembered (≤4,
    checked the same way), then English words sharing the root (≤2); each defined. A failing tool raises:
    a run never silently translates without its English evidence (preflight() checks the tools)."""
    import english
    import english_bench as B
    q = sense.get("search") or ""  # the core meaning only: grammar words in a description pollute the search
    retrieved: list[tuple[str, str]] = []
    matched = {}
    for r in (B.find(q, k=6) if q else []):
        retrieved.append((r["word"], "found by meaning"))
        matched[r["word"].lower()] = r["definition"]
    if sense.get("image"):
        for r in B.find(sense["image"], k=3):
            retrieved.append((r["word"], "found by image"))
            matched.setdefault(r["word"].lower(), r["definition"])
    if q:
        with _LOOKUP:
            retrieved += [(r["word"], "retrieved: sense") for r in english.english_table(q, sense.get("image"), limit=4)]
    remembered = [(w, "remembered") for w in (sense.get("remembered") or [])[:4]]
    roots = [(r["word"], "root") for r in root_words(root)[:2]]  # last: PIE homonyms are noisy
    out, seen = [], set()
    quota = {"retrieved": limit - len(remembered) - len(roots), "remembered": 4, "root": 2}
    for group, items in (("retrieved", retrieved), ("remembered", remembered), ("root", roots)):
        n = 0
        for w, how in items:
            if w.lower() in seen or n >= quota[group]:
                continue
            d = define(w)
            if not d["attested"] and how != "remembered":
                continue
            seen.add(w.lower())
            n += 1
            item = {"word": w, "found_by": how, "attested": d["attested"] or attested(w),
                    "modern_first_sense": (d["entries"][:1] or [None])[0], "loci": d["loci"][:2]}
            if matched.get(w.lower()):
                item["matching_sense"] = matched[w.lower()][:140]
            elif len(d["entries"]) > 1:
                item["other_sense"] = d["entries"][1]
            pr = B.profile(w)
            item.update({k: pr[k] for k in ("zipf", "stress", "origin") if pr.get(k) not in (None, [], "")})
            out.append(item)
    multi = [c["word"] for c in out if " " in c["word"]]
    if multi:
        pf = B.phrase_freq(multi)
        for c in out:
            if c["word"] in pf and pf[c["word"]] is not None:
                c["books_per_billion"] = round(pf[c["word"]] * 1e9, 1)
    return out


def preflight(allow_partial: bool = False) -> dict:
    """Every English tool the run depends on, checked before the first model call: the semantic index
    (and how complete it is), the embedding server, LanguageTool, lemminflect. Missing tools abort the
    run unless `allow_partial`, and the state is recorded in the run summary."""
    state: dict = {}
    try:
        import english_bench as B
        state["index"] = B.index_state()
        B.embed_query("test")
        state["embedding_server"] = "ok"
    except Exception as e:
        state["embedding_server"] = f"FAILED: {e!r}"[:200]
    try:
        grammar("This is a test line.")
        state["languagetool"] = "ok"
    except Exception as e:
        state["languagetool"] = f"FAILED: {e!r}"[:200]
    try:
        import lemminflect  # noqa: F401
        state["lemminflect"] = "ok"
    except ImportError as e:
        state["lemminflect"] = f"FAILED: {e!r}"
    bad = [k for k, v in state.items() if isinstance(v, str) and v.startswith("FAILED")]
    if not (state.get("index") or {}).get("complete"):
        bad.append(f"index {state.get('index')}")
    state["missing"] = bad
    if bad and not allow_partial:
        raise SystemExit(f"preflight: English tools missing or incomplete: {bad} (run with --allow-partial-tools to "
                         "proceed and record it)")
    return state


def select_words(sn: dict, root: str | None, k: int = 6) -> list[dict]:
    """ENGLISH_CRAFT step 2 by code (english_select.py): words found by the sense, scored and filtered
    so that only good candidates reach the card, each with its matching definition and reasons."""
    import english_select
    sense = {"senses": sn.get("senses") or [], "image": sn.get("image"), "remembered": sn.get("remembered") or [],
             "search": sn.get("search") or ""}
    with _SELECT:
        return english_select.select(sense, root, k=k)


_SELECT = threading.BoundedSemaphore(int(os.environ.get("GITA_SELECT_THREADS", "4")))


# The meaning prompt's parts of speech -> formations.py's (noun | adj | participle | verb | adv | particle);
# "adjective" and "adverb" had matched nothing there, and 7 of chapter 15's compounds lost their constructions.
FORMATION_POS = {"noun": "noun", "verb": "verb", "participle": "participle", "adjective": "adj", "adj": "adj",
                 "adverb": "adv", "adv": "adv", "particle": "particle", "conjunction": "particle", "pronoun": "adj",
                 "numeral": "adj", "determiner": "adj"}


def constructions(w: dict, sn: dict, fixed: dict[str, list[str]] | None = None) -> list[dict]:
    """ENGLISH_CRAFT step 3b–3d by code (formations.py): for a compound or a privative word, the best
    existing word, the best short phrase and the best formation built from the members' English, each
    with its pattern, models and paraphrase, set side by side for the translator to compare. `fixed`
    maps a member stem to its standing English (member_words): that member is built from those words."""
    comp = w.get("compound") or {}
    members = sn.get("members") or []
    if not comp or not members:
        return []
    import formations as F
    rel = F.relation_of(comp.get("type"))
    if not rel:
        return []
    role = F.case_role(comp.get("type"))
    ms = []
    for i, m in enumerate(members):
        raw = ((m.get("senses") or [{}])[0]).get("pos") or "noun"
        pos = FORMATION_POS.get(raw.strip().lower(), "noun")
        neg = bool(m.get("negative")) or (m.get("stem") or "").strip("-") in NEGATIVE
        if pos == "particle" and not neg:
            continue  # a joining particle (ca) is not a member of the formation
        standing = next((ws for st, ws in (fixed or {}).items() if ws and _same_stem(st, m.get("stem"))), None)
        if standing and not neg:
            words = standing[:2]
        else:
            heads = [h for sn_ in m.get("senses") or [] for h in sn_.get("heads") or [] if h and " " not in h.strip()]
            found = [c["word"] for c in select_words({"senses": m.get("senses") or [], "remembered": m.get("remembered") or []},
                                                     None, k=4)] if not neg and not heads else []
            # the members' words: the step-1 headwords for exactly this sense, else the single best retrieved word;
            # wider lists ("kingdom", "liquor", "knife") made unusable formations (ch15-v6)
            words = [] if neg else (list(dict.fromkeys(heads))[:2] or found[:1])
        if not words and not neg:
            return []  # a content member with no English word: no formation can be built from it
        ms.append({"stem": m.get("stem"), "words": words, "pos": pos, "negative": neg,  # a privative passes its negation
                   **({"role": role} if role and i < len(members) - 1 else {})})
    if len([m for m in ms if m["words"] or m["negative"]]) < 2:
        return []
    return [{k: x for k, x in f.items() if k in ("form", "kind", "label", "pattern", "models", "paraphrase", "words", "why",
                                                 "attested")}
            for f in F.formations(ms, rel, k=6, compound_type=comp.get("type")) if not ugly(f.get("form") or "") and not too_long(f)
            and not loses_negation(sn, f.get("form") or "") and not hybrid(f.get("form") or "")][:3]


def hybrid(form: str) -> bool:
    """A Sanskrit–English hyphenated hybrid (§7.16: 'guṇa-born'), which line_errors rejects in a line."""
    return any(any(re.search(r"[āīūṛṝḷṅñṭḍṇśṣḥṃ]", x) for x in t.split("-"))
               and not all(re.search(r"[āīūṛṝḷṅñṭḍṇśṣḥṃ]", x) for x in t.split("-"))
               for t in re.findall(r"[\w’']+(?:-[\w’']+)+", form))


NEG_CUE = re.compile(r"\b(not|no|non|never|without|lacking|free (?:of|from)|devoid of|absence of|absent)\b|\bnon-", re.I)
NEG_FORM = re.compile(r"\b(not|no|non\w*|without|free (?:of|from)|un\w+|in\w+|im\w+|dis\w+|\w+less)\b|\bnon-", re.I)


def loses_negation(sn: dict, form: str) -> bool:
    """A form that drops the word's negation (asaṅga-śastra 'weapon of non-attachment' offered as
    "attachment's weapon"): the step-1 literal or a member's sense negates, the form does not."""
    neg_meaning = bool(NEG_CUE.search(sn.get("literal") or "")) or any(
        m.get("negative") or NEG_CUE.search(" ".join(x.get("words") or "" for x in m.get("senses") or []))
        for m in sn.get("members") or [])
    return neg_meaning and not NEG_FORM.search(form)


def too_long(f: dict) -> bool:
    """A phrase competes with a formation only when short (owner, 2026-11-10): more than three content-bearing
    words is a gloss, not a rendering."""
    words = [t for t in tokens(f.get("form") or "") if t not in EN_FUNCTION and t not in ("and", "or", "nor", "but")]
    return len(words) > 3


_STACKED = re.compile(r"(ment|ness|tion|sion|ity|ance|ence|ure)(less|ful|ed|like)\b", re.I)


def ugly(form: str) -> bool:
    """Sri Aurobindo's 'not ugly' test (LPA 10640, "eternitudes"), the parts code can measure: a suffix stacked
    on an abstract-noun suffix ("bewildermentless"), or "-less"/"-ful" on a base of four or more syllables."""
    if _STACKED.search(form) or re.search(r"\bun(not|without|no|non)\b", form, re.I):
        return True
    for w in re.findall(r"[a-z]+", form.lower()):
        m = re.match(r"(.+?)(less|ful)$", w)
        if m and len(re.findall(r"[aeiouy]+", m.group(1))) >= 4:
            return True
    return False


SANSKRIT_ONLY = ("sanskrit", "member_sanskrit")
ENGLISH_KEYS = ("standing", "english_case")  # owner decisions and case hints in English: not on the Sanskrit-only card


def meaning_view(card: dict) -> dict:
    """The card for step 1 (the meaning call): Sanskrit only, so the owner's English decisions and case
    hints are removed (from padas too); every word keeps its grammar and its M1–M5 Sanskrit card. The pada
    whose card is the token's `sanskrit` says so (`sanskrit_is_word`) instead of repeating it."""
    def pada(x: dict, w: dict) -> dict:
        y = {k: v for k, v in x.items() if k not in ENGLISH_KEYS}
        if y.get("sanskrit") and y["sanskrit"] == w.get("sanskrit"):
            y.pop("sanskrit")
            y["sanskrit_is_word"] = True
        return y

    def word(w: dict) -> dict:
        d = {k: x for k, x in w.items() if k not in ENGLISH_KEYS}
        if w.get("padas"):
            d["padas"] = [pada(x, w) for x in w["padas"]]
        return d
    return {**card, "verses": [{**v, "words": [word(w) for w in v["words"]]} for v in card["verses"]]}


def _key(s: str | None) -> str:
    return re.sub(r"[^a-z]", "", fold(s or ""))


def _same_stem(a: str | None, b: str | None) -> bool:
    """Two stems name one word: equal without diacritics or hyphens, or one the other's n-stem (karma,
    karman)."""
    x, y = _key(a), _key(b)
    return bool(x) and bool(y) and (x == y or (abs(len(x) - len(y)) == 1 and (x.startswith(y) or y.startswith(x))
                                               and min(len(x), len(y)) >= 3))


def pada_senses(padas: list[dict], sn: dict) -> list[dict]:
    """The step-1 sense of each pada of a sandhi-joined token, from the meaning output's `members` of the
    token aligned to the padas in order: a member is a pada's when its stem is the pada's stem or lemma,
    with or without the pada's upasargas (upa-labh for the pada labh); members that are no pada's (manas,
    ṣaṣṭha) belong, in order, to the pada they spell (manaḥṣaṣṭhāni), a compound whose `members` they
    are. Without members, a token with one content pada gives that pada the token's own sense."""
    def exact(m: dict, x: dict) -> bool:
        ups = "".join(_key(u) for u in x.get("upasargas") or [])
        names = {_key(x.get("stem")), _key(x.get("lemma")), _key(x.get("pada"))} - {""}
        k = _key(m.get("stem"))
        return bool(k) and (k in names or any(k == ups + n for n in names))
    n = len(padas)
    got: list[list[tuple[dict, bool]]] = [[] for _ in padas]
    j = 0
    for m in sn.get("members") or []:
        hit = next((t for t in range(j, n) if exact(m, padas[t])), None)
        if hit is not None:
            j = hit
            got[j].append((m, True))
            continue
        if any(e for _, e in got[j]) and j + 1 < n:
            j += 1
        got[j].append((m, False))
    content = [t for t, x in enumerate(padas) if x.get("lemma") and gets_candidates(x["lemma"], x.get("class"))]
    out = []
    for t, x in enumerate(padas):
        ms = [m for m, _ in got[t]]
        if len(ms) == 1:
            s = {"stem": ms[0].get("stem"), "senses": ms[0].get("senses") or [], "negative": bool(ms[0].get("negative"))}
        elif ms:
            s = {"stem": x.get("stem"), "senses": [y for m in ms for y in m.get("senses") or []], "members": ms}
        elif content == [t] and sn.get("senses"):
            s = {"stem": x.get("stem"), "senses": sn["senses"]}
        else:
            s = {}
        if s and content == [t]:
            s.update({k: sn[k] for k in ("image", "remembered") if sn.get(k)})
        if s:
            s["search"] = " ".join(y.get("words") or "" for y in s["senses"]).strip()
            s["literal"] = "; ".join(y.get("words") or "" for y in s["senses"])
        out.append(s)
    return out


def _base_form(word: str) -> bool:
    """The word is a dictionary form of itself ('world', 'longing'), not an inflection ('worlds', 'longs')."""
    try:
        from lemminflect import getAllLemmas
    except ImportError:
        return True
    ls = getAllLemmas(word)
    return not ls or word in {x for v in ls.values() for x in v}


def member_words(w: dict) -> dict[str, list[str]]:
    """Member stem -> the member's standing English (owner rows and plan seeds that name the member): a
    translate row's single words in their dictionary form ('world' from 'the world'; 'worlds', 'longs'
    only when no other is given), a preserve row's kept Sanskrit; the constructions are built with these
    instead of the member's retrieved words."""
    out: dict[str, list[str]] = {}
    for r in w.get("standing") or []:
        m = r.get("member")
        if not m:
            continue
        if r.get("policy") == "translate":
            ws = [re.sub(r"^(the|a|an) ", "", e.strip().lower()) for e in r.get("english") or []]
            ws = [x for x in ws if x and " " not in x]
            ws = [x for x in ws if _base_form(x)] or ws
        else:
            ws = [r.get("keep")] if r.get("keep") else []
        out[m] = list(dict.fromkeys(out.get(m, []) + ws))
    return out


OPEN_POS = {"pronoun": "adjective", "determiner": "adjective", "particle": "adverb", "conjunction": "adverb"}


def open_senses(sn: dict, lemma: str | None) -> dict:
    """A closed-class word that carries content (evidence.CONTENT_CLOSED) is searched as the open class it
    works as here (sarva 'all' an adjective, atas 'hence' an adverb): english_select finds no English for
    a sense the meaning step tags pronoun or particle. Other words' senses are unchanged."""
    import evidence
    if (lemma or "").strip("-") not in evidence.CONTENT_CLOSED:
        return sn
    return {**sn, "senses": [{**x, "pos": OPEN_POS.get((x.get("pos") or "").strip().lower(), x.get("pos"))}
                             for x in sn.get("senses") or []]}


def translate_card(card: dict, senses: dict) -> dict:
    """The card for steps 3–6: grammar, the step-1 sense, the step-2 English candidates with their
    definitions, standing decisions. The Sanskrit evidence has done its work in step 1. Candidates and
    constructions are withheld only where an owner row names the word itself (a member's row fixes that
    member's words in the constructions instead). A sandhi-joined token's padas are presented as its
    parts, each with its own sense (pada_senses) and, for a pada that is a compound, its constructions;
    the token's `candidates` are its content padas' candidates, each marked with its `pada` (the
    pada's stem, as in `parts`)."""
    verses = []
    for v in card["verses"]:
        words = []
        for w in v["words"]:
            d = {k: x for k, x in w.items() if k not in SANSKRIT_ONLY}
            sn = senses.get((v["locus"], w["i"])) or {}
            for k in ("literal", "analysis", "image", "readings", "senses"):
                if sn.get(k):
                    d[k] = sn[k]
            own_rows = [r for r in w.get("standing") or [] if not r.get("seed") and not r.get("member")]
            if w.get("padas"):
                d["padas"], cands = _pada_evidence(w, sn)
                if cands is not None:
                    d["candidates"] = cands
            elif gets_candidates(w.get("lemma"), w.get("class")) and not own_rows and sn:  # a seed row may be challenged
                d["candidates"] = select_words(open_senses(sn, w.get("lemma")), (w.get("root") or "").split(" ")[0] or None)
                cons = constructions(w, sn, member_words(w))
                if cons:
                    d["constructions"] = cons
            words.append(d)
        verses.append({**v, "words": words})
    return {**card, "verses": verses}


def _pada_evidence(w: dict, sn: dict) -> tuple[list[dict], list[dict] | None]:
    """(the padas for the translate card, the token's candidates or None): per content pada without an
    owner row of its own, select_words on its sense and its root; constructions for a pada that is a
    compound with members in the sense."""
    rows = w.get("standing") or []
    out, cands, any_cands = [], [], False
    for x, s in zip(w["padas"], pada_senses(w["padas"], sn)):
        y = {k: v for k, v in x.items() if k not in SANSKRIT_ONLY}
        if s.get("senses"):
            y["senses"] = s["senses"]
        own = [r for r in rows if r.get("member") == x.get("stem") and not r.get("seed")]
        if x.get("lemma") and gets_candidates(x["lemma"], x.get("class")) and not own and s.get("senses"):
            any_cands = True
            cands += [{**cd, "pada": x.get("stem")}
                      for cd in select_words(open_senses(s, x["lemma"]), (x.get("root") or "").split(" ")[0] or None)]
            cons = constructions(x, s, {}) if s.get("members") else []
            if cons:
                y["constructions"] = cons
        out.append(y)
    return out, (cands if any_cands else None)


def sanskrit_summary(card: dict) -> dict:
    """For the reviewer: the root's Dhātupāṭha meaning, the affix meanings and the first entry of each
    lexical text (the evidence a rendering must answer to)."""
    m2, m3 = card.get("M2_morphemes") or {}, card.get("M3_lexical_texts") or {}
    out = {"root": m2.get("root"), "affixes": [f"{a['affix']}: " + "; ".join(f"{x['sutra']} {x['text']}" for x in a["sutras"])
                                              for a in m2.get("affixes") or [] if a["kind"] in ("kṛt", "taddhita", "sanādi")],
           "lexical": [f"{x['work']}: {x['text'][:160]}" for sec in ("koshas", "dictionaries") for x in (m3.get(sec) or [])[:2]]}
    return {k: v for k, v in out.items() if v}


TEXT_GROUNDS = re.compile(r"\b(DP|Dhātupāṭha|Mādhavīya|Kṣīrataraṅgiṇī|Dhātupradīpa|Daiva|Dhātuvṛtti|Amara\w*|Halāyudha|"
                          r"Vaijayantī|Yādava\w*|Ākhyātacandrikā|Nirukta|Nighaṇṭu|Śabdakalpadruma|Vācaspatya|SKD|VCP|"
                          r"Gītā|grammar|Aṣṭādhyāyī)\b|\b\d\.\d{1,2}\.\d{1,3}\b|\b\d{1,2}\.\d{1,2}[a-f]?\b", re.I)


@functools.lru_cache(maxsize=1)
def public_patterns() -> list:
    """The chapter builder's public-text rule (B9) plus this pipeline's own words (the card, its M1–M5
    sections): literal meanings, commentators' notes and readings are published on the word cards."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("chapter_builder", ROOT / "scripts/build_gita_chapter_reader.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses need the module registered
    spec.loader.exec_module(mod)
    return list(mod.PIPELINE_PATTERNS) + [("card", re.compile(r"\bCARD\b|\bthe card\b|\bM[1-5]\b|\bstep[- ]1\b", re.I))]


def public_errors(tag: str, text: str) -> list[str]:
    return [f"{tag}: '{m.group(0)}' ({name}) in public text — say it in plain words" for name, rx in public_patterns()
            for m in [rx.search(text or "")] if m]


def meaning_errors(m: dict | None, card: dict) -> list[str]:
    """Step 1 checked by code: every content word has a literal meaning and grounds; a literal grounded only
    in commentaries is an error when the texts (M2, M3) have an entry for the word."""
    if not m:
        return ["no answer"]
    got = {(w.get("locus"), w.get("i")): w for w in m.get("words") or []}
    errs = []
    vs = {v.get("locus"): v for v in m.get("verses") or []}
    for v in card["verses"]:
        x = vs.get(v["locus"]) or {}
        for k in ("sense", "karaka_summary", "verbal_modality"):
            if not (x.get(k) or "").strip():
                errs.append(f"{v['locus']}: no verse {k}")
            else:
                errs += public_errors(f"{v['locus']} {k}", x[k])
    for v in card["verses"]:
        for w in v["words"]:
            if w.get("class") not in ("content", "name") and not w.get("compound"):
                continue
            tag = f"{v['locus']} word {w['i']} ({w['form']})"
            a = got.get((v["locus"], w["i"]))
            if not a or not (a.get("literal") or "").strip():
                errs.append(f"{tag}: no literal meaning")
                continue
            errs += public_errors(f"{tag} literal", a.get("literal") or "") + public_errors(f"{tag} here", a.get("here") or "")
            errs += [e for r in a.get("readings") or [] for e in public_errors(f"{tag} reading", r.get("sense") or "")]
            if a["literal"].strip().lower() == "unresolved":
                continue
            grounds = a.get("grounds") or []
            texts = w.get("sanskrit") or {}
            has_text = any(x for x in (texts.get("M2_morphemes") or {}).values()) or any(
                x for x in (texts.get("M3_lexical_texts") or {}).values())
            if not grounds:
                errs.append(f"{tag}: no grounds for the literal meaning")
            elif has_text and not any(TEXT_GROUNDS.search(g) for g in grounds):
                errs.append(f"{tag}: the literal meaning is grounded only in commentaries ({grounds}), but the texts "
                            "(M2 morphemes, M3 lexical texts) have entries for this word: build it from them")
    return errs


def _name(x) -> str | None:
    return x.get("name") if isinstance(x, dict) else (x if isinstance(x, str) and x.strip() else None)


def grammar_of(locus: str, w: dict) -> tuple[str | None, str | None]:
    """(grammar, affix) of the chosen analysis: the analysis store's record by analysis_id with its gram
    built from its own fields (sanskrit_card.resolve; the verse packet is only the fallback), else the
    manual analysis's own gram; the affix names its kṛt and taddhita ('kṛt kta', 'taddhita tva'). Keyed
    by the token's sandhi spelling in the packet's top 8, 91 of chapter 15's words had no grammar and
    lost their case hint (dvaṃdvair with vimukta: 'from')."""
    import sanskrit_card as S
    with _LOOKUP:
        a, _, gram = S.resolve(locus, w)
    src = a or (w.get("manual") or {})
    affix = "; ".join(f"{label} {n}" for k, label in (("krt", "kṛt"), ("taddhita", "taddhita")) for n in [_name(src.get(k))] if n)
    return gram, affix or None


def gram_of(locus: str, w: dict) -> str | None:
    return grammar_of(locus, w)[0]


RELEASE = ("mukta", "vimukta", "vinirmukta", "rahita", "hīna", "vihīna", "varjita", "vivarjita", "viyukta", "apeta", "vigata", "śūnya")
COMPARE = ("śreyas", "viśiṣ", "adhika", "garīyas", "jyāyas", "tara")
THINK_KTA = ("mata", "iṣṭa", "jñāta", "vidita", "pūjita", "sammata", "abhimata")
ABLE = ("samartha", "śakta", "kuśala", "kṣama")
CASES = ("prathamā", "dvitīyā", "tṛtīyā", "caturthī", "pañcamī", "ṣaṣṭhī", "saptamī")


def case_rule(grammar: str | None, head: str | None) -> str | None:
    """Pāṇinian case uses whose English preposition differs from the default, decided by the head word:
    instrumental/ablative with words of release ('freed from'), ablative of comparison ('than'),
    genitive agent of a past participle of thinking ('deemed by'), locative of an ability ('capable of')."""
    g, h = (grammar or "").split(";")[0], head or ""
    case = next((c for c in CASES if c in g), None)
    if case in ("tṛtīyā", "pañcamī") and any(h.endswith(r) for r in RELEASE):
        return "'from' (separation with a word of release or lack: 'freed from', 'devoid of')"
    if case == "pañcamī" and any(r in h for r in COMPARE):
        return "'than' / 'above' (comparison)"
    if case == "ṣaṣṭhī" and any(h.endswith(x) for x in THINK_KTA):
        return "'by' (agent of a past participle of thinking: 'deemed by me')"
    if case == "saptamī" and any(h.endswith(x) for x in ABLE):
        return "'of' / 'at' (sphere of an ability: 'capable of')"
    if case == "ṣaṣṭhī" and h.startswith("priy"):
        return "'to' ('dear to me')"
    return None


def _head_lemma(loc: str, c: dict, pos: dict, rel: dict) -> str | None:
    h = rel.get("head")
    if not isinstance(h, int):
        return None
    return (pos.get((loc, h)) or {}).get("word") or next((x.get("stem") for x in c["words"] if x["i"] == h), None)


def _compound(comp: dict, members: list[dict]) -> dict:
    return {"type": comp.get("type") or SANDHI_JOIN, "analysis": comp.get("vigraha"),
            "members": [{"stem": m.get("stem"), "class": m.get("word_class"), "grammar": m.get("gram"),
                         "morphemes": max(1, len(m.get("members") or [])) + len(m.get("upasargas") or [])} for m in members]}


def pada_card(loc: str, c: dict, pd: dict, p: dict, pos: dict, ents: dict, forms: dict) -> dict:
    """One pada of a sandhi-joined token as a word of its own: lemma, class, analysis, root and upasargas
    (its own, else its lemma's: upa-√labh), grammar and affix (grammar_of on the pada), relation and case
    hint, its compound structure, and for a content pada (has_card) its own M1–M5 card and its compound
    members' M2–M3 cards."""
    lemma = (p.get("padas") or {}).get(pd["pada"])
    ups = pd["upasargas"] or list((ents.get(lemma) or {}).get("upasargas") or [])
    word = {"form": pd["pada"], "analysis_id": pd["analysis_id"], "stem": pd["stem"], "root": pd["root"], "upasargas": ups,
            "compound": pd["compound"], "word_class": pd["class"],
            "manual": None if pd["analysis_id"] else {k: pd[k] for k in ("gram", "stem", "root", "krt", "taddhita") if pd.get(k)}}
    gram, affix = grammar_of(loc, word)
    rel = pd.get("relation") or {}
    x = {"pada": pd["pada"], "stem": pd["stem"], "lemma": lemma or pd["stem"], "class": pd["class"],
         "analysis_id": pd["analysis_id"], "root": pd["root"], "upasargas": ups or None, "grammar": gram}
    if affix:
        x["affix"] = affix
    if rel:
        x["depends_on"] = forms.get(rel.get("head")) if isinstance(rel.get("head"), int) else rel.get("head")
        x["relation"] = rel.get("role")
    rule = case_rule(gram, _head_lemma(loc, c, pos, rel))
    if rule:
        x["english_case"] = rule
    if pd.get("compound") or pd.get("members"):
        x["compound"] = _compound(pd.get("compound") or {"type": "compound"}, pd.get("members") or [])
    if lemma and has_card(lemma, pd["class"]):
        ev = sanskrit_at(ents.get(lemma), loc, word)
        if ev:
            x["sanskrit"] = ev
        ms = (p.get("pada_members") or {}).get(pd["pada"]) or []
        if ms:
            x["member_sanskrit"] = {m: member_at(ents.get(m)) for m in ms}
    return {k: v for k, v in x.items() if v is not None}


def unit_card(unit: list[str], cons: dict, pos: dict, ents: dict, fixed: dict | None = None) -> dict:
    """The unit's card for step 1 (meaning_view) and, through translate_card, steps 3–6. Per word: lemma,
    class, analysis, root, grammar and affix (grammar_of), relation, English case hint, compound
    structure, the M1–M5 Sanskrit card of a word that carries content (has_card) and M2–M3 of its
    content members, standing decisions and fixed renderings. A sandhi-joined token lists its `padas`,
    each a word of its own (pada_card); its compound members are the padas (so `parts` are checked per
    pada), its `sanskrit` is its main pada's card (main_pada), and its standing rows are its padas'
    rows, each marked with the pada's stem as member."""
    fixed = fixed or {}
    verses = []
    for loc in unit:
        c = cons[loc]
        forms = {x["i"]: x["form"] for x in c["words"]}
        words = []
        for w in c["words"]:
            p = pos.get((loc, w["i"])) or {}
            lemma = p.get("word") or w.get("stem")
            rel = w.get("relation") or {}
            gram, affix = grammar_of(loc, w)
            d = {"i": w["i"], "form": w["form"], "lemma": lemma, "class": w.get("word_class"), "analysis_id": w.get("analysis_id"),
                 "root": w.get("root"), "upasargas": w.get("upasargas") or None, "grammar": gram,
                 "depends_on": forms.get(rel.get("head")) if isinstance(rel.get("head"), int) else rel.get("head"),
                 "relation": rel.get("role")}
            if affix:
                d["affix"] = affix
            rule = case_rule(gram, _head_lemma(loc, c, pos, rel))
            if rule:
                d["english_case"] = rule
            padas = sandhi_padas(w)
            rows = []
            if padas:
                ps = [pada_card(loc, c, pd, p, pos, ents, forms) for pd in padas]
                d["compound"] = {"type": SANDHI_JOIN, "analysis": None,
                                 "members": [{"stem": x.get("stem"), "class": x.get("class"), "grammar": x.get("grammar"),
                                              "morphemes": max(1, len((x.get("compound") or {}).get("members") or []))
                                              + len(x.get("upasargas") or [])} for x in ps]}
                main = next((x for x in ps if x.get("lemma") == lemma and x.get("sanskrit")), None)
                if main:
                    d["sanskrit"] = main["sanskrit"]
                d["padas"] = ps
                rows = [dict(r, member=x.get("stem")) for x in ps if x.get("lemma") and has_card(x["lemma"], x.get("class"))
                        for r in term_rows(x["lemma"])]
            else:
                if w.get("compound"):
                    d["compound"] = _compound(w["compound"], w.get("members") or [])
                if has_card(lemma, w.get("word_class")) or d.get("compound"):
                    ev = sanskrit_at(ents.get(lemma), loc, w)
                    if ev:
                        d["sanskrit"] = ev
                    if d.get("compound"):
                        d["member_sanskrit"] = {m: member_at(ents.get(m)) for m in p.get("members") or []}
                rows = term_rows(lemma or "") + [dict(r, member=m) for m in p.get("members") or [] for r in term_rows(m)]
            if rows:
                d["standing"] = rows
            if fixed.get((lemma, loc)):
                d["FIXED"] = fixed[(lemma, loc)]
            for m in (d.get("compound") or {}).get("members") or []:
                f = fixed.get(((m.get("stem") or "").strip("-"), loc))
                if f:
                    m["FIXED"] = f
            words.append(d)
        verses.append({"locus": loc, "iast": C.verse_packet(loc)["iast"], "words": words,
                       "referents": c.get("referents", []),
                       "forks": [f for f in c.get("forks", []) if f.get("kind") in check.GRAMMATICAL_FORKS]})
    return {"unit": unit, "verses": verses}


def admits(row: dict, text: str) -> bool:
    return (row["policy"] == "preserve" and keeps(text, row.get("keep") or "")) or \
           (row["policy"] == "translate" and any(renders(text, e) for e in row.get("english") or []))


def term_errors(tag: str, text: str, parts: list[dict], rows: list[dict], challenge: str | None = None) -> list[str]:
    """A lemma's rows are its senses: the rendering must be admitted by one of them (the translator
    picks the sense); a forbidden word is an error only when no row admits the rendering."""
    errs = []
    groups: dict = {}
    for r in rows:
        groups.setdefault(r.get("member"), []).append(r)
    for member, rs in groups.items():
        if member:
            part = next((m for m in parts if m.get("stem") == member), None)
            sub = (part or {}).get("english")
            if sub is None:
                continue  # a missing part is reported by the compound check
        else:
            sub = text
        if any(admits(r, sub) for r in rs):
            continue
        if all(r.get("seed") for r in rs) and challenge:
            continue  # a plan seed may be challenged with a reason; the challenge goes to the owner's sheet
        bad = sorted({f for r in rs for f in r.get("forbidden") or [] if renders(sub, f)})
        want = "; ".join(f"{r['term']}: " + (f"keep {r['keep']}" if r["policy"] == "preserve" else " / ".join(r["english"])) for r in rs)
        errs.append(f"{tag}: '{sub}'{' (member ' + member + ')' if member else ''} follows none of the owner's decisions "
                    f"[{want}]" + (f"; forbidden: {', '.join(bad)}" if bad else ""))
    return errs


# ---------------------------------------------------------------- checks
def check_unit(out: dict, card: dict) -> list[str]:
    """Every mechanical rule of the owner's standard (README.md, "Code checks")."""
    if not out:
        return ["no answer"]
    inp = {"verses": [{"locus": v["locus"], "construal": {"forks": v["forks"], "words": [
        {"i": w["i"], "form": w["form"], "word_class": w["class"]} for w in v["words"]]}} for v in card["verses"]]}
    errs = [e for e in check.verse({**out, "words": [{**w, "sense_id": None, "lost": None} for w in out.get("words", [])]}, inp, {})
            if "W6" not in e and "L0" not in e]
    used = {t for w in out.get("words", []) for t in check.words_of(w.get("english"))}
    for loc, line in (out.get("lines") or {}).items():
        extra = sorted({t for t in check.words_of(line) if t not in check.FUNCTION_WORDS and t not in used})
        if extra:  # repetition of a word's own rendering (English ellipsis) is allowed; a new word is not
            errs.append(f"{loc}: line words not assigned to any Sanskrit word: {extra} (add nothing)")
    cw = {(v["locus"], w["i"]): w for v in card["verses"] for w in v["words"]}
    for w in out.get("words", []):
        c = cw.get((w.get("locus"), w.get("i")))
        if not c:
            continue
        text, tag = w.get("english") or "", f"{w.get('locus')} word {w.get('i')} ({c['form']})"
        morphemes = (sum(m.get("morphemes") or 1 for m in (c.get("compound") or {}).get("members") or []) or 1) \
            + len(c.get("upasargas") or [])
        content = [t for t in tokens(text) if t not in EN_FUNCTION]
        if len(content) > morphemes + 2:
            errs.append(f"{tag}: '{text}' has {len(content)} content words for {morphemes} Sanskrit morpheme(s) — "
                        "an explanation, not a rendering (add nothing)")
        if c.get("compound"):
            parts = w.get("parts") or []
            stems = {(m.get("stem") or "") for m in parts}
            for m in c["compound"]["members"]:
                if m.get("class") in ("particle",) or not m.get("stem"):
                    continue
                if m["stem"] not in stems:
                    errs.append(f"{tag}: compound member {m['stem']} has no entry in parts")
            for m in parts:
                if m.get("english") and not renders(text, m["english"]) and not keeps(text, m["english"]) \
                        and not fused_in(text, m["english"]):
                    errs.append(f"{tag}: member {m.get('stem')} is given as '{m['english']}' but that is not in '{text}'")
            for m in c["compound"]["members"]:
                part = next((x for x in parts if x.get("stem") == m.get("stem")), None)
                if m.get("FIXED") and part and not (same(part.get("english") or "", m["FIXED"]) or renders(part.get("english") or "", m["FIXED"])):
                    errs.append(f"{tag}: member {m['stem']}'s fixed rendering in this chapter is '{m['FIXED']}'")
        errs += term_errors(tag, text, w.get("parts") or [], c.get("standing") or [], (w.get("challenge") or "").strip() or None)
        errs += trace_errors(tag, text, c, w)
        kind = w.get("kind")
        if kind == "e" and not keeps(text, c.get("lemma") or c["form"]):
            errs.append(f"{tag}: kind e keeps the Sanskrit, but '{text}' is not the word {c.get('lemma')}")
        if kind != "e" and not c.get("standing") and not attested(text):
            errs.append(f"{tag}: '{text}' contains a word the English dictionaries do not have (step 3: real English words only)")
        if kind == "b" and not any(renders(text, x["word"]) for x in c.get("candidates") or []):
            errs.append(f"{tag}: '{text}' is given as an uncommon word (kind b) but is not among the candidates code "
                        "checked for sense and register (step 3b: a technical or scholastic word is out; choose from the "
                        "candidates or a plain word)")
        if kind == "d" and len(w.get("models") or []) < 2:
            errs.append(f"{tag}: formation '{text}' needs two attested models of its pattern (step 3d.2)")
        if c.get("FIXED") and not (renders(text, c["FIXED"]) or keeps(text, c["FIXED"])):
            errs.append(f"{tag}: the chapter's fixed rendering is '{c['FIXED']}'")
        if w.get("carried") is False and kind in ("a", "b", "c") and not (w.get("why") or "").strip():
            errs.append(f"{tag}: '{text}' loses {w.get('lost')!r}; by the owner's order use a formation (kind d) or keep "
                        "the Sanskrit (kind e), or say in 'why' why neither serves")
        if w.get("carried") is False and not (w.get("lost") or "").strip():
            errs.append(f"{tag}: carried is false but 'lost' does not say what is not carried")
        cons = [x.get("form") for x in c.get("constructions") or [] if x.get("form")]
        if cons and not any(renders(text, f) or f.lower() in text.lower() for f in cons):
            n_words = len([t for t in tokens(text) if t not in ("the", "a", "an")])
            named = any(f.lower() in (w.get("why") or "").lower() for f in cons)
            if n_words > 3 and not named:
                errs.append(f"{tag}: '{text}' is a phrase of {n_words} words; the card offers {cons}: use one, or say in "
                            "'why' which you compared and what it loses (ENGLISH_CRAFT step 3c–3d: a phrase precedes a "
                            "formation only when short and exact)")
        if w.get("found_by") == "remembered" and c.get("class") not in CLOSED:
            found = [x["word"] for x in c.get("candidates") or [] if x.get("found_by") != "remembered"]
            if found and not any(re.search(rf"\b{re.escape(x.lower())}\b", (w.get("why") or "").lower()) for x in found):
                errs.append(f"{tag}: '{text}' is a remembered word; 'why' must name the retrieved candidate it beats "
                            f"(one of {found[:6]}) and say why (step 2: English is found by meaning)")
    errs += line_errors(out, card)
    errs += slot_errors(out, card)
    for loc, line in (out.get("lines") or {}).items():
        if "\n" in line.strip():
            errs.append(f"{loc}: one line per verse; a second reading is one `alternative`, never extra lines")
    for w in out.get("words", []):
        if "\n" in (w.get("english") or "").strip():
            errs.append(f"{w.get('locus')} word {w.get('i')}: one English rendering per word and line, not several")
    alt = out.get("alternative")
    if alt and "lines" in out:
        for loc, line in (alt.get("lines") or {}).items():
            if same_line(line, (out.get("lines") or {}).get(loc, "")):
                errs.append(f"{loc}: the second line is the first line again; one line holds both readings (§6.5): "
                            "drop it, or give the wording that differs")
    if alt and "lines" in out:  # the second line is checked by every rule the first is (§6.5)
        over = {(w.get("locus"), w.get("i")): w for w in alt.get("words") or []}
        alt_out = {"lines": alt.get("lines") or {}, "slotted": alt.get("slotted") or {},
                   "words": [over.get((w.get("locus"), w.get("i")), w) for w in out.get("words", [])]}
        errs += [f"second line: {e}" for e in check_unit(alt_out, card)]
    return errs


_LT = None
LT_IGNORE = {"UPPERCASE_SENTENCE_START", "MORFOLOGIK_RULE_EN_US", "EN_QUOTES", "DASH_RULE", "WHITESPACE_RULE",
             "COMMA_PARENTHESIS_WHITESPACE", "EN_UNPAIRED_QUOTES", "EN_UNPAIRED_BRACKETS", "PUNCTUATION_PARAGRAPH_END"}


def grammar(line: str) -> list[str]:
    """LanguageTool (local) grammar findings for an English line; spelling (Sanskrit words) ignored."""
    global _LT
    import language_tool_python  # a missing grammar checker raises (preflight() reports it before the run)
    with _LOOKUP:
        if _LT is None:
            os.environ.setdefault("JAVA_HOME", "/opt/homebrew/opt/openjdk@21")
            _LT = language_tool_python.LanguageTool("en-US")
        ms = _LT.check(line)
    return [f"{m.rule_id}: {m.message} — '{line[m.offset:m.offset + m.error_length]}'" for m in ms if m.rule_id not in LT_IGNORE]


def measured(out: dict) -> dict:
    """The line pass, measured by code, for the reviewer (ENGLISH_CRAFT L1–L9)."""
    import english_bench as B
    res = {}
    import line_score
    for loc, line in (out.get("lines") or {}).items():
        m = B.line_metrics(line)
        m["grammar"] = grammar(line)
        sc = line_score.score(line, None, (out.get("_repeats") or {}).get(loc))
        m["line_score"] = {"total": round(sc["total"], 3), "flags": sc["flags"]}
        res[loc] = m
    return res


def repeats(out: dict, card: dict) -> dict[str, list[list[str]]]:
    """Per verse, the English of words that share a Sanskrit root: they should echo (line pass L4)."""
    by: dict = {}
    eng = {(w.get("locus"), w.get("i")): w.get("english") for w in out.get("words", [])}
    for v in card["verses"]:
        for w in v["words"]:
            r = (w.get("root") or "").split(" ")[0]
            if r and eng.get((v["locus"], w["i"])):
                by.setdefault(v["locus"], {}).setdefault(r, []).append(eng[(v["locus"], w["i"])])
    return {loc: [g for g in roots.values() if len(g) > 1] for loc, roots in by.items()}


def version_of(out: dict, v: dict) -> dict:
    """A full answer from a translator's alternative version: its lines, slotted lines and the words it
    renders differently; every other word as in the main answer."""
    over = {(w.get("locus"), w.get("i")): w for w in v.get("words") or []}
    return {**{k: x for k, x in out.items() if k != "versions"}, "lines": v.get("lines") or {}, "slotted": v.get("slotted") or {},
            "words": [over.get((w.get("locus"), w.get("i")), w) for w in out.get("words", [])]}


def choose_versions(out: dict, card: dict, keep: int = 2) -> list[tuple[dict, list[str], float]]:
    """The translator's main answer and its alternative versions, each checked by code and scored for
    sound (line_score); the best `keep`, fewest code errors first, then highest score."""
    import line_score
    rows = []
    for cand in [out] + [version_of(out, v) for v in out.get("versions") or []]:
        cand = {k: x for k, x in cand.items() if k != "versions"}
        reps = repeats(cand, card)
        errs = check_unit(cand, card)
        sc = [line_score.score(l, None, reps.get(loc))["total"] for loc, l in (cand.get("lines") or {}).items()]
        rows.append((cand, errs, sum(sc) / max(1, len(sc))))
    rows.sort(key=lambda r: (len(r[1]), -r[2]))
    return rows[:keep]


INTERROGATIVE = re.compile(r"\b(kim|ke|kā|kaḥ|ko|kau|kva|katham|kasmāt|kena|kasya|kutaḥ|kutas|kadā|kiyat)\b")


TRACE_FREE = {"after", "before", "while", "upon", "once",  # the absolutive's and participles' time relation (3.4.21 pūrvakāle)
              "and", "or", "nor", "as", "than", "above", "beyond", "then", "so", "too", "also", "not", "no", "one", "ones", "whose", "whom", "his",
              "her", "them", "they", "him", "this", "these", "those", "what", "being", "having", "made", "been"}


def trace_errors(tag: str, text: str, c: dict, w: dict) -> list[str]:
    """Every content word of a word's English must be traceable: one of its English candidates (found in
    the dictionaries or remembered and defined), a word of its literal meaning, a standing decision,
    a fixed rendering, or the Sanskrit kept. A word from none of these is a commentator's reading or an
    invention put into the line (§7.2–§7.3)."""
    if c.get("class") in CLOSED or w.get("kind") == "e":
        return []
    sources = [x["word"] for x in c.get("candidates") or []] + [c.get("literal") or "", c.get("FIXED") or ""]
    sources += [e for r in c.get("standing") or [] for e in (r.get("english") or []) + [r.get("keep") or ""]]
    sources += [m.get("english") or "" for m in w.get("parts") or []]
    sources += [x.get("form") or "" for x in c.get("constructions") or []]
    sources += [x for sn in c.get("senses") or [] for x in [sn.get("words") or "", *(sn.get("heads") or [])]]
    if not (c.get("candidates") or c.get("literal") or c.get("standing") or c.get("constructions")):
        return []
    pool = " ".join(sources)
    bad = [t for t in tokens(text) if t not in EN_FUNCTION and t not in TRACE_FREE
           and not re.search(r"[āīūṛṝḷṅñṭḍṇśṣḥṃ]", t)
           and not all(renders(pool, x) for x in t.split("-") if x and x not in EN_FUNCTION)]  # a formation: by its parts
    return [f"{tag}: {bad} in '{text}' come from neither its English candidates nor its literal meaning — "
            "a commentator's reading or an addition (§7.2–§7.3)"] if bad else []


SLOT_IN = re.compile(r"\{([\d,\s]+):([^{}]*)\}")


def slot_errors(out: dict, card: dict) -> list[str]:
    """The slotted line places each word's English: with the slots removed it is the line; every word with
    an English rendering has a slot holding exactly that rendering (its position in the line)."""
    slotted = out.get("slotted")
    if slotted is None:
        return ["no slotted lines: write each word's English in the line as {i:english} (its position)"]
    errs = []
    for loc, line in (out.get("lines") or {}).items():
        sl = slotted.get(loc)
        if sl is None:
            errs.append(f"{loc}: no slotted line")
            continue
        if re.sub(r"\s+", " ", SLOT_IN.sub(r"\2", sl)).strip() != re.sub(r"\s+", " ", line).strip():
            errs.append(f"{loc}: the slotted line without its slots is not the line")
        held: dict = {}
        for ids, text in SLOT_IN.findall(sl):
            for i in re.findall(r"\d+", ids):
                held.setdefault(int(i), []).append(text.strip())
        for w in out.get("words", []):
            if w.get("locus") != loc or not (w.get("english") or "").strip():
                continue
            got = held.get(w.get("i"))
            if not got:
                errs.append(f"{loc} word {w.get('i')}: '{w['english']}' has no slot in the slotted line")
            elif w["english"].strip() not in got and " ".join(got) != w["english"].strip():
                errs.append(f"{loc} word {w.get('i')}: its slot holds {got}, not its English '{w['english']}'")
    return errs


def line_errors(out: dict, card: dict) -> list[str]:
    """Mechanical rules of the standard and the line pass: §7.8 no question without an interrogative;
    L7 one dash; L3 no 'of'-chain; L5-limit one formation per line; §7.16 hybrid compounds, bare
    'whatsoever'."""
    errs = []
    iast = {v["locus"]: v.get("iast") or "" for v in card["verses"]}
    for loc, line in (out.get("lines") or {}).items():
        if "?" in line and not INTERROGATIVE.search(iast.get(loc, "")):
            errs.append(f"{loc}: a question mark needs an interrogative in the Sanskrit (§7.8)")
        if line.rstrip().rstrip("—").count("—") > 1:
            errs.append(f"{loc}: more than one dash (line pass L7)")
        if re.search(r"\bof\b(\W+\w+){1,3}\W+of\b(\W+\w+){1,3}\W+of\b", line):
            errs.append(f"{loc}: an 'of'-chain of three (line pass L3)")
        if re.search(r"(?<!any)(?<!anything )\bwhatsoever\b", line) and not re.search(r"\b(any\w*|no\w*|what\w*)\s+whatsoever", line):
            errs.append(f"{loc}: bare 'whatsoever' (§7.16)")
        for t in re.findall(r"\b[\w’']+(?:-[\w’']+)+\b", line):
            parts = t.split("-")
            if any(re.search(r"[āīūṛṝḷṅñṭḍṇśṣḥṃ]", x) for x in parts) and not all(re.search(r"[āīūṛṝḷṅñṭḍṇśṣḥṃ]", x) for x in parts):
                errs.append(f"{loc}: Sanskrit–English hybrid compound '{t}' (§7.16)")
        n = sum(1 for w in out.get("words", []) if w.get("locus") == loc and w.get("kind") == "d")
        if n > 1:
            errs.append(f"{loc}: {n} formations in one line; at most one (step 3d.8)")
        errs += [f"{loc}: grammar — {g}" for g in grammar(line)]
    return errs


# ---------------------------------------------------------------- stage 2
def translate_unit(unit: list[str], cons: dict, pos: dict, ents: dict, outdir: Path, fixed: dict | None = None) -> dict:
    try:
        return _translate_unit(unit, cons, pos, ents, outdir, fixed)
    except Exception as e:  # one unit's failure is recorded; the run continues
        import traceback
        rec = {"unit": unit, "calls": [], "rounds": [], "output": None, "card": {"verses": []},
               "code_errors": [f"pipeline failure: {e!r}"], "review": [], "trace": traceback.format_exc()}
        (outdir / f"{'-'.join(unit)}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        return rec


def same_line(a: str, b: str) -> bool:
    """The same English line: the same words in the same order, case and punctuation aside. Word order and
    function words carry relation forks in English ('my supreme light' / 'that supreme light … is mine'),
    so a second line differing only in them is a different reading, never a duplicate."""
    w = lambda t: re.findall(r"[a-zāīūṛṝḷṅñṭḍṇśṣṃḥ'’-]+", (t or "").lower())
    return bool(w(a)) and w(a) == w(b)


def drop_alternative(out: dict | None, card: dict, final: bool = False) -> tuple[dict | None, list[dict]]:
    """Exact work done by code, not asked of the model (§6.5): a second line identical to the first
    (same_line) is removed for that verse; at the last round, a second line still failing the code
    checks is removed whole (the first line stands; the fork stays on the record and the decision sheet).
    Returns the answer and what was removed."""
    alt = (out or {}).get("alternative")
    if not alt or "lines" not in out:
        return out, []
    lines = dict(alt.get("lines") or {})
    dropped = [{"locus": loc, "line": l, "why": "identical to the first line"}
               for loc, l in lines.items() if same_line(l, (out.get("lines") or {}).get(loc, ""))]
    for d in dropped:
        lines.pop(d["locus"])
    out = {**out, "alternative": {**alt, "lines": lines}} if lines else {k: v for k, v in out.items() if k != "alternative"}
    if final and out.get("alternative"):
        bad = [e for e in check_unit(out, card) if e.startswith("second line: ")]
        if bad:
            dropped += [{"locus": loc, "line": l, "why": "; ".join(bad)} for loc, l in lines.items()]
            out = {k: v for k, v in out.items() if k != "alternative"}
    if dropped:
        for d in dropped:
            d["fork"] = alt.get("fork")
    return out, dropped


def _rounds(rec: dict, card: dict, roots: dict, here: dict, out: dict | None, seeded: bool = False,
            remean=None) -> dict:
    """Choose among the translator's versions (first round), then review → revise, at most MAX_REVISIONS
    times; appends to rec["rounds"]. Second lines code can settle are settled by code (drop_alternative).
    A finding of kind "sense" (the literal meaning contradicts the card's texts) goes back to step 1 once,
    through remean(findings) -> (card, roots, here) | None, before the revision. Returns the card in force."""
    prior = None
    first_rv = None
    remeant = False
    for rnd in range(MAX_REVISIONS + 1):
        if rnd == 0 and out and out.get("versions"):
            ranked = choose_versions(out, card)
            rec["versions"] = [{"answer": a, "code_errors": e, "line_score": round(sc, 3)} for a, e, sc in ranked]
            if len(ranked) > 1:  # the reviewer chooses between the two best, sense first, then sound
                vs = {"A": ranked[0][0], "B": ranked[1][0]}
                rv, st = call("review", {**card, "SANSKRIT_MEANING": roots, "COMMENTATORS_HERE": here, "VERSIONS": vs,
                                         "MEASURED": {k: measured({**a, "_repeats": repeats(a, card)}) for k, a in vs.items()},
                                         "CODE_ERRORS": {"A": ranked[0][1], "B": ranked[1][1]}})
                rec["calls"].append(st)
                pick = (rv or {}).get("choice") if (rv or {}).get("choice") in ("A", "B") else "A"
                out = vs[pick]
                rec["chosen_version"] = pick
                first_rv = rv  # its findings are the review of the chosen version
            else:
                out = ranked[0][0]
        out, dropped = drop_alternative(out, card)
        rec.setdefault("dropped_alternatives", []).extend(dropped)
        errs = check_unit(out, card)
        extra = "" if prior is None else ("\n\nRE-REVIEW. The answer was revised after these findings: "
                                          + json.dumps(prior["review"], ensure_ascii=False)
                                          + "\nReport any that are not fixed, and any new error.")
        if first_rv is not None:
            rv, first_rv = first_rv, None
        else:
            rv, st = call("review", {**card, "SANSKRIT_MEANING": roots, "COMMENTATORS_HERE": here, "ANSWER": out,
                                     "MEASURED": measured({**(out or {}), "_repeats": repeats(out or {}, card)})}, extra)
            rec["calls"].append(st)
        allf = [f for f in (rv or {}).get("findings", []) if f.get("kind")]
        findings = [f for f in allf if f.get("severity") in ("S1", "S2")]  # S3 is taste: recorded, not forced
        if rnd == MAX_REVISIONS:  # last round: a second line still failing the checks goes; the first stands
            out, dropped = drop_alternative(out, card, final=True)
            if dropped:
                rec["dropped_alternatives"].extend(dropped)
                errs = check_unit(out, card)
                findings = [f for f in findings if "second line" not in (f.get("quote", "") + f.get("says", "")).lower()]
        rec["rounds"].append({"answer": out, "code_errors": errs, "review": findings, "taste": [f for f in allf if f not in findings]})
        if (not errs and not findings) or rnd == MAX_REVISIONS:
            break
        sense = [f for f in findings if f.get("kind") == "sense"]
        if sense and remean and not remeant:  # the literal itself is disputed: step 1 decides it, once
            remeant = True
            new = remean(sense)
            if new:
                card, roots, here = new
                errs = check_unit(out, card)
        prior = {"code": errs, "review": findings}
        extra = ("\n\nREVISION. Your previous answer is PREVIOUS. Code found the ERRORS (each must be fixed) and a "
                 "reviewer the FINDINGS (adopt each unless it breaks the standard; list declined ones with a reason in "
                 "\"declined\"). Return the full JSON again.\nPREVIOUS: " + json.dumps(out, ensure_ascii=False)
                 + "\nERRORS: " + json.dumps(errs, ensure_ascii=False) + "\nFINDINGS: " + json.dumps(findings, ensure_ascii=False))
        out2, st = call("translate", card, extra)
        rec["calls"].append(st)
        out = out2 or out
    return card


def revise_unit(path: Path, findings: list[dict], source: str) -> dict:
    """One revision of a finished unit against outside findings (the blind check), then the usual review
    loop. The translator decides each finding on the Sanskrit: adopt when its basis holds, else decline
    with the reason in "declined"."""
    rec = json.loads(path.read_text(encoding="utf-8"))
    card, out = rec["card"], rec.get("output") or {}
    senses = {(w.get("locus"), w.get("i")): w for w in (rec.get("meaning") or {}).get("words", [])}
    here = {f"{k[0]}:{k[1]}": v.get("here") for k, v in senses.items() if v.get("here")}
    roots = {f"{v['locus']}:{w['i']}": sanskrit_summary(w["sanskrit"]) for v in (rec.get("meaning_card") or {}).get("verses", [])
             for w in v["words"] if sanskrit_summary(w.get("sanskrit") or {})}
    extra = ("\n\nREVISION. Your answer PREVIOUS is final as far as our own checks go. " + source + " raised the FINDINGS. "
             "Decide each on the Sanskrit (the card's grammar and lexical evidence), never because another translation "
             "says so: adopt it when its basis holds; otherwise keep yours and list it in \"declined\" with the reason. "
             "Return the full JSON again.\nPREVIOUS: " + json.dumps(out, ensure_ascii=False)
             + "\nERRORS: " + json.dumps(check_unit(out, card), ensure_ascii=False)
             + "\nFINDINGS: " + json.dumps(findings, ensure_ascii=False))
    out2, st = call("translate", card, extra)
    rec["calls"].append(st)
    rec.setdefault("outside_findings", []).append({"source": source, "findings": findings})
    rec["rounds"] = rec.get("rounds") or []
    rec.setdefault("dropped_alternatives", [])
    _rounds(rec, card, roots, here, {k: x for k, x in (out2 or out).items() if k != "versions"})
    last = rec["rounds"][-1]
    rec.update({"output": last["answer"], "code_errors": last["code_errors"], "review": last["review"]})
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def blind(run: str, jobs: int) -> dict:
    """The blind check (blindcheck.py, standard §9) after translation and consistency: published translations,
    privately, for mistranslations, missed construals and better English. Grammatical findings go back to the
    parse (reparse); the rest to one revision of the unit; better words the pipeline never offered are logged
    by blindcheck.py as pipeline gaps."""
    import blindcheck as BC
    summary = BC.blindcheck(run, jobs)
    revs = BC.revisions(run)
    d = RUNS / run / "translate"
    to_parse = {u: [f for f in fs if f.get("kind") == "parse"] for u, fs in revs.items()}
    for u, fs in to_parse.items():  # parse findings join the unit's review so reparse() sends them back
        if fs:
            p = d / f"{u}.json"
            rec = json.loads(p.read_text(encoding="utf-8"))
            rec["review"] = (rec.get("review") or []) + fs
            p.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    other = {u: [f for f in fs if f.get("kind") != "parse"] for u, fs in revs.items()}
    other = {u: fs for u, fs in other.items() if fs}
    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(lambda u: revise_unit(d / f"{u}.json", other[u], "A blind comparison with published translations"),
                    other))
    rp = reparse(run, jobs) if any(to_parse.values()) else {}
    return {"blindcheck": summary, "units_revised": len(other), "sent_to_parse": {u: len(f) for u, f in to_parse.items() if f},
            "reparse": rp}


def _translate_unit(unit: list[str], cons: dict, pos: dict, ents: dict, outdir: Path, fixed: dict | None = None) -> dict:
    scard = unit_card(unit, cons, pos, ents, fixed)
    rec = {"unit": unit, "calls": [], "rounds": []}
    prev = outdir / f"{'-'.join(unit)}.json"
    m = json.loads(prev.read_text()).get("meaning") if (fixed and prev.exists()) else None
    if m is None:
        m, st = call("meaning", meaning_view(scard))  # step 1: Sanskrit sources only, in the owner's order
        rec["calls"].append(st)
        merrs = meaning_errors(m, scard)
        if merrs:  # one correction round: every content word meant, and meant from the texts
            m2, st = call("meaning", meaning_view(scard), "\n\nCORRECTION. Code found these errors in your answer "
                          "PREVIOUS; fix each and return the full JSON again.\nPREVIOUS: " + json.dumps(m, ensure_ascii=False)
                          + "\nERRORS: " + json.dumps(merrs, ensure_ascii=False))
            rec["calls"].append(st)
            m = m2 or m
        rec["meaning_errors"] = meaning_errors(m, scard)
    senses = {(w.get("locus"), w.get("i")): w for w in (m or {}).get("words", [])}
    card = translate_card(scard, senses)  # step 2: English found and defined by code
    here = {f"{k[0]}:{k[1]}": v.get("here") for k, v in senses.items() if v.get("here")}
    roots = {f"{v['locus']}:{w['i']}": sanskrit_summary(w["sanskrit"]) for v in scard["verses"] for w in v["words"]
             if sanskrit_summary(w.get("sanskrit") or {})}
    rec["coverage_errors"] = [e for v in scard["verses"] for w in v["words"] for e in (w.get("sanskrit") or {}).get("coverage_errors", [])]
    rec["meaning"] = m
    rec["meaning_card"] = meaning_view(scard)  # exactly what the meaning call was given
    out, st = call("translate", card)  # steps 3–6 and the line pass, with alternative versions
    rec["calls"].append(st)

    def remean(findings: list[dict]):
        """Step 1 again for disputed literal meanings: the meaning call decides each finding on the card's
        texts; kept only if code finds no more errors in it than before."""
        nonlocal m
        m2, st = call("meaning", meaning_view(scard), "\n\nREVISION OF STEP 1. A reviewer disputes these literal "
                      "meanings against the texts on the card (FINDINGS). Decide each on the card's evidence in the "
                      "order M1–M5: adopt the finding when the texts give that sense; otherwise keep yours and give "
                      "the reason in \"declined\". Return the full JSON again.\nPREVIOUS: " + json.dumps(m, ensure_ascii=False)
                      + "\nFINDINGS: " + json.dumps(findings, ensure_ascii=False))
        rec["calls"].append(st)
        rec.setdefault("meaning_revisions", []).append({"findings": findings, "declined": (m2 or {}).get("declined")})
        if not m2 or len(meaning_errors(m2, scard)) > len(meaning_errors(m, scard)):
            return None
        m = m2
        rec["meaning"], rec["meaning_errors"] = m, meaning_errors(m, scard)
        sn = {(w.get("locus"), w.get("i")): w for w in m.get("words", [])}
        return (translate_card(scard, sn), roots,
                {f"{k[0]}:{k[1]}": v.get("here") for k, v in sn.items() if v.get("here")})

    card = _rounds(rec, card, roots, here, out, remean=remean)
    last = rec["rounds"][-1]
    rec.update({"card": card, "output": last["answer"], "code_errors": last["code_errors"], "review": last["review"]})
    (outdir / f"{'-'.join(unit)}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


# ---------------------------------------------------------------- stage 3
CLOSED = {"pronoun", "particle"}
NEGATIVE = {"a", "an", "na", "nañ", "nis", "nir", "niḥ", "vi", "dus", "dur"}


def renderings(recs: list[dict]) -> dict:
    """lemma -> [(locus, english, means, line)] over content words and compound members."""
    by: dict = {}
    for r in recs:
        lines = (r.get("output") or {}).get("lines") or {}
        cw = {(v["locus"], w["i"]): w for v in r["card"]["verses"] for w in v["words"]}
        lit = {(x.get("locus"), x.get("i")): x for x in ((r.get("meaning") or {}).get("words") or [])}
        for w in (r.get("output") or {}).get("words", []):
            c = cw.get((w.get("locus"), w.get("i")))
            if not c or c.get("class") in CLOSED or not w.get("english"):
                continue
            if not [t for t in tokens(w["english"]) if t not in EN_FUNCTION]:
                continue  # a copula or auxiliary rendering ('am', 'is') is grammar, not a term
            item = {"lemma": c["lemma"], "root": (c.get("root") or "").split(" ")[0] or None, "locus": w["locus"],
                    "english": w["english"], "literal": (lit.get((w["locus"], w["i"])) or {}).get("literal"),
                    "line": lines.get(w["locus"])}
            sandhi = (c.get("compound") or {}).get("type") == "two words joined by sandhi"
            if not sandhi:  # a sandhi-joined token is checked through its two words
                by.setdefault(c["lemma"], []).append({**item, "whole_compound": bool(c.get("compound"))})
            if w.get("kind") == "e":
                continue  # a word kept in Sanskrit is one term; its members are not rendered
            mems = (c.get("compound") or {}).get("members") or []
            negative = bool(mems) and (mems[0].get("stem") or "").strip("-") in NEGATIVE
            content_members = set() if negative else {m.get("stem") for m in mems  # a nañ compound is one unit
                                                      if m.get("class") not in CLOSED and m.get("stem") not in NEGATIVE}
            for m in w.get("parts") or []:  # content members of compounds are checked too (duḥkha in sukhaduḥkha)
                if m.get("stem") in content_members and m.get("english") and [t for t in tokens(m["english"]) if t not in EN_FUNCTION]:
                    by.setdefault(m["stem"], []).append({**item, "lemma": m["stem"], "english": m["english"],
                                                         "in_compound": w["english"], "of": c["lemma"]})
    return by


CASE_WORDS = {"than", "above", "comparison", "through", "in", "to", "of", "by", "from", "for", "with"}


def term_key(text: str) -> str:
    """The rendering as a term: content-word stems, without case prepositions and grammatical words."""
    return " ".join(sorted({en_stem(t) for t in tokens(text) if t not in EN_FUNCTION and t not in CASE_WORDS
                            and t not in TRACE_FREE}))


def same(a: str, b: str) -> bool:
    ka, kb = term_key(a), term_key(b)
    return bool(ka) and (ka == kb or (renders(a, b) and renders(b, a)))


def conflicts(by: dict) -> dict:
    """Groups to decide: a lemma rendered two ways (by English stem), and two lemmas rendered by the same
    English (§7.6), merged into connected groups keyed by their lemmas."""
    groups: list[set] = []

    def join(lemmas: set):
        hit = [g for g in groups if g & lemmas]
        for g in hit:
            groups.remove(g)
            lemmas |= g
        groups.append(lemmas)
    for lemma, items in by.items():
        forms: list[str] = []
        for it in items:
            if not any(same(f, it["english"]) for f in forms):
                forms.append(it["english"])
        if len(forms) > 1:
            join({lemma})
    owner: dict = {}
    for lemma, items in by.items():
        for it in items:
            if it.get("whole_compound"):
                continue  # a compound shares its members' English by design; members are checked themselves
            key = term_key(it["english"])
            if key:
                owner.setdefault(key, {})[lemma] = it.get("root")
    for key, lr in owner.items():
        lemmas = set(lr)
        roots = {r for r in lr.values() if r}
        if len(lemmas) > 1 and len(roots) == 1 and all(lr.values()):
            continue  # one root: words of a family share English by design (the root echo)
        if len(lemmas) > 1 and not any(term_rows(l) and term_rows(m) and {r["term"].split(".")[0] for r in term_rows(l)} & {r["term"].split(".")[0] for r in term_rows(m)}
                                       for l in lemmas for m in lemmas if l != m):
            join(set(lemmas))
    changed = True
    while changed:  # a member's group and its compound's group are decided together (veda with vedavid)
        changed = False
        for g in list(groups):
            parents = {it.get("of") for l in g for it in by[l] if it.get("of")}
            other = next((h for h in groups if h is not g and (h & parents or any(it.get("of") in g for l in h for it in by[l]))), None)
            if other is not None:
                groups.remove(g)
                groups.remove(other)
                groups.append(g | other)
                changed = True
                break
    return {" + ".join(sorted(g)): [it for l in sorted(g) for it in by[l]] for g in groups}


def compliance(recs: list[dict], decisions: dict) -> dict:
    """How many decided placements now use the decided English, and which do not."""
    fixed = {(r.get("lemma") or k, loc): r["english"] for k, rs in decisions.items() for r in rs for loc in r.get("loci") or []}
    total, bad = 0, []
    for lemma, items in renderings(recs).items():
        for it in items:
            f = fixed.get((lemma, it["locus"]))
            if f is None:
                continue
            total += 1
            if not (renders(it["english"], f) or keeps(it["english"], f) or same(it["english"], f)):
                bad.append(f"{lemma} {it['locus']}: '{it['english']}' (decided '{f}')")
    return {"decided_placements": total, "compliant": total - len(bad), "not_compliant": bad}


# ---------------------------------------------------------------- owner sheet
SHEET_KINDS = {"d": "formation", "e": "Sanskrit kept"}


def sheet_rows(recs: list[dict], decisions: dict | None = None) -> list[dict]:
    """What the owner rules on: formations (kind d), Sanskrit kept (kind e), losses (carried false), seed
    decisions challenged, second lines, and the consistency decisions."""
    rows = []
    for r in recs:
        lit = {(x.get("locus"), x.get("i")): x for x in ((r.get("meaning") or {}).get("words") or [])}
        out = r.get("output") or {}
        for w in out.get("words", []):
            why = []
            if w.get("kind") in SHEET_KINDS:
                why.append(SHEET_KINDS[w["kind"]] + (f" (models: {', '.join(w.get('models') or [])})" if w["kind"] == "d" else ""))
            if w.get("carried") is False:
                why.append(f"loses: {w.get('lost')}")
            if (w.get("challenge") or "").strip():
                why.append(f"challenges the seed decision: {w['challenge']}")
            if why:
                rows.append({"locus": w.get("locus"), "i": w.get("i"), "english": w.get("english"),
                             "literal": (lit.get((w.get("locus"), w.get("i"))) or {}).get("literal") or "",
                             "issue": "; ".join(why), "why": w.get("why") or ""})
        alt = out.get("alternative")
        if alt:
            for loc, line in (alt.get("lines") or {}).items():
                rows.append({"locus": loc, "i": None, "english": line, "literal": "", "issue": f"second line ({alt.get('fork')})",
                             "why": ""})
        for d in r.get("dropped_alternatives") or []:   # a reading with its own English that failed the checks
            if d["why"] != "identical to the first line":
                rows.append({"locus": d["locus"], "i": None, "english": d["line"], "literal": "",
                             "issue": f"second line dropped by code ({d.get('fork')})", "why": d["why"]})
    for lemma, d in (decisions or {}).items():
        rows.append({"locus": ", ".join(x["loci"][0] for x in d if x.get("loci")), "i": lemma,
                     "english": " / ".join(x["english"] for x in d), "literal": "", "issue": "consistency decision",
                     "why": "; ".join(x.get("why") or "" for x in d)})
    return rows


def sheet(run: str) -> Path:
    d = RUNS / run / "translate"
    recs = [json.loads(f.read_text()) for f in sorted(d.glob("*.json")) if not f.name.startswith("_")]
    cons = d / "_consistency.json"
    rows = sheet_rows(recs, json.loads(cons.read_text()) if cons.exists() else None)
    cell = lambda x: str(x if x is not None else "").replace("|", "\\|").replace("\n", " ")  # noqa: E731
    out = RUNS / run / "DECISIONS.md"
    out.write_text("# Owner decision sheet\n\nFormations, Sanskrit kept, losses, challenged seed decisions, second lines and "
                   "consistency decisions. Rule on each row: keep, or give the word.\n\n"
                   "| locus | word | English | literal meaning | issue | why |\n|---|---|---|---|---|---|\n"
                   + "\n".join(f"| {cell(r['locus'])} | {cell(r['i'])} | **{cell(r['english'])}** | {cell(r['literal'])} | "
                                f"{cell(r['issue'])} | {cell(r['why'])} |" for r in rows) + "\n", encoding="utf-8")
    return out


# ---------------------------------------------------------------- CLI
def accepted_construals(run: str) -> tuple[list[dict], list[str]]:
    """The construals whose parse was accepted (construe/<locus>/record.json "accepted": true), and the
    loci left out (rejected, unreviewed or missing a record). A rejected parse is never translated."""
    cons, left = [], []
    for out in sorted((RUNS / run / "construe").glob("*/output.json")):
        rec = out.parent / "record.json"
        if rec.exists() and json.loads(rec.read_text(encoding="utf-8")).get("accepted"):
            cons.append(json.loads(out.read_text(encoding="utf-8")))
        else:
            left.append(out.parent.name)
    return cons, left


def load(run: str) -> tuple[dict, dict, dict, list[list[str]]]:
    cons, left = accepted_construals(run)
    if left:
        print(f"not translated (parse not accepted): {', '.join(left)}", file=sys.stderr)
    pos, ents = lemma_map(cons)
    return {c["locus"]: c for c in cons}, pos, ents, C.units(cons)


def summary(recs: list[dict], t: float) -> dict:
    calls = [c for r in recs for c in r["calls"]]
    return {"units": len(recs), "wall_s": round(time.time() - t), "calls": len(calls),
            "output_tokens": sum(c["output_tokens"] for c in calls), "commands_run": sum(c["commands"] for c in calls),
            "rounds": {"-".join(r["unit"]): len(r["rounds"]) for r in recs},
            "code_errors_left": {"-".join(r["unit"]): r["code_errors"] for r in recs if r["code_errors"]},
            "review_left": {"-".join(r["unit"]): r["review"] for r in recs if r["review"]}}


def parse_findings(run: str) -> dict[str, list[dict]]:
    """locus -> the translation reviewer's open S1/S2 findings of kind "parse" (last round)."""
    out: dict = {}
    for f in sorted((RUNS / run / "translate").glob("*.json")):
        if f.name.startswith("_"):
            continue
        r = json.loads(f.read_text())
        for x in r.get("review") or []:
            if x.get("kind") == "parse" and x.get("severity") in ("S1", "S2"):
                loc = re.match(r"\d+\.\d+", str(x.get("locus") or "")) or None
                for unit_loc in ([loc.group(0)] if loc else r["unit"]):
                    out.setdefault(unit_loc, []).append({"id": f"T{len(out.get(unit_loc, [])) + 1}", "severity": x["severity"],
                                                         "says": x.get("says"), "fix": x.get("fix"), "quote": x.get("quote"),
                                                         "from": "translation review"})
    return out


def reparse(run: str, jobs: int) -> dict:
    """Parse findings from the translation review go back to the parse; accepted re-parses are then
    re-translated (their units only)."""
    import drive
    found = parse_findings(run)
    with ThreadPoolExecutor(min(jobs, max(1, len(found)))) as ex:
        recs = dict(zip(found, ex.map(lambda loc: drive.reparse(RUNS / run / "construe" / loc, found[loc]), found)))
    accepted = [loc for loc, r in recs.items() if r.get("accepted")]
    cons, pos, ents, units = load(run)
    redo = [u for u in units if set(u) & set(accepted)]
    outdir = RUNS / run / "translate"
    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(lambda u: translate_unit(u, cons, pos, ents, outdir), redo))
    return {"verses_sent_back": sorted(found), "reparsed_accepted": sorted(accepted), "units_retranslated": len(redo)}


def consistency(runs: list[str], jobs: int) -> dict:
    """The consistency pass over one chapter's run or, given several runs, the whole book: conflicting
    groups across every run are decided once, and the units that break a decision are re-translated in
    their own run with the decision fixed."""
    loaded = {run: load(run) for run in runs}
    recs = []
    for run in runs:
        for f in sorted((RUNS / run / "translate").glob("*.json")):
            if not f.name.startswith("_"):
                recs.append({**json.loads(f.read_text()), "_run": run})
    conf = conflicts(renderings(recs))
    ents_all: dict = {}
    for run in runs:
        ents_all.update(loaded[run][2])

    def decide(item):
        key, places = item
        lemmas = key.split(" + ")
        card = {"words": [{"lemma": l, "sanskrit": sanskrit_summary(member_at(ents_all.get(l))),
                           "standing": term_rows(l)} for l in lemmas], "places": places}
        d, st = call("consistency", card)
        return key, (d or {}).get("renderings") or [], st
    with ThreadPoolExecutor(jobs) as ex:
        got = list(ex.map(decide, conf.items()))
    fixed, decisions = {}, {}
    for key, rs, _ in got:
        decisions[key] = rs
        for r in rs:
            for loc in r.get("loci") or []:
                fixed[(r.get("lemma") or key, loc)] = r["english"]
    for run in runs:
        (RUNS / run / "translate" / "_consistency.json").write_text(json.dumps(decisions, ensure_ascii=False, indent=1),
                                                                    encoding="utf-8")
    redo = []
    for r in recs:
        by = renderings([r])
        if any(not renders(it["english"], fixed[(lm, it["locus"])]) for lm, items in by.items() for it in items
               if (lm, it["locus"]) in fixed):
            redo.append((r["_run"], r["unit"]))
    t = time.time()

    def again(job):
        run, unit = job
        cons, pos, ents, _ = loaded[run]
        return translate_unit(unit, cons, pos, ents, RUNS / run / "translate", fixed)
    with ThreadPoolExecutor(jobs) as ex:
        recs2 = list(ex.map(again, redo))
    after = [json.loads(f.read_text()) for run in runs for f in (RUNS / run / "translate").glob("*.json")
             if not f.name.startswith("_")]
    return {"runs": runs, "lemmas_in_conflict": len(conf), "units_redone": len(redo), **summary(recs2, t),
            "decision_calls": len(got), **compliance(after, decisions)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["translate", "consistency", "sheet", "reparse", "blind"])
    ap.add_argument("--run", required=True, nargs="+", help="one run; consistency and sheet take several (the book)")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--jobs", type=int, default=24)
    ap.add_argument("--allow-partial-tools", action="store_true",
                    help="proceed when an English tool is missing or the index incomplete (recorded in the summary)")
    a = ap.parse_args()
    if a.stage == "sheet":
        for run in a.run:
            print(sheet(run))
        return 0
    if a.stage in ("translate", "reparse", "blind") and len(a.run) != 1:
        raise SystemExit(f"{a.stage} takes one run")
    if a.stage == "reparse":
        print(json.dumps(reparse(a.run[0], a.jobs), ensure_ascii=False))
        return 0
    if a.stage == "blind":
        print(json.dumps(blind(a.run[0], a.jobs), ensure_ascii=False, default=str)[:4000])
        return 0
    t = time.time()
    tools = preflight(a.allow_partial_tools)
    if a.stage == "translate":
        cons, pos, ents, units = load(a.run[0])
        outdir = RUNS / a.run[0] / "translate"
        outdir.mkdir(parents=True, exist_ok=True)
        todo = [u for u in units if not a.only or set(u) & set(a.only)]
        with ThreadPoolExecutor(a.jobs) as ex:
            recs = list(ex.map(lambda u: translate_unit(u, cons, pos, ents, outdir), todo))
        s = summary(recs, t)
    else:
        s = consistency(a.run, a.jobs)
        recs = []
    import english_bench as B
    s = {**s, "tools": tools, "ngram_failures": len(B.NGRAM_FAILURES),
         "coverage_errors": {"-".join(r["unit"]): r.get("coverage_errors") for r in recs if r.get("coverage_errors")},
         "meaning_errors_left": {"-".join(r["unit"]): r.get("meaning_errors") for r in recs if r.get("meaning_errors")}}
    for run in a.run:
        (RUNS / run / "translate" / f"_summary_{a.stage}.json").write_text(json.dumps(s, ensure_ascii=False, indent=1),
                                                                         encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
