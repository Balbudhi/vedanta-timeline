#!/usr/bin/env python3
"""Run the Gītā pipeline (DESIGN v2 §6; CRITIQUE_2_intent N6): prepare, call, check, write the library, resume.

    run.py --loci 7.1-7.12 [--run NAME] [--size 4] [--dry] [--retry]     passages of --size verses (or '7.1-7.3,7.4-7.7')
    run.py --chapter 7 [--run NAME]                                      the chapter, then its consistency pass
    run.py --loci 7.1-7.3 --export-next DIR                              ChatGPT mode: write the next pending prompt
    run.py --import DIR/answer.json                                      check that answer, run code, write the next one
    run.py --book [--run NAME]                                           the book-end consistency pass

Every call is a checkpoint (state.py): rerunning the same command resumes; a changed input re-runs that call and
everything after it. A passage that is blocked or pending stops the run (later passages read its library rows).
Rows are promoted to the book library only when every passage of the run committed (and, for --chapter, after
the consistency pass); never in a dry run. The report gives cost per completed passage and per run, model
seconds and end-to-end seconds separately.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import library as L  # noqa: E402
import session as SS  # noqa: E402
import state as S  # noqa: E402


def expand(spec: str) -> list[str]:
    """'7.1-7.4' -> ['7.1', '7.2', '7.3', '7.4']; '7.5' -> ['7.5']."""
    a, _, b = spec.partition("-")
    ch, v1 = a.split(".")
    v2 = b.split(".")[1] if b else v1
    if b and b.split(".")[0] != ch:
        raise ValueError(f"{spec}: a passage stays in one chapter")
    return [f"{ch}.{v}" for v in range(int(v1), int(v2) + 1)]


def plan(args, provider) -> list[list[str]]:
    if args.chapter is not None:
        loci = provider.chapter_loci(args.chapter)
    elif "," in args.loci:
        return [expand(x.strip()) for x in args.loci.split(",") if x.strip()]
    else:
        loci = expand(args.loci)
    return [loci[k:k + args.size] for k in range(0, len(loci), args.size)]


class NoCallModel:
    """Rebuilds passages from their checkpoints; any call that would be needed is refused."""

    def settings(self):
        return {"provider": "codex", "model": SS.MODEL, "effort": SS.EFFORT}

    def call(self, prompt, thread, meta):
        raise S.Blocked(f"{meta.get('passage')}: {meta['call_id']} is not in the checkpoints; run the passage first")


def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--loci")
    ap.add_argument("--chapter", type=int)
    ap.add_argument("--book", action="store_true")
    ap.add_argument("--run", default=None)
    ap.add_argument("--size", type=int, default=4)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--retry", action="store_true", help="re-pay a failed or outcome-unknown call")
    ap.add_argument("--export-next", dest="export_next", metavar="DIR")
    ap.add_argument("--import", dest="import_file", metavar="FILE")
    ap.add_argument("--no-promote", dest="promote", action="store_false")
    ap.add_argument("--rebase", action="store_true", help="promote although the book changed since the run pinned it")
    return ap


def main(argv=None, *, provider=None, model=None, runs_dir=SS.RUNS, book_path=None, policy=None) -> dict:
    t0 = time.time()
    args = parser().parse_args(argv)
    if args.import_file:
        answer = Path(args.import_file).resolve()
        saved = json.loads((answer.parent / "session.json").read_text(encoding="utf-8"))
        args = parser().parse_args(saved["argv"] + ["--retry"] * args.retry)
        model = model or SS.FileModel(Path(args.export_next), answer)
    elif args.export_next:
        d = Path(args.export_next)
        d.mkdir(parents=True, exist_ok=True)
        keep = list(argv if argv is not None else sys.argv[1:])
        S.write_atomic(d / "session.json", json.dumps({"argv": keep}, ensure_ascii=False))
        model = model or SS.FileModel(d)
    if not (args.loci or args.chapter is not None or args.book):
        parser().error("give --loci, --chapter or --book")
    book_path = Path(book_path or SS.BOOK_LIBRARY)
    provider = provider or SS.SourceProvider()
    model = model or SS.CodexModel()
    run = args.run or (f"ch{args.chapter}" if args.chapter is not None else
                       "book" if args.book and not args.loci else f"loci-{args.loci.replace(',', '_')}")
    run_dir = Path(runs_dir) / run
    report = {"run": run, "passages": [], "status": None}
    if args.book:
        report["book"] = book_pass(run_dir, provider, model, runs_dir, book_path, policy, args)
        report["status"] = "done"
        return finish(report, run_dir, t0, args.dry)
    passages = []
    for loci in plan(args, provider):
        p = SS.run_passage(loci, run, provider, model, runs_dir=runs_dir, dry=args.dry, retry=args.retry,
                           policy=policy, book_path=book_path)
        passages.append(p)
        report["passages"].append({"passage": p.pid, "status": p.record["status"], "blocked": p.record.get("blocked"),
                                   "pending_prompt": p.record.get("pending_prompt"), "cost": p.record["cost"]})
        if p.record["status"] in ("blocked", "pending"):
            report["status"] = p.record["status"]
            return finish(report, run_dir, t0, args.dry)
    if args.dry:
        report["status"] = "dry"
        return finish(report, run_dir, t0, True)
    if args.chapter is not None:
        rows = [r for r in L.RunLibrary(run_dir).rows().values()]
        report["consistency"] = SS.consistency_pass(f"chapter-{args.chapter}", passages, rows, model,
                                                    run_dir / "chapter" / str(args.chapter) / "calls", retry=args.retry)
        if any(p.record["status"] != "committed" for p in passages):
            report["status"] = "blocked"
            return finish(report, run_dir, t0, False)
    report["status"] = "committed"
    if args.promote:
        report["promotion"] = promote(run_dir, passages, book_path, policy, args.rebase)
    return finish(report, run_dir, t0, False)


def promote(run_dir: Path, passages, book_path: Path, policy, rebase: bool) -> dict:
    pins_p = run_dir / "run.json"
    pins = json.loads(pins_p.read_text(encoding="utf-8"))
    loci = {l for p in passages for l in p.loci}
    rows = [r for r in L.RunLibrary(run_dir).rows().values() if r["occurrence"].split("#")[0] in loci]
    rep = L.promote(rows, book_path, pinned_policy_sha=pins["policy_sha256"],
                    current_policy_sha=SS.K.sha256(SS.policy_data(policy)), pinned_book_sha=pins["book_sha256"],
                    rebase=rebase)
    if not rep["refused"]:
        pins["book_sha256"] = rep["book_sha256"]          # the run has now seen the book it wrote
        S.write_atomic(pins_p, json.dumps(pins, indent=1))
    return rep


def book_pass(run_dir, provider, model, runs_dir, book_path, policy, args) -> dict:
    """The book-end consistency pass: the same listing over the book library; the passages named by the rows are
    rebuilt from their checkpoints (no new calls) and edited through the same machinery, then re-promoted."""
    rows = list(L._load(book_path)["rows"].values())
    listing = L.consistency_listing(rows)
    if not listing:
        return {"listing": []}
    need = {(r["run"], r["occurrence"].split("#")[0]) for r in rows
            if any(r["key_id"] == k["key_id"] for k in listing)}
    passages, seen = [], set()
    for run, locus in sorted(need):
        for rec_p in sorted((Path(runs_dir) / run / "passages").glob("*/record.json")):
            rec = json.loads(rec_p.read_text(encoding="utf-8"))
            if locus in rec["loci"] and (run, rec["passage_id"]) not in seen:
                seen.add((run, rec["passage_id"]))
                passages.append(SS.run_passage(rec["loci"], run, provider, NoCallModel(), runs_dir=runs_dir,
                                               policy=policy, book_path=book_path, reuse_only=True))
    rep = SS.consistency_pass("book", passages, rows, model, Path(run_dir) / "book" / "calls", retry=args.retry)
    rep["promotions"] = {}
    for p in passages:
        if p.record["status"] == "committed":
            rep["promotions"][f"{p.run}/{p.pid}"] = promote(p.run_dir, [p], book_path, policy, rebase=True)
    return rep


def finish(report: dict, run_dir: Path, t0: float, dry: bool) -> dict:
    done = [x for x in report["passages"] if x["status"] == "committed"]
    tot = lambda k, xs: round(sum(x["cost"].get(k) or 0 for x in xs), 1)
    report["cost"] = {"completed_passages": len(done),
                      "per_completed_passage": [{"passage": x["passage"], **{k: x["cost"].get(k) for k in
                                                 ("input_tokens", "cached_input_tokens", "output_tokens",
                                                  "model_seconds", "prepare_seconds", "end_to_end_seconds")}}
                                                for x in done],
                      "run": {k: tot(k, report["passages"]) for k in ("input_tokens", "cached_input_tokens",
                                                                       "output_tokens", "model_seconds")},
                      "run_end_to_end_seconds": round(time.time() - t0, 1)}
    if not dry:
        S.write_atomic(run_dir / "report.json", json.dumps(report, ensure_ascii=False, indent=1))
    return report


if __name__ == "__main__":
    rep = main()
    print(json.dumps({k: rep[k] for k in ("run", "status", "cost")} |
                     {"passages": [{k: p[k] for k in ("passage", "status", "blocked", "pending_prompt")}
                                   for p in rep["passages"]]}, ensure_ascii=False, indent=1))
