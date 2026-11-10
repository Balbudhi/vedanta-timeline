#!/usr/bin/env python3
"""Evaluation of the English candidate lists (plan §7.1 T1): OLD (the lists on a run's cards) against
NEW (english_select.select), on hand-labelled chapter-15 content words.

    PY eval_candidates.py build-run [--run ch15-v5]                   # the real sample: every content word
                                                                      # and compound member of a run, with
                                                                      # select()'s input exactly as the pipeline
                                                                      # passes it (pipeline.select_words)
    PY eval_candidates.py [--sample F] run  [--split dev|test|all] [--show]   # metrics, OLD vs NEW
    PY eval_candidates.py [--sample F] pool [--split dev] [--top 25]  # scored pool, for labelling and fitting
    PY eval_candidates.py [--sample F] fit  [--split dev]             # logistic weights from labelled pool rows
    PY eval_candidates.py build --labels LABELS.txt [--run ch15-v4]   # the first sample (hand-written senses)

Samples (private, git-ignored) under internal/gita_pipeline/eval/: ch15v5_sample.json (default; the
meaning call's own senses and remembered words from ch15-v5, 2026-11-10) and ch15_sample.json (ch15-v4,
senses written by hand). Per item: `input` (the dict select() receives), `root`, `k` (6 for a word, 4
for a compound member, as the pipeline asks), `old` (the run card's list), and the labels:
`acceptable` (a right English word for the sense), `plausible` (other reasonable renderings) and `junk`;
`none` marks an item with no English word to find (a particle such as ca or nañ). Labels are judged
from the Sanskrit meaning and the English dictionaries (a private reference translation may be read as
one witness for recall; it never enters production code). A shown candidate is matched to the labels
exactly first, then by lemma; one that matches nothing is reported as unlabelled, and metrics are only
final when none is.

Metrics: junk rate = junk shown / shown (all items pooled); recall = items with an acceptable word
shown / items that have one; empty = items that have an acceptable word but got no list; mean shown; uncommon plausible words shown (single words below Zipf 3.0, the same
measure for both lists; NEW also reports its plausible words whose matched sense is register-tagged);
NEW latency per item. The sample is split by a hash of the input (identical inputs fall on one side)
into dev (used to tune the scorer) and test (held out), and both are reported.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import re
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[2]
EVAL = ROOT / "internal/gita_pipeline/eval"
SAMPLE = EVAL / "ch15v5_sample.json"
V4_SAMPLE = EVAL / "ch15_sample.json"
CLOSED = {"particle", "pronoun", "conjunction", "preposition", "interjection", "indeclinable"}
RUNS = ROOT / "internal/gita_pipeline/run"
RARE_TAGS = {"archaic", "obsolete", "rare", "literary", "poetic", "dated", "biblical"}


# ---------------------------------------------------------------- sample
def _records(run: str) -> dict[str, dict]:
    out = {}
    for f in glob.glob(str(RUNS / run / "translate" / "15.*.json")):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        mean = {(x["locus"], x["i"]): x for x in (d.get("meaning") or {}).get("words", [])}
        for v in d["card"]["verses"]:
            for w in v["words"]:
                out[f"{v['locus']}#{w['i']}"] = {"card": w, "meaning": mean.get((v["locus"], w["i"]), {})}
    return out


def _csv(s: str) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()]


def build(labels: Path, run: str) -> Path:
    """Sample = run records + hand labels. Labels file lines:
    id | words/pos; words/pos | acceptable, … | plausible, … | junk, …"""
    recs = _records(run)
    old = json.loads(SAMPLE.read_text(encoding="utf-8")) if SAMPLE.exists() else {"items": []}
    keep = {it["id"]: it for it in old["items"]}
    items = []
    for line in labels.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        wid, senses, acc, pl, junk = parts[0], parts[1], parts[2], parts[3], parts[4] if len(parts) > 4 else ""
        r = recs[wid]
        c, m = r["card"], r["meaning"]
        prev = keep.get(wid, {})
        items.append({
            "id": wid, "lemma": c.get("lemma"), "root": c.get("root"),
            "literal": m.get("literal"), "search": m.get("search"), "image": m.get("image"),
            "remembered": m.get("remembered") or [],
            "senses": [{"words": s.rsplit("/", 1)[0].strip(), "pos": s.rsplit("/", 1)[1].strip()}
                       for s in senses.split(";") if s.strip()],
            "old": [x["word"] for x in c.get("candidates") or []],
            "acceptable": sorted(set(_csv(acc)) | set(prev.get("acceptable", []))),
            "plausible": sorted(set(_csv(pl)) | set(prev.get("plausible", []))),
            "junk": sorted(set(_csv(junk)) | set(prev.get("junk", []))),
        })
    EVAL.mkdir(parents=True, exist_ok=True)
    SAMPLE.write_text(json.dumps({"run": run, "built": time.strftime("%Y-%m-%d"), "items": items},
                                 ensure_ascii=False, indent=1), encoding="utf-8")
    return SAMPLE


def _content(meaning: dict) -> bool:
    return any((s.get("pos") or "") not in CLOSED for s in meaning.get("senses") or [])


def build_run(run: str) -> Path:
    """The real sample: every content word of the run (input {senses, image, remembered, search}, its
    root, k 6) and every compound member (input {senses, remembered}, no root, k 4), exactly as
    pipeline.select_words passes them. Labels already given are kept (by id); new items are seeded from
    the first sample's labels for the same place, else for the same lemma."""
    recs = _records(run)
    prev = {it["id"]: it for it in json.loads(SAMPLE.read_text(encoding="utf-8"))["items"]} if SAMPLE.exists() else {}
    v4 = json.loads(V4_SAMPLE.read_text(encoding="utf-8"))["items"] if V4_SAMPLE.exists() else []
    v4_id = {it["id"]: it for it in v4}
    v4_lemma: dict[str, list] = {}
    for it in v4:
        v4_lemma.setdefault(it["lemma"], []).append(it)
    items = []

    def seed(iid, lemma):
        if iid in prev:
            return {k: prev[iid].get(k, []) for k in ("acceptable", "plausible", "junk")} | {"none": prev[iid].get("none", False)}
        src = [v4_id[iid]] if iid in v4_id else v4_lemma.get(lemma, [])
        return {k: sorted({x for it in src for x in it[k]}) for k in ("acceptable", "plausible", "junk")} | {"none": False}

    for wid, r in sorted(recs.items()):
        c, m = r["card"], r["meaning"]
        if c.get("class") != "content" or not m:
            continue
        inp = {"senses": m.get("senses") or [], "image": m.get("image"), "remembered": m.get("remembered") or [],
               "search": m.get("search") or ""}
        it = {"id": wid, "kind": "word", "lemma": c.get("lemma"), "literal": m.get("literal"), "input": inp,
              "root": c.get("root"), "k": 6, "old": [x["word"] for x in c.get("candidates") or []], **seed(wid, c.get("lemma"))}
        it["none"] = it["none"] or not _content(m)
        items.append(it)
        for i, mem in enumerate(m.get("members") or []):
            inp = {"senses": mem.get("senses") or [], "remembered": mem.get("remembered") or []}
            mid = f"{wid}/m{i}"
            it = {"id": mid, "kind": "member", "lemma": mem.get("stem"), "literal": m.get("literal"), "input": inp,
                  "root": None, "k": 4, "old": None, **seed(mid, mem.get("stem"))}
            it["none"] = it["none"] or not _content(mem)
            items.append(it)
    for it in items:
        it["key"] = json.dumps([it["input"], it["root"], it["k"]], sort_keys=True, ensure_ascii=False)
    SAMPLE.write_text(json.dumps({"run": run, "built": time.strftime("%Y-%m-%d"), "items": items},
                                 ensure_ascii=False, indent=1), encoding="utf-8")
    return SAMPLE


def split_of(key: str) -> str:
    return "dev" if int(hashlib.md5(key.encode()).hexdigest(), 16) % 2 == 0 else "test"


def _normalise(it: dict) -> dict:
    """A first-sample item (hand senses) in the real sample's shape."""
    if "input" not in it:
        it["input"] = {"senses": it["senses"], "image": it.get("image"), "remembered": it.get("remembered")}
        it.setdefault("k", 6)
        it.setdefault("key", it["id"])
        it.setdefault("none", False)
    return it


def load(split: str) -> list[dict]:
    items = [_normalise(it) for it in json.loads(SAMPLE.read_text(encoding="utf-8"))["items"]]
    return [it for it in items if split == "all" or split_of(it["key"]) == split]


# ---------------------------------------------------------------- matching
WRAP = re.compile(r"^(?:(?:i|we|they|he|she|it|you|one|the|a|an|and|by|in|with|than|having|has|have|had|been|"
                  r"is|are|was|were|be|to|do|does|did|should|must|after)\s+)+")


def _base(w: str) -> str:
    w = re.sub(r"\s+", " ", w.lower().strip())
    return WRAP.sub("", w).strip() or w


def _lemmas(w: str) -> set[str]:
    b = _base(w)
    out = {b}
    if " " not in b:
        try:
            from lemminflect import getAllLemmas
            for ls in getAllLemmas(b).values():
                out |= set(ls)
        except Exception:  # noqa: BLE001
            pass
    return out


def judge(word: str, it: dict) -> str:
    """'acceptable' | 'plausible' | 'junk' | 'unlabelled' (exact label first, then lemma)."""
    b = _base(word)
    for cls in ("acceptable", "plausible", "junk"):
        if b in {_base(x) for x in it[cls]}:
            return cls
    lw = _lemmas(word)
    for cls in ("acceptable", "plausible", "junk"):
        if any(lw & _lemmas(x) for x in it[cls]):
            return cls
    return "unlabelled"


def _rare(word: str) -> bool:
    """Uncommon now: a single word below Zipf 3.0 (the same measure for OLD and NEW lists)."""
    from wordfreq import zipf_frequency
    return " " not in word and zipf_frequency(word, "en") < 3.0


def metrics(lists: dict[str, list[str] | None], items: list[dict]) -> dict:
    items = [it for it in items if lists.get(it["id"]) is not None]
    shown = junk = unl = hit = empty = 0
    rare, missing, unlabelled, junk_words, empties = [], [], [], [], []
    has = [it for it in items if not it.get("none") and it["acceptable"]]
    for it in items:
        ws = lists[it["id"]]
        cls = [judge(w, it) for w in ws]
        shown += len(ws)
        junk += cls.count("junk")
        unl += cls.count("unlabelled")
        if it.get("none") or not it["acceptable"]:
            pass
        elif "acceptable" in cls:
            hit += 1
        else:
            missing.append(it["id"])
            if not ws:
                empty += 1
                empties.append(it["id"])
        unlabelled += [(it["id"], w) for w, c in zip(ws, cls) if c == "unlabelled"]
        junk_words += [(it["id"], w) for w, c in zip(ws, cls) if c == "junk"]
        rare += [w for w, c in zip(ws, cls) if c in ("acceptable", "plausible") and _rare(w)]
    n, nh = len(items), len(has)
    return {"words": n, "with_word": nh, "shown": shown, "mean_shown": round(shown / n, 2) if n else 0,
            "junk_rate": round(junk / shown, 3) if shown else 0.0, "junk": junk,
            "recall": round(hit / nh, 3) if nh else 0.0, "recall_hits": hit,
            "empty_rate": round(empty / nh, 3) if nh else 0.0, "empty": empties,
            "rare_plausible_shown": len(rare), "rare_words": sorted(set(rare)),
            "unlabelled": unlabelled, "junk_words": junk_words, "no_acceptable": missing}


def new_lists(items: list[dict]) -> tuple[dict, dict, list[float]]:
    import english_select as S
    out, full, times = {}, {}, []
    S.select({"senses": [{"words": "warm up", "pos": "verb"}]})  # load the index once, outside the timing
    for it in items:
        t = time.time()
        res = S.select(it["input"], root=it.get("root"), k=it.get("k", 6))
        times.append(time.time() - t)
        out[it["id"]] = [r["word"] for r in res]
        full[it["id"]] = res
    return out, full, times


def run(split: str) -> dict:
    items = load(split)
    old = {it["id"]: it["old"] for it in items}
    new, full, times = new_lists(items)
    tagged = sorted({r["word"] for it in items for r in full[it["id"]]
                     if r.get("register") in RARE_TAGS and judge(r["word"], it) != "junk"})
    rep = {"split": split, "sample": SAMPLE.name, "OLD": metrics(old, items), "NEW": metrics(new, items),
           "NEW_register_tagged_plausible": tagged,
           "latency_s": {"mean": round(statistics.mean(times), 2), "median": round(statistics.median(times), 2),
                         "max": round(max(times), 2)},
           "new_lists": full}
    EVAL.mkdir(parents=True, exist_ok=True)
    (EVAL / f"report-{SAMPLE.stem}-{split}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return rep


def pool(split: str, top: int) -> list[dict]:
    """Every word's scored pool (top N by the current scorer), with features and its label."""
    import english_select as S
    out = []
    for it in load(split):
        rows = S.select(it["input"], root=it.get("root"), debug=True)
        for r in rows[:top]:
            r["id"] = it["id"]
            r["label"] = judge(r["word"], it)
            out.append(r)
    (EVAL / f"pool-{SAMPLE.stem}-{split}.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, default=str),
                                              encoding="utf-8")
    return out


def fit(split: str, lam: float = 1.0) -> dict:
    """Logistic regression of 'plausible or acceptable' on the pool's features: Newton's method
    (IRLS) on standardised features with an L2 penalty `lam`, the FIXED terms as an offset; weights
    reported on the original scale. Unlabelled, antonym, bad-register and technical rows are skipped."""
    import numpy as np
    import english_select as S
    rows = json.loads((EVAL / f"pool-{SAMPLE.stem}-{split}.json").read_text(encoding="utf-8"))
    keys = [k for k in S.WEIGHTS if k != "bias" and k not in S.FIXED]
    data = [r for r in rows if r["label"] != "unlabelled" and not r["_antonym"] and not (r["bad"] or r["domain"])]
    off = np.array([sum(v * float(r[k]) for k, v in S.FIXED.items()) for r in data])  # fixed terms
    X = np.array([[float(r[k]) for k in keys] for r in data])
    y = np.array([0.0 if r["label"] == "junk" else 1.0 for r in data])
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    Z = np.hstack([np.ones((len(y), 1)), (X - mu) / sd])
    beta = np.zeros(Z.shape[1])
    pen = lam * np.eye(Z.shape[1])
    pen[0, 0] = 0.0
    for _ in range(50):
        p = 1 / (1 + np.exp(-(Z @ beta + off)))
        W = p * (1 - p)
        H = Z.T @ (Z * W[:, None]) + pen
        step = np.linalg.solve(H, Z.T @ (y - p) - pen @ beta)
        beta += step
        if np.abs(step).max() < 1e-8:
            break
    w = beta[1:] / sd
    b = beta[0] - float((beta[1:] * mu / sd).sum())
    p = 1 / (1 + np.exp(-(Z @ beta + off)))
    auc = float(((p[y == 1][:, None] > p[y == 0][None, :]).mean())) if 0 < y.sum() < len(y) else None
    return {"n": len(y), "positives": int(y.sum()), "auc": round(auc, 3) if auc else None,
            "weights": {"bias": round(float(b), 2), **{k: round(float(v), 2) for k, v in zip(keys, w)}},
            "standardised": {k: round(float(v), 2) for k, v in zip(keys, beta[1:])},
            "train_accuracy": round(float(((p >= 0.5) == (y == 1)).mean()), 3)}


def main(argv: list[str]) -> int:
    global SAMPLE
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--sample", type=Path, help="sample file (default ch15v5_sample.json under the eval folder)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    br = sub.add_parser("build-run")
    br.add_argument("--run", default="ch15-v5")
    b = sub.add_parser("build")
    b.add_argument("--labels", type=Path, required=True)
    b.add_argument("--run", default="ch15-v4")
    r = sub.add_parser("run")
    r.add_argument("--split", default="all", choices=["dev", "test", "all"])
    r.add_argument("--show", action="store_true", help="print each word's NEW list")
    p = sub.add_parser("pool")
    p.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    p.add_argument("--top", type=int, default=25)
    f = sub.add_parser("fit")
    f.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    a = ap.parse_args(argv)
    if a.sample:
        SAMPLE = a.sample if a.sample.is_absolute() else EVAL / a.sample
    if a.cmd == "build-run":
        print(build_run(a.run))
    elif a.cmd == "build":
        SAMPLE = V4_SAMPLE
        print(build(a.labels, a.run))
    elif a.cmd == "run":
        rep = run(a.split)
        for side in ("OLD", "NEW"):
            m = rep[side]
            print(f"{side}: items {m['words']} (with an English word {m['with_word']})  shown {m['shown']} "
                  f"(mean {m['mean_shown']})  junk {m['junk_rate']:.1%} ({m['junk']})  recall {m['recall']:.1%} "
                  f"({m['recall_hits']})  empty {m['empty_rate']:.1%} ({len(m['empty'])})  uncommon plausible "
                  f"{m['rare_plausible_shown']}  unlabelled {len(m['unlabelled'])}")
        print("NEW latency per word (s):", rep["latency_s"])
        print("NEW unlabelled:", rep["NEW"]["unlabelled"])
        print("NEW junk:", rep["NEW"]["junk_words"])
        print("NEW no acceptable:", rep["NEW"]["no_acceptable"])
        print("NEW empty:", rep["NEW"]["empty"])
        print("NEW uncommon words:", rep["NEW"]["rare_words"])
        print("NEW register-tagged (archaic, literary …) plausible words:", rep["NEW_register_tagged_plausible"])
        if a.show:
            items = {it["id"]: it for it in load(a.split)}
            for wid, res in rep["new_lists"].items():
                ss = "; ".join(x.get("words", "") for x in items[wid]["input"]["senses"])
                print(wid, ss, "::",
                      " | ".join(f"{x['word']}[{judge(x['word'], items[wid])[0]}]{x['score']}" for x in res))
    elif a.cmd == "pool":
        rows = pool(a.split, a.top)
        print(len(rows), "rows;", sum(r["label"] == "unlabelled" for r in rows), "unlabelled")
    else:
        print(json.dumps(fit(a.split), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
