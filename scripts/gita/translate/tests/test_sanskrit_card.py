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

    def test_affixes_seen_in_chapters_12_and_15_have_rows(self):
        """gha (loka, pada), varac (īśvara), manin (dhāman): the engine's chosen analyses; asun, ghinuṇ, ha,
        taddhita ac: the parses' manual records."""
        for table, name in (("krt", "gha"), ("krt", "varac"), ("krt", "manin"), ("krt", "asun"), ("krt", "ghinuṇ"),
                            ("krt", "uṇ"), ("taddhita", "ac"), ("taddhita", "ha")):
            self.assertTrue(S.AFFIXES[table].get(name), f"{table}.{name}")

    def test_manual_analysis_affixes(self):
        """A manual analysis: the kṛt from the record's field, the case after ';' (utkrāmantaṃ), the affixes
        named in the gram (pari + mṛg + ṇic + tavya), a taddhita given as {name} (cottamaḥ)."""
        got = {x["affix"]: x["kind"] for x in S.affix_meanings(None, "laṭ kartari śatṛ; dvitīyā ekavacana puṃliṅga",
                                                                {"krt": "śatṛ"}, True)}
        self.assertEqual(got, {"śatṛ": "kṛt", "laṭ": "lakāra", "kartari": "prayoga", "dvitīyā": "vibhakti"})
        got = {x["affix"]: x["kind"] for x in S.affix_meanings(
            None, "prathamā ekavacana napuṃsakaliṅga; pari + mṛg + ṇic + tavya", {"krt": {"name": "tavya"}}, True)}
        self.assertEqual(got, {"ṇic": "sanādi", "tavya": "kṛt", "prathamā": "vibhakti"})
        got = {x["affix"]: x["kind"] for x in S.affix_meanings(None, "prathamā ekavacana puṃliṅga; ud + tamap",
                                                                {"taddhita": {"name": "tamap", "base": "ud"}})}
        self.assertEqual(got, {"tamap": "taddhita", "prathamā": "vibhakti"})
        got = {x["affix"]: x["kind"] for x in S.affix_meanings(None, "dvitīyā ekavacana puṃliṅga; ādi + yat", {})}
        self.assertEqual(got["yat"], "taddhita")                         # no root: the taddhita yat
        got = {x["affix"]: [s["sutra"] for s in x["sutras"]] for x in S.affix_meanings(
            None, "ktvānta", {"krt": "uttarapade tyaj + ghañ"}, True)}
        self.assertIn("3.3.18", got["ghañ"])

    def test_kashika_gloss(self):
        """The Kāśikā's paraphrase sentence: 3.2.102 'sa niṣṭhāsaṃjñakaḥ pratyayo bhūte bhavati'; 3.3.118 opens
        with the anuvṛtti note 'karaṇādhikaraṇayor ity eva', kept before the paraphrase."""
        k = S.kashika_gloss("3.2.102")
        self.assertIn("bhūte bhavati", k)
        k = S.kashika_gloss("3.3.118")
        self.assertTrue(k.startswith("karaṇādhikaraṇayorityeva"), k)
        self.assertIn("ghaḥ pratyayo bhavati", k)
        self.assertLessEqual(len(S.kashika_gloss("3.3.1")), S.CAP["kashika"] + 1)
        row = S._meanings("krt", "kta")[0]
        self.assertEqual(set(row), {"sutra", "text", "artha", "kashika"})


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


@unittest.skipUnless(HAVE_LIBRARY, "kit index or Cologne SKD/VCP not present")
class InflectedEntries(unittest.TestCase):
    """GAP 7 of the 2026-11-09 audit. Expected entries read from the texts: Amarakośa 2.4.20 heads
    aśvattha's synonyms 'aśvatthe' (locative); Halāyudha 180 '… budhair oṣadhayaḥ smṛtāḥ'; Halāyudha 723
    '… dyumnam ojaḥ …'."""

    def test_declension(self):
        """Case forms by stem type, checked against the grammar: aśvatthe, ātmanā, rājñā, karmaṇā, kartṝṇām,
        kurvantaḥ (no ṇatva before t), bhagavān, śreyān, oṣadhayaḥ, vāci; a monosyllabic vowel stem is left
        to its citation forms."""
        forms = {s: set(E.declension(s)) for s in ("aśvattha", "ātman", "rājan", "karman", "kartṛ", "kurvat",
                                                   "bhagavat", "śreyas", "oṣadhi", "vāc", "go")}
        for s, f in (("aśvattha", "aSvatTe"), ("ātman", "AtmanA"), ("rājan", "rAjYA"), ("karman", "karmaRA"),
                     ("kartṛ", "kartFRAm"), ("kurvat", "kurvantaH"), ("bhagavat", "BagavAn"), ("śreyas", "SreyAn"),
                     ("oṣadhi", "ozaDayaH"), ("vāc", "vAci")):
            self.assertIn(f, forms[s], s)
        self.assertNotIn("kurvaRtaH", forms["kurvat"])
        self.assertEqual(forms["go"], set())

    def test_oblique_whole_token_is_an_entry(self):
        hits = E._exact_hits("aśvattha", "kosha", "amarakosha", inflected=True)
        self.assertTrue(any(h[1] == "=infl" and h[3] == "aSvatTe" and "2.4.139" in h[2]["label"] for h in hits), hits)
        self.assertEqual(E._exact_hits("aśvattha", "kosha", "amarakosha"), [])      # the old rule found none

    def test_joined_end_is_an_entry_per_work(self):
        hal = E._exact_hits("oṣadhi", "kosha", "halayudha", inflected=True)
        self.assertTrue(any(h[1] == "joined-end" and "v.180" in h[2]["label"] for h in hal), hal)
        hal = E._exact_hits("ojas", "kosha", "halayudha", inflected=True)
        self.assertTrue(any(h[1] == "joined-end" and "v.723" in h[2]["label"] for h in hal), hal)
        amara = E._exact_hits("ojas", "kosha", "amarakosha", inflected=True)
        self.assertEqual(amara[0][1], "=")                                           # the whole token first
        self.assertFalse(any("kAmbojAH" in h[2]["slp"] and h[1] == "joined-end" for h in amara))

    def test_join_boundary(self):
        """Only a sound a separate word ends in joins two words; a compound's member does not."""
        for prefix, rest, ok in (("dyumnam", "ojaH", True), ("nABer", "UrDvam", True), ("kInAd", "UrDvam", True),
                                 ("buDEr", "ozaDayaH", True), ("kAmb", "ojAH", False), ("sar", "ojam", False),
                                 ("pakza", "mUlam", False), ("satrARy", "UrDvam", False),
                                 # an upasarga (or one with the next word's first consonant) is not a word:
                                 # upagūhanam, nigūhanam (√guh) and samūhanam are derivatives, not ūhana joined
                                 ("upag", "Uhanam", False), ("nig", "Uhanam", False), ("sam", "Uhanam", False),
                                 ("pratyud", "Uhanam", False)):
            self.assertEqual(E._end_joined_ok(prefix, rest), ok, (prefix, rest))

    def test_homograph_forms_are_not_keys(self):
        """kṛte is an SKD/VCP headword (and kṛta's form): never an entry for kṛt; two-letter keys never."""
        self.assertNotIn("kfte", E.inflected_keys("kṛt"))
        self.assertTrue(all(len(k) >= 4 for k in E.inflected_keys("hṛd")))

    def test_card_shows_the_audit_entries_and_the_audit_checks_them(self):
        m3, st = S.lexical({"stem": "aśvattha", "root": None, "upasargas": [], "verbal": False})
        self.assertTrue(any(x["work"] == "Amarakośa" and "aśvatthe" in x["text"] for x in m3["koshas"]))
        m3, st = S.lexical({"stem": "ojas", "root": None, "upasargas": [], "verbal": False})
        self.assertTrue(any(x["work"] == "Halāyudha" and "dyumnamojaḥ" in x["text"] for x in m3["koshas"]))
        self.assertIn("amarakosha", S._entry_works("aśvattha"))

    def test_skd_etymology_kept(self):
        """SKD अश्वत्थः: '(… श्वोऽपि स्थास्यतीति विश्वासानर्हत्वाच्च मायामयः संसारवृक्षः …)', the reading the verse turns on."""
        raw = next(e for e in E.L.kosha_lookup("अश्वत्थः", ["skd"]))["text"]
        et = E.skd_etymology(raw)
        self.assertIn("śvo'pi sthāsyatīti viśvāsānarhatvācca māyāmayaḥ saṃsāravṛkṣaḥ", et)
        self.assertLessEqual(len(et), E.CAPS["etym"] + 1)
        t = E.kosha_senses(raw, "skd", 1500)
        self.assertTrue(t.startswith("aśvatthaḥ, puṃ, (aśvatthaṃ"), t[:60])
        self.assertIn("ityamaraḥ", t)                                              # the senses still follow
        self.assertIsNone(E.skd_etymology("गौः, स्त्री, (स्त्री) भूः ।"))              # a bare gender mark is not one


@unittest.skipUnless(HAVE_LIBRARY, "kit index or Cologne SKD/VCP not present")
class DerivedWords(unittest.TestCase):
    """GAP 10: a derived word without entries is looked up through its base and root."""

    def test_bases(self):
        self.assertEqual(S.bases({"stem": "vimūḍha", "root": "√muh", "upasargas": ["vi"]})[:1], ["mūḍha"])
        self.assertEqual(S.bases({"stem": "sampratiṣṭhā", "root": "√sthā", "upasargas": ["sam", "prati"]})[:1],
                         ["pratiṣṭhā"])
        # the sibling action noun keeps the upasarga (apa + √ūh: apohana, apoha) and comes before a peeled base
        b = S.bases({"stem": "apohana", "root": "√ūh", "upasargas": ["apa"]})
        self.assertEqual(b[0], "apoha")
        self.assertIn("ūhana", b)
        self.assertEqual(S.bases({"stem": "samāyukta", "root": "√yuj", "upasargas": ["sam", "ā"]}), ["āyukta", "yukta"])
        self.assertEqual(S.bases({"stem": "guhyatama", "root": "√guh"}, {"taddhita": {"name": "tamap", "base": "guhya"}}),
                         ["guhya"])

    def test_sibling_action_noun(self):
        """apohana has no entry; the Vācaspatya's apoha (apa + √ūh) gives tyāga, and no word merely ending in
        -ūhana (upagūhana, nigūhana from √guh) is shown."""
        m3, st = S.lexical({"stem": "apohana", "root": "√ūh", "upasargas": ["apa"], "verbal": False, "kinds": []})
        vcp = [x for x in m3["dictionaries"] if x["work"] == "Vācaspatya"]
        self.assertTrue(vcp and vcp[0].get("via") == "via the base apoha" and "tyāge" in vcp[0]["text"], vcp)
        self.assertFalse(any("gūhana" in x["text"] for x in m3.get("koshas", [])), m3.get("koshas"))

    def test_via_the_base_and_the_root(self):
        m3, st = S.lexical({"stem": "vimūḍha", "root": "√muh", "upasargas": ["vi"], "verbal": False, "kinds": []})
        self.assertTrue(all(x.get("via") == "via the base mūḍha" for x in m3["dictionaries"]))
        self.assertTrue(any(x["work"] == "Ākhyātacandrikā" and x["where"] == "via the root" for x in m3["koshas"]))
        self.assertIn("via the base mūḍha", st["Vācaspatya"])

    def test_lyap_form_reads_its_roots_paragraph(self):
        """adhiṣṭhāya (ktvā → lyap): VCP ष्ठा '… । अधि + आधारतयावस्थितौ अक० ।'."""
        m3, st = S.lexical({"stem": "adhiṣṭhāya", "root": "√sthā", "upasargas": ["adhi"], "verbal": False,
                            "kinds": ["kṛdanta", "ktvā"]})
        self.assertTrue(any(x["work"] == "Vācaspatya" and x["text"].startswith("adhi + ādhāratayāvasthitau")
                            for x in m3["dictionaries"]), m3.get("dictionaries"))
        self.assertTrue(st["Amarakośa"].startswith("not applicable"))


class Unadi(unittest.TestCase):
    """Uṇādi 1.1 kṛvāpājimisvadisādhyaśūbhya uṇ ('vātīti vāyuḥ'), 4.191 ubjer bale balopaś ca ('ojaḥ'),
    1.137 … man ('somaḥ'); 3.9's '। गुणः ।' names an operation, not a word; sūrya is Aṣṭādhyāyī 3.1.114."""

    @unittest.skipUnless(S.UNADI.exists(), "Uṇādisūtra not in the library")
    def test_named_by_the_vrtti(self):
        self.assertTrue(S.unadi("vāyu")[0]["sutra"].startswith("Uṇādi 1.1 "))
        self.assertTrue(S.unadi("ojas")[0]["sutra"].startswith("Uṇādi 4.191 "))
        self.assertTrue(S.unadi("soma")[0]["sutra"].startswith("Uṇādi 1.137 "))
        self.assertEqual(S.unadi("guṇa"), ())
        self.assertEqual(S.unadi("sūrya"), ())

    @unittest.skipUnless(S.UNADI.exists(), "Uṇādisūtra not in the library")
    def test_only_for_words_the_astadhyayi_does_not_derive(self):
        e = {"stem": "tejas", "verbal": False}
        rows, st = S._unadi_for(e, {}, [{"affix": "asun", "kind": "kṛt", "sutras": []}])
        self.assertTrue(rows and rows[0]["sutra"].startswith("Uṇādi 4.188 "))       # sarvadhātubhyo 'sun
        rows, st = S._unadi_for(e, {}, [{"affix": "kta", "kind": "kṛt", "sutras": []}])
        self.assertEqual((rows, st), ([], "not applicable (derived by the Aṣṭādhyāyī)"))


@unittest.skipUnless(HAVE_DATA, "pipeline packets not present")
class CaseUses(unittest.TestCase):
    """Special case uses detected from the verse: 15.18 akṣarād … uttamaḥ (2.3.42), 12.13 sarvabhūtānāṃ
    adveṣṭā (2.3.65), 12.15 lokān nodvijate (1.4.25), 12.2 śraddhayā parayopetāḥ (2.3.19)."""

    def uses(self, locus, i, vib):
        return [u["sutra"] for u in S.case_uses(locus, {"relation": {"head": i}}, None, None, vib)]

    def test_detected(self):
        self.assertEqual(self.uses("15.18", 6, "pañcamī"), ["2.3.42"])      # head cottamaḥ
        self.assertIn("2.3.65", self.uses("12.13", 0, "ṣaṣṭhī"))            # head adveṣṭā
        self.assertEqual(self.uses("12.15", 4, "pañcamī"), ["1.4.25"])      # head nodvijate
        self.assertEqual(self.uses("12.2", 8, "tṛtīyā"), ["2.3.19"])        # head parayopetāḥ
        self.assertEqual(self.uses("15.18", 6, "dvitīyā"), [])               # no special use of this case

    def test_rows_carry_text_condition_and_kashika(self):
        u = S.case_uses("15.18", {"relation": {"head": 6}}, None, None, "pañcamī")[0]
        self.assertEqual(u["text"], "pañcamī vibhakte")
        self.assertIn("cottamaḥ", u["if"])
        self.assertTrue(u["kashika"])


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
