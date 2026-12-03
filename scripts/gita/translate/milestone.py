#!/usr/bin/env python3
"""The milestone's checks (docs/GITA_FULL_TRANSLATION_PLAN.md §8.5; DESIGN v2 §7.2-§7.3), measured from a session
run's records (session.py: run/RUN/passages/<pid>/record.json and calls/NN-CALL.json with their prompt files).

    python3 milestone.py RUN [--loci 7.1-7.12] [--baseline A] [--gold PATH] [--option-map PATH]

Specification
-------------
records(run, loci, runs_dir) -> [(passage dir, record)] whose loci meet `loci`, in passage order.
check_owner_rows(recs, policy) -> [str]: every owner row (term_policy.json) on the ALIGNED rendering of the word it
  governs (the word, a compound member, a same-root word), on both lines — checks.verse_errors' owner_row errors
  on the final state rebuilt from the record. "mind" elsewhere in the line is no violation.
check_prompts(recs) -> {order, contamination, prompts}: every prompt file of every call, correction attempts
  included. order: a commentator name (session.WITNESS) or a witness id in any prompt but M4's;
  contamination: a «…» example or a known test answer in any prompt.
check_records(recs) -> {code_errors, open_findings, fixed_during_run, unapplied_edits, status}: code_errors are the
  hard errors of each passage's FINAL state (record['hard_errors'], [] when it committed) — errors fixed by a
  correction turn are only counted in fixed_during_run; unapplied_edits: an edit code reports applied whose new
  values are not in the final state (a locus a later consistency edit changed is not checked).
cost(recs, run_dir) -> {completed, run}: completed = the committed passages only (tokens, model seconds,
  end-to-end seconds, per verse over their verses); run = every passage of the run, finished or not, plus the
  chapter/book consistency calls, with the run's end-to-end seconds from report.json when present.
blind_packet(lines, base, loci, seed) -> (packet text, key): each verse's two lines shuffled (P/Q), second lines
  included, for blind judges (check 1). Judges never see the key.
score_gold(run, gold_path, runs_dir, option_map=None) -> dict (DESIGN §7.2, §10): scored by code against the
  pre-registered gold (eval/gold_m1_v1.json; its README gives the key rules). Nothing of the gold's text is
  returned: items are named by id, locus and word index only.
  forks: a gold fork whose words carry a prepared fork is judged on M1's chosen option ids: the gold's readings
    are mapped to option ids by option_map ({gold fork id: {"acceptable": [[option id]], "rejected": [[...]]}},
    lists aligned with the gold's) or, failing that, by the tokens that tell the options apart (a reading maps to
    the one option whose analysis holds every such token it names; else it stays unmapped). right: every chosen
    option is acceptable (and, for both_valid, every mapped acceptable reading is chosen); partial: acceptable but
    excludes a mapped valid reading; wrong: a rejected reading is chosen, or (all readings mapped) a chosen option
    is no acceptable reading; unmapped; not_offered: no prepared fork on its words.
  senses: in_m1 when a key is found in M1's statement of that word (its active senses' text, root image, names_by;
    members included); reaches_line when a key is found in the text of a sense the word's decisions cite or in the
    word's slotted English (either line). A role entry (i null) is looked for in M1's construal of the verse.
  echoes: found when one form-facts echo holds all its words; kept when the words' aligned English share a stem
    (checks.shares_stem).
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import checks as C  # noqa: E402
import contracts as K  # noqa: E402
import session as SS  # noqa: E402
import state as S  # noqa: E402

ROOT = HERE.parents[2]
RUNS = ROOT / "internal/gita_pipeline/run"
EXP = ROOT / "internal/gita_pipeline/experiments/ch7"
GOLD = ROOT / "internal/gita_pipeline/eval/gold_m1_v1.json"
TEST_ANSWERS = ("hare-bearing", "radiance-rich", "Pale One", "without remainder", "insatiable fire")
WITNESS_ID = re.compile(r"(?<![\w:])w:\d+\.\d+[#:]")


def loci_range(spec: str) -> list[str]:
    """'7.1-7.12' or '7.1-12' -> ['7.1', ..., '7.12']."""
    first, _, last = spec.partition("-")
    ch, a = first.split(".")
    b = last.split(".")[-1] if last else a
    return [f"{ch}.{v}" for v in range(int(a), int(b) + 1)]


def _lk(locus: str) -> tuple:
    return tuple(int(x) for x in locus.split("."))


def records(run: str, loci: list[str], runs_dir: Path = RUNS) -> list[tuple[Path, dict]]:
    out = []
    for f in (Path(runs_dir) / run / "passages").glob("*/record.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        if set(r.get("loci", [])) & set(loci):
            out.append((f.parent, r))
    return sorted(out, key=lambda x: _lk(x[1]["loci"][0]))


def final_lines(recs) -> dict:
    return {v["locus"]: v for _, r in recs for v in (r.get("final") or {}).get("verses", [])}


def _state(v: dict) -> dict:
    return {"primary": {"line": v["line"], "slotted": v["slotted"], "reading_ids": v.get("reading_ids") or []},
            "second": v.get("second"), "decisions": v.get("decisions") or []}


def _ctx(r: dict, policy: dict | None = None) -> C.Ctx | None:
    prep = r.get("prepared")
    if not prep:
        return None
    return C.Ctx({"verses": prep["verses"]}, m1=r.get("m1"), owner=C.owner_rows(SS.policy_data(policy)),
                 row_roots=prep.get("row_roots") or {})


# ------------------------------------------------------------------ check 2: owner rows
def check_owner_rows(recs, policy: dict | None = None) -> list[str]:
    out = []
    for d, r in recs:
        ctx = _ctx(r, policy)
        for v in (r.get("final") or {}).get("verses", []):
            if ctx is None:
                out.append(f"{d.name}: {v['locus']}: the record has no prepared words; owner rows not checkable")
                continue
            out += [f"{d.name}: {v['locus']}: {e['msg']}" for e in C.verse_errors(v["locus"], _state(v), ctx)
                    if e["kind"] == "owner_row"]
    return out


# ------------------------------------------------------------------ checks 3 and 5: order and contamination
def check_prompts(recs) -> dict:
    order, contamination, n = [], [], 0
    for d, _ in recs:
        calls = d / "calls"
        for ck_p in sorted(calls.glob("[0-9][0-9]-*.json")):
            ck = json.loads(ck_p.read_text(encoding="utf-8"))
            for a in ck.get("attempts") or []:
                p = calls / a["prompt_file"]
                if not p.exists():
                    continue
                t = p.read_text(encoding="utf-8")
                n += 1
                name = f"{d.name}/{p.name}"
                if ck["stage"] != "M4":
                    order += [f"{name}: '{m.group(0)}'" for m in list(SS.WITNESS.finditer(t))[:3]]
                    order += [f"{name}: witness id '{m.group(0)}'" for m in list(WITNESS_ID.finditer(t))[:3]]
                contamination += [f"{name}: «…» example" for _ in re.findall(r"«[^»]*»", t)[:1]]
                contamination += [f"{name}: '{x}'" for x in TEST_ANSWERS if x in t]
    return {"order": order, "contamination": contamination, "prompts": n}


# ------------------------------------------------------------------ check 4: code checks on the final state
def _holds(v: dict, new: dict) -> bool:
    if "primary" in new and (v["line"], v["slotted"]) != (new["primary"]["line"], new["primary"]["slotted"]):
        return False
    if "second" in new and v.get("second") != new["second"]:
        return False
    cur = {K.ref_str(K.ref_key(d["ref"])): d for d in v.get("decisions") or []}
    return all(cur.get(K.ref_str(K.ref_key(d["ref"]))) == d for d in new.get("decisions") or [])


def check_records(recs) -> dict:
    code, open_, fixed, unapplied, status = [], [], 0, [], {}
    for d, r in recs:
        status[d.name] = r.get("status")
        code += [f"{d.name}: {e.get('locus')}: {e.get('msg')}" for e in r.get("hard_errors") or []]
        open_ += [f"{d.name}: {x.get('finding_id')}: {x.get('why')}" for x in r.get("open_findings") or []]
        fixed += sum(c.get("errors") or 0 for c in r.get("corrections") or [])
        fl = {v["locus"]: v for v in (r.get("final") or {}).get("verses", [])}
        findings = {f["id"]: f for f in (r.get("review") or {}).get("findings") or []}
        # a consistency edit applied later may change the same keys (its results name no keys): those loci are skipped
        later = set(r["loci"]) if any(x.get("applied") for x in (r.get("consistency") or {}).get("results") or []) else set()
        for res in r.get("edits") or []:
            if not res.get("applied"):
                continue
            e = (findings.get(res.get("finding_id")) or {}).get("edit")
            if not e or e["locus"] not in fl:
                continue
            if e["locus"] in later:
                continue
            if not _holds(fl[e["locus"]], e["new"]):
                unapplied.append(f"{d.name}: {e['locus']}: edit {e['id']} is reported applied but the final state "
                                 f"does not hold it")
    return {"status": status, "code_errors": code, "open_findings": open_, "fixed_during_run": fixed,
            "unapplied_edits": unapplied}


# ------------------------------------------------------------------ check 6 (measured part): cost
TOKENS = ("input_tokens", "cached_input_tokens", "output_tokens")


def cost(recs, run_dir: Path | None = None) -> dict:
    def total(rs):
        t = {k: sum(int((r.get("cost") or {}).get(k) or 0) for r in rs) for k in TOKENS}
        t["model_seconds"] = round(sum(float((r.get("cost") or {}).get("model_seconds") or 0) for r in rs), 1)
        t["end_to_end_seconds"] = round(sum(float((r.get("cost") or {}).get("end_to_end_seconds") or 0) for r in rs), 1)
        return t

    done = [r for _, r in recs if r.get("status") == "committed"]
    nv = sum(len(r["loci"]) for r in done)
    comp = {"passages": len(done), "verses": nv, **total(done)}
    comp["per_verse"] = {k: round(comp[k] / nv, 1) for k in (*TOKENS, "model_seconds", "end_to_end_seconds")} if nv else None
    run = {"passages": len(recs), "verses": sum(len(r["loci"]) for _, r in recs), **total([r for _, r in recs])}
    run["not_completed"] = sorted(d.name for d, r in recs if r.get("status") != "committed")
    extra = {k: 0 for k in (*TOKENS, "model_seconds")}
    if run_dir is not None:
        for ck_p in list(Path(run_dir).glob("chapter/*/calls/[0-9][0-9]-*.json")) + \
                list(Path(run_dir).glob("book/calls/[0-9][0-9]-*.json")):
            u = S.usage_total(json.loads(ck_p.read_text(encoding="utf-8")))
            for k in TOKENS:
                extra[k] += u[k]
            extra["model_seconds"] += u["seconds"]
        rep = Path(run_dir) / "report.json"
        if rep.exists():
            run["run_end_to_end_seconds"] = (json.loads(rep.read_text(encoding="utf-8")).get("cost") or {}).get(
                "run_end_to_end_seconds")
    run["consistency_calls"] = {k: round(v, 1) for k, v in extra.items()}
    for k in TOKENS:
        run[k] += extra[k]
    run["model_seconds"] = round(run["model_seconds"] + extra["model_seconds"], 1)
    return {"completed": comp, "run": run,
            "note": "end_to_end_seconds per passage is its last invocation (a resumed passage reuses its calls); "
                    "tokens and model seconds of reused calls are counted once, from their checkpoints"}


# ------------------------------------------------------------------ check 1: the blind packet
def baseline_lines(name: str = "A") -> dict:
    """'A': the 2026-11-10 text-only experiment arm; any other name: run/<name>/baseline.json (baseline.py)."""
    b = RUNS / name / "baseline.json"
    if name != "A":
        return json.loads(b.read_text(encoding="utf-8"))["verses"]
    f = {"A": "out_A_text_only.txt"}[name]
    raw = (EXP / f).read_text(encoding="utf-8")
    d = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
    return {v["locus"]: v for v in d["verses"]}


def _second_text(v: dict) -> str | None:
    sec = v.get("second")
    if isinstance(sec, dict):
        return sec.get("line")
    return sec if isinstance(sec, str) and sec.strip() else None


def blind_packet(lines: dict, base: dict, loci: list[str], seed: int = 11, verse_text=None) -> tuple[str, dict]:
    rnd = random.Random(seed)
    if verse_text is None:
        import compile as CP
        verse_text = lambda loc: CP.verse_packet(loc)["iast"]  # noqa: E731
    out, key = ["# Blind comparison\n"], {}
    for loc in loci:
        if loc not in lines or loc not in base:
            continue
        vs = [("pipeline", lines[loc]), ("baseline", base[loc])]
        rnd.shuffle(vs)
        key[loc] = {chr(80 + j): who for j, (who, _) in enumerate(vs)}
        out.append(f"## {loc}\n\n{verse_text(loc)}\n")
        for j, (_, v) in enumerate(vs):
            out.append(f"**Version {chr(80 + j)}**: {v.get('line')}\n\n  word by word: {v.get('slotted')}\n")
            sec = _second_text(v)
            if sec:
                out.append(f"  second line (the other reading of a fork): {sec}\n")
    return "\n".join(out), key


# ------------------------------------------------------------------ the gold scorer
def _fold(s: str) -> str:
    return unicodedata.normalize("NFC", s or "").lower()


def key_hit(keys, texts) -> bool:
    """A key matches at a word start (a prefix match); '=key' must match a whole word (gold README)."""
    for t in texts:
        t = _fold(t)
        for k in keys:
            k = _fold(k)
            pat = rf"(?<!\w){re.escape(k[1:])}(?!\w)" if k.startswith("=") else rf"(?<!\w){re.escape(k)}"
            if k.strip("=") and re.search(pat, t):
                return True
    return False


TOK = re.compile(r"√?[^\W\d_]+")


def _toks(s: str) -> set:
    return {t for t in TOK.findall(_fold(s)) if len(t.strip("√")) > 1}


def auto_map(readings: list[str], options: list[dict]) -> list[list[str] | None]:
    """Each reading -> [option id] when exactly one option holds every token that tells the options apart which
    the reading names; else None (unmapped)."""
    otoks = [_toks((o.get("reading") or "") + " " + json.dumps(o.get("analysis"), ensure_ascii=False)) for o in options]
    if len(otoks) < 2:
        return [None for _ in readings]
    disc = set().union(*otoks) - set.intersection(*otoks)
    out = []
    for rd in readings:
        t = _toks(rd) & disc
        hits = [o["option_id"] for o, ot in zip(options, otoks) if t and t <= ot]
        out.append(hits if len(hits) == 1 else None)
    return out


def _gold_words(fid: str) -> tuple[str, set] | None:
    m = re.match(r"^(\d+\.\d+)#(\d+)(?:-(\d+))?", fid)
    if not m:
        return None
    a = int(m.group(2))
    return m.group(1), set(range(a, int(m.group(3) or a) + 1))


def _slots(slotted: str | None) -> dict:
    return {int(m.group(1)): m.group(2) for m in K.SLOT.finditer(slotted or "")}


def score_gold(run: str, gold_path: Path = GOLD, runs_dir: Path = RUNS, option_map: dict | None = None) -> dict:
    gold = json.loads(Path(gold_path).read_text(encoding="utf-8"))["verses"]
    recs = records(run, list(gold), runs_dir)
    by_locus = {loc: (d, r) for d, r in recs for loc in r["loci"]}
    om = option_map or {}
    forks, senses, echoes = [], [], []
    for loc in sorted(gold, key=_lk):
        if loc not in by_locus:
            continue
        d, r = by_locus[loc]
        prep = next((v for v in (r.get("prepared") or {}).get("verses", []) if v["locus"] == loc), None)
        m1 = r.get("m1") or {}
        chosen = {f["fork_id"]: set(f["chosen_option_ids"]) for f in m1.get("forks") or []}
        fin = next((v for v in (r.get("final") or {}).get("verses", []) if v["locus"] == loc), None)
        g = gold[loc]
        # forks
        for f in g.get("forks") or []:
            gw = _gold_words(f["id"])
            pf = [x for x in (prep or {}).get("forks") or [] if gw and x["ref"]["i"] in gw[1]]
            item = {"id": f["id"], "locus": loc}
            if not pf:
                forks.append({**item, "status": "not_offered"})
                continue
            options = [o for x in pf for o in x["options"]]
            mp = om.get(f["id"])
            acc = mp["acceptable"] if mp else auto_map(f["acceptable"], options)
            rej = mp.get("rejected", []) if mp else auto_map(f.get("rejected") or [], options)
            A = {o for x in acc if x for o in x}
            R = {o for x in rej if x for o in x}
            unmapped = sum(1 for x in list(acc) + list(rej) if not x)
            c = set().union(*(chosen.get(x["fork_id"], set()) for x in pf))
            item.update({"basis": "option_map" if mp else "auto", "unmapped_readings": unmapped,
                         "mapped_acceptable": sum(1 for x in acc if x)})
            if not c:
                st = "unanswered"
            elif c & R:
                st = "wrong"
            elif c <= A:
                need = [set(x) for x in acc if x]
                st = "partial" if f.get("both_valid") and not all(x & c for x in need) else "right"
            elif unmapped == 0:
                st = "wrong"
            else:
                st = "unmapped"
            forks.append({**item, "status": st})
        # senses
        slots = [_slots((fin or {}).get("slotted")), _slots(((fin or {}).get("second") or {}).get("slotted")
                                                           if isinstance((fin or {}).get("second"), dict) else None)]
        cited = r.get("cited_senses") or {}
        for n, s in enumerate(g.get("senses") or []):
            item = {"locus": loc, "n": n, "i": s["i"], "member_path": s["member_path"]}
            if s["i"] is None:
                texts = [v.get("construal") or "" for v in m1.get("verses") or [] if v["locus"] == loc]
                senses.append({**item, "in_m1": key_hit(s["keys"], texts), "reaches_line": None})
                continue
            mine = [w for w in m1.get("words") or [] if w["ref"]["locus"] == loc and w["ref"]["i"] == s["i"]]
            m1_texts = [x["text"] for w in mine for x in w["active_senses"]] + \
                       [w.get(k) or "" for w in mine for k in ("root_image", "names_by")]
            decs = [x for x in (fin or {}).get("decisions") or [] if x["ref"]["i"] == s["i"]]
            line_texts = [(cited.get(x.get("sense_cited") or "") or {}).get("text") or "" for x in decs] + \
                         [sl.get(s["i"], "") for sl in slots]
            kept = bool(decs) and all(x.get("how") == "keep" for x in decs if not x["ref"].get("member_path")) and \
                any(not x["ref"].get("member_path") for x in decs)
            # a word kept in Sanskrit carries its meaning as the word itself (and its card): not scored for the line
            senses.append({**item, "in_m1": key_hit(s["keys"], m1_texts),
                           "reaches_line": None if kept else key_hit(s["keys"], line_texts), "kept": kept})
        # echoes
        fe = [{x["i"] for x in e["refs"]} for e in ((prep or {}).get("form_facts") or {}).get("echoes") or []]
        for n, e in enumerate(g.get("echoes") or []):
            ws = set(e["words"])
            texts = [slots[0].get(i, "") for i in sorted(ws)]
            echoes.append({"locus": loc, "n": n, "kind": e["kind"], "found": any(ws <= x for x in fe),
                           "kept": bool(fin) and all(texts) and C.shares_stem(texts)})

    def count(items, key, values):
        return {v: sum(1 for x in items if x.get(key) == v) for v in values}

    return {"run": run, "loci_scored": sorted({x["locus"] for x in forks + senses + echoes}, key=_lk),
            "forks": {"total": len(forks), **count(forks, "status", ("right", "partial", "wrong", "unmapped",
                                                                     "unanswered", "not_offered")), "items": forks},
            "senses": {"total": len(senses), "in_m1": sum(1 for x in senses if x["in_m1"]),
                       "reaches_line": sum(1 for x in senses if x["reaches_line"]),
                       "kept_sanskrit": sum(1 for x in senses if x.get("kept")),
                       "line_scored": sum(1 for x in senses if x["reaches_line"] is not None),
                       "role_entries": sum(1 for x in senses if x["i"] is None), "items": senses},
            "echoes": {"total": len(echoes), "found": sum(1 for x in echoes if x["found"]),
                       "kept": sum(1 for x in echoes if x["kept"]),
                       "same_root": sum(1 for x in echoes if x["kind"] == "same root"),
                       "same_root_found": sum(1 for x in echoes if x["kind"] == "same root" and x["found"]),
                       "items": echoes}}


# ------------------------------------------------------------------ the command
def report(run: str, loci: list[str], runs_dir: Path = RUNS, policy: dict | None = None) -> dict:
    recs = records(run, loci, runs_dir)
    lines = final_lines(recs)
    return {"verses_done": sorted(lines, key=_lk), "verses_wanted": loci,
            "owner_rows": check_owner_rows(recs, policy), **check_prompts(recs), **check_records(recs),
            "cost": cost(recs, Path(runs_dir) / run)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--loci", default="7.1-7.12")
    ap.add_argument("--baseline", default="A")
    ap.add_argument("--gold", type=Path, default=None, help="score M1 and the lines against this gold file")
    ap.add_argument("--option-map", type=Path, default=None)
    a = ap.parse_args(argv)
    loci = loci_range(a.loci)
    rep = report(a.run, loci)
    out = RUNS / a.run / "milestone"
    out.mkdir(parents=True, exist_ok=True)
    S.write_atomic(out / "checks.json", json.dumps(rep, ensure_ascii=False, indent=1))
    lines = final_lines(records(a.run, loci))
    pkt, key = blind_packet(lines, baseline_lines(a.baseline), loci)
    S.write_atomic(out / "blind_packet.md", pkt)
    S.write_atomic(out / "blind_key.json", json.dumps(key, indent=1))
    if a.gold:
        om = json.loads(a.option_map.read_text(encoding="utf-8")) if a.option_map else None
        sc = score_gold(a.run, a.gold, option_map=om)
        S.write_atomic(out / "gold_score.json", json.dumps(sc, ensure_ascii=False, indent=1))
        rep["gold"] = {k: ({x: y for x, y in v.items() if x != "items"} if isinstance(v, dict) else v)
                       for k, v in sc.items()}
    print(json.dumps({k: (v if not isinstance(v, list) else {"n": len(v), "first": v[:3]}) for k, v in rep.items()},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
