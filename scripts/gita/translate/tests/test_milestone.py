"""Tests for milestone.py: the milestone checks decide from records, and catch the faults the audits found."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import milestone as M  # noqa: E402


def test_loci_range():
    assert M.loci_range("7.1-7.12") == [f"7.{i}" for i in range(1, 13)]
    assert M.loci_range("7.1-3") == ["7.1", "7.2", "7.3"]
    assert M.loci_range("7.4") == ["7.4"]


def test_owner_row_violation_found_through_a_compound_member():
    lines = {"7.1": {"line": "With your mind fastened on me"}}
    viol = M.check_owner_rows(lines, {"7.1": ["āsaktamanas", "āsakta", "manas"]})
    assert any("'mind'" in v for v in viol) and any("not kept" in v for v in viol)
    assert M.check_owner_rows({"7.1": {"line": "With your manas fastened on me"}}, {"7.1": ["manas"]}) == []


def test_witness_names_not_lowercase_sanskrit():
    assert M.WITNESS.search("as Śaṅkara reads it")
    assert M.WITNESS.search("glossed at sankara.gbh")
    assert not M.WITNESS.search("nīlakaṇṭhaḥ śivaḥ; madhvādi")
