#!/usr/bin/env python3
"""The scorecard of docs/GITA_FULL_TRANSLATION_PLAN.md §7.1: every stage of one run, measured from its
records, so each iteration is judged by numbers, not by impression.

    python3 scorecard.py RUN [--publish]        print the scorecard (and write run/RUN/SCORECARD.json)

Sections: parse (accepted, engine vs manual analyses, forks), card (coverage audit errors), meaning
(errors left, literal grounded in texts), English (candidates per word, how the chosen word was found,
kinds a–e, uncommon words and formations), lines (second lines, reorder-only second lines, mean line
score when line_score.py is present), checks (code errors and S1/S2 findings left), cost (calls, wall
time). With --publish, the chapter builder's error count from a publish.py dry run.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pipeline as P  # noqa: E402

CLOSED = {"pronoun", "particle"}
TEXT_GROUNDS = P.TEXT_GROUNDS


def parse_stats(run: str) -> dict:
    d = P.RUNS / run / "construe"
    words = manual = engine = forks = accepted = verses = 0
    for out in sorted(d.glob("*/output.json")):
        verses += 1
        rec = out.parent / "record.json"
        accepted += bool(rec.exists() and json.loads(rec.read_text()).get("accepted"))
        o = json.loads(out.read_text())
        forks += len(o.get("forks") or [])
        for w in o.get("words", []):
            words += 1
            engine += bool(w.get("analysis_id"))
            manual += bool(w.get("manual")) and not w.get("analysis_id")
    return {"verses": verses, "accepted": accepted, "words": words, "engine_analysis": engine, "manual": manual,
            "forks": forks}


def translate_stats(run: str) -> dict:
    recs = [json.loads(f.read_text()) for f in sorted((P.RUNS / run / "translate").glob("*.json"))
            if not f.name.startswith("_")]
    c = collections.Counter
    found, kinds, sev = c(), c(), c()
    lits = grounded = alts = reorder = failed = 0
    n_cands, cov = [], 0
    code_left, review_left, meaning_left, calls, uncommon, formations = [], [], [], c(), [], []
    for r in recs:
        unit = "-".join(r["unit"])
        if not r.get("rounds"):
            failed += 1
        for x in r.get("calls", []):
            calls[x["task"]] += 1
        cov += len(r.get("coverage_errors") or [])
        if r.get("meaning_errors"):
            meaning_left.append(unit)
        for w in (r.get("meaning") or {}).get("words", []):
            if w.get("literal"):
                lits += 1
                grounded += any(TEXT_GROUNDS.search(g) for g in w.get("grounds") or [])
        o = r.get("output") or {}
        alt = o.get("alternative")
        if alt:
            alts += 1
            reorder += any(P.term_key(l) == P.term_key((o.get("lines") or {}).get(loc, ""))
                           for loc, l in (alt.get("lines") or {}).items())
        cw = {(v["locus"], w["i"]): w for v in (r.get("card") or {}).get("verses", []) for w in v["words"]}
        for w in o.get("words", []):
            cd = cw.get((w.get("locus"), w.get("i"))) or {}
            if cd.get("class") in CLOSED:
                continue
            kinds[w.get("kind")] += 1
            found[w.get("found_by")] += 1
            if cd.get("candidates") is not None:
                n_cands.append(len(cd["candidates"]))
            if w.get("kind") == "b":
                uncommon.append(f"{w.get('locus')}: {w.get('english')}")
            if w.get("kind") == "d":
                formations.append(f"{w.get('locus')}: {w.get('english')}")
        if r.get("code_errors"):
            code_left.append(unit)
        if r.get("review"):
            review_left.append(unit)
        for rd in r.get("rounds", []):
            for f in rd.get("review", []) + rd.get("taste", []):
                sev[f.get("severity")] += 1
    lines = {loc: l for r in recs for loc, l in ((r.get("output") or {}).get("lines") or {}).items()}
    out = {"units": len(recs), "failed_units": failed, "calls": dict(calls),
           "card": {"coverage_errors": cov},
           "meaning": {"literals": lits, "grounded_in_texts": grounded, "units_with_errors_left": meaning_left},
           "english": {"mean_candidates": round(sum(n_cands) / max(1, len(n_cands)), 1), "found_by": dict(found),
                       "kinds": dict(kinds), "uncommon_words": uncommon, "formations": formations},
           "lines": {"verses": len(lines), "second_lines": alts, "reorder_only_second_lines": reorder},
           "checks": {"units_with_code_errors": code_left, "units_with_S1_S2": review_left,
                      "review_findings_all_rounds": dict(sev)}}
    try:
        import line_score
        sc = [line_score.score(l)["total"] for l in lines.values()]
        out["lines"]["mean_line_score"] = round(sum(sc) / max(1, len(sc)), 3)
    except ImportError:
        pass
    s = P.RUNS / run / "translate" / "_summary_translate.json"
    if s.exists():
        out["wall_s"] = json.loads(s.read_text()).get("wall_s")
    return out


def publish_stats(run: str, chapter: int) -> dict:
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([sys.executable, str(HERE / "publish.py"), "--run", run, "--chapter", str(chapter), "--out",
                            str(Path(d) / "out"), "--allow-unfinished", "--check"], capture_output=True, text=True)
    errs = collections.Counter(m.group(1) for m in re.finditer(r"ERROR (\w+)", r.stdout + r.stderr))
    return {"exit": r.returncode, "builder_errors": sum(errs.values()), "by_check": dict(errs.most_common())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--publish", type=int, metavar="CHAPTER", help="also dry-run publication of this chapter")
    a = ap.parse_args()
    card = {"run": a.run, "parse": parse_stats(a.run), **translate_stats(a.run)}
    if a.publish:
        card["publish"] = publish_stats(a.run, a.publish)
    (P.RUNS / a.run / "SCORECARD.json").write_text(json.dumps(card, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(card, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
