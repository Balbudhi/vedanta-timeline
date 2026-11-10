#!/usr/bin/env python3
"""A word's study as a glossary entry (docs/GITA_RULEBOOK.md §6, C1-C5; docs/EDITORIAL_DATA_STANDARD.md §8,
editorial_contract v2). Code only: every claim of the entry is a statement of the study with its locus.

    python3 glossary_entry.py LEMMA [LEMMA ...]      write drafts to internal/gita_pipeline/library/glossary_drafts/

Specification
-------------
entry(study, existing=None) -> dict
  Input: a study (library/studies/<lemma>.json, written by study.py) and, when the site already has an entry
  for the term (data/glossary/<key>.json), that entry.
  Output: a v2 draft: term_key, term_iast, term_devanagari, aliases (kept from the existing entry and extended
  by the Gītā forms), `literal` (the study's first names_by property), `derivations` (one per names_by, with its
  locus), `exposition_sections` (one section per level present: plain, inner, cosmic, doctrinal; one claim per
  reading, with who and the citation), `definition_claims` (the study's what_it_is with its cited loci),
  `legacy_coverage` (each field of the existing entry: kept_for_review, so nothing is silently dropped),
  `entry_status: draft`, `source_status: working-witness`.
  Invariant: every claim has at least one citation; a study without a sourced what_it_is yields no entry.
  The draft never overwrites data/glossary: it is reviewed first (C4).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STUDIES = ROOT / "internal/gita_pipeline/library/studies"
DRAFTS = ROOT / "internal/gita_pipeline/library/glossary_drafts"
GLOSSARY = ROOT / "data/glossary"
LEVEL_TITLES = {"plain": "What the word says", "inner": "The inner reading", "cosmic": "The cosmic reading",
                "doctrinal": "Readings in the commentaries"}


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", (s or "").lower()) if unicodedata.category(c) != "Mn")


def existing_entry(lemma: str) -> dict | None:
    key = fold(lemma)
    for f in GLOSSARY.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or "term_key" not in d:
            continue
        if fold(d.get("term_iast", "")) == key or d["term_key"] == key or key in {fold(a) for a in d.get("aliases") or []}:
            return d
    return None


def entry(study: dict, existing: dict | None = None) -> dict | None:
    cites = re.findall(r"\[([^\[\]]+)\]", study.get("what_it_is") or "")
    if not cites:
        return None
    lemma = study.get("lemma") or study["record"]["lemma"]
    forms = sorted({o.get("form") for o in (study.get("record") or {}).get("gita_occurrences", []) if o.get("form")})
    names = study.get("names_by") or []
    sections = []
    for level in ("plain", "inner", "cosmic", "doctrinal"):
        claims = [{"id": f"{level}-{n}", "text": f"{x['reading']} ({x['who']})", "claim_kind": "textual",
                   "evidence_level": "primary", "citations": [x["locus"]]}
                  for n, x in enumerate(x for x in study.get("levels") or [] if x.get("level") == level)]
        if claims:
            sections.append({"id": level, "title": LEVEL_TITLES[level], "claims": claims})
    out = {
        "term_key": (existing or {}).get("term_key") or fold(lemma),
        "term_iast": lemma,
        "term_devanagari": (existing or {}).get("term_devanagari") or ((study.get("record") or {}).get("lexical") or {}).get("devanagari"),
        "aliases": sorted(set((existing or {}).get("aliases") or []) | set(forms) | {lemma}),
        "literal": names[0]["property"] if names else None,
        "editorial_contract": "v2",
        "entry_status": "draft",
        "source_status": "working-witness",
        "derivations": [{"category": "traditional derivation", "property_named": x["property"],
                         "formation": x["derivation"], "citations": [x["locus"]]} for x in names],
        "definition_claims": [{"id": "reader_definition", "text": study["what_it_is"], "claim_kind": "textual",
                               "evidence_level": "primary", "citations": cites}],
        "exposition_sections": sections,
        "open_questions": study.get("open") or [],
        "legacy_coverage": {k: "kept_for_review" for k in (existing or {})
                            if k not in ("term_key", "term_iast", "term_devanagari", "aliases")},
        "source_study": f"internal/gita_pipeline/library/studies/{lemma}.json",
    }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("lemmas", nargs="+")
    a = ap.parse_args()
    DRAFTS.mkdir(parents=True, exist_ok=True)
    res = {}
    for lemma in a.lemmas:
        p = STUDIES / f"{lemma}.json"
        if not p.exists():
            res[lemma] = "no study"
            continue
        e = entry(json.loads(p.read_text(encoding="utf-8")), existing_entry(lemma))
        if e is None:
            res[lemma] = "study has no sourced what_it_is"
            continue
        out = DRAFTS / f"{e['term_key']}.json"
        out.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
        res[lemma] = str(out)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
