"""Tests for scripts/gita/sources/usage.py (spec §2.3, build B4).

Run (Vidyut environment; unittest, so no pytest is needed there):
    /Users/eeshan/Dev/prakriya/tmp/vidyut-venv/bin/python -m unittest scripts/gita/sources/tests/test_usage.py -v

Expected values come from the usage study and the corpora survey (scratchpad study/usage/REPORT.md,
survey/corpora/REPORT.md), from the study's own regular expressions re-run here on the source text, from the
140 hits the survey checked by hand (survey/corpora/audit_sample.txt, embedded below) and from the source files
themselves; none is taken from this module's output. The index and the sheets must be built first (usage.py
build-index; usage.py lemmas; usage.py build-sheets): the session-sheet tests read the built manifest."""
from __future__ import annotations

import json
import re
import sys
import time
import unicodedata
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import usage as U  # noqa: E402

MBH_C = U.PRAKRIYA / U.MBH_FILES["c"]
GITA = re.compile(r"^6\.(2[3-9]|3\d|40)\.")

# The study's token cleaner and patterns (study/usage/usage_study.py: clean, SPECS[...]["pat"]).
STUDY_PATTERNS = {
    "vibhāvasu": r"vibhāvas",
    "śaśin": r"^śaś(?:i|ī|in)(?!ṣ)",
    "āśraya": r"āśray(?!et|ante|ate|ati|anti|eta|ethāḥ|āmi|asva|a$|anta|iṣy)",
    "vijñāna": r"vijñān",
}


def study_clean(tok: str) -> str:
    t = tok.strip(".,;:|!?()[]\"“”/").lower()
    if t.startswith("'"):
        t = "a" + t[1:]
    return t.replace("'", "")


def study_hits(word: str):
    """(locus, cleaned token) of every token the study's pattern matches, Gītā excluded."""
    pat = re.compile(STUDY_PATTERNS[word])
    out = []
    for raw in MBH_C.read_text(encoding="utf-8").splitlines():
        loc, _, text = raw.partition("\t")
        if GITA.match(loc):
            continue
        out += [(loc, study_clean(t)) for t in text.split() if pat.search(study_clean(t))]
    return out


def verse(loc: str) -> str:
    return re.sub(r"[a-zA-Z]+$", "", loc)


# survey/corpora/audit_sample.txt: (token SLP1, locus, class the survey accepted). All 140 contain the word;
# the survey found one wrong class (vedasyājñānād: a-jñāna after vedasya, i.e. negated) and one false hit
# (sukrayajñānala…, yajña + anala), which is not in the sample's counted rows.
AUDIT = {
    'prakṛti': [
        ('prakftisTo', '6.35.21a', 'cmp_initial'), ('kulaprakftideSAnAM', '12.120.25a', 'cmp_medial'),
        ('prakftyEva', '6.35.29a', 'fused'), ('sAhasaprakftI', '12.93.15c', 'cmp_final'),
        ('avyaktaprakftir', '12.309.24a', 'cmp_final'), ('prakftitaH', '12.198.15a', 'derivative'),
        ('mUlaprakftayo', '12.203.26c', 'cmp_final'), ('yaTAprakfti', '7.173.63c', 'cmp_final'),
        ('prakftisTaH', '13.127.38a', 'cmp_initial'), ('saptaprakfti', '12.121.46a', 'cmp_final'),
        ('BUtaprakftimokzaM', '6.35.34c', 'cmp_medial'), ('prakftisTo', '7.165.91a', 'cmp_initial'),
        ('prakftyeha', '13.131.5c', 'fused'), ('prakftijYAH', '12.84.44c', 'cmp_initial'),
        ('prakftizWo', '12.302.11c', 'cmp_initial'), ('prakftisTaS', '5.28.4c', 'cmp_initial'),
        ('prakftyAtmAnam', '12.292.24e', 'fused'), ('prakftijYaH', '12.84.39a', 'cmp_initial'),
        ('prakftisTaH', '13.127.42a', 'cmp_initial'), ('prakftisaMBavAH', '12.261.51e', 'cmp_initial'),
    ],
    'yoga': [
        ('ayogena', '12.70.18c', 'negated'), ('duHKayogam', '3.2.26c', 'cmp_final'),
        ('sAMKyayogavidA', '18.5.33a', 'cmp_medial'), ('saMnyAsayogayuktAtmA', '6.31.28c', 'cmp_medial'),
        ('sparSayoge', '12.284.32a', 'cmp_final'), ('tapoyogAc', '12.149.32c', 'cmp_final'),
        ('cAstrayoge', '8.22.35c', 'cmp_final'), ('yogajYAnaM', '12.304.1a', 'cmp_initial'),
        ('apArayogaM', '6.61.70c', 'cmp_final'), ('sAMKyayogena', '12.336.69a', 'cmp_final'),
        ('yogabalam', '3.192.28a', 'cmp_initial'), ('yogasamanvitaH', '3.38.45c', 'cmp_initial'),
        ('yogakzemas', '12.76.30c', 'cmp_initial'), ('yogabalaM', '12.274.31a', 'cmp_initial'),
        ('yogataH', '12.232.22a', 'derivative'), ('cUrRayogA', '12.59.42c', 'cmp_final'),
        ('samAsavyAsayogataH', '3.149.42c', 'derivative'), ('prItiyogAt', '12.281.23a', 'cmp_final'),
        ('yogayukto', '3.38.28c', 'cmp_initial'), ('yogenAvizyAtmasaMsTAM', '3.291.28a', 'fused'),
    ],
    'buddhi': [
        ('karRabudDO', '1.1.112c', 'cmp_final'), ('budDimanto', '12.342.14c', 'derivative'),
        ('alpabudDayaH', '11.2.18c', 'cmp_final'), ('abudDimAn', '12.296.17a', 'derivative'),
        ('budDimAn', '13.2.30c', 'derivative'), ('budDimatAM', '2.37.12a', 'derivative'),
        ('budDipUrvakam', '1.150.26a', 'cmp_initial'), ('mahAbudDimato', '5.153.8a', 'derivative'),
        ('BavadbudDiyujA', '15.15.20a', 'cmp_medial'), ('mahAbudDe', '3.206.9c', 'cmp_final'),
        ('abudDimAn', '12.93.16a', 'derivative'), ('budDipUrvaM', '12.25.15a', 'cmp_initial'),
        ('budDimatAM', '12.56.8c', 'derivative'), ('prAjYenAmitabudDinA', '3.7.8c', 'cmp_final'),
        ('budDibalAn', '12.220.32c', 'cmp_initial'), ('svabudDijam', '12.59.29a', 'cmp_medial'),
        ('sumandabudDer', '8.46.42a', 'cmp_final'), ('budDimatAM', '7.5.19c', 'derivative'),
        ('vAgbudDipARipAdES', '13.119.5a', 'cmp_medial'), ('vyAsenAmitabudDinA', '15.36.22a', 'cmp_final'),
    ],
    'jñāna': [
        ('sukrayajYAnalabDAH', '13.72.39a', 'cmp_medial'), ('ajYAnAd', '13.48.1c', 'negated'),
        ('jYAnayogena', '6.25.3c', 'cmp_initial'), ('vedasyAjYAnAd', '5.43.25a', 'cmp_final'),
        ('ajYAnam', '12.153.12a', 'negated'), ('jYAnacakzuzA', '13.98.5a', 'cmp_initial'),
        ('DarmajYAnavatA', '18.5.32a', 'derivative'), ('AtmajYAnaM', '12.285.24c', 'cmp_final'),
        ('miTyAjYAnena', '12.308.149c', 'cmp_final'), ('jYAnanizWeByaH', '13.90.44a', 'cmp_initial'),
        ('taTAjYAnAt', '12.162.13a', 'cmp_final'), ('ajYAnaM', '6.27.16a', 'negated'),
        ('jYAnacakzuzA', '12.265.18c', 'cmp_initial'), ('jYAnavatAM', '3.181.27c', 'derivative'),
        ('AtmajYAnaM', '12.241.10c', 'cmp_final'), ('sAMKyajYAnam', '12.306.95a', 'cmp_final'),
        ('jYAnAByAsAj', '12.209.3a', 'cmp_initial'), ('jYAnAgnidagDakarmARaM', '6.26.19c', 'cmp_initial'),
        ('jYAnasidDaye', '12.212.12c', 'cmp_initial'), ('ajYAnAd', '12.208.24c', 'negated'),
        ('jYAnavarjitAH', '14.20.7a', 'cmp_initial'), ('cAjYAnam', '12.246.2a', 'negated'),
        ('ajYAnaM', '12.153.10a', 'negated'), ('ajYAnAd', '13.6.37a', 'negated'),
        ('jAtajYAno', '15.35.8c', 'cmp_final'), ('jYAnadIrGeRa', '12.103.3c', 'cmp_initial'),
        ('vigatajYAno', '3.168.20c', 'cmp_final'), ('jYAnadfSyaS', '12.326.23c', 'cmp_initial'),
        ('jYAnavAn', '12.198.18c', 'derivative'), ('tadAtmajYAnadeSikaH', '12.327.85c', 'cmp_medial'),
    ],
    'vijñāna': [
        ('jYAnavijYAnapAragam', '14.16.19a', 'cmp_medial'), ('SrutivijYAnatattvajYaH', '12.227.26a', 'cmp_medial'),
        ('paYcavijYAnasaMyute', '12.180.12a', 'cmp_medial'), ('mlAnasragBrazwavijYAnaH', '5.119.2a', 'cmp_final'),
        ('jYAnavijYAnanASanam', '6.25.41c', 'cmp_medial'), ('SabdavijYAne', '12.212.32c', 'cmp_final'),
        ('nyAyatattvArTavijYAnasaMpannEr', '1.64.35c', 'cmp_medial'),
        ('duHKopahatavijYAnA', '11.25.34c', 'cmp_final'), ('savijYAnaM', '1.1.46c', 'cmp_final'),
        ('labDavijYAnAY', '12.44.5c', 'cmp_final'), ('vijYAnabalam', '12.130.3a', 'cmp_initial'),
        ('vijYAnanizWAnAm', '12.205.1c', 'cmp_initial'), ('vyutTitotpattivijYAnam', '6.16.9a', 'cmp_final'),
        ('jYAnavijYAne', '12.313.20a', 'cmp_final'), ('jYAnavijYAnapAragam', '14.20.2a', 'cmp_medial'),
        ('prajYAvijYAnayuktena', '12.149.59a', 'cmp_medial'), ('avijYAnAl', '3.188.16c', 'negated'),
        ('alpavijYAnaH', '3.30.34c', 'cmp_final'), ('avijYAnavimUQAS', '3.240.14e', 'negated'),
        ('avijYAnAc', '12.140.19c', 'negated'),
    ],
    'bhāva': [
        ('cABAvam', '5.133.16c', 'negated'), ('krUrasvaBAvaM', '1.59.31a', 'cmp_final'),
        ('BAvato', '14.36.34a', 'derivative'), ('ekaBAvam', '12.323.45a', 'cmp_final'),
        ('svaBAve', '12.188.3c', 'cmp_final'), ('BAvopahatAni', '1.1.210c', 'cmp_initial'),
        ('svaBAvAd', '7.158.31a', 'cmp_final'), ('bAlaBAvena', '14.60.12c', 'cmp_final'),
        ('kanyABAvaM', '15.38.20a', 'cmp_final'), ('AryaBAvAt', '7.154.32c', 'cmp_final'),
        ('miSraBAvAn', '12.74.23c', 'cmp_final'), ('svaBAvataH', '3.33.17a', 'derivative'),
        ('svastiBAvaS', '13.17.81a', 'cmp_final'), ('tadBAvam', '12.187.24c', 'cmp_final'),
        ('BrAtfBAvena', '8.5.51c', 'cmp_final'), ('svakarmayugapadBAvo', '12.212.34a', 'cmp_final'),
        ('pretyaBAve', '1.32.12c', 'cmp_final'), ('paramasvaBAvam', '12.195.3c', 'cmp_final'),
        ('calasvaBAvA', '13.38.24a', 'cmp_final'), ('BUtapfTagBAvam', '6.35.30a', 'cmp_final'),
        ('svaBAvatas', '12.136.147c', 'derivative'), ('svaBAvaS', '12.335.82c', 'cmp_final'),
        ('svaBAvAd', '3.180.18c', 'cmp_final'), ('svaBAvataH', '12.318.14a', 'derivative'),
        ('viBaktaBAvo', '3.161.8c', 'cmp_final'), ('strIBAvena', '13.12.48c', 'cmp_final'),
        ('aBAvasTa', '12.220.100e', 'negated'), ('kzatraBAvAd', '5.104.18a', 'cmp_final'),
        ('ekAntaBAvena', '12.322.4c', 'cmp_final'), ('aBAvaBUtaH', '1.85.17c', 'negated'),
    ],
}


FIXED_CLASS = {("vedasyAjYAnAd", "5.43.25a"): "negated"}


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ix = U.index()
        cls._sheets = {}

    def sheet(self, w):
        if w not in self._sheets:
            self._sheets[w] = U.usage_sheet(w)
        return self._sheets[w]


class TestIndex(Base):
    def test_corpus_sizes(self):
        # survey/corpora/REPORT.md §1: 158,502 constituted lines; 66,234 addition lines
        lines = self.ix.lines
        self.assertEqual(sum(1 for l in lines if l[1] == "c"), 158502)
        self.assertEqual(sum(1 for l in lines if l[1] != "c"), 66234)

    def test_refrains(self):
        # study/usage: 1,897 lines recur, covering 9,903 lines. Exact-key recurrence here; within 5 of both.
        st = json.loads((U.OUT / "index_stats.json").read_text())
        self.assertLessEqual(abs(st["refrain_lines_recurring"] - 1897), 5)
        self.assertLessEqual(abs(st["refrain_lines_covered"] - 9903), 5)

    def test_gita_halfverses_and_4gram_parallels(self):
        # survey §2: 1,400 Gītā half-verses, 143 with a 4-gram parallel in the rest of the epic
        st = json.loads((U.OUT / "index_stats.json").read_text())
        self.assertEqual(st["gita_halfverses"], 1400)
        self.assertEqual(st["gita_halfverses_with_epic_4gram"], 143)

    def test_quotes_are_verbatim(self):
        src = MBH_C.read_text(encoding="utf-8").splitlines()
        s = self.sheet("vibhāvasu")
        for item in s["verses"]["items"]:
            for q in item["lines"]:
                path, n = q["source"].rsplit(":", 1)
                self.assertTrue(path.endswith("constituted_iast.txt"))
                raw = src[int(n) - 1].split("\t")
                self.assertEqual(raw[0], q["locus"])
                self.assertEqual(unicodedata.normalize("NFC", raw[-1].strip()), q["text"])


class TestSections(unittest.TestCase):
    def test_labels(self):
        self.assertIn("Mokṣadharma", U.section("12.297.10a")["label"])
        self.assertIn("Yājñavalkya–Janaka", U.section("12.297.10a")["label"])
        self.assertIn("Brāhmaṇagītā", U.section("14.20.1a")["label"])
        self.assertEqual(U.section("5.42.1")["upaparvan"], "Sanatsujāta")
        self.assertEqual(U.section("6.30.1a")["upaparvan"], "Bhagavadgītā")
        self.assertTrue(U.section("6.30.1a")["doctrinal"])
        self.assertFalse(U.section("6.16.5a")["doctrinal"])        # the frame, 6.14–22
        self.assertEqual(U.section("1.0.0*1_1")["upaparvan"], "(front matter)")

    def test_every_adhyaya_has_one_upaparvan(self):
        seen = {}
        for p, a, b, _ in U.UPAPARVANS:
            for x in range(a, b + 1):
                self.assertNotIn((p, x), seen)
                seen[(p, x)] = 1
        adh = {tuple(int(v) for v in l.split("\t")[0].split(".")[:2])
               for l in MBH_C.read_text(encoding="utf-8").splitlines()}
        self.assertEqual({k for k in adh if k not in seen}, set())

    def test_matches_survey_sections_file(self):
        p = Path("/private/tmp/claude-501/-Users-eeshan-Dev-prakriya/d17505e7-cee7-49c2-815a-5183c68df89d/"
                 "scratchpad/survey/corpora/mbh_sections.json")
        if not p.exists():
            self.skipTest("survey file not present")
        ids = [s["id"] for s in json.loads(p.read_text())]
        self.assertEqual(ids, [f"{p_}.{a}-{b}" for p_, a, b, _ in U.UPAPARVANS])


class TestInputs(Base):
    def test_bad_lemmas(self):
        for bad in ("", "a", "ab1", "yoga!", "योग", None):
            with self.assertRaises(ValueError):
                U.usage_sheet(bad)

    def test_bad_members(self):
        with self.assertRaises(ValueError):
            U.usage_sheet("jñānavijñāna", members=[])
        with self.assertRaises(ValueError):
            U.usage_sheet("jñānavijñāna", members=["jñāna", "x1"])
        s = U.usage_sheet("jñānavijñāna", members=["jñāna", "vijñāna"])
        self.assertEqual(s["members"], ["jñāna", "vijñāna"])
        self.assertEqual(s["members_source"], "caller")

    def test_nfd_input_is_normalised(self):
        nfd = unicodedata.normalize("NFD", "śaśin")
        self.assertEqual(U.usage_sheet(nfd)["lemma"], "śaśin")

    def test_bad_parallel_loci(self):
        for bad in ("19.1", "0.1", "2.x", "6.24.19", "", "2.900"):
            with self.assertRaises(ValueError):
                U.gita_parallels(bad)

    def test_unattested_word_is_a_sheet_not_an_error(self):
        s = U.usage_sheet("ḍhūḍhūka")
        self.assertEqual(s["counts"]["epic"]["tokens"], 0)
        self.assertTrue(s["flags"]["rare"]["value"])
        self.assertEqual(s["gita"]["verses"], [])


class TestStudyCounts(Base):
    """The study's measured counts (constituted text, Gītā excluded)."""

    def test_study_regexes_reproduce_the_report(self):
        for w, (tok, ver) in {"āśraya": (184, 176), "vijñāna": (124, 119), "śaśin": (45, 45),
                              "vibhāvasu": (56, 56)}.items():
            h = study_hits(w)
            self.assertEqual((len(h), len({verse(l) for l, _ in h})), (tok, ver), w)

    def test_vibhavasu(self):
        s = self.sheet("vibhāvasu")
        self.assertEqual(s["counts"]["epic"]["tokens"], 56)
        self.assertEqual(s["counts"]["epic"]["verses"], 56)

    def test_vijnana_124_tokens_119_verses(self):
        s = self.sheet("vijñāna")
        self.assertEqual((s["counts"]["epic_with_prefixed"]["tokens"], s["counts"]["epic_with_prefixed"]["verses"]),
                         (124, 119))
        # the regex's tokens and the module's are the same tokens
        study = {(l, t) for l, t in study_hits("vijñāna")}
        stem = U.to_slp("vijñāna")
        g, _ = U.genders_of(stem)
        hits, _ = self.ix.hits(stem, U.paradigm(stem, g))
        mine = {(self.ix.lines[i][0], U.to_iast(T)) for i, T, c, *_ in hits
                if self.ix.lines[i][1] == "c" and not GITA.match(self.ix.lines[i][0]) and c in U.COUNTED + ("prefixed",)}
        self.assertEqual({(l, U.nfc(t)) for l, t in study}, mine)

    def test_jnanavijnana_22(self):
        # study: jñāna-vijñāna is a fixed compound, ×22 (grep of the constituted text outside the Gītā: 22)
        stem = U.to_slp("vijñāna")
        g, _ = U.genders_of(stem)
        hits, _ = self.ix.hits(stem, U.paradigm(stem, g))
        n = sum(1 for i, T, c, *_ in hits if "jYAnavijYAn" in T and c in U.COUNTED
                and self.ix.lines[i][1] == "c" and not GITA.match(self.ix.lines[i][0]))
        self.assertEqual(n, 22)

    def test_asraya_reconciled_with_the_study(self):
        """The study's 184 tokens (176 verses) less the verb forms its pattern let through, plus the two
        vocatives (-āśraya at token end) its pattern excluded, is the noun with its prefixed lexemes."""
        verbal = {("9.34.13a", "āśrayām"), ("12.120.15c", "nāśrayed"), ("12.308.57c", "āśrayantyāḥ"),
                  ("6.106.43c", "āśrayat"), ("12.292.20a", "āśrayaty"), ("12.308.179c", "evāśrayanty"),
                  ("12.171.30c", "evāśrayāmy"), ("3.218.48c", "āśrayal"), ("3.145.28a", "āśrayaṇīyaṃ"),
                  ("5.132.20a", "āśrayaṇīyāḥ"), ("12.224.42c", "śarīrāśrayaṇaṃ"), ("12.29.67c", "upāśrayan"),
                  ("7.171.54c", "vyapāśrayata")}
        vocatives = {("3.40.20e", "parvatāśraya"), ("13.16.15c", "sukhāśraya")}
        study = [(l, U.nfc(t)) for l, t in study_hits("āśraya")]
        self.assertEqual(len(study), 184)
        self.assertTrue(verbal <= set(study))
        expect = [x for x in study if x not in verbal] + sorted(vocatives)
        s = self.sheet("āśraya")
        self.assertEqual(s["counts"]["epic_with_prefixed"]["tokens"], len(expect))           # 173
        self.assertEqual(s["counts"]["epic_with_prefixed"]["verses"], len({verse(l) for l, _ in expect}))

    def test_sasin_45_token_initial(self):
        # the study's pattern is anchored (^śaś…): its 45 tokens are the token-initial uses
        s = self.sheet("śaśin")
        pos = s["counts"]["epic"]["by_position"]
        self.assertEqual(pos.get("whole", 0) + pos.get("cmp_initial", 0) + pos.get("fused", 0), 43)
        study = {(l, U.nfc(t)) for l, t in study_hits("śaśin")}
        self.assertEqual(len(study), 45)
        stem = U.to_slp("śaśin")
        g, _ = U.genders_of(stem)
        hits, _ = self.ix.hits(stem, U.paradigm(stem, g))
        initial = {(self.ix.lines[i][0], U.to_iast(T)) for i, T, c, L, R in hits
                   if c in U.COUNTED and not L and self.ix.lines[i][1] == "c" and not GITA.match(self.ix.lines[i][0])}
        self.assertEqual(initial, study)
        self.assertGreater(s["counts"]["epic"]["tokens"], 45)        # compound-medial uses are added

    def test_sasi_surya_pair(self):
        # study: śaśisūryayoḥ 6.116.13, 12.68.10, 13.119.6
        s = self.sheet("śaśin")
        loci = {v["locus"] for v in s["verses"]["items"] if any(t == "śaśisūryayoḥ" for t, _ in v["hits"])}
        self.assertEqual(loci, {"6.116.13", "12.68.10", "13.119.6"})

    def test_pranava_jivabhuta_karmaraga_omkara(self):
        # study: praṇava 2 MBh tokens; jīvabhūta one line (13.143.37); kāmarāga 4; oṃkāra 15 verses
        self.assertEqual(self.sheet("praṇava")["counts"]["epic"]["tokens"], 2)
        jb = self.sheet("jīvabhūta")
        self.assertEqual(jb["counts"]["epic"]["tokens"], 1)
        self.assertEqual(jb["verses"]["items"][0]["locus"], "13.143.37")
        self.assertEqual(self.sheet("kāmarāga")["counts"]["epic"]["tokens"], 4)
        self.assertEqual(self.sheet("oṃkāra")["counts"]["epic"]["verses"], 15)

    def test_anala_whole_and_fused(self):
        # study: 23 whole-word lines plus the fused ivānala- tokens (26 ivānalaḥ + 11 ivānalam + …)
        s = self.sheet("anala")
        self.assertEqual(s["counts"]["epic"]["by_position"]["whole"], 23)
        forms = dict(s["counts"]["epic"]["by_form"])
        self.assertEqual(forms.get("ivānalaḥ"), 26)
        self.assertEqual(forms.get("ivānalam"), 11)
        self.assertGreaterEqual(s["counts"]["epic"]["by_position"]["fused"], 40)


class TestWorkedExample(Base):
    """study/usage/REPORT.md: vibhāvasu (7.9)."""

    def test_all_contexts_for_labelling(self):
        s = self.sheet("vibhāvasu")
        self.assertEqual(s["verses"]["selection"], "all")
        loci = {v["locus"] for v in s["verses"]["items"]}
        self.assertEqual(len(loci), 56)
        # the report's cited verses: fire 13.85.31, 16.8.26; sun 3.160.25, 3.292.16; sage 1.25.10
        self.assertTrue({"13.85.31", "16.8.26", "3.160.25", "3.292.16", "1.25.10"} <= loci)
        # the svāhā formula ×3
        svaha = {v["locus"] for v in s["verses"]["items"] if any("svāhā" in q["text"] for q in v["lines"])}
        self.assertEqual(svaha, {"1.191.5", "5.102.8", "13.134.4"})
        # the Karṇa episode (Kuṇḍalāharaṇa, 3.284–294): 7 verses by locus (the report's ×8 is a sense count)
        self.assertEqual(sum(1 for l in loci if l.startswith("3.") and 284 <= int(l.split(".")[1]) <= 294), 7)

    def test_collocate_svaha(self):
        s = self.sheet("vibhāvasu")
        c = {x["word"]: x for x in s["collocates"]}
        self.assertIn("svāhā", c)
        self.assertEqual(c["svāhā"]["verses"], 3)

    def test_gita_only_7_9(self):
        s = self.sheet("vibhāvasu")
        self.assertEqual(s["gita"]["verses"], ["7.9"])
        self.assertEqual(s["closest_parallel"]["gita"], "7.9")

    def test_contexts_contrast(self):
        s = self.sheet("vibhāvasu")
        self.assertEqual(len(s["contexts"]), 5)
        self.assertEqual(len({c["locus"].split(".")[0] for c in s["contexts"]}), 5)    # five parvans
        for c in s["contexts"]:
            self.assertTrue(any(w["hit"] for w in c["window"]))
            self.assertTrue(all(w["source"].rsplit(":", 1)[1].isdigit() for w in c["window"]))


class TestGitaPlaces(Base):
    """Compound-aware Gītā places; concordance.json's undercounts (study: śaśin 1/3, vijñāna 1/5, āśraya 0,
    puṇya 5/9, anala 2/4)."""

    def test_vijnana(self):
        g = self.sheet("vijñāna")["gita"]
        self.assertEqual(g["verses"], ["3.41", "6.8", "7.2", "9.1", "18.42"])
        self.assertEqual(g["concordance"]["listed"], 1)

    def test_sasin(self):
        g = self.sheet("śaśin")["gita"]
        self.assertEqual(g["verses"], ["7.8", "10.21", "11.19"])
        self.assertEqual(g["concordance"]["listed"], 1)

    def test_asraya(self):
        g = self.sheet("āśraya")["gita"]
        self.assertEqual(g["verses"], ["4.20", "7.1"])                        # nirāśrayaḥ, madāśrayaḥ
        self.assertEqual([r["bhg"] for r in g["prefixed_lexemes"]], ["3.18", "18.56"])   # vyapāśraya
        self.assertEqual(g["concordance"]["listed"], 0)
        self.assertEqual(self.sheet("vyapāśraya")["gita"]["verses"], ["3.18", "18.56"])

    def test_punya(self):
        g = self.sheet("puṇya")["gita"]
        self.assertEqual(len(g["verses"]), 9)
        self.assertEqual(g["concordance"]["listed"], 5)

    def test_anala_with_avagraha(self):
        # 7.4 bhūmir āpo 'nalo: the avagraha's a restored; 3.39 duṣpūreṇānalena: a + a fused
        g = self.sheet("anala")["gita"]
        self.assertTrue({"3.39", "7.4"} <= set(g["verses"]))
        self.assertEqual(len(g["verses"]), 4)
        self.assertEqual(g["concordance"]["listed"], 2)

    def test_no_false_places(self):
        # 9.24 sarvayajñānām is yajña, not jñāna; 3.9 muktasaṅgaḥ is saṅga, not aṅga
        self.assertNotIn("9.24", self.sheet("jñāna")["gita"]["verses"])
        for v in ("3.9", "14.7", "15.3"):                                       # mukta-, tṛṣṇā-s|aṅga, a-s|aṅga
            self.assertNotIn(v, self.sheet("aṅga")["gita"]["verses"])
        self.assertIn("2.58", self.sheet("aṅga")["gita"]["verses"])            # kūrmo 'ṅgānīva


class TestClassifier(Base):
    def test_audited_sample(self):
        """The survey's 140 hand-checked hits stay counted, in the class the survey accepted (one corrected)."""
        bad = []
        for lemma, rows in AUDIT.items():
            stem = U.to_slp(lemma)
            g, _ = U.genders_of(stem)
            _, types = self.ix.hits(stem, U.paradigm(stem, g))
            for tok, loc, cls in rows:
                want = FIXED_CLASS.get((tok, loc), cls)
                got = types.get(tok, (None,))[0]
                if got != want:
                    bad.append((lemma, tok, loc, want, got))
        self.assertEqual(bad, [])

    def test_kit_counted_whole_words_only(self):
        # defect: mbh_usage.py found āśraya in 11 of 176 verses, vijñāna 33 of 119 (whole words only)
        s = self.sheet("āśraya")
        self.assertEqual(s["counts"]["epic"]["by_position"]["whole"], 11)
        self.assertGreater(s["counts"]["epic"]["tokens"], 100)

    def test_paradigm_present(self):
        # defect: no 7.1–7.12 lemma had a paradigm
        for w in ("vijñāna", "āśraya", "śaśin", "vibhāvasu", "pauruṣa", "praṇava"):
            self.assertGreater(self.sheet(w)["paradigm_forms"], 10, w)

    def test_feminine_of_adjective(self):
        # defect: no feminine forms of -a adjectives (puṇyā)
        s = self.sheet("puṇya")
        self.assertIn("f", s["genders"])
        forms = dict(s["counts"]["epic"]["by_form"])
        self.assertTrue(any(f in forms for f in ("puṇyā", "puṇyāṃ", "puṇyām")))
        self.assertEqual(self.sheet("jñāna")["genders"], ["m", "n"])           # no jñānā (yajñānām)

    def test_verbs_are_excluded(self):
        s = self.sheet("āśraya")
        other = dict(s["excluded"]["other"]["top"])
        self.assertIn("āśrayante", other)
        self.assertNotIn("āśrayante", dict(s["counts"]["epic"]["by_form"]))

    def test_refrains_collapsed(self):
        # pauruṣa's refrain "daivam eva paraṃ manye pauruṣaṃ tu nirarthakam" recurs
        s = self.sheet("pauruṣa")
        e = s["counts"]["epic"]
        self.assertLess(e["collapsed"]["tokens"], e["tokens"])
        self.assertTrue(any(v["refrain"] for v in s["verses"]["items"]))


class TestFlags(Base):
    def test_rare(self):
        self.assertTrue(self.sheet("praṇava")["flags"]["rare"]["value"])
        self.assertTrue(self.sheet("jīvabhūta")["flags"]["rare"]["value"])
        self.assertFalse(self.sheet("vibhāvasu")["flags"]["rare"]["value"])

    def test_doctrinal(self):
        self.assertFalse(self.sheet("vibhāvasu")["flags"]["doctrinal_only"]["value"])
        s = self.sheet("kṣetrajña")
        self.assertGreater(s["sections"]["doctrinal_verses"], s["counts"]["epic"]["verses"] / 2)

    def test_homonym_reasons_present(self):
        for w in ("vibhāvasu", "anala"):
            f = self.sheet(w)["flags"]["homonym_suspected"]
            self.assertIn("whole-word tokens", f["reason"])


class TestCollocates(Base):
    def test_buddhi_manas(self):
        # survey §4: buddhi's highest collocate is manas
        self.assertEqual(self.sheet("buddhi")["collocates"][0]["word"], "manas")

    def test_yoga_samkhya(self):
        # survey §4: yoga's strongest collocate is sāṃkhya
        self.assertEqual(self.sheet("yoga")["collocates"][0]["word"], "sāṃkhya")

    def test_thresholds(self):
        for w in ("yoga", "vibhāvasu", "āśraya"):
            for c in self.sheet(w)["collocates"]:
                self.assertGreaterEqual(c["verses"], 3)


class TestParallels(Base):
    """survey §2 and spec §2.3."""

    def epic(self, v):
        return {p["other"].rstrip("abcdefABCDEF") for p in U.gita_parallels(v)["epic"] if p["layer"] == "constituted"}

    def upa(self, v):
        return {p["other"] for p in U.gita_parallels(v)["upanisad"]}

    def test_epic(self):
        for g, o in {"2.59": "12.197.16", "2.70": "12.243.9", "8.17": "12.224.30", "13.30": "12.17.22",
                     "17.3": "12.256.14", "9.32": "14.19.56", "14.18": "14.39.10", "3.42": "12.238.3"}.items():
            self.assertIn(o, self.epic(g), g)
        self.assertTrue({"12.231.29", "12.291.16", "12.300.14"} <= self.epic("13.13"))
        self.assertTrue({"12.293.30", "12.304.4"} <= self.epic("5.5"))

    def test_upanisads(self):
        self.assertIn("Kaṭha 2.19", self.upa("2.19"))
        self.assertIn("Kaṭha 2.18", self.upa("2.20"))
        self.assertIn("Śvetāśvatara 3.16", self.upa("13.13"))
        self.assertIn("Śvetāśvatara 3.17", self.upa("13.14"))
        self.assertIn("Kaṭha 3.10", self.upa("3.42"))
        self.assertIn("Kaṭha 2.15", self.upa("8.11"))

    def test_sources(self):
        r = U.gita_parallels("13.13")
        self.assertEqual(r["mbh_locus"], "6.35.13")
        for p in r["upanisad"]:
            path, n = p["source"].rsplit(":", 1)
            line = (U.REPO / path).read_text(encoding="utf-8").splitlines()[int(n) - 1]
            self.assertIn(p["text"], U.nfc(line))


# Gītā lines (MBh 6.23–6.40) grepped for the letters of the word, read by hand (scratchpad wsC, 2026-11-10):
# akarm- tokens: 6.24.47c akarmaṇi, 6.25.5a akarmakṛt, 6.25.8a/8c akarmaṇaḥ, 6.26.16a akarmeti, 6.26.17c akarmaṇaś,
# 6.26.18a akarma, akarmaṇi; every other -akarm- is X-karman (bhīma-, janma-, sarva-, sva-, puṇya-, indriya-).
AKARMAN_GITA = ["2.47", "3.5", "3.8", "4.16", "4.17", "4.18"]
# saṅg- tokens with ṅ (the BORI text writes sam- with ṃ: saṃgraha, saṃgamya are not saṅga); karmaphalāsaṅgaṃ (4.20) is
# karmaphala-āsaṅga and prasaṅgena (18.34) pra-saṅga, both prefixed lexemes.
SANGA_GITA = ["2.47", "2.48", "2.62", "3.9", "3.26", "4.23", "5.10", "5.11", "11.55", "12.18", "13.21", "14.6",
              "14.7", "14.15", "15.3", "15.5", "18.6", "18.9", "18.23", "18.26"]


class TestJunctions(Base):
    """Audit 2026-11-10 (sources §Usage): a-initial, short and anusvāra-written stems matched other words."""

    def forms(self, w):
        return [f for f, _ in self.sheet(w)["counts"]["epic"]["by_form"]]

    def test_akarman_is_not_x_karman(self):
        # before: 403 tokens, of which svakarma-, sarvakarma-, viśvakarmā, puṇyakarma- … and Gītā 2.43, 3.26, 4.24
        s = self.sheet("akarman")
        self.assertEqual(s["gita"]["verses"], AKARMAN_GITA)
        bad = [f for f in self.forms("akarman")
               if re.match(r"(sva|sarva|viśva|puṇya|janma|bhīma|krūra|ugra|mahā)karm", f)]
        self.assertEqual(bad, [])
        self.assertLess(s["counts"]["epic"]["tokens"], 40)
        # every counted token has a- at the start or after a fused particle (na, ca, atha: nā-, cā-, athā-)
        stem = U.to_slp("akarman")
        g, _ = U.genders_of(stem)
        hits, _ = self.ix.hits(stem, U.paradigm(stem, g))
        for i, T, c, L, R in hits:
            if c in U.COUNTED:
                self.assertTrue(T.startswith("akarm") or L in U.FUSE_PARTICLES or U.Kosha.readings(L), (T, c, L))

    def test_lexicalised_privatives_keep_their_compounds(self):
        # amarṣa ≫ marṣa, anīka ≫ nīka: harṣāmarṣa- (12.15), pāṇḍavānīkaṃ (1.2) stay theirs
        self.assertIn("12.15", self.sheet("amarṣa")["gita"]["verses"])
        self.assertIn("1.2", self.sheet("anīka")["gita"]["verses"])
        self.assertIn("3.22", self.sheet("avāpta")["gita"]["verses"])          # nān-avāptam

    def test_sanga_is_not_sam_gata(self):
        # before: top forms saṃgatāḥ 20, saṃgataḥ 17, saṃgatān 10, saṃgamaṃ 7
        s = self.sheet("saṅga")
        self.assertEqual([f for f in self.forms("saṅga") if f.startswith("saṃg")], [])
        self.assertEqual(s["gita"]["verses"], SANGA_GITA)
        self.assertIn("4.20", [r["bhg"] for r in s["gita"]["prefixed_lexemes"]])

    def test_marut_and_vasu(self):
        # Marutta (maruttasya) is another name; vaivasvata-, parvasu (parvan), vasuṃdharā are other lexemes
        # one fused token remains (maruttasyānvavāye: Marutta + anvavāye, read by no kosha entry); before: 69
        self.assertLessEqual(len([f for f in self.forms("marut") if f.startswith("marutt")]), 1)
        bad = [f for f in self.forms("vasu") if f.startswith(("vaivasvat", "parvasu", "vasuṃdhar"))]
        self.assertEqual(bad, [])
        self.assertEqual(self.sheet("vasu")["gita"]["verses"], ["7.9", "10.23", "11.6", "11.22"])

    def test_augment_after_upasarga_is_not_negation(self):
        # abhy-a-yuñjata (imperfect) was counted 19 times as "negated" a-yuñjat
        stem = U.to_slp("yuñjat")
        g, _ = U.genders_of(stem)
        _, types = self.ix.hits(stem, U.paradigm(stem, g))
        self.assertNotEqual(types.get("aByayuYjata", ("x",))[0], "negated")

    def test_glide_needs_a_word(self):
        # sv|akarma is not su + akarma, sarv|akarma not saru + akarma
        self.assertIsNone(self.ix._glide_left("sarv"))
        self.assertIsNone(self.ix._glide_left("viśv".replace("ś", "S")))
        self.assertEqual(self.ix._glide_left("apy"), "api")


class TestKinds(unittest.TestCase):
    def test_participles_and_verbs_are_classified(self):
        """Superseded 2026-11-11 (CRITIQUE_1 item 2): participles get a sheet by their own whole forms (each
        marked exact or ambiguous); verbs and function words are `unsupported`, never silently empty."""
        for w, kind in {"yuñjat": "participle", "yatat": "participle", "jñātvā": "participle",
                        "gacchat": "participle", "√yuj": "verb", "iha": "function", "api": "function",
                        "yuṣmad": "function", "mad": "function"}.items():
            self.assertEqual(U.lemma_kind(w)[0], kind, w)
            s = U.session_sheet(w)
            self.assertEqual(s["kind"], kind, w)
            if kind != "participle":
                self.assertEqual(s["status"], "unsupported", w)
                self.assertTrue(s["skipped"], w)
            else:
                self.assertIn(s["status"], ("ok", "ambiguous", "empty", "unsupported"), w)
        self.assertIn("yatate", U.lemma_kind("yatat")[1])          # the finite verb that collides

    def test_lexicalised_participles_and_at_nouns_are_nouns(self):
        for w in ("yukta", "mukta", "avyakta", "sat", "mahat", "bhagavat", "jagat", "karman", "pārtha", "tattvatas"):
            self.assertEqual(U.lemma_kind(w)[0], "noun", w)


class TestSessionSheet(Base):
    KEYS = {"lemma", "kind", "counts", "partners", "collocates", "contexts", "closest_parallel", "gita", "flags", "key",
            "status", "match", "construction", "same_construction", "brief"}

    def test_compact_and_complete(self):
        for w in ("yoga", "karman", "pārtha", "tattvatas", "āśraya", "vibhāvasu", "artha", "ātman"):
            s = U.session_sheet(w, max_chars=6000)          # the full compact form (default 1,000: the brief form)
            n = len(json.dumps(s, ensure_ascii=False))
            self.assertLessEqual(n, 6000, w)
            self.assertLessEqual(set(s) - {"gita_prefixed"}, self.KEYS, w)
            self.assertTrue({"lemma", "counts", "contexts", "gita", "flags"} <= set(s), w)
            self.assertLessEqual(len(s["contexts"]), 5)
            for c in s["contexts"] + ([s["closest_parallel"]] if s["closest_parallel"] else []):
                self.assertLessEqual(len(c["text"]), 160, (w, c["locus"]))
            e = s["counts"]["epic"]
            self.assertLessEqual(e["refrains_collapsed"]["tokens"], e["tokens"])
        s = U.session_sheet("vibhāvasu", max_chars=6000)
        self.assertEqual(s["gita"][0].split()[0], "7.9")
        self.assertEqual(s["closest_parallel"]["gita"], "7.9")

    def test_max_chars_is_a_bound(self):
        for w in ("yoga", "artha", "karman"):
            for m in (1500, 3000):
                self.assertLessEqual(len(json.dumps(U.session_sheet(w, max_chars=m), ensure_ascii=False)), m, (w, m))
        with self.assertRaises(ValueError):
            U.session_sheet("yoga", max_chars=700)
        self.assertLessEqual(len(json.dumps(U.session_sheet("yoga"), ensure_ascii=False)), U.SESSION_MAX_CHARS)

    def test_contexts_are_verbatim(self):
        src = MBH_C.read_text(encoding="utf-8")
        for c in U.session_sheet("āśraya")["contexts"]:
            for part in c["text"].strip("…").split(" / "):
                self.assertIn(part.strip("…"), U.nfc(src), c["locus"])

    def test_compound_members(self):
        # madāśraya (7.1) has no epic use of its own: āśraya's sheet carries the evidence
        for members in (["mat", "āśraya"], None):
            s = U.session_sheet("madāśraya", members, max_chars=6000)
            self.assertEqual(s["kind"], "compound", members)
            got = {m["lemma"]: m for m in s["members"]}
            self.assertIn("āśraya", got, members)
            self.assertIn("contexts", got["āśraya"])
            self.assertNotIn("mat", got)                            # a pronoun has no sheet
            self.assertLessEqual(len(json.dumps(s, ensure_ascii=False)), 6000)

    def test_duplicates_point_to_one_sheet(self):
        self.assertEqual(U.session_sheet("asaṃśayam").get("same_as"), "asaṃśaya")
        self.assertEqual(U.session_sheet("bhūya").get("same_as"), "bhūyas")
        self.assertNotIn("same_as", U.session_sheet("asaṃśaya"))

    def test_built_manifest_has_participle_sheets_by_form(self):
        """Superseded 2026-11-11: a participle's sheet counts its own whole forms only ('exact' mode)."""
        man = json.loads((U.OUT / "manifest.json").read_text(encoding="utf-8"))
        for w in ("yuñjat", "jñātvā"):
            self.assertEqual(man["sheets"][w]["kind"], "participle", w)
            self.assertEqual(man["sheets"][w]["mode"], "exact", w)
        s = U._full_sheet("yuñjat")
        self.assertEqual(set(s["counts"]["epic"]["by_position"]), {"whole"})
        amb = dict((f, o) for f, _, o in s["basis"]["ambiguous_forms"])
        self.assertTrue(any(o.startswith("tin:") for o in amb.get("yuñjate", [])))   # the verb that collides


class TestSpeed(Base):
    def test_query_under_300ms(self):
        for w in ("āśraya", "vijñāna", "śaśin", "vibhāvasu", "yoga", "buddhi"):
            t = time.time()
            U.usage_sheet(w)
            self.assertLess(time.time() - t, 0.3, w)


# ---------------------------------------------------------------- 2026-11-11: lemma-exact usage (DESIGN §2.4)
# Hand-read tokens of the 7.1–7.12 stage-4 sheets (AUDIT_SANSKRIT §5): each is another word, not the lemma.
NOT_THE_WORD = {
    "kha": ["suKam", "duHKaBAginaH", "duHKataram"],                     # sukha, duḥkha (su-, dus- + kha: prādi)
    "rājasa": ["rAjasattamaH", "tfRarAjasamam", "rAjasenApatim"],         # rāja-sattama, tṛṇa-rāja-sama, rāja-senāpati
    "rasa": ["SarasahasrARi"],                                         # śara-sahasra
    "gandha": ["ganDarvayakzarakzAMsi", "ganDarvARAM"],                  # gandharva
    "itas": ["Srutito"],                                               # śruti-taḥ
    "yoni": ["anyonyaBakzARAm"],                                       # anyonya
    "jagat": ["gajagato", "jagatIgatam"],                              # gaja-gata; jagatī
    "prabhu": ["praBUtataram"],                                        # prabhūta-tara
    "āpas": ["tatApa"],                                                # √tap, perfect
}


class TestLemmaExact(Base):
    def test_other_words_are_not_contexts(self):
        bad = []
        for lemma, toks in NOT_THE_WORD.items():
            s = self.sheet(lemma)
            ctx = {U.to_slp(c["token"]) for c in s["contexts"]}
            for t in toks:
                stem = U.to_slp(lemma)
                g, _ = U.genders_of(stem)
                _, types = self.ix.hits(stem, U.paradigm(stem, g))
                counted = types.get(t, (None,))[0] in U.COUNTED and t not in self.ix.ambiguous
                if counted or t in ctx:
                    bad.append((lemma, t, types.get(t, (None,))[0]))
        self.assertEqual(bad, [])

    def test_real_uses_stay(self):
        """khagāḥ (kha-ga, the sky-goer), tiryagyoniṣu, vītarāgātmā, jagatprabho stay counted."""
        for lemma, tok in (("kha", "KagAH"), ("yoni", "tiryagyonizu"), ("rāga", "vItarAgAtmA"), ("jagat", "jagatpraBo"),
                           ("saṅga", "saNgavarjitaH")):
            stem = U.to_slp(lemma)
            g, _ = U.genders_of(stem)
            _, types = self.ix.hits(stem, U.paradigm(stem, g))
            self.assertIn(types.get(tok, (None,))[0], U.COUNTED, (lemma, tok))

    def test_match_basis_recorded(self):
        s = self.sheet("anala")
        b = s["basis"]
        self.assertEqual(b["exact_form"] + b["analysed"] + b["ambiguous"],
                         s["counts"]["epic"]["tokens"])
        self.assertIn("analaḥ", [f for f, _, _ in b["ambiguous_forms"]])            # also √nal, laṅ
        self.assertTrue(all(c["basis"] != "ambiguous" for c in s["contexts"]))

    def test_ap_and_nr_have_sheets(self):
        """Before: 'search base shorter than 2 letters' errors, no sheet for ap (7.4 āpaḥ, 7.8 apsu) or nṛ (7.8)."""
        man = json.loads((U.OUT / "manifest.json").read_text(encoding="utf-8"))
        self.assertNotIn("ap", man["errors"])
        self.assertNotIn("nṛ", man["errors"])
        nr = U.session_sheet("nṛ", max_chars=6000)
        self.assertEqual(nr["status"], "ok")
        self.assertIn("7.8", [g.split()[0] for g in nr["gita"]])
        ap = U.session_sheet("ap", max_chars=6000)
        self.assertIn(ap["status"], ("ok", "ambiguous"))
        self.assertIn("7.4", ap["match"].get("gita_ambiguous", []))                  # āpaḥ is also āpa, āpas

    def test_gita_lines_have_text(self):
        s = U.session_sheet("vibhāvasu", max_chars=6000)
        self.assertTrue(s["gita"][0].startswith("7.9 vibhāvasau"))
        self.assertIn("tejaś cāsmi vibhāvasau", s["gita"][0])

    def test_contexts_by_construction(self):
        s = U.session_sheet("vibhāvasu", max_chars=6000, case="saptamī eka")
        self.assertTrue(s.get("same_construction"))
        self.assertTrue(all("vibhāvasau" in r["token"] or "vibhāvasā" in r["token"] for r in s["same_construction"]))
        self.assertIn("no case", U.session_sheet("vibhāvasu")["construction"])

    def test_prabha_is_not_pra_and_bha(self):
        self.assertIsNone(U.split_members("prabhā"))

    def test_status_never_hides_empty(self):
        self.assertEqual(U.session_sheet("iha")["status"], "unsupported")
        p = U.gita_parallels("7.1")
        self.assertEqual(p["status"], "empty")
        self.assertIn("Kaṭha", p["searched"])
        self.assertNotIn("lines", p)
        self.assertEqual(U.gita_parallels("2.19")["status"], "ok")


if __name__ == "__main__":
    unittest.main()
