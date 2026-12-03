"""form_facts.py: verse form facts (DESIGN v2 §2.5; CRITIQUE_1_intent F12). Expected values are worked out by hand
from the metre's rules and the design, not read from the code's output."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import form_facts as F  # noqa: E402


def word(i, pada, tok, stem=None, root=None, dp=None, kind="subanta", forks=(), formation=(), members=None):
    a = {"kind": kind, "stem": stem or pada, "root": ({"root": root, "dp": dp} if root else None)}
    w = {"i": i, "form": pada, "pada": pada, "bori_token": tok, "analysis": None if forks else a,
         "forks": [{"reading": f"r{k}", "analysis": {"kind": "tinanta", "root": {"root": r, "dp": d}}}
                   for k, (r, d) in enumerate(forks)],
         "formation": list(formation)}
    if members is not None:
        w["compound"] = {"members": members}
    return w


# a synthetic anuṣṭubh: 'jñānaṃ vakṣyāmy aśeṣataḥ | yaj jñātvā neha' patterned on 7.2, cut to two lines of 16
TEXT = "jñānaṃ te 'haṃ savijñānam idaṃ vakṣyāmy aśeṣataḥ |\nyaj jñātvā neha bhūyo 'nyaj jñātavyam avaśiṣyate ||"


def record_72(asesa_root=True):
    sis = [{"kind": "kṛt", "root": {"root": "śiṣ", "dp": "07.0014"}, "affix": "ghañ"}] if asesa_root else []
    words = [word(0, "jñānam", 0, "jñāna", "jñā", "09.0043", "krdanta"),
             word(1, "te", 1, "yuṣmad"), word(2, "aham", 2, "asmad"),
             word(3, "savijñānam", 3, "savijñāna", kind="samasa",
                  members=[{"stem": "sa"}, {"stem": "vijñāna", "root": {"root": "jñā", "dp": "09.0043"}}]),
             word(4, "idam", 4), word(5, "vakṣyāmi", 5, forks=[("vah", "01.1159"), ("vac", "02.0058")]),
             word(6, "aśeṣataḥ", 6, "aśeṣatas", kind="avyaya",
                  formation=[{"kind": "taddhita", "base": "aśeṣa", "affix": "tasi"}] + sis),
             word(7, "yat", 7, "yad"), word(8, "jñātvā", 8, "jñātvā", "jñā", "09.0043", "krdanta"),
             word(9, "na", 9, "na", kind="avyaya"), word(10, "iha", 9, "iha", kind="avyaya"),
             word(11, "bhūyaḥ", 10, "bhūyas", formation=[{"kind": "lexicon etymology", "source": "SKD",
                                                          "text": "bhuve … | bhū + yas + kvip |"}]),
             word(12, "anyat", 11, "anya"), word(13, "jñātavyam", 12, "jñātavya", "jñā", "09.0043", "krdanta"),
             word(14, "avaśiṣyate", 13, forks=[("śiṣ", "07.0014"), ("śās", "02.0070")])]
    toks = ["jñānaṃ", "te", "'haṃ", "savijñānam", "idaṃ", "vakṣyāmy", "aśeṣataḥ", "yaj", "jñātvā", "neha", "bhūyo",
            "'nyaj", "jñātavyam", "avaśiṣyate"]
    return {"locus": "7.2", "text": TEXT, "split": {"tokens": [{"bori": t} for t in toks]}, "words": words}


METER = {"name": "anuṣṭubh", "syllables_per_line": [16, 16]}


class Syllables(unittest.TestCase):
    def test_weights_by_vowel_and_position(self):
        # yo-gaṃ-yu-ñja-n: yo long; gaṃ anusvāra; yu before ñj (two consonants) heavy; ja + final n heavy
        s = F.syllables(["yogaṃ", "yuñjan"])
        self.assertEqual([x["core"] for x in s], ["yo", "ga", "yu", "ñja"])
        self.assertEqual("".join(x["weight"] for x in s), "GGGG")
        # a-sa-kta: short a before s (one consonant) light; sa before kt heavy; kta final short light
        self.assertEqual("".join(x["weight"] for x in F.syllables(["asakta"])), "LGL")

    def test_diphthongs_and_avagraha_count_once(self):
        self.assertEqual(len(F.syllables(["kaunteya"])), 3)
        self.assertEqual(len(F.syllables(["te", "'haṃ"])), 2)        # the avagraha is no syllable

    def test_core_keeps_the_vowels_own_token(self):
        s = F.syllables(["yaj", "jñātvā"])
        self.assertEqual(s[1]["core"], "jñā")                         # yaj's j is heard but belongs to yaj


class Verse(unittest.TestCase):
    def setUp(self):
        self.f = F.verse_facts(record_72(), METER)

    def test_padas_and_their_words(self):
        p = self.f["padas"]
        self.assertEqual([x["syllables"] for x in p], [8, 8, 8, 8])
        self.assertEqual([x["words"] for x in p], [[0, 1, 2, 3], [4, 5, 6], [7, 8, 9, 10, 11, 12], [13, 14]])
        self.assertFalse(any(x["irregular"] for x in p))
        self.assertEqual(self.f["metre"]["counted_syllables_per_line"], [16, 16])

    def test_emphatic_positions(self):
        got = {(e["position"], e["ref"]["i"]) for e in self.f["emphatic"]}
        self.assertEqual(got, {("verse_initial", 0), ("verse_final", 14), ("pada_initial", 4), ("pada_initial", 7),
                               ("pada_initial", 13)})

    def test_root_echoes_include_nominal_stems_and_members(self):
        e = {x["root"]: x for x in self.f["echoes"]}
        self.assertEqual({(r["i"], tuple(r["member_path"])) for r in e["jñā"]["refs"]},
                         {(0, ()), (3, (1,)), (8, ()), (13, ())})
        self.assertTrue(e["jñā"]["same_entry"])
        # aśeṣataḥ (a nominal stem with √śiṣ in its derivation) echoes avaśiṣyate's √śiṣ option
        self.assertEqual({r["i"] for r in e["śiṣ"]["refs"]}, {6, 14})
        self.assertIn("fork option 0", e["śiṣ"]["basis"]["7.2#14"])
        self.assertNotIn("vah", e)                                     # one word only: no echo

    def test_missing_derivation_is_a_gap_not_silence(self):
        f = F.verse_facts(record_72(asesa_root=False), METER)
        self.assertNotIn("śiṣ", {x["root"] for x in f["echoes"]})
        gaps = [g for g in f["gaps"] if g["ref"] and g["ref"]["i"] == 6]
        self.assertEqual(len(gaps), 1)
        self.assertIn("aśeṣa", gaps[0]["what"])
        self.assertEqual(f["status"], "partial")
        # pronoun and prefix members are not gaps (sa- of savijñāna)
        self.assertFalse([g for g in f["gaps"] if g["ref"] and g["ref"]["i"] == 3])

    def test_lexicon_etymology_root(self):
        f = F.verse_facts(record_72(), METER)
        self.assertNotIn("bhū", [x["root"] for x in f["echoes"]])      # bhū only once in the verse
        w, _ = F.word_roots(record_72()["words"][11])
        self.assertEqual([(r, how.split(" ")[0]) for _, r, _, how in w], [("bhū", "lexicon")])

    def test_sound_repeats(self):
        s = self.f["sound"]
        self.assertIn({"syllable": "jñā", "pada": 0}, [{k: x[k] for k in ("syllable", "pada")} for x in s["repeated_syllables"]])
        seq = [x for x in s["repeated_sequences"] if x["syllables"] == ["jñā", "na"]]
        self.assertEqual([r["i"] for r in seq[0]["refs"]], [0, 3])
        rec = {"locus": "7.1", "text": "mayy āsaktamanāḥ pārtha yogaṃ yuñjan madāśrayaḥ |",
               "words": [word(k, t, k) for k, t in enumerate(["mayi", "āsaktamanāḥ", "pārtha", "yogam", "yuñjan",
                                                               "madāśrayaḥ"])]}
        al = F.verse_facts(rec)["sound"]["alliteration"]
        self.assertEqual([(a["sound"], [r["i"] for r in a["refs"]]) for a in al], [("y", [3, 4])])

    def test_tristubh_pada_mark_and_irregular_line(self):
        rec = {"locus": "11.15", "text": "paśyāmi devāṃs tava deva dehe; sarvāṃs tathā bhūtaviśeṣasaṃghān |",
               "words": [word(k, t, k) for k, t in enumerate(["paśyāmi", "devān", "tava", "deva", "dehe", "sarvān",
                                                               "tathā", "bhūtaviśeṣasaṃghān"])]}
        p = F.verse_facts(rec, {"name": "triṣṭubh", "syllables_per_line": [22]})["padas"]
        self.assertEqual([x["syllables"] for x in p], [11, 11])
        self.assertEqual(p[1]["words"], [5, 6, 7])
        rec9 = {"locus": "x.1", "text": "a a a a a a a a a | a a a a a a a a ||",
                "words": [word(k, "a", k) for k in range(17)]}
        p = F.verse_facts(rec9, {"name": "anuṣṭubh", "syllables_per_line": [17]})["padas"]
        self.assertEqual([x["syllables"] for x in p], [8, 9])
        self.assertTrue(all(x["irregular"] for x in p))

    def test_count_mismatch_is_reported(self):
        f = F.verse_facts(record_72(), {"name": "anuṣṭubh", "syllables_per_line": [16, 17]})
        self.assertTrue(any("differ from the packet" in g["what"] for g in f["gaps"]))


PRON = {"on": ["AA1 N"], "me": ["M IY1"], "knowledge": ["N AA1 L AH0 JH"], "i": ["AY1"], "will": ["W IH1 L"],
        "declare": ["D IH0 K L EH1 R"], "to": ["T UW1", "T AH0"], "you": ["Y UW1"], "this": ["DH IH1 S"]}


class English(unittest.TestCase):
    def setUp(self):
        self.s = F.verse_facts(record_72(), METER)

    def test_words_stress_and_unknown(self):
        e = F.english_facts(self.s, {"line": "", "slotted": "{2:I} {5:will declare} {1:to you} {4:this} {0:knowledge} "
                                                          "{6:entire-ly}"}, pron=lambda w: PRON.get(w, []))
        by = {w["word"]: w for w in e["words"]}
        self.assertEqual((by["declare"]["syllables"], by["declare"]["stress"]), (2, "01"))
        self.assertEqual(by["to"]["alternatives"], ["0"])
        self.assertTrue(by["entire-ly"]["unknown"])
        self.assertIsNone(by["entire-ly"]["syllables"])
        self.assertEqual(e["unknown_words"], ["entire-ly"])

    def test_padas_through_the_slots_and_order(self):
        e = F.english_facts(self.s, {"line": "", "slotted": "{2:I} {5:will declare} {1:to you} {4:this} {0:knowledge}"},
                            pron=lambda w: PRON.get(w, []))
        p0, p1 = e["padas"][0], e["padas"][1]
        self.assertEqual(p0["words"], [2, 1, 0])                     # pāda 0's words in English order
        self.assertEqual(p0["syllables"], 1 + 2 + 2)                  # I · to you · knowledge
        self.assertFalse(p0["contiguous"])                            # 5 and 4 (pāda 1) interleave
        self.assertEqual(p1["words"], [5, 4])
        # English order 2 5 1 4 0: inverted pairs (2,1)(2,0)(5,1)(5,4)(5,0)(1,0)(4,0) = 7 of 10
        self.assertEqual((e["order"]["inversions"], e["order"]["pairs"]), (7, 10))
        self.assertEqual(e["order"]["pada_sequence"], [0, 1, 0, 1, 0])
        k = {x["position"]: x["kept"] for x in e["order"]["emphatic"] if x["position"] != "pada_initial"}
        self.assertEqual(k, {"verse_initial": False, "verse_final": False})   # 0 is last; 14 has no slot
        self.assertIsNone(F.english_facts(self.s, None))

    def test_cmu_is_used_by_default(self):
        try:
            import pronouncing  # noqa: F401
        except ImportError:
            self.skipTest("pronouncing not installed")
        e = F.english_facts(self.s, {"line": "", "slotted": "{0:yoga}"})
        self.assertEqual(e["words"][0]["stress"], "10")


@unittest.skipUnless(F.GRAMMAR.exists() and F.PACKETS.exists(), "grammar store or packets absent")
class RealVerses(unittest.TestCase):
    def test_every_verse_counts_as_the_packet_and_covers_its_words(self):
        n = 0
        for p in sorted(F.GRAMMAR.glob("*.json")):
            rec, meter = F.load(p.stem)
            f = F.verse_facts(rec, meter)
            self.assertEqual(f["metre"]["counted_syllables_per_line"], meter["syllables_per_line"], p.stem)
            self.assertEqual(sorted(i for x in f["padas"] for i in x["words"]), [w["i"] for w in rec["words"]], p.stem)
            self.assertFalse([g for g in f["gaps"] if "tokens differ" in g["what"]], p.stem)
            n += 1
        self.assertEqual(n, 700)

    def test_72_asesatah_avasisyate(self):
        """√śiṣ in aśeṣataḥ / avaśiṣyate: found if the grammar record derives aśeṣa, else reported as a gap."""
        rec, meter = F.load("7.2")
        f = F.verse_facts(rec, meter)
        e = {x["root"]: x for x in f["echoes"]}
        if "śiṣ" in e and {r["i"] for r in e["śiṣ"]["refs"]} >= {6, 14}:
            return
        self.assertTrue([g for g in f["gaps"] if g["ref"] and g["ref"]["i"] == 6], json.dumps(f["gaps"], ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
