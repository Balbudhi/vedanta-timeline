#!/usr/bin/env python3
"""The blind check (docs/SANSKRIT_TRANSLATION_STANDARD.md §9; §6.5 forks): AFTER our line exists, compare it
with published translations, privately, to find (a) a mistranslation or a missed admissible construal,
(b) better English for the same construal, and (c) when that better word was never offered by our
pipeline, a pipeline gap to fix.

    blindcheck(run, jobs, only=None) -> summary dict        (one model call per sentence unit)
    revisions(run) -> {unit: [review-loop finding]}         (S1 findings for translate_unit, no secondary text)

    python3 scripts/gita/translate/blindcheck.py --run ch15-v8 [--only 15.7 ...] [--jobs 8] [--reclassify]

Inputs per unit: the run's translate record (our final output, the meaning, the parse forks, each word's
candidates and constructions, the Sanskrit card), and up to six published translations of the unit's
verses from the private store `internal/gita_pipeline/secondaries/<chapter>.json` (the five gita/gita
translations under `verses`, and Sri Aurobindo's renderings compiled by A. Roy, split by verse number;
chapter 13 is left out of the Roy split because that book numbers the vulgate's 35 verses).

Model: one tool-free call through pipeline.call("blindcheck", card, §6.5 + §9 verbatim). Code then
validates every finding (kind, verdict, index, basis present and not a translator, `ours` in our line)
and classifies each better_word finding:
  "pipeline gap: judgement"   the word was offered to the translator (candidates, constructions, the
                              meaning step's own words, or a version the reviewer did not choose)
  "pipeline gap: retrieval"   not offered, but the English dictionaries admit it for this sense: the
                              candidate engine (english_select), given the word as a remembered word,
                              scores it above the threshold or at its recall floor; `stage` says whether
                              the engine never generated it, scored it below the threshold, or cut it
                              at the limit of six
  "not attested/rejected"     not in the dictionaries, or its dictionary senses do not fit this sense
  "standing decision: …"      our English follows an owner or seed term row (or the row forbids their
                              word), or the chapter's consistency rendering: an owner question, not a
                              pipeline gap (the class it would have is kept under `if_reopened`)
The classification uses the current english_select, not the one the run used. `--reclassify` re-runs all of
code's part on the stored model findings without a model call.

Integration: after `pipeline.py translate` (and consistency) of a run, call blindcheck(run, jobs); then
for each unit in revisions(run), re-run the unit's revision loop with these findings as review FINDINGS
(the same JSON form as review.md's S1 findings, plus "from": "blind check"). Kind "parse" findings reach
the parse through pipeline.parse_findings once they sit in a translate record's "review".

Privacy (§9 "Never republished", "Private store"): every output is written under
internal/gita_pipeline/run/RUN/blindcheck/, and `write_private` refuses a path git does not ignore.
`revisions` carries no secondary text: its findings state the Sanskrit basis and a fix in our own
words; a fix that contains a translator's word our card never offered is replaced by the basis.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pipeline as P  # noqa: E402

SECONDARIES = P.ROOT / "internal/gita_pipeline/secondaries"
MAX_SECONDARIES = 7
KINDS = ("mistranslation", "missed_construal", "better_word", "defended")
VERDICTS = ("ours stands", "revise ours", "add fork")
ERRORS = ("adds", "drops", "grammar", "choice")
GAP_JUDGEMENT, GAP_RETRIEVAL, GAP_NONE = "pipeline gap: judgement", "pipeline gap: retrieval", "not attested/rejected"
STANDING_OWNER, STANDING_SEED, STANDING_FIXED = ("standing decision: owner row", "standing decision: seed row",
                                                 "standing decision: consistency")
GRAMMATICAL_FORKS = set(P.check.GRAMMATICAL_FORKS)  # split, analysis, compound_type, relation, referent
FORK_KINDS = GRAMMATICAL_FORKS | {"sense", "doctrine"}
COMPUTED = ("problems", "gap", "standing")  # keys code adds to a model finding


# ---------------------------------------------------------------- privacy
def ignored(path: Path) -> bool:
    """git ignores `path` in the repository that holds it (symlinks resolved, so a worktree's
    internal/gita_pipeline link is checked in the repository it points into)."""
    p = Path(path).resolve()
    base = p
    while not base.exists():
        base = base.parent
    base = base if base.is_dir() else base.parent
    top = subprocess.run(["git", "-C", str(base), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode != 0:
        return False
    r = subprocess.run(["git", "-C", top.stdout.strip(), "check-ignore", "-q", str(p)], capture_output=True, text=True)
    return r.returncode == 0


def write_private(path: Path, data) -> Path:
    """Write JSON only to a git-ignored path (standard §9: confirm check-ignore before writing)."""
    if not ignored(path):
        raise SystemExit(f"blindcheck: refusing to write secondary-derived data to {path}: git does not ignore it")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


# ---------------------------------------------------------------- secondaries
_ROY_VERSE = re.compile(r"(?m)^[ \t]*(\d+)(?:-(\d+))?\.[ \t]")


def roy_split(text: str) -> dict[int, str]:
    """Roy's compilation numbers each rendering ("7. It is an eternal portion …", "3-4. The real form …");
    a range is given to each verse in it."""
    out: dict[int, str] = {}
    ms = list(_ROY_VERSE.finditer(text))
    for k, m in enumerate(ms):
        body = text[m.end():ms[k + 1].start() if k + 1 < len(ms) else len(text)]
        body = re.sub(r"\s+", " ", body.replace("\f", " ")).strip()
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        for v in range(a, b + 1):
            out.setdefault(v, body)
    return out


def secondaries(locus: str, store: Path | None = None) -> list[dict]:
    """Up to MAX_SECONDARIES published translations of one verse: [{"who", "text"}] (private)."""
    store = store or SECONDARIES
    ch, v = (int(x) for x in locus.split("."))
    f = store / f"{ch}.json"
    if not f.exists():
        return []
    d = json.loads(f.read_text(encoding="utf-8"))
    out = [{"who": x["author"], "text": x["text"].strip()} for x in (d.get("verses") or {}).get(locus, []) if x.get("text")]
    roy = (d.get("roy_aurobindo_1938") or {}).get("text")
    if roy and ch != 13:
        t = roy_split(roy).get(v)
        if t:
            out.append({"who": "Sri Aurobindo (compiled by A. Roy, 1938)", "text": t})
    return out[:MAX_SECONDARIES]


# ---------------------------------------------------------------- records
def unit_records(run: str, only: list[str] | None = None) -> list[dict]:
    """The run's finished translate records (output present), optionally only units touching `only`."""
    recs = []
    for f in sorted((P.RUNS / run / "translate").glob("*.json")):
        if f.name.startswith("_"):
            continue
        r = json.loads(f.read_text(encoding="utf-8"))
        if only and not set(r["unit"]) & set(only):
            continue
        recs.append(r)
    return recs


def unit_name(rec: dict) -> str:
    return "-".join(rec["unit"])


def _senses(rec: dict) -> dict:
    return {(w.get("locus"), w.get("i")): w for w in (rec.get("meaning") or {}).get("words", [])}


def _sanskrit(rec: dict) -> dict:
    return {(v["locus"], w["i"]): w.get("sanskrit") or {} for v in (rec.get("meaning_card") or {}).get("verses", [])
            for w in v["words"]}


def _ours(rec: dict) -> dict:
    return {(w.get("locus"), w.get("i")): w for w in (rec.get("output") or {}).get("words", [])}


def check_card(rec: dict, store: Path | None = None) -> dict:
    """The card for one unit: our final output, the meaning, the parse forks, what our pipeline offered,
    and the secondaries (private)."""
    out = rec.get("output") or {}
    senses, sk, ours = _senses(rec), _sanskrit(rec), _ours(rec)
    mverses = {v.get("locus"): v for v in (rec.get("meaning") or {}).get("verses", [])}
    alt = out.get("alternative") or {}
    verses = []
    for v in rec["card"]["verses"]:
        loc = v["locus"]
        words = []
        for w in v["words"]:
            sn = senses.get((loc, w["i"])) or {}
            o = ours.get((loc, w["i"])) or {}
            d = {k: w.get(k) for k in ("i", "form", "lemma", "class", "grammar", "relation", "depends_on", "root")
                 if w.get(k) is not None}
            if w.get("compound"):
                c = w["compound"]
                d["compound"] = {"type": c.get("type"), "analysis": c.get("analysis"),
                                 "members": [m.get("stem") for m in c.get("members") or []]}
            for k in ("literal", "analysis", "readings"):
                if sn.get(k):
                    d[k] = sn[k]
            s = P.sanskrit_summary(sk.get((loc, w["i"])) or {})
            if s:
                d["sanskrit"] = s
            d["ours"] = {k: o.get(k) for k in ("english", "kind", "parts", "carried", "lost") if o.get(k) is not None}
            rows = [{k: r.get(k) for k in ("term", "policy", "keep", "english", "forbidden", "seed", "member") if r.get(k)}
                    for r in w.get("standing") or []]
            if rows:
                d["standing"] = rows
            if w.get("FIXED"):
                d["FIXED"] = w["FIXED"]
            offered = {"candidates": [c["word"] for c in w.get("candidates") or []],
                       "constructions": [c.get("form") for c in w.get("constructions") or [] if c.get("form")]}
            offered = {k: x for k, x in offered.items() if x}
            if offered:
                d["offered"] = offered
            words.append(d)
        mv = mverses.get(loc) or {}
        verses.append({"locus": loc, "iast": v.get("iast"),
                       "ours": {"line": (out.get("lines") or {}).get(loc),
                                **({"second_line": (alt.get("lines") or {}).get(loc), "fork": alt.get("fork")}
                                   if (alt.get("lines") or {}).get(loc) else {})},
                       "sense": mv.get("sense"), "karaka_summary": mv.get("karaka_summary"),
                       "forks": v.get("forks") or [], "referents": v.get("referents") or [], "words": words})
    return {"unit": rec["unit"], "verses": verses,
            "SECONDARIES": {loc: secondaries(loc, store) for loc in rec["unit"]}}


def standard_text() -> str:
    """§6.5 and §9 of the standard, verbatim, appended to the prompt."""
    std = P.STANDARD.read_text(encoding="utf-8")
    return ("\n\n==== SANSKRIT_TRANSLATION_STANDARD.md §6.5 ====\n"
            + P._between(std, "### 6.5 Forks", "## 7. Faithful rendering")
            + "\n\n==== SANSKRIT_TRANSLATION_STANDARD.md §9 ====\n"
            + P._between(std, "## 9. Other translations", "## 10. Cross-reader"))


# ---------------------------------------------------------------- validation
def finding_problems(f: dict, card: dict) -> list[str]:
    """Code's checks on one model finding; a finding with problems is kept but never fed back."""
    probs = []
    if f.get("kind") not in KINDS:
        probs.append(f"kind {f.get('kind')!r} is not one of {KINDS}")
    if f.get("verdict") not in VERDICTS:
        probs.append(f"verdict {f.get('verdict')!r} is not one of {VERDICTS}")
    verses = {v["locus"]: v for v in card["verses"]}
    v = verses.get(str(f.get("locus")))
    if v is None:
        probs.append(f"locus {f.get('locus')!r} is not in the unit")
    i = f.get("i")
    if i is not None and (v is None or not any(w["i"] == i for w in v["words"])):
        probs.append(f"word index {i!r} is not in verse {f.get('locus')}")
    basis = (f.get("basis") or "").strip()
    if not basis:
        probs.append("no basis")
    who = [s["who"] for ss in card.get("SECONDARIES", {}).values() for s in ss]
    names = {n for w in who for n in re.findall(r"[A-Z][a-z]{3,}", w)} - {"Swami", "Shri", "Lord"}
    if any(n in basis for n in names):
        probs.append("basis names a translator")
    if f.get("kind") == "defended" and f.get("verdict") != "ours stands":
        probs.append("defended needs verdict 'ours stands'")
    if f.get("kind") == "mistranslation" and f.get("verdict") != "revise ours":
        probs.append("mistranslation needs verdict 'revise ours'")
    if f.get("fork_kind") is not None and f.get("fork_kind") not in FORK_KINDS:  # absent: treated as a sense (revision_of)
        probs.append(f"fork_kind {f.get('fork_kind')!r} is not one of {sorted(FORK_KINDS)}")
    if f.get("kind") == "better_word" and f.get("verdict") == "add fork":
        probs.append("better_word cannot add a fork")
    ours = (f.get("ours") or "").strip()
    if v is not None and ours:
        lines = " ".join(x for x in (v["ours"].get("line"), v["ours"].get("second_line")) if x)
        if ours.lower() not in lines.lower() and not P.renders(lines, ours):
            probs.append("ours is not in our line")
    return probs


# ---------------------------------------------------------------- gap classification
def _content(text: str) -> list[str]:
    return [t for t in P.tokens(text) if t not in P.EN_FUNCTION]


def same_word(offered: str, word: str) -> bool:
    """`offered` gives `word` in some form (eternal ~ eternally, relinquish ~ relinquishment: same English
    stem; no prefix tolerance, so portion ≠ portionless) and is not a much longer phrase that merely
    contains it."""
    if not offered or not word:
        return False
    a, b = _content(offered), _content(word)
    if not b:
        return offered.strip().lower() == word.strip().lower()
    return {P.en_stem(t) for t in b} <= {P.en_stem(t) for t in a} and len(a) <= len(b) + 1


def offered_sources(word: dict, sense: dict, member: str | None, versions: list[str]) -> dict[str, list[str]]:
    """What the pipeline put before the translator for this word: candidates and constructions (from the
    translate card), the meaning step's own words (literal, sense words, headwords, remembered; a
    member's when the finding is about one), and the word's English in versions the reviewer did not choose."""
    src = {"candidates": [c["word"] for c in word.get("candidates") or []],
           "constructions": [c.get("form") for c in word.get("constructions") or [] if c.get("form")]}
    sn = sense
    if member:
        sn = next((m for m in sense.get("members") or [] if (m.get("stem") or "").strip("-") == member.strip("-")), sense)
    own = [sn.get("literal") or ""] + list(sn.get("remembered") or [])
    for s in sn.get("senses") or []:
        own += [s.get("words") or ""] + list(s.get("heads") or [])
    src["meaning"] = [x for x in own if x]
    src["versions"] = [x for x in versions if x]
    return {k: x for k, x in src.items() if x}


def dictionary_test(headword: str, sense: dict, root: str | None) -> dict:
    """Do the English dictionaries admit `headword` for this sense? The candidate engine scores it as a
    remembered word (its recall floor included); a second run without it says whether it was generated
    and where it fell. Uses the real dictionaries and semantic index."""
    import english_select as E
    d = P.define(headword)
    if not d["attested"]:
        return {"in_dictionaries": False, "admitted": False}
    s = {"senses": sense.get("senses") or [], "image": sense.get("image"),
         "remembered": list(sense.get("remembered") or []), "search": sense.get("search") or ""}
    key = E._lemma_key(headword.lower())

    def find(rows):
        return next((r for r in rows if r["word"] == headword.lower() or E._lemma_key(r["word"]) == key), None)
    with P._SELECT:
        base = E.select(s, root, k=6, debug=True)
        inj = E.select({**s, "remembered": [headword, *s["remembered"]][:8]}, root, k=6, debug=True)
        shown = E.select(s, root, k=6)
    b, j = find(base), find(inj)
    admitted = bool(j) and (j["p"] >= E.THRESHOLD or bool(j.get("floor")))
    if b is None:
        stage = "not generated by any channel"
    elif find([{"word": x["word"].lower()} | {"p": 1} for x in shown]):
        stage = "offered by the current candidate engine (not by the one the run used)"
    elif b["p"] >= E.THRESHOLD or b.get("floor"):
        stage = "generated and passed, cut at the limit of six"
    else:
        stage = "generated, scored below the threshold"
    return {"in_dictionaries": True, "admitted": admitted, "stage": stage,
            "score_as_remembered": j and j["p"], "floor": bool(j and j.get("floor")),
            "score_as_found": b and b["p"], "threshold": E.THRESHOLD, "entries": d["entries"][:2], "loci": d["loci"][:2]}


def classify(f: dict, word: dict, sense: dict, root: str | None, versions: list[str], test=None) -> dict:
    """The gap class of one better_word finding (module docstring)."""
    hw = (f.get("headword") or "").strip() or " ".join(_content(f.get("theirs") or ""))
    if not hw:
        return {"class": GAP_NONE, "headword": None, "detail": "no word to test"}
    offered = offered_sources(word, sense, f.get("member"), versions)
    hits = {k: [x for x in xs if same_word(x, hw)] for k, xs in offered.items()}
    hits = {k: x for k, x in hits.items() if x}
    if hits:
        return {"class": GAP_JUDGEMENT, "headword": hw, "offered_in": hits,
                "detail": "offered to the translator, not chosen"}
    sn = sense
    if f.get("member"):
        sn = next((m for m in sense.get("members") or [] if (m.get("stem") or "").strip("-") == f["member"].strip("-")), sense)
    try:
        t = (test or dictionary_test)(hw, sn, root)
    except Exception as e:  # noqa: BLE001  a tool failure is recorded, never silently classified
        return {"class": "unclassified", "headword": hw, "detail": f"dictionary test failed: {e!r}"[:300]}
    if not t.get("in_dictionaries"):
        return {"class": GAP_NONE, "headword": hw, "detail": "not in the English dictionaries", "test": t}
    if t.get("admitted"):
        return {"class": GAP_RETRIEVAL, "headword": hw, "detail": t.get("stage"), "test": t}
    return {"class": GAP_NONE, "headword": hw, "detail": "its dictionary senses do not fit this sense", "test": t}


def _versions_of(rec: dict, loc: str, i) -> list[str]:
    """The word's English in the versions and the second line (not the chosen answer)."""
    out = []
    for v in (rec.get("versions") or []):
        for w in (v.get("answer") or {}).get("words") or []:
            if w.get("locus") == loc and w.get("i") == i and w.get("english"):
                out.append(w["english"])
    for w in ((rec.get("output") or {}).get("alternative") or {}).get("words") or []:
        if w.get("locus") == loc and w.get("i") == i and w.get("english"):
            out.append(w["english"])
    for v in ((rec.get("output") or {}).get("versions") or []):
        for w in v.get("words") or []:
            if w.get("locus") == loc and w.get("i") == i and w.get("english"):
                out.append(w["english"])
    chosen = (_ours(rec).get((loc, i)) or {}).get("english")
    return [x for x in dict.fromkeys(out) if x != chosen]


def standing_of(f: dict, word: dict) -> dict | None:
    """The decision a better_word finding runs against: an owner or seed term row that our English follows
    (its kept term or one of its renderings) or that forbids their word, or the chapter's consistency
    rendering (FIXED). Such a finding is an owner question, not a pipeline gap."""
    ours = f.get("ours") or ""
    hw = (f.get("headword") or "").strip() or " ".join(_content(f.get("theirs") or ""))
    for r in word.get("standing") or []:
        forbids = any(same_word(x, hw) or same_word(hw, x) for x in r.get("forbidden") or [] if hw)
        follows = (r.get("keep") and P.keeps(ours, r["keep"])) or any(P.renders(ours, e) for e in r.get("english") or [])
        if forbids or follows:
            return {"class": STANDING_SEED if r.get("seed") else STANDING_OWNER, "term": r.get("term"),
                    "policy": r.get("policy"), "forbids_theirs": forbids}
    if word.get("FIXED") and P.renders(ours, word["FIXED"]):
        return {"class": STANDING_FIXED, "fixed": word["FIXED"]}
    return None


def classify_unit(rec: dict, findings: list[dict], test=None) -> None:
    """Add `gap` to every valid better_word finding (in place); a finding against a standing decision gets
    `standing` too, and its `gap` class is that decision (the pipeline gap it would be is kept as `if_reopened`)."""
    words = {(v["locus"], w["i"]): w for v in rec["card"]["verses"] for w in v["words"]}
    senses = _senses(rec)
    for f in findings:
        if f.get("kind") != "better_word" or f.get("problems") or f.get("i") is None:
            continue
        key = (str(f["locus"]), f["i"])
        w = words.get(key) or {}
        root = (w.get("root") or "").split(" ")[0] or None
        g = classify(f, w, senses.get(key) or {}, root, _versions_of(rec, *key), test)
        st = standing_of(f, w)
        if st:
            f["standing"] = st
            g = {"class": st["class"], "headword": g.get("headword"), "if_reopened": g}
        f["gap"] = g


# ---------------------------------------------------------------- one unit, a run
def check_unit(rec: dict, outdir: Path, store: Path | None = None, test=None) -> dict:
    card = check_card(rec, store)
    res = {"unit": rec["unit"], "private": "blind check (standard §9): quotes published translations; never republish",
           "card": card, "calls": []}
    if not any(card["SECONDARIES"].values()):
        res.update({"error": "no secondaries for this unit", "findings": [], "construals": []})
        write_private(outdir / f"{unit_name(rec)}.json", res)
        return res
    got, st = P.call("blindcheck", card, standard_text())
    res["calls"].append(st)
    got = got or {}
    if not got:
        res["error"] = f"no JSON from the model ({st.get('error') or 'unparsed'})"
    findings = annotate(rec, card, [dict(f) for f in got.get("findings") or [] if isinstance(f, dict)], test)
    res.update({"construals": got.get("construals") or [], "findings": findings})
    write_private(outdir / f"{unit_name(rec)}.json", res)
    return res


def annotate(rec: dict, card: dict, findings: list[dict], test=None) -> list[dict]:
    """Code's part on the model's findings: index normalised, problems, standing decisions, gap classes."""
    for f in findings:
        for k in COMPUTED:
            f.pop(k, None)
        if isinstance(f.get("i"), str) and f["i"].strip().isdigit():
            f["i"] = int(f["i"])
        p = finding_problems(f, card)
        if p:
            f["problems"] = p
    classify_unit(rec, findings, test)
    return findings


def reclassify(run: str, only: list[str] | None = None, test=None) -> dict:
    """Re-run code's part (card, problems, standing, gaps, summary) on the stored model findings: no model call."""
    t0 = time.time()
    outdir = P.RUNS / run / "blindcheck"
    for rec in unit_records(run, only):
        f = outdir / f"{unit_name(rec)}.json"
        if not f.exists():
            continue
        res = json.loads(f.read_text(encoding="utf-8"))
        # the stored card is what the model was given; it stays the record (standing rows come from `rec`)
        res["findings"] = annotate(rec, res["card"], res.get("findings") or [], test)
        write_private(f, res)
    s = {"run": run, **summarize(_results(outdir), t0), "reclassified": True}
    write_private(outdir / "_summary.json", s)
    return s


def _results(outdir: Path) -> list[dict]:
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(outdir.glob("*.json")) if not f.name.startswith("_")]


def summarize(results: list[dict], t0: float) -> dict:
    fs = [f for r in results for f in r.get("findings", [])]
    count = lambda xs: {k: xs.count(k) for k in sorted(set(xs))}  # noqa: E731
    calls = [c for r in results for c in r.get("calls", [])]
    return {"private": "blind check summary (standard §9)", "units": len(results), "calls": len(calls),
            "wall_s": round(time.time() - t0), "input_tokens": sum(c.get("input_tokens", 0) for c in calls),
            "output_tokens": sum(c.get("output_tokens", 0) for c in calls),
            "errors": {unit_name(r): r["error"] for r in results if r.get("error")},
            "findings": len(fs), "by_kind": count([f.get("kind") for f in fs]),
            "by_kind_verdict": count([f"{f.get('kind')} / {f.get('verdict')}" for f in fs]),
            "with_problems": sum(1 for f in fs if f.get("problems")),
            "gap_classes": count([f["gap"]["class"] for f in fs if f.get("gap")]),
            "gap_classes_revise_ours": count([f["gap"]["class"] for f in fs if f.get("gap") and f.get("verdict") == "revise ours"]),
            "missed_construal_fork_kinds": count([str(f.get("fork_kind")) for f in fs if f.get("kind") == "missed_construal"]),
            "retrieval_stages": count([f["gap"]["detail"] for f in fs if (f.get("gap") or {}).get("class") == GAP_RETRIEVAL]),
            "revisions": {u: len(x) for u, x in revisions_from(results).items()},
            "secondaries": {loc: [s["who"] for s in ss] for r in results for loc, ss in r["card"]["SECONDARIES"].items()}}


def blindcheck(run: str, jobs: int = 8, only: list[str] | None = None) -> dict:
    """The blind check of every finished unit of `run`; writes RUN/blindcheck/<unit>.json and _summary.json."""
    t0 = time.time()
    outdir = P.RUNS / run / "blindcheck"
    if not ignored(outdir / "_summary.json"):
        raise SystemExit(f"blindcheck: {outdir} is not git-ignored; add the ignore rule first (standard §9)")
    recs = unit_records(run, only)
    todo = [r for r in recs if r.get("output")]
    with ThreadPoolExecutor(max(1, min(jobs, len(todo) or 1))) as ex:
        list(ex.map(lambda r: check_unit(r, outdir), todo))
    s = {"run": run, **summarize(_results(outdir), t0), "this_call": {"units": [unit_name(r) for r in todo],
                                                            "skipped_no_output": [unit_name(r) for r in recs if not r.get("output")]}}
    write_private(outdir / "_summary.json", s)
    return s


# ---------------------------------------------------------------- feedback to the review loop
def _leaks(text: str, f: dict, offered: list[str]) -> bool:
    """`text` carries the translator's word (not one our card offered) or names the translator."""
    t = (text or "").lower()
    for name in re.findall(r"[A-Z][a-z]{3,}", f.get("who") or ""):
        if name not in ("Swami", "Shri", "Lord") and name.lower() in t:
            return True
    theirs = " ".join(_content(f.get("theirs") or ""))
    if not theirs or any(same_word(o, theirs) for o in offered):
        return False
    return P.renders(t, theirs) if t else False


def revision_of(f: dict, offered: list[str] = ()) -> dict | None:
    """A blind-check finding as a review-loop finding, or None when it asks for no revision. Mistranslation
    → S1 of its error kind; a missed grammatical construal (fork_kind split, analysis, compound_type,
    relation, referent; verdict add fork / revise ours) → S1 "parse" (forks are recorded by the parse;
    pipeline.parse_findings sends it back there); a missed sense or doctrine reading (or one without a
    fork_kind) → S2 "choice": decided as a sense, never a second line (§6.5 reason 5); a better word that our
    card offered and the translator passed over (verdict revise ours) → S2 "choice"; one it never offered is a
    retrieval gap, logged, not fed back. No secondary's text is carried: `offered`
    (the word's candidates and constructions on our card) are the only English words it may name besides ours."""
    if f.get("problems"):
        return None
    if f.get("kind") == "mistranslation" and f.get("verdict") == "revise ours":
        kind = f.get("error") if f.get("error") in ERRORS else "choice"
    elif f.get("kind") == "missed_construal" and f.get("verdict") in ("revise ours", "add fork"):
        kind = "parse" if f.get("fork_kind") in GRAMMATICAL_FORKS else "choice"
    elif (f.get("kind") == "better_word" and f.get("verdict") == "revise ours"
          and any(same_word(o, " ".join(_content(f.get("theirs") or ""))) for o in offered)):
        kind = "choice"   # our card offered the better word and the translator passed it over: redo the choice
    else:
        return None
    severity = "S2" if f.get("kind") in ("missed_construal", "better_word") and kind == "choice" else "S1"
    basis = f.get("basis") or ""
    what = ("an admissible construal is missing" if kind == "parse" else
            "a word the card offered carries the Sanskrit better than the chosen one" + (f": {f['why'].rstrip('. ')}" if f.get("why") else "")
            if f.get("kind") == "better_word" else
            "an attested sense is missing from the readings; decide it as a sense (§6.4, §6.5: no second line)"
            if f.get("kind") == "missed_construal" else "the rendering does not answer the Sanskrit")
    if f.get("kind") == "missed_construal" and f.get("construal"):
        what += f": {f['construal'].rstrip('. ')}"
    says, fix = f"Blind check: {what}. Basis: {basis}", f.get("fix") or ""
    redacted = _leaks(says, f, offered) or _leaks(fix, f, offered)
    if redacted:
        says, fix = f"Blind check ({kind}). Basis: {basis}", ""
    out = {"severity": severity, "kind": kind, "locus": str(f.get("locus")), "quote": f.get("ours") or "", "says": says,
           "fix": fix or f"Re-derive the rendering from the card's evidence: {basis}", "from": "blind check",
           "verdict": f.get("verdict")}
    if f.get("i") is not None:
        out["i"] = f["i"]
    if redacted:
        out["redacted"] = True
    return out


def revisions_from(results: list[dict]) -> dict[str, list[dict]]:
    out: dict = {}
    for r in results:
        offered = {(v["locus"], w["i"]): (w.get("offered") or {}).get("candidates", []) + (w.get("offered") or {}).get("constructions", [])
                   for v in (r.get("card") or {}).get("verses", []) for w in v.get("words", [])}
        for f in r.get("findings", []):
            x = revision_of(f, offered.get((str(f.get("locus")), f.get("i")), []))
            if x:
                out.setdefault("-".join(r["unit"]), []).append(x)
    return out


def revisions(run: str) -> dict[str, list[dict]]:
    """unit name ("15.3-15.4") -> S1 findings in the review loop's form, from RUN/blindcheck/<unit>.json.
    The lead passes them to pipeline.translate_unit as review findings (module docstring, "Integration")."""
    d = P.RUNS / run / "blindcheck"
    return revisions_from([json.loads(f.read_text(encoding="utf-8")) for f in sorted(d.glob("*.json"))
                           if not f.name.startswith("_")])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--reclassify", action="store_true", help="re-run code's part on stored findings (no model call)")
    a = ap.parse_args()
    s = reclassify(a.run, a.only) if a.reclassify else blindcheck(a.run, a.jobs, a.only)
    print(json.dumps({k: v for k, v in s.items() if k != "secondaries"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
