#!/usr/bin/env python3
"""Turn a first-read page OCR plus a targeted second read into a reviewed reading text.

Decision order for every word-level disagreement between the first read (A) and the
second read (B) on a suspect line:
  R0  same letters, spacing/punctuation only           -> A
  R1  only ब/व, homorganic nasal vs anusvāra, or the
      doubled consonant after repha differ            -> the form attested in the corpus
                                                          vocabulary (tie -> A)
  R2  B equals an alternative A itself listed          -> B (two independent signals)
  R3  exactly one side attested in the vocabulary      -> that side
  else                                                 -> manual queue (reviewer decides)
Manual decisions (JSON list of {scan, line, old, new, note}) are applied next, then the
edition's errata ({page, wrong, right}), located on the printed page.

Usage:
  finalize_text.py queue    --first DIR --disagree JSONL --vocab JSON --out-auto JSON --out-queue JSONL
  finalize_text.py write    --first DIR --auto JSON --manual JSON --errata JSON --page-offset N
                            --header FILE --out TXT --log JSONL
"""
from __future__ import annotations

import argparse
import collections
import difflib
import json
import re
from pathlib import Path

TOK = re.compile(r"[ऀ-ॣॱ-ॿ]+")
PUNCT = re.compile(r"[\s,;:।॥.\-—–‘’“”\"'()\[\]०-९0-9]")


def latest_pages(resp_dir: Path) -> dict[str, dict]:
    latest: dict[str, Path] = {}
    for p in sorted(resp_dir.glob("*.json"), key=lambda q: q.stat().st_mtime):
        latest[p.name.split(".")[0]] = p
    return {s: json.loads(p.read_text())["page"] for s, p in latest.items()
            if json.loads(p.read_text())["page"]}


def ortho_key(s: str) -> str:
    s = s.replace("ब", "व")
    s = re.sub(r"[ङञणनम]्(?=[क-ह])", "ं", s)
    s = re.sub(r"र्([क-ह])्\1", r"र्\1", s)
    return PUNCT.sub("", s)


def negation_flip(a: str, b: str) -> bool:
    """True if the readings differ by a privative a(n)-/na- (meaning reversal risk)."""
    ka, kb = PUNCT.sub("", a), PUNCT.sub("", b)
    for x, y in ((ka, kb), (kb, ka)):
        for neg in ("ानं", "ान", "अन", "न", "अ", "ा"):
            if neg in x and x.replace(neg, "", 1) == y:
                return True
    return False


def attested(word: str, vocab: collections.Counter) -> int:
    return sum(vocab[t] for t in TOK.findall(word))


def cmd_queue(args) -> None:
    pages = latest_pages(args.first)
    vocab = collections.Counter(json.load(open(args.vocab)))
    book = collections.Counter(t for pg in pages.values() for l in pg["lines"] for t in TOK.findall(l))
    for t, c in book.items():
        if c >= 2:
            vocab[t] += c
    auto, queue = [], []
    seen = set()
    for line in open(args.disagree):
        d = json.loads(line)
        key = (d["scan"], d["line"])
        if key in seen:
            continue
        seen.add(key)
        alts = {a for u in d["first_doubts"] for a in (u.get("alternatives") or [])}
        alt_words = {w for a in alts for w in a.split()}
        pending = []
        for a, b in d["diffs"]:
            rule = choice = None
            if a and b and len(b) > 1.5 * len(a) + 10 or len(a) > 1.5 * len(b) + 10:
                pending.append([a, b])  # one read merged or dropped text: reviewer decides
                continue
            if PUNCT.sub("", a) == PUNCT.sub("", b):
                rule, choice = "R0", a
            elif a and b and ortho_key(a) == ortho_key(b):
                rule = "R1"
                choice = b if attested(b, vocab) > attested(a, vocab) else a
            elif b and (b in alts or (b in alt_words and len(b.split()) == 1)):
                rule, choice = "R2", b
            elif (a and b and len(a.split()) == 1 and len(b.split()) == 1
                  and abs(len(a) - len(b)) <= 2
                  and difflib.SequenceMatcher(None, a, b).ratio() >= 0.8
                  and not negation_flip(a, b)
                  and (attested(a, vocab) == 0) != (attested(b, vocab) == 0)):
                rule = "R3"
                choice = a if attested(a, vocab) else b
            if rule:
                auto.append({"scan": d["scan"], "line": d["line"], "old": a, "new": choice, "rule": rule,
                             "second": b})
            else:
                pending.append([a, b])
        if pending:
            queue.append({"scan": d["scan"], "line": d["line"], "first": d["first"], "second": d["second"],
                          "pending": pending, "first_doubts": [[u.get("span"), u.get("alternatives"),
                                                                 u.get("reason", "")[:120]] for u in d["first_doubts"]]})
    Path(args.out_auto).write_text(json.dumps(auto, ensure_ascii=False, indent=0))
    Path(args.out_queue).write_text("\n".join(json.dumps(q, ensure_ascii=False) for q in queue) + "\n")
    print(json.dumps({"auto": len(auto), "by_rule": collections.Counter(x["rule"] for x in auto),
                      "manual_lines": len(queue), "manual_items": sum(len(q["pending"]) for q in queue)}))


def replace_once(text: str, old: str, new: str) -> tuple[str, bool]:
    if not old:
        return text, False
    i = text.find(old)
    if i < 0:
        # tolerate spacing differences
        pat = r"\s*".join(map(re.escape, old.replace(" ", "")))
        m = re.search(pat, text)
        if not m:
            return text, False
        return text[:m.start()] + new + text[m.end():], True
    return text[:i] + new + text[i + len(old):], True


def cmd_write(args) -> None:
    pages = latest_pages(args.first)
    order = [s for s in sorted(pages) if s not in set(args.exclude or [])]
    log = []
    edits = collections.defaultdict(list)
    manual = json.load(open(args.manual))
    reviewed = {(e["scan"], e["line"], e["old"]) for e in manual}
    for src, entries in (("auto", json.load(open(args.auto))), ("manual", manual)):
        for e in entries:
            if e["old"] == e["new"]:
                continue
            if src == "auto" and (e["scan"], e["line"], e["old"]) in reviewed:
                continue  # the reviewer's decision on this span takes precedence
            edits[(e["scan"], e["line"])].append((src, e))
    errata = collections.defaultdict(list)
    for e in json.load(open(args.errata)):
        errata[e["page"]].append(e)
    out = [Path(args.header).read_text().rstrip("\n"), ""]
    for idx, stem in enumerate(order):
        pg = pages[stem]
        printed = idx + args.page_offset
        lines = list(pg["lines"])
        for (s, ln), es in edits.items():
            if s != stem:
                continue
            for src, e in es:
                new, ok = replace_once(lines[ln - 1], e["old"], e["new"])
                log.append({"scan": stem, "page": printed, "line": ln, "src": src, "rule": e.get("rule"),
                            "old": e["old"], "new": e["new"], "applied": ok, "note": e.get("note", "")})
                lines[ln - 1] = new
        for e in errata.get(printed, []):
            # apply on the stated line (window of +-2 lines, joined across line-end hyphens)
            n = int(str(e["line"]).split("-")[0].split(",")[0])
            lo, hi = max(0, n - 3), min(len(lines), n + 2)
            seg = "\n".join(lines[lo:hi])
            seg2, ok = replace_once(seg, e["wrong"], e["right"])
            if ok:
                lines[lo:hi] = seg2.split("\n")
            text = "\n".join(lines)
            log.append({"scan": stem, "page": printed, "src": "errata", "old": e["wrong"], "new": e["right"],
                        "applied": ok, "note": "" if ok else ("already correct in transcription"
                                                              if e["right"].replace(" ", "") in re.sub(r"-\n|\s", "", text)
                                                              else "not located")})
        text = "\n".join(lines)
        out.append(f"[p. {printed}]")
        for l in text.split("\n"):
            if l.startswith("@F "):
                out.append("    [fn] " + l[3:])
            elif l.startswith("@S "):
                out.append("§ " + l[3:])
            elif l.startswith("@H "):
                out.append(l[3:])
            else:
                out.append(l)
    Path(args.out).write_text("\n".join(out) + "\n")
    Path(args.log).write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in log) + "\n")
    print(json.dumps({"pages": len(order), "changes": len(log),
                      "not_applied": sum(1 for x in log if not x["applied"])}))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("queue")
    q.add_argument("--first", type=Path, required=True)
    q.add_argument("--disagree", required=True)
    q.add_argument("--vocab", required=True)
    q.add_argument("--out-auto", required=True)
    q.add_argument("--out-queue", required=True)
    w = sub.add_parser("write")
    w.add_argument("--first", type=Path, required=True)
    w.add_argument("--auto", required=True)
    w.add_argument("--manual", required=True)
    w.add_argument("--errata", required=True)
    w.add_argument("--page-offset", type=int, required=True)
    w.add_argument("--header", required=True)
    w.add_argument("--out", required=True)
    w.add_argument("--log", required=True)
    w.add_argument("--exclude", nargs="*", help="scan stems to leave out (e.g. a partial index page)")
    args = ap.parse_args()
    {"queue": cmd_queue, "write": cmd_write}[args.cmd](args)


if __name__ == "__main__":
    main()
