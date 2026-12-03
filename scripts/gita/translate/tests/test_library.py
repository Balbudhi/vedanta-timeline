"""library.py: identities, rows from the final aligned rendering, refusal, idempotent promotion and the
consistency listing (DESIGN v2 §5.3-5.4; AUDIT_DOWNSTREAM §2 L1-L10)."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks as C  # noqa: E402
import fakes as F  # noqa: E402
import library as L  # noqa: E402


def prepared():
    return {"verses": [F.verse_71()], "layers": {}}


def states(v=None):
    v = v or F.good_verse()
    return {"7.1": {k: v[k] for k in ("primary", "second", "decisions")}}


class Identity(unittest.TestCase):
    def test_lexemes(self):
        w = {x["ref"]["i"]: x for x in F.verse_71()["words"]}
        self.assertEqual(w[4]["lexeme_id"], "dp:07.0007++")           # śatṛ: the verbal lexeme
        self.assertEqual(w[4]["construction"], "śatṛ")
        self.assertEqual(w[3]["lexeme_id"], "stem:yoga:nom")          # gha noun: its own stem
        self.assertEqual(w[5]["lexeme_id"], "dp:01.1092++")
        self.assertEqual(w[5]["construction"], "tiṅ")
        self.assertEqual(w[1]["members"][1]["lexeme_id"], "stem:manas:nom")
        self.assertEqual(L.lexeme_id({"kind": "avyaya", "stem": "api"}), "stem:api:ind")

    def test_same_string_different_roots_are_different_lexemes(self):
        """L5: the participle yan of √i is not √yat; the noun member -vid is not the verb vid."""
        yat = {"kind": "tinanta", "root": {"dp": "01.0030", "upasargas": [], "sanadi": []}}
        yan = {"kind": "krdanta", "krt": "śatṛ", "stem": "yat", "root": {"dp": "02.0040", "upasargas": [], "sanadi": []}}
        self.assertNotEqual(L.lexeme_id(yat), L.lexeme_id(yan))
        vid_noun = {"kind": "subanta", "stem": "vid"}
        vid_verb = {"kind": "tinanta", "root": {"dp": "02.0059", "upasargas": [], "sanadi": []}}
        self.assertNotEqual(L.lexeme_id(vid_noun), L.lexeme_id(vid_verb))

    def test_prefixes_in_order_and_sanadi(self):
        a = {"kind": "tinanta", "root": {"dp": "01.0001", "upasargas": ["sam", "ā"], "sanadi": ["ṇic"]}}
        b = {"kind": "tinanta", "root": {"dp": "01.0001", "upasargas": ["ā", "sam"], "sanadi": []}}
        self.assertEqual(L.lexeme_id(a), "dp:01.0001+sam,ā+ṇic")
        self.assertNotEqual(L.lexeme_id(a), L.lexeme_id(b))


class Rows(unittest.TestCase):
    def test_rows_from_the_final_aligned_rendering(self):
        rows, refused = L.rows_from_state(prepared(), states(), F.M1_GOOD, [], "r")
        self.assertEqual(refused, [])
        by = {r["occurrence"]: r for r in rows}
        self.assertEqual(sorted(by), ["7.1#1", "7.1#2", "7.1#3", "7.1#4", "7.1#5"])   # 7.1#0 mayi: closed class
        self.assertEqual(by["7.1#2"]["english"], "son of Pṛthā")       # the aligned text, not the headword 'son'
        self.assertEqual(by["7.1#2"]["headword"], "son")
        self.assertEqual(by["7.1#4"]["key_id"], "dp:07.0007++|s1|śatṛ")
        self.assertEqual(by["7.1#3"]["key_id"], "stem:yoga:nom|system|nom")
        self.assertEqual(by["7.1#1"]["occurrence"], "7.1#1")           # its own place only (L1)

    def test_member_rows(self):
        v = F.good_verse()
        v["decisions"].append(F.decision(1, "manas", "manas", how="keep", path=(1,)))
        rows, _ = L.rows_from_state(prepared(), states(v), F.M1_GOOD, [], "r")
        m = next(r for r in rows if r["occurrence"] == "7.1#1.1")
        self.assertEqual((m["lexeme_id"], m["english"]), ("stem:manas:nom", "manas"))

    def test_owner_row_breaking_rows_refused(self):
        st = states(F.good_verse(mind_in=1))
        c = C.Ctx(prepared(), m1=F.M1_GOOD, owner=C.owner_rows(F.POLICY))
        hard = C.hard_errors(st, c)
        rows, refused = L.rows_from_state(prepared(), st, F.M1_GOOD, hard, "r")
        self.assertEqual([x["row"]["occurrence"] for x in refused], ["7.1#1"])
        self.assertNotIn("7.1#1", [r["occurrence"] for r in rows])


class Promotion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.book = self.d / "book.json"
        self.rows, _ = L.rows_from_state(prepared(), states(), F.M1_GOOD, [], "r")

    def tearDown(self):
        self.tmp.cleanup()

    def promote(self, rows, **kw):
        args = {"pinned_policy_sha": "p", "current_policy_sha": "p", "pinned_book_sha": L.book_sha(self.book)}
        args.update(kw)
        return L.promote(rows, self.book, **args)

    def test_idempotent(self):
        r1 = self.promote(self.rows)
        self.assertEqual(len(r1["added"]), 5)
        text = self.book.read_text()
        r2 = self.promote(self.rows)
        self.assertEqual((r2["added"], r2["replaced"], len(r2["unchanged"])), ([], [], 5))
        self.assertEqual(self.book.read_text(), text)                  # untouched
        self.assertEqual(len(json.loads(text)["promotions"]), 1)

    def test_refused_when_policy_or_book_moved(self):
        self.assertIsNotNone(self.promote(self.rows, current_policy_sha="q")["refused"])
        pinned = L.book_sha(self.book)
        self.promote(self.rows)                                        # someone else promoted
        other = copy.deepcopy(self.rows[1])
        other.update(row_id=other["row_id"].replace("7.1#2", "7.9#0"), occurrence="7.9#0", english="child of Pṛthā")
        rep = self.promote([other], pinned_book_sha=pinned)
        self.assertIn("book library changed", rep["refused"])
        rep = self.promote([other], pinned_book_sha=pinned, rebase=True)
        self.assertEqual(rep["added"], [other["row_id"]])
        self.assertEqual(rep["conflicts"][0]["key_id"], other["key_id"])   # shown as a conflict

    def test_run_library_add_passage_is_idempotent_and_replaces(self):
        lib = L.RunLibrary(self.d / "run")
        lib.add_passage(["7.1"], self.rows)
        lib.add_passage(["7.1"], self.rows)
        self.assertEqual(len(lib.rows()), 5)
        lib.add_passage(["7.1"], self.rows[:2])
        self.assertEqual(len(lib.rows()), 2)


class Listing(unittest.TestCase):
    def row(self, occ, english, sense="s1", lex="stem:āśraya:nom"):
        return {"row_id": f"{lex}|{sense}|nom@{occ}", "key_id": f"{lex}|{sense}|nom", "lexeme_id": lex, "sense_id": sense,
                "construction": "nom", "occurrence": occ, "english": english, "how": "translate", "headword": english,
                "sense_cited": None, "why": "", "run": "r"}

    def test_listing_and_precedents(self):
        rows = {r["row_id"]: r for r in (self.row("7.1#5", "refuge"), self.row("7.29#2", "shelter"),
                                         self.row("9.18#4", "home", sense="s2"), self.row("7.4#0", "refuge"))}
        lst = L.consistency_listing(rows.values())
        self.assertEqual(len(lst), 1)                                  # s2 is a recorded sense difference
        self.assertEqual([x["english"] for x in lst[0]["renderings"]], ["refuge", "shelter"])
        self.assertEqual(L.consistency_listing(rows.values(), loci={"7.1", "7.4"}), [])
        p = L.precedents({"stem:āśraya:nom"}, rows)["stem:āśraya:nom"]
        self.assertTrue(all(x["conflict"] for x in p if x["sense_id"] == "s1"))
        self.assertIsNone(L.fixed_precedent("stem:āśraya:nom|s1|nom", rows))
        self.assertEqual(L.fixed_precedent("stem:āśraya:nom|s2|nom", rows)["english"], "home")


if __name__ == "__main__":
    unittest.main()
