#!/usr/bin/env python3
"""Evaluation of the English candidate lists (plan §7.1 T1): OLD (pipeline.candidates, as shown on
the ch15-v4 cards) against NEW (english_select.select), on a hand-labelled sample of chapter-15
content words.

    PY eval_candidates.py build --labels LABELS.txt [--run ch15-v4]   # sample from the run + hand labels
    PY eval_candidates.py run   [--split dev|test|all] [--k 6]         # metrics, OLD vs NEW; unlabelled words
    PY eval_candidates.py pool  [--split dev] [--top 25]               # scored pool, for labelling and fitting
    PY eval_candidates.py fit   [--split dev]                          # logistic weights from labelled pool rows

The sample (private, git-ignored) is internal/gita_pipeline/eval/ch15_sample.json. Per word: the
run's meaning output (literal, search, image, remembered), the root, the senses with part of speech
derived by hand from the literal meaning, the OLD candidates, and the labels: `acceptable` (a right
English word for the sense), `plausible` (other reasonable renderings) and `junk`. Labels are judged
from the Sanskrit meaning and the English dictionaries (a private reference translation may be read as
one witness for recall; it never enters production code). A shown candidate is matched to the labels
exactly first, then by lemma; one that matches nothing is reported as unlabelled, and metrics are only
final when none is.

Metrics: junk rate = junk shown / shown (all words pooled); recall = words with an acceptable word
shown / words; mean shown; uncommon plausible words shown (single words below Zipf 3.0, the same
measure for both lists; NEW also reports its plausible words whose matched sense is register-tagged);
NEW latency per word. The sample is split by a hash of the word's id into dev (used to tune the
scorer) and test (held out), and both are reported.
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
SAMPLE = EVAL / "ch15_sample.json"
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


def split_of(wid: str) -> str:
    return "dev" if int(hashlib.md5(wid.encode()).hexdigest(), 16) % 2 == 0 else "test"


def load(split: str) -> list[dict]:
    items = json.loads(SAMPLE.read_text(encoding="utf-8"))["items"]
    return [it for it in items if split == "all" or split_of(it["id"]) == split]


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


def metrics(lists: dict[str, list[str]], items: list[dict]) -> dict:
    shown = junk = unl = hit = 0
    rare, missing, unlabelled, junk_words = [], [], [], []
    for it in items:
        ws = lists[it["id"]]
        cls = [judge(w, it) for w in ws]
        shown += len(ws)
        junk += cls.count("junk")
        unl += cls.count("unlabelled")
        if "acceptable" in cls:
            hit += 1
        else:
            missing.append(it["id"])
        unlabelled += [(it["id"], w) for w, c in zip(ws, cls) if c == "unlabelled"]
        junk_words += [(it["id"], w) for w, c in zip(ws, cls) if c == "junk"]
        rare += [w for w, c in zip(ws, cls) if c in ("acceptable", "plausible") and _rare(w)]
    n = len(items)
    return {"words": n, "shown": shown, "mean_shown": round(shown / n, 2) if n else 0,
            "junk_rate": round(junk / shown, 3) if shown else 0.0, "junk": junk,
            "recall": round(hit / n, 3) if n else 0.0, "recall_hits": hit,
            "rare_plausible_shown": len(rare), "rare_words": sorted(set(rare)),
            "unlabelled": unlabelled, "junk_words": junk_words, "no_acceptable": missing}


def new_lists(items: list[dict], k: int) -> tuple[dict, dict, list[float]]:
    import english_select as S
    out, full, times = {}, {}, []
    S.select({"senses": [{"words": "warm up", "pos": "verb"}]})  # load the index once, outside the timing
    for it in items:
        t = time.time()
        res = S.select({"senses": it["senses"], "image": it.get("image"), "remembered": it.get("remembered")},
                       root=it.get("root"), k=k)
        times.append(time.time() - t)
        out[it["id"]] = [r["word"] for r in res]
        full[it["id"]] = res
    return out, full, times


def run(split: str, k: int) -> dict:
    items = load(split)
    old = {it["id"]: it["old"] for it in items}
    new, full, times = new_lists(items, k)
    tagged = sorted({r["word"] for it in items for r in full[it["id"]]
                     if r.get("register") in RARE_TAGS and judge(r["word"], it) != "junk"})
    rep = {"split": split, "k": k, "OLD": metrics(old, items), "NEW": metrics(new, items),
           "NEW_register_tagged_plausible": tagged,
           "latency_s": {"mean": round(statistics.mean(times), 2), "median": round(statistics.median(times), 2),
                         "max": round(max(times), 2)},
           "new_lists": full}
    EVAL.mkdir(parents=True, exist_ok=True)
    (EVAL / f"report-{split}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return rep


def pool(split: str, top: int) -> list[dict]:
    """Every word's scored pool (top N by the current scorer), with features and its label."""
    import english_select as S
    out = []
    for it in load(split):
        rows = S.select({"senses": it["senses"], "image": it.get("image"), "remembered": it.get("remembered")},
                        root=it.get("root"), debug=True)
        for r in rows[:top]:
            r["id"] = it["id"]
            r["label"] = judge(r["word"], it)
            out.append(r)
    (EVAL / f"pool-{split}.json").write_text(json.dumps(out, ensure_ascii=False, indent=0, default=str),
                                              encoding="utf-8")
    return out


def fit(split: str, lam: float = 1.0) -> dict:
    """Logistic regression of 'plausible or acceptable' on the pool's features: Newton's method
    (IRLS) on standardised features with an L2 penalty `lam`, the FIXED terms as an offset; weights
    reported on the original scale. Unlabelled, antonym, bad-register and technical rows are skipped."""
    import numpy as np
    import english_select as S
    rows = json.loads((EVAL / f"pool-{split}.json").read_text(encoding="utf-8"))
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
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--labels", type=Path, required=True)
    b.add_argument("--run", default="ch15-v4")
    r = sub.add_parser("run")
    r.add_argument("--split", default="all", choices=["dev", "test", "all"])
    r.add_argument("--k", type=int, default=6)
    r.add_argument("--show", action="store_true", help="print each word's NEW list")
    p = sub.add_parser("pool")
    p.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    p.add_argument("--top", type=int, default=25)
    f = sub.add_parser("fit")
    f.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    a = ap.parse_args(argv)
    if a.cmd == "build":
        print(build(a.labels, a.run))
    elif a.cmd == "run":
        rep = run(a.split, a.k)
        for side in ("OLD", "NEW"):
            m = rep[side]
            print(f"{side}: words {m['words']}  shown {m['shown']} (mean {m['mean_shown']})  junk {m['junk_rate']:.1%} "
                  f"({m['junk']})  recall {m['recall']:.1%} ({m['recall_hits']})  uncommon plausible shown "
                  f"{m['rare_plausible_shown']}  unlabelled {len(m['unlabelled'])}")
        print("NEW latency per word (s):", rep["latency_s"])
        print("NEW unlabelled:", rep["NEW"]["unlabelled"])
        print("NEW junk:", rep["NEW"]["junk_words"])
        print("NEW no acceptable:", rep["NEW"]["no_acceptable"])
        print("NEW uncommon words:", rep["NEW"]["rare_words"])
        print("NEW register-tagged (archaic, literary …) plausible words:", rep["NEW_register_tagged_plausible"])
        if a.show:
            items = {it["id"]: it for it in load(a.split)}
            for wid, res in rep["new_lists"].items():
                print(wid, items[wid]["senses"][0]["words"], "::",
                      " | ".join(f"{x['word']}[{judge(x['word'], items[wid])[0]}]{x['score']}" for x in res))
    elif a.cmd == "pool":
        rows = pool(a.split, a.top)
        print(len(rows), "rows;", sum(r["label"] == "unlabelled" for r in rows), "unlabelled")
    else:
        print(json.dumps(fit(a.split), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
