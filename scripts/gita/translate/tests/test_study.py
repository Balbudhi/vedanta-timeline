"""Tests for study.py's citation check (rulebook C3: every statement sourced, nothing generated)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import study as St  # noqa: E402

REC = {"loci": ["amara:1.5.342", "gg#4453", "nirukta:7.14"]}


def good():
    return {"names_by": [{"property": "whiteness", "derivation": "pāṇḍu", "locus": "amara:1.5.342"}],
            "levels": [{"level": "inner", "reading": "the pure", "who": "Abhinavagupta", "locus": "gg#4453"}],
            "what_it_is": "Pāṇḍu is the Pale One [amara:1.5.342]; read as the pure [gg#4453]."}


def test_a_sourced_study_passes():
    assert St.synthesis_errors(good(), REC) == []


def test_uncited_locus_fails():
    s = good(); s["names_by"][0]["locus"] = "invented:1"
    assert any("names_by" in e for e in St.synthesis_errors(s, REC))


def test_level_needs_a_reader_and_a_locus():
    s = good(); s["levels"][0]["who"] = ""; s["levels"][0]["locus"] = "x"
    errs = St.synthesis_errors(s, REC)
    assert any("without a reader" in e for e in errs) and any("level cites" in e for e in errs)


def test_what_it_is_must_cite_record_loci():
    s = good(); s["what_it_is"] = "Pāṇḍu is the Pale One."
    assert St.synthesis_errors(s, REC) == ["what_it_is cites no locus"]
    s["what_it_is"] = "Pale [not:there]."
    assert any("not in the record" in e for e in St.synthesis_errors(s, REC))


def test_collect_loci_walks_nested_records():
    out = set()
    St._collect_loci({"a": [{"locus": "x:1"}, {"b": {"where": "y:2"}}], "path": "z:3"}, out)
    assert out == {"x:1", "y:2", "z:3"}
