"""session.py wiring added for the downstream stages: who gets a full usage sheet (DESIGN §2.4), the form facts in
the prompts (§2.5, I-F12), and the record fields milestone.py and publish_session.py read. Fake model and
providers (tests/fakes.py); expected values come from the design."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fakes as F  # noqa: E402
import session as SS  # noqa: E402

RULEBOOK = (HERE.parents[2] / "docs/GITA_RULEBOOK.md").read_text(encoding="utf-8")


def w(i, stem="dharma", members=(), lexeme=None):
    x = {"ref": F.ref(i), "stem": stem, "members": [{"ref": F.ref(i, k), "stem": m, "lexeme_id": f"stem:{m}:nom"}
                                                    for k, m in enumerate(members)],
         "lexeme_id": lexeme or f"stem:{stem}:nom"}
    return x


def flags(word=None, raw=None, **kw):
    base = dict(fork_is=set(), lexical={}, sheet={}, governed=set(), library_rich=set())
    base.update(kw)
    return SS.flag_reasons(word or w(2), raw or {}, **base)


class UsageFlags(unittest.TestCase):
    def test_no_reason_no_sheet(self):
        self.assertEqual(flags(sheet={"counts": {"epic": {"verses": 300}}}, lexical={"senses": [{}, {}]}), [])

    def test_each_reason(self):
        self.assertEqual(flags(fork_is={2}), ["open fork"])
        self.assertEqual(flags(raw={"analysis": {"vibhakti": "sambodhana"}}), ["name"])
        self.assertEqual(flags(raw={"forks": [{"analysis": {"vibhakti": "sambodhana"}}]}), ["name"])
        self.assertEqual(flags(word=w(2, "pārtha"), names={"pārtha"}), ["name"])
        self.assertEqual(flags(sheet={"counts": {"epic": {"verses": 5}}}), ["rare (5 epic verses)"])
        self.assertEqual(flags(sheet={"counts": {"epic": {"verses": 6}}}), [])           # the boundary is ≤ 5
        self.assertEqual(flags(sheet={"kind": "compound", "rare": "2 epic verses"}), ["rare"])
        self.assertEqual(flags(governed={"7.1#2"}), ["owner row"])
        self.assertEqual(flags(word=w(2, "x", members=("manas",)), library_rich={"stem:manas:nom"}), ["library row"])
        # the number of lexicon senses alone never selects a full sheet (it did not discriminate)
        self.assertEqual(flags(lexical={"senses": [{}, {}, {}, {}, {}, {}]}), [])

    def test_a_skipped_verb_sheet_is_not_rare(self):
        self.assertEqual(flags(sheet={"kind": "verb", "status": "unsupported", "skipped": "a finite verb"}), [])


class ProviderInputs(unittest.TestCase):
    """WORK_lexical_usage §4: para/apara/bhūyas are content words; affix meanings as text; usage by the case."""

    def test_para_apara_bhuyas_are_content_words(self):
        for stem in ("para", "apara", "bhūyas"):
            self.assertNotIn(stem, SS.CLOSED_CLASS)
            self.assertFalse(SS.finish_word({"ref": F.ref(1), "stem": stem, "members": []})["closed"])
        self.assertIn("tad", SS.CLOSED_CLASS)

    def test_case_key(self):
        a = lambda v, n: {"analysis": {"vibhakti": v, "vacana": n}}  # noqa: E731
        self.assertEqual(SS.case_key(a("saptamī", "bahuvacana")), "saptamī bahu")
        self.assertEqual(SS.case_key(a("sambodhana", "ekavacana")), "sambodhanam eka")
        self.assertIsNone(SS.case_key({"analysis": {"kind": "tinanta", "lakara": "laṭ"}}))
        both = {"analysis": None, "forks": [a("prathamā", "ekavacana"), a("prathamā", "ekavacana")]}
        self.assertEqual(SS.case_key(both), "prathamā eka")
        two = {"analysis": None, "forks": [a("prathamā", "ekavacana"), a("dvitīyā", "ekavacana")]}
        self.assertIsNone(SS.case_key(two))                       # the forks disagree: no one case

    def test_affix_texts(self):
        def rec(affix, sutra=None):
            if affix == "prathamā":
                return {"status": "ok", "meanings": [{"kind": "vibhakti", "sutra": "2.3.46", "sutra_text": "t",
                                                      "kashika": "k"}]}
            return {"status": "empty", "meanings": []}
        rows = [{"affix": "śatṛ", "kind": "kṛt", "sutra": "3.2.126", "text": "lakṣaṇahetvoḥ kriyāyāḥ", "artha": "a",
                 "ashtadhyayi": "sources/x.txt:895", "kashika": "sources/k.txt:1"},
                {"affix": "prathamā", "kind": "vibhakti", "sutra": "2.3.46", "ashtadhyayi": "sources/x.txt:507"}]
        seen = {}
        out = SS.affix_texts(rows, rec, seen, "morph:7.1#4")
        self.assertEqual(out[0], {"affix": "śatṛ", "kind": "kṛt", "sutra": "3.2.126", "sutra_text": "lakṣaṇahetvoḥ kriyāyāḥ",
                                  "artha": "a", "source": "the grammar record's meaning row"})
        self.assertEqual(out[1]["kashika"], "k")
        self.assertNotIn("sources/", json.dumps(out))              # no file paths reach the model
        again = SS.affix_texts(rows[1:], rec, seen, "morph:7.2#0")
        self.assertEqual(again, [{"affix": "prathamā", "sutra": "2.3.46", "same_as": "morph:7.1#4"}])


class RealProviderWiring(unittest.TestCase):
    """SourceProvider.prepare with stub source modules: the case reaches usage, affix_record replaces the raw rows,
    para is looked up, and the flags are recorded."""

    def test_prepare(self):
        calls = []

        class Lx:
            NAMES = frozenset()

            def root_record(self, dp, ups):
                return {"status": "ok", "dp": dp}

            def affix_record(self, affix, sutra=None):
                calls.append(("affix", affix))
                return {"status": "ok", "meanings": [{"kind": "x", "sutra": sutra, "sutra_text": "t"}]}

            def lexical_record(self, stem, members=None):
                calls.append(("lexical", stem))
                return {"status": "ok", "senses": [{"sense": "s", "works": ["Amara 1.1"]}]}

            def split_compound(self, stem):
                return []

        class Us:
            RARE_MAX_VERSES = 5

            def session_sheet(self, stem, members=None, case=None):
                calls.append(("usage", stem, case))
                return {"status": "ok", "counts": {"epic": {"verses": 100}}}

        class FF:
            def verse_facts(self, rec, meter):
                return {"status": "ok", "emphatic": [], "echoes": [], "padas": []}

        rec = {"locus": "7.2", "text": "t", "words": [
            {"i": 0, "form": "param", "pada": "param", "analysis": {"kind": "subanta", "stem": "para",
                                                                   "vibhakti": "dvitīyā", "vacana": "ekavacana"}},
            {"i": 1, "form": "vetti", "pada": "vetti", "decode": {"affix_meanings": [
                {"affix": "laṭ", "sutra": "3.2.123", "ashtadhyayi": "sources/a.txt:1"}]},
             "analysis": {"kind": "tinanta", "stem": None, "lakara": "laṭ",
                          "root": {"dhatu": "vida~", "root": "vid", "dp": "02.0059", "upasargas": [], "sanadi": []}}}]}
        p = object.__new__(SS.SourceProvider)
        p.lx, p.us, p.ff, p.context, p._ef = Lx(), Us(), FF(), None, None
        p.verse_record = lambda loc: rec
        p.meter = lambda loc: None
        p.set_context(owner=[], library_rows=[])
        out = p.prepare(["7.2"])
        self.assertIn(("usage", "para", "dvitīyā eka"), calls)
        self.assertIn(("lexical", "para"), calls)
        self.assertIn(("affix", "laṭ"), calls)
        self.assertEqual(out["layers"]["morphemes"][0]["affixes"], [{"affix": "laṭ", "kind": "x", "sutra": "3.2.123",
                                                                      "sutra_text": "t"}])
        self.assertEqual(out["layers"]["usage"][0]["flag_reasons"], [])


class Wiring(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runs = Path(self.tmp.name) / "run"
        self.book = Path(self.tmp.name) / "book.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_one(self, model, provider):
        return SS.run_passage(["7.1"], "r", provider, model, runs_dir=self.runs, policy=F.POLICY, book_path=self.book,
                              rule_text=RULEBOOK)

    def test_provider_gets_the_owner_rows_and_library_before_prepare(self):
        seen = []

        class P(F.FakeProvider):
            def set_context(self, owner=None, library_rows=None):
                seen.append(("context", sorted(r["row_id"] for r in owner), list(library_rows)))

            def prepare(self, loci):
                seen.append(("prepare",))
                return super().prepare(loci)

        self.run_one(F.Script(), P())
        self.assertEqual(seen[0], ("context", ["manas.faculty", "yoga.system"], []))
        self.assertEqual(seen[1], ("prepare",))

    def test_record_carries_what_milestone_and_publication_read(self):
        p = self.run_one(F.Script(), F.FakeProvider())
        r = p.record
        self.assertEqual(r["status"], "committed")
        self.assertEqual([v["locus"] for v in r["prepared"]["verses"]], ["7.1"])
        self.assertIn("words", r["prepared"]["verses"][0])
        self.assertEqual(r["usage_flags"], {"7.1#3": []})
        self.assertIn("wiktionary:fastened/verb#1", r["cited_senses"])
        self.assertEqual(r["cited_senses"]["wiktionary:fastened/verb#1"]["text"], "fastened: first sense")
        form = r["final"]["verses"][0]["form"]
        self.assertIn("primary", form)
        self.assertIsNone(form["second"])
        self.assertEqual(form["primary"]["order"]["english"], [0, 1, 2, 4, 3, 5])     # the fake line's slot order
        self.assertEqual(form["primary"]["order"]["inversions"], 1)

    def test_review_and_correction_read_the_line_form(self):
        m = F.Script(M2B=lambda prompt: F.wrap(prompt, {"verses": [F.good_verse(mind_in=1)]}))
        p = self.run_one(m, F.FakeProvider())
        c = [x for x in m.log if x[0].startswith("M2C")]
        self.assertTrue(c, "an owner-row error must reach Turn C")
        self.assertIn("THE LINES' FORM", c[0][3])
        r5 = next(x for x in m.log if x[0] == "M5R")
        self.assertIn('"line_form"', r5[3])
        self.assertIsNotNone(p.record["final"])


if __name__ == "__main__":
    unittest.main()
