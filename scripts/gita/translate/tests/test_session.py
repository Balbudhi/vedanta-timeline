"""session.py and run.py: the passage loop with a fake model and fake providers (DESIGN v2 §3-§6, §7.1;
CRITIQUE_2_intent N2, N3, N5, N6). Expected values come from the design and the fake world (tests/fakes.py),
not from the code's output. No real model is called."""
import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import contracts as K  # noqa: E402
import fakes as F  # noqa: E402
import run as R  # noqa: E402
import session as SS  # noqa: E402
import state as S  # noqa: E402

RULEBOOK = (HERE.parents[2] / "docs/GITA_RULEBOOK.md").read_text(encoding="utf-8")
PRE_WITNESS = ("M1", "M1U", "M2A", "M2B", "M2CB1", "M2CB2")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runs = Path(self.tmp.name) / "run"
        self.book = Path(self.tmp.name) / "book.json"

    def tearDown(self):
        self.tmp.cleanup()

    def passage(self, model, provider=None, run="r", **kw):
        return SS.run_passage(["7.1"], run, provider or F.FakeProvider(), model, runs_dir=self.runs, policy=F.POLICY,
                              book_path=self.book, rule_text=RULEBOOK, **kw)


# ------------------------------------------------------------------ legacy helpers (study.py, milestone.py use them)
class Helpers(unittest.TestCase):
    def test_rules_verbatim_bounded_and_unknown(self):
        r1 = SS.rulebook_rules(["R1"], RULEBOOK)
        self.assertTrue(r1.startswith("**R1. Order of means.**"))
        self.assertNotIn("**R2.", r1)
        self.assertNotIn("## 2.", SS.rulebook_rules(["U10"], RULEBOOK))
        with self.assertRaises(KeyError):
            SS.rulebook_rules(["U99"], RULEBOOK)
        for ids in SS.RULES.values():
            t = SS.rulebook_rules(ids, RULEBOOK)
            for i in ids:
                self.assertIn(f"**{i}.", t)

    def test_position_has_no_commentator_and_no_example(self):
        pos = SS.rulebook_position(RULEBOOK)
        self.assertIn("intentional in every part", pos)
        self.assertNotIn("Amarakośa", pos)
        self.assertIsNone(re.search(r"Abhinavagupta|Madhva|Śaṅkara|Rāmānuja|Aurobindo", pos))

    def test_strip_examples_spans_lines(self):
        self.assertEqual(SS.strip_examples("a «(x)» b\n  «- y\n  z»\n- w"), "a b\n\n- w")

    def test_plain_root_members_readings_closed(self):
        self.assertEqual([SS.plain_root({"dhatu": d}) for d in ("yujim̐r", "yujam̐", "śiṣḷ~", "yatīm̐")],
                         ["yuj", "yuj", "śiṣ", "yat"])

        class LX:
            def split_compound(self, s):
                return {"samagra": ("sam", "agra")}.get(s, ("sa", "vijñāna"))
        self.assertEqual(SS.compound_members(LX(), {"analysis": {"stem": "savijñāna"}}, "savijñāna"), ["vijñāna"])
        self.assertEqual(SS.compound_members(LX(), {"analysis": {"stem": "madāśraya", "members": ["mat", "āśraya"]}},
                                             "madāśraya"), ["āśraya"])
        self.assertEqual(SS.compound_members(LX(), {"analysis": {"stem": "jñāna", "kind": "krdanta"}}, "jñāna"), [])
        w = {"forks": [{"analysis": {"stem": "a", "root": {"dp": "1"}}}, {"analysis": {"stem": "a", "root": {"dp": "1"}}},
                       {"analysis": {"stem": "b"}}]}
        self.assertEqual([s for s, _ in SS.readings(w)], ["a", "b"])
        for x in ("api", "na", "asmad", "yad", "yathā"):
            self.assertIn(x, SS.CLOSED_CLASS)
        for x in ("yoga", "manas", "jñāna"):
            self.assertNotIn(x, SS.CLOSED_CLASS)

    def test_kept_names_for_study_and_milestone(self):
        for n in ("load_source", "readings", "rulebook_position", "rulebook_rules", "cached_usage", "codex_call"):
            self.assertTrue(callable(getattr(SS, n)), n)

    def test_session_never_loads_a_local_model(self):
        src = (HERE / "session.py").read_text(encoding="utf-8")
        self.assertNotIn("ollama", src)
        self.assertNotIn("english_bench", src)

    def test_normalize_word_from_a_grammar_record(self):
        w = {"i": 4, "form": "yuñjan", "pada": "yuñjan",
             "analysis": {"kind": "krdanta", "stem": "yuñjat", "krt": {"name": "śatṛ"},
                          "root": {"dhatu": "yujim̐r", "root": "yuj", "dp": "07.0007", "upasargas": [], "sanadi": []}}}
        n = SS.normalize_word("7.1", w)
        self.assertEqual((n["lexeme_id"], n["construction"], n["root_id"], n["closed"]),
                         ("dp:07.0007++", "śatṛ", "07.0007", False))


class Models(unittest.TestCase):
    def test_codex_timeout_is_outcome_unknown(self):
        def boom(prompt, thread, work):
            raise subprocess.TimeoutExpired("codex", 3600)
        with self.assertRaises(S.OutcomeUnknown):
            SS.CodexModel(boom).call("p", "T1", {})

    def test_codex_empty_answer_with_error_is_outcome_unknown(self):
        m = SS.CodexModel(lambda p, t, w: ("", "T2", {"error": "codex exit 1"}, 1.0))
        with self.assertRaises(S.OutcomeUnknown) as cm:
            m.call("p", None, {})
        self.assertEqual(cm.exception.thread, "T2")


# ------------------------------------------------------------------ the loop
class FullPassage(Base):
    def test_end_to_end(self):
        m = F.Script()
        p = self.passage(m)
        rec = p.record
        self.assertEqual(rec["status"], "committed", rec.get("blocked"))
        self.assertEqual([c[0] for c in m.log], ["M1", "M2A", "M2B", "M4", "M2D", "M5R", "M5V"])
        threads = {c[0]: c[2] for c in m.log}
        self.assertIsNone(threads["M1"])
        self.assertIsNone(threads["M2A"])          # the writer's thread starts at A ...
        self.assertIsNone(threads["M4"])           # ... M4 and the reviewer are fresh threads
        self.assertIsNone(threads["M5R"])
        writer = "T2"                              # Script names threads by call number
        self.assertEqual(threads["M2B"], writer)         # A -> B is one thread (B needs A's reasoning) ...
        self.assertEqual([threads[k] for k in ("M2D", "M5V")], [None, None])     # ... C, D and V are fresh
        self.assertNotIn("M2C", threads)           # no hard errors: no Turn C (CRITIQUE_2 N3)
        # the final state: the accepted edit applied, the M4 reading held, the library rows written
        fin = rec["final"]["verses"][0]
        self.assertIn("r2", fin["reading_ids"])
        d4 = next(d for d in fin["decisions"] if d["ref"]["i"] == 4)
        self.assertEqual(d4["why"], "the śatṛ of 3.2.126 kept as -ing")
        self.assertEqual([r["applied"] for r in rec["edits"]], [True])
        self.assertEqual(rec["hard_errors"], [])
        rows = json.loads((self.runs / "r/library/rows.json").read_text())["rows"]
        self.assertEqual(sorted(r["occurrence"] for r in rows.values()), ["7.1#1", "7.1#2", "7.1#3", "7.1#4", "7.1#5"])
        self.assertFalse(self.book.exists())       # promotion is run.py's step, never the passage's
        # records on disk; costs separate model seconds from end to end
        self.assertTrue((self.runs / "r/passages/7.1-7.1/record.json").exists())
        self.assertEqual(rec["cost"]["model_seconds"], 7 * 1.5)
        self.assertGreaterEqual(rec["cost"]["end_to_end_seconds"], 0)
        self.assertEqual(rec["cost"]["input_tokens"], 70)

    def test_lookups_by_key_and_family(self):
        prov = F.FakeProvider()
        self.passage(F.Script(), prov)
        looked = [c[1] for c in prov.calls if c[0] == "dictionary"]
        self.assertEqual(looked[:4], ["fastened", "son", "yoking", "hear"])     # the Turn A candidates, in order
        self.assertEqual([c[1] for c in prov.calls if c[0] == "family"], ["07.0007", "01.1092"])   # by Dhātupāṭha id;
        # not yoga's root: yoga is decided by its owner row

    def test_dictionary_block_is_in_turn_b(self):
        m = F.Script()
        self.passage(m)
        b = next(c[3] for c in m.log if c[0] == "M2B")
        self.assertIn("wiktionary:yoking/verb#2", b)
        self.assertIn('"root_family": "07.0007"', b)


class AfterTheFirstRealRun(Base):
    """run/ch7-v2b 7.1-7.3 (2026-11-11): commentary additions reached the line through M2-D; reviewer edits were
    rejected for stale spans; resumed threads re-sent the history (43k -> 477k input tokens)."""

    def test_a_witness_only_reading_never_reaches_m2d(self):
        def m4(prompt):
            p = F.Script().default("M4", prompt)
            p["readings"][1].update(reading="ā- intensive: very firmly fastened", ref=F.ref(1, 0),
                                    evidence_ids=["w:7.1#2:synonyms0"])
            return p
        m = F.Script(M4=m4)
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        self.assertNotIn("M2D", [c[0] for c in m.log])
        self.assertEqual([d["id"] for d in p.record["readings_demoted"]], ["r2"])
        self.assertEqual(next(r for r in p.record["readings"] if r["id"] == "r2")["status"], "doctrinal")
        self.assertNotIn("very firmly", p.record["final"]["verses"][0]["line"])

    def test_m2d_gets_the_sanskrit_side_only(self):
        def m4(prompt):
            p = F.Script().default("M4", prompt)
            p["readings"][1]["validity_basis"] = "BASIS-WORDING Baladeva's atimātranirata"
            p["readings"][1]["evidence_ids"] = ["gram:7.1#2", "w:7.1#2:synonyms0"]
            return p
        m = F.Script(M4=m4)
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        d = next(c for c in m.log if c[0] == "M2D")
        self.assertIsNone(d[2])                                         # a fresh call
        for bad in (F.SENTINEL, "w:7.1#", "BASIS-WORDING", "Baladeva", "validity_basis"):
            self.assertNotIn(bad, d[3], bad)
        readings = d[3].split("READINGS:\n")[1].split("\n\nTHE LINES")[0]
        self.assertIn("pārtha: the son of Pṛthā", readings)
        self.assertIn('"id":"gram:7.1#2"', readings)                    # its non-witness evidence, with its text
        m4p = next(c[3] for c in m.log if c[0] == "M4")
        self.assertIn("Readings of degree or intensity, exclusivity ('only'), doctrine, the identity of a referent", m4p)
        r5 = next(c[3] for c in m.log if c[0] == "M5R")
        self.assertNotIn("BASIS-WORDING", r5)
        self.assertNotIn("w:7.1#", r5)

    def test_line_only_review_edit_is_applied(self):
        def review(prompt):
            line = F.material(prompt)["lines"][0]
            pr = copy.deepcopy(line["primary"])
            pr["slotted"] = pr["slotted"].replace("{5:hear}", "{5:hear now}")
            pr["line"] = pr["line"].replace("hear.", "hear now.")
            return {"findings": [{"id": "f1", "severity": "S2", "rule_id": "L3", "ref": F.ref(5), "says": "",
                                  "evidence_ids": [], "edit": {"id": "e1", "locus": "7.1", "base_sha256": line["base_sha256"],
                                                               "old": {"primary": line["primary"]}, "new": {"primary": pr},
                                                               "reason_ids": ["f1"]}}],
                    "scores": [{"locus": "7.1", "fidelity": 5, "english": 5}]}
        m = F.Script(M5R=review)
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        self.assertTrue(p.record["edits"][0]["applied"], p.record["edits"])
        d5 = next(d for d in p.record["final"]["verses"][0]["decisions"] if d["ref"]["i"] == 5)
        self.assertEqual((d5["span"], d5["sense_cited"]), ("hear now", "wiktionary:hear/verb#1"))
        self.assertIn("now", p.lk.dictionary)                           # the added word was looked up before M5V

    def test_fresh_c_d_v_prompts_within_budget_on_three_verses(self):
        prov = ThreeVerses()
        bad = lambda prompt: {"verses": [moved(F.good_verse(mind_in=1), loc) for loc in ("7.1", "7.2", "7.3")]}
        m = ThreeScript(M2B=bad)
        p = SS.run_passage(["7.1", "7.2", "7.3"], "three", prov, m, runs_dir=self.runs, policy=F.POLICY,
                           book_path=self.book, rule_text=RULEBOOK)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        sizes = {c[0]: len(c[3]) for c in m.log}
        self.assertTrue({"M2CB1", "M2D", "M5V"} <= set(sizes), sizes)
        for k in ("M2CB1", "M2D", "M5V"):
            self.assertLessEqual(sizes[k], 40_000, (k, sizes[k]))
            self.assertIsNone(next(c[2] for c in m.log if c[0] == k), k)
        c = next(x[3] for x in m.log if x[0] == "M2CB1")
        for part in ("CONTEXT:", '"understanding"', '"cited_senses"', '"lines"', "RULES (from the rulebook"):
            self.assertIn(part, c)


class LookupsAfterRun3(Base):
    """run ch7-v3: 'insatiable fire' was asked for and the modifier's record never came back."""

    def test_phrase_and_formation_words_get_their_own_records(self):
        a = copy.deepcopy(F.M2A_GOOD)
        a["words"][1]["phrases"] = ["insatiable fire"]
        a["words"][2]["formations"] = [{"form": "unyoked", "parts": ["un-", "yoked"]},
                                       {"form": "hare-bearing", "parts": ["hare", "bearing"]}]
        prov = F.FakeProvider()
        p = self.passage(F.Script(M2A=a), prov)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        looked = [c[1] for c in prov.calls if c[0] == "dictionary"]
        for w in ("insatiable", "fire", "yoked", "hare", "bearing"):
            self.assertIn(w, looked, w)
        self.assertNotIn("un", looked)                                  # an affix is not a word
        self.assertEqual(len(looked), len(set(looked)))                 # deduplicated

    def test_every_content_word_of_the_line_is_looked_up(self):
        prov = F.FakeProvider()
        p = self.passage(F.Script(), prov)
        looked = {c[1] for c in prov.calls if c[0] == "dictionary"}
        for w in ("manas", "pṛthā", "yoga"):                             # inside multi-word spans ('with manas fastened')
            self.assertIn(w, looked, w)
        self.assertFalse({"with", "of", "on", "me"} & looked)            # function words are not looked up
        self.assertTrue(p.lk.has_word("pṛthā"))

    def test_content_words(self):
        self.assertEqual(SS.content_words("the hare-bearing moon’s light"), ["hare-bearing", "hare", "bearing", "moon", "light"])
        self.assertEqual(SS.content_words("un-"), [])


class RepairAfterRun3(Base):
    """run ch7-v3 7.1-7.4: accepted edits added a second line without fork_ids; code rejected them and the passage
    blocked although the line before the edit passed every hard check."""

    @staticmethod
    def second_line(line, fork_ids):
        pr = line["primary"]
        sec = {"line": pr["line"].replace("yoking", "by yoking"), "slotted": pr["slotted"].replace("{4:yoking}", "{4:by yoking}"),
               "fork_ids": fork_ids, "reading_ids": ["7.1#4:1"]}
        return {"id": "e1", "locus": "7.1", "base_sha256": line["base_sha256"], "old": {"second": line["second"]},
                "new": {"second": sec}, "reason_ids": ["f1"]}

    def review(self, prompt):
        line = F.material(prompt)["lines"][0]
        return {"findings": [{"id": "f1", "severity": "S2", "rule_id": "U9", "ref": F.ref(4), "says": "hetu reading",
                              "evidence_ids": [], "edit": self.second_line(line, [])}],
                "scores": [{"locus": "7.1", "fidelity": 4, "english": 4}]}

    def current(self, prompt):
        return json.loads(prompt.split("CURRENT VERSES (full bundle and base_sha256):\n")[1].split("\n\nFORKS")[0])[0]

    def test_repair_names_the_fork(self):
        repair = lambda prompt: {"repairs": [{"finding_id": "f1", "why": "the fork M1 resolved as both",
                                              "edit": self.second_line(self.current(prompt), ["7.1#4"])}]}
        m = F.Script(M5R=self.review, M5X=repair)
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        self.assertEqual(p.record["open_findings"], [])
        self.assertIn("a second line without a fork id", json.dumps(p.record["edits"]))
        self.assertEqual(p.record["final"]["verses"][0]["second"]["fork_ids"], ["7.1#4"])
        x = next(c[3] for c in m.log if c[0] == "M5X")
        forks = json.loads(x.split("FORKS M1 RESOLVED AS BOTH (the only grounds for a second line):\n")[1].split("\n\n")[0])
        self.assertEqual(forks[0]["fork_id"], "7.1#4")
        self.assertEqual(forks[0]["option_ids"], ["7.1#4:0", "7.1#4:1"])
        self.assertIn("a second line without a fork id", x)

    def test_failed_repair_keeps_the_line_and_commits(self):
        repair = lambda prompt: {"repairs": [{"finding_id": "f1", "why": "same", "edit": self.second_line(self.current(prompt), [])}]}
        m = F.Script(M5R=self.review, M5X=repair)
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        self.assertEqual([c[0] for c in m.log].count("M5X"), 1)       # one repair round
        of = p.record["open_findings"]
        self.assertEqual((of[0]["finding_id"], of[0]["locus"]), ("f1", "7.1"))
        self.assertTrue(of[0]["errors"])
        self.assertIsNone(p.record["final"]["verses"][0]["second"])    # the pre-edit line is kept
        self.assertEqual(p.record["hard_errors"], [])
        rows = json.loads((self.runs / "r/library/rows.json").read_text())["rows"]
        self.assertTrue(rows and all(r.get("provisional") for r in rows.values()))
        lib = SS.L
        r2 = next(r for r in rows.values() if r["occurrence"] == "7.1#2")
        self.assertIsNone(lib.fixed_precedent(r2["key_id"], rows))     # never a binding precedent

    def test_withdrawn_repair_is_open_not_blocking(self):
        m = F.Script(M5R=self.review, M5X={"repairs": [{"finding_id": "f1", "why": "no fork fits", "edit": None}]})
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed")
        self.assertIn("withdrawn by the writer", p.record["open_findings"][0]["why"])

    def test_no_repair_turn_without_a_rejection(self):
        m = F.Script()
        self.passage(m)
        self.assertNotIn("M5X", [c[0] for c in m.log])

    def test_second_line_rule_in_the_writer_prompts(self):
        m = F.Script()
        self.passage(m)
        rule = "when the English difference between the readings is a single word's nuance that one rendering can carry"
        for k in ("M2B", "M2D"):
            self.assertIn(rule, next(c[3] for c in m.log if c[0] == k), k)


class OrderGuarantee(Base):
    def test_no_witness_material_before_m4_correction_turns_included(self):
        bad = F.good_verse(mind_in=1)                               # B breaks the manas row -> Turn C
        m = F.Script(M2B={"verses": [bad]})
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        ids = [c[0] for c in m.log]
        self.assertIn("M2CB1", ids)
        for call_id, stage, thread, prompt in m.log:
            if call_id in PRE_WITNESS:
                self.assertNotIn(F.SENTINEL, prompt, call_id)
                self.assertIsNone(SS.WITNESS.search(prompt), (call_id, SS.WITNESS.search(prompt)))
                self.assertNotIn("w:7.1#", prompt, call_id)
        m4 = next(c[3] for c in m.log if c[0] == "M4")
        self.assertIn(F.SENTINEL, m4)
        for call_id in ("M2D", "M5R", "M5V"):                       # after M4: still no commentary text or witness id
            prompt = next(c[3] for c in m.log if c[0] == call_id)
            self.assertNotIn(F.SENTINEL, prompt, call_id)
            self.assertNotIn("w:7.1#", prompt, call_id)

    def test_changing_the_commentary_store_changes_no_pre_witness_input(self):
        a, b = F.Script(), F.Script()
        self.passage(a, F.FakeProvider(witness_text="ONE"), run="a")
        self.passage(b, F.FakeProvider(witness_text="TWO"), run="b")
        pa = {c[0]: K.sha256(c[3]) for c in a.log}
        pb = {c[0]: K.sha256(c[3]) for c in b.log}
        for k in ("M1", "M2A", "M2B"):
            self.assertEqual(pa[k], pb[k], k)
        self.assertNotEqual(pa["M4"], pb["M4"])

    def test_m1_gets_no_english_and_no_policy_m2a_gets_owner_rows(self):
        m = F.Script()
        self.passage(m)
        m1 = next(c[3] for c in m.log if c[0] == "M1")
        mat = F.material(m1)
        self.assertNotIn("owner_rows", mat)
        for word in ('"mind"', "forbidden", '"preserve"', '"union"', '"discipline"', '"keep"', '"english"'):
            self.assertNotIn(word, m1, word)
        self.assertEqual(mat["known_senses"]["stem:manas:nom"], [{"sense_id": "faculty", "source": "owner row"}])
        a = F.material(next(c[3] for c in m.log if c[0] == "M2A"))
        self.assertIn("mind", a["owner_rows"][0]["forbidden"] + a["owner_rows"][1]["forbidden"])
        self.assertEqual(sorted(a["declare"]), ["7.1#1", "7.1#2", "7.1#4", "7.1#5"])
        self.assertIn("7.1#3", a["decided"])

    def test_no_prompt_carries_an_example_or_a_test_answer(self):
        m = F.Script()
        self.passage(m)
        answers = ("hare-bearing", "radiance-rich", "Pale One", "without remainder", "holds the kingdom",
                   "son of Kuntī", "Manu's human", "jñāna-vijñāna", "puṇya gandha", "becomings")
        for call_id, _, _, prompt in m.log:
            self.assertNotIn("«", prompt, call_id)
            for x in answers:
                self.assertNotIn(x, prompt, (call_id, x))


class Corrections(Base):
    def test_contract_correction_resumes_the_thread(self):
        m = F.Script(M1=["not json", None])
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed")
        m1 = [c for c in m.log if c[0] == "M1"]
        self.assertEqual(len(m1), 2)
        self.assertEqual(m1[1][2], "T1")
        self.assertIn("did not meet the contract", m1[1][3])

    def test_missing_verse_and_string_second_line_are_rejected(self):
        v = F.good_verse()
        v["second"] = "or: by yoking yoga"
        m = F.Script(M2B=[{"verses": []}, {"verses": [v]}])
        p = self.passage(m)
        self.assertEqual(p.record["status"], "blocked")
        ck = S.CallStore(self.runs / "r/passages/7.1-7.1/calls").find(3)
        self.assertEqual((ck["call_id"], ck["state"]), ("M2B", "failed"))
        self.assertIn("missing verse '7.1'", ck["attempts"][0]["errors"])
        self.assertIn("payload.verses[0].second: expected an object, got str", ck["attempts"][1]["errors"])
        self.assertFalse((self.runs / "r/library/rows.json").exists())

    def test_exhausted_hard_errors_block_the_passage(self):
        bad = {"verses": [F.good_verse(mind_in=1)]}

        def c_answer(prompt):
            ids = list(dict.fromkeys(re.findall(r'"id": ?"([EF]\d+)"', prompt.split("HARD ERRORS:")[1].split("THE LINES")[0])))
            return dict(copy.deepcopy(bad), answers=[{"id": i, "disposition": "kept", "why": ""} for i in ids])
        m = F.Script(M2B=bad, M2C=c_answer)
        p = self.passage(m)
        self.assertEqual(p.record["status"], "blocked")
        self.assertEqual([c[0] for c in m.log], ["M1", "M2A", "M2B", "M2CB1", "M2CB2"])
        self.assertTrue(p.record["hard_errors"])
        self.assertFalse((self.runs / "r/library/rows.json").exists())

    def test_open_question_goes_to_the_writer_and_is_reported_not_blocking(self):
        m1 = copy.deepcopy(F.M1_GOOD)
        m1["open"] = [{"ref": F.ref(2), "question": "vocative or not?", "blocking": True}]
        m = F.Script(M1=m1)
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed")
        self.assertEqual([o["question"] for o in p.record["m1_blocking_reported"]], ["vocative or not?"])
        m2a = next(c for c in m.log if c[0] == "M2A")
        self.assertIn("vocative or not?", m2a[3])

    def test_usage_follow_up_once_in_m1s_thread(self):
        m1 = copy.deepcopy(F.M1_GOOD)
        m1["usage_requests"] = [F.ref(2)]
        m = F.Script(M1=[m1, F.M1_GOOD])
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed")
        u = [c for c in m.log if c[0] == "M1U"][0]
        self.assertEqual(u[2], "T1")
        self.assertIn("use+:7.1#2", u[3])

    def test_code_rejected_edit_is_repaired_once(self):
        """The old blocking case (an edit removes son#1 without naming it): the repair turn names it, code applies."""
        def edit(line, reasons):
            d2 = next(d for d in line["decisions"] if d["ref"]["i"] == 2)
            return {"id": "e1", "locus": "7.1", "base_sha256": line["base_sha256"], "old": {"decisions": [d2]},
                    "new": {"decisions": [dict(d2, sense_cited="wiktionary:son/noun#2")]}, "reason_ids": reasons}

        def review(prompt):
            line = F.material(prompt)["lines"][0]
            return {"findings": [{"id": "f1", "severity": "S1", "rule_id": "R6", "ref": F.ref(2), "says": "",
                                  "evidence_ids": [], "edit": edit(line, ["f1"])}],
                    "scores": [{"locus": "7.1", "fidelity": 3, "english": 3}]}

        def repair(prompt):
            v = json.loads(prompt.split("CURRENT VERSES (full bundle and base_sha256):\n")[1].split("\n\nFORKS")[0])[0]
            return {"repairs": [{"finding_id": "f1", "why": "names the sense it replaces",
                                 "edit": edit(v, ["f1", "wiktionary:son/noun#1"])}]}
        m = F.Script(M5R=review, M5X=repair)
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        self.assertEqual(p.record["open_findings"], [])
        self.assertIn("removes 'wiktionary:son/noun#1'", json.dumps(p.record["edits"], ensure_ascii=False))
        self.assertTrue(p.record["repair"]["results"][0]["applied"])
        d2 = next(d for d in p.record["final"]["verses"][0]["decisions"] if d["ref"]["i"] == 2)
        self.assertEqual(d2["sense_cited"], "wiktionary:son/noun#2")
        x = next(c for c in m.log if c[0] == "M5X")
        self.assertIsNone(x[2])                                        # a fresh compact call
        self.assertIn("CONTEXT:", x[3])

    def test_replacement_words_are_looked_up_before_the_writer_decides(self):
        def review(prompt):
            line = F.material(prompt)["lines"][0]
            d2 = next(d for d in line["decisions"] if d["ref"]["i"] == 2)
            p = copy.deepcopy(line["primary"])
            p["slotted"] = p["slotted"].replace("{2:son of Pṛthā}", "{2:child of Pṛthā}")
            p["line"] = p["line"].replace("son of Pṛthā", "child of Pṛthā")
            return {"findings": [{"id": "f1", "severity": "S3", "rule_id": "R6", "ref": F.ref(2), "says": "",
                                  "evidence_ids": [],
                                  "edit": {"id": "e1", "locus": "7.1", "base_sha256": line["base_sha256"],
                                           "old": {"primary": line["primary"], "decisions": [d2]},
                                           "new": {"primary": p, "decisions": [dict(d2, english="child", span="child of Pṛthā",
                                                                                   sense_cited="wiktionary:child/noun#1")]},
                                           "reason_ids": ["f1", "wiktionary:son/noun#1"]}}],
                    "scores": [{"locus": "7.1", "fidelity": 5, "english": 5}]}
        m = F.Script(M5R=review)
        p = self.passage(m)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        v = next(c[3] for c in m.log if c[0] == "M5V")
        self.assertIn("wiktionary:child/noun#1", v)
        self.assertIn("child of Pṛthā", p.record["final"]["verses"][0]["line"])


class Resume(Base):
    def test_resume_makes_no_call(self):
        self.passage(F.Script())
        p = self.passage(F.Refuse())
        self.assertEqual(p.record["status"], "committed")
        self.assertTrue(all(c["reused"] for c in p.calls))

    def test_changed_source_invalidates_the_call_and_its_descendants(self):
        self.passage(F.Script())
        m = F.Script()
        p = self.passage(m, F.FakeProvider(lexical_note="kośa: āsakta 'clinging'"))
        self.assertEqual(p.record["status"], "committed")
        self.assertEqual([c[0] for c in m.log], ["M1", "M2A", "M2B", "M4", "M2D", "M5R", "M5V"])
        self.assertTrue(list((self.runs / "r/passages/7.1-7.1/calls/stale").rglob("07-M5V.json")))

    def test_changed_witness_reruns_only_from_m4(self):
        self.passage(F.Script())
        m = F.Script()
        p = self.passage(m, F.FakeProvider(witness_text="OTHER"))
        self.assertEqual(p.record["status"], "committed")
        self.assertEqual([c[0] for c in m.log], ["M4", "M2D", "M5R", "M5V"])

    def test_outcome_unknown_is_not_repaid(self):
        m = F.Script(M2B=S.OutcomeUnknown("timeout", "T2"))
        p = self.passage(m)
        self.assertEqual(p.record["status"], "blocked")
        self.assertIn("outcome unknown", p.record["blocked"])
        m2 = F.Script()
        p = self.passage(m2)
        self.assertEqual(p.record["status"], "blocked")
        self.assertEqual(m2.log, [])                       # M1, M2A reused; M2B neither re-sent nor guessed
        p = self.passage(m2, retry=True)
        self.assertEqual(p.record["status"], "committed")
        self.assertEqual(m2.log[0][0], "M2B")


class Budgets(Base):
    def test_usage_is_cut_by_a_declared_rule(self):
        p = self.passage(F.Script(), F.FakeProvider(usage_chars=40_000))
        self.assertEqual(p.record["status"], "committed")
        self.assertEqual(p.record["budget"]["cuts"][0]["rule"], "full usage sheets only for flagged words")

    def test_grammar_overrun_fails_loudly_per_layer(self):
        m = F.Script()
        p = self.passage(m, F.FakeProvider(grammar_chars=40_000))
        self.assertEqual(p.record["status"], "blocked")
        self.assertIn("per layer", p.record["blocked"])
        self.assertIn("'verses':", p.record["blocked"])
        self.assertEqual(m.log, [])

    def test_dictionary_block_budget(self):
        reqs = [{"kind": "dictionary", "ref": "7.1#1", "word": "son", "pos": None, "form": None}]
        lk = SS.C.Lookups()
        self.assertLessEqual(len(SS.consult(F.FakeProvider(), lk, reqs, 400)), 400)
        self.assertEqual(SS.consult(F.FakeProvider(), lk, reqs, 400), "")       # already answered: nothing new
        with self.assertRaises(SS.BudgetError):
            SS.consult(F.FakeProvider(), SS.C.Lookups(), reqs, 60)

    def test_answer_lookups_path(self):
        prov = F.FakeProviderAL()
        m = F.Script()
        p = self.passage(m, prov)
        self.assertEqual(p.record["status"], "committed", p.record.get("blocked"))
        self.assertEqual(prov.al_calls[0][0]["ref"], "7.1#1")                  # one request per declared word
        self.assertEqual(prov.al_calls[0][0]["english_form"], {"pos": "verb", "form": "past_participle"})
        b = next(c[3] for c in m.log if c[0] == "M2B")
        self.assertIn('"by_ref"', b)

    def test_english_form_names(self):
        self.assertEqual(SS.english_form({"pos": "Verb", "form": "present participle"}),
                         {"pos": "verb", "form": "present_participle"})
        self.assertEqual(SS.english_form({"pos": "noun", "form": "agent noun"}), {"pos": "noun", "form": None})


class Dry(Base):
    def test_dry_run_calls_nothing_and_writes_no_library(self):
        p = self.passage(F.Refuse(), dry=True)
        self.assertEqual(p.record["status"], "dry")
        self.assertTrue((self.runs / "r/passages/7.1-7.1/dry/M1.prompt.txt").exists())
        self.assertFalse((self.runs / "r/library").exists())
        self.assertFalse((self.runs / "r/run.json").exists())
        self.assertFalse(self.book.exists())


def moved(payload, locus):
    return json.loads(json.dumps(payload, ensure_ascii=False).replace("7.1", locus))


class ThreeVerses(F.FakeProvider):
    """The fake 7.1 copied to 7.1, 7.2 and 7.3, in one passage."""
    def prepare(self, loci):
        one = super().prepare(["7.1"])
        out = {"verses": [], "layers": {k: [] for k in one["layers"]}}
        for loc in loci:
            x = moved(one, loc)
            out["verses"] += x["verses"]
            for k, v in x["layers"].items():
                out["layers"][k] += v
        return out

    def witnesses(self, loci, prepared):
        one = super().witnesses(["7.1"], prepared)
        return {"items": [i for loc in loci for i in moved(one, loc)["items"]]}


class ThreeScript(F.Script):
    """The default answers, for every verse of 7.1-7.3."""
    def default(self, stage, prompt):
        loci = ("7.1", "7.2", "7.3")
        if stage == "M1":
            p = F.M1_GOOD
            return {k: [x for loc in loci for x in moved(p, loc)[k]] for k in p}
        if stage == "M2A":
            return {"words": [w for loc in loci for w in moved(F.M2A_GOOD, loc)["words"]]}
        if stage in ("M2B", "M2C"):
            p = {"verses": [moved(F.good_verse(), loc) for loc in loci]}
            if stage == "M2C":
                ids = re.findall(r'"id":"([EF]\d+)"', prompt.split("HARD ERRORS:")[1].split("THE LINES")[0])
                p["answers"] = [{"id": i, "disposition": "changed", "why": "fixed"} for i in dict.fromkeys(ids)]
            return p
        if stage == "M4":
            out = []
            for loc in loci:
                for r in moved(super().default("M4", prompt), loc)["readings"]:
                    out.append({**r, "id": f"{r['id']}-{loc}"})
            return {"readings": out}
        if stage == "M2D":
            return {"verses": [moved(F.good_verse(("7.1#4:0", "7.1#4:1", "r2-7.1")), loc) for loc in loci],
                    "placements": [{"reading_id": f"r2-{loc}", "placed": "primary", "why": ""} for loc in loci]}
        if stage == "M5R":
            lines = F.material(prompt)["lines"]
            return {"findings": [{"id": "f1", "severity": "S3", "rule_id": "L6", "ref": None, "says": "", "evidence_ids": [],
                                  "edit": None}],
                    "scores": [{"locus": l["locus"], "fidelity": 5, "english": 5} for l in lines]}
        return super().default(stage, prompt)


class TwoVerses(F.FakeProvider):
    """7.1 and a copy of it at 7.2."""
    def prepare(self, loci):
        out = super().prepare(["7.1"])
        return moved(out, "7.2") if loci == ["7.2"] else out

    def chapter_loci(self, n):
        return ["7.1", "7.2"]

    def witnesses(self, loci, prepared):
        w = super().witnesses(loci, prepared)
        return moved(w, "7.2") if loci == ["7.2"] else w

class ChildScript(F.Script):
    """Renders pārtha 'child of Pṛthā' at 7.2 and, in the consistency call, unifies it to 'son of Pṛthā'."""
    def default(self, stage, prompt):
        p = super().default(stage, prompt) if stage != "CC" else None
        loc = F.envelope_of(prompt)[1].split("-")[0]
        if loc == "7.2" and stage in ("M1", "M2A", "M2B", "M2D", "M4"):
            p = moved(p, "7.2")
            if stage in ("M2B", "M2D"):
                v = p["verses"][0]
                v["primary"]["line"] = v["primary"]["line"].replace("son of Pṛthā", "child of Pṛthā")
                v["primary"]["slotted"] = v["primary"]["slotted"].replace("{2:son of Pṛthā}", "{2:child of Pṛthā}")
                d2 = v["decisions"][1]
                d2.update(english="child", span="child of Pṛthā", sense_cited="wiktionary:child/noun#1")
            if stage == "M2D":
                v["primary"]["reading_ids"] = ["7.2#4:0", "7.2#4:1", "r2"]
        if stage == "M5R" and loc == "7.2":
            p = moved(p, "7.2")
            p["findings"][0]["edit"]["base_sha256"] = F.material(prompt)["lines"][0]["base_sha256"]
        if stage == "CC":
            sec = prompt.split("VERSES:\n")[1].split("\n\nReturn only")[0]
            vs = {x["locus"]: x for x in json.loads(sec)}
            v = vs["7.2"]
            d2 = next(d for d in v["decisions"] if d["ref"]["i"] == 2)
            pr = copy.deepcopy(v["primary"])
            pr["slotted"] = pr["slotted"].replace("{2:child of Pṛthā}", "{2:son of Pṛthā}")
            pr["line"] = pr["line"].replace("child of Pṛthā", "son of Pṛthā")
            key = re.search(r'"key_id": ?"([^"]+)"', prompt).group(1)
            p = {"items": [{"key_id": key, "verdict": "unify", "why": "one sense",
                            "edits": [{"id": "c1", "locus": "7.2", "base_sha256": v["base_sha256"],
                                       "old": {"primary": v["primary"], "decisions": [d2]},
                                       "new": {"primary": pr, "decisions": [dict(d2, english="son", span="son of Pṛthā",
                                                                                 sense_cited="wiktionary:son/noun#1")]},
                                       "reason_ids": [key, "wiktionary:child/noun#1"]}]}]}
        return p


class RunCommand(Base):
    def main(self, argv, model=None, provider=None):
        return R.main(argv, provider=provider or F.FakeProvider(), model=model, runs_dir=self.runs,
                      book_path=self.book, policy=F.POLICY)

    def test_run_promotes_idempotently_and_reports_cost(self):
        rep = self.main(["--loci", "7.1", "--run", "x"], model=F.Script())
        self.assertEqual(rep["status"], "committed")
        self.assertEqual(len(rep["promotion"]["added"]), 5)
        self.assertEqual(rep["cost"]["completed_passages"], 1)
        self.assertIn("run_end_to_end_seconds", rep["cost"])
        self.assertIn("model_seconds", rep["cost"]["per_completed_passage"][0])
        rep = self.main(["--loci", "7.1", "--run", "x"], model=F.Refuse())
        self.assertEqual((rep["promotion"]["added"], len(rep["promotion"]["unchanged"])), ([], 5))

    def test_dry_run_command_writes_nothing(self):
        rep = self.main(["--loci", "7.1", "--run", "x", "--dry"], model=F.Refuse())
        self.assertEqual(rep["status"], "dry")
        self.assertFalse(self.book.exists())
        self.assertFalse((self.runs / "x/report.json").exists())

    def test_chatgpt_mode_step_by_step(self):
        d = Path(self.tmp.name) / "chat"
        rep = self.main(["--loci", "7.1", "--run", "c", "--export-next", str(d)])
        self.assertEqual(rep["status"], "pending")
        script, steps = F.Script(), []
        for _ in range(12):
            pend = json.loads((d / "pending.json").read_text())
            prompt = (d / pend["prompt_file"]).read_text()
            body = prompt.split("\n\n", 1)[1]
            call_id = re.search(r"\d\d-(\w+)\.a\d", pend["tag"]).group(1)
            steps.append((call_id, prompt.splitlines()[0]))
            (d / "answer.json").write_text(script.answer(call_id, F.envelope_of(body)[0], body))
            rep = R.main(["--import", str(d / "answer.json")], provider=F.FakeProvider(), runs_dir=self.runs,
                         book_path=self.book, policy=F.POLICY)
            if rep["status"] != "pending":
                break
        self.assertEqual(rep["status"], "committed")
        self.assertEqual([s[0] for s in steps], ["M1", "M2A", "M2B", "M4", "M2D", "M5R", "M5V"])
        self.assertTrue(steps[0][1].startswith("START A NEW CONVERSATION"))
        self.assertTrue(steps[2][1].startswith("CONTINUE the conversation 'chat:7.1-7.1.02-M2A.a0'"))
        self.assertTrue(steps[3][1].startswith("START A NEW CONVERSATION"))
        self.assertEqual(len(rep["promotion"]["added"]), 5)

    def test_import_of_a_wrong_answer_is_refused(self):
        d = Path(self.tmp.name) / "chat"
        self.main(["--loci", "7.1", "--run", "c", "--export-next", str(d)])
        pend = json.loads((d / "pending.json").read_text())
        body = (d / pend["prompt_file"]).read_text().split("\n\n", 1)[1]
        (d / "answer.json").write_text(F.wrap(body, {"verses": []}))         # an invalid M1 answer
        rep = R.main(["--import", str(d / "answer.json")], provider=F.FakeProvider(), runs_dir=self.runs,
                     book_path=self.book, policy=F.POLICY)
        self.assertEqual(rep["status"], "pending")                            # the correction prompt is exported
        pend2 = json.loads((d / "pending.json").read_text())
        self.assertTrue(pend2["tag"].endswith("01-M1.a1"))
        self.assertIn("did not meet the contract", (d / pend2["prompt_file"]).read_text())

    def test_chapter_consistency_pass(self):
        """Two passages render the same key differently; the chapter pass lists it and its edit unifies them."""
        rep = self.main(["--chapter", "7", "--run", "ch", "--size", "1"], model=ChildScript(), provider=TwoVerses())
        self.assertEqual(rep["status"], "committed", json.dumps(rep, ensure_ascii=False)[:2000])
        lst = rep["consistency"]["listing"]
        self.assertEqual(len(lst), 1)
        self.assertEqual([r["english"] for r in lst[0]["renderings"]], ["child of Pṛthā", "son of Pṛthā"])
        self.assertEqual(len(rep["consistency"]["applied"]), 1)
        rows = json.loads(self.book.read_text())["rows"]
        self.assertEqual({r["english"] for r in rows.values() if r["occurrence"] in ("7.1#2", "7.2#2")}, {"son of Pṛthā"})
        # the book-end pass over the book library now finds nothing to unify
        rep = self.main(["--book", "--run", "bk"], model=F.Refuse(), provider=TwoVerses())
        self.assertEqual(rep["book"]["listing"], [])

    def test_book_end_pass(self):
        """Two runs promote different renderings of one key; the book pass rebuilds both passages from their
        checkpoints (no call), applies the decided edit through the same machinery and re-promotes."""
        prov = TwoVerses()
        self.assertEqual(self.main(["--loci", "7.1", "--run", "a"], model=F.Script(), provider=prov)["status"], "committed")
        rep = self.main(["--loci", "7.2", "--run", "b"], model=ChildScript(), provider=prov)
        self.assertEqual(len(rep["promotion"]["conflicts"]), 1)                 # shown as a conflict at promotion
        rep = self.main(["--book", "--run", "bk"], model=ChildScript(), provider=prov)
        self.assertEqual(len(rep["book"]["listing"]), 1)
        self.assertEqual(len(rep["book"]["applied"]), 1)
        rows = json.loads(self.book.read_text())["rows"]
        self.assertEqual({r["english"] for r in rows.values() if r["occurrence"] in ("7.1#2", "7.2#2")}, {"son of Pṛthā"})
        self.assertFalse(list(self.runs.rglob("stale")))                         # no checkpoint was invalidated

    def test_resuming_an_earlier_passage_after_a_later_one_makes_no_call(self):
        prov = TwoVerses()
        self.main(["--loci", "7.1-7.2", "--run", "two", "--size", "1"], model=ChildScript(), provider=prov)
        rep = self.main(["--loci", "7.1-7.2", "--run", "two", "--size", "1"], model=F.Refuse(), provider=prov)
        self.assertEqual(rep["status"], "committed")
        self.assertTrue(all(c["reused"] for p in rep["passages"] for c in p["cost"]["calls"]))


if __name__ == "__main__":
    unittest.main()
