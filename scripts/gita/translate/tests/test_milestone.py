"""milestone.py on session records (run/RUN/passages/<pid>/record.json and calls/): the measured defects of
AUDIT_DOWNSTREAM §4.3 (D1 fixed errors reported as current, D2 the cost denominator, D3 edit detection, D4 second
lines), owner rows on the aligned rendering, and the gold scorer. Records come from a real passage run with the
fake model (tests/fakes.py) or are small synthetic dicts; the gold here is synthetic, never the real gold."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fakes as F  # noqa: E402
import milestone as M  # noqa: E402
import session as SS  # noqa: E402

RULEBOOK = (HERE.parents[2] / "docs/GITA_RULEBOOK.md").read_text(encoding="utf-8")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runs = Path(self.tmp.name) / "run"

    def tearDown(self):
        self.tmp.cleanup()

    def run_fake(self, model=None, run="r"):
        p = SS.run_passage(["7.1"], run, F.FakeProvider(), model or F.Script(), runs_dir=self.runs, policy=F.POLICY,
                           book_path=Path(self.tmp.name) / "book.json", rule_text=RULEBOOK)
        return p

    def recs(self, run="r"):
        return M.records(run, ["7.1"], self.runs)

    def rewrite(self, fn, run="r"):
        d, r = self.recs(run)[0]
        fn(r)
        (d / "record.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")


class Basics(Base):
    def test_loci_range(self):
        self.assertEqual(M.loci_range("7.1-7.12"), [f"7.{i}" for i in range(1, 13)])
        self.assertEqual(M.loci_range("7.1-3"), ["7.1", "7.2", "7.3"])
        self.assertEqual(M.loci_range("7.4"), ["7.4"])

    def test_records_read_the_session_layout(self):
        self.run_fake()
        recs = self.recs()
        self.assertEqual([(d.name, r["status"]) for d, r in recs], [("7.1-7.1", "committed")])
        self.assertEqual(M.records("r", ["7.2"], self.runs), [])


class OwnerRows(Base):
    def test_the_aligned_word_only_and_both_lines(self):
        self.run_fake()
        self.assertEqual(M.check_owner_rows(self.recs(), F.POLICY), [])

        def mind_in(i, which="primary"):
            def fn(r):
                v = F.good_verse(mind_in=i)
                fin = r["final"]["verses"][0]
                if which == "primary":
                    fin.update(line=v["primary"]["line"], slotted=v["primary"]["slotted"])
                else:
                    fin["second"] = {**v["primary"], "fork_ids": ["7.1#4"]}
            return fn

        self.rewrite(mind_in(5))                      # "mind" in śṛṇu's slot: no word governed by manas
        self.assertEqual(M.check_owner_rows(self.recs(), F.POLICY), [])
        self.rewrite(mind_in(1))                      # "mind" for āsaktamanāḥ (member manas)
        v = M.check_owner_rows(self.recs(), F.POLICY)
        self.assertTrue(any("'mind'" in x and "primary line" in x for x in v), v)
        self.run_fake(run="s")
        self.rewrite(mind_in(1, "second"), run="s")
        v = M.check_owner_rows(self.recs("s"), F.POLICY)
        self.assertTrue(any("'mind'" in x and "second line" in x for x in v), v)


class Prompts(Base):
    def test_order_and_contamination_over_every_prompt(self):
        self.run_fake()
        rep = M.check_prompts(self.recs())
        self.assertEqual((rep["order"], rep["contamination"]), ([], []))   # the M4 prompt names a commentator: allowed
        self.assertGreaterEqual(rep["prompts"], 7)
        d, _ = self.recs()[0]
        p = next((d / "calls").glob("*-M2B.a0.prompt.txt"))
        p.write_text(p.read_text(encoding="utf-8") + "\nas Śaṅkara reads it «example» w:7.1#4:construal0",
                     encoding="utf-8")
        rep = M.check_prompts(self.recs())
        self.assertEqual(len(rep["order"]), 2)                               # the name and the witness id
        self.assertEqual(len(rep["contamination"]), 1)


class Records(Base):
    def test_fixed_errors_are_not_current_D1(self):
        m = F.Script(M2B=lambda prompt: F.wrap(prompt, {"verses": [F.good_verse(mind_in=1)]}))
        self.run_fake(m)
        rep = M.check_records(self.recs())
        self.assertEqual(rep["status"], {"7.1-7.1": "committed"})
        self.assertEqual(rep["code_errors"], [])
        self.assertGreaterEqual(rep["fixed_during_run"], 1)

    def test_applied_edit_must_be_held_D3(self):
        self.run_fake()
        rep = M.check_records(self.recs())
        self.assertEqual(rep["unapplied_edits"], [])
        _, r = self.recs()[0]
        self.assertTrue(any(e["applied"] for e in r["edits"]))

        def undo(r):
            f = r["review"]["findings"][0]
            for d in r["final"]["verses"][0]["decisions"]:
                if d["ref"]["i"] == 4:
                    d["why"] = "not the edit"
            self.assertIn("decisions", f["edit"]["new"])
        self.rewrite(undo)
        self.assertEqual(len(M.check_records(self.recs())["unapplied_edits"]), 1)

    def test_blocked_passage_errors_are_current(self):
        self.run_fake()

        def block(r):
            r["status"] = "blocked"
            r["hard_errors"] = [{"locus": "7.1", "msg": "x"}]
        self.rewrite(block)
        self.assertEqual(M.check_records(self.recs())["code_errors"], ["7.1-7.1: 7.1: x"])


class Cost(unittest.TestCase):
    def test_completed_and_run_separately_D2(self):
        with tempfile.TemporaryDirectory() as t:
            run_dir = Path(t)
            recs = [(Path("a"), {"loci": ["7.1", "7.2"], "status": "committed",
                                 "cost": {"input_tokens": 1000, "cached_input_tokens": 10, "output_tokens": 100,
                                          "model_seconds": 40.0, "end_to_end_seconds": 60.0}}),
                    (Path("b"), {"loci": ["7.3"], "status": "blocked",
                                 "cost": {"input_tokens": 500, "cached_input_tokens": 0, "output_tokens": 50,
                                          "model_seconds": 20.0, "end_to_end_seconds": 25.0}})]
            cdir = run_dir / "chapter" / "7" / "calls"
            cdir.mkdir(parents=True)
            (cdir / "01-CC.json").write_text(json.dumps({"attempts": [{"usage": {"input_tokens": 7, "output_tokens": 3},
                                                                       "seconds": 2.5}]}), encoding="utf-8")
            (run_dir / "report.json").write_text(json.dumps({"cost": {"run_end_to_end_seconds": 99.0}}), encoding="utf-8")
            c = M.cost(recs, run_dir)
        self.assertEqual((c["completed"]["passages"], c["completed"]["verses"]), (1, 2))
        self.assertEqual(c["completed"]["per_verse"]["input_tokens"], 500.0)        # 1000 over its own 2 verses
        self.assertEqual(c["completed"]["per_verse"]["model_seconds"], 20.0)
        self.assertEqual(c["completed"]["per_verse"]["end_to_end_seconds"], 30.0)
        self.assertEqual(c["run"]["input_tokens"], 1000 + 500 + 7)
        self.assertEqual(c["run"]["model_seconds"], 62.5)
        self.assertEqual(c["run"]["not_completed"], ["b"])
        self.assertEqual(c["run"]["run_end_to_end_seconds"], 99.0)


class Blind(unittest.TestCase):
    def test_second_lines_reach_the_judges_D4(self):
        lines = {"7.1": {"line": "A", "slotted": "{0:A}", "second": {"line": "A2", "slotted": "{0:A2}"}}}
        base = {"7.1": {"line": "B", "slotted": "{0:B}", "second": "B2"}}
        pkt, key = M.blind_packet(lines, base, ["7.1"], verse_text=lambda loc: "iast")
        self.assertIn("A2", pkt)
        self.assertIn("B2", pkt)
        self.assertEqual(sorted(key["7.1"].values()), ["baseline", "pipeline"])
        self.assertNotIn("pipeline", pkt)


class Gold(Base):
    def gold(self, **over):
        g = {"version": 1, "verses": {"7.1": {
            "words": [],
            "forks": [{"id": "7.1#4:relation", "question": "q", "acceptable": ["lakṣaṇa: while", "hetu: by"],
                       "both_valid": True, "why": "", "sources": []},
                      {"id": "7.1#9:x", "question": "q", "acceptable": ["only"], "both_valid": False, "why": "",
                       "sources": []}],
            "senses": [{"i": 1, "member_path": [1], "expected": "", "keys": ["first sen"], "sources": [], "why": ""},
                       {"i": 3, "member_path": [], "expected": "", "keys": ["=yoga"], "sources": [], "why": ""},
                       {"i": 2, "member_path": [], "expected": "", "keys": ["=pṛth"], "sources": [], "why": ""},
                       {"i": None, "member_path": [], "expected": "", "keys": ["how you"], "sources": [], "why": "",
                        "role": "speaker"}],
            "echoes": [{"words": [3, 4], "root": "yuj", "kind": "same root"}]}}}
        g["verses"]["7.1"].update(over)
        p = Path(self.tmp.name) / "gold.json"
        p.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
        return p

    def set_options(self, readings):
        def fn(r):
            f = r["prepared"]["verses"][0]["forks"][0]
            for o, rd in zip(f["options"], readings):
                o["reading"] = rd
        self.rewrite(fn)

    def test_scores(self):
        self.run_fake()
        self.set_options(["śatṛ lakṣaṇa", "śatṛ hetu"])
        sc = M.score_gold("r", self.gold(), self.runs)
        fk = {x["id"]: x for x in sc["forks"]["items"]}
        self.assertEqual(fk["7.1#4:relation"]["status"], "right")       # M1 chose both options; both are valid
        self.assertEqual(fk["7.1#9:x"]["status"], "not_offered")
        s = sc["senses"]["items"]
        self.assertEqual([(x["in_m1"], x["reaches_line"]) for x in s[:3]],
                         [(False, True),     # M1's sense text is 't'; word 1 cites 'fastened: first sense'
                          (False, None),     # yoga is kept in Sanskrit: the word carries itself, not line-scored
                          (False, False)])   # '=pṛth' must be a whole word: 'Pṛthā' does not match
        self.assertIs(s[1]["kept"], True)
        self.assertIs(s[3]["in_m1"], True)  # the role entry is looked for in M1's construal

    def test_partial_wrong_and_unmapped(self):
        self.run_fake()
        self.set_options(["śatṛ lakṣaṇa", "śatṛ hetu"])

        def one_choice(r):
            r["m1"]["forks"][0]["chosen_option_ids"] = ["7.1#4:0"]
        self.rewrite(one_choice)
        sc = M.score_gold("r", self.gold(), self.runs)
        self.assertEqual(sc["forks"]["items"][0]["status"], "partial")
        g = self.gold(forks=[{"id": "7.1#4:relation", "question": "q", "acceptable": ["lakṣaṇa"],
                              "rejected": ["hetu"], "both_valid": False, "why": "", "sources": []}])

        def other(r):
            r["m1"]["forks"][0]["chosen_option_ids"] = ["7.1#4:1"]
        self.rewrite(other)
        self.assertEqual(M.score_gold("r", g, self.runs)["forks"]["items"][0]["status"], "wrong")
        self.set_options(["no", "tokens"])
        sc = M.score_gold("r", g, self.runs)
        self.assertEqual(sc["forks"]["items"][0]["status"], "unmapped")
        om = {"7.1#4:relation": {"acceptable": [["7.1#4:1"]], "rejected": [["7.1#4:0"]]}}
        self.assertEqual(M.score_gold("r", g, self.runs, option_map=om)["forks"]["items"][0]["status"], "right")

    def test_sense_keys_reach_the_line_through_cited_senses(self):
        self.run_fake()
        g = self.gold(senses=[{"i": 1, "member_path": [], "expected": "", "keys": ["first sen"], "sources": [],
                               "why": ""}])
        sc = M.score_gold("r", g, self.runs)
        self.assertTrue(sc["senses"]["items"][0]["reaches_line"])        # 'fastened: first sense' is cited for 1

    def test_echoes_found_and_kept(self):
        self.run_fake()
        sc = M.score_gold("r", self.gold(), self.runs)
        e = sc["echoes"]["items"][0]
        self.assertTrue(e["found"])             # the prepared echo √yuj holds words 3 and 4
        self.assertFalse(e["kept"])             # 'yoga' / 'yoking' share only 'yo' (shares_stem needs 4 letters)

    def test_no_gold_text_in_the_result(self):
        self.run_fake()
        sc = M.score_gold("r", self.gold(), self.runs)
        txt = json.dumps(sc, ensure_ascii=False)
        for secret in ("lakṣaṇa: while", "first sen", "=yoga", "how you"):
            self.assertNotIn(secret, txt)


if __name__ == "__main__":
    unittest.main()
