#!/usr/bin/env python3
"""The text-only arm of the milestone (plan §8.5 check 1; design §7.3): the same model, settings, position and
rendering rules as the pipeline's writer (less R12, which describes the dictionary service this arm lacks), but only the verse itself — no grammar, lexicons, usage, dictionary or
commentaries. One fresh call per passage.

    PY baseline.py --loci 7.1-7.12 --run NAME [--size 4]        writes run/NAME/baseline.json

Specification
-------------
prompt(loci) -> str: §0.0 of the rulebook, the R and L rules the writer receives (verbatim, examples stripped),
  each verse in IAST with its words numbered as the grammar store segments them (forms only, no analysis), and
  the answer contract. Nothing else.
parse(raw, loci) -> (verses, errors): {"verses": [{locus, line, slotted, second}]}; an error for a missing verse or
  an empty line. One correction turn on errors.
main: writes {"loci", "model", "verses": {locus: {...}}, "calls": [{prompt_sha, usage, seconds}]}.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import session as S  # noqa: E402

CONTRACT = ('{"verses":[{"locus":"","line":"<the English line>","slotted":"<the line with {i:…} around the English '
            'of each numbered word, e.g. {3:yoga}>","second":null}]}')


def words(locus: str) -> list[str]:
    g = S.load_source("grammar").verse_grammar(locus)
    return [w.get("pada") or w.get("form") for w in g["words"]]


def prompt(loci: list[str]) -> str:
    vs = "\n\n".join(f"{l}\n{S.verse_text(l)}\nwords: " + "; ".join(f"{i} {w}" for i, w in enumerate(words(l)))
                     for l in loci)
    return (f"{S.rulebook_position()}\n\nTranslate these verses of the Bhagavad-Gītā, one English line per verse, "
            f"word by word on the text's own terms. A second line only for a genuine grammatical fork whose "
            f"readings English cannot hold in one line.\n\nRULES (from the rulebook, verbatim):\n"
            f"{S.rulebook_rules([r for r in S.RULES['M2'] if r != 'R12'])}\n\nTHE VERSES:\n{vs}\n\nReturn only this JSON:\n{CONTRACT}")


def parse(raw: str, loci: list[str]):
    m = re.search(r"\{.*\}", raw or "", re.S)
    if not m:
        return None, ["no JSON in the answer"]
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        return None, [f"invalid JSON: {e}"]
    got = {v.get("locus"): v for v in d.get("verses") or [] if isinstance(v, dict)}
    errs = [f"missing verse {l}" for l in loci if l not in got or not (got[l].get("line") or "").strip()]
    for l in loci:
        if l in got:
            n = len(words(l))
            idx = [int(x) for x in re.findall(r"\{(\d+):", got[l].get("slotted") or "")]
            bad = sorted({i for i in idx if i >= n})
            if bad:
                errs.append(f"{l}: slot indices {bad} are not words of the verse (0–{n - 1})")
            sec = got[l].get("second")
            if sec is not None and not (isinstance(sec, dict) and (sec.get("line") or "").strip()):
                if not (isinstance(sec, str) and sec.strip()):
                    errs.append(f"{l}: second must be null or a line")
    return got, errs


def run(loci: list[str], size: int, call=None) -> dict:
    call = call or S.codex_call
    out = {"loci": loci, "model": S.MODEL, "effort": S.EFFORT, "verses": {}, "calls": []}
    for k in range(0, len(loci), size):
        part = loci[k:k + size]
        p = prompt(part)
        raw, thread, usage, secs = call(p, None, Path("/tmp"))
        got, errs = parse(raw, part)
        out["calls"].append({"loci": part, "prompt_sha": hashlib.sha256(p.encode()).hexdigest(), "usage": usage,
                             "seconds": secs})
        if errs:
            raw, thread, usage, secs = call("Your answer failed these checks: " + "; ".join(errs)
                                            + ". Return the complete JSON again.", thread, Path("/tmp"))
            got, errs = parse(raw, part)
            out["calls"].append({"loci": part, "correction": True, "usage": usage, "seconds": secs})
        for l in part:
            if got and l in got:
                out["verses"][l] = {"locus": l, **{x: got[l].get(x) for x in ("line", "slotted", "second")}}
        if errs:
            out.setdefault("errors", []).extend(errs)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loci", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--size", type=int, default=4)
    a = ap.parse_args()
    import milestone as M
    loci = M.loci_range(a.loci)
    res = run(loci, a.size)
    d = S.ROOT / "internal/gita_pipeline/run" / a.run
    d.mkdir(parents=True, exist_ok=True)
    (d / "baseline.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"verses": len(res["verses"]), "errors": res.get("errors", [])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
