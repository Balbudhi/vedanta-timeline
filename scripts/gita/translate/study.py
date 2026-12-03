#!/usr/bin/env python3
"""The word's study (docs/GITA_RULEBOOK.md U10, §6; docs/GITA_PIPELINE_SPEC.md §3.1): what a word is,
understood whole, written once and carried with the word through the book.

    python3 study.py assemble LEMMA            print the sourced record code assembles (no model call)
    python3 study.py write LEMMA [LEMMA ...]   assemble, ask the model for the synthesis, check, save

Specification
-------------
assemble(lemma) -> dict
  Every part comes from the source layer (scripts/gita/sources) and carries its locus: the forms the word
  takes in the Gītā (grammar), its root record (Dhātupāṭha, Dhātuvṛttis, homonyms), its lexical record
  (derivations, senses, reverse senses), its usage sheet (Gītā places, epic counts, contrasts, parallels),
  the commentators' glosses on it at each Gītā place, and the darśana passages that define it. `loci` is the
  set of every locus in the record. A part whose source has no entry says so; nothing is invented.

synthesis_errors(study, record) -> [str]
  C3 as code: every `names_by`, `levels` and `what_it_is` citation must be a locus of the record, every level
  must name who reads it, and `what_it_is` must cite at least one locus. A study with errors is not saved.

write(lemmas) -> {lemma: path | errors}
  One model call per lemma (tool-free, read-only, the record inline). One correction turn on errors; then the
  study is saved to internal/gita_pipeline/library/studies/<lemma>.json or reported as failed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STUDIES = ROOT / "internal/gita_pipeline/library/studies"
LOCUS_KEYS = ("locus", "loc", "where", "path", "source_locus")


def _sources():
    import session as S
    return tuple(S.load_source(n) for n in ("grammar", "lexical", "usage", "commentary"))


def _collect_loci(obj, out: set):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in LOCUS_KEYS and isinstance(v, str) and v:
                out.add(v)
            else:
                _collect_loci(v, out)
    elif isinstance(obj, list):
        for x in obj:
            _collect_loci(x, out)


def gita_occurrences(lemma: str, grammar, lexical=None) -> list[dict]:
    """Every Gītā word whose checked reading (or a fork option) has this stem, has it as a compound member, or
    is derived from it (the lexical record's base candidates: pāṇḍava from pāṇḍu), with its form and status."""
    import functools

    @functools.lru_cache(maxsize=None)
    def bases(stem):
        if lexical is None or not stem:
            return ()
        try:
            return tuple(lexical.lexical_record(stem).get("base_candidates") or ())
        except Exception:
            return ()

    def related(a):
        if not isinstance(a, dict):
            return None
        st = a.get("stem")
        if st == lemma:
            return "itself"
        if lemma in (a.get("members") or []):
            return "member"
        if st and st.startswith(lemma[:3]) and lemma in bases(st):
            return "derived"
        return None
    out = []
    for f in sorted((ROOT / "internal/gita_pipeline/sources/grammar/verses").glob("*.json"),
                    key=lambda p: [int(x) for x in p.stem.split(".")]):
        d = json.loads(f.read_text())
        for w in d["words"]:
            a = w.get("analysis") or {}
            opts = [o.get("analysis", o) for o in w.get("forks") or [] if isinstance(o, dict)]
            how = related(a) or next((r for r in map(related, opts) if r), None)
            if how:
                out.append({"locus": d["locus"], "i": w["i"], "form": w.get("form"), "status": w.get("status"),
                            "relation": how,
                            "case": " ".join(x for x in (a.get("vibhakti"), a.get("vacana"), a.get("linga")) if x)})
    return out


def commentary_on(commentary, locus: str, i: int) -> list[dict]:
    """The commentaries' material on grammar word i of a verse, joined to the word by its form, case and number
    and the commentator's pratīka (commentary.witnesses_for_word), never by index: grammar word i and the
    commentary record's token i are different words in 368 verses. Each item carries the passage locus of its
    first source, so the study's citations can be checked against the record."""
    rec = commentary.verse_witnesses(locus)
    sel = commentary.witnesses_for_word(locus, i, record=rec, provenance=True)
    out = []
    for cat in ("vigraha", "construal", "disputes", "synonyms"):
        for it in sel[cat]:
            src = it["sources"][0]
            out.append({"verse": locus, "category": cat, "kind": it["kind"], "works": it["works"],
                        "text": it["text"], "alignment": it["alignment"],
                        "locus": rec["passages"][src["passage"]]["locus"]})
    return out


def assemble(lemma: str) -> dict:
    grammar, lexical, usage, commentary = _sources()
    occ = gita_occurrences(lemma, grammar, lexical)
    import session as S
    mem = [m for m in (lexical.split_compound(lemma) or []) if len(m) > 2 and m != lemma]
    lex = lexical.lexical_record(lemma, members=mem or None)
    root = None
    for o in occ:
        a = (grammar.verse_grammar(o["locus"])["words"][o["i"]].get("analysis") or {})
        r = a.get("root") or {}
        if isinstance(r, dict) and r.get("dp"):
            root = lexical.root_record(r["dp"])
            break
    import session as S
    sheet = S.cached_usage(usage, lemma)
    glosses = []
    for o in occ:
        glosses += commentary_on(commentary, o["locus"], o["i"])
    try:
        darsana = commentary.term_passages(lemma)
    except Exception as e:
        darsana = {"missing": f"no term passages: {e}"}
    rec = {"lemma": lemma, "gita_occurrences": occ, "root": root, "lexical": lex, "usage": sheet,
           "commentators": glosses, "darsana": darsana}
    loci: set = set()
    _collect_loci(rec, loci)
    rec["loci"] = sorted(loci)
    return rec


def prompt_view(rec: dict) -> dict:
    """The record as the model reads it: everything sourced, the usage sheet reduced to its counts, partners,
    collocates, contrasting contexts and parallels (the full sheet stays in the saved study)."""
    u = rec.get("usage") or {}
    usage = {k: u.get(k) for k in ("lemma", "contexts", "closest_parallel", "partners", "missing") if u.get(k)}
    c = (u.get("counts") or {}).get("epic") or {}
    if c:
        usage["epic_counts"] = {k: c.get(k) for k in ("tokens", "verses", "by_position")}
        usage["by_parvan"] = [(p.get("name"), p.get("verses")) for p in c.get("by_parvan") or []]
    if u.get("collocates"):
        usage["collocates"] = u["collocates"][:12] if isinstance(u["collocates"], list) else u["collocates"]
    return {**{k: v for k, v in rec.items() if k not in ("usage", "loci")}, "usage": usage}


PROMPT = """You are writing the study of one word of the Bhagavad-Gītā: what the word IS, understood whole.

{position}

{rules}

THE RECORD (everything you may cite; every part carries its locus):
{record}

Write, from the record only:
- names_by: the property or properties the word names its object by, with the traditional derivation
  (nirvacana) and its locus;
- levels: each level of meaning the tradition reads in it (plain, inner/adhyātma, cosmic, doctrinal), with
  who reads it and the locus; never a level no one in the record reads;
- what_it_is: the word understood, in plain English, 3-8 sentences, citing loci in brackets [locus];
- open: questions the record leaves open.
Cite only loci that appear in the record. Return only JSON:
{{"lemma":"","names_by":[{{"property":"","derivation":"","locus":""}}],
  "levels":[{{"level":"plain|inner|cosmic|doctrinal","reading":"","who":"","locus":""}}],
  "what_it_is":"","open":[""]}}"""


def synthesis_errors(study: dict, record: dict) -> list[str]:
    loci = set(record.get("loci") or [])
    errs = []
    for x in study.get("names_by") or []:
        if x.get("locus") not in loci:
            errs.append(f"names_by cites a locus not in the record: {x.get('locus')!r}")
    for x in study.get("levels") or []:
        if not x.get("who"):
            errs.append(f"level without a reader: {x.get('reading', '')[:60]!r}")
        if x.get("locus") not in loci:
            errs.append(f"level cites a locus not in the record: {x.get('locus')!r}")
    cited = re.findall(r"\[([^\[\]]+)\]", study.get("what_it_is") or "")
    if not cited:
        errs.append("what_it_is cites no locus")
    errs += [f"what_it_is cites a locus not in the record: {c!r}" for c in cited if c not in loci]
    return errs


def _rules_text() -> tuple[str, str]:
    import session as S
    return S.rulebook_position(), S.rulebook_rules(["U6", "U7", "U10", "C2", "C3"])


def write(lemmas: list[str], call=None) -> dict:
    import session as S
    call = call or S.codex_call
    STUDIES.mkdir(parents=True, exist_ok=True)
    position, rules = _rules_text()
    res = {}
    for lemma in lemmas:
        rec = assemble(lemma)
        prompt = PROMPT.format(position=position, rules=rules, record=json.dumps(prompt_view(rec), ensure_ascii=False))
        raw, thread, usage, secs = call(prompt, None, Path("/tmp"))
        study, errs = _parse(raw)
        if study is not None:
            errs += synthesis_errors(study, rec)
        if errs:
            raw, thread, u2, s2 = call("Your study failed these checks: " + "; ".join(errs[:20])
                                       + ". Correct it, citing only loci in the record. Return only the JSON.", thread, Path("/tmp"))
            study, errs = _parse(raw)
            if study is not None:
                errs += synthesis_errors(study, rec)
        if errs:
            res[lemma] = {"errors": errs}
            continue
        out = {**study, "record": rec, "usage": usage, "seconds": secs}
        p = STUDIES / f"{lemma}.json"
        p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        res[lemma] = str(p)
    return res


def _parse(raw: str):
    m = re.search(r"\{.*\}", raw or "", re.S)
    if not m:
        return None, ["no JSON in the answer"]
    try:
        return json.loads(m.group(0)), []
    except json.JSONDecodeError as e:
        return None, [f"invalid JSON: {e}"]


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("assemble"); a1.add_argument("lemma")
    a2 = sub.add_parser("write"); a2.add_argument("lemmas", nargs="+")
    a = ap.parse_args()
    sys.path.insert(0, str(HERE))
    if a.cmd == "assemble":
        rec = assemble(a.lemma)
        print(json.dumps({k: (v if k != "loci" else len(v)) for k, v in rec.items()}, ensure_ascii=False, indent=1)[:20000])
    else:
        print(json.dumps(write(a.lemmas), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
