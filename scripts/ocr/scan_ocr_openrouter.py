#!/usr/bin/env python3
"""Transcribe scanned Sanskrit book pages with a vision model on OpenRouter.

Pipeline (each step is a subcommand; all state lives under --run-dir):

  split     spread PNGs (two book pages side by side) -> one PNG per book page.
            The gutter is the lowest-ink column in the middle band.
  run       one request per page image, cached by request hash, with a
            reserve-before-dispatch ledger and a hard dollar cap.
  assemble  validated page JSON -> one page-tagged text file plus an
            uncertainty list for human review.

The model is told to transcribe exactly what is printed and to report every
doubtful reading with alternatives; the reviewer (not the model) decides.
The credential is read from the owner-only key file at request time
(/Users/eeshan/Dev/AGENTS.md); it is never printed or logged.
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures as cf
import fcntl
import hashlib
import io
import json
import os
import stat
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

KEY_FILE = Path("/Users/eeshan/Dev/.axiom_openrouter.key")
API = "https://openrouter.ai/api/v1/chat/completions"
# USD per token (sync), from https://openrouter.ai/api/v1/models on 2026-12-01.
PRICES = {
    "google/gemini-4-neon": (3e-6, 15e-6),
    "google/gemini-4-argon": (4e-6, 20e-6),
    "google/gemini-4-hydrogen": (1.5e-6, 7.5e-6),
    "google/gemini-3.8-flash": (0.825e-6, 4.125e-6),
    "google/gemini-3.5-flash": (1.5e-6, 9e-6),
}
IMAGE_TOKEN_ALLOWANCE = 4000  # generous upper bound on input tokens per page image

PROMPT = """You are transcribing one printed page of a Sanskrit book set in Devanāgarī: \
{work}. Your transcription will be checked by a Sanskritist, who needs to know exactly \
where you were unsure.

Rules:
1. Transcribe EVERYTHING printed on the page, in reading order, as Unicode Devanāgarī: \
running head, page number, body text, sūtra lines, verse lines, footnotes. Read every line; \
do not skip, summarise, or paraphrase. Do not translate.
2. Reproduce the printed text exactly, including danda (।) and double danda (॥), numerals, \
quotation marks, brackets, footnote markers, avagraha, and hyphens at line ends. Keep one \
output line per printed line. Do NOT normalise spelling or sandhi, and do NOT correct the \
author or the editor, even where you think the print is wrong.
3. Where a reading is doubtful (faint ink, broken type, ambiguous conjunct, a probable \
misprint), transcribe your best reading in the text AND add an entry to "uncertain" with \
the exact span as you transcribed it, every plausible alternative reading, and a short \
reason. Use Sanskrit grammar, sandhi and the sense of the passage to rank the alternatives. \
Err on the side of reporting too many doubts rather than too few.
4. Mark structure by prefixing whole lines: "@S " for a line that is (or begins) a \
Brahmasūtra quoted as the sūtra being commented on (usually larger bold type, centred, \
ending in its number), "@H " for headings/colophons such as "इति ... पादः", "@F " for each \
footnote line. Leave other lines unprefixed.
5. Reread the page image against your transcription line by line before answering; check \
that the number of lines matches and that no line is missing or duplicated.

Return ONLY a JSON object, no prose, with exactly these keys:
{{"printed_page": "<page number as printed, Devanāgarī digits, or empty>",
 "running_head": "<running head text or empty>",
 "lines": ["<line 1>", "<line 2>", ...],
 "uncertain": [{{"span": "<exact text as it appears in lines>", "line": <1-based line index>, \
"alternatives": ["<alt>", ...], "reason": "<why>"}}],
 "page_notes": "<anything else the reviewer should know, e.g. damage, blank page, plate>"}}
"""


# ---------------------------------------------------------------- split

def split_spreads(src: Path, out: Path, band: tuple[float, float] = (0.40, 0.62)) -> None:
    """Split every spread PNG in src into <stem>-L.png and <stem>-R.png in out."""
    from PIL import Image
    import numpy as np

    out.mkdir(parents=True, exist_ok=True)
    for path in sorted(src.glob("*.png")):
        img = Image.open(path).convert("L")
        arr = np.asarray(img, dtype=np.float32)
        h, w = arr.shape
        lo, hi = int(w * band[0]), int(w * band[1])
        # Ink per column over the middle 80% of the height (skip top/bottom shadow).
        ink = (255.0 - arr[int(h * 0.1):int(h * 0.9), lo:hi]).sum(axis=0)
        # Smooth so a single bright column inside a text block cannot win.
        k = 25
        smooth = np.convolve(ink, np.ones(k) / k, mode="same")
        gutter = lo + int(smooth.argmin())
        img.crop((0, 0, gutter, h)).save(out / f"{path.stem}-L.png")
        img.crop((gutter, 0, w, h)).save(out / f"{path.stem}-R.png")


# ---------------------------------------------------------------- ledger

class Ledger:
    """Append-only JSONL ledger; reservation and settlement under a file lock."""

    def __init__(self, path: Path, cap: float):
        self.path, self.cap = path, cap
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)

    def _state(self) -> tuple[float, float]:
        settled = reserved = 0.0
        open_res: dict[str, float] = {}
        for line in self.path.read_text().splitlines():
            rec = json.loads(line)
            if rec["kind"] == "reserve":
                open_res[rec["key"]] = rec["usd"]
            elif rec["kind"] in ("settle", "release"):
                open_res.pop(rec["key"], None)
                settled += rec.get("usd", 0.0)
        reserved = sum(open_res.values())
        return settled, reserved

    def _append(self, rec: dict) -> None:
        with self.path.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")

    def reserve(self, key: str, usd: float) -> bool:
        with self.path.open("a") as lockfh:
            fcntl.flock(lockfh, fcntl.LOCK_EX)
            settled, reserved = self._state()
            if settled + reserved + usd > self.cap:
                return False
            self._append({"kind": "reserve", "key": key, "usd": usd, "t": time.time()})
            return True

    def settle(self, key: str, usd: float, kind: str = "settle") -> None:
        with self.path.open("a") as lockfh:
            fcntl.flock(lockfh, fcntl.LOCK_EX)
            self._append({"kind": kind, "key": key, "usd": usd, "t": time.time()})

    def spent(self) -> float:
        return self._state()[0]


# ---------------------------------------------------------------- requests

def read_key() -> str:
    mode = stat.S_IMODE(KEY_FILE.stat().st_mode)
    if mode & 0o077:
        raise SystemExit(f"refusing key file with permissions {mode:03o}")
    return KEY_FILE.read_text().strip()


def build_body(model: str, image: Path, work: str, max_tokens: int, effort: str) -> dict:
    data = base64.b64encode(image.read_bytes()).decode()
    return {
        "model": model,
        "provider": {"allow_fallbacks": False},
        "reasoning": {"effort": effort},
        "max_tokens": max_tokens,
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": PROMPT.format(work=work)},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{data}"}},
            ],
        }],
    }


def validate(page: dict) -> list[str]:
    """Return a list of schema problems (empty = valid)."""
    errs = []
    for key, typ in (("printed_page", str), ("running_head", str), ("lines", list),
                     ("uncertain", list), ("page_notes", str)):
        if not isinstance(page.get(key), typ):
            errs.append(f"{key} missing or not {typ.__name__}")
    if errs:
        return errs
    text = "\n".join(page["lines"])
    for i, u in enumerate(page["uncertain"]):
        if not isinstance(u, dict) or not isinstance(u.get("span"), str):
            errs.append(f"uncertain[{i}] malformed")
        elif u["span"] and u["span"] not in text:
            errs.append(f"uncertain[{i}] span not found in lines: {u['span']!r}")
    return errs


def parse_content(content: str) -> dict:
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(content)


def run_one(image: Path, args, key: str, ledger: Ledger) -> dict:
    body = build_body(args.model, image, args.work, args.max_tokens, args.effort)
    raw = json.dumps(body, sort_keys=True).encode()
    rid = hashlib.sha256(raw).hexdigest()[:16]
    cache = args.run_dir / "responses" / args.model.replace("/", "_") / f"{image.stem}.{rid}.json"
    if cache.exists():
        return {"image": image.stem, "cached": True, **json.loads(cache.read_text())["summary"]}
    pin, pout = PRICES[args.model]
    worst = IMAGE_TOKEN_ALLOWANCE * pin + 2000 * pin + args.max_tokens * pout
    lkey = f"{args.model}:{image.stem}:{rid}"
    if not ledger.reserve(lkey, worst):
        return {"image": image.stem, "error": "cap would be exceeded; not dispatched"}
    req = urllib.request.Request(API, data=raw, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=args.timeout) as resp:
            answer = json.load(resp)
    except (urllib.error.URLError, TimeoutError) as exc:
        # Ambiguous outcome: keep the reservation open (counted against the cap) and do
        # not retry automatically, per the no-duplicate rule.
        return {"image": image.stem, "error": f"transport: {exc}; reservation kept"}
    usage = answer.get("usage", {})
    cost = float(usage.get("cost", worst))
    ledger.settle(lkey, cost)
    choice = (answer.get("choices") or [{}])[0]
    content = (choice.get("message") or {}).get("content") or ""
    summary = {"cost": cost, "seconds": round(time.time() - t0, 1),
               "finish": choice.get("finish_reason"),
               "completion_tokens": usage.get("completion_tokens"),
               "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
               "provider": answer.get("provider"), "model": answer.get("model")}
    try:
        page = parse_content(content)
        summary["problems"] = validate(page)
    except (json.JSONDecodeError, IndexError) as exc:
        page, summary["problems"] = None, [f"unparseable: {exc}"]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"summary": summary, "page": page, "raw_content": content,
                                 "image": str(image)}, ensure_ascii=False, indent=1))
    return {"image": image.stem, **summary}


def cmd_run(args) -> None:
    key = read_key()
    ledger = Ledger(args.run_dir / "ledger.jsonl", args.cap)
    images = [Path(p) for p in args.images]
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for res in pool.map(lambda im: run_one(im, args, key, ledger), images):
            print(json.dumps(res, ensure_ascii=False), flush=True)
    print(json.dumps({"ledger_settled_usd": round(ledger.spent(), 4)}))


# ---------------------------------------------------------------- assemble

def cmd_assemble(args) -> None:
    resp_dir = args.run_dir / "responses" / args.model.replace("/", "_")
    latest: dict[str, Path] = {}
    for p in sorted(resp_dir.glob("*.json"), key=lambda q: q.stat().st_mtime):
        latest[p.name.split(".")[0]] = p
    out, review = [], []
    for stem in sorted(latest):
        rec = json.loads(latest[stem].read_text())
        page = rec["page"]
        if page is None:
            out.append(f"<<scan {stem}: NO VALID TRANSCRIPTION>>")
            continue
        out.append(f"<<scan {stem} | printed page {page['printed_page']}>>")
        out.extend(page["lines"])
        for u in page["uncertain"]:
            review.append({"scan": stem, "printed_page": page["printed_page"], **u})
        if page["page_notes"]:
            review.append({"scan": stem, "printed_page": page["printed_page"], "page_notes": page["page_notes"]})
    args.out.write_text("\n".join(out) + "\n")
    args.review.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in review) + "\n")
    print(json.dumps({"pages": len(latest), "review_items": len(review)}))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("split")
    s.add_argument("src", type=Path)
    s.add_argument("out", type=Path)
    r = sub.add_parser("run")
    r.add_argument("--run-dir", type=Path, required=True)
    r.add_argument("--model", choices=sorted(PRICES), required=True)
    r.add_argument("--work", required=True, help="title/edition, inserted in the prompt")
    r.add_argument("--cap", type=float, required=True, help="hard USD cap for this run dir")
    r.add_argument("--max-tokens", type=int, default=24000)
    r.add_argument("--effort", default="high")
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--timeout", type=float, default=900)
    r.add_argument("images", nargs="+")
    a = sub.add_parser("assemble")
    a.add_argument("--run-dir", type=Path, required=True)
    a.add_argument("--model", choices=sorted(PRICES), required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--review", type=Path, required=True)
    args = ap.parse_args()
    if args.cmd == "split":
        split_spreads(args.src, args.out)
    elif args.cmd == "run":
        cmd_run(args)
    else:
        cmd_assemble(args)


if __name__ == "__main__":
    main()
