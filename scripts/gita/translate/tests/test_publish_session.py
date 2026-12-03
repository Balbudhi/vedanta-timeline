"""publish_session.py: a session record becomes a gita-producer-v2 shard that the real chapter builder
(scripts/build_gita_chapter_reader.py) accepts. The record is synthetic (M1, the lines and the decisions are
written here) on the real 7.1 text, grammar record, Dhātupāṭha and English dictionary; the builder runs for real
on a temporary chapter directory (complete=False: no independent review file is needed)."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import contracts as K  # noqa: E402
import publish_session as P  # noqa: E402
import session as SS  # noqa: E402

B = P.B
HAVE = P.GRAMMAR.joinpath("7.1.json").exists() and P.PACKETS.joinpath("7.1.json").exists()


def first_sense(word, pos):
    ef = SS.load_source("english_facts")
    rec = ef.dictionary_record(word, pos=pos)
    for eid, lines in (rec.get("senses") or {}).items():
        if eid.startswith("wiktionary:") and lines:
            return f"{eid}#{lines[0].split(' ', 1)[0]}"
    raise unittest.SkipTest(f"no wiktionary sense for {word}")


# the 7.1 line, word by word (i: english slot, headword, pos, how)
LINE = [(0, "On me", None, None), (1, "with manas fastened", "fasten", "translate"), (2, "Pārtha", None, "keep"),
        (3, "yoga", None, "keep"), (4, "yoking", "yoke", "translate"), (5, "with me for refuge", "refuge", "translate"),
        (6, "without doubt", "doubt", "translate"), (7, "entire", "entire", "translate"), (8, "me", None, None),
        (9, "how", None, None), (10, "you will know", "know", "translate"), (11, "that", None, None),
        (12, "hear", "hear", "translate")]
POS = {"fasten": "verb", "yoke": "verb", "refuge": "noun", "doubt": "noun", "entire": "adj", "know": "verb",
       "hear": "verb"}


def grammar_overrides(rec):
    """The grammar adapter is still being built: compound type and vigraha are given here as the grammar would."""
    rec = copy.deepcopy(rec)
    for w in rec["words"]:
        c = w.get("compound")
        if isinstance(c, dict):
            c.setdefault("type", (c.get("type_candidates") or ["tatpuruṣa"])[0])
            c["vigraha"] = " ".join(m["stem"] for m in c["members"])
    return rec


def synthetic_record():
    rec = grammar_overrides(P._load(P.GRAMMAR, "7.1"))
    words = [SS.normalize_word("7.1", w) for w in rec["words"]]
    forks = []
    for w in rec["words"]:
        opts = [o for o in w.get("forks") or [] if isinstance(o, dict)]
        if len(opts) > 1:
            forks.append({"fork_id": f"7.1#{w['i']}", "ref": K.word_ref("7.1", w["i"]),
                          "options": [{"option_id": f"7.1#{w['i']}:{k}", "reading": o.get("reading"),
                                       "analysis": SS._analysis_view(o.get("analysis"))} for k, o in enumerate(opts)],
                          "why_open": None})
    content = [w for w in words if not w["closed"]]
    m1 = {"verses": [{"locus": "7.1", "construal": "Hear how you will know me entire, without doubt.",
                      "relations": [{"ref": K.word_ref("7.1", 12), "head": None, "relation": "main verb"}]}],
          "forks": [{"fork_id": "7.1#3", "chosen_option_ids": ["7.1#3:0"], "warrant": "ghañ by 3.3.18",
                     "evidence_ids": ["gram:7.1#3"]},
                    {"fork_id": "7.1#4", "chosen_option_ids": ["7.1#4:0", "7.1#4:1"], "warrant": "both hold",
                     "evidence_ids": ["gram:7.1#4"]}],
          "words": [{"ref": w["ref"], "active_senses": [{"sense_id": "s1", "text": f"the sense of {w['pada']}",
                                                         "evidence_ids": [f"lex:7.1#{w['ref']['i']}"]}],
                     "root_image": None, "names_by": "son of Pṛthā" if w["ref"]["i"] == 2 else None,
                     "rich": False} for w in content],
          "open": []}
    decisions, cited = [], {}
    for i, span, head, how in LINE:
        if how is None:
            continue
        d = {"ref": K.word_ref("7.1", i), "senses": ["s1"], "span": span, "how": how, "english": head or span,
             "pos": POS.get(head), "sense_cited": None, "candidates_checked": [], "why": "w"}
        if how == "translate":
            d["sense_cited"] = first_sense(head, POS[head])
            cited[d["sense_cited"]] = {"text": SS.load_source("english_facts").resolve_sense(d["sense_cited"])["text"]}
        decisions.append(d)
    slotted = " ".join(f"{{{i}:{t}}}" for i, t, *_ in LINE) + "."
    line = " ".join(t for _, t, *_ in LINE) + "."
    return {"passage_id": "7.1-7.1", "loci": ["7.1"], "run": "t", "status": "committed",
            "prepared": {"verses": [{"locus": "7.1", "text": rec["text"], "words": words, "forks": forks,
                                     "form_facts": {}}], "row_roots": {}},
            "m1": m1, "m2a": {"words": []}, "cited_senses": cited,
            "evidence": {**{f"lex:7.1#{w['ref']['i']}": {"layer": "lexical", "works": ["Amarakośa"]} for w in content},
                         **{f"gram:7.1#{i}": {"layer": "grammar", "works": ["Aṣṭādhyāyī"]} for i in range(13)}},
            "usage_flags": {}, "final": {"verses": [{"locus": "7.1", "line": line, "slotted": slotted, "second": None,
                                                     "decisions": decisions, "reading_ids": ["7.1#3:0", "7.1#4:0",
                                                                                             "7.1#4:1"]}]},
            "published_check": {"secondaries_consulted": ["A", "B", "C", "D", "E"], "deviations": {"7.1": []}}}, rec


def build(shard, packet_verse):
    """Run the real builder on a temporary chapter 7 holding only 7.1; returns its errors."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "packet.json").write_text(json.dumps({"schema_version": 1, "chapter": 7, "verse_count": 1,
                                                   "verses": [packet_verse]}, ensure_ascii=False), encoding="utf-8")
        (d / P.shard_name({"loci": ["7.1"]})).write_text(json.dumps(shard, ensure_ascii=False), encoding="utf-8")
        ctx = B.Ctx(chapter=7, chapter_dir=d, complete=False, run_render_contract=False)
        B.run(ctx)
        return ctx.report.errors


@unittest.skipUnless(HAVE, "grammar store or verse packets absent")
class Convert(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.record, cls.grammar = synthetic_record()
        except unittest.SkipTest:
            raise
        except Exception as e:                       # english.db missing
            raise unittest.SkipTest(f"english dictionary unavailable: {e}")
        cls.packet = P._load(P.PACKETS, "7.1")
        cls.pv = {"locus": "7.1", "iast": cls.packet["iast"], "devanagari": cls.packet["devanagari"],
                  "speaker": cls.packet["speaker"]}

    def convert(self, record=None):
        return P.convert(record or self.record, 7, grammar=lambda loc: self.grammar)

    def test_the_builder_accepts_the_shard(self):
        errs = build(self.convert(), self.pv)
        self.assertEqual(errs, [])

    def test_fields(self):
        v = self.convert()["verses"][0]
        self.assertEqual(v["english"], self.record["final"]["verses"][0]["slotted"])
        self.assertEqual((v["iast"], v["devanagari"]), (self.packet["iast"], self.packet["devanagari"]))
        w = {c["i"]: c for c in v["words"]}
        self.assertEqual(len(w), 13)
        self.assertEqual(w[4]["root"], "√yuj (rudhādi, 7U, 'yoge')")
        self.assertEqual(w[4]["root_id"], "dhatupatha.json#1070007")
        self.assertEqual(w[1]["term"]["lemma"], "manas")                 # the member manas: the owner row's term
        self.assertEqual((w[0]["word_class"], w[2]["word_class"], w[9]["word_class"]), ("pronoun", "name", "particle"))
        self.assertEqual(w[12]["wording"]["candidates"][0]["source"], "wiktionary")
        self.assertTrue(w[12]["wording"]["candidates"][0]["locus"])
        self.assertEqual(w[12]["meaning"]["lines"][0], {"cat": "lexical", "text": "the sense of śṛṇu",
                                                        "who": "Amarakośa"})
        self.assertEqual(w[12]["meaning"]["rendering"], "hear")
        f = {x["words"][0]: x for x in v["forks"]}
        self.assertEqual((f[3]["followed"], f[3]["reason_class"], f[3]["open"]), (0, 1, False))
        self.assertEqual((f[4]["reason_class"], f[4]["open"]), (4, False))        # both held by one line

    def test_a_second_line_opens_the_fork(self):
        r = copy.deepcopy(self.record)
        fv = r["final"]["verses"][0]
        fv["second"] = {"line": fv["line"].replace("yoking", "by yoking"),
                        "slotted": fv["slotted"].replace("{4:yoking}", "{4:by yoking}"), "fork_ids": ["7.1#4"],
                        "reading_ids": ["7.1#4:1"]}
        f = {x["words"][0]: x for x in self.convert(r)["verses"][0]["forks"]}
        self.assertEqual((f[4]["reason_class"], f[4]["open"], f[4]["display"]), (5, True, fv["second"]["line"]))
        self.assertEqual(build(self.convert(r), self.pv), [])

    def test_what_the_session_lacks_is_refused_by_the_builder(self):
        r = copy.deepcopy(self.record)
        del r["published_check"]                       # the chapter-end published-translation check not yet run
        errs = build(self.convert(r), self.pv)
        self.assertTrue(any("fewer than five secondaries" in e[1] for e in errs), errs)
        g = P._load(P.GRAMMAR, "7.1")                  # the real record: no vigraha yet
        errs = build(P.convert(self.record, 7, grammar=lambda loc: g), self.pv)
        self.assertTrue(any("compound lacks vigraha" in e[1] for e in errs), errs)

    def test_the_builder_really_verifies_citations(self):
        sh = self.convert()
        w = {c["i"]: c for c in sh["verses"][0]["words"]}
        w[12]["wording"]["candidates"][0]["locus"] = "sources/raw/upstream_data/english/webster1913_pg29765.txt:1"
        next(e for e in w[4]["evidence"] if e["kind"] == "sutra")["quote"] = "no such sūtra text"
        checks = {c for c, *_ in build(sh, self.pv)}
        self.assertTrue({"B4", "B2"} <= checks, checks)

    def test_only_committed_records(self):
        r = dict(self.record, status="blocked")
        with self.assertRaises(P.PublishError):
            P.convert(r, 7, grammar=lambda loc: self.grammar)

    def test_a_changed_grammar_store_is_refused(self):
        g = copy.deepcopy(self.grammar)
        g["words"][0]["pada"] = "x"
        with self.assertRaises(P.PublishError):
            P.convert(self.record, 7, grammar=lambda loc: g)

    def test_define_locus_is_the_cited_sense(self):
        sid = first_sense("hear", "verb")
        loc = P.define_locus(sid)
        t = B.Ctx(chapter=7, chapter_dir=Path(tempfile.gettempdir()), complete=False).tools()
        if not t:
            self.skipTest("prakriya lookup unavailable")
        rows = [x for x in t.english_define("hear", limit=500) if x["locus"] == loc]
        self.assertTrue(rows)
        self.assertEqual(rows[0]["definition"].split(" [under:")[0].strip(),
                         SS.load_source("english_facts").resolve_sense(sid)["text"])


if __name__ == "__main__":
    unittest.main()
