"""Tests for scripts/gita/sources/english_facts.py (DESIGN.md v2 §4 "Code answers by key"; CRITIQUE_1_intent F2,
CRITIQUE_2_intent N1/N2). Real data only: english.db, etym.db, the Wiktionary index, the bridge table.

Run from scripts/gita:
    /Users/eeshan/Dev/prakriya/tmp/english/benchenv/bin/python -m unittest sources.tests.test_english_facts -v

Expected values come from the dictionaries read independently (sqlite queries on english.db/etym.db quoted in
the comments) and from the coordinator's required inclusion/exclusion lists (2026-11-11), not from the module's
output. Where the evidence does not support a required word, the test says so and the list was adjusted:
none were, for the six measured roots.
"""
from __future__ import annotations

import ast
import glob
import importlib.util
import json
import sqlite3
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("gita_english_facts", HERE.parent / "english_facts.py")
E = importlib.util.module_from_spec(_spec)
sys.modules["gita_english_facts"] = E
_spec.loader.exec_module(E)

GRAMMAR = E.REPO / "internal/gita_pipeline/sources/grammar/verses"
MISSING = E._missing()


def words(lines):
    """'yoke [noun verb] OE ġeoc' / 'unyoked [adj] = un- + yoked' → 'yoke' / 'unyoked'."""
    return [l.split(" [", 1)[0] for l in lines]


def family_words(res):
    return words(res.get("members", [])) + words(res.get("closure", []))


@unittest.skipIf(MISSING, f"sources not built: {MISSING}")
class PosNormalisation(unittest.TestCase):
    def test_labels_of_every_source(self):
        # english.db labels: wiktionary 'verb', webster 'v. t.'/'v. i.', oewn 'v'; 'a.'/'s' adjectives, 'r' adverbs
        for label, want in [("verb", "verb"), ("v. t.", "verb"), ("v. i.", "verb"), ("v", "verb"),
                            ("transitive verb", "verb"), ("v. t. & i.", "verb"), ("n.", "noun"), ("n", "noun"),
                            ("a.", "adj"), ("s", "adj"), ("adjective", "adj"), ("r", "adv"), ("adv.", "adv")]:
            self.assertEqual(E.norm_pos(label), want, label)
        self.assertIsNone(E.norm_pos("frobnicate"))

    def test_verb_lookup_reaches_webster_and_oewn(self):
        # Regression (CRITIQUE_2 N2): pos='verb' used literally missed Webster ('v. t.') and OEWN ('v').
        for label in ("verb", "v. t.", "transitive verb", "v"):
            rec = E.dictionary_record("yoke", pos=label, max_chars=0)
            srcs = {k.split(":")[0] for k in rec["senses"]}
            self.assertTrue({"wiktionary", "webster1913", "oewn2025"} <= srcs, (label, srcs))
            self.assertTrue(all(k.split("/")[1].startswith("verb") for k in rec["senses"]), rec["senses"].keys())


@unittest.skipIf(MISSING, f"sources not built: {MISSING}")
class DictionaryRecord(unittest.TestCase):
    def test_yoke_verb_present_participle(self):
        rec = E.dictionary_record("yoke", pos="verb", form="present_participle")
        self.assertEqual(rec["status"], "ok")
        # english.db inflections: yoking | yoke | wiktionary | participle,present
        self.assertEqual(rec["form"]["present_participle"], ["yoking"])
        self.assertIn("wiktionary:yoke/verb", rec["senses"])
        self.assertTrue(rec["senses"]["wiktionary:yoke/verb"][0].startswith("1 [transitive] To join"))
        # yoke v. names no PIE root itself; its chain derives from OE ġeoc, the noun's (etym.db entries 28021/28020)
        self.assertIn("yewg-", " ".join(rec["etymology"]["pie"]))
        self.assertEqual(rec["etymology"].get("pie_via"), "yoke (noun)")

    def test_yoking_is_verb_yoke_present_participle_and_noun_kept_apart(self):
        rec = E.dictionary_record("yoking")
        self.assertIn("yoke (verb, present_participle)", rec["inflection_of"])
        self.assertEqual(rec["lemma"], "yoke")
        self.assertIn("wiktionary:yoking/noun", rec["senses"])  # the noun 'yoking' is its own entry
        self.assertIn("wiktionary:yoke/verb", rec["senses"])
        self.assertNotIn("wiktionary:yoke/noun", rec["senses"])  # homograph noun yoke not mixed in

    def test_required_words_are_compact_and_complete(self):
        for w in ("yoke", "yoking", "know", "wit", "abide", "steadfast"):
            rec = E.dictionary_record(w)
            self.assertEqual(rec["status"], "ok", w)
            self.assertLessEqual(E._size(rec), 1200, w)
            self.assertIn("etymology", rec, w)
            if w == "yoking":  # CMU and Wiktionary IPA have no 'yoking' (AUDIT_ENGLISH §2.2): missing, not invented
                self.assertNotIn("stress", rec)
            else:
                self.assertIn("stress", rec, w)
            self.assertIsInstance(rec.get("zipf"), float, w)
            for eid, ss in rec["senses"].items():
                self.assertLessEqual(len(ss), 4, eid)
                self.assertEqual(len(ss), len(set(ss)), eid)  # no duplicates
            for k, v in rec.items():
                self.assertNotIn(v, (None, [], {}, ""), (w, k))  # no empty fields

    def test_steadfast_parts_and_chain(self):
        ety = E.dictionary_record("steadfast")["etymology"]
        self.assertEqual(ety["parts"], "stead + fast")
        self.assertEqual(ety["chain"], "ME stedefast < OE stedefæst < PG *stadifastuz")

    def test_shown_senses_resolve_and_are_in_dictionary_order(self):
        rec = E.dictionary_record("know", pos="verb")
        for eid, ss in rec["senses"].items():
            for s in ss:
                n, rest = s.split(" ", 1)
                full = E.resolve_sense(f"{eid}#{n}")
                self.assertIsNotNone(full, f"{eid}#{n}")
                shown = rest.split("] ", 1)[1] if rest.startswith("[") else rest
                self.assertTrue(full["text"].startswith(shown.rstrip(" …")), (eid, n))
            self.assertEqual([int(s.split(" ", 1)[0]) for s in ss], list(range(1, len(ss) + 1)))

    def test_gcide_never_repeats_webster(self):
        rec = E.dictionary_record("yoke", pos="verb", max_chars=0, max_senses=20)
        web = [s.split(" ", 1)[1] for k, ss in rec["senses"].items() if k.startswith("webster1913:") for s in ss]
        for k, ss in rec["senses"].items():
            if k.startswith("gcide:"):
                for s in ss:
                    t = s.split(" ", 1)[1]
                    self.assertFalse(any(w.startswith(t) for w in web), t)

    def test_max_senses_and_more(self):
        rec = E.dictionary_record("yoke", pos="noun", max_senses=2, max_chars=0)
        self.assertEqual(len(rec["senses"]["wiktionary:yoke/noun"]), 2)
        self.assertEqual(rec["more"]["wiktionary:yoke/noun"], 24)  # 26 Wiktionary noun senses (etym 1)

    def test_names_split_off(self):
        rec = E.dictionary_record("china", max_chars=0)
        self.assertTrue(any(n.startswith("China") for n in rec["names"]))
        self.assertFalse(any("/name" in k for k in rec["senses"]))

    def test_statuses(self):
        self.assertEqual(E.dictionary_record("zzxqvbl")["status"], "empty")
        self.assertIn("not wrong", E.dictionary_record("zzxqvbl")["note"])
        e = E.dictionary_record("entire", pos="adv")
        self.assertEqual((e["status"], e["other_pos"]), ("empty", ["adj", "noun"]))
        self.assertEqual(E.dictionary_record("yoke", pos="frobnicate")["status"], "unsupported")
        self.assertEqual(E.dictionary_record("yoke", form="aorist")["status"], "unsupported")

    def test_unattested_form_is_reported_not_invented(self):
        # english.db has Wiktionary verb senses for 'unwray' but no inflection rows (sqlite: no row with lemma='unwray')
        f = E.dictionary_record("unwray", pos="verb", form="third_singular")["form"]
        self.assertEqual(f["third_singular"], [])
        self.assertEqual(f["regular_unattested"], "unwrays")
        self.assertIn("no attested", f["note"])

    def test_resolve_sense(self):
        s = E.resolve_sense("wiktionary:yoke/verb#6")
        self.assertIn("close relationship", s["text"])
        self.assertIsNone(E.resolve_sense("wiktionary:yoke/verb#99"))
        self.assertIsNone(E.resolve_sense("nonsense"))


@unittest.skipIf(MISSING, f"sources not built: {MISSING}")
class RootFamily(unittest.TestCase):
    # Coordinator's required inclusions (2026-11-11) plus CRITIQUE_2 N1's (yoker, knower, unknowing, witting,
    # invoke). Each is checked against etym.db in the bridge's evidence (bridge_check) — all are supported.
    MUST = {
        "yuj": ["yoke", "yoked", "unyoked", "join", "junction", "conjugal", "yoker"],
        "jñā": ["know", "knowledge", "knowable", "unknowable", "ken", "cognition", "recognize", "knower", "unknowing"],
        "vid": ["wit", "wise", "wisdom", "unwitting", "witness", "witting"],
        "sthā": ["stand", "steadfast", "state", "stable", "exist"],
        "vac": ["voice", "vocal", "vocation", "invoke"],
        "śru": ["listen", "loud"],
    }
    NOISE = ["kinase", "vlogger", "game", "not", "iMac", "restaurant", "video", "clockwise", "android", "television",
             "steroid", "postcard", "restroom", "system", "cost", "review", "wight", "man", "dark", "drone"]

    def test_required_members(self):
        for root, must in self.MUST.items():
            res = E.root_family(root)
            self.assertEqual((res["status"], res["bridge"]), ("ok", "found"), root)
            self.assertTrue(res["verified"], root)
            got = family_words(res)
            for w in must:
                self.assertIn(w, got, f"{root}: {w}")

    def test_noise_rejected_everywhere(self):
        for root in self.MUST:
            got = set(family_words(E.root_family(root, cap=1000)))
            self.assertFalse(got & set(self.NOISE), (root, got & set(self.NOISE)))

    def test_no_compound_proper_or_suffix_noise_in_any_family(self):
        bad = ("wise", "oid", "like")
        for root in self.MUST:
            for w in words(E.root_family(root, cap=1000).get("closure", [])):
                self.assertTrue(w.islower() and w.isalpha(), w)
                self.assertFalse(any(w.endswith(b) and w not in ("wise", "unwise") for b in bad), w)

    def test_present_participle_filter(self):
        res = E.root_family("yuj", pos="verb", form="present_participle")
        got = words(res["members"])
        self.assertIn("yoking", got)
        self.assertIn("joining", got)
        self.assertFalse(set(got) & {"yoke", "junction", "conjugal"})
        self.assertTrue(all("present_participle" in m for m in res["members"] + res.get("closure", [])))

    def test_pos_filter(self):
        got = family_words(E.root_family("jñā", pos="noun", cap=1000))
        self.assertIn("cognition", got)
        self.assertIn("knower", got)
        self.assertNotIn("recognize", got)
        self.assertNotIn("knowable", got)

    def test_caps_native_first(self):
        res = E.root_family("sthā", cap=25)
        self.assertLessEqual(len(res["members"]), 25)
        self.assertLessEqual(len(res["closure"]), 25)
        self.assertIn("closure", res["more"])
        fam = E.load_bridge()["families"]["steh₂-"]["members"]
        native = [m["word"] for m in fam if m["native"]]
        got = words(res["members"])
        self.assertEqual(got[:len(native)], native)

    def test_homograph_member_gets_no_closure(self):
        # 'list' v. 'listen' (OE hlystan) vs 'list' v. 'enumerate': closure words could belong to either
        got = family_words(E.root_family("śru", cap=1000))
        self.assertNotIn("lister", got)
        self.assertNotIn("listless", got)  # list 'desire' (lust), another etymology

    def test_no_secure_pie_is_a_fact(self):
        for root in ("śiṣ", "sidh", "yat"):
            res = E.root_family(root)
            self.assertEqual((res["status"], res["bridge"], res["members"] if "members" in res else []),
                             ("ok", "no_secure_pie", []), root)
            self.assertIn("No secure PIE etymon", res["note"])

    def test_ambiguous_and_unknown(self):
        res = E.root_family("kṛ")
        self.assertEqual(res["status"], "ambiguous")
        self.assertEqual(E.root_family("08.0010")["bridge"], "found")
        self.assertEqual(E.root_family("kṛñ")["bridge"], "no_secure_pie")
        res = E.root_family("xyzq")
        self.assertEqual((res["status"], res["bridge"]), ("empty", "no_mapping"))
        self.assertEqual(E.root_family("yuj", pos="frobnicate")["status"], "unsupported")


@unittest.skipIf(MISSING, f"sources not built: {MISSING}")
class Bridge(unittest.TestCase):
    def test_bridge_is_clean_against_etym_db(self):
        self.assertEqual(E.bridge_check(), [])

    def test_every_root_of_ch1_and_7_1_12_has_a_row(self):
        # derived from the grammar store independently of the bridge
        files = [GRAMMAR / f"7.{i}.json" for i in range(1, 13)] + sorted(map(Path, glob.glob(str(GRAMMAR / "1.*.json"))))
        dps = set()
        for f in files:
            for w in json.loads(f.read_text(encoding="utf-8"))["words"]:
                r = (w.get("analysis") or {}).get("root")
                if isinstance(r, dict) and r.get("dp"):
                    dps.add((r["root"], r["dp"]))
        have = {(r["root"], r["dp"]) for r in E.load_bridge()["roots"]}
        self.assertEqual(dps - have, set())
        self.assertGreaterEqual(len(dps), 90)

    def test_row_semantics(self):
        b = E.load_bridge()
        for r in b["roots"]:
            if r["status"] == "no_secure_pie":
                self.assertEqual(r["pie"], [], r["root"])
            else:
                self.assertEqual(len(r["pie"]), 1, r["root"])
                if r["verified"]:
                    self.assertTrue(r["pie"][0]["evidence"], r["root"])
        rows = {(r["root"], r["dp"]): r for r in b["roots"]}
        self.assertEqual(rows[("yuj", "07.0007")]["pie"][0]["root"], "yewg-")
        self.assertEqual(rows[("jñā", "09.0043")]["pie"][0]["root"], "ǵneh₃-")
        self.assertEqual(rows[("vid", "02.0059")]["pie"][0]["root"], "weyd-")
        self.assertEqual(rows[("sthā", "01.1077")]["pie"][0]["root"], "steh₂-")
        self.assertEqual(rows[("śru", "01.1092")]["pie"][0]["root"], "ḱlew-")
        self.assertEqual(rows[("vac", "02.0058")]["pie"][0]["root"], "wekʷ-")
        # vāc's on-disk evidence is 'voice' (etym.db: "Cognate with Sanskrit वाच् (vāc)")
        self.assertIn("voice", [e["word"] for e in rows[("vac", "02.0058")]["pie"][0]["evidence"]])
        # a wrong-homonym hit is rejected, not used: bight is bhuj 'bend', not bhuj 'enjoy, protect'
        self.assertFalse(rows[("bhuj", "07.0017")]["verified"])


@unittest.skipIf(MISSING, f"sources not built: {MISSING}")
class FormationAndPhrase(unittest.TestCase):
    def test_unyoked(self):
        rec = E.formation_record("unyoked", ["un-", "yoked"])
        self.assertTrue(rec["attested"])
        self.assertIn("wiktionary:unyoked/adj", rec["as"])
        base = [p for p in rec["parts"] if p["kind"] == "base"][0]
        self.assertEqual((base["part"], base["attested"], base["category"]), ("yoked", True, "past_participle"))
        same = rec["same_affix"][0]
        self.assertEqual((same["affix"], same["base_category"]), ("un-", "past_participle"))
        self.assertGreater(same["attested_count"], 1000)
        self.assertEqual(same["label"], "attestation, not productivity")

    def test_unattested_formation_is_not_judged(self):
        rec = E.formation_record("unwisdomed", ["un-", "wisdomed"])
        self.assertEqual(rec["status"], "ok")
        self.assertFalse(rec["attested"])
        self.assertIn("not ungrammatical", rec["unattested_note"])

    def test_compound_parts(self):
        rec = E.formation_record("mind-clung", ["mind", "clung"])
        self.assertFalse(rec["attested"])
        self.assertIn("compound", rec["same_affix"][0]["note"])
        self.assertEqual(E.formation_record("x", ["x"])["status"], "unsupported")

    def test_phrases(self):
        rec = E.phrase_record("take to heart")
        self.assertEqual(rec["status"], "ok")
        self.assertTrue(any(e.startswith("wiktionary:take to heart/verb") for e in rec["entries"]))
        self.assertTrue(any("grieve over" in e for e in rec["entries"]))  # Webster's phrase sense
        self.assertFalse(any("See under" in e for e in rec["entries"]))  # cross-references dropped
        rec = E.phrase_record("yoking yoga")
        self.assertEqual(rec["status"], "empty")
        self.assertIn("not wrong", rec["note"])


@unittest.skipIf(MISSING, f"sources not built: {MISSING}")
class AnswerLookups(unittest.TestCase):
    REQ = [
        {"ref": "7.1#2", "root": "yuj", "english_form": {"pos": "verb", "form": "present_participle"},
         "candidates": ["yoke", "join"], "phrases": ["yoking yoga"]},
        {"ref": "7.1#9", "root": "jñā", "english_form": {"pos": "verb"}, "candidates": ["know", "ken"]},
        {"ref": "7.2#9", "root": "jñā", "english_form": {"pos": "verb"}, "candidates": ["know"],
         "formations": [{"form": "unknowable", "parts": ["un-", "knowable"]}]},
    ]

    def test_dedup_and_index(self):
        res = E.answer_lookups(self.REQ)
        self.assertEqual(res["status"], "ok")
        self.assertEqual(list(res["records"]).count("know|verb|"), 1)
        self.assertEqual(res["by_ref"]["7.1#9"]["candidates"], ["know|verb|", "ken|verb|"])
        self.assertEqual(res["by_ref"]["7.2#9"]["candidates"], ["know|verb|"])
        self.assertEqual(res["by_ref"]["7.1#9"]["family"], res["by_ref"]["7.2#9"]["family"])
        self.assertEqual(len(res["families"]), 2)
        self.assertIn("yoking", res["records"]["yoke|verb|present_participle"]["form"]["present_participle"])
        self.assertEqual(res["phrases"]["yoking yoga"]["status"], "empty")
        self.assertNotIn("truncated", res)
        self.assertEqual(res["chars"], E._size({k: v for k, v in res.items() if k != "chars"}))

    def test_total_cap_with_notes(self):
        res = E.answer_lookups(self.REQ, total_chars=4000)
        self.assertLessEqual(res["chars"], 4000)
        notes = [n for ns in res["truncated"].values() for n in ns]
        self.assertTrue(any("omitted" in n or "reduced" in n for n in notes))

    def test_bad_input(self):
        self.assertEqual(E.answer_lookups({"ref": 1})["status"], "unsupported")


class NoBannedMachinery(unittest.TestCase):
    def test_imports(self):
        tree = ast.parse((HERE.parent / "english_facts.py").read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.add(node.module.split(".")[0])
        self.assertFalse(names & {"ollama", "numpy", "english_select", "english_bench", "english", "torch",
                                  "sentence_transformers", "sklearn", "spacy"}, names)
        src = (HERE.parent / "english_facts.py").read_text(encoding="utf-8")
        self.assertNotIn("defs_fts", src)  # no full-text search by description


if __name__ == "__main__":
    unittest.main()
