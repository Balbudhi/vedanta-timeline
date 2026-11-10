"""The M1–M5 Sanskrit card (sanskrit_card.py), the affix-meaning table, the grammar-first parse input
(compile.construe_input) and the step-1 checks (pipeline.meaning_errors, accepted_construals).
Facts are read from the sources, not from the code under test."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import compile as C  # noqa: E402
import evidence as E  # noqa: E402
import pipeline as P  # noqa: E402
import sanskrit_card as S  # noqa: E402

PACKETS = E.PACKETS
HAVE_DATA = (PACKETS / "analyses.sqlite").exists()
ASHTADHYAYI = E.PRAKRIYA / "sources/primary/panini/ashtadhyayi/ashtadhyayi_collated_clean.txt"


class AffixTable(unittest.TestCase):
    def test_every_citation_is_the_cited_sutra(self):
        """Each row's `check` token occurs in the clean text of the sūtra it cites."""
        t = json.loads((HERE / "affix_meanings.json").read_text(encoding="utf-8"))
        for sec, rows in t.items():
            if sec == "about":
                continue
            for name, cits in rows.items():
                self.assertTrue(cits, f"{sec}.{name} has no citation")
                for c in cits:
                    text = E.L.sutra_lookup(c["sutra"])["ashtadhyayi_text"]
                    self.assertIn(c["check"], text, f"{sec}.{name}: {c['sutra']} is {text!r}")

    def test_known_meanings(self):
        """kta is past (3.2.102 niṣṭhā); laṭ present (3.2.123); dvitīyā karman (2.3.2)."""
        a = {"krt": {"name": "kta"}, "lakara": None, "vibhakti": "prathamā"}
        got = {x["affix"]: [s["sutra"] for s in x["sutras"]] for x in S.affix_meanings(a, None)}
        self.assertIn("3.2.102", got["kta"])
        self.assertIn("2.3.46", got["prathamā"])
        got = {x["affix"]: [s["sutra"] for s in x["sutras"]] for x in S.affix_meanings(None, "laṭ prathama bahuvacana parasmaipada")}
        self.assertEqual(got["laṭ"], ["3.2.123"])
        self.assertIn("kartari", got)
        got = {x["affix"] for x in S.affix_meanings(None, "dvitīyā ekavacana napuṃsakaliṅga")}
        self.assertEqual(got, {"dvitīyā"})

    def test_unknown_affix_is_visible(self):
        got = S.affix_meanings({"krt": {"name": "nosuch"}}, None)
        self.assertEqual(got, [{"affix": "nosuch", "kind": "kṛt", "sutras": []}])


class Derivation(unittest.TestCase):
    def test_pratyaya_steps_only(self):
        d = {"matches": True, "form_derived": "bhaktaḥ", "steps": [
            {"sutra": "1.3.1", "result": "bhajam̐"}, {"sutra": "3.2.102", "result": "bhaj + kta"},
            {"sutra": "1.3.8", "result": "bhaj + ta"}, {"sutra": "4.1.2", "result": "bhaj + ta + su"},
            {"sutra": "4.1.2", "result": "bhaj + ta + su"}]}
        self.assertEqual(S._derivation(d), ["3.2.102: bhaj + kta", "4.1.2: bhaj + ta + su", "→ bhaktaḥ"])

    def test_failed_derivation_is_not_shown(self):
        self.assertEqual(S._derivation({"matches": False, "steps": [{"sutra": "3.2.102", "result": "x"}]}), [])


@unittest.skipUnless(HAVE_DATA, "pipeline packets not present")
class ParseInput(unittest.TestCase):
    def test_every_token_has_candidates(self):
        """Candidates are found through the pada forms (bori_token), not the sandhi surface:
        12.2 'parayopetās' is parayā + upetāḥ, 'mano' is manaḥ."""
        inp = C.construe_input("12.2")
        by = {w["form"]: w for w in inp["words"]}
        self.assertEqual(by["parayopetās"]["padas"], ["parayā", "upetāḥ"])
        self.assertTrue({c["pada"] for c in by["parayopetās"]["candidates"]} == {"parayā", "upetāḥ"})
        self.assertTrue(by["mano"]["candidates"])
        self.assertTrue(all(w["candidates"] for w in inp["words"]))

    def test_grammar_first_commentaries_last(self):
        inp = C.construe_input("15.1")
        self.assertEqual(list(inp)[-1], "commentaries_last")
        self.assertNotIn("commentaries", inp)
        for w in inp["words"]:
            for c in w["candidates"]:
                self.assertNotIn("agrees_with_gloss", c)
        self.assertTrue(any(c.get("derivation") for w in inp["words"] for c in w["candidates"]))


@unittest.skipUnless(HAVE_DATA and (P.RUNS / "ch15-heldout/construe").is_dir(), "ch15 run not present")
class Card(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cons, _ = P.accepted_construals("ch15-heldout")
        cls.pos, cls.ents = P.lemma_map(cons)
        cls.words = {(c["locus"], w["i"]): w for c in cons for w in c["words"]}

    def card(self, locus, i):
        lemma = self.pos[(locus, i)]["word"] or self.words[(locus, i)]["stem"]
        return self.ents[lemma], S.word_card(self.ents[lemma], locus, self.words[(locus, i)])

    def test_order_and_sources(self):
        e, c = self.card("15.1", 2)  # aśvatthaṃ
        self.assertEqual([k for k in c if k.startswith("M")],
                         ["M1_decode", "M2_morphemes", "M3_lexical_texts", "M4_usage", "M5_commentaries_last"])
        self.assertEqual(set(c["sources"]), set(S.SOURCES))
        self.assertTrue(c["sources"]["Mahābhārata usage"].startswith(("shown", "no whole-word", "not in the library",
                                                                     "paradigm not generated")))
        self.assertEqual(S.audit(e, c), [])

    def test_every_dhatuvrtti_that_treats_the_root_is_heard(self):
        """√sthā is in the Mādhavīya, Kṣīrataraṅgiṇī and Dhātupradīpa."""
        _, c = self.card("15.1", 2)
        works = {v["work"].split(" ")[0] for v in c["M2_morphemes"]["dhatuvrtti"]}
        self.assertTrue({"Mādhavīya", "Kṣīrataraṅgiṇī", "Dhātupradīpa"} <= works, works)

    def test_lexical_texts_and_no_english_dictionary(self):
        _, c = self.card("15.1", 2)
        works = {x["work"] for sec in c["M3_lexical_texts"].values() for x in sec}
        self.assertTrue({"Śabdakalpadruma", "Vācaspatya"} <= works)
        text = json.dumps(c, ensure_ascii=False)
        for forbidden in ("mw.json", "ap90", "pw.json", "site_renderings", "english"):
            self.assertNotIn(forbidden, text)

    def test_commentaries_are_this_verse_only(self):
        _, c = self.card("15.1", 2)
        self.assertTrue(c["M5_commentaries_last"])
        self.assertTrue(all("aśvattha" in x for x in c["M5_commentaries_last"]))

    def test_manual_analysis_resolved_to_packet_derivation(self):
        _, c = self.card("15.1", 2)
        self.assertIn("4.1.2: aśvattha + am", c["M1_decode"]["derivation"])

    def test_audit_catches_a_dropped_kosha(self):
        e, c = self.card("15.1", 2)
        c = json.loads(json.dumps(c))
        c["M3_lexical_texts"]["koshas"] = []
        self.assertTrue(any("Vaijayantī" in x for x in S.audit(e, c)))


HAVE_LIBRARY = E.M.INDEX_DB.exists() and (E.L.KOSHA_DIR / "vcp.json").exists()
GO = {"stem": "go", "root": None, "upasargas": [], "verbal": False}


@unittest.skipUnless(HAVE_LIBRARY, "kit index or Cologne SKD/VCP not present")
class Senses(unittest.TestCase):
    """Short lemmas and polysemy (plan §7.1 T3). Expected readings are taken from the source texts:
    VCP गो numbers 22 senses, the 14th 'भुवि स्त्री'; SKD गौः [गो] (स्त्री) lists 'भूः' and 'माता';
    Nirukta 4.1 'गौरिति पृथिव्या नामधेयम्'; Nighaṇṭu 1.1 opens the earth names with 'गौः';
    Amara 3.3.376 is go's nānārtha verse ('… दिङ्नेत्रघृणिभूजले … गौर्')."""

    @classmethod
    def setUpClass(cls):
        cls.m3, cls.st = S.lexical(GO)
        cls.card = {"M3_lexical_texts": cls.m3, "sources": {s: "x" for s in S.SOURCES} | cls.st}

    def test_citation_forms(self):
        self.assertEqual(E.nominatives("go"), ["gOH"])
        self.assertEqual(E.citation_forms("go", "kosha"), ["gOH", "gAvaH"])
        self.assertEqual(set(E.citation_forms("go", "nirukta")), {"gOH", "gAvaH", "gAm", "gavAm", "gOriti"})
        self.assertIn("vAk", E.nominatives("vāc"))
        self.assertIn("AtmA", E.nominatives("ātman"))
        self.assertIn("candramAH", E.nominatives("candramas"))

    def test_short_lemma_gets_its_kosha_entries(self):
        """go (key 'go' alone found no Amarakośa, Nighaṇṭu or SKD entry) is found through gauḥ / gaur."""
        amara = [h[2]["label"] for h in E._exact_hits("go", "kosha", "amarakosha")]
        self.assertTrue(any(l.startswith("Amara 3.3.376") for l in amara), amara)
        nigh = [h[2]["label"] for h in E._exact_hits("go", "nirukta", "nighantu")]
        self.assertTrue({"Nighaṇṭu 1.1", "Nighaṇṭu 1.5", "Nighaṇṭu 2.11"} <= set(nigh), nigh)  # gauḥ, gāvaḥ, gavām
        self.assertIn("गौः", E.headwords(GO))
        self.assertIn("आत्मा", E.headwords({"stem": "ātman"}))                                   # SKD आत्मा, [न्]
        self.assertTrue(self.st["Amarakośa"].startswith("shown"))
        self.assertTrue(self.st["Śabdakalpadruma"].startswith("shown 4"))                      # four गौः records

    def test_short_key_is_whole_token_only(self):
        """A 2-letter key never matches inside a longer token (dhī is not in dīrgha)."""
        for h in E._exact_hits("dhī", "kosha"):
            self.assertIn(h[3], {E.M.fold(t) for t in h[2]["slp"].split()})

    def test_gam_has_the_earth_sense_from_several_texts(self):
        """15.13 gām: the earth sense reaches the card from at least two texts."""
        m3 = self.m3
        nir = {x["where"]: x["text"] for x in m3["nirukta_nighantu"]}
        dic = {x["where"]: x["text"] for x in m3["dictionaries"]}
        amara = [x for x in m3["koshas"] if x["work"] == "Amarakośa"]
        earth = {"Nirukta": "gauriti pṛthivyā nāmadheyam" in nir.get("Nirukta 4.1", ""),
                 "Nighaṇṭu": nir.get("Nighaṇṭu 1.1", "").startswith("gauḥ"),
                 "Amarakośa": any("bhūjale" in x["text"] for x in amara),
                 "Vācaspatya": "14 bhuvi" in dic.get("vcp#17984", ""),
                 "Śabdakalpadruma": "bhūḥ" in dic.get("skd#11493", "")}
        self.assertGreaterEqual(sum(earth.values()), 2, earth)
        self.assertEqual(S.sense_errors(GO, self.card), [])

    def test_vcp_sense_list_extracted_not_cut(self):
        raw = next(e for e in E.L.kosha_lookup("गो", ["vcp"]) if e["headword"] == "गो")["text"]
        self.assertNotIn("14 bhuvi", E.kosha_text(raw, 640))                  # the old card: first 640 characters
        t = E.kosha_senses(raw, "vcp", 1500)
        self.assertEqual([n for n, _, _ in E.sense_numbers(E.iast(E._strip_quotes(raw)))], list(range(1, 23)))
        for n, sense in ((2, "raśmau"), (5, "svarge"), (13, "vāci"), (14, "bhuvi"), (22, "indriye")):
            self.assertIn(f"{n} {sense}", t)
        self.assertFalse(t.endswith("…"))
        self.assertLess(len(t), 900)                                         # quotations and explanations dropped

    def test_unclosed_quotation_does_not_swallow_senses(self):
        """VCP गो has a quotation without its closing mark; senses 2–8 used to vanish with it."""
        raw = next(e for e in E.L.kosha_lookup("गो", ["vcp"]) if e["headword"] == "गो")["text"]
        self.assertIn("raśmau", E.kosha_text(raw, 6000))

    def test_skd_senses_survive_an_unclosed_example_group(self):
        """SKD गौः (स्त्री): '(यथा, रघुः … “…” * ॥' has no ')'; the senses after it stay."""
        raw = next(e for e in E.L.kosha_lookup("गौः", ["skd"]) if e["locus"].endswith("#11493"))["text"]
        t = E.skd_senses(raw)
        for sense in ("cakṣuḥ", "bhūḥ", "jale", "mātā", "iti medinī"):
            self.assertIn(sense, t)
        self.assertNotIn("dudoha", t)                                           # the Raghuvaṃśa quotation

    def test_nanartha_verse_shown_beside_other_amara_hits(self):
        amara = [x["where"] for x in self.m3["koshas"] if x["work"] == "Amarakośa"]
        self.assertTrue(any(w.startswith("Amara 3.3.376") for w in amara), amara)

    def test_audit_reports_a_missing_sense_list(self):
        card = json.loads(json.dumps(self.card))
        card["M3_lexical_texts"]["koshas"] = [x for x in card["M3_lexical_texts"]["koshas"]
                                              if not x["where"].startswith("Amara 3.3.376")]
        for x in card["M3_lexical_texts"]["dictionaries"]:
            if x["where"] == "vcp#17984":
                x["text"] = E._cut(x["text"], 300)
        errs = S.sense_errors(GO, card)
        self.assertTrue(any("nānārtha verse Amara 3.3.376" in e for e in errs), errs)
        self.assertTrue(any("vcp#17984 senses" in e and "22]" in e for e in errs), errs)
        card["M3_lexical_texts"]["dictionaries"] = [x for x in card["M3_lexical_texts"]["dictionaries"]
                                                    if x["where"] != "skd#11493"]
        self.assertTrue(any("skd#11493 not on the card" in e for e in S.sense_errors(GO, card)))


class MeaningChecks(unittest.TestCase):
    CARD = {"verses": [{"locus": "1.1", "words": [
        {"i": 0, "form": "x", "class": "content", "sanskrit": {"M2_morphemes": {"root": ["ṣṭhā: gatinivṛttau"]},
                                                              "M3_lexical_texts": {}}},
        {"i": 1, "form": "ca", "class": "particle"}]}]}

    VERSES = [{"locus": "1.1", "sense": "He stands.", "karaka_summary": "He is the agent of standing.",
               "verbal_modality": "present, active, third person singular"}]

    def test_missing_literal(self):
        self.assertEqual(P.meaning_errors({"verses": self.VERSES, "words": []}, self.CARD),
                         ["1.1 word 0 (x): no literal meaning"])

    def test_verse_fields_required_and_public(self):
        e = P.meaning_errors({"words": []}, self.CARD)
        self.assertTrue({"1.1: no verse sense", "1.1: no verse karaka_summary", "1.1: no verse verbal_modality"} <= set(e))
        v = [{**self.VERSES[0], "sense": "As the CARD says, he stands."}]
        self.assertTrue(any("public text" in x for x in P.meaning_errors({"verses": v, "words": []}, self.CARD)))

    def test_public_text_in_literal(self):
        m = {"verses": self.VERSES, "words": [{"locus": "1.1", "i": 0, "literal": "standing (relation fork)",
                                               "grounds": ["DP 01.1077"]}]}
        self.assertTrue(any("fork" in x for x in P.meaning_errors(m, self.CARD)))

    def test_commentary_only_grounds(self):
        m = {"verses": self.VERSES, "words": [{"locus": "1.1", "i": 0, "literal": "standing", "grounds": ["Śaṅkara"]}]}
        self.assertTrue(P.meaning_errors(m, self.CARD))
        m["words"][0]["grounds"] = ["DP 01.1077 gatinivṛttau", "Śaṅkara"]
        self.assertEqual(P.meaning_errors(m, self.CARD), [])

    def test_unresolved_is_allowed(self):
        m = {"verses": self.VERSES, "words": [{"locus": "1.1", "i": 0, "literal": "unresolved"}]}
        self.assertEqual(P.meaning_errors(m, self.CARD), [])

    def test_meaning_view_is_sanskrit_only(self):
        card = {"verses": [{"locus": "1.1", "words": [{"i": 0, "standing": [{"english": ["x"]}], "english_case": "'from'",
                                                       "grammar": "g"}]}]}
        self.assertEqual(P.meaning_view(card)["verses"][0]["words"][0], {"i": 0, "grammar": "g"})


if __name__ == "__main__":
    unittest.main()
