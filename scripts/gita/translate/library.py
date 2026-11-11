"""The library of decisions (DESIGN v2 §5.3-5.4; AUDIT_DOWNSTREAM §2 L1-L10; CRITIQUE_1_engineering item 6).

Specification
-------------
occurrence = (locus, i, member_path), written contracts.ref_str ('7.1#4', '7.1#1.0').
lexeme_id(word): a verbal lexeme 'dp:<Dhātupāṭha id>+<prefixes, in order>+<sanādi, in order>' for a finite verb
  or a verbal kṛt form (participle, absolutive, infinitive, gerundive) with a root; otherwise a nominal lexeme
  'stem:<stem>[#<homonym>]:<nom|ind>'. Never the model's free text (L4, L5).
construction_id(word): 'tiṅ' (finite), the kṛt affix (śatṛ, kta, ...), or 'nom' / 'ind'.
precedent key = (lexeme_id, sense_id, construction_id); key_id = 'lexeme|sense|construction', where sense_id is
  the '+'-joined sorted M1 sense ids the decision renders.
rows_from_state(...) -> (rows, refused): one row per decision of a non-closed-class word or member, from the FINAL
  aligned rendering (the primary slot text; a member's span), with how/why/sense/candidates (L1, L2, L6, L9).
  A row of a word whose aligned rendering breaks an owner row is refused (L3).
RunLibrary(run_dir): run/RUN/library/rows.json; add_passage(loci, rows) replaces that passage's rows (idempotent).
promote(rows, book_path, pinned_policy_sha, current_policy_sha, pinned_book_sha, rebase=False) -> report:
  refused when the policy changed, or the book changed since it was pinned (unless rebase); otherwise rows are
  added/replaced by row_id, unchanged rows leave the file untouched (idempotent), and every key now rendered two
  ways is listed in report['conflicts'] (shown as conflicts, never as two precedents).
precedents(lexeme_ids, *row_sets) -> {lexeme_id: [{key_id, sense_id, construction, english, how, sense_cited, why,
  occurrences, conflict}]}; fixed_precedent(key_id, *row_sets) -> the one English of a key, or None. A row marked provisional (its verse has a
  review finding left open) is listed as a precedent but never binds (fixed_precedent ignores it).
consistency_listing(rows, loci=None) -> [{key_id, renderings: [{english, occurrences}]}]: keys rendered differently
  without a recorded sense difference (the sense is part of the key), for the chapter-end and book-end passes.
Seed rows (not owner-reviewed) are not served (L10); owner rows live in term_policy.json and are applied by checks.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import contracts as K
from state import write_atomic

VERBAL_KRT = frozenset("śatṛ śānac kānac kvasu kta ktavatu ktvā lyap tumun tavya tavyat anīyar yat ṇyat kyap ṇamul "
                       "khal".split())


def _krt(word: dict) -> str | None:
    k = word.get("krt")
    return k.get("name") if isinstance(k, dict) else k


def is_verbal(word: dict) -> bool:
    root = word.get("root") or {}
    return bool(root.get("dp")) and (word.get("kind") == "tinanta" or
                                     (word.get("kind") == "krdanta" and _krt(word) in VERBAL_KRT))


def lexeme_id(word: dict) -> str:
    if is_verbal(word):
        r = word["root"]
        return f"dp:{r['dp']}+{','.join(r.get('upasargas') or [])}+{','.join(r.get('sanadi') or [])}"
    pos = "ind" if word.get("kind") == "avyaya" else "nom"
    hom = word.get("homonym")
    return f"stem:{word.get('stem')}" + (f"#{hom}" if hom else "") + f":{pos}"


def construction_id(word: dict) -> str:
    if is_verbal(word):
        return "tiṅ" if word.get("kind") == "tinanta" else _krt(word)
    return "ind" if word.get("kind") == "avyaya" else "nom"


def key_id(lexeme: str, senses, construction: str) -> str:
    return f"{lexeme}|{'+'.join(sorted(senses))}|{construction}"


def _fold(s: str) -> str:
    return K.norm_ws(s).lower()


# ------------------------------------------------------------------ rows
def rows_from_state(prepared: dict, states: dict, m1: dict, hard: list[dict], run: str) -> tuple[list, list]:
    """See the module docstring. `hard`: the final hard errors (owner-row errors refuse their word's rows)."""
    import checks as C
    sense_text = {K.ref_str(K.ref_key(w["ref"])): {s["sense_id"]: s["text"] for s in w["active_senses"]}
                  for w in (m1 or {}).get("words", [])}
    broken = {}
    for e in hard:
        if e["kind"] == "owner_row" and e["ref"]:
            broken.setdefault(K.word_of_ref_str(e["ref"]), []).append(e["msg"])
    rows, refused = [], []
    ctx = C.Ctx(prepared)
    for loc, st in states.items():
        al = C.aligned(loc, st, ctx)["primary"]
        for d in st["decisions"]:
            ref = d["ref"]
            w = ctx.word_of(ref)
            if w is None or w.get("closed"):
                continue
            parent = K.ref_str((ref["locus"], ref["i"], ()))
            occ = K.ref_str(K.ref_key(ref))
            english = d["span"] if ref["member_path"] else al.get(ref["i"], d["span"])
            kid = key_id(w["lexeme_id"], d["senses"], w["construction"])
            row = {"row_id": f"{kid}@{occ}", "key_id": kid, "lexeme_id": w["lexeme_id"],
                   "sense_id": "+".join(sorted(d["senses"])), "construction": w["construction"],
                   "occurrence": occ, "english": K.norm_ws(english), "how": d["how"], "headword": d["english"],
                   "sense_cited": d["sense_cited"], "candidates_checked": d["candidates_checked"], "why": d["why"],
                   "sense_text": {s: sense_text.get(occ, {}).get(s) for s in d["senses"]}, "run": run,
                   "status": "provisional"}
            if parent in broken:
                refused.append({"row": row, "why": broken[parent]})
            else:
                rows.append(row)
    return rows, refused


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema": 1, "rows": {}, "promotions": []}


def rows_sha(rows: dict) -> str:
    return K.sha256(rows)


def book_sha(path: Path) -> str:
    return rows_sha(_load(Path(path))["rows"])


class RunLibrary:
    def __init__(self, run_dir: Path):
        self.path = Path(run_dir) / "library" / "rows.json"

    def data(self) -> dict:
        return _load(self.path)

    def rows(self) -> dict:
        return self.data()["rows"]

    def add_passage(self, loci, rows: list[dict]) -> None:
        d = self.data()
        keep = {k: r for k, r in d["rows"].items() if r["occurrence"].split("#")[0] not in set(loci)}
        keep.update({r["row_id"]: r for r in rows})
        if keep != d["rows"]:
            d["rows"] = keep
            write_atomic(self.path, json.dumps(d, ensure_ascii=False, indent=1))


def _same(a: dict, b: dict) -> bool:
    strip = lambda r: {k: v for k, v in r.items() if k not in ("run", "status")}
    return strip(a) == strip(b)


def promote(rows: list[dict], book_path: Path, *, pinned_policy_sha: str, current_policy_sha: str,
            pinned_book_sha: str, rebase: bool = False) -> dict:
    book_path = Path(book_path)
    d = _load(book_path)
    rep = {"added": [], "replaced": [], "unchanged": [], "conflicts": [], "refused": None,
           "book_sha256": rows_sha(d["rows"])}
    if pinned_policy_sha != current_policy_sha:
        rep["refused"] = "the owner policy changed since the run pinned it: re-check the run before promotion"
        return rep
    if rows_sha(d["rows"]) != pinned_book_sha and not rebase:
        rep["refused"] = "the book library changed since the run pinned it: rebase (--rebase) and review the conflicts"
        return rep
    new = copy.deepcopy(d["rows"])
    for r in rows:
        cur = new.get(r["row_id"])
        if cur is not None and _same(cur, r):
            rep["unchanged"].append(r["row_id"])
            continue
        (rep["replaced"] if cur is not None else rep["added"]).append(r["row_id"])
        new[r["row_id"]] = {**r, "status": "promoted"}
    keys = {r["key_id"] for r in rows}
    rep["conflicts"] = [c for c in consistency_listing(new.values()) if c["key_id"] in keys]
    if rep["added"] or rep["replaced"]:
        d["rows"] = new
        d["promotions"].append({"policy_sha256": current_policy_sha, "base_book_sha256": pinned_book_sha,
                                "book_sha256": rows_sha(new), "added": len(rep["added"]),
                                "replaced": len(rep["replaced"]), "runs": sorted({r["run"] for r in rows})})
        write_atomic(book_path, json.dumps(d, ensure_ascii=False, indent=1))
    rep["book_sha256"] = rows_sha(d["rows"])
    return rep


# ------------------------------------------------------------------ reading the library
def _group(rows) -> dict:
    by = {}
    for r in rows:
        by.setdefault(r["key_id"], {}).setdefault(_fold(r["english"]), []).append(r)
    return by


def precedents(lexeme_ids, *row_sets) -> dict:
    allrows = {}
    for rs in row_sets:
        allrows.update(rs or {})
    want = set(lexeme_ids)
    by = _group(r for r in allrows.values() if r["lexeme_id"] in want)
    out = {}
    for kid, eng in sorted(by.items()):
        for _, rs in sorted(eng.items()):
            r0 = rs[0]
            out.setdefault(r0["lexeme_id"], []).append(
                {"key_id": kid, "sense_id": r0["sense_id"], "construction": r0["construction"],
                 "english": r0["english"], "headword": r0.get("headword"), "how": r0["how"],
                 "sense_cited": r0["sense_cited"], "sense_text": r0.get("sense_text"), "why": r0["why"],
                 "occurrences": sorted(r["occurrence"] for r in rs), "conflict": len(eng) > 1,
                 "provisional": all(r.get("provisional") for r in rs)})
    return out


def fixed_precedent(kid: str, *row_sets) -> dict | None:
    allrows = {}
    for rs in row_sets:
        allrows.update(rs or {})
    eng = _group(r for r in allrows.values() if r["key_id"] == kid and not r.get("provisional")).get(kid, {})
    if len(eng) != 1:
        return None
    r = next(iter(eng.values()))[0]
    return {"english": r["english"], "headword": r.get("headword"), "how": r["how"], "sense_cited": r["sense_cited"]}


def consistency_listing(rows, loci=None) -> list[dict]:
    loci = set(loci) if loci is not None else None
    rows = [r for r in rows if loci is None or r["occurrence"].split("#")[0] in loci]
    out = []
    for kid, eng in sorted(_group(rows).items()):
        if len(eng) > 1:
            out.append({"key_id": kid, "renderings": [{"english": rs[0]["english"],
                                                       "occurrences": sorted(r["occurrence"] for r in rs)}
                                                      for _, rs in sorted(eng.items())]})
    return out
