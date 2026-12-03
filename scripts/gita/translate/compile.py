#!/usr/bin/env python3
"""Code-built job inputs. Everything exact is done here; agents only judge.

Inputs are Sanskrit (the library) plus the lexicon's decided rows; no English translation
of the Gītā (published, gita/gita, or this site's) is ever included.

    construe_input(locus)        -> one verse: candidate analyses per word + every commentary
    families(construals)         -> word families (by root, else stem) from CHOSEN analyses
    family_input(family, ...)    -> lexicon job: occurrences, glosses, dhātu + meaning pages
    units(construals)            -> sentence units from the construe stage's continuation flags
    unit_input(unit, ...)        -> verse job: mūla, construal, rows, every commentary
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKETS = ROOT / "internal/gita_pipeline/packets"
TOOL = Path(__file__).with_name("tool.py")
ANALYSIS_KEYS = ("id", "kind", "stem", "root", "gram", "krt", "taddhita", "members")  # no commentary signal: the grammar is read first


def verse_packet(locus: str) -> dict:
    return json.loads((PACKETS / "verses" / f"{locus}.json").read_text(encoding="utf-8"))


def commentary(locus: str) -> dict:
    return json.loads((PACKETS / "commentary" / f"{locus}.json").read_text(encoding="utf-8"))


def _derivation(aid: str) -> list[str]:
    import sanskrit_card as S
    _, d = S._row(aid)
    return S._derivation(d)


FURTHER_CAP = 40
FINITE_LIKE = ("śatṛ", "śānac", "kta", "ktavatu", "ktvā", "lyap", "tumun", "kvasu", "cānaś")


def _gram(a: dict) -> str:
    """An analysis's grammar in the verse packet's order (gitapipe.store.summary)."""
    return " ".join(str(x) for x in (a.get("lakara"), a.get("purusha"), a.get("vibhakti"), a.get("vacana"), a.get("linga"),
                                     a.get("pada") if a.get("kind") == "tinanta" else None,
                                     a.get("prayoga") if a.get("prayoga") not in (None, "kartari") else None) if x)


def _further(fa: dict, shown: set, pada: str | None, seen: set | None = None) -> list[dict]:
    """Analyses past the packet's top 8 (`all_ids`), compact and without derivation: one per distinct
    (kind, stem, root, grammar, affix), indeclinables and finite verbs first, then participles,
    absolutives and infinitives, plain nominals, then the rest; at most FURTHER_CAP. The top-8 cut had
    hidden the right analysis of 21 of 41 hand-analysed words in chapter 15 (finite veda, utkrāmantam …);
    an indeclinable is one or two analyses of a form, so it never waits behind a form's hundreds of
    nominals (vā has 327). `seen` (the distinct keys already offered for the token) is shared across
    the token's forms."""
    import sanskrit_card as S
    seen = set() if seen is None else seen
    out = []
    for aid in fa.get("all_ids") or []:
        if aid in shown:
            continue
        a, _ = S._row(aid)
        if not a:
            continue
        krt = (a.get("krt") or {}).get("name")
        gram = _gram(a)
        root = (a.get("dhatu") or {}).get("root")
        key = (a.get("kind"), a.get("stem"), root, gram, krt, (a.get("taddhita") or {}).get("name"))
        if key in seen:
            continue
        seen.add(key)
        shown.add(aid)
        rank = 0 if a.get("avyaya") or a.get("kind") == "avyaya" else 1 if a.get("kind") == "tinanta" \
            else 2 if krt in FINITE_LIKE else 3 if a.get("kind") == "subanta" else 4
        x = {"id": aid, "kind": a.get("kind"), "stem": a.get("stem"), "root": root, "gram": gram, "krt": krt,
             "taddhita": (a.get("taddhita") or {}).get("name"), "further": True}
        if pada:
            x["pada"] = pada
        out.append((rank, {k: v for k, v in x.items() if v not in (None, "")}))
    out.sort(key=lambda r: r[0])
    return [x for _, x in out[:FURTHER_CAP]]


def _pausal(form: str) -> str:
    import sanskrit_card as S
    return S._pausal(form.strip("'’"))


def token_forms(p: dict, i: int, token: str) -> tuple[list[str], list[list[str]]]:
    """(the forms whose analyses token i is offered, the other splits). Forms: the packet's primary split
    padas (occurrences by bori_token), then the token itself and its pausal form, then every pada any
    other candidate split gives the token (split_candidates mapped by bori_token_of_pada); each once and
    only when the packet analysed it. The primary split alone was wrong for 16 of chapter 15's words
    (gatvā read as gatvāḥ, sarvabhāvena as saru + abhāvena, cāpy as one word, ca and api never offered).
    Other splits: each distinct pada list of another candidate split that differs from the primary."""
    forms = p["forms"]
    has = lambda f: f in forms or f.replace("-", "") in forms  # noqa: E731
    primary = [o["form"] for o in p["occurrences"] if o["bori_token"] == i] or [token]
    splits = []
    for sc in p.get("split_candidates") or []:
        segs = [sc["tokens"][j] for j, b in enumerate(sc.get("bori_token_of_pada") or []) if b == i and j < len(sc["tokens"])]
        if segs and segs != primary and segs not in splits:
            splits.append(segs)
    out = list(primary)
    for f in [token.rstrip(";").strip("'’"), _pausal(token)] + [f for segs in splits for f in segs]:
        if f not in out and has(f):
            out.append(f)
    return out, [segs for segs in splits if all(has(f) for f in segs)]


def construe_input(locus: str) -> dict:
    """The parse card, grammar first (plan §3.1 M1): every token with the grammar engine's candidate
    analyses of each of its forms (token_forms: its primary split's padas, the token itself and its
    pausal form, the padas of every other candidate split), deduplicated by analysis; each form's top 8
    with their derivation (prakṛti + pratyaya with sūtras) first, primary forms first, then the further
    analyses of every form (_further); the neighbouring verses; and LAST the commentaries, as witnesses.
    A candidate names its `pada` when the token is offered more than one form; `padas` is the primary
    split when it has several, `other_splits` the other candidate splits."""
    p, c = verse_packet(locus), commentary(locus)
    words = []
    for t in p["tokens"]:
        primary_n = len([o for o in p["occurrences"] if o["bori_token"] == t["i"]])
        fs, splits = token_forms(p, t["i"], t["token"])
        label = len(fs) > 1
        cands, shown = [], set()
        for f in fs:
            fa = p["forms"].get(f) or p["forms"].get(f.replace("-", "")) or {}
            for a in fa.get("analyses", []):
                if a["id"] in shown:
                    continue
                shown.add(a["id"])
                x = {k: a.get(k) for k in ANALYSIS_KEYS if a.get(k) not in (None, [], "")}
                if label:
                    x["pada"] = f
                dv = _derivation(a["id"])
                if dv:
                    x["derivation"] = dv
                cands.append(x)
        further, seen = [], set()
        for f in fs:
            fa = p["forms"].get(f) or p["forms"].get(f.replace("-", "")) or {}
            further += _further(fa, shown, f if label else None, seen)
        w = {"i": t["i"], "form": t["token"], "candidates": cands + further}
        if primary_n > 1:
            w["padas"] = [o["form"] for o in p["occurrences"] if o["bori_token"] == t["i"]]
        if splits:
            w["other_splits"] = splits
        words.append(w)
    return {"locus": locus, "speaker": p.get("speaker"), "iast": p["iast"],
            "split_tokens": [t["token"] for t in p["tokens"]], "words": words,
            "previous_verse": c["previous_verse"], "next_verse": c["next_verse"],
            "commentaries_last": [{"who": x["who"], "text": x["text"]} for x in c["passages"]]}


def units(construals: list[dict]) -> list[list[str]]:
    """Merge verses whose construal says the sentence continues into the next verse."""
    out, cur = [], []
    for c in sorted(construals, key=lambda c: tuple(int(x) for x in c["locus"].split("."))):
        cur.append(c["locus"])
        if not c.get("continues_into_next"):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def _family_key(w: dict) -> str | None:
    if w.get("word_class") != "content":
        return None
    import re
    m = re.search(r"√\s*([^\s,;()+]+)", w.get("root") or "")
    r = m.group(1) if m else ((w.get("root") or "").split() or [""])[0]
    return ("√" + r) if r else w.get("stem")


def families(construals: list[dict]) -> dict[str, dict]:
    """Families from the chosen analyses; compounds contribute each member."""
    fam: dict[str, dict] = {}
    for c in construals:
        for w in c["words"]:
            parts = w.get("members") or [w]
            for m in parts:
                m = {**m, "word_class": m.get("word_class", w.get("word_class"))}
                k = _family_key(m)
                if not k:
                    continue
                f = fam.setdefault(k, {"family": k, "root": k[1:] if k.startswith("√") else None, "lemmas": {}})
                f["lemmas"].setdefault(m["stem"], []).append({"locus": c["locus"], "i": w["i"], "form": w["form"]})
    return fam


def _tool(*args: str) -> str:
    r = subprocess.run([sys.executable, "-I", str(TOOL), *args], capture_output=True, text=True)
    return r.stdout


def family_input(f: dict) -> dict:
    occ = []
    for stem, places in f["lemmas"].items():
        for pl in places:
            p = verse_packet(pl["locus"])
            tok = next((t for t in p["tokens"] if t["i"] == pl["i"]), {"glosses": []})
            seen, glosses = set(), []
            for g in tok["glosses"]:
                if g["text"] not in seen:
                    seen.add(g["text"])
                    glosses.append({"who": g["who"], "text": g["text"]})
            occ.append({"stem": stem, "locus": pl["locus"], "form": pl["form"], "verse": p["iast"], "glosses": glosses})
    pages = {stem: _tool("meaning", stem) for stem in f["lemmas"]}
    elsewhere = {}
    for stem in f["lemmas"]:
        try:
            con = json.loads(_tool("concord", stem) or "{}")
        except json.JSONDecodeError:
            con = {}
        here = {pl["locus"] for pl in f["lemmas"][stem]}
        elsewhere[stem] = [{"verse": o["verse"], "form": o["form"], "line": o["line"]}
                           for o in con.get("bori_occurrences", []) if o["verse"] not in here]
    return {"family": f["family"], "root_entry": _tool("dhatu", f["root"]) if f.get("root") else None,
            "occurrences_in_scope": occ, "meaning_pages": pages,
            "elsewhere_in_gita": elsewhere}


def unit_input(unit: list[str], construals: dict[str, dict], rows: dict[str, dict]) -> dict:
    verses = []
    for loc in unit:
        p, c = verse_packet(loc), commentary(loc)
        verses.append({"locus": loc, "iast": p["iast"], "construal": construals[loc],
                       "commentaries": [{"who": x["who"], "text": x["text"]} for x in c["passages"]]})
    stems = {m["stem"] for loc in unit for w in construals[loc]["words"] for m in (w.get("members") or [w])
             if m.get("stem")}
    used = {k: r for k, r in rows.items() if any(l in stems for l in r.get("lemmas", []))}
    return {"unit": unit, "previous_verse": commentary(unit[0])["previous_verse"],
            "next_verse": commentary(unit[-1])["next_verse"], "verses": verses, "lexicon_rows": used}
