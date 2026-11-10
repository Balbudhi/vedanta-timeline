"""Tests for session.py, the staged session (rulebook W1). Expected values come from the rulebook text and
the session's specification, not from the code's output."""
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import session as S  # noqa: E402

RULEBOOK = (HERE.parents[2] / "docs/GITA_RULEBOOK.md").read_text(encoding="utf-8")


def test_every_stage_rule_exists_in_the_rulebook():
    for stage, ids in S.STAGE_RULES.items():
        text = S.rulebook_rules(ids, RULEBOOK)
        for i in ids:
            assert f"**{i}." in text, (stage, i)


def test_rules_are_verbatim_and_bounded():
    r1 = S.rulebook_rules(["R1"], RULEBOOK)
    assert r1.startswith("**R1. Order of means.**")
    assert "**R2." not in r1                      # stops at the next rule
    u10 = S.rulebook_rules(["U10"], RULEBOOK)
    assert "## 2." not in u10                     # stops at the next heading


def test_unknown_rule_raises():
    with pytest.raises(KeyError):
        S.rulebook_rules(["U99"], RULEBOOK)


def test_every_stage_is_self_contained_with_the_witness_free_position():
    for k in range(1, 7):
        p = S.build_prompt(k, ["7.1"], {"x": 1}, RULEBOOK)
        assert "POSITION (the rulebook's §0.0)" in p and f"STAGE {k} OF 6" in p
        assert "Abhinavagupta" not in p.split("RULES FOR THIS STAGE")[0]


def test_earlier_commitments_reach_later_stages_as_a_digest():
    ans = {1: {"verses": [{"locus": "7.1", "construal": "C", "words": [], "forks": [], "extra": "X"}]},
           3: {"words": [{"locus": "7.1", "i": 0, "active": ["a"], "study": "s", "admitted": ["big"]}]}}
    d = S.digest(ans, 3)
    assert d["stage1_text_and_grammar"][0] == {"locus": "7.1", "construal": "C", "words": [], "forks": []}
    assert "admitted" not in d["stage3_lexical_texts"][0]
    p = S.build_prompt(4, ["7.1"], {}, RULEBOOK, committed=d)
    assert "WHAT YOU HAVE COMMITTED" in p and '"construal": "C"' in p


def test_commentary_rules_only_at_stage_six():
    for k in range(1, 6):
        assert "**U8." not in S.build_prompt(k, ["7.1"], {}, RULEBOOK)
    assert "**U8." in S.build_prompt(6, ["7.1"], {}, RULEBOOK)


@pytest.mark.parametrize("raw,ok", [('{"verses": []}', True), ("no json here", False),
                                    ('{"verses": {}}', False), ('text {"verses": [1]} tail', True)])
def test_parse_answer(raw, ok):
    d, errs = S.parse_answer(raw, 1)
    assert (not errs) == ok


def test_commentary_change_without_added_reading_is_a_fault():
    s5 = {"verses": [{"locus": "7.1", "line": "A"}, {"locus": "7.2", "line": "B"}]}
    s6 = {"verses": [{"locus": "7.1", "line": "A2", "readings": [{"status": "held"}]},
                     {"locus": "7.2", "line": "B2", "readings": [{"status": "added"}]}]}
    faults = S.commentary_changes(s5, s6)
    assert [f["locus"] for f in faults] == ["7.1"]


class FakeProvider:
    """Records which stage asked for what; commentary text only from stage6."""
    def __init__(self):
        self.calls = []

    def stage1(self, loci): self.calls.append(1); return {"verses": loci}
    def stage2(self, loci, s1): self.calls.append(2); return {"words": []}
    def stage3(self, loci, s1): self.calls.append(3); return {"words": []}
    def stage4(self, loci, s3): self.calls.append(4); return {"words": []}
    def stage5(self, loci, s3): self.calls.append(5); return {"binding_decisions": {}}
    def stage6(self, loci): self.calls.append(6); return {"witnesses": {"7.1": "COMMENTARY-TEXT"}}


def contract_answer(stage):
    key = S.CONTRACTS[stage][1][0]
    if stage == 5:
        return json.dumps({"verses": [{"locus": "7.1", "line": "L5", "slotted": "L5"}]})
    if stage == 6:
        return json.dumps({"verses": [{"locus": "7.1", "line": "L5", "slotted": "L5", "readings": []}]})
    return json.dumps({key: []})


def test_run_passage_fresh_calls_in_order_with_commentary_last(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "RUNS", tmp_path)
    monkeypatch.setattr(S, "ROOT", tmp_path)
    seen, reviews = [], []

    def call(prompt, thread, work):
        if prompt.startswith("You are a fresh reviewer"):
            reviews.append(thread)
            return '{"findings": [], "scores": []}', "R1", {}, 0.1
        k = int(prompt.split("STAGE ")[1].split(" ")[0])
        seen.append((k, thread, "COMMENTARY-TEXT" in prompt))
        return contract_answer(k), "T1", {"input_tokens": 1, "cached_input_tokens": 0, "output_tokens": 1}, 0.1

    prov = FakeProvider()
    rec = S.run_passage(["7.1"], "r", prov, call=call)
    assert reviews == [None]                    # the reviewer is a fresh conversation, not the writer's
    assert json.loads((tmp_path / "internal/gita_pipeline/library/lines.json").read_text()) == {"7.1": "L5"}
    assert [s[0] for s in seen] == [1, 2, 3, 4, 5, 6]
    assert all(t is None for _, t, _ in seen)                                     # every stage a fresh call
    assert [c for _, _, c in seen] == [False] * 5 + [True]                       # commentary only at stage 6
    assert prov.calls == [1, 2, 3, 4, 5, 6]
    assert rec["commentary_changes"] == []
    assert (tmp_path / "r/session/7.1-7.1/record.json").exists()
    for k in range(1, 7):
        assert (tmp_path / f"r/session/7.1-7.1/stage{k}.answer.txt").exists()


def test_invalid_answer_gets_one_correction_then_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "RUNS", tmp_path)
    n = {"calls": 0}

    def call(prompt, thread, work):
        n["calls"] += 1
        return "not json", "T", {}, 0.0

    rec = S.run_passage(["7.1"], "r", FakeProvider(), call=call)
    assert n["calls"] == 2                      # the answer and one correction
    assert len(rec["stages"]) == 1 and rec["stages"][0]["errors"]


def test_dry_run_builds_every_prompt_without_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "RUNS", tmp_path)

    def call(*a):
        raise AssertionError("no model call in a dry run")

    rec = S.run_passage(["7.1", "7.2"], "r", FakeProvider(), call=call, dry=True)
    assert [s["stage"] for s in rec["stages"]] == [1, 2, 3, 4, 5, 6]
    assert (tmp_path / "r/session/7.1-7.2/stage6.prompt.txt").read_text().count("COMMENTARY-TEXT") == 1


def test_position_is_section_0_0_only_with_no_commentator_and_no_answer():
    pos = S.rulebook_position(RULEBOOK)
    assert "intentional in every part" in pos and "not allegory" in pos
    assert "Yāska" not in pos and "Amarakośa" not in pos                     # the explanation for people stays out
    assert not re.search(r"Abhinavagupta|Madhva|Śaṅkara|Rāmānuja|Aurobindo", pos)
    assert ">" not in pos.splitlines()[1]                                     # the quote markers are removed


TEST_ANSWERS = ("hare-bearing", "radiance-rich", "Pale One", "without remainder", "holds the kingdom",
                "son of Kuntī", "Manu's human", "jñāna-vijñāna", "puṇya gandha", "becomings")


def test_no_prompt_carries_an_example_or_a_test_answer():
    for k in range(1, 7):
        p = S.build_prompt(k, ["7.1"], {}, RULEBOOK)
        assert "«" not in p and "»" not in p, k
        for a in TEST_ANSWERS:
            assert a not in p, (k, a)


def test_strip_examples_spans_lines():
    assert S.strip_examples("a «(x)» b\n  «- y\n  z»\n- w") == "a b\n\n- w"


def test_stage1_view_drops_commentary_warrants_and_bulk():
    v = {"locus": "7.1", "text": "t", "words": [
        {"i": 0, "form": "a", "pada": "a", "status": "fork", "forks": [
            {"reading": "r1", "warrant": "gita/gita word list agrees", "analysis": {"stem": "a", "kind": "subanta"}},
            {"reading": "r2", "warrant": "3.2.126 lakṣaṇahetvoḥ kriyāyāḥ", "analysis": {"stem": "a"}}],
         "decode": {"steps": [{"sutra": "4.1.2", "text": "sup", "kashika": "path:1", "sk": "path:2", "result": "a+su"}]},
         "dispositions": {"g-1": "dropped"}, "sources": ["commentator: X"]}]}
    out = S.stage1_view(v)
    w = out["words"][0]
    assert [o["warrant"] for o in w["options"]] == ["admitted by the grammar", "3.2.126 lakṣaṇahetvoḥ kriyāyāḥ"]
    assert "kashika" not in json.dumps(out) and "dispositions" not in w and "sources" not in w
    assert out["split"] == ["a"]


def test_line_checks_coverage_and_slot_equality():
    final = {"verses": [{"locus": "7.1", "line": "Hear that.", "slotted": "{12:Hear} {11:that}."}]}
    errs = S.line_checks(["7.1"], final, {"7.1": [11, 12, 13]})
    assert errs == ["7.1: words [13] have no place in the line (L1)"]
    final["verses"][0]["line"] = "Hear this."
    assert any("does not equal" in e for e in S.line_checks(["7.1"], final, {"7.1": [11, 12]}))


def test_library_update_keeps_precedents(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "ROOT", tmp_path)
    S.update_library(["7.1"], {"verses": [{"locus": "7.1", "line": "x"}]},
                     [{"lemma": "āśraya", "rendering": "stay", "kind": "translate", "why": "w"}])
    S.update_library(["7.9"], {"verses": [{"locus": "7.9", "line": "y"}]},
                     [{"lemma": "āśraya", "rendering": "stay", "kind": "translate", "why": "w"}])
    lib = json.loads((tmp_path / "internal/gita_pipeline/library/library.json").read_text())
    assert lib["āśraya"][0]["loci"] == ["7.1", "7.9"] and lib["āśraya"][0]["status"] == "provisional"




def test_plain_root_strips_dhatupatha_markers():
    assert [S.plain_root({"dhatu": d}) for d in ("yujim̐r", "yujam̐", "śiṣḷ~", "yatīm̐")] == ["yuj", "yuj", "śiṣ", "yat"]
    assert S.plain_root({"root": "jñā", "dhatu": "jñā"}) == "jñā"


def test_compound_members_skips_prefixes():
    class LX:
        def split_compound(self, s):
            return ("sa", "vijñāna")
    assert S.compound_members(LX(), {"analysis": {"stem": "savijñāna"}}, "savijñāna") == ["vijñāna"]


def test_several_lines_in_line_are_rejected():
    final = {"verses": [{"locus": "7.1", "line": "A.\nB.", "slotted": "{0:A.}\n{0:B.}"}]}
    assert any("several lines" in e for e in S.line_checks(["7.1"], final, {"7.1": [0]}))


class _G:
    def __init__(self, words): self.words = words
    def verse_grammar(self, l): return {"locus": l, "words": self.words}


class _LX:
    def split_compound(self, s): return ("āsakta", "manas") if s == "āsaktamanas" else ()


def test_stage5_sends_owner_rows_for_compound_members_and_no_english_list(monkeypatch):
    """The audit's failure: āsaktamanas never found the owner's manas row, and stage 5 got junk English."""
    monkeypatch.setattr(S, "verse_text", lambda l: "mayy āsaktamanāḥ pārtha")
    prov = S.RecordProvider.__new__(S.RecordProvider)
    prov.g = _G([{"i": 0, "form": "āsaktamanāḥ", "analysis": {"stem": "āsaktamanas"}},
                 {"i": 1, "form": "avaśiṣyate", "analysis": {"stem": None, "root": {"dhatu": "śiṣḷ~"}}},
                 {"i": 2, "form": "aśeṣataḥ", "analysis": {"stem": "aśeṣa", "root": {"dhatu": "śiṣḷ~"}}}])
    prov.lx = _LX()
    prov.library = S.Library.__new__(S.Library)
    prov.library._rows = lambda l: [{"term": "manas.faculty", "policy": "preserve", "keep": "manas",
                                     "forbidden": ["mind"]}] if l == "manas" else []
    prov.library.provisional = {}
    m = prov.stage5(["7.1"], {})
    assert m["binding_decisions"]["manas"][0]["forbidden"] == ["mind"]
    assert m["root_echoes"]["7.1"] == [{"root": "śiṣ", "words": [{"i": 1, "form": "avaśiṣyate"}, {"i": 2, "form": "aśeṣataḥ"}]}]
    assert m["verses"]["7.1"].startswith("mayy")
    assert set(m) == {"verses", "binding_decisions", "root_echoes"}           # no English candidate list


def test_session_never_loads_the_english_layer_or_a_local_model():
    src = (HERE / "session.py").read_text(encoding="utf-8")
    assert "ollama" not in src and "english_bench" not in src and '"english")' not in src


def test_members_drop_prefixes_and_pronouns_and_kit_forms_are_not_split():
    class LX:
        def split_compound(self, s): return {"samagra": ("sam", "agra"), "jñāna": ("jña", "ana")}.get(s, ())
    assert S.compound_members(LX(), {"analysis": {"stem": "madāśraya", "members": ["mat", "āśraya"]}}, "madāśraya") == ["āśraya"]
    assert S.compound_members(LX(), {"analysis": {"stem": "samagra", "kind": "subanta"}}, "samagra") == ["agra"]
    assert S.compound_members(LX(), {"analysis": {"stem": "jñāna", "kind": "krdanta"}}, "jñāna") == []


def test_stage3_record_keeps_sources_and_drops_bookkeeping():
    rec = {"schema": 1, "lemma": "x", "senses": {"kosha": [], "skd_vcp": [{"t": 1}]}, "empty_reason": "long",
           "root_candidates": [{"dp": "1"}], "excluded": [1], "derivations": []}
    assert S.stage3_record(rec) == {"lemma": "x", "senses": {"skd_vcp": [{"t": 1}]}}
    assert S.stage3_record({"lemma": "y", "senses": {"kosha": []}}) == {"lemma": "y", "no_entry": True}


def test_particles_and_pronouns_are_closed_class():
    for w in ("api", "na", "iha", "asmad", "yuṣmad", "tad", "yad", "kim", "cid", "yathā"):
        assert w in S.CLOSED_CLASS
    for w in ("yoga", "manas", "aśeṣatas", "tattvatas", "jñāna"):
        assert w not in S.CLOSED_CLASS
