"""Rules of pipeline.check_unit and helpers (README.md, "Code checks"), on synthetic fixtures."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pipeline as P  # noqa: E402


def card(words, forks=()):
    return {"unit": ["9.99"], "verses": [{"locus": "9.99", "iast": "", "forks": list(forks), "referents": [], "words": words}]}


def W(i, form, cls="content", **kw):
    return {"i": i, "form": form, "lemma": form, "class": cls, **kw}


def slot(line, words):
    """The line with each word's English wrapped as {i:english}, first unused occurrence, left to right."""
    import re
    out = line
    for i, e, _ in words:
        if not e:
            continue
        for m in re.finditer(re.escape(e), out):  # first occurrence outside an existing slot
            if out[:m.start()].count("{") == out[:m.start()].count("}"):
                out = out[:m.start()] + f"{{{i}:{e}}}" + out[m.end():]
                break
    return out


def out(line, words, alt=None):
    return {"lines": {"9.99": line}, "slotted": {"9.99": slot(line, words)}, "alternative": alt,
            "words": [{"locus": "9.99", "i": i, "english": e, **kw} for i, e, kw in words]}


class Helpers(unittest.TestCase):
    def test_renders_forms_of_same_word(self):
        self.assertTrue(P.renders("relinquish the fruit", "relinquishment"))
        self.assertTrue(P.renders("acts' fruit", "act"))
        self.assertFalse(P.renders("freed", "loosed"))
        self.assertFalse(P.renders("rest", "restless"))

    def test_keeps_inflected_sanskrit(self):
        self.assertTrue(P.keeps("the bhaktas", "bhakta"))
        self.assertTrue(P.keeps("is kutastha", "kūṭastha"))
        self.assertFalse(P.keeps("the devotees", "bhakta"))

    def test_term_rows(self):
        self.assertEqual([r["keep"] for r in P.term_rows("yogin")], ["yogin"])      # named by iast_forms
        self.assertTrue(any("foul" in r["english"] for r in P.term_rows("aśubha")))
        self.assertEqual(len(P.term_rows("karman")), 2)                              # both senses offered
        self.assertEqual(P.term_rows("zzzz"), [])


class CheckUnit(unittest.TestCase):
    base = [W(0, "priyaḥ"), W(1, "ca", "particle")]

    def test_clean(self):
        self.assertEqual(P.check_unit(out("and dear", [(0, "dear", {}), (1, "and", {})]), card(self.base)), [])

    def test_addition(self):
        e = P.check_unit(out("and dear in worship", [(0, "dear", {}), (1, "and", {})]), card(self.base))
        self.assertTrue(any("not assigned" in x for x in e), e)

    def test_drop(self):
        e = P.check_unit(out("dear", [(0, "dear", {})]), card(self.base))
        self.assertTrue(any("not rendered" in x for x in e), e)

    def test_explanation_too_long(self):
        e = P.check_unit(out("sit wholly intent in worship near you and",
                             [(0, "sit wholly intent in worship near you", {}), (1, "and", {})]), card(self.base))
        self.assertTrue(any("explanation" in x for x in e), e)

    def test_standing_translate_and_forbidden(self):
        rows = [{"term": "t.a", "policy": "translate", "english": ["attend upon"], "keep": None, "forbidden": ["worship"]}]
        c = card([W(0, "upāsate", standing=rows)])
        self.assertEqual(P.check_unit(out("attend upon", [(0, "attend upon", {})]), c), [])
        e = P.check_unit(out("worship", [(0, "worship", {})]), c)
        self.assertTrue(any("forbidden: worship" in x and "follows none" in x for x in e), e)

    def test_standing_preserve(self):
        rows = [{"term": "y.s", "policy": "preserve", "english": [], "keep": "yogin", "forbidden": ["discipline"]}]
        c = card([W(0, "yogī", standing=rows)])
        self.assertEqual(P.check_unit(out("a yogin", [(0, "a yogin", {})]), c), [])
        e = P.check_unit(out("a disciplined person", [(0, "a disciplined person", {})]), c)
        self.assertTrue(any("forbidden" in x for x in e), e)

    def test_rows_are_alternative_senses(self):
        rows = [{"term": "d.sorrow", "policy": "translate", "english": ["sorrow"], "keep": None, "forbidden": ["pain"], "member": "duḥkha"},
                {"term": "d.pain", "policy": "translate", "english": ["pain"], "keep": None, "forbidden": ["sorrow"], "member": "duḥkha"}]
        comp = {"type": "dvandva", "members": [{"stem": "sukha", "class": "content"}, {"stem": "duḥkha", "class": "content"}]}
        c = card([W(0, "sukhaduḥkhe", compound=comp, standing=rows)])
        good = out("pleasure and pain", [(0, "pleasure and pain", {"parts": [{"stem": "sukha", "english": "pleasure"}, {"stem": "duḥkha", "english": "pain"}]})])
        self.assertEqual(P.check_unit(good, c), [])
        bad = out("pleasure and misery", [(0, "pleasure and misery", {"parts": [{"stem": "sukha", "english": "pleasure"}, {"stem": "duḥkha", "english": "misery"}]})])
        self.assertTrue(any("follows none" in x for x in P.check_unit(bad, c)))

    def test_ellipsis_repeat_is_not_addition(self):
        c = card([W(0, "upāsate"), W(1, "ca", "particle")])
        o = out("those who attend upon you and those who attend upon it", [(0, "attend upon", {}), (1, "and", {})])
        self.assertEqual(P.check_unit(o, c), [])

    def test_case_rule(self):
        self.assertIn("from", P.case_rule("tṛtīyā bahuvacana", "mukta"))
        self.assertIn("than", P.case_rule("pañcamī ekavacana", "śreyas"))
        self.assertIn("by", P.case_rule("ṣaṣṭhī ekavacana", "mata"))
        self.assertIsNone(P.case_rule("tṛtīyā ekavacana", "yukta"))

    def test_fixed(self):
        c = card([W(0, "śatruḥ", FIXED="foe")])
        self.assertEqual(P.check_unit(out("foes", [(0, "foes", {})]), c), [])
        self.assertTrue(P.check_unit(out("enemy", [(0, "enemy", {})]), c))

    def test_loss_needs_reason(self):
        """The translate schema's fields: kind a–e, carried, lost, why (prompts3/translate.md)."""
        c = card([W(0, "śuciḥ")])
        e = P.check_unit(out("pure", [(0, "pure", {"carried": False, "lost": "glow", "kind": "a"})]), c)
        self.assertTrue(any("owner's order" in x for x in e), e)
        e = P.check_unit(out("pure", [(0, "pure", {"carried": False, "lost": "glow", "kind": "a", "why": "x"})]), c)
        self.assertEqual(e, [])
        e = P.check_unit(out("pure", [(0, "pure", {"carried": False, "kind": "a", "why": "x"})]), c)
        self.assertTrue(any("'lost' does not say" in x for x in e), e)

    def test_remembered_word_must_name_what_it_beats(self):
        c = card([W(0, "śuciḥ", candidates=[{"word": "clean", "found_by": "found by meaning"},
                                            {"word": "pure", "found_by": "remembered"}])])
        e = P.check_unit(out("pure", [(0, "pure", {"kind": "a", "found_by": "remembered", "why": "best"})]), c)
        self.assertTrue(any("remembered word" in x for x in e), e)
        e = P.check_unit(out("pure", [(0, "pure", {"kind": "a", "found_by": "remembered",
                                                   "why": "'clean' is physical only"})]), c)
        self.assertEqual(e, [])

    def test_second_line_is_checked_like_the_first(self):
        c = card([W(0, "śuciḥ")], forks=[{"kind": "relation", "words": [0]}])
        o = out("pure", [(0, "pure", {"kind": "a"})], alt={"fork": "relation", "lines": {"9.99": "pure and holy"},
                                                          "slotted": {"9.99": "{0:pure} and holy"}, "words": []})
        e = P.check_unit(o, c)
        self.assertTrue(any(x.startswith("second line:") and "holy" in x for x in e), e)
        o["alternative"] = {"fork": "relation", "lines": {"9.99": "clean"}, "slotted": {"9.99": "{0:clean}"},
                            "words": [{"locus": "9.99", "i": 0, "english": "clean", "kind": "a"}]}
        self.assertEqual([x for x in P.check_unit(o, c) if x.startswith("second line:")], [])

    def test_slots(self):
        c = card([W(0, "na", "particle"), W(1, "udvijate")])
        o = out("does not shrink", [(0, "not", {}), (1, "does shrink", {"kind": "a"})])
        o["slotted"] = {"9.99": "{1:does} {0:not} {1:shrink}"}
        self.assertEqual(P.slot_errors(o, c), [])
        o["slotted"] = {"9.99": "does {0:not} shrink"}
        self.assertTrue(any("no slot" in e for e in P.slot_errors(o, c)))
        o["slotted"] = {"9.99": "{1:does} {0:not} {1:shrinks}"}
        self.assertTrue(any("not the line" in e for e in P.slot_errors(o, c)))
        del o["slotted"]
        self.assertTrue(P.slot_errors(o, c))

    def test_sheet_rows(self):
        rec = {"meaning": {"words": [{"locus": "1.1", "i": 0, "literal": "bright, clean"}]},
               "output": {"words": [{"locus": "1.1", "i": 0, "english": "pure", "kind": "a", "carried": False,
                                     "lost": "glow", "why": "w"},
                                    {"locus": "1.1", "i": 1, "english": "ahaṃkāra", "kind": "e"},
                                    {"locus": "1.1", "i": 2, "english": "x", "kind": "a"}],
                          "alternative": {"fork": "relation", "lines": {"1.1": "alt"}}}}
        rows = P.sheet_rows([rec], {"guṇa": [{"loci": ["14.5"], "english": "mode", "why": "w"}]})
        issues = [r["issue"] for r in rows]
        self.assertEqual(len(rows), 4)
        self.assertIn("loses: glow", issues[0])
        self.assertEqual(rows[0]["literal"], "bright, clean")
        self.assertEqual(issues[1], "Sanskrit kept")
        self.assertTrue(issues[2].startswith("second line"))
        self.assertEqual(issues[3], "consistency decision")

    def test_compound_members(self):
        comp = {"type": "ṣaṣṭhī-tatpuruṣa", "analysis": "", "members": [{"stem": "asmad", "class": "pronoun"},
                                                                          {"stem": "bhakta", "class": "content"}]}
        c = card([W(0, "madbhaktaḥ", compound=comp)])
        ok = out("my bhakta", [(0, "my bhakta", {"parts": [{"stem": "asmad", "english": "my"}, {"stem": "bhakta", "english": "bhakta"}]})])
        self.assertEqual(P.check_unit(ok, c), [])
        bad = out("a bhakta", [(0, "a bhakta", {"parts": [{"stem": "bhakta", "english": "bhakta"}]})])
        self.assertTrue(any("asmad" in x for x in P.check_unit(bad, c)))

    def test_member_fixed_rendering(self):
        comp = {"type": "dvandva", "members": [{"stem": "sukha", "class": "content"}, {"stem": "duḥkha", "class": "content", "FIXED": "pain"}]}
        c = card([W(0, "sukhaduḥkhe", compound=comp)])
        ok = out("pleasure and pain", [(0, "pleasure and pain", {"parts": [{"stem": "sukha", "english": "pleasure"}, {"stem": "duḥkha", "english": "pain"}]})])
        self.assertEqual(P.check_unit(ok, c), [])
        bad = out("pleasure and sorrow", [(0, "pleasure and sorrow", {"parts": [{"stem": "sukha", "english": "pleasure"}, {"stem": "duḥkha", "english": "sorrow"}]})])
        self.assertTrue(any("fixed rendering" in x for x in P.check_unit(bad, c)))

    def test_second_line_needs_fork(self):
        alt = {"fork": "x", "lines": {"9.99": "dear and"}}
        e = P.check_unit(out("and dear", [(0, "dear", {}), (1, "and", {})], alt), card(self.base))
        self.assertTrue(any("fork" in x for x in e), e)


class Trace(unittest.TestCase):
    def test_commentary_word_is_untraceable(self):
        c = card([W(0, "oṣadhīḥ", literal="plants, herbs", candidates=[{"word": "plants"}, {"word": "herbs"}])])
        self.assertEqual(P.check_unit(out("plants", [(0, "plants", {})]), c), [])
        e = P.check_unit(out("monocarpic plants", [(0, "monocarpic plants", {})]), c)
        self.assertTrue(any("monocarpic" in x for x in e), e)

    def test_seed_can_be_challenged(self):
        rows = [{"term": "seed-puruṣa.seed", "policy": "preserve", "english": [], "keep": "puruṣa", "forbidden": [], "seed": True}]
        c = card([W(0, "puruṣaḥ", standing=rows, literal="person, the one dwelling in the body")])
        self.assertTrue(P.check_unit(out("person", [(0, "person", {})]), c))
        self.assertEqual(P.check_unit(out("person", [(0, "person", {"challenge": "15.18 pun needs English"})]), c), [])


class LineRules(unittest.TestCase):
    def errs(self, line, iast=""):
        c = card([W(0, "x")]); c["verses"][0]["iast"] = iast
        return P.line_errors({"lines": {"9.99": line}, "words": []}, c)

    def test_question_needs_interrogative(self):
        self.assertTrue(self.errs("you are not able?", "na śaknoṣi"))
        self.assertEqual(self.errs("which of them are best?", "teṣāṃ ke yogavittamāḥ"), [])

    def test_one_dash(self):
        self.assertTrue(self.errs("a — b — c"))
        self.assertEqual(self.errs("a — b, c —"), [])

    def test_of_chain(self):
        self.assertTrue(self.errs("the relinquishment of the fruit of all acts of men"))
        self.assertEqual(self.errs("the relinquishment of action's fruit"), [])

    def test_hybrid_and_whatsoever(self):
        self.assertTrue(self.errs("the ocean of death-saṃsāra"))
        self.assertTrue(self.errs("content with whatsoever"))
        self.assertEqual(self.errs("content with anything whatsoever"), [])

    def test_real_words(self):
        self.assertTrue(P.attested("upbearer"))
        self.assertFalse(P.attested("blorfishness"))


class Consistency(unittest.TestCase):
    def test_conflicts_by_stem(self):
        by = {"bhakta": [{"english": "bhakta"}, {"english": "bhaktas"}], "śatru": [{"english": "foe"}, {"english": "enemy"}]}
        self.assertEqual(list(P.conflicts(by)), ["śatru"])

    def test_case_prepositions_are_not_a_different_rendering(self):
        self.assertTrue(P.same("than practice", "practice"))
        self.assertFalse(P.same("peepul", "peepal tree"))

    def test_same_root_may_share_english(self):
        by = {"śak": [{"english": "able", "root": "√śak"}], "śakta": [{"english": "able", "root": "√śak"}]}
        self.assertEqual(P.conflicts(by), {})

    def test_compound_member_is_checked(self):
        rec = {"unit": ["9.99"], "output": {"lines": {"9.99": "x"}, "words": [
            {"locus": "9.99", "i": 0, "english": "pleasure and misery", "parts": [{"stem": "sukha", "english": "pleasure"}, {"stem": "duḥkha", "english": "misery"}]},
            {"locus": "9.99", "i": 1, "english": "pain"}]},
            "card": card([W(0, "sukhaduḥkha", compound={"type": "dvandva", "members": [{"stem": "sukha", "class": "content"}, {"stem": "duḥkha", "class": "content"}]}),
                          W(1, "duḥkha")])}
        self.assertIn("duḥkha", P.conflicts(P.renderings([rec])))

    def test_member_and_compound_decided_together(self):
        by = {"veda": [{"english": "the Veda", "locus": "1"}, {"english": "Vedic scripture", "locus": "2", "of": "vedavid"}],
              "vedavid": [{"english": "knower of the Veda", "locus": "2"}, {"english": "Veda-knower", "locus": "3"}]}
        self.assertEqual(list(P.conflicts(by)), ["veda + vedavid"])

    def test_two_words_one_english(self):
        by = {"loka": [{"english": "world"}], "jagat": [{"english": "the world"}], "śatru": [{"english": "foe"}]}
        self.assertEqual(list(P.conflicts(by)), ["jagat + loka"])


if __name__ == "__main__":
    unittest.main()


class ConstructionFilters(unittest.TestCase):
    def test_ugly(self):
        self.assertTrue(P.ugly("bewildermentless"))
        self.assertTrue(P.ugly("decay unnot"))
        self.assertTrue(P.ugly("insensitivityless"))
        self.assertFalse(P.ugly("decayless"))
        self.assertFalse(P.ugly("knowledge-eyed"))

    def test_too_long(self):
        """More than three content-bearing words (its docstring): prepositions, articles and 'and' do not count."""
        self.assertTrue(P.too_long({"form": "mind and faculty of the sixth sense"}))       # mind faculty sixth sense
        self.assertFalse(P.too_long({"form": "with mind for faculty of sixth"}))           # mind faculty sixth
        self.assertFalse(P.too_long({"form": "free from pride and delusion"}))             # was 5 'words'
        self.assertFalse(P.too_long({"form": "steady of thought"}))
        self.assertTrue(P.too_long({"form": "not seeing the self within the body"}))      # negation carries content

    def test_loses_negation(self):
        sn = {"literal": "with the weapon of non-attachment", "members": [{"stem": "asaṅga"}, {"stem": "śastra"}]}
        self.assertTrue(P.loses_negation(sn, "attachment's weapon"))
        self.assertFalse(P.loses_negation(sn, "the weapon of nonattachment"))
        self.assertFalse(P.loses_negation({"literal": "conquered the fault of clinging"}, "clinging's fault conquered"))


class FormationComparison(unittest.TestCase):
    def test_fused_member_is_rendered(self):
        comp = {"type": "nañ-tatpuruṣa", "analysis": "", "members": [{"stem": "a", "class": "particle"},
                                                                   {"stem": "mūḍha", "class": "content"}]}
        c = card([W(0, "amūḍhāḥ", compound=comp)])
        e = P.check_unit(out("the undeluded", [(0, "the undeluded", {"kind": "a", "parts": [
            {"stem": "a", "english": "un-"}, {"stem": "mūḍha", "english": "deluded"}]})]), c)
        self.assertFalse([x for x in e if "is given as" in x], e)

    def test_long_phrase_must_answer_the_formation(self):
        c = card([W(0, "nirmānamohāḥ", constructions=[{"form": "unproud"}])])
        e = P.check_unit(out("whose pride and delusion have departed", [(0, "whose pride and delusion have departed",
                                                                         {"kind": "c"})]), c)
        self.assertTrue(any("the card offers" in x for x in e), e)
        e = P.check_unit(out("whose pride and delusion have departed", [(0, "whose pride and delusion have departed",
                                                                         {"kind": "c", "why": "'unproud' loses delusion"})]), c)
        self.assertFalse([x for x in e if "the card offers" in x], e)
        e = P.check_unit(out("unproud", [(0, "unproud", {"kind": "b"})]), c)
        self.assertFalse([x for x in e if "the card offers" in x], e)


class UncommonWords(unittest.TestCase):
    def test_kind_b_must_be_a_vetted_candidate(self):
        c = card([W(0, "oṣadhīḥ", candidates=[{"word": "herbs", "found_by": "meaning"}])])
        e = P.check_unit(out("monocarps", [(0, "monocarps", {"kind": "b"})]), c)
        self.assertTrue(any("uncommon word" in x for x in e), e)
        e = P.check_unit(out("herbs", [(0, "herbs", {"kind": "b"})]), c)
        self.assertFalse([x for x in e if "uncommon word" in x], e)


# ---------------------------------------------------------------- structural gaps (audit of ch15-v8, 2026-11-09)
HAVE_DATA = (P.ROOT / "internal/gita_pipeline/packets/analyses.sqlite").exists()


@unittest.skipUnless(HAVE_DATA, "analysis store not present")
class ChosenAnalysisGrammar(unittest.TestCase):
    """Gap 1: the grammar of the chosen analysis comes from the analysis store by analysis_id."""

    def test_sandhi_spelled_token_has_its_grammar_and_case_hint(self):
        # dvaṃdvair: no packet form is spelled so; the grammar was empty and 'from' (with vimukta) lost
        w = {"form": "dvaṃdvair", "analysis_id": "g-59530ce09a179c5f"}
        self.assertNotIn("dvaṃdvair", P.C.verse_packet("15.5")["forms"])
        self.assertEqual(P.gram_of("15.5", w), "tṛtīyā bahuvacana napuṃsakaliṅga")   # the parse's dvaṃdva (n.)
        self.assertIn("from", P.case_rule(P.gram_of("15.5", w), "vimukta"))

    def test_analysis_past_the_top_8(self):
        # aham's chosen analysis (asmad prathamā) is 7th of the form's 13 and not among the packet's top 8
        fa = P.C.verse_packet("15.15")["forms"]["aham"]
        self.assertNotIn("g-2562fa72a2fe5d0f", [a["id"] for a in fa["analyses"]])
        self.assertEqual(P.gram_of("15.15", {"form": "aham", "analysis_id": "g-2562fa72a2fe5d0f"}),
                         "prathamā ekavacana puṃliṅga")

    def test_gram_matches_the_packet_format_and_names_the_affix(self):
        g, affix = P.grammar_of("15.3", {"form": "upalabhyate", "analysis_id": "g-0646cd30b090d92f"})
        self.assertEqual(g, "laṭ prathama ekavacana ātmanepada karmaṇi")      # the packet's own gram string
        self.assertIsNone(affix)
        g, affix = P.grammar_of("15.4", {"form": "parimārgitavyam", "analysis_id": "g-2ea86116f766d81d"})
        self.assertEqual((g, affix), ("prathamā ekavacana napuṃsakaliṅga", "kṛt tavya"))

    def test_manual_gram_is_kept(self):
        w = {"form": "x", "analysis_id": None, "manual": {"gram": "avyaya + avyaya", "krt": {"name": "ktvā"}}}
        self.assertEqual(P.grammar_of("15.1", w), ("avyaya + avyaya", "kṛt ktvā"))


def _sandhi(i, form, padas, cls="content", stem=None):
    return {"i": i, "form": form, "analysis_id": None, "stem": stem or " + ".join(p.get("stem") or "?" for p in padas),
            "root": None, "upasargas": [], "word_class": cls, "compound": None, "members": None,
            "manual": {"kind": "sandhi", "padas": padas}, "relation": {"head": None, "role": "r"}}


@unittest.skipUnless(HAVE_DATA, "analysis store not present")
class SandhiPadas(unittest.TestCase):
    """Gap 2: every content pada of a sandhi-joined token is a unit of its own."""
    CONS = [{"locus": "15.3", "words": [
        _sandhi(3, "tathopalabhyate;", [
            {"pada": "tathā", "analysis_id": "g-d5c5109c8d4853a4", "stem": "tathā", "root": None, "word_class": "particle"},
            {"pada": "upalabhyate", "analysis_id": "g-0646cd30b090d92f", "stem": "labh", "root": "√labh",
             "upasargas": ["upa"], "word_class": "content"}], stem="labh")]},
        {"locus": "15.10", "words": [
            _sandhi(7, "nānupaśyanti", [
                {"pada": "na", "analysis_id": "g-4565ef25e94d819a", "stem": "na", "root": None, "word_class": "particle"},
                {"pada": "anupaśyanti", "analysis_id": "g-4b4cca197026a24d", "stem": "dṛś", "root": "√dṛś",
                 "word_class": "content"}], stem="dṛś")]},
        {"locus": "15.8", "words": [
            _sandhi(5, "utkrāmatīśvaraḥ", [
                {"pada": "utkrāmati", "analysis_id": "g-ead20d5b0ad79ec6", "stem": "kram", "root": "√kram",
                 "upasargas": ["ud"], "word_class": "content"},
                {"pada": "īśvaraḥ", "analysis_id": "g-63a0acc25ed24758", "stem": "īśvara", "root": "√īś",
                 "word_class": "content"}])]},
        {"locus": "15.20", "words": [
            _sandhi(5, "mayānagha", [
                {"pada": "mayā", "gram": "tṛtīyā ekavacana", "stem": "asmad", "root": None, "word_class": "pronoun"},
                {"pada": "anagha", "gram": "sambodhana ekavacana puṃliṅga", "stem": "anagha", "root": None,
                 "word_class": "content", "compound": {"type": "nañ-bahuvrīhi; 2.2.24 anekam anyapadārthe"},
                 "members": [{"stem": "nañ", "word_class": "particle"}, {"stem": "agha", "word_class": "content"}]}],
                cls="pronoun")]}]

    def test_each_pada_has_its_lemma_with_upasargas(self):
        pos, ents = P.lemma_map(self.CONS)
        self.assertEqual(pos[("15.3", 3)]["padas"], {"upalabhyate": "upalabh"})      # was the bare root labh
        self.assertEqual(ents["upalabh"]["upasargas"], ["upa"])
        self.assertEqual(pos[("15.10", 7)]["padas"], {"anupaśyanti": "anudṛś"})      # upasarga from the analysis
        self.assertEqual(pos[("15.8", 5)]["padas"], {"utkrāmati": "utkram", "īśvaraḥ": "īśvara"})  # both, not the last
        self.assertEqual(pos[("15.20", 5)]["pada_members"], {"anagha": ["agha"]})   # a pada's own compound members
        self.assertEqual(pos[("15.3", 3)]["word"], "upalabh")                          # main pada: the one with a root
        self.assertEqual(pos[("15.8", 5)]["word"], "īśvara")                           # two rooted: the last

    def test_unit_card_gives_every_content_pada_its_own_card(self):
        pos, ents = P.lemma_map(self.CONS)
        seen = []
        orig = P.sanskrit_at, P.member_at
        P.sanskrit_at = lambda e, loc, w: (seen.append((e["stem"], w.get("analysis_id"), tuple(w.get("upasargas") or ())))
                                           or {"lemma": e["stem"]}) if e else {}
        P.member_at = lambda e: {"lemma": e["stem"]} if e else {}
        try:
            card = P.unit_card(["15.3", "15.8", "15.20"], {c["locus"]: c for c in self.CONS}, pos, ents)
        finally:
            P.sanskrit_at, P.member_at = orig
        w3, w8, w20 = (v["words"][0] for v in card["verses"])
        self.assertEqual([(p["pada"], bool(p.get("sanskrit"))) for p in w3["padas"]], [("tathā", False), ("upalabhyate", True)])
        self.assertEqual(w3["padas"][1]["grammar"], "laṭ prathama ekavacana ātmanepada karmaṇi")
        self.assertEqual(w3["sanskrit"], {"lemma": "upalabh"})                     # the main pada's card
        self.assertIn(("upalabh", "g-0646cd30b090d92f", ("upa",)), seen)
        self.assertEqual([p.get("sanskrit") for p in w8["padas"]], [{"lemma": "utkram"}, {"lemma": "īśvara"}])
        self.assertEqual(w20["padas"][1]["member_sanskrit"], {"agha": {"lemma": "agha"}})
        self.assertEqual(w20["padas"][1]["compound"]["type"], "nañ-bahuvrīhi; 2.2.24 anekam anyapadārthe")
        self.assertEqual(w8["compound"]["type"], P.SANDHI_JOIN)
        self.assertEqual([m["stem"] for m in w8["compound"]["members"]], ["kram", "īśvara"])
        mv = P.meaning_view(card)["verses"][0]["words"][0]
        self.assertTrue(mv["padas"][1]["sanskrit_is_word"])                      # not repeated on the meaning card
        self.assertNotIn("sanskrit", mv["padas"][1])


class PadaSenses(unittest.TestCase):
    """Gap 2: the meaning output's members are aligned to the padas."""

    def test_alignment(self):
        def sn(*stems):
            return {"members": [{"stem": s, "senses": [{"words": s, "pos": "noun", "heads": [s]}]} for s in stems]}
        padas = [{"pada": "tathā", "stem": "tathā", "lemma": "tathā", "class": "particle"},
                 {"pada": "upalabhyate", "stem": "labh", "lemma": "upalabh", "upasargas": ["upa"], "class": "content"}]
        self.assertEqual([x.get("stem") for x in P.pada_senses(padas, sn("tathā", "upa-labh"))], ["tathā", "upa-labh"])
        padas = [{"pada": "manaḥṣaṣṭhāni", "stem": "manaḥṣaṣṭha", "lemma": "manaḥṣaṣṭha", "class": "content"},
                 {"pada": "indriyāṇi", "stem": "indriya", "lemma": "indriya", "class": "content"}]
        got = P.pada_senses(padas, sn("manas", "ṣaṣṭha", "indriya"))
        self.assertEqual([m["stem"] for m in got[0]["members"]], ["manas", "ṣaṣṭha"])   # the compound pada's members
        self.assertEqual(got[1]["stem"], "indriya")
        padas = [{"pada": "adhī", "stem": "adhi", "class": "particle"},
                 {"pada": "ātmanityāḥ", "stem": "adhyātmanitya", "lemma": "adhyātmanitya", "class": "content"}]
        got = P.pada_senses(padas, sn("adhi", "ātman", "nitya"))
        self.assertEqual([m["stem"] for m in got[1]["members"]], ["ātman", "nitya"])
        padas = [{"pada": "ca", "stem": "ca", "lemma": "ca", "class": "particle"},
                 {"pada": "oṣadhīḥ", "stem": "oṣadhi", "lemma": "oṣadhi", "class": "content"}]
        got = P.pada_senses(padas, {"senses": [{"words": "herbs", "pos": "noun"}], "remembered": ["herbs"]})
        self.assertEqual(got[0], {})                                                   # no members: the one content
        self.assertEqual(got[1]["remembered"], ["herbs"])                              # pada takes the token's sense

    def test_translate_card_gives_each_content_pada_candidates(self):
        w = {"i": 3, "form": "tathopalabhyate", "lemma": "upalabh", "class": "content", "root": "√labh",
             "compound": {"type": P.SANDHI_JOIN, "members": [{"stem": "tathā"}, {"stem": "labh"}]},
             "padas": [{"pada": "tathā", "stem": "tathā", "lemma": "tathā", "class": "particle"},
                       {"pada": "upalabhyate", "stem": "labh", "lemma": "upalabh", "class": "content", "root": "√labh",
                        "upasargas": ["upa"], "sanskrit": {"lemma": "upalabh"}}],
             "sanskrit": {"lemma": "upalabh"}}
        sn = {"literal": "is perceived thus", "members": [
            {"stem": "tathā", "senses": [{"words": "in that manner", "pos": "adverb", "heads": ["thus"]}]},
            {"stem": "upa-labh", "senses": [{"words": "is perceived", "pos": "verb", "heads": ["perceive"]}]}]}
        calls = []
        orig = P.select_words
        P.select_words = lambda s, root, k=6: calls.append((s["search"], root)) or [{"word": s["senses"][0]["heads"][0]}]
        try:
            card = P.translate_card({"verses": [{"locus": "15.3", "words": [w]}]}, {("15.3", 3): sn})
        finally:
            P.select_words = orig
        d = card["verses"][0]["words"][0]
        self.assertEqual(calls, [("is perceived", "√labh")])                         # the content pada only
        self.assertEqual(d["candidates"], [{"word": "perceive", "pada": "labh"}])     # marked with its part's stem
        self.assertEqual(d["padas"][1]["senses"][0]["words"], "is perceived")
        self.assertNotIn("sanskrit", d["padas"][1])
        self.assertNotIn("sanskrit", d)


class MemberRows(unittest.TestCase):
    """Gap 4 and gap 5: a member's row does not withhold the compound's candidates; it fixes that member's
    words in the constructions; the meaning step's parts of speech reach formations.py in its names."""
    W = {"i": 0, "form": "manuṣyaloke", "lemma": "manuṣyaloka", "class": "content", "root": None,
         "compound": {"type": "ṣaṣṭhī-tatpuruṣa (2.2.8 ṣaṣṭhī)", "members": [{"stem": "manuṣya"}, {"stem": "loka"}]},
         "standing": [{"term": "loka.world", "policy": "translate", "english": ["the world", "world", "the worlds", "people"],
                       "member": "loka"}]}
    SN = {"literal": "in the world of men", "senses": [{"words": "world of men", "pos": "noun", "heads": ["world"]}],
          "search": "world of men",
          "members": [{"stem": "manuṣya", "senses": [{"words": "human", "pos": "adjective", "heads": ["human"]}]},
                      {"stem": "loka", "senses": [{"words": "realm", "pos": "noun", "heads": ["realm"]}]},
                      {"stem": "eva", "senses": [{"words": "only", "pos": "adverb", "heads": ["only"]}]}]}

    def test_member_words(self):
        self.assertEqual(P.member_words(self.W), {"loka": ["world", "people"]})          # dictionary forms only
        verb_row = {"member": "kāma", "policy": "translate", "english": ["longs", "long for"]}
        self.assertEqual(P.member_words({"standing": [verb_row]}), {"kāma": ["longs"]})  # unless none is given

    def test_member_row_keeps_candidates_and_fixes_the_members_words(self):
        import formations as F
        got = {}
        orig = P.select_words, F.formations
        P.select_words = lambda s, root, k=6: [{"word": "mankind"}]
        F.formations = lambda ms, rel, k=6, **kw: got.setdefault("ms", ms) and []
        try:
            card = P.translate_card({"verses": [{"locus": "15.2", "words": [self.W]}]}, {("15.2", 0): self.SN})
        finally:
            P.select_words, F.formations = orig
        self.assertEqual(card["verses"][0]["words"][0]["candidates"], [{"word": "mankind"}])
        ms = {m["stem"]: m for m in got["ms"]}
        self.assertEqual(ms["loka"]["words"], ["world", "people"])                    # the member's standing English
        self.assertEqual(ms["manuṣya"]["pos"], "adj")                                 # 'adjective' -> 'adj'
        self.assertEqual(ms["eva"]["pos"], "adv")                                     # 'adverb' -> 'adv'

    def test_own_row_still_withholds(self):
        w = dict(self.W, standing=[{"term": "x.y", "policy": "preserve", "keep": "manuṣyaloka"}])
        card = P.translate_card({"verses": [{"locus": "15.2", "words": [w]}]}, {("15.2", 0): self.SN})
        self.assertNotIn("candidates", card["verses"][0]["words"][0])

    def test_hybrid_formations_are_dropped(self):
        self.assertTrue(P.hybrid("guṇa-born"))
        self.assertFalse(P.hybrid("knowledge-eyed"))


class ContentBearingClosedClass(unittest.TestCase):
    """Gap 11: adhas, tatas, sarva … carry content (a Sanskrit card and candidates); ca, eva, tad do not."""

    def test_classes(self):
        for lemma, cls in (("adhas", "particle"), ("tatas", "particle"), ("sarva", "pronoun"), ("māmaka", "pronoun"),
                           ("mattaḥ", "pronoun"), ("evam", "particle")):
            self.assertTrue(P.has_card(lemma, cls) and P.gets_candidates(lemma, cls), lemma)
        for lemma, cls in (("ca", "particle"), ("eva", "particle"), ("tad", "pronoun"), ("asmad", "pronoun")):
            self.assertFalse(P.has_card(lemma, cls) or P.gets_candidates(lemma, cls), lemma)
        self.assertTrue(P.gets_candidates("as", "copula") and not P.has_card("as", "copula"))  # as before

    def test_lemmas_include_them_and_their_members(self):
        import evidence as E
        cons = [{"locus": "15.1", "words": [
            {"i": 1, "form": "adhaḥśākham", "stem": "adhaḥśākha", "word_class": "content", "analysis_id": None, "manual": None,
             "members": [{"stem": "adhas", "word_class": "particle"}, {"stem": "śākhā", "word_class": "content"}]},
            {"i": 2, "form": "adhaś", "stem": "adhas", "word_class": "particle", "analysis_id": None, "manual": None},
            {"i": 3, "form": "ca", "stem": "ca", "word_class": "particle", "analysis_id": None, "manual": None}]}]
        lem = E.lemmas_from_construals(cons)
        self.assertIn("adhas", lem)
        self.assertNotIn("ca", lem)
        self.assertEqual(lem["adhas"]["places"], [{"locus": "15.1", "i": 1, "form": "adhaḥśākham", "member": True},
                                                  {"locus": "15.1", "i": 2, "form": "adhaś"}])
        pos, _ = P.lemma_map(cons)
        self.assertEqual((pos[("15.1", 1)]["word"], pos[("15.1", 1)]["members"]), ("adhaḥśākha", ["adhas", "śākhā"]))
        self.assertEqual((pos[("15.1", 2)]["word"], pos[("15.1", 2)]["members"]), ("adhas", []))  # its own place: a word

    def test_searched_as_the_open_class_it_works_as(self):
        sn = {"senses": [{"words": "all without exception", "pos": "pronoun"}, {"words": "x", "pos": "particle"}]}
        self.assertEqual([x["pos"] for x in P.open_senses(sn, "sarva")["senses"]], ["adjective", "adverb"])
        self.assertIs(P.open_senses(sn, "tad"), sn)

    def test_translate_card_gives_candidates(self):
        w = {"i": 2, "form": "adhaś", "lemma": "adhas", "class": "particle", "root": None}
        orig = P.select_words
        P.select_words = lambda s, root, k=6: [{"word": "below"}]
        try:
            card = P.translate_card({"verses": [{"locus": "15.2", "words": [w, dict(w, i=3, form="ca", lemma="ca")]}]},
                                    {("15.2", 2): {"senses": [{"words": "below"}]}, ("15.2", 3): {"senses": [{"words": "and"}]}})
        finally:
            P.select_words = orig
        a, b = card["verses"][0]["words"]
        self.assertEqual(a["candidates"], [{"word": "below"}])
        self.assertNotIn("candidates", b)


class ReviewLoop(unittest.TestCase):
    """Code settles second lines it can settle; a disputed literal goes back to step 1 once."""

    def setUp(self):
        from unittest import mock
        self.mock = mock

    def test_drop_alternative(self):
        out = {"lines": {"1.1": "A b, c.", "1.2": "d e f"},
               "alternative": {"lines": {"1.1": "a b c", "1.2": "d e g"}, "fork": "relation"}}
        got, dropped = P.drop_alternative(out, {})
        self.assertEqual(got["alternative"]["lines"], {"1.2": "d e g"})          # only the identical line goes
        self.assertEqual([d["locus"] for d in dropped], ["1.1"])
        self.assertEqual(dropped[0]["fork"], "relation")
        # a relation fork English shows by order and function words is a different reading (ch15-v9 15.6)
        mine = {"lines": {"15.6": "that is my supreme light, having reached which they do not turn back."},
                "alternative": {"lines": {"15.6": "that supreme light, having reached which they do not turn back, is mine."}}}
        self.assertEqual(P.drop_alternative(mine, {}), (mine, []))
        only = {"lines": {"1.1": "a b c"}, "alternative": {"lines": {"1.1": "a b c"}}}
        got, dropped = P.drop_alternative(only, {})
        self.assertNotIn("alternative", got)
        self.assertEqual(P.drop_alternative({"lines": {"1.1": "x"}}, {}), ({"lines": {"1.1": "x"}}, []))
        with self.mock.patch.object(P, "check_unit", return_value=["second line: 1.2: bad"]):
            got, dropped = P.drop_alternative(out, {}, final=True)
        self.assertNotIn("alternative", got)
        self.assertIn("second line: 1.2: bad", dropped[-1]["why"])
        with self.mock.patch.object(P, "check_unit", return_value=["1.1: a first-line error"]):
            got, _ = P.drop_alternative(out, {}, final=True)                    # first-line errors keep it
        self.assertIn("alternative", got)

    def _run(self, reviews, remean):
        answers = iter([{"lines": {"1.1": f"v{n}"}} for n in range(1, 10)])
        reviews = iter(reviews)
        cards = []

        def call(task, card, extra=""):
            cards.append((task, card.get("tag")))
            if task == "review":
                return next(reviews), {"task": task}
            return next(answers), {"task": task}
        rec = {"calls": [], "rounds": []}
        with self.mock.patch.object(P, "call", side_effect=call), \
                self.mock.patch.object(P, "check_unit", return_value=[]), \
                self.mock.patch.object(P, "measured", return_value={}), \
                self.mock.patch.object(P, "repeats", return_value={}):
            card = P._rounds(rec, {"tag": "old"}, {}, {}, {"lines": {"1.1": "v0"}}, remean=remean)
        return rec, cards, card

    def test_sense_finding_goes_back_to_step_one_once(self):
        sense = {"severity": "S2", "kind": "sense", "locus": "1.1", "quote": "x", "says": "Amarakośa: y", "fix": "y"}
        seen = []

        def remean(fs):
            seen.append(fs)
            return {"tag": "new"}, {}, {}
        rec, cards, card = self._run([{"findings": [sense]}, {"findings": [sense]}, {"findings": []}], remean)
        self.assertEqual(len(seen), 1)                                   # once per unit
        self.assertEqual(cards[1], ("translate", "new"))                 # the revision sees the new literal
        self.assertEqual(card, {"tag": "new"})                           # and the record keeps that card

    def test_declined_remean_keeps_the_card(self):
        sense = {"severity": "S1", "kind": "sense", "locus": "1.1", "quote": "x", "says": "s", "fix": "f"}
        rec, cards, card = self._run([{"findings": [sense]}, {"findings": []}], lambda fs: None)
        self.assertEqual(card, {"tag": "old"})
        self.assertEqual(cards[1], ("translate", "old"))

    def test_no_remean_for_other_kinds(self):
        line = {"severity": "S2", "kind": "line", "locus": "1.1", "quote": "x", "says": "s", "fix": "f"}
        called = []
        self._run([{"findings": [line]}, {"findings": []}], lambda fs: called.append(fs))
        self.assertEqual(called, [])
