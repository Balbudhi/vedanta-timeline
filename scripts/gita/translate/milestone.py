#!/usr/bin/env python3
"""The milestone's checks (docs/GITA_FULL_TRANSLATION_PLAN.md §8.5), measured from a session run's records.

    python3 milestone.py RUN [--loci 7.1-7.12] [--baseline A]     report the checks; write the blind packet

Specification
-------------
checks(run, loci) -> dict with one entry per milestone check that code can decide:
  owner_rows       (check 2) every final line against data/glossary/term_policy.json: a forbidden English word for a
                   lemma of the verse, or an English word for a preserved term, is a violation.
  order            (check 3) no commentator name or commentary text in any stage-1..5 prompt; every stage-6 line change
                   names an 'added' reading (from the record's commentary_changes and stage-6 answer).
  code_checks      (check 4) the record's final code errors are empty; every accepted review edit's new text is in
                   the final line.
  contamination    (check 5) no prompt contains a «…» example or a known test answer.
  cost             (check 6, measured part) input/output tokens and seconds per verse.
blind_packet(run, loci, baseline) -> (packet text, key): the staged final lines and the baseline's lines, shuffled per
  verse, for two independent judges (check 1). Judges never see the key.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "internal/gita_pipeline/run"
EXP = ROOT / "internal/gita_pipeline/experiments/ch7"
TERM_POLICY = ROOT / "data/glossary/term_policy.json"
# A commentator named as a person (capitalised, as attributions are written) or a commentary record id; lower-case
# Sanskrit in the lexicons (nīlakaṇṭha as Śiva's epithet, madhvādi) is not a witness.
WITNESS = re.compile(r"\b(Śaṅkara|Rāmānuja|Madhva|Madhusūdana|Śrīdhara|Abhinavagupta|Jayatīrtha|Deśika|Vallabha|"
                     r"Nīlakaṇṭha|Dhanapati|Ānandagiri|Puruṣottama|Viśvanātha|Baladeva)\b|gita/gita|"
                     r"\b[a-z]+\.(gbh|gud|sub|bhd|tika|prd|tc|gas)\b")
TEST_ANSWERS = ("hare-bearing", "radiance-rich", "Pale One", "without remainder", "insatiable fire")


def loci_range(spec: str) -> list[str]:
    """'7.1-7.12' or '7.1-12' -> ['7.1', ..., '7.12']."""
    first, _, last = spec.partition("-")
    ch, a = first.split(".")
    b = last.split(".")[-1] if last else a
    return [f"{ch}.{v}" for v in range(int(a), int(b) + 1)]


def records(run: str, loci: list[str]) -> list[tuple[Path, dict]]:
    out = []
    for d in sorted((RUNS / run / "session").glob("*")):
        f = d / "record.json"
        if f.exists():
            r = json.loads(f.read_text(encoding="utf-8"))
            if set(r.get("loci", [])) & set(loci):
                out.append((d, r))
    return out


def final_lines(recs) -> dict:
    lines = {}
    for _, r in recs:
        for v in (r.get("final") or {}).get("verses", []):
            lines[v["locus"]] = v
    return lines


def owner_rows() -> list[dict]:
    t = json.loads(TERM_POLICY.read_text(encoding="utf-8"))["terms"]
    rows = []
    for key, r in t.items():
        for sid, s in (r.get("senses") or {}).items():
            rows.append({"key": key, "match": r.get("match"), "policy": s.get("policy"),
                         "forms": s.get("iast_forms") or ([s["iast"]] if s.get("iast") else []),
                         "english": s.get("english") or [],
                         "forbidden": s.get("forbidden_english") or s.get("forbidden") or []})
    return rows


def check_owner_rows(lines: dict, verse_words: dict) -> list[str]:
    """For every lemma or compound member of the verse that an owner row matches: a forbidden English word in the
    line is a violation, and a preserved term must appear in the line as its own IAST."""
    viol = []
    rows = owner_rows()
    for loc, v in lines.items():
        text = " " + (v.get("line") or "").lower() + " "
        for w in verse_words.get(loc, []):
            for r in rows:
                if not (w in r["forms"] or (r["match"] and re.search(r["match"], w))):
                    continue
                for bad in r["forbidden"]:
                    if re.search(rf"\b{re.escape(bad.lower())}\b", text):
                        viol.append(f"{loc}: '{bad}' for {w} breaks owner row {r['key']} ({r['policy']})")
                if r["policy"] == "preserve" and r["forms"] and not any(f.lower() in text for f in r["forms"]):
                    viol.append(f"{loc}: preserved term {r['forms'][0]} ({w}) is not kept in the line")
    return viol


def check_prompts(recdirs) -> dict:
    order, contamination = [], []
    for d in recdirs:
        for p in sorted(d.glob("stage*.prompt.txt")):
            k = int(re.search(r"stage(\d)", p.name).group(1))
            t = p.read_text(encoding="utf-8")
            if k <= 5:
                order += [f"{d.name}/{p.name}: '{m.group(0)}'" for m in list(WITNESS.finditer(t))[:3]]
            contamination += [f"{d.name}/{p.name}: «…» example" for _ in re.findall(r"«[^»]*»", t)[:1]]
            contamination += [f"{d.name}/{p.name}: '{a}'" for a in TEST_ANSWERS if a in t]
    return {"order": order, "contamination": contamination}


def check_records(recs) -> dict:
    code, unapplied, w2 = [], [], []
    for d, r in recs:
        code += [f"{d.name}: {e}" for e in (r.get("code_errors_after") or r.get("code_errors") or [])]
        w2 += [f"{d.name}: {c.get('locus')}: {c.get('fault')}" for c in r.get("commentary_changes") or []]
        rev = (r.get("revision") or {}).get("answer") or {}
        findings = ((r.get("review") or {}).get("answer") or {}).get("findings") or []
        fl = final_lines([(d, r)])
        for a in rev.get("answers") or []:
            if a.get("accepted") and isinstance(a.get("finding"), int) and a["finding"] < len(findings):
                f = findings[a["finding"]]
                new = ((f.get("edit") or {}).get("new") or "").strip()
                loc = f.get("locus")
                if new and loc in fl and new not in (fl[loc].get("line") or ""):
                    unapplied.append(f"{d.name}: {loc}: accepted edit not in the final line: {new[:80]!r}")
    return {"code_errors": code, "unapplied_edits": unapplied, "w2_faults": w2}


def cost(recs, n_verses: int) -> dict:
    tin = tout = secs = 0
    for _, r in recs:
        for s in r.get("stages", []) + [r.get("review") or {}, r.get("revision") or {}]:
            u = s.get("usage") or {}
            tin += u.get("input_tokens", 0)
            tout += u.get("output_tokens", 0)
            secs += s.get("seconds") or 0
    n = max(1, n_verses)
    return {"input_per_verse": round(tin / n), "output_per_verse": round(tout / n), "seconds_per_verse": round(secs / n)}


def baseline_lines(name: str = "A") -> dict:
    f = {"A": "out_A_text_only.txt"}[name]
    raw = (EXP / f).read_text(encoding="utf-8")
    d = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
    return {v["locus"]: v for v in d["verses"]}


def blind_packet(lines: dict, base: dict, loci: list[str], seed: int = 11) -> tuple[str, dict]:
    rnd = random.Random(seed)
    sys.path.insert(0, str(HERE))
    import compile as C
    out, key = ["# Blind comparison\n"], {}
    for loc in loci:
        if loc not in lines or loc not in base:
            continue
        vs = [("staged", lines[loc]), ("baseline", base[loc])]
        rnd.shuffle(vs)
        key[loc] = {chr(80 + j): who for j, (who, _) in enumerate(vs)}
        out.append(f"## {loc}\n\n{C.verse_packet(loc)['iast']}\n")
        for j, (_, v) in enumerate(vs):
            out.append(f"**Version {chr(80 + j)}**: {v.get('line')}\n\n  word by word: {v.get('slotted')}\n")
            sec = v.get("second")
            if isinstance(sec, dict) and sec.get("line"):
                out.append(f"  second line (fork): {sec['line']}\n")
    return "\n".join(out), key


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--loci", default="7.1-7.12")
    ap.add_argument("--baseline", default="A")
    a = ap.parse_args()
    sys.path.insert(0, str(HERE))
    loci = loci_range(a.loci)
    recs = records(a.run, loci)
    lines = final_lines(recs)
    import session as S
    g = S.load_source("grammar")
    lx = S.load_source("lexical")
    words = {}
    for l in lines:
        ws = []
        for w in g.verse_grammar(l)["words"]:
            for st, _ in S.readings(w):
                if st:
                    ws.append(st)
                    ws += list(w.get("members") or []) or [m for m in (lx.split_compound(st) or []) if len(m) > 2]
        words[l] = sorted(set(ws))
    rep = {"verses_done": sorted(lines, key=lambda x: int(x.split(".")[1])), "verses_wanted": loci,
           "owner_rows": check_owner_rows(lines, words), **check_prompts([d for d, _ in recs]),
           **check_records(recs), "cost": cost(recs, len(lines))}
    out = RUNS / a.run / "milestone"
    out.mkdir(parents=True, exist_ok=True)
    (out / "checks.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    pkt, key = blind_packet(lines, baseline_lines(a.baseline), loci)
    (out / "blind_packet.md").write_text(pkt, encoding="utf-8")
    (out / "blind_key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(json.dumps({k: (v if not isinstance(v, list) else {"n": len(v), "first": v[:3]}) for k, v in rep.items()},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
