"""Tests for glossary_entry.py: a study becomes a v2 draft whose every claim is cited (rulebook C3, C4)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import glossary_entry as G  # noqa: E402

STUDY = {"lemma": "pāṇḍu",
         "names_by": [{"property": "pallor", "derivation": "paḍi + ku", "locus": "skd#1"}],
         "levels": [{"level": "plain", "reading": "pale", "who": "SKD", "locus": "skd#1"},
                    {"level": "inner", "reading": "the pure", "who": "Abhinavagupta", "locus": "gg#10"}],
         "what_it_is": "The Pale One [skd#1], read as the pure [gg#10].",
         "record": {"lemma": "pāṇḍu", "gita_occurrences": [{"form": "pāṇḍavāś"}], "lexical": {"devanagari": "पाण्डु"}}}


def test_every_claim_is_cited_and_levels_are_sections():
    e = G.entry(STUDY)
    assert e["editorial_contract"] == "v2" and e["entry_status"] == "draft"
    assert [s["id"] for s in e["exposition_sections"]] == ["plain", "inner"]
    for s in e["exposition_sections"]:
        assert all(c["citations"] for c in s["claims"])
    assert e["definition_claims"][0]["citations"] == ["skd#1", "gg#10"]
    assert "pāṇḍavāś" in e["aliases"] and e["literal"] == "pallor"


def test_existing_entry_fields_are_kept_for_review_not_dropped():
    e = G.entry(STUDY, {"term_key": "pandu", "term_iast": "pāṇḍu", "aliases": ["Pāṇḍu"], "invariant_definition": "x",
                        "per_school": []})
    assert e["legacy_coverage"] == {"invariant_definition": "kept_for_review", "per_school": "kept_for_review"}
    assert "Pāṇḍu" in e["aliases"]


def test_unsourced_study_yields_no_entry():
    assert G.entry({**STUDY, "what_it_is": "The Pale One."}) is None
