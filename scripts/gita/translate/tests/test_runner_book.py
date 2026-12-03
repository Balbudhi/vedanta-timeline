"""runner.py (Codex / Claude backends) and book.py (the whole-book driver), without model calls."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import book  # noqa: E402
import runner  # noqa: E402


class Runner(unittest.TestCase):
    def test_claude_is_tool_free_and_inlines_files(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "input.json"
            f.write_text('{"w": 1}')
            done = subprocess.CompletedProcess([], 0, json.dumps({"result": '{"ok": 1}', "usage": {"output_tokens": 3}}), "")
            with mock.patch.object(runner.subprocess, "run", return_value=done) as m:
                r = runner._claude("PROMPT", {"input.json": f}, None)
            args, kw = m.call_args
            cmd = args[0]
            self.assertEqual(cmd[cmd.index("--tools") + 1], "")
            self.assertIn("--strict-mcp-config", cmd)
            self.assertIn('==== FILE input.json ====\n{"w": 1}', kw["input"])
            self.assertEqual(r.raw, '{"ok": 1}')

    def test_backend_error_is_not_an_answer(self):
        done = subprocess.CompletedProcess([], 2, "", "Account Control: not starting")
        with mock.patch.object(runner.subprocess, "run", return_value=done):
            r = runner._claude("P", {}, None)
        self.assertEqual(r.raw, "")
        self.assertIn("Account Control", r.usage["error"])

    def test_unknown_backend(self):
        with mock.patch.object(runner, "RUNNER", "other"):
            with self.assertRaises(SystemExit):
                runner.run("x", Path("."))


class Book(unittest.TestCase):
    def test_chapters(self):
        self.assertEqual(book.chapters("1-3,12,15"), [1, 2, 3, 12, 15])
        self.assertEqual(book.chapters("18"), [18])
        with self.assertRaises(SystemExit):
            book.chapters("0-2")
        with self.assertRaises(SystemExit):
            book.chapters("19")

    def test_construe_done_needs_every_verse_accepted(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(book, "RUNS", Path(d)):
            for v in range(1, 21):
                p = Path(d) / "r" / "construe" / f"15.{v}"
                p.mkdir(parents=True)
                (p / "record.json").write_text(json.dumps({"accepted": v != 7}))
            self.assertFalse(book.done("r", "construe", 15))
            (Path(d) / "r/construe/15.7/record.json").write_text('{"accepted": true}')
            self.assertTrue(book.done("r", "construe", 15))


if __name__ == "__main__":
    unittest.main()


import mbh_usage as U  # noqa: E402


class MbhUsage(unittest.TestCase):
    def test_norm_undoes_final_sandhi_and_restores_avagraha(self):
        self.assertEqual(U.norm("bhaktāś"), "BaktAH")                  # -āś before c is -āḥ
        self.assertEqual(U.norm("bhaktāḥ"), U.norm("bhaktāś"))
        self.assertEqual(U.norm("bhakto"), "BaktaH")                   # -o before a voiced sound is -aḥ
        self.assertEqual(U.norm("agnir"), "agniH")                     # -ir is -iḥ
        self.assertEqual(U.norm("bhaktaṃ"), U.norm("bhaktam"))
        self.assertEqual(U.norm("tad"), U.norm("tat"))
        self.assertEqual(U.norm("'bhavat"), U.norm("abhavat"))
        self.assertEqual(U.norm("saṃmūḍhaḥ"), U.skey("sammUQaH"))     # either nasal spelling

    def test_endings_stay_apart(self):
        """kṛtoḥ (kṛt) is not kṛtaḥ or kṛtam (kṛta): the old fold merged all three into one key."""
        self.assertEqual(len({U.skey("kftoH"), U.skey("kftaH"), U.skey("kftam")}), 3)
        self.assertIn(U.skey("kfta"), U.keys("kftaH"))                 # kṛta āsīt: visarga dropped before a vowel
        self.assertNotIn(U.skey("kfta"), U.keys("kftam"))

    def test_same_stem(self):
        self.assertTrue(U.same_stem("aSvatTa", "aSvatTA"))             # a gender of the stem
        self.assertTrue(U.same_stem("ozaDi", "ozaDI"))
        self.assertTrue(U.same_stem("saMmUQa", "sammUQa"))
        self.assertTrue(U.same_stem("hfd", "hfdaya"))                  # 6.1.63
        self.assertFalse(U.same_stem("kft", "kfta"))
        self.assertFalse(U.same_stem("mati", "mata"))

    def _usage(self, rec, idx, lines, context=None):
        U.forms.cache_clear(); U.tokens.cache_clear(); U.lines.cache_clear()
        with mock.patch.object(U, "forms", lambda: {"x": rec}), mock.patch.object(U, "tokens", lambda: idx), \
                mock.patch.object(U, "lines", lambda: lines):
            return U.usage("x", context)

    def test_usage_counts_whole_words_outside_the_gita(self):
        idx = {U.norm("bhaktāḥ"): ["3.1.1a", "6.30.14c"], U.norm("bhaktam"): ["12.2.3c", "3.1.1a"]}
        u = self._usage({"forms": ["BaktAH", "Baktam"], "ambiguous": []}, idx, {"3.1.1a": "x", "12.2.3c": "y"})
        self.assertEqual((u["lines"], u["certain_lines"], u["shared_lines"]), (2, 2, 0))
        self.assertEqual(u["gita_lines"], 1)
        self.assertEqual(u["by_parvan"], {"3": 1, "12": 1})
        U.forms.cache_clear()
        with mock.patch.object(U, "forms", lambda: {}), mock.patch.object(U, "tokens", lambda: idx):
            self.assertIsNone(U.usage("bhakta"))

    def test_shared_counted_apart_and_excluded_named(self):
        idx = {"kftI": ["1.1.1a"], "kftaH": ["2.1.1a", "3.1.1a"], "kftam": ["4.1.1a"]}
        rec = {"v": 2, "forms": ["kftI"], "shared": {"kftaH": ["kfta"]}, "excluded": {"kftam": ["kfta"]},
               "competitors": {"kfta": 91}}
        u = self._usage(rec, idx, {l: "w" for l in ("1.1.1a", "2.1.1a", "3.1.1a", "4.1.1a")})
        self.assertEqual((u["lines"], u["certain_lines"], u["shared_lines"]), (3, 1, 2))   # 4.1.1a excluded
        self.assertIn("kṛta, 91 lines", u["shared_with"])
        self.assertIn("kṛtam", u["excluded"])

    def test_decide(self):
        """A key shared with a common competitor: shared while the lemma's own certain use is at least
        1/PLAUSIBLE of the competitor's, excluded below it; a rare competitor is ignored."""
        idx = {"aaaa": [f"1.{i}.1a" for i in range(30)], "bbbb": [f"2.{i}.1a" for i in range(5)],
               "cccc": [f"3.{i}.1a" for i in range(100)], "dddd": [f"4.{i}.1a" for i in range(5)]}
        comp = {"rare": {"bbbb", "dddd"}, "big": {"bbbb", "cccc"}}
        d = U.decide({"aaaa", "bbbb"}, comp, comp, idx)
        self.assertEqual(d["forms"], ["aaaa"])                      # certain: no common competitor shares it
        self.assertEqual(d["shared"], {"bbbb": ["big"]})            # own 30 × 10 ≥ big's 100 unshared lines
        self.assertEqual(d["competitors"], {"big": 100})            # rare: 5 lines < COMMON
        d = U.decide({"bbbb"}, comp, comp, idx)
        self.assertEqual(d["excluded"], {"bbbb": ["big"]})          # no certain use at all

    def test_examples_by_the_verse_words_and_parvan_spread(self):
        lines = {"1.1.1a": "aśvattham ūrdhvamūlam", "1.2.1a": "aśvattham x", "5.1.1a": "aśvattham y",
                 "9.1.1a": "aśvattham avyayam ūrdhvamūlam"}
        ctx = {U.norm("ūrdhvamūlam"), U.norm("avyayam")}
        with mock.patch.object(U, "lines", lambda: lines):
            self.assertEqual(U.examples(set(lines), set(), ctx, n=2), ["1.1.1a", "9.1.1a"])
            self.assertEqual(len({l.split(".")[0] for l in U.examples(set(lines), set(), None, n=3)}), 3)

    @unittest.skipUnless(U.FORMS.exists() and U.MBH.exists(), "paradigms or the Mahābhārata not present")
    def test_audit_lemmas_counted(self):
        """The 2026-11-09 audit: hṛdi occurs 111 times; apāna, manas, tejas, āviś had zero or few lines."""
        U.forms.cache_clear(); U.tokens.cache_clear(); U.lines.cache_clear()
        got = {k: U.usage(k) for k in ("hṛd", "apāna", "manas", "tejas", "āviś")}
        if any(v is None for v in got.values()):
            self.skipTest("these lemmas' paradigms are not generated")
        self.assertGreaterEqual(got["hṛd"]["lines"], 100)
        self.assertGreaterEqual(got["apāna"]["lines"], 15)
        self.assertGreaterEqual(got["manas"]["lines"], 500)
        self.assertGreaterEqual(got["tejas"]["lines"], 300)
        self.assertGreater(got["āviś"]["lines"], 0)
