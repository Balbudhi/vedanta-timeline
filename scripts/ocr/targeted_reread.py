#!/usr/bin/env python3
"""Targeted second read: an independent model re-reads only the suspect lines of a page OCR.

  build    For each first-read page (scan_ocr_openrouter.py JSON) pick suspect body lines
           (lines carrying a model-reported doubt that is not about punctuation/spacing),
           locate each line on the image via Tesseract TSV line boxes (monotone alignment by
           text similarity), crop it, and pack crops into numbered strip sheets (one sheet =
           one request). Writes sheets/*.png and sheets.json (sheet -> [(page, line, crop box)]).
  run      Send each sheet to the second model; same cache/ledger/cap discipline as
           scan_ocr_openrouter.py (it reuses that module's Ledger and key reader).
  compare  Word-level diff of first read vs second read per line -> disagreements.jsonl.
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures as cf
import csv
import difflib
import glob
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import scan_ocr_openrouter as base  # noqa: E402

DEVA = re.compile(r"[ऀ-ॿ]")
SKIP_REASON = re.compile(r"space|punctuation|danda|daṇḍa|hyphen|comma|quotation", re.I)

PROMPT = """Each numbered strip in this image is one printed line cut from a page of a Sanskrit \
book in Devanāgarī ({work}). The number at the left of each strip is its label, not part \
of the text. Strips may show slivers of the lines above or below; transcribe only the one \
complete central line of each strip.

Rules: transcribe exactly what is printed, as Unicode Devanāgarī, including danda, numerals, \
quotation marks, brackets, avagraha and line-end hyphens. Do NOT normalise, correct, or \
complete words that run on from the previous or next line. Where a reading is doubtful, give \
your best reading and list the alternatives, ranked by Sanskrit grammar and sense. Read every \
strip; do not skip or merge strips. Recheck each strip against your transcription.

Return ONLY JSON: {{"strips": [{{"n": <label>, "text": "<line>", "doubts": [{{"span": "<text>", \
"alternatives": ["..."]}}]}}, ...]}} with exactly {count} entries, labels 1..{count}."""


def latest_pages(resp_dir: Path) -> dict[str, dict]:
    latest: dict[str, Path] = {}
    for p in sorted(resp_dir.glob("*.json"), key=lambda q: q.stat().st_mtime):
        latest[p.name.split(".")[0]] = p
    out = {}
    for stem, p in latest.items():
        rec = json.loads(p.read_text())
        if rec["page"]:
            out[stem] = rec["page"]
    return out


def tsv_lines(tsv: Path) -> list[dict]:
    """Tesseract level-4 (line) boxes with their recognised text, top to bottom."""
    rows = list(csv.DictReader(open(tsv, encoding="utf-8", errors="ignore"), delimiter="\t",
                               quoting=csv.QUOTE_NONE))
    lines: dict[tuple, dict] = {}
    for r in rows:
        try:
            lvl = int(r["level"])
        except (KeyError, ValueError):
            continue
        key = (r["page_num"], r["block_num"], r["par_num"], r["line_num"])
        if lvl == 4:
            lines[key] = {"box": (int(r["left"]), int(r["top"]), int(r["left"]) + int(r["width"]),
                                  int(r["top"]) + int(r["height"])), "text": ""}
        elif lvl == 5 and key in lines:
            lines[key]["text"] += (r.get("text") or "") + " "
    segs = sorted((v for v in lines.values() if len(DEVA.findall(v["text"])) >= 2),
                  key=lambda v: v["box"][1])
    # Tesseract may split one printed line into several segments: merge segments whose
    # vertical extents overlap by more than half of the shorter one.
    rows: list[dict] = []
    for s in segs:
        l, t, r, b = s["box"]
        for row in rows:
            rl, rt, rr, rb = row["box"]
            if min(b, rb) - max(t, rt) > 0.5 * min(b - t, rb - rt):
                row["parts"].append(s)
                row["box"] = (min(l, rl), min(t, rt), max(r, rr), max(b, rb))
                break
        else:
            rows.append({"box": (l, t, r, b), "parts": [s]})
    for row in rows:
        row["text"] = " ".join(p["text"] for p in sorted(row["parts"], key=lambda p: p["box"][0]))
    return sorted(rows, key=lambda v: v["box"][1])


def align(first: list[str], tess: list[dict]) -> dict[int, int]:
    """Monotone alignment of first-read lines to Tesseract lines maximising similarity."""
    n, m = len(first), len(tess)
    sim = [[difflib.SequenceMatcher(None, re.sub(r"\s", "", a), re.sub(r"\s", "", b["text"]),
                                    autojunk=False).ratio() for b in tess] for a in first]
    # dp[i][j]: best score aligning first[:i] with tess[:j]
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    bt = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            best, arg = dp[i - 1][j], "up"
            if dp[i][j - 1] > best:
                best, arg = dp[i][j - 1], "left"
            if dp[i - 1][j - 1] + sim[i - 1][j - 1] > best:
                best, arg = dp[i - 1][j - 1] + sim[i - 1][j - 1], "diag"
            dp[i][j], bt[i][j] = best, arg
    pairs, i, j = {}, n, m
    while i > 0 and j > 0:
        a = bt[i][j]
        if a == "diag":
            if sim[i - 1][j - 1] >= 0.35:
                pairs[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif a == "up":
            i -= 1
        else:
            j -= 1
    return pairs


def cmd_build(args) -> None:
    from PIL import Image, ImageDraw, ImageFont
    pages = latest_pages(args.first)
    items = []  # (stem, line_index0, box)
    unlocated = []
    for stem in sorted(pages):
        pg = pages[stem]
        want = set()
        for u in pg["uncertain"]:
            li = u.get("line")
            if not isinstance(li, int) or not 0 < li <= len(pg["lines"]):
                continue
            if pg["lines"][li - 1].startswith("@F") or SKIP_REASON.search(u.get("reason", "")):
                continue
            want.add(li - 1)
        if not want:
            continue
        clean = [re.sub(r"^@[SHF] ", "", l) for l in pg["lines"]]
        if not (args.tsv / f"{stem}.tsv").exists():
            unlocated.extend((stem, i) for i in sorted(want))
            continue
        tess = tsv_lines(args.tsv / f"{stem}.tsv")
        pairs = align(clean, tess)
        for i in sorted(want):
            if i in pairs:
                items.append((stem, i, tess[pairs[i]]["box"]))
            else:
                unlocated.append((stem, i))
    args.out.mkdir(parents=True, exist_ok=True)
    sheets = []
    font = ImageFont.load_default(size=36) if hasattr(ImageFont, "load_default") else None
    for k in range(0, len(items), args.per_sheet):
        chunk = items[k:k + args.per_sheet]
        crops = []
        for stem, i, (l, t, r, b) in chunk:
            im = Image.open(args.images / f"{stem}.png").convert("L")
            pad = max(6, (b - t) // 5)
            crops.append(im.crop((max(0, l - 20), max(0, t - pad), min(im.width, r + 20),
                                  min(im.height, b + pad))))
        w = max(c.width for c in crops) + 90
        h = sum(c.height + 24 for c in crops)
        sheet = Image.new("L", (w, h), 255)
        draw, y = ImageDraw.Draw(sheet), 0
        for n, c in enumerate(crops, 1):
            draw.text((8, y + c.height // 2 - 18), str(n), fill=0, font=font)
            sheet.paste(c, (90, y))
            draw.line((0, y + c.height + 12, w, y + c.height + 12), fill=160, width=2)
            y += c.height + 24
        name = f"sheet-{k // args.per_sheet:04d}.png"
        sheet.save(args.out / name)
        sheets.append({"sheet": name, "lines": [[s, i, list(bx)] for s, i, bx in chunk]})
    (args.out / "sheets.json").write_text(json.dumps({"sheets": sheets, "unlocated": unlocated}, indent=1))
    print(json.dumps({"lines": len(items), "unlocated": len(unlocated), "sheets": len(sheets)}))


def run_sheet(sheet: dict, args, key: str, ledger) -> dict:
    img = args.sheets / sheet["sheet"]
    count = len(sheet["lines"])
    body = {
        "model": args.model, "provider": {"allow_fallbacks": False},
        "reasoning": {"effort": args.effort}, "max_tokens": args.max_tokens, "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT.format(work=args.work, count=count)},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," +
                                                base64.b64encode(img.read_bytes()).decode()}}]}],
    }
    raw = json.dumps(body, sort_keys=True).encode()
    rid = hashlib.sha256(raw).hexdigest()[:16]
    cache = args.run_dir / "responses" / f"{img.stem}.{rid}.json"
    if cache.exists():
        return {"sheet": img.stem, "cached": True, **json.loads(cache.read_text())["summary"]}
    pin, pout = base.PRICES[args.model]
    worst = 4000 * pin + args.max_tokens * pout
    lkey = f"{args.model}:{img.stem}:{rid}"
    if not ledger.reserve(lkey, worst):
        return {"sheet": img.stem, "error": "cap would be exceeded; not dispatched"}
    req = urllib.request.Request(base.API, data=raw, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=args.timeout) as resp:
            answer = json.load(resp)
    except urllib.error.HTTPError as exc:
        if exc.code in (400, 401, 402, 403, 429):  # refused before inference: not charged
            ledger.settle(lkey, 0.0, kind="release")
        return {"sheet": img.stem, "error": f"HTTP {exc.code}"}
    except (urllib.error.URLError, TimeoutError) as exc:
        return {"sheet": img.stem, "error": f"transport: {exc}; reservation kept"}
    usage = answer.get("usage", {})
    cost = float(usage.get("cost", worst))
    ledger.settle(lkey, cost)
    choice = (answer.get("choices") or [{}])[0]
    content = (choice.get("message") or {}).get("content") or ""
    summary = {"cost": cost, "seconds": round(time.time() - t0, 1), "finish": choice.get("finish_reason"),
               "completion_tokens": usage.get("completion_tokens"),
               "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")}
    try:
        parsed = base.parse_content(content)
        strips = parsed["strips"]
        ok = sorted(s["n"] for s in strips) == list(range(1, count + 1))
        summary["problems"] = [] if ok else ["strip labels do not match"]
    except (json.JSONDecodeError, KeyError, TypeError, IndexError) as exc:
        parsed, summary["problems"] = None, [f"unparseable: {exc}"]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"summary": summary, "parsed": parsed, "raw_content": content,
                                 "sheet": sheet}, ensure_ascii=False, indent=1))
    return {"sheet": img.stem, **summary}


def cmd_run(args) -> None:
    key = base.read_key()
    ledger = base.Ledger(args.run_dir / "ledger.jsonl", args.cap)
    meta = json.loads((args.sheets / "sheets.json").read_text())["sheets"]
    if args.only:
        meta = [s for s in meta if s["sheet"] in set(args.only)]
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for res in pool.map(lambda s: run_sheet(s, args, key, ledger), meta):
            print(json.dumps(res, ensure_ascii=False), flush=True)
    print(json.dumps({"ledger_settled_usd": round(ledger.spent(), 4)}))


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"^@[SHF] ", "", s.replace("॰", "०"))).strip()


def cmd_compare(args) -> None:
    pages = latest_pages(args.first)
    out, agree, total = [], 0, 0
    for p in sorted((args.run_dir / "responses").glob("*.json"), key=lambda q: q.stat().st_mtime):
        rec = json.loads(p.read_text())
        if not rec["parsed"]:
            continue
        by_n = {s["n"]: s for s in rec["parsed"]["strips"]}
        for n, (stem, i, _box) in enumerate(rec["sheet"]["lines"], 1):
            total += 1
            first = norm(pages[stem]["lines"][i])
            second = norm(by_n.get(n, {}).get("text", ""))
            if first.replace(" ", "") == second.replace(" ", ""):
                agree += 1
                continue
            fw, sw = first.split(), second.split()
            diffs = [(" ".join(fw[a:b]), " ".join(sw[c:d])) for op, a, b, c, d in
                     difflib.SequenceMatcher(None, fw, sw, autojunk=False).get_opcodes() if op != "equal"]
            doubts = [u for u in pages[stem]["uncertain"] if u.get("line") == i + 1]
            out.append({"scan": stem, "line": i + 1, "first": first, "second": second, "diffs": diffs,
                        "first_doubts": doubts, "second_doubts": by_n.get(n, {}).get("doubts", [])})
    args.out.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n")
    print(json.dumps({"lines": total, "identical": agree, "disagree": len(out)}))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--first", type=Path, required=True, help="first-read responses dir")
    b.add_argument("--tsv", type=Path, required=True)
    b.add_argument("--images", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--per-sheet", type=int, default=15)
    r = sub.add_parser("run")
    r.add_argument("--sheets", type=Path, required=True)
    r.add_argument("--run-dir", type=Path, required=True)
    r.add_argument("--model", choices=sorted(base.PRICES), required=True)
    r.add_argument("--work", required=True)
    r.add_argument("--cap", type=float, required=True)
    r.add_argument("--effort", default="high")
    r.add_argument("--max-tokens", type=int, default=48000)
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--timeout", type=float, default=900)
    r.add_argument("--only", nargs="*")
    c = sub.add_parser("compare")
    c.add_argument("--first", type=Path, required=True)
    c.add_argument("--run-dir", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    {"build": cmd_build, "run": cmd_run, "compare": cmd_compare}[args.cmd](args)


if __name__ == "__main__":
    main()
