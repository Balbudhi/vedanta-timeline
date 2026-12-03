"""contracts.py: the envelope, payload specs, exact coverage and `slotted` parsing (DESIGN v2 §1). The rejection
cases are the bug class CRITIQUE_1_engineering item 5 measured passing today: missing verses, duplicate and
unknown slots, string second lines, unknown fields."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import contracts as K  # noqa: E402
import fakes as F  # noqa: E402

SHA = "a" * 64


def env(payload, stage="M2B", pid="7.1-7.2", sha=SHA, **extra):
    return json.dumps({"schema_version": K.SCHEMA_VERSION, "stage": stage, "passage_id": pid, "input_sha256": sha,
                       "payload": payload, **extra}, ensure_ascii=False)


def verse(locus="7.1"):
    v = F.good_verse()
    v["locus"] = locus
    return v


CTX = {"loci": ["7.1", "7.2"],
       "content_refs": {"7.1#1", "7.1#2", "7.1#3", "7.1#4", "7.1#5", "7.2#0"},
       "all_refs": {"7.1#0", "7.1#1", "7.1#1.0", "7.1#1.1", "7.1#2", "7.1#3", "7.1#4", "7.1#5", "7.2#0"},
       "senses": {}}


def v72():
    return {"locus": "7.2", "primary": {"line": "x", "slotted": "{0:x}", "reading_ids": []}, "second": None,
            "decisions": [{**F.decision(0, "x", "x", sense="s:x/noun#1"), "ref": K.word_ref("7.2", 0)}]}


class Envelope(unittest.TestCase):
    def test_good(self):
        p, errs = K.validate_answer(env({"verses": [verse(), v72()]}), "M2B", "7.1-7.2", SHA, CTX)
        self.assertEqual(errs, [])
        self.assertEqual(len(p["verses"]), 2)

    def test_unknown_envelope_field(self):
        _, errs = K.validate_answer(env({"verses": [verse(), v72()]}, note="hi"), "M2B", "7.1-7.2", SHA, CTX)
        self.assertIn("envelope: unknown field 'note'", errs)

    def test_wrong_stage_passage_hash(self):
        for kw, frag in (({"stage": "M2C"}, "stage"), ({"pid": "7.1-7.3"}, "passage_id"), ({"sha": "b" * 64}, "input_sha256")):
            _, errs = K.validate_answer(env({"verses": [verse(), v72()]}, **kw), "M2B", "7.1-7.2", SHA, CTX)
            self.assertTrue(any(frag in e for e in errs), (kw, errs))

    def test_unknown_nested_field(self):
        v = verse()
        v["decisions"][0]["confidence"] = 0.9
        _, errs = K.validate_answer(env({"verses": [v, v72()]}), "M2B", "7.1-7.2", SHA, CTX)
        self.assertTrue(any("unknown field 'confidence'" in e for e in errs), errs)

    def test_missing_verse(self):
        _, errs = K.validate_answer(env({"verses": [verse()]}), "M2B", "7.1-7.2", SHA, CTX)
        self.assertIn("missing verse '7.2'", errs)

    def test_duplicate_verse_and_decision(self):
        _, errs = K.validate_answer(env({"verses": [verse(), verse(), v72()]}), "M2B", "7.1-7.2", SHA, CTX)
        self.assertIn("duplicate verse '7.1'", errs)
        v = verse()
        v["decisions"].append(copy.deepcopy(v["decisions"][0]))
        _, errs = K.validate_answer(env({"verses": [v, v72()]}), "M2B", "7.1-7.2", SHA, CTX)
        self.assertIn("7.1: duplicate decision '7.1#1'", errs)

    def test_missing_and_unknown_decision(self):
        v = verse()
        v["decisions"] = v["decisions"][1:] + [F.decision(9, "x", "x", sense="s")]
        _, errs = K.validate_answer(env({"verses": [v, v72()]}), "M2B", "7.1-7.2", SHA, CTX)
        self.assertIn("7.1: missing decision '7.1#1'", errs)
        self.assertIn("7.1: unknown decision '7.1#9'", errs)

    def test_string_second_line(self):
        v = verse()
        v["second"] = "or: by yoking yoga"
        _, errs = K.validate_answer(env({"verses": [v, v72()]}), "M2B", "7.1-7.2", SHA, CTX)
        self.assertIn("payload.verses[0].second: expected an object, got str", errs)

    def test_member_decision_allowed(self):
        v = verse()
        v["decisions"].append(F.decision(1, "manas", "manas", how="keep", path=(1,)))
        _, errs = K.validate_answer(env({"verses": [v, v72()]}), "M2B", "7.1-7.2", SHA, CTX)
        self.assertEqual(errs, [])

    def test_bad_ref_and_enum(self):
        v = verse()
        v["decisions"][0]["ref"] = {"locus": "7.1", "i": -1, "member_path": []}
        v["decisions"][1]["how"] = "gloss"
        _, errs = K.validate_answer(env({"verses": [v, v72()]}), "M2B", "7.1-7.2", SHA, CTX)
        self.assertTrue(any(".i: expected an integer >= 0" in e for e in errs))
        self.assertTrue(any("'gloss' is not one of" in e for e in errs))

    def test_json_in_fence_and_garbage(self):
        raw = "```json\n" + env({"verses": [verse(), v72()]}) + "\n```"
        self.assertEqual(K.validate_answer(raw, "M2B", "7.1-7.2", SHA, CTX)[1], [])
        self.assertEqual(K.parse_json("no json")[1], ["no JSON object in the answer"])


class Slotted(unittest.TestCase):
    def parse(self, slotted, line, content={1, 2, 3}, closed={0}):
        return K.parse_slotted(slotted, line, set(content), set(closed))

    def test_good_and_closed_optional(self):
        slots, errs = self.parse("{1:a} {2:b} of {3:c}.", "a b of c.")
        self.assertEqual((slots, errs), ({1: "a", 2: "b", 3: "c"}, []))

    def test_duplicate_slot(self):
        _, errs = self.parse("{1:a} {1:b} {2:c} {3:d}", "a b c d")
        self.assertIn("duplicate slot index 1", errs)

    def test_unknown_slot(self):
        _, errs = self.parse("{1:a} {2:b} {3:c} {7:d}", "a b c d")
        self.assertIn("unknown slot index 7", errs)

    def test_missing_content_word(self):
        _, errs = self.parse("{1:a} {2:b}", "a b")
        self.assertIn("word 3 has no slot", errs)

    def test_closed_word_twice(self):
        _, errs = self.parse("{0:me} {1:a} {2:b} {3:c} {0:me}", "me a b c me")
        self.assertIn("duplicate slot index 0", errs)

    def test_line_mismatch_and_stray_brace(self):
        _, errs = self.parse("{1:a} {2:b} {3:c}", "a b d")
        self.assertIn("the slotted line joined does not equal the line", errs)
        _, errs = self.parse("{1:a} {2:b} {3:c} {x:d}", "a b c {x:d}")
        self.assertIn("a brace outside a well-formed {i:text} slot", errs)


class Coverage(unittest.TestCase):
    M1CTX = {"loci": ["7.1"], "content_refs": {"7.1#1", "7.1#2", "7.1#3", "7.1#4", "7.1#5"},
             "all_refs": CTX["all_refs"], "forks": {"7.1#4": {"7.1#4:0", "7.1#4:1"}},
             "evidence_ids": {"gram:7.1#%d" % i for i in range(6)} | {"lex:7.1#1"}}

    def test_m1_good(self):
        self.assertEqual(K.validate_answer(env(F.M1_GOOD, "M1", "7.1"), "M1", "7.1", SHA, self.M1CTX)[1], [])

    def test_m1_missing_word_unknown_option_unresolved_evidence(self):
        p = copy.deepcopy(F.M1_GOOD)
        p["words"] = p["words"][1:]
        p["forks"][0]["chosen_option_ids"] = ["7.1#4:9"]
        p["forks"][0]["evidence_ids"] = ["sankara:7.1"]
        _, errs = K.validate_answer(env(p, "M1", "7.1"), "M1", "7.1", SHA, self.M1CTX)
        self.assertIn("missing word '7.1#1'", errs)
        self.assertIn("fork 7.1#4: unknown option '7.1#4:9'", errs)
        self.assertIn("fork 7.1#4: evidence id 'sankara:7.1' does not resolve", errs)

    def test_m1_missing_fork(self):
        p = copy.deepcopy(F.M1_GOOD)
        p["forks"] = []
        self.assertIn("missing fork '7.1#4'", K.validate_answer(env(p, "M1", "7.1"), "M1", "7.1", SHA, self.M1CTX)[1])

    def test_m2a_too_many_candidates_and_foreign_sense(self):
        p = copy.deepcopy(F.M2A_GOOD)
        p["words"][0]["candidates"] = ["a", "b", "c", "d"]
        p["words"][1]["senses"] = ["s9"]
        ctx = {"required_refs": {"7.1#1", "7.1#2", "7.1#4", "7.1#5"}, "allowed_refs": CTX["all_refs"],
               "senses": {"7.1#2": {"s1"}}}
        _, errs = K.validate_answer(env(p, "M2A", "7.1"), "M2A", "7.1", SHA, ctx)
        self.assertIn("word 7.1#1: 4 candidates (at most 3)", errs)
        self.assertIn("word 7.1#2: sense 's9' is not one of M1's active senses", errs)

    def test_m4_witness_coverage_and_options(self):
        p = F.Script().default("M4", "")
        ctx = {"all_refs": CTX["all_refs"], "forks": {"7.1#4": {"7.1#4:0", "7.1#4:1"}},
               "witness_ids": ["w:7.1#4:construal0", "w:7.1#2:synonyms0", "w:7.1#5:vigraha0"],
               "evidence_ids": {"gram:7.1#2"}}
        _, errs = K.validate_answer(env(p, "M4", "7.1"), "M4", "7.1", SHA, ctx)
        self.assertEqual(errs, ["witness 'w:7.1#5:vigraha0' is not accounted for by any reading"])
        ctx["witness_ids"] = ctx["witness_ids"][:2]
        p["readings"][1]["option_ids"] = ["7.1#4:0"]
        p["readings"][1]["evidence_ids"] = ["gram:7.1#2", "sankara:7.1"]
        _, errs = K.validate_answer(env(p, "M4", "7.1"), "M4", "7.1", SHA, ctx)
        self.assertEqual(errs, ["reading r2: option_ids without a fork_id",
                                "reading r2: evidence id 'sankara:7.1' does not resolve"])

    def test_m4_status_and_named_commentator(self):
        import re
        p = F.Script().default("M4", "")
        ctx = {"all_refs": CTX["all_refs"], "forks": {"7.1#4": {"7.1#4:0", "7.1#4:1"}},
               "witness_ids": ["w:7.1#4:construal0", "w:7.1#2:synonyms0"], "evidence_ids": {"gram:7.1#2"},
               "names": re.compile("Baladeva")}
        p["readings"][1]["reading"] = "as Baladeva reads it, very firmly"
        _, errs = K.validate_answer(env(p, "M4", "7.1"), "M4", "7.1", SHA, ctx)
        self.assertEqual(errs, ["reading r2: `reading` names a commentator; state the reading of the Sanskrit word only"])
        p["readings"][1]["status"] = "in_line"
        _, errs = K.validate_answer(env(p, "M4", "7.1"), "M4", "7.1", SHA, ctx)
        self.assertTrue(any("'in_line' is not one of" in e for e in errs))

    def test_partial_verses_for_c_and_d(self):
        ctx = {**CTX, "required_loci": ["7.2"]}
        self.assertEqual(K.validate_answer(env({"verses": [v72()]}), "M2B", "7.1-7.2", SHA, ctx)[1], [])
        self.assertIn("missing verse '7.2'", K.validate_answer(env({"verses": [verse()]}), "M2B", "7.1-7.2", SHA, ctx)[1])

    def test_m4_has_no_english_field(self):
        p = F.Script().default("M4", "")
        p["readings"][0]["line"] = "by yoking yoga"
        _, errs = K.validate_answer(env(p, "M4", "7.1"), "M4", "7.1", SHA, {})
        self.assertTrue(any("unknown field 'line'" in e for e in errs))

    def test_m2d_reading_without_fork_not_on_second_line(self):
        p = {"verses": [verse()], "placements": [{"reading_id": "r2", "placed": "second", "why": ""}]}
        ctx = {**CTX, "loci": ["7.1"], "missing_readings": {"r2": None}}
        _, errs = K.validate_answer(env(p, "M2D", "7.1"), "M2D", "7.1", SHA, ctx)
        self.assertIn("reading r2 has no grammatical fork: it goes in the primary line or is rejected", errs)

    def test_m5v_exactly_once(self):
        p = {"decisions": [{"finding_id": "f1", "accepted": True, "why": ""},
                           {"finding_id": "f1", "accepted": False, "why": ""}]}
        _, errs = K.validate_answer(env(p, "M5V", "7.1"), "M5V", "7.1", SHA, {"finding_ids": ["f1", "f2"]})
        self.assertEqual(errs, ["duplicate finding 'f1'", "missing finding 'f2'"])

    def test_m5r_scores_range_and_evidence(self):
        p = {"findings": [{"id": "f1", "severity": "S3", "rule_id": "L6", "ref": None, "says": "", "evidence_ids": ["zz"],
                           "edit": None}], "scores": [{"locus": "7.1", "fidelity": 6, "english": 3}]}
        _, errs = K.validate_answer(env(p, "M5R", "7.1"), "M5R", "7.1", SHA, {"loci": ["7.1"], "known_ids": set()})
        self.assertEqual(errs, ["score 7.1.fidelity = 6 is outside 1-5", "finding f1: evidence id 'zz' does not resolve"])


class ContractText(unittest.TestCase):
    def test_every_stage_has_a_contract_example(self):
        for st, spec in K.SPECS.items():
            t = K.contract_text(st, "7.1", SHA, spec)
            self.assertIn(f'"stage": "{st}"', t)
            self.assertIn(SHA, t)

    def test_bundle_sha_changes_with_any_part(self):
        v = verse()
        a = K.bundle_sha(v)
        v["decisions"][0]["why"] = "other"
        self.assertNotEqual(a, K.bundle_sha(v))


if __name__ == "__main__":
    unittest.main()
