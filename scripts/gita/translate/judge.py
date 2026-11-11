#!/usr/bin/env python3
"""Blind judging of the milestone (plan §8.5 check 1; rulebook J2, J4): two independent fresh Codex judges compare
the pipeline's lines with the text-only arm's, verse by verse, without knowing which is which.

    PY judge.py RUN [--judges 2]      reads run/RUN/milestone/blind_packet.md and blind_key.json; writes judgement.json

Specification
-------------
judge_prompt(packet, seed) -> str: the rulebook's §0.0 position, its S1–S3 severities and J2, and the packet with
  the versions' order re-shuffled per judge (seed), so two judges do not see the same order. Nothing about how
  either version was made.
parse(raw, verses) -> per verse {fidelity: {P, Q}, english: {P, Q} (1–5), prefer: P|Q|tie, s1: {P:[...], Q:[...]},
  why}. One correction turn on a missing verse or a malformed answer.
tally(judgements, keys) -> {per judge: wins/ties/losses for the pipeline, mean fidelity and English per arm,
  S1 counts per arm}, {agreement: verses where both judges prefer the same arm}.
The judges are filters before the owner, who judges the English; they never see the key.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import session as S  # noqa: E402

CONTRACT = ('{"verses":[{"locus":"","fidelity":{"P":0,"Q":0},"english":{"P":0,"Q":0},"prefer":"P|Q|tie",'
            '"s1":{"P":["<each S1 fault>"],"Q":[]},"why":"<two sentences>"}]}')


def _sections(packet: str) -> list[tuple[str, str, list[tuple[str, str]]]]:
    out = []
    for blk in re.split(r"\n## ", packet)[1:]:
        loc, _, rest = blk.partition("\n")
        parts = re.split(r"\n\*\*Version ([A-Z])\*\*: ", "\n" + rest)
        text = parts[0].strip()
        vers = [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]
        out.append((loc.strip(), text, vers))
    return out


def judge_prompt(packet: str, seed: int) -> tuple[str, dict]:
    """The prompt and, per verse, which original version letter each shown letter is."""
    rnd = random.Random(seed)
    rubric = re.search(r"\| Severity \|.*?(?=\n- \*\*J3)", S.RULEBOOK.read_text(encoding="utf-8"), re.S).group(0)
    body, remap = [], {}
    for loc, text, vers in _sections(packet):
        order = vers[:]
        rnd.shuffle(order)
        remap[loc] = {chr(80 + j): orig for j, (orig, _) in enumerate(order)}
        body.append(f"## {loc}\n{text}\n" + "\n".join(f"**Version {chr(80 + j)}**: {t}" for j, (_, t) in enumerate(order)))
    p = (f"{S.rulebook_position()}\n\nYou are an independent judge of two English versions of each verse of the "
         f"Bhagavad-Gītā. Read the Sanskrit yourself. For each verse score each version 1–5 for fidelity (every form, "
         f"construal and active sense carried; nothing added) and 1–5 for English (reads well on first hearing, "
         f"rhythm, no gloss), list each S1 fault, and say which you prefer.\n\nSEVERITIES:\n{rubric}\n\n"
         + "\n\n".join(body) + f"\n\nReturn only this JSON:\n{CONTRACT}")
    return p, remap


def parse(raw: str, verses: list[str]):
    m = re.search(r"\{.*\}", raw or "", re.S)
    if not m:
        return None, ["no JSON"]
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        return None, [f"invalid JSON: {e}"]
    got = {v.get("locus"): v for v in d.get("verses") or [] if isinstance(v, dict)}
    errs = [f"missing verse {l}" for l in verses if l not in got]
    for l, v in got.items():
        if v.get("prefer") not in ("P", "Q", "tie"):
            errs.append(f"{l}: prefer must be P, Q or tie")
        for k in ("fidelity", "english"):
            sc = v.get(k)
            if not isinstance(sc, dict) or any(not isinstance(sc.get(x), int) or not 1 <= sc[x] <= 5 for x in ("P", "Q")):
                errs.append(f"{l}: {k} must give P and Q an integer score 1–5")
    return got, errs


def tally(judgements: list[dict], key: dict) -> dict:
    res, prefs = {}, {}
    for j, jd in enumerate(judgements):
        w = {"pipeline": 0, "baseline": 0, "tie": 0}
        sc = {"pipeline": {"fidelity": [], "english": [], "s1": 0}, "baseline": {"fidelity": [], "english": [], "s1": 0}}
        for loc, v in jd["verses"].items():
            shown_to_orig = jd["remap"][loc]
            who = lambda shown: key[loc][shown_to_orig[shown]]  # noqa: E731
            pref = "tie" if v["prefer"] == "tie" else who(v["prefer"])
            w[pref] += 1
            prefs.setdefault(loc, []).append(pref)
            for shown in ("P", "Q"):
                arm = who(shown)
                for k in ("fidelity", "english"):
                    x = (v.get(k) or {}).get(shown)
                    if isinstance(x, (int, float)):
                        sc[arm][k].append(x)
                sc[arm]["s1"] += len((v.get("s1") or {}).get(shown) or [])
        mean = lambda xs: round(sum(xs) / len(xs), 2) if xs else None  # noqa: E731
        res[f"judge{j + 1}"] = {"prefer": w, **{arm: {"fidelity": mean(d["fidelity"]), "english": mean(d["english"]),
                                                       "s1": d["s1"]} for arm, d in sc.items()}}
    res["agreement"] = {"both_same": sum(1 for p in prefs.values() if len(set(p)) == 1), "verses": len(prefs)}
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--judges", type=int, default=2)
    a = ap.parse_args()
    d = S.ROOT / "internal/gita_pipeline/run" / a.run / "milestone"
    packet = (d / "blind_packet.md").read_text(encoding="utf-8")
    key = json.loads((d / "blind_key.json").read_text(encoding="utf-8"))
    verses = [loc for loc, _, _ in _sections(packet)]
    out = []
    for j in range(a.judges):
        p, remap = judge_prompt(packet, seed=101 + j)
        raw, thread, usage, secs = S.codex_call(p, None, Path("/tmp"))
        got, errs = parse(raw, verses)
        if errs:
            raw, thread, usage, secs = S.codex_call("Your answer failed: " + "; ".join(errs) + ". Return the complete JSON.",
                                                   thread, Path("/tmp"))
            got, errs = parse(raw, verses)
        out.append({"verses": got or {}, "remap": remap, "errors": errs, "usage": usage, "seconds": secs})
    res = {"judges": out, "tally": tally(out, key)}
    (d / "judgement.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res["tally"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
