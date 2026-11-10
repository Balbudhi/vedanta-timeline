"""blindcheck.py, code parts only (no model calls, no dictionary calls): loading the secondaries, the unit
card, the finding checks, the gap classification, the mapping to review-loop findings, and privacy (every
output under a git-ignored internal/ path)."""
import json
import shutil
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import blindcheck as B  # noqa: E402
import pipeline as P  # noqa: E402

ROY = """                 CHAPTER XV

1. The Blessed Lord said: With its source above,
    its branches below.
3-4. The real form of it cannot be perceived
   here.\f
7. It is an eternal portion of Me.
"""


def store(tmp: Path, ch=15, verses=None, roy=ROY) -> Path:
    d = {"chapter": ch, "verses": verses if verses is not None else
         {f"{ch}.7": [{"author": f"Swami T{k}", "text": f"rendering {k}"} for k in range(5)]},
         "roy_aurobindo_1938": {"text": roy}}
    (tmp / f"{ch}.json").write_text(json.dumps(d), encoding="utf-8")
    return tmp


def record(unit=("9.99",)):
    """A synthetic finished translate record: one verse, three words."""
    loc = unit[0]
    words = [{"i": 0, "form": "aṃśaḥ", "lemma": "aṃśa", "class": "content", "grammar": "prathamā",
              "candidates": [{"word": "portion"}, {"word": "share"}], "constructions": [{"form": "part of me"}]},
             {"i": 1, "form": "sanātanaḥ", "lemma": "sanātana", "class": "content", "grammar": "prathamā", "root": None,
              "candidates": [{"word": "everlasting"}, {"word": "perpetual"}]},
             {"i": 2, "form": "karṣati", "lemma": "kṛṣ", "class": "content", "root": "√kṛṣ (1P)",
              "candidates": [{"word": "draw"}, {"word": "pull"}]}]
    out = {"lines": {loc: "An everlasting portion draws the senses."},
           "words": [{"locus": loc, "i": 0, "english": "portion", "kind": "a"},
                     {"locus": loc, "i": 1, "english": "everlasting", "kind": "a"},
                     {"locus": loc, "i": 2, "english": "draws", "kind": "a"}],
           "alternative": None}
    meaning = {"verses": [{"locus": loc, "sense": "S", "karaka_summary": "K"}],
               "words": [{"locus": loc, "i": 0, "literal": "a portion", "senses": [{"words": "a portion", "pos": "noun",
                                                                                     "heads": ["portion", "part"]}],
                          "members": [{"stem": "aṃśa", "senses": [{"words": "a share", "heads": ["share", "lot"]}]}]},
                         {"locus": loc, "i": 1, "literal": "eternal", "senses": [{"words": "always existent",
                                                                                   "heads": ["eternal"]}],
                          "remembered": ["undying"]},
                         {"locus": loc, "i": 2, "literal": "draws", "senses": [{"words": "draws", "heads": ["draw"]}]}]}
    mcard = {"verses": [{"locus": loc, "words": [{"i": 2, "sanskrit": {"M2_morphemes": {"root": "kṛṣa vilekhane"}}}]}]}
    return {"unit": list(unit), "card": {"unit": list(unit), "verses": [{"locus": loc, "iast": "x", "words": words,
                                                                         "forks": [{"kind": "relation"}], "referents": []}]},
            "output": out, "meaning": meaning, "meaning_card": mcard,
            "versions": [{"answer": {"words": [{"locus": loc, "i": 1, "english": "eternal"}]}}]}


class Secondaries(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_roy_split_numbers_ranges_and_page_breaks(self):
        r = B.roy_split(ROY)
        self.assertEqual(sorted(r), [1, 3, 4, 7])
        self.assertEqual(r[3], r[4])
        self.assertEqual(r[1], "The Blessed Lord said: With its source above, its branches below.")
        self.assertNotIn("\f", r[3])

    def test_five_translators_and_roy_at_most_six(self):
        got = B.secondaries("15.7", store(self.tmp))
        self.assertEqual(len(got), 6)
        self.assertEqual(got[-1]["who"], "Sri Aurobindo (compiled by A. Roy, 1938)")
        self.assertEqual(got[-1]["text"], "It is an eternal portion of Me.")

    def test_more_than_the_cap_are_cut(self):
        v = {"15.7": [{"author": f"T{k}", "text": "t"} for k in range(8)]}
        self.assertEqual(len(B.secondaries("15.7", store(self.tmp, verses=v))), B.MAX_SECONDARIES)

    def test_chapter_13_has_no_roy_split(self):
        """Roy numbers the vulgate's 35 verses of chapter 13; BORI has 34."""
        got = B.secondaries("13.7", store(self.tmp, ch=13, verses={"13.7": [{"author": "A", "text": "t"}]},
                                          roy=ROY))
        self.assertEqual([g["who"] for g in got], ["A"])

    def test_missing_chapter_or_verse_gives_nothing(self):
        self.assertEqual(B.secondaries("4.1", self.tmp), [])
        self.assertEqual(len(B.secondaries("15.2", store(self.tmp, roy=""))), 0)


class Card(unittest.TestCase):
    def test_card_carries_ours_offered_meaning_forks_and_secondaries(self):
        with tempfile.TemporaryDirectory() as d:
            st = Path(d)
            (st / "9.json").write_text(json.dumps({"verses": {"9.99": [{"author": "A", "text": "their line"}]}}))
            c = B.check_card(record(), st)
        v = c["verses"][0]
        self.assertEqual(v["ours"]["line"], "An everlasting portion draws the senses.")
        self.assertNotIn("second_line", v["ours"])
        self.assertEqual(v["forks"], [{"kind": "relation"}])
        self.assertEqual(v["sense"], "S")
        w0, w2 = v["words"][0], v["words"][2]
        self.assertEqual(w0["offered"], {"candidates": ["portion", "share"], "constructions": ["part of me"]})
        self.assertEqual(w0["ours"]["english"], "portion")
        self.assertEqual(w0["literal"], "a portion")
        self.assertEqual(w2["sanskrit"], {"root": "kṛṣa vilekhane"})
        self.assertNotIn("standing", w0)
        self.assertEqual(c["SECONDARIES"], {"9.99": [{"who": "A", "text": "their line"}]})


def F(**kw):
    base = {"kind": "better_word", "locus": "9.99", "i": 1, "ours": "everlasting", "theirs": "eternal",
            "who": "Swami Tulsidas", "basis": "sanātana: sadā bhavaḥ (4.3.23)", "verdict": "ours stands"}
    return {**base, **kw}


class Problems(unittest.TestCase):
    def setUp(self):
        self.card = {"verses": [{"locus": "9.99", "ours": {"line": "An everlasting portion draws the senses."},
                                 "words": [{"i": 0}, {"i": 1}, {"i": 2}]}],
                     "SECONDARIES": {"9.99": [{"who": "Swami Tulsidas", "text": "x"}]}}

    def test_a_good_finding_has_no_problems(self):
        self.assertEqual(B.finding_problems(F(), self.card), [])
        self.assertEqual(B.finding_problems(F(i=None, ours="draws the senses"), self.card), [])

    def test_bad_kind_verdict_locus_index(self):
        self.assertTrue(B.finding_problems(F(kind="style"), self.card))
        self.assertTrue(B.finding_problems(F(verdict="maybe"), self.card))
        self.assertTrue(B.finding_problems(F(locus="9.98"), self.card))
        self.assertTrue(B.finding_problems(F(i=7), self.card))

    def test_basis_missing_or_naming_a_translator(self):
        self.assertIn("no basis", B.finding_problems(F(basis=" "), self.card))
        self.assertIn("basis names a translator", B.finding_problems(F(basis="Tulsidas has eternal"), self.card))

    def test_kind_verdict_consistency(self):
        self.assertTrue(B.finding_problems(F(kind="defended", verdict="revise ours"), self.card))
        self.assertTrue(B.finding_problems(F(kind="mistranslation", verdict="ours stands"), self.card))
        self.assertTrue(B.finding_problems(F(verdict="add fork"), self.card))

    def test_fork_kind_when_given_must_be_known(self):
        self.assertEqual(B.finding_problems(F(kind="missed_construal", verdict="add fork", fork_kind="relation"), self.card), [])
        self.assertEqual(B.finding_problems(F(kind="missed_construal", verdict="add fork"), self.card), [])
        self.assertTrue(B.finding_problems(F(kind="missed_construal", verdict="add fork", fork_kind="vibe"), self.card))

    def test_ours_must_be_in_our_line(self):
        self.assertIn("ours is not in our line", B.finding_problems(F(ours="perpetual"), self.card))


class Gap(unittest.TestCase):
    def setUp(self):
        r = record()
        self.words = {w["i"]: w for w in r["card"]["verses"][0]["words"]}
        self.senses = {w["i"]: w for w in r["meaning"]["words"]}
        self.calls = []

    def fake(self, result):
        def t(hw, sense, root):
            self.calls.append((hw, sense, root))
            return result
        return t

    def cls(self, i, versions=(), test=None, **kw):
        return B.classify(F(i=i, **kw), self.words[i], self.senses[i], None, list(versions), test or self.fake({}))

    def test_offered_candidate_is_judgement(self):
        g = self.cls(1, theirs="the perpetual", headword="perpetual")
        self.assertEqual(g["class"], B.GAP_JUDGEMENT)
        self.assertEqual(g["offered_in"], {"candidates": ["perpetual"]})
        self.assertEqual(self.calls, [])  # no dictionary test when offered

    def test_offered_in_construction_meaning_or_version_is_judgement(self):
        self.assertEqual(self.cls(0, headword="part of me")["offered_in"], {"constructions": ["part of me"], "meaning": ["part"]})
        self.assertEqual(self.cls(1, headword="undying")["offered_in"], {"meaning": ["undying"]})
        self.assertEqual(self.cls(1, versions=["eternal"], headword="eternal")["offered_in"],
                         {"meaning": ["eternal", "eternal"], "versions": ["eternal"]})

    def test_inflected_form_matches(self):
        self.assertEqual(self.cls(2, theirs="draws", headword=None)["class"], B.GAP_JUDGEMENT)

    def test_long_phrase_containing_the_word_is_not_an_offer(self):
        self.assertFalse(B.same_word("the one who knows the whole Veda", "know"))
        self.assertTrue(B.same_word("the imperishable", "imperishable"))
        self.assertTrue(B.same_word("relinquishment", "relinquish"))
        self.assertFalse(B.same_word("portion", "portionless"))

    def test_not_offered_but_admitted_is_retrieval(self):
        g = self.cls(1, headword="sempiternal", test=self.fake({"in_dictionaries": True, "admitted": True,
                                                                "stage": "not generated by any channel"}))
        self.assertEqual((g["class"], g["detail"]), (B.GAP_RETRIEVAL, "not generated by any channel"))
        self.assertEqual(self.calls[0][0], "sempiternal")
        self.assertEqual(self.calls[0][1]["literal"], "eternal")  # the word's own sense

    def test_not_in_dictionaries_or_not_fitting_is_none(self):
        g = self.cls(1, headword="eternalish", test=self.fake({"in_dictionaries": False, "admitted": False}))
        self.assertEqual((g["class"], g["detail"]), (B.GAP_NONE, "not in the English dictionaries"))
        g = self.cls(1, headword="timeless", test=self.fake({"in_dictionaries": True, "admitted": False}))
        self.assertEqual((g["class"], g["detail"]), (B.GAP_NONE, "its dictionary senses do not fit this sense"))

    def test_member_finding_uses_the_member_sense_and_words(self):
        self.assertEqual(self.cls(0, member="aṃśa", headword="lot")["offered_in"], {"meaning": ["lot"]})
        self.cls(0, member="aṃśa", headword="allotment", test=self.fake({"in_dictionaries": True, "admitted": False}))
        self.assertEqual(self.calls[-1][1]["senses"][0]["words"], "a share")

    def test_tool_failure_is_unclassified_not_silent(self):
        def boom(*a):
            raise RuntimeError("index down")
        self.assertEqual(self.cls(1, headword="sempiternal", test=boom)["class"], "unclassified")

    def test_classify_unit_skips_invalid_and_other_kinds(self):
        r = record()
        fs = [F(headword="perpetual"), F(kind="defended"), F(problems=["x"]), F(i=None)]
        B.classify_unit(r, fs, self.fake({}))
        self.assertEqual(fs[0]["gap"]["class"], B.GAP_JUDGEMENT)
        self.assertTrue(all("gap" not in f for f in fs[1:]))

    def test_owner_row_seed_row_and_fixed_are_standing_decisions(self):
        """A better word against a term decision is an owner question; the gap it would be is kept."""
        r = record()
        w0 = r["card"]["verses"][0]["words"][0]
        w0["standing"] = [{"term": "amsa.portion", "policy": "translate", "english": ["portion"], "forbidden": ["share"]}]
        w1 = r["card"]["verses"][0]["words"][1]
        w1["standing"] = [{"term": "seed-x", "policy": "translate", "english": ["everlasting"], "seed": True}]
        w2 = r["card"]["verses"][0]["words"][2]
        w2["FIXED"] = "draws"
        fs = [F(i=0, ours="portion", headword="part"), F(i=1, headword="perpetual"), F(i=2, ours="draws", headword="pull")]
        B.classify_unit(r, fs, self.fake({}))
        self.assertEqual([f["gap"]["class"] for f in fs], [B.STANDING_OWNER, B.STANDING_SEED, B.STANDING_FIXED])
        self.assertEqual(fs[1]["gap"]["if_reopened"]["class"], B.GAP_JUDGEMENT)
        self.assertEqual(fs[0]["standing"]["term"], "amsa.portion")

    def test_a_row_forbidding_their_word_is_a_standing_decision(self):
        w = {"standing": [{"term": "indriya.faculty", "policy": "preserve", "keep": "indriya", "forbidden": ["sense", "senses"]}]}
        st = B.standing_of(F(ours="the faculties", headword="senses"), w)
        self.assertEqual((st["class"], st["forbids_theirs"]), (B.STANDING_OWNER, True))
        self.assertTrue(B.standing_of(F(ours="the indriyas", headword="faculty"), w))  # we keep the term
        self.assertIsNone(B.standing_of(F(ours="the faculties", headword="power"), w))

    def test_versions_exclude_the_chosen_english(self):
        r = record()
        r["output"]["alternative"] = {"words": [{"locus": "9.99", "i": 1, "english": "everlasting"}]}
        self.assertEqual(B._versions_of(r, "9.99", 1), ["eternal"])


class Revisions(unittest.TestCase):
    def test_mistranslation_maps_to_its_error_kind(self):
        f = F(kind="mistranslation", verdict="revise ours", error="drops", ours="draws", i=2,
              fix="Carry the furrowing image of √kṛṣ.")
        r = B.revision_of(f, ["draw", "pull"])
        self.assertEqual({k: r[k] for k in ("severity", "kind", "locus", "quote", "i", "from")},
                         {"severity": "S1", "kind": "drops", "locus": "9.99", "quote": "draws", "i": 2, "from": "blind check"})
        self.assertEqual(r["fix"], "Carry the furrowing image of √kṛṣ.")
        self.assertIn(f["basis"], r["says"])
        self.assertEqual(B.revision_of(F(kind="mistranslation", verdict="revise ours", error="weird"), [])["kind"], "choice")

    def test_missed_grammatical_construal_goes_to_the_parse(self):
        for v in ("add fork", "revise ours"):
            for fk in ("split", "analysis", "compound_type", "relation", "referent"):
                r = B.revision_of(F(kind="missed_construal", verdict=v, fork_kind=fk, construal="eva with aṃśa"), [])
                self.assertEqual((r["severity"], r["kind"]), ("S1", "parse"))
                self.assertIn("eva with aṃśa", r["says"])

    def test_missed_sense_is_a_choice_never_a_parse_fork(self):
        """§6.5 reason 5: a difference of sense or doctrine under the same grammar gets no second line."""
        for fk in ("sense", "doctrine", None):
            r = B.revision_of(F(kind="missed_construal", verdict="add fork", fork_kind=fk, construal="rūpa as svabhāva"), [])
            self.assertEqual((r["severity"], r["kind"]), ("S2", "choice"))
            self.assertIn("no second line", r["says"])

    def test_no_revision_for_defended_better_word_stands_or_problems(self):
        self.assertIsNone(B.revision_of(F(kind="defended"), []))
        self.assertIsNone(B.revision_of(F(verdict="revise ours"), []))  # a word our card never offered: logged, not fed back
        self.assertIsNone(B.revision_of(F(kind="missed_construal", verdict="ours stands"), []))
        self.assertIsNone(B.revision_of(F(kind="mistranslation", verdict="revise ours", problems=["x"]), []))

    def test_better_word_our_card_offered_goes_back(self):
        """A better word the translator was offered and passed over is a judgement to redo (S2 choice); the
        word may be named because our own card offered it."""
        r = B.revision_of(F(verdict="revise ours", fix="Use eternal.", why="plainer"), ["everlasting", "eternal"])
        self.assertEqual((r["severity"], r["kind"], r["i"]), ("S2", "choice", 1))
        self.assertIn("eternal", r["fix"])
        self.assertNotIn("Tulsidas", r["says"] + r["fix"])
        self.assertIsNone(B.revision_of(F(verdict="ours stands"), ["eternal"]))

    def test_secondary_text_is_redacted(self):
        f = F(kind="mistranslation", verdict="revise ours", theirs="the ancient tree", fix="Say 'ancient tree'.")
        r = B.revision_of(f, ["peepul"])
        self.assertTrue(r["redacted"])
        self.assertNotIn("ancient", r["fix"] + r["says"])
        named = F(kind="mistranslation", verdict="revise ours", theirs="x", fix="Follow Tulsidas here.")
        self.assertNotIn("Tulsidas", B.revision_of(named, [])["fix"])

    def test_a_word_our_card_offered_may_be_named(self):
        f = F(kind="mistranslation", verdict="revise ours", theirs="perpetual", fix="Use perpetual: no beginning.")
        r = B.revision_of(f, ["everlasting", "perpetual"])
        self.assertNotIn("redacted", r)
        self.assertEqual(r["fix"], "Use perpetual: no beginning.")

    def test_revisions_reads_the_run_and_keys_by_unit(self):
        res = {"unit": ["9.98", "9.99"], "card": {"verses": [{"locus": "9.99", "words": [{"i": 2, "offered": {"candidates": ["draw"]}}]}]},
               "findings": [F(kind="mistranslation", verdict="revise ours", error="grammar", i=2), F(kind="defended")]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "R" / "blindcheck").mkdir(parents=True)
            (Path(d) / "R" / "blindcheck" / "9.98-9.99.json").write_text(json.dumps(res))
            (Path(d) / "R" / "blindcheck" / "_summary.json").write_text("{}")
            with mock.patch.object(P, "RUNS", Path(d)):
                got = B.revisions("R")
        self.assertEqual(list(got), ["9.98-9.99"])
        self.assertEqual([x["kind"] for x in got["9.98-9.99"]], ["grammar"])


class Privacy(unittest.TestCase):
    def test_run_directory_is_ignored_and_source_is_not(self):
        self.assertTrue(B.ignored(P.RUNS / "any-run" / "blindcheck" / "15.7.json"))
        self.assertTrue(B.ignored(B.SECONDARIES / "15.json"))
        self.assertFalse(B.ignored(Path(B.__file__).parent / "blindcheck_out.json"))

    def test_write_private_refuses_a_tracked_path(self):
        p = Path(B.__file__).parent / f"_blindcheck_test_{uuid.uuid4().hex}.json"
        with self.assertRaises(SystemExit):
            B.write_private(p, {"theirs": "x"})
        self.assertFalse(p.exists())

    def test_blindcheck_refuses_a_run_dir_git_does_not_ignore(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(P, "RUNS", Path(d)):
            with self.assertRaises(SystemExit):
                B.blindcheck("R", 1)

    def test_a_run_writes_only_under_its_blindcheck_directory(self):
        run = f"_test_blindcheck_{uuid.uuid4().hex[:8]}"
        root = P.RUNS / run
        try:
            (root / "translate").mkdir(parents=True)
            (root / "translate" / "9.99.json").write_text(json.dumps(record()), encoding="utf-8")
            (root / "translate" / "_summary_translate.json").write_text("{}")
            st = Path(tempfile.mkdtemp())
            (st / "9.json").write_text(json.dumps({"verses": {"9.99": [{"author": "Swami Tulsidas", "text": "an eternal part"}]}}))
            answer = {"construals": [], "findings": [F(headword="perpetual"),
                                                      F(kind="mistranslation", verdict="revise ours", error="drops", i=2,
                                                        ours="draws", fix="Carry the image.")]}
            with mock.patch.object(B, "SECONDARIES", st), \
                    mock.patch.object(P, "call", return_value=(answer, {"task": "blindcheck"})):
                s = B.blindcheck(run, 2)
            shutil.rmtree(st)
            files = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())
            self.assertEqual(files, ["blindcheck/9.99.json", "blindcheck/_summary.json",
                                     "translate/9.99.json", "translate/_summary_translate.json"])
            self.assertEqual(s["by_kind"], {"better_word": 1, "mistranslation": 1})
            self.assertEqual(s["gap_classes"], {B.GAP_JUDGEMENT: 1})
            self.assertEqual(s["revisions"], {"9.99": 1})
            self.assertEqual(s["secondaries"], {"9.99": ["Swami Tulsidas"]})
            self.assertEqual(B.revisions(run)["9.99"][0]["kind"], "drops")
            with mock.patch.object(P, "call", side_effect=AssertionError("no model call in reclassify")):
                s2 = B.reclassify(run)
            self.assertEqual((s2["by_kind"], s2["gap_classes"], s2["revisions"]), (s["by_kind"], s["gap_classes"], s["revisions"]))
            self.assertTrue(s2["reclassified"])
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
