"""checks.py: hard checks, facts for the writer and atomic edits (DESIGN v2 §4, §5.2; CRITIQUE_1_engineering 5-6;
CRITIQUE_2 N5). The owner-row tests are the defect of milestone.py:87, which scans the whole line."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks as C  # noqa: E402
import contracts as K  # noqa: E402
import fakes as F  # noqa: E402


def lookups():
    prov = F.FakeProvider()
    lk = C.Lookups()
    for w in ("fastened", "son", "yoking", "hear", "child", "practising"):
        lk.dictionary[w] = {"|": prov.dictionary_record(w)}
    lk.dictionary["vijnana-ish"] = {"|": {"status": "empty"}}
    lk.family["7.1#4"] = prov.root_family("yuj")
    return lk


def ctx(**kw):
    prepared = {"verses": [F.verse_71()], "layers": {}}
    return C.Ctx(prepared, m1=kw.pop("m1", F.M1_GOOD), owner=C.owner_rows(F.POLICY), lookups=kw.pop("lk", lookups()), **kw)


def state(v=None):
    v = v or F.good_verse()
    return {"7.1": {"primary": v["primary"], "second": v["second"], "decisions": v["decisions"]}}


def kinds(errs):
    return [e["kind"] for e in errs]


class OwnerRows(unittest.TestCase):
    def test_good_verse_has_no_hard_error(self):
        self.assertEqual(C.hard_errors(state(), ctx()), [])

    def test_governed_through_member_and_word(self):
        g = C.governing(F.verse_71(), C.owner_rows(F.POLICY))
        self.assertEqual(sorted((x["row"]["row_id"], x["word_i"], x["via"]) for x in g),
                         [("manas.faculty", 1, "member"), ("yoga.system", 3, "word")])

    def test_forbidden_word_in_the_aligned_word_only(self):
        errs = C.hard_errors(state(F.good_verse(mind_in=1)), ctx())
        self.assertIn("owner_row", kinds(errs))
        self.assertTrue(any("'mind'" in e["msg"] and "word 1" in e["msg"] for e in errs))

    def test_forbidden_word_elsewhere_in_the_line_is_not_a_violation(self):
        errs = C.hard_errors(state(F.good_verse(mind_in=5)), ctx())
        self.assertNotIn("owner_row", kinds(errs), errs)

    def test_preserved_term_elsewhere_does_not_satisfy_the_row(self):
        v = F.good_verse()
        v["primary"]["line"] = "On me, fastened, son of Pṛthā, yoking yoga, hear manas."
        v["primary"]["slotted"] = "{0:On me}, {1:fastened}, {2:son of Pṛthā}, {4:yoking} {3:yoga}, {5:hear manas}."
        v["decisions"][0]["span"] = "fastened"
        v["decisions"][4]["span"] = "hear manas"
        errs = [e for e in C.hard_errors(state(v), ctx()) if e["kind"] == "owner_row"]
        self.assertEqual(len(errs), 1)
        self.assertIn("keeps 'manas'", errs[0]["msg"])

    def test_second_line_checked_alike(self):
        v = F.good_verse()
        v["second"] = {"line": "On me, with mind fastened, son of Pṛthā, by yoking yoga, hear.",
                       "slotted": "{0:On me}, {1:with mind fastened}, {2:son of Pṛthā}, {4:by yoking} {3:yoga}, {5:hear}.",
                       "fork_ids": ["7.1#4"], "reading_ids": ["7.1#4:1"]}
        errs = C.hard_errors(state(v), ctx())
        self.assertTrue(any(e["kind"] == "owner_row" and e["msg"].startswith("second line") for e in errs), errs)

    def test_same_root_lemma_gets_forbidden_words_only(self):
        rows = C.owner_rows(F.POLICY)
        g = C.governing(F.verse_71(), rows, {"yoga": ["07.0007"]})
        self.assertIn(("yoga.system", 4, "same_root"), [(x["row"]["row_id"], x["word_i"], x["via"]) for x in g])
        c = ctx(row_roots={"yoga": ["07.0007"]})
        self.assertEqual(C.hard_errors(state(), c), [])            # 'yoking' need not print 'yoga'
        v = F.good_verse()
        v["primary"]["line"] = v["primary"]["line"].replace("yoking", "union-making")
        v["primary"]["slotted"] = v["primary"]["slotted"].replace("{4:yoking}", "{4:union-making}")
        v["decisions"][3]["span"] = "union-making"
        self.assertIn("owner_row", kinds(C.hard_errors(state(v), c)))


class Lines(unittest.TestCase):
    def test_second_line_needs_a_fork_resolved_both(self):
        v = F.good_verse()
        v["second"] = {"line": v["primary"]["line"], "slotted": v["primary"]["slotted"], "fork_ids": [], "reading_ids": []}
        self.assertIn("second_line", kinds(C.hard_errors(state(v), ctx())))
        m1 = copy.deepcopy(F.M1_GOOD)
        m1["forks"][0]["chosen_option_ids"] = ["7.1#4:0"]
        v["second"]["fork_ids"] = ["7.1#4"]
        v["primary"]["reading_ids"] = ["7.1#4:0"]
        errs = C.hard_errors(state(v), ctx(m1=m1))
        self.assertTrue(any("not a fork of this verse that M1 resolved as both" in e["msg"] for e in errs), errs)

    def test_chosen_option_must_be_held(self):
        v = F.good_verse(reading_ids=("7.1#4:0",))
        errs = C.hard_errors(state(v), ctx())
        self.assertTrue(any("chosen option '7.1#4:1' is held by neither line" in e["msg"] for e in errs))

    def test_unknown_reading_id(self):
        v = F.good_verse(reading_ids=("7.1#4:0", "7.1#4:1", "zz"))
        self.assertTrue(any("'zz' does not resolve" in e["msg"] for e in C.hard_errors(state(v), ctx())))

    def test_required_reading_without_fork_must_be_in_primary(self):
        readings = [{"id": "r2", "ref": F.ref(2), "fork_id": None, "option_ids": None, "witness_ids": [],
                     "validity_basis": "", "in_line": False}]
        c = ctx(readings=readings, required_readings={"r2": "primary"})
        v = F.good_verse()
        v["second"] = {"line": v["primary"]["line"], "slotted": v["primary"]["slotted"], "fork_ids": ["7.1#4"],
                       "reading_ids": ["r2"]}
        errs = C.hard_errors(state(v), c)
        self.assertTrue(any("reading r2 (no grammatical fork) is not held by the primary line" in e["msg"] for e in errs))

    def test_missing_slot_and_span(self):
        v = F.good_verse()
        v["primary"]["slotted"] = v["primary"]["slotted"].replace("{5:hear}", "hear")
        v["decisions"][0]["span"] = "fastened"
        ks = kinds(C.hard_errors(state(v), ctx()))
        self.assertIn("slots", ks)
        self.assertIn("span", ks)

    def test_missing_verse_state(self):
        self.assertEqual(kinds(C.hard_errors({}, ctx())), ["coverage"])


class Decisions(unittest.TestCase):
    def test_cited_sense_must_exist(self):
        v = F.good_verse()
        v["decisions"][1]["sense_cited"] = "wiktionary:son/noun#9"
        errs = C.hard_errors(state(v), ctx())
        self.assertTrue(any("'wiktionary:son/noun#9' is not a sense of 'son'" in e["msg"] for e in errs))
        v["decisions"][1]["sense_cited"] = None
        rs = K.ref_str(K.ref_key(v["decisions"][1]["ref"]))
        m1_plain = copy.deepcopy(F.M1_GOOD)
        for w in m1_plain["words"]:
            w["rich"] = False
        # a plain word needs no citation; one the writer weighed candidates for, or M1 found rich, does
        self.assertFalse(any("cites no dictionary sense" in e["msg"] for e in C.hard_errors(state(v), ctx(m1=m1_plain))))
        self.assertTrue(any("cites no dictionary sense" in e["msg"] for e in
                            C.hard_errors(state(v), ctx(m1=m1_plain, writer_words={rs: {"candidates": ["son"]}}))))
        m1_rich = copy.deepcopy(m1_plain)
        for w in m1_rich["words"]:
            if K.ref_str(K.ref_key(w["ref"])) == rs:
                w["rich"] = True
        self.assertTrue(any("cites no dictionary sense" in e["msg"] for e in C.hard_errors(state(v), ctx(m1=m1_rich))))

    def test_owner_row_pattern_hit_forbids_but_requires_nothing(self):
        row = {"row_id": "siddhi.perfection", "key": "siddhi", "sense_id": "perfection", "match": "(^|-)siddh",
               "policy": "translate", "forms": [], "english": ["perfection"], "forbidden": ["success"]}
        verse = {"words": [{"ref": {"locus": "7.3", "i": 8, "member_path": []}, "stem": "siddha", "pada": "siddhānām",
                            "form": "siddhānāṃ", "members": []}]}
        g = C.governing(verse, [row])
        self.assertEqual([x["via"] for x in g], ["pattern"])
        verse["words"][0]["stem"] = "siddhi"
        self.assertEqual([x["via"] for x in C.governing(verse, [row])], ["word"])

    def test_form_or_keep_needs_candidates_checked(self):
        v = F.good_verse()
        v["decisions"][1].update(how="keep", english="pārtha", sense_cited=None)
        self.assertTrue(any("no English candidates checked" in e["msg"] for e in C.hard_errors(state(v), ctx())))

    def test_candidates_looked_up_and_cited(self):
        v = F.good_verse()
        d = v["decisions"][1]
        d.update(how="keep", english="pārtha", sense_cited=None, candidates_checked=[
            {"word": "Partha", "sense_lacking": "x", "wrong_sense_brought": None, "cites": []},
            {"word": "son", "sense_lacking": "the name", "wrong_sense_brought": None, "cites": ["wiktionary:son/noun#7"]},
            {"word": "child", "sense_lacking": "the name", "wrong_sense_brought": None, "cites": []},
            {"word": "vijnana-ish", "sense_lacking": "x", "wrong_sense_brought": None, "cites": []}])
        msgs = [e["msg"] for e in C.hard_errors(state(v), ctx())]
        self.assertIn("candidate 'Partha' was not looked up", msgs)
        self.assertIn("candidate 'son': cited sense 'wiktionary:son/noun#7' does not exist", msgs)
        self.assertIn("candidate 'child' is in the dictionary: cite the senses that show what it lacks", msgs)
        self.assertFalse(any("vijnana-ish" in m for m in msgs))        # looked up, not found: nothing to cite

    def test_keep_under_owner_preserve_row_needs_no_candidates(self):
        self.assertEqual(C.hard_errors(state(), ctx()), [])          # decision 3, yoga, keep

    def test_precedent_followed_needs_no_lookup(self):
        v = F.good_verse()
        v["decisions"][1].update(english="Pṛthā's son", sense_cited="lib:x#1")
        c = ctx(precedents={"7.1#2": {"english": "Pṛthā's son", "how": "translate", "sense_cited": "lib:x#1"}})
        self.assertEqual(C.hard_errors(state(v), c), [])


class Resolver(unittest.TestCase):
    """A capped record shows two senses; a third exists. english_facts.resolve_sense decides existence."""
    def test_sense_beyond_the_capped_record(self):
        prov = F.FakeProvider()
        v = F.good_verse()
        v["decisions"][1]["sense_cited"] = "wiktionary:son/noun#3"
        self.assertTrue(any("is not a sense of 'son'" in e["msg"] for e in C.hard_errors(state(v), ctx())))
        self.assertEqual(C.hard_errors(state(v), ctx(resolve=prov.resolve_sense)), [])
        v["decisions"][1]["sense_cited"] = "wiktionary:child/noun#1"           # exists, but is not 'son'
        self.assertTrue(any("is not a sense of 'son'" in e["msg"] for e in C.hard_errors(state(v), ctx(resolve=prov.resolve_sense))))

    def test_sense_lines_and_family_lines_parse(self):
        rec = {"status": "ok", "lemma": "yoke", "senses": {"wiktionary:yoke/verb": ["1 [transitive] To join.", "2 To put."],
                                                         "webster1913:yoke/verb.2": ["1 To be joined."]}}
        ix = C.sense_index(rec)
        self.assertEqual(sorted(ix), ["webster1913:yoke/verb.2#1", "wiktionary:yoke/verb#1", "wiktionary:yoke/verb#2"])
        self.assertEqual((ix["wiktionary:yoke/verb#1"]["tags"], ix["wiktionary:yoke/verb#2"]["order"]), (["transitive"], 2))
        self.assertEqual(ix["wiktionary:yoke/verb#1"]["pos"], "verb")
        fam = {"members": ["yoking [verb present_participle] of yoke, OE ġeoc"], "closure": ["unyoking [verb] = un- + yoke"]}
        self.assertEqual(C.family_words(fam), {"yoking", "unyoking"})


ENGLISH_DB = Path("/Users/eeshan/Dev/prakriya/tmp/english/english.db")


@unittest.skipUnless(ENGLISH_DB.exists(), "english.db not on this machine")
class RealEnglishFacts(unittest.TestCase):
    """The parsers against sources/english_facts.py's real output (read-only queries)."""
    @classmethod
    def setUpClass(cls):
        import session as SS
        cls.E = SS.load_source("english_facts")

    def test_record_senses_resolve(self):
        rec = self.E.dictionary_record("yoking", "verb", "present_participle")
        ix = C.sense_index(rec)
        self.assertIn("wiktionary:yoke/verb#1", ix)
        lk = C.Lookups({"dictionary": {"yoking": {"verb|present_participle": rec}}})
        self.assertIn("yoke", lk.heads_of("yoking"))
        c = C.Ctx({"verses": [F.verse_71()], "layers": {}}, lookups=lk, resolve=self.E.resolve_sense)
        self.assertIsNotNone(c.sense_of_word("wiktionary:yoke/verb#6", "yoking"))     # beyond the 4 shown
        self.assertIsNone(c.sense_of_word("wiktionary:yoke/verb#99", "yoking"))

    def test_family_words(self):
        fam = self.E.root_family("07.0007", "verb", "present_participle")
        self.assertIn("yoking", C.family_words(fam))


class Facts(unittest.TestCase):
    def test_facts_of_the_good_verse(self):
        c = ctx(writer_words={"7.1#4": {"register": "plain"}})
        facts = C.writer_facts(state(), c)
        ks = kinds(facts)
        self.assertIn("sense_order", ks)        # yoking#2 cited, #1 is listed first
        self.assertIn("register", ks)           # yoking#2 is tagged archaic, the register is plain
        self.assertIn("echo", ks)               # yogam / yuñjan (√yuj): 'yoga' / 'yoking' share no 4-letter stem
        self.assertNotIn("emphatic", ks)        # word 0 first, word 5 last
        first = next(f for f in facts if f["kind"] == "sense_order")
        self.assertIn("yoking: first sense", first["msg"])
        self.assertEqual([f["id"] for f in facts], [f"F{n}" for n in range(1, len(facts) + 1)])

    def test_two_roots_one_english_and_closed_unslotted(self):
        v = F.good_verse()
        v["primary"]["line"] = "with manas fastened, son of Pṛthā, hear yoga, hear."
        v["primary"]["slotted"] = "{1:with manas fastened}, {2:son of Pṛthā}, {4:hear} {3:yoga}, {5:hear}."
        v["decisions"][3].update(english="hear", span="hear", sense_cited="wiktionary:hear/verb#1")
        facts = C.writer_facts(state(v), ctx())
        self.assertIn("one_english", kinds(facts))
        self.assertIn("closed_unslotted", kinds(facts))
        self.assertIn("emphatic", kinds(facts))

    def test_precedent_departure(self):
        c = ctx(precedents={"7.1#2": {"english": "child", "how": "translate", "sense_cited": "wiktionary:child/noun#1"}})
        self.assertIn("precedent", kinds(C.writer_facts(state(), c)))
        self.assertNotIn("precedent", kinds(C.writer_facts(state(), ctx())))

    def test_echo_kept(self):
        self.assertTrue(C.shares_stem(["without remainder", "remains"]))
        self.assertFalse(C.shares_stem(["yoga", "yoking"]))


class Edits(unittest.TestCase):
    def edit(self, st, new, old_keys=None, reason=("f1",), eid="e1"):
        old = {k: copy.deepcopy(st["7.1"][k]) for k in (old_keys or new)}
        if "decisions" in new:
            refs = {K.ref_str(K.ref_key(d["ref"])) for d in new["decisions"]}
            old["decisions"] = [d for d in st["7.1"]["decisions"] if K.ref_str(K.ref_key(d["ref"])) in refs]
        return {"edit": {"id": eid, "locus": "7.1", "base_sha256": K.bundle_sha(st["7.1"]), "old": old, "new": new,
                         "reason_ids": list(reason)}, "finding_id": "f1"}

    def replace_word(self, st, i, text, english, sense):
        p = copy.deepcopy(st["7.1"]["primary"])
        old = st["7.1"]["primary"]["slotted"]
        cur = next(d for d in st["7.1"]["decisions"] if d["ref"]["i"] == i)
        p["slotted"] = old.replace("{%d:%s}" % (i, cur["span"]), "{%d:%s}" % (i, text))
        p["line"] = K.SLOT.sub(lambda m: m.group(2), p["slotted"])
        d = dict(cur, span=text, english=english, sense_cited=sense)
        return {"primary": p, "decisions": [d]}

    def test_valid_edit_applied_and_input_not_mutated(self):
        st = state()
        before = copy.deepcopy(st)
        new = self.replace_word(st, 2, "child of Pṛthā", "child", "wiktionary:child/noun#1")
        out, res = C.apply_edits(st, [self.edit(st, new, reason=("f1", "wiktionary:son/noun#1"))], ctx())
        self.assertEqual(res[0]["errors"], [])
        self.assertTrue(res[0]["applied"])
        self.assertIn("child of Pṛthā", out["7.1"]["primary"]["line"])
        self.assertEqual(st, before)

    def test_edit_removing_a_cited_sense_must_name_it(self):
        st = state()
        new = self.replace_word(st, 2, "child of Pṛthā", "child", "wiktionary:child/noun#1")
        out, res = C.apply_edits(st, [self.edit(st, new)], ctx())
        self.assertFalse(res[0]["applied"])
        self.assertTrue(any("removes 'wiktionary:son/noun#1'" in e for e in res[0]["errors"]), res)
        self.assertEqual(out, st)

    def test_edit_removing_a_root_image_must_name_it(self):
        st = state()                                     # 'yoking' is in √yuj's English family: image:7.1#4
        new = self.replace_word(st, 4, "practising", "practising", "wiktionary:practising/verb#1")
        _, res = C.apply_edits(st, [self.edit(st, new, reason=("f1", "wiktionary:yoking/verb#2"))], ctx())
        self.assertTrue(any("removes 'image:7.1#4'" in e for e in res[0]["errors"]), res)
        _, res = C.apply_edits(st, [self.edit(st, new, reason=("f1", "wiktionary:yoking/verb#2", "image:7.1#4"))], ctx())
        self.assertTrue(res[0]["applied"], res)

    def test_stale_base_and_wrong_old(self):
        st = state()
        new = self.replace_word(st, 2, "child of Pṛthā", "child", "wiktionary:child/noun#1")
        e = self.edit(st, new, reason=("f1", "wiktionary:son/noun#1"))
        e["edit"]["base_sha256"] = "0" * 64
        e["edit"]["old"]["primary"]["line"] = "something else"
        _, res = C.apply_edits(st, [e], ctx())
        self.assertTrue(any("base_sha256 is not the current state" in m for m in res[0]["errors"]))
        self.assertTrue(any("old.primary is not the current primary" in m for m in res[0]["errors"]))

    def test_second_line_deletion(self):
        v = F.good_verse()
        v["second"] = {"line": v["primary"]["line"].replace("yoking", "by yoking"),
                       "slotted": v["primary"]["slotted"].replace("{4:yoking}", "{4:by yoking}"),
                       "fork_ids": ["7.1#4"], "reading_ids": ["7.1#4:1"]}
        st = state(v)
        self.assertEqual(C.hard_errors(st, ctx()), [])
        out, res = C.apply_edits(st, [self.edit(st, {"second": None})], ctx())
        self.assertTrue(res[0]["applied"], res)
        self.assertIsNone(out["7.1"]["second"])
        # a second line carrying the only copy of a reading cannot be deleted without naming it
        v["primary"]["reading_ids"] = ["7.1#4:0"]
        st = state(v)
        _, res = C.apply_edits(st, [self.edit(st, {"second": None})], ctx())
        self.assertTrue(any("removes '7.1#4:1'" in m for m in res[0]["errors"]), res)

    # ---- after the first real run: reviewers edit only the line; decisions follow the new slots
    def line_only(self, st, i, text):
        p = copy.deepcopy(st["7.1"]["primary"])
        cur = next(d for d in st["7.1"]["decisions"] if d["ref"]["i"] == i)
        p["slotted"] = p["slotted"].replace("{%d:%s}" % (i, cur["span"]), "{%d:%s}" % (i, text))
        p["line"] = K.SLOT.sub(lambda m: m.group(2), p["slotted"])
        return {"primary": p}

    def test_line_only_edit_keeping_the_headword_applies(self):
        """The 7.2 case: 'leaving nothing' -> 'leaving nothing out' (here 'hear' -> 'hear now')."""
        st = state()
        out, res = C.apply_edits(st, [self.edit(st, self.line_only(st, 5, "hear now"))], ctx())
        self.assertEqual(res[0]["errors"], [])
        self.assertTrue(res[0]["applied"])
        d5 = next(d for d in out["7.1"]["decisions"] if d["ref"]["i"] == 5)
        self.assertEqual((d5["span"], d5["english"], d5["sense_cited"]), ("hear now", "hear", "wiktionary:hear/verb#1"))
        self.assertEqual(res[0]["resynced"], [{"ref": "7.1#5", "span_from": "hear", "span_to": "hear now", "english": "kept"}])
        self.assertEqual(C.hard_errors(out, ctx()), [])

    def test_line_only_edit_changing_the_word_marks_needs_cite(self):
        st = state()
        new = self.line_only(st, 2, "child of Pṛthā")
        _, res = C.apply_edits(st, [self.edit(st, new)], ctx())             # removes son#1 without naming it
        self.assertTrue(any("removes 'wiktionary:son/noun#1'" in m for m in res[0]["errors"]), res)
        out, res = C.apply_edits(st, [self.edit(st, new, reason=("f1", "wiktionary:son/noun#1"))], ctx())
        self.assertTrue(res[0]["applied"], res)
        d2 = next(d for d in out["7.1"]["decisions"] if d["ref"]["i"] == 2)
        self.assertEqual((d2["span"], d2["english"], d2["sense_cited"]), ("child of Pṛthā", "child", None))
        self.assertTrue(res[0]["resynced"][0]["needs_cite"])

    def test_a_weighed_word_needs_the_writers_cite(self):
        st = state()
        new = self.line_only(st, 2, "child of Pṛthā")
        weighed = ctx(writer_words={"7.1#2": {"candidates": ["son"], "register": "plain"}})
        x = self.edit(st, new, reason=("f1", "wiktionary:son/noun#1"))
        out, res = C.apply_edits(st, [x], weighed)
        self.assertFalse(res[0]["applied"])
        self.assertTrue(any("cites no dictionary sense" in m for m in res[0]["errors"]), res)
        x["cites"] = {"7.1#2": {"english": "child", "sense_cited": "wiktionary:child/noun#1"}}
        out, res = C.apply_edits(st, [x], weighed)
        self.assertTrue(res[0]["applied"], res)
        d2 = next(d for d in out["7.1"]["decisions"] if d["ref"]["i"] == 2)
        self.assertEqual((d2["english"], d2["sense_cited"]), ("child", "wiktionary:child/noun#1"))

    def test_atomic_transaction_and_conflicts(self):
        st = state()
        good = self.edit(st, self.replace_word(st, 2, "child of Pṛthā", "child", "wiktionary:child/noun#1"),
                         reason=("f1", "wiktionary:son/noun#1"), eid="e1")
        bad = self.edit(st, {"second": {"line": "x", "slotted": "{1:x}", "fork_ids": [], "reading_ids": []}}, eid="e2")
        out, res = C.apply_edits(st, [good, bad], ctx())
        self.assertEqual(out, st)                                  # nothing applied
        self.assertFalse(any(r["applied"] for r in res))
        self.assertTrue(any("leave hard errors" in m for m in res[0]["errors"]))
        e1 = self.edit(st, {"decisions": [dict(st["7.1"]["decisions"][0], why="a")]}, eid="e1")
        e2 = self.edit(st, {"decisions": [dict(st["7.1"]["decisions"][1], why="b")]}, eid="e2")
        _, res = C.apply_edits(st, [e1, e2], ctx())
        self.assertEqual([r["applied"] for r in res], [False, False])
        self.assertTrue(all(any("conflicts" in m for m in r["errors"]) for r in res))


if __name__ == "__main__":
    unittest.main()


class ReviewFixes(unittest.TestCase):
    """CODE_REVIEW_1 findings 3 and 5."""

    def test_empty_content_slot_is_an_error(self):
        slots, errs = K.parse_slotted("{0:to me} {1:} rest", "to me  rest", {0, 1}, set())
        self.assertTrue(any("empty slot" in e for e in errs))

    def test_ascii_policy_key_matches_the_iast_stem(self):
        row = {"row_id": "jnana.knowledge", "key": "jnana", "sense_id": "knowledge", "match": "(^|-)jñān",
               "policy": "translate", "forms": [], "english": ["knowledge"], "forbidden": ["wisdom"]}
        verse = {"words": [{"ref": {"locus": "7.2", "i": 0, "member_path": []}, "stem": "jñāna", "pada": "jñānam",
                            "form": "jñānaṃ", "members": []}]}
        self.assertEqual([g["via"] for g in C.governing(verse, [row])], ["word"])
