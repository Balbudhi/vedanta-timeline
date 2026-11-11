"""Tests for scripts/gita/sources/grammar.py and grammar_sutras.py (spec §2.1; DESIGN §2.1, AUDIT_SANSKRIT §2, §7, §9).

Expected values come from the grammar study's gold (tests/data/gold_7_1-12.json, 168 padas of BhG 7.1–7.12), from
the sūtras and the lexicons named in each test (read in the prakriya sources), from AUDIT_SANSKRIT's word-by-word
check and from the lead's measured defects (2026-11-11); none is taken from the module's own output. The record
tests read the built store (internal/gita_pipeline/sources/grammar/verses, `grammar.py build`); the independence
and split tests run the grammar engine (prakriya tmp/vidyut-venv through the gitapipe worker) and are skipped when
it is absent. Run (unittest, so no pytest is needed):
    cd scripts/gita && /Users/eeshan/Dev/prakriya/tmp/vidyut-venv/bin/python -m unittest sources.tests.test_grammar -v
    (or the benchenv python; JAVA_HOME=/opt/homebrew/opt/openjdk@21)
"""
from __future__ import annotations

import difflib
import json
import re
import sys
import unittest
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.append(str(HERE.parents[1]))

import grammar as G  # noqa: E402
import grammar_sutras as GS  # noqa: E402
from gitapipe import common as C  # noqa: E402
from gitapipe import names as N  # noqa: E402

GOLD = json.loads((HERE / "data/gold_7_1-12.json").read_text(encoding="utf-8"))["verses"]
CONSTRUE = C.PIPE / "run/ch15-v10/construe"


@lru_cache(maxsize=1)
def _engine_ok() -> bool:
    try:
        import indic_transliteration  # noqa: F401  (the verse computation needs it; the Vidyut venv lacks it)
        G._default_engine()
        return True
    except Exception:  # noqa: BLE001
        return False


def needs_engine(f):
    return unittest.skipUnless(_engine_ok(), "grammar engine (Vidyut venv worker) unavailable")(f)


@lru_cache(maxsize=None)
def rec(locus: str) -> dict:
    """The built record of a verse (the real store)."""
    return G.load(locus)


def W(locus: str, pada: str, n: int = 0) -> dict:
    ws = [w for w in rec(locus)["words"] if w["pada"] == pada]
    if len(ws) <= n:
        raise AssertionError(f"{locus}: no pada {pada!r} (#{n}) in {rec(locus)['split']['padas']}")
    return ws[n]


def _norm(t: str) -> str:
    t = C.nfc(t).replace("-", "")
    return {"cid": "cit", "cin": "cit", "mat": "mad"}.get(t, t)


def _candidates(w: dict) -> list[dict]:
    if w["status"] == "checked":
        base = [w["analysis"]] + [v["analysis"] for v in w.get("variants") or []]
    else:
        base = [f["analysis"] for f in w["forks"] if f.get("analysis")]
        base += [v["analysis"] for f in w["forks"] for v in f.get("variants") or []]
    out = []
    for a in base:
        out.append(a)
        for d in a.get("derivations") or []:
            out.append({**a, "root": d["root"], "krt": d["krt"], "taddhita": d["taddhita"], "members": d["members"]})
    return out


def _stems(w):
    a = [w["analysis"]] if w["status"] == "checked" else [f["analysis"] for f in w["forks"] if f.get("analysis")]
    return {x.get("stem") for x in a}


def _cases(w):
    a = w.get("analysis") or {}
    return {(c.get("vibhakti"), bool(c.get("avyaya"))) for c in a.get("case_options") or []} or {(a.get("vibhakti"), bool(a.get("avyaya")))}


class TestSutraIndex(unittest.TestCase):
    def test_sutra_text_and_loci_match_the_sources(self):
        # read with: sed -n 895p ashtadhyayi_collated_clean.txt → लक्षणहेत्वोः क्रियायाः
        s = GS.sutra("3.2.126")
        assert s["text"] == "lakṣaṇahetvoḥ kriyāyāḥ"
        assert s["ashtadhyayi"].endswith("ashtadhyayi_collated_clean.txt:895")
        assert s["kashika"]["locus"].endswith("kashika_collated_clean.txt:1073-1073")
        assert "arjayan vasati" in s["kashika"]["text"]
        assert s["sk"]["number"] == 3103 and "hariṃ paśyanmucyate" in s["sk"]["text"]


    def test_lsk_found_by_devanagari_digits(self):
        # the LSK file writes 'लसक_८९३ = पा_१,४.४९॥' (line 5652); the old lookup searched ASCII digits
        s = GS.sutra("1.4.49")
        assert s["lsk"]["number"] == 893
        assert s["lsk"]["locus"].endswith("laghusiddhantakaumudi_collated_clean.txt:5652-5657")
        assert s["lsk"]["text"].startswith("karturīpsitatamaṃ karma")


    def test_prakriya_lookup_lsk_fixed(self):
        lk = C.import_lookup()
        assert any(x.endswith(":5652") for x in lk.sutra_lookup("1.4.49")["lsk"])


    def test_index_coverage_and_script(self):
        idx = GS._index()
        assert len(idx) == 3983
        assert sum(1 for e in idx.values() if e["kashika"]) == 3983
        assert sum(1 for e in idx.values() if e["lsk"]) >= 1260
        for e in list(idx.values())[::97]:
            for t in (e["text"], (e["kashika"] or {}).get("text"), (e["sk"] or {}).get("text")):
                assert t is None or not any("ऀ" <= ch <= "ॿ" for ch in t), (e["sutra"], t[:40])


    def test_non_sutra_codes_are_none(self):
        assert GS.sutra("1.3.3.1") is None          # a vārttika code
        assert GS.sutra("10.0498") is None          # a Dhātupāṭha code
        assert GS.sutra("9.9.9") is None


    def test_extra_meaning_rows_cite_the_right_sutras(self):
        assert GS.check_extra_meanings() == []
        rows = GS.affix_meanings("krt", "śatṛ", when="prathamā")
        assert {"3.2.124", "3.2.126"} <= {r["sutra"] for r in rows}
        assert "3.2.126" not in {r["sutra"] for r in GS.affix_meanings("krt", "śatṛ")}
        tav = {r["sutra"] for r in GS.affix_meanings("krt", "tavya")}
        assert {"3.1.96", "3.4.70", "3.3.169", "3.3.172"} <= tav
        assert {r["sutra"] for r in GS.affix_meanings("taddhita", "tasil")} >= {"5.3.7", "7.2.98"}
        assert GS.affix_meanings("krt", "no-such-affix") == []


    def test_affix_name_accepts_the_krt_dict(self):
        # defect (d): names.affix_name received the engine's dict and returned its repr
        assert N.affix_name({"name": "kvip", "engine": "kvip"}) == "kvip"
        assert N.affix_name({"name": "śatṛ", "engine": "Satf"}) == "śatṛ"
        assert N.affix_name("ghañ") == "ghañ"
        assert N.affix_name(None) is None


    def test_malformed_locus_raises(self):
        for bad in ("7", "7.x", "19.1", "7.31", "", "7.0"):
            with self.assertRaises(ValueError):
                G.verse_grammar(bad)


    def test_vowel_junction_rule(self):
        assert G._vowel_junction("ca", "aham") and G._vowel_junction("aparā", "iyam")
        assert not G._vowel_junction("sa", "vijñānam") and not G._vowel_junction("kāma", "rāga")




# ---------------------------------------------------------------- gold 7.1–7.12 (the built store)
def _match(a: dict, gd: dict) -> bool:
    if a["kind"] not in gd["kinds"]:
        return False
    if gd["stem"] and (a.get("stem") or "").replace("-", "") != gd["stem"]:
        return False
    if gd["root"] and (a.get("root") or {}).get("root") != gd["root"]:
        return False
    for f, k in [("vib", "vibhakti"), ("vac", "vacana"), ("lak", "lakara"), ("pur", "purusha"), ("pray", "prayoga")]:
        if gd[f] and a.get(k) != gd[f]:
            return False
    if gd["lin"]:
        gs = a.get("linga_options") or ([a["linga"]] if a.get("linga") else [])
        if gs and gd["lin"] not in gs:
            return False
    if gd["krt"] and (a.get("krt") or {}).get("name") != gd["krt"]:
        return False
    return True


SPECIAL = {  # the gold's notes, as checks on the analysis
    ("7.3", "yatati"): lambda a: a["kind"] == "tinanta" and a.get("voice") == "parasmaipada" and a["root"]["root"] == "yat",
    ("7.7", "mattaḥ"): lambda a: (a.get("taddhita") or {}).get("name") == "tasil" and a["taddhita"]["base"] == "asmad",
    ("7.12", "mattaḥ"): lambda a: (a.get("taddhita") or {}).get("name") == "tasil" and a["taddhita"]["base"] == "asmad",
}


def _align(r: dict, gl: list[dict]) -> dict[int, dict]:
    words = r["words"]
    a = [_norm(g["form"]) for g in gl]
    b = [_norm(w["pada"]) for w in words]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    got = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            got[blk.a + k] = words[blk.b + k]
    for i, g in enumerate(gl):
        if i not in got:
            keys = {_norm(k) for k in g["keys"]}
            hit = [w for w in words if _norm(w["pada"]) in keys]
            if hit:
                got[i] = hit[0]
    return got


def gold_scores(load=rec) -> dict:
    """{among: gold among the word's candidates, main: the word is checked and its main reading is the gold}."""
    among = main = 0
    for loc, gl in GOLD.items():
        got = _align(load(loc), gl)
        for i, gd in enumerate(gl):
            w = got.get(i)
            if w is None:
                continue
            check = SPECIAL.get((loc, gd["form"]))
            ok = (lambda a: check(a)) if check else (lambda a: _match(a, gd))
            among += any(ok(a) for a in _candidates(w))
            if w["status"] == "checked":
                a = w["analysis"]
                main += ok(a) or any(ok({**a, "root": d["root"], "krt": d["krt"], "taddhita": d["taddhita"],
                                         "members": d["members"]}) for d in (a.get("derivations") or [])[:1])
    return {"among": among, "main": main}


class TestGold(unittest.TestCase):
    def test_gold_split_and_analysis(self):
        bad = []
        for loc, gl in GOLD.items():
            got = _align(rec(loc), gl)
            for i, gd in enumerate(gl):
                w = got.get(i)
                if w is None:
                    bad.append(f"{loc} {gd['form']}: not a pada of {rec(loc)['split']['padas']}")
                    continue
                check = SPECIAL.get((loc, gd["form"]))
                cands = _candidates(w)
                if not (any(check(a) for a in cands) if check else any(_match(a, gd) for a in cands)):
                    bad.append(f"{loc} {gd['form']} ({w['status']})")
        self.assertEqual(bad, [])

    def test_gold_not_worse(self):
        # measured on the store built before this change (scratchpad before/): 168 among candidates, 153 main readings
        s = gold_scores()
        self.assertEqual(s["among"], 168)
        self.assertGreaterEqual(s["main"], 160)

    def test_record_invariants(self):
        for loc in GOLD:
            r = rec(loc)
            self.assertEqual((r["schema"], r["locus"]), (G.SCHEMA, loc))
            self.assertEqual([w["i"] for w in r["words"]], list(range(len(r["words"]))))
            for w in r["words"]:
                if w["status"] == "checked":
                    self.assertTrue(w["analysis"] and w["decode"] is not None)
                    self.assertTrue(all(f["kind"] in ("meaning", "derivation") for f in w["forks"]))
                elif w["status"] == "fork":
                    self.assertIsNone(w["analysis"])
                    self.assertGreaterEqual(len([f for f in w["forks"] if f["kind"] in ("analysis", "root")]), 2)
                for d in w["dispositions"].values():
                    self.assertTrue(d == "kept" or d.startswith("merged into") or d.startswith("dropped: "), d)
                for e in w["eliminated"]:
                    self.assertTrue(e["rule"] and e["premises"] and e["rejected"], e)
                text = json.dumps(w, ensure_ascii=False)
                self.assertEqual(C.nfc(text), text)


# ---------------------------------------------------------------- item 1: settled by rule (AUDIT_SANSKRIT §7 stage 1)
class TestSettledByRule(unittest.TestCase):
    def test_7_2_objects_of_vaksyami_and_jnatva_are_accusative(self):
        # jñānaṃ … savijñānam idaṃ vakṣyāmi: aham is vakṣyāmi's subject; a neuter nominative can be neither its subject
        # nor agree with it, so the three are accusative; yaj jñātvā: the object of the absolutive (jñā sakarmaka)
        for p in ("jñānam", "savijñānam", "idam", "yat"):
            w = W("7.2", p)
            self.assertEqual(w["status"], "checked", p)
            self.assertEqual(w["analysis"]["vibhakti"], "dvitīyā", p)
            self.assertNotIn(("prathamā", False), _cases(w), p)
        self.assertTrue(any(e["rule"] == "government.person-verb" for e in W("7.2", "savijñānam")["eliminated"]))
        self.assertTrue(any(e["rule"] == "government.absolutive-object" for e in W("7.2", "yat")["eliminated"]))
        # … and anyaj jñātavyam avaśiṣyate: the subject of the passive stays nominative (the gold)
        self.assertEqual(W("7.2", "jñātavyam")["analysis"]["vibhakti"], "prathamā")
        self.assertEqual(W("7.2", "anyat")["analysis"]["vibhakti"], "prathamā")

    def test_7_6_prabhava_not_prabhu(self):
        w = W("7.6", "prabhavaḥ")
        self.assertEqual(w["status"], "checked")
        self.assertEqual(w["analysis"]["stem"], "prabhava")
        self.assertNotIn("prabhu", {a.get("stem") for a in _candidates(w)})
        self.assertTrue(any(e["rule"] == "coordination.number" for e in w["eliminated"]))

    def test_7_4_no_verb_readings_in_the_list(self):
        for p in ("āpaḥ", "analaḥ", "vāyuḥ"):
            w = W("7.4", p)
            self.assertFalse(any(a["kind"] == "tinanta" for a in _candidates(w)), p)
        self.assertEqual(W("7.4", "analaḥ")["status"], "checked")
        self.assertEqual(W("7.4", "vāyuḥ")["analysis"]["stem"], "vāyu")

    def test_ap_after_u_final_roots_and_an_for_prabha(self):
        # 3.3.57 ṛdor ap: the lexicons' etymology (SKD 'ṛdorap 3 | 3 | 57') makes ap the main derivation
        for loc, p in (("7.6", "prabhavaḥ"), ("7.8", "praṇavaḥ")):
            self.assertEqual(W(loc, p)["analysis"]["krt"]["name"], "ap", p)
        # 3.3.106 ātaś copasarge: prabhā is pra-√bhā + aṅ; gha (masculine only) and kṛt aṇ (needs an upapada) are gone
        w = W("7.8", "prabhā")
        self.assertEqual(w["analysis"]["krt"]["name"], "aṅ")
        names = {(a.get("krt") or {}).get("name") for a in _candidates(w)}
        self.assertFalse({"gha", "aṇ"} & names)

    def test_gha_masculine_only_and_vrddhi_needs_nit(self):
        # balam (neuter) is not formed by gha (3.3.118 puṃsi); bhāva shows vṛddhi: no ac/gha without ṇic (7.2.115)
        for a in _candidates(W("7.11", "balam")):
            if (a.get("krt") or {}).get("name") == "gha":
                self.assertEqual(a.get("linga") or (a.get("linga_options") or [None])[0], "puṃliṅga", a)
        for a in _candidates(W("7.12", "bhāvāḥ")):
            k = (a.get("krt") or {}).get("name")
            if k in ("ac", "gha"):
                self.assertIn("ṇic", (a.get("root") or {}).get("sanadi") or [], a)

    def test_matup_tarap_are_affixes_not_members(self):
        for loc, p, aff in (("7.7", "parataram", "tarap"), ("7.10", "buddhimatām", "matup"), ("7.11", "balavatām", "matup")):
            w = W(loc, p)
            self.assertNotIn("members", w, p)
            for a in _candidates(w):
                self.assertFalse(set(a.get("members") or []) & {"tara", "mat", "vata", "vat", "tṛ"}, (p, a.get("members")))
            forms = {f.get("affix") for f in w["formation"]} | {(a.get("taddhita") or {}).get("name") for a in _candidates(w)}
            self.assertIn(aff, forms, p)

    def test_stems_no_lexicon_lists_are_dropped(self):
        # AUDIT_SANSKRIT §2.1 junk case options: teja, mana (same case), āsaktamana, tapa, pṛthivi, jīvabhūtā m.
        for loc, p, junk in (("7.9", "tejaḥ", "teja"), ("7.10", "tejaḥ", "teja"), ("7.4", "manaḥ", "mana"),
                             ("7.1", "āsaktamanāḥ", "āsaktamana"), ("7.9", "tapaḥ", "tapa"), ("7.9", "pṛthivyām", "pṛthivi"),
                             ("7.5", "jīvabhūtām", "jīvabhūtā"), ("7.7", "parataram", "paratṛ")):
            self.assertNotIn(junk, {a.get("stem") for a in _candidates(W(loc, p))}, (loc, p))

    def test_case_meanings_the_grammar_fixes(self):
        for p in ("sahasreṣu", "siddhānām"):
            self.assertEqual(W("7.3", p)["case_meaning"]["sutra"], "2.3.41", p)
        self.assertNotIn("case_meaning", W("7.3", "manuṣyāṇām"))       # it depends on sahasreṣu
        self.assertEqual(W("7.3", "siddhaye")["case_meaning"]["sutra"], "2.3.13")


# ---------------------------------------------------------------- item 2: genders from the Sanskrit lexicons
class TestLexiconGenders(unittest.TestCase):
    def test_no_monier_williams(self):
        src = (HERE.parent / "grammar.py").read_text(encoding="utf-8")
        self.assertNotIn("mw.json", src)
        self.assertNotIn("mw_genders", src)
        self.assertFalse((G.OUT_DIR / "mw_genders.json").exists())

    def test_kosha_index(self):
        # Amarakośa 3.3.28 'yogaḥ … ' puṃ; SKD 'yogaḥ, puṃ'; VCP 'yoga pu0'
        y = G.lexicon_entry("yoga")
        self.assertEqual(y["g"], ["puṃliṅga"])
        self.assertTrue({"Amarakośa", "Śabdakalpadruma", "Vācaspatya"} <= set(y["src"]))
        # MW gave bhūmi m./f.; Amara, SKD and VCP give strī only
        self.assertEqual(G.lexicon_gender("bhūmi"), ["strīliṅga"])
        self.assertEqual(G.lexicon_gender("manas"), ["napuṃsakaliṅga"])      # SKD 'manaḥ, [s] klī', VCP 'manas na0'
        self.assertTrue(G.lexicon_entry("samagra")["adj"])                  # Amara/SKD/VCP triṣu
        self.assertIsNone(G.lexicon_entry("teja"))                         # SKD files तेजः [स्] as tejas
        self.assertIsNone(G.lexicon_gender("no-such-stem"))
        self.assertEqual(W("7.4", "bhūmiḥ")["analysis"]["linga"], "strīliṅga")

    def test_unlisted_gender_stays_open(self):
        # a compound no lexicon lists keeps its gender open (no fallback): savijñāna is m./n. accusative
        a = W("7.2", "savijñānam")["analysis"]
        self.assertIsNone(G.lexicon_entry("savijñāna"))
        self.assertGreaterEqual(len(a.get("linga_options") or []), 2)

    def test_productive_formations_are_not_rejected_for_lacking_an_entry(self):
        for loc, p, st in (("7.2", "savijñānam", "savijñāna"), ("7.1", "āsaktamanāḥ", "āsaktamanas"),
                           ("7.7", "maṇigaṇāḥ", "maṇigaṇa")):
            self.assertIsNone(G.lexicon_entry(st))
            self.assertEqual(W(loc, p)["analysis"]["stem"], st, p)


# ---------------------------------------------------------------- item 3: roots
class TestRoots(unittest.TestCase):
    def test_siddhi_siddha_samraddhau(self):
        # Dhātupradīpa 04.0089 ṣidhu saṃrāddhau: 'siddham … siddhiḥ'; not ṣidhu gatyām 01.0450
        for p in ("siddhaye", "siddhānām"):
            self.assertEqual(W("7.3", p)["analysis"]["root"]["dp"], "04.0089", p)

    def test_dharyate_and_upadharaya_dhrn_dharane(self):
        for loc, p in (("7.5", "dhāryate"), ("7.6", "upadhāraya")):
            w = W(loc, p)
            self.assertEqual(w["status"], "checked", p)
            self.assertEqual(w["analysis"]["root"]["dp"], "01.1047", p)
            self.assertIn("ṇic", w["analysis"]["root"]["sanadi"])
            self.assertFalse(any((a.get("root") or {}).get("dp") == "09.0029" for a in _candidates(w)), p)

    def test_debatable_four_recorded(self):
        # pralaya: Kṣīrataraṅgiṇī lists 'pralayaḥ' under līṅ śleṣaṇe 04.0034; SKD 'erac 3.3.56'
        w = W("7.6", "pralayaḥ")
        self.assertEqual(w["analysis"]["root"]["dp"], "04.0034")
        self.assertIn("3.3.56", {r["sutra"] for r in w["decode"]["affix_meanings"]})
        # avaśiṣyate: śiṣyate is rudhādi śiṣḷ (07.0014); curādi śiṣa makes śeṣyate. śās stays a root fork (§7)
        w = W("7.2", "avaśiṣyate")
        roots = {(f["analysis"]["root"]["root"], f["analysis"]["root"]["dp"]) for f in w["forks"]}
        self.assertIn(("śiṣ", "07.0014"), roots)
        self.assertNotIn("10.0349", {d for _, d in roots})
        # gandha stays curādi gandha ardane (Kṣīrataraṅgiṇī, Dhātupradīpa list gandhaḥ under it)
        self.assertEqual(W("7.9", "gandhaḥ")["analysis"]["root"]["dp"], "10.0204")
        # sūtra: curādi sūtra + ac (SKD first); the Uṇādi derivation √ṣivu + ṣṭran (Uṇ 4.162) is in its formation
        f = W("7.7", "sūtre")["formation"]
        self.assertTrue(any("Uṇ 4.162" in (x.get("sutras") or []) for x in f))
        self.assertTrue({"sidh", "dhṛ", "lī", "śiṣ"} <= {d["root"] for d in G.ROOT_DECISIONS})

    def test_no_root_by_surface_resemblance(self):
        # lead 2026-11-11: nāyaka is √nī + ṇvul (VCP/SKD), not √nay; viśiṣṭa vi-√śiṣ, not √śās; kartum kṛñ karaṇe
        self.assertEqual(W("1.7", "nāyakāḥ")["analysis"]["root"]["root"], "nī")
        self.assertEqual(W("1.7", "viśiṣṭāḥ")["analysis"]["root"]["dp"], "07.0014")
        self.assertEqual(W("1.45", "kartum")["analysis"]["root"]["dp"], "08.0010")
        # svajana (sva + jana), māmaka (mama + taddhita): no lexicon names a root → none, underived
        for loc, p in (("1.45", "svajanam"), ("1.1", "māmakāḥ")):
            a = W(loc, p)["analysis"]
            self.assertIsNone(a["root"], p)
            self.assertEqual(a["root_status"], "underived", p)


# ---------------------------------------------------------------- item 4: compounds, formations, ārṣa, agreement
class TestAdded(unittest.TestCase):
    def test_compound_types(self):
        self.assertEqual(W("7.1", "āsaktamanāḥ")["compound"]["type"], "bahuvrīhi")      # manas n., the word m.
        self.assertEqual(W("7.2", "savijñānam")["compound"]["type"], "bahuvrīhi")       # sa- 2.2.28
        self.assertTrue(W("7.8", "śaśisūryayoḥ")["compound"]["type"].startswith("dvandva"))   # dual of two nouns
        self.assertTrue(W("7.4", "ahaṃkāraḥ")["compound"]["members"][0]["stem"] == "aham")
        # genuine judgements (§7): madāśraya's and kāmarāga's types stay open, with why_open
        c = W("7.1", "madāśrayaḥ")["compound"]
        self.assertTrue(c["type_candidates"] and c["why_open"])
        self.assertTrue(W("7.11", "kāmarāgavivarjitam")["compound"]["inner"]["type_candidates"])

    def test_members_with_their_own_roots(self):
        m = W("7.1", "āsaktamanāḥ")["compound"]["members"]
        self.assertEqual((m[0]["stem"], m[0]["root"]["root"], m[0]["krt"]), ("āsakta", "sañj", "kta"))

    def test_formations_with_sutras(self):
        self.assertIn("3.3.57", W("7.6", "prabhavaḥ")["formation"][0]["sutras"])
        self.assertIn("5.3.42", W("7.4", "aṣṭadhā")["formation"][0]["sutras"])
        # the lexicons' etymology (SKD 'manu … yat ṣugāgamaś ca', VCP 'manor apatyaṃ yat suk ca'): affix yat
        self.assertTrue(any("yat" in (f.get("affixes") or []) for f in W("7.3", "manuṣyāṇām")["formation"]))
        self.assertTrue(any("aṇ" in (f.get("affixes") or []) for f in W("7.1", "pārtha")["formation"]))

    def test_arsha_flag_and_agreement_in_the_word_record(self):
        self.assertEqual(W("7.3", "yatati")["arsha"]["standard_form"], "yatate")
        self.assertEqual(W("7.3", "yatatām")["arsha"]["standard_form"], "yatamānānām")
        self.assertTrue(W("7.10", "sanātanam")["agreement"])


# ---------------------------------------------------------------- item 5: residual forks
class TestResidualForks(unittest.TestCase):
    def test_no_engine_ids_and_every_fork_says_why(self):
        for loc in GOLD:
            for w in rec(loc)["words"]:
                for f in w["forks"]:
                    self.assertNotRegex(f.get("warrant") or "", r"engine analysis|g-[0-9a-f]{8}", (loc, w["pada"]))
                    self.assertTrue(f.get("why_open"), (loc, w["pada"], f["kind"]))
                for o in w["open"]:
                    self.assertTrue(o["why_open"] and len(o["options"]) >= 2, (loc, w["pada"]))
                a = w.get("analysis") or {}
                keys = [(c.get("stem"), c.get("vibhakti"), c.get("vacana"), c.get("avyaya")) for c in a.get("case_options") or []]
                self.assertEqual(len(keys), len(set(keys)), (loc, w["pada"]))

    def test_genuine_judgements_remain(self):
        # AUDIT_SANSKRIT §7 'model judgement' items that are grammatical alternatives in the record
        roots = {f["analysis"]["root"]["root"] for f in W("7.2", "vakṣyāmi")["forks"]}
        self.assertEqual(roots, {"vac", "vah"})
        self.assertEqual({f["analysis"]["prayoga"] for f in W("7.2", "avaśiṣyate")["forks"]}, {"karmaṇi", "karmakartari"})
        self.assertEqual(W("7.12", "te")["status"], "fork")
        self.assertEqual({c[0] for c in _cases(W("7.2", "te"))}, {"caturthī", "ṣaṣṭhī"})
        self.assertEqual({c[0] for c in _cases(W("7.8", "śaśisūryayoḥ"))}, {"ṣaṣṭhī", "saptamī"})
        self.assertIn(("prathamā", False), _cases(W("7.2", "bhūyaḥ")))
        self.assertIn((None, True), _cases(W("7.2", "bhūyaḥ")))
        self.assertTrue(W("7.5", "yayā")["case_meaning"]["open"])                   # agent or instrument
        self.assertEqual({c[0] for c in _cases(W("7.6", "bhūtāni"))}, {"prathamā", "dvitīyā"})   # the iti clause
        self.assertEqual({f["kind"] for f in W("7.1", "yuñjan")["forks"]}, {"meaning"})        # lakṣaṇa / hetu

    def test_impossible_options_gone(self):
        self.assertNotEqual(W("7.3", "siddhaye")["analysis"]["root"]["dp"], "01.0450")
        self.assertFalse(any((a.get("root") or {}).get("root") == "dhṝ" for a in _candidates(W("7.6", "upadhāraya"))))
        self.assertFalse(any(a["kind"] == "tinanta" for a in _candidates(W("7.4", "āpaḥ"))))
        self.assertTrue(all(w["status"] == "checked" for w in rec("7.1")["words"]))


# ---------------------------------------------------------------- the lead's measured word-list errors (2026-11-11)
class TestWordList(unittest.TestCase):
    def test_particle_cit(self):
        for loc in ("7.3", "7.7"):
            ws = [w for w in rec(loc)["words"] if w["pada"] in ("cid", "cin", "cit")]
            self.assertTrue(ws)
            self.assertTrue(all(w["pada"] == "cit" and w["analysis"]["stem"] == "cit" for w in ws), loc)

    def test_citation_forms(self):
        self.assertIn("śūrāḥ", rec("1.4")["split"]["padas"])
        self.assertIn("bhīmārjunasamāḥ", rec("1.4")["split"]["padas"])
        self.assertIn("śūrāḥ", rec("1.9")["split"]["padas"])
        self.assertIn("saṃjñārtham", rec("1.7")["split"]["padas"])           # BORI saṃjñārthaṃ, not sanjñā
        self.assertIn("tat", rec("1.10")["split"]["padas"])                  # pausa: a final stop is voiceless (8.4.56)

    def test_sandhi_decides_vocative(self):
        # 2.4 madhusūdana | iṣubhiḥ: at the pause a visarga stays (8.3.15), so it is the vocative
        self.assertEqual(W("2.4", "madhusūdana")["analysis"]["vibhakti"], "sambodhana")
        # 7.5 mahābāho yayā: a lost -oḥ would be -or before a voiced sound (8.2.66)
        self.assertEqual(W("7.5", "mahābāho")["analysis"]["vibhakti"], "sambodhana")


# ---------------------------------------------------------------- no commentary before the witness stage
class TestNoCommentary(unittest.TestCase):
    def test_source_reads_no_commentary(self):
        src = (HERE.parent / "grammar.py").read_text(encoding="utf-8")
        for name in ("_commentary_sources", "gloss_lookup", "clauses_of", "_quotes_mula", "gloss_decision ="):
            self.assertNotIn(name, src)
        for loc in GOLD:
            self.assertFalse(any(w.get("gloss_decision") for w in rec(loc)["words"]))
            for t in rec(loc)["split"]["tokens"]:
                self.assertFalse(any(s.startswith("commentator") for s in t["sources"]), t)

    @needs_engine
    def test_commentary_cannot_change_the_output(self):
        """The record is the same when the commentary store is unreadable and when the engine's commentator split
        proposals are replaced by garbage."""
        lk = C.import_lookup()
        saved = {n: getattr(lk, n) for n in ("_commentary_sources", "gloss_lookup") if hasattr(lk, n)}

        def boom(*a, **k):
            raise RuntimeError("commentary store read")
        eng = G._default_engine()
        want = {}
        for loc in ("7.1", "7.5", "2.4"):                # the record computed with the commentaries in place
            want[loc] = G.verse_grammar(loc)
            want[loc]["provenance"].pop("seconds", None)
        kit = getattr(eng.o, "grammar", None)            # in-process engine (Vidyut venv): no commentator proposals
        vocab = getattr(kit, "_commentator_vocab", None)
        raw = None
        try:
            if kit is not None and vocab is not None:
                kit._commentator_vocab = lambda ch, v: {}
            for n in saved:
                setattr(lk, n, boom)
            raw = eng.o.worker.call if getattr(eng.o, "worker", None) else None
            if raw:
                def call(op, *args):
                    res = raw(op, *args)
                    if op == "split":
                        res = [dict(c, tokens=["x", "y"]) if all(str(s).startswith("commentator") for s in c.get("sources") or [])
                               else c for c in res]
                    return res
                eng.o.worker.call = call
            for loc in ("7.1", "7.5", "2.4"):
                got = G.verse_grammar(loc)
                got["provenance"].pop("seconds", None)
                self.assertEqual(json.dumps(got, ensure_ascii=False, sort_keys=True),
                                 json.dumps(want[loc], ensure_ascii=False, sort_keys=True), loc)
        finally:
            for n, f in saved.items():
                setattr(lk, n, f)
            if raw:
                eng.o.worker.call = raw
            if kit is not None and vocab is not None:
                kit._commentator_vocab = vocab


# ---------------------------------------------------------------- earlier measured defects (audit 2026-11-10)
class TestEarlierDefects(unittest.TestCase):
    def test_measured_split_defects_fixed(self):
        pad = {loc: rec(loc)["split"]["padas"] for loc in GOLD}
        self.assertIn("madāśrayaḥ", pad["7.1"])
        self.assertIn("jñātvā", pad["7.2"])
        self.assertEqual(pad["7.2"][pad["7.2"].index("na") + 1], "iha")
        self.assertEqual(pad["7.4"][pad["7.4"].index("iti") + 1], "iyam")
        self.assertTrue({"aparā", "iyam", "mahābāho", "yayā"} <= set(pad["7.5"]))
        self.assertTrue({"kaunteya", "prabhā"} <= set(pad["7.8"]))
        self.assertTrue({"ca", "aham", "kāmarāgavivarjitam", "dharmāviruddhaḥ", "bharatarṣabha"} <= set(pad["7.11"]))

    def test_measured_analysis_defects_fixed(self):
        for loc, p in (("7.4", "ca"), ("7.2", "na"), ("7.8", "aham")):
            self.assertEqual(W(loc, p)["status"], "checked")
        self.assertEqual(W("7.3", "vetti")["analysis"]["kind"], "tinanta")
        self.assertIsNone(W("7.1", "mām")["analysis"]["linga"])
        y = W("7.3", "yatatām")
        self.assertTrue(any((a.get("krt") or {}).get("name") == "śatṛ" for a in _candidates(y)))
        self.assertTrue(all(a.get("prayoga") != "karmakartari" for a in _candidates(W("7.5", "dhāryate"))))
        yj = W("7.1", "yuñjan")
        self.assertIn("3.2.126", {r["sutra"] for r in yj["decode"]["affix_meanings"]})
        self.assertTrue(all("napuṃsakaliṅga" not in (a.get("linga_options") or [a.get("linga")]) for a in _candidates(yj)))

    def test_decode_joins_text(self):
        w = W("7.2", "jñātvā")
        steps = {s["sutra"]: s for s in w["decode"]["steps"]}
        self.assertEqual(steps["3.4.21"]["text"], "samānakartṛkayoḥ pūrvakāle")
        self.assertTrue(steps["3.4.21"]["kashika"].endswith(":1360-1360"))
        self.assertIn("bhuktvā vrajati", rec("7.2")["sutra_texts"]["3.4.21"]["kashika"]["text"])

    def test_vocatives_and_closed_classes(self):
        for loc in ("5.3", "3.28", "18.1"):
            w = W(loc, "mahābāho")
            self.assertEqual((w["status"], w["analysis"]["stem"], w["analysis"]["vibhakti"]), ("checked", "mahābāhu", "sambodhana"))
        for loc, first in (("2.45", "bhava"), ("10.42", "tava"), ("6.46", "bhava")):
            p = rec(loc)["split"]["padas"]
            self.assertEqual(p[p.index(first) + 1], "arjuna", loc)
        r = rec("2.47")
        self.assertTrue(W("2.47", "cana")["analysis"]["avyaya"])
        bh = W("2.47", "bhūḥ")
        self.assertEqual((bh["analysis"]["kind"], bh["analysis"]["lakara"]), ("tinanta", "luṅ"))
        self.assertEqual(W("2.47", "karmaṇi")["analysis"]["stem"], "karman")
        self.assertNotIn("astin", _stems(W("7.7", "asti")))
        self.assertEqual(W("6.11", "ati")["status"], "checked")
        _ = r

    def test_compound_members(self):
        self.assertEqual(W("7.1", "āsaktamanāḥ").get("members"), ["āsakta", "manas"])
        self.assertIn("āśraya", W("7.1", "madāśrayaḥ").get("members") or [])
        self.assertEqual(W("7.11", "kāmarāgavivarjitam").get("members"), ["kāma", "rāga", "vivarjita"])
        self.assertNotIn("members", W("7.1", "yogam"))

    def test_pada_starts(self):
        toks = [t for t in G._bori(2, 47)["iast"].replace("|", " ").split() if t]
        self.assertEqual([toks[i] for i in sorted(G._pada_starts(G._bori(2, 47)["iast"]))], ["karmaṇy", "mā", "mā", "mā"])

    def test_vowel_junction_rule(self):
        self.assertTrue(G._vowel_junction("ca", "aham") and G._vowel_junction("aparā", "iyam"))
        self.assertFalse(G._vowel_junction("sa", "vijñānam") or G._vowel_junction("kāma", "rāga"))

    @needs_engine
    def test_code_particle_split_spares_known_words(self):
        eng = G._default_engine()
        for w in ("mahābāho", "jñeyam", "aprameyam"):
            self.assertEqual(G._particle_splits(w, eng), [], w)
        self.assertIn(["na", "eva"], G._particle_splits("naiva", eng))
        self.assertIn(["ca", "enam"], G._particle_splits("cainam", eng))


# ---------------------------------------------------------------- follow-up: derivations (WORK_grammar.md)
# Expected values from the sūtras and the lexicon lines named in each comment (read in the prakriya sources and the
# lexical store), and from the M1 call's open list (run/ch7-v2a 7.1-7.3, 01-M1.a0.raw.txt): every item it asked for.
KINDS = {"kṛt", "taddhita", "uṇādi", "samāsa", "none", "unknown"}


def D(locus: str, pada: str) -> dict:
    return W(locus, pada)["analysis"]["derivation"]


def M(locus: str, pada: str, stem: str) -> dict:
    return next(m for m in W(locus, pada)["compound"]["members"] if m["stem"] == stem)


def ids(d: dict) -> list[str]:
    return [x["id"] for x in d.get("sutras") or []]


class TestDerivations(unittest.TestCase):
    def test_compound_members_have_their_own_derivations(self):
        # āsakta: ā + √sañj (ṣañja saṅge 01.1142) + kta, 3.2.102 niṣṭhā (SKD 'āṅ + sañja + kta')
        d = M("7.1", "āsaktamanāḥ", "āsakta")["derivation"]
        self.assertEqual((d["kind"], d["affix"], d["root"]["dp"], d["root"]["upasargas"]), ("kṛt", "kta", "01.1142", ["āṅ"]))
        self.assertIn("3.2.102", ids(d))
        # manas: √man + asun, an Uṇādi affix (SKD 'man + uṇā0 4 | iti asun'); Uṇ 4.188 sarvadhātubhyo 'sun is pāda 4's
        # general sūtra for asun; the engine has no asun, so the source is the lexicon
        d = M("7.1", "āsaktamanāḥ", "manas")["derivation"]
        self.assertEqual((d["kind"], d["affix"], d["root"]["dp"]), ("uṇādi", "asun", "04.0073"))
        self.assertEqual(d["source"], "lexicon:Śabdakalpadruma")
        self.assertIn("Uṇ 4.188", ids(d))
        # āśraya: ā + √śri (śriñ sevāyām 01.1044) + ac by 3.3.56 erac (SKD 'āṅ + śri + ac'); khal (3.3.126 needs
        # īṣat/dus/su) and gha are the engine's other derivations, not the lexicons'
        d = M("7.1", "madāśrayaḥ", "āśraya")["derivation"]
        self.assertEqual((d["kind"], d["affix"], d["root"]["dp"], d["intro"]), ("kṛt", "ac", "01.1044", "3.3.56"))
        self.assertEqual({x["affix"] for x in d["excluded"]}, {"khal", "gha"})
        # saṃśaya: sam + √śī (śīṅ svapne 02.0026) + ac, 3.3.56 (SKD 'saṃ + śī + ac')
        d = M("7.1", "asaṃśayam", "saṃśaya")["derivation"]
        self.assertEqual((d["affix"], d["root"]["dp"], d["root"]["upasargas"], d["intro"]), ("ac", "02.0026", ["sam"], "3.3.56"))
        # vijñāna: vi + √jñā + lyuṭ, 3.3.115 (SKD 'vi + jñā + lyuṭ')
        d = M("7.2", "savijñānam", "vijñāna")["derivation"]
        self.assertEqual((d["affix"], d["root"]["dp"], d["intro"]), ("lyuṭ", "09.0043", "3.3.115"))
        # the first members that no affix forms: mad (7.2.98), nañ (2.2.6), sa for saha (6.3.82)
        self.assertEqual(M("7.1", "madāśrayaḥ", "mat")["derivation"]["kind"], "none")
        self.assertIn("2.2.6", M("7.1", "asaṃśayam", "a")["derivation"]["note"])
        self.assertIn("6.3.82", M("7.2", "savijñānam", "sa")["derivation"]["note"])
        # agra (in ekāgra, nāsikāgra): the Uṇādi vṛtti derives it under Uṇ 2.29 ṛjrendrāgra…; root left with options
        d = M("6.13", "nāsikāgram", "agra")["derivation"]
        self.assertEqual((d["kind"], ids(d)), ("uṇādi", ["Uṇ 2.29"]))

    def test_taddhitas(self):
        # pārtha: pṛthā + aṇ by 4.1.112 śivādibhyo 'ṇ (VCP 'pṛthāyāḥ kuntyā apatyam śivā0 aṇ'), under 4.1.92
        # tasyāpatyam; vṛddhi 7.2.117 taddhiteṣv acām ādeḥ; the engine derives it
        d = D("7.1", "pārtha")
        self.assertEqual((d["kind"], d["base"], d["affix"], d["intro"], d["source"]), ("taddhita", "pṛthā", "aṇ", "4.1.112", "engine"))
        self.assertIn("7.2.117", ids(d))
        self.assertIn("4.1.92", [m["id"] for m in d["meaning_sutra"]])
        self.assertIn("lexicon:Vācaspatya", d["agrees"])
        # manuṣya: manu + yat with ṣuk by 4.1.161 manor jātāv añyatau ṣuk ca (SKD 'manu … yat ṣugāgamaś ca')
        d = D("7.3", "manuṣyāṇām")
        self.assertEqual((d["base"], d["affix"], d["intro"]), ("manu", "yat", "4.1.161"))
        # tattvatas: tattva + tasi, 5.4.44 (vārttika there: ādyādibhya upasaṃkhyānam); tattva: tad + tva, 5.1.119
        d = D("7.3", "tattvataḥ")
        self.assertEqual((d["base"], d["affix"], d["intro"]), ("tattva", "tasi", "5.4.44"))
        self.assertTrue(any("ādyādibhya" in v for v in d["varttikas"]))
        self.assertEqual((d["base_derivation"]["affix"], d["base_derivation"]["intro"]), ("tva", "5.1.119"))
        # aśeṣatas: aśeṣa + tasi; aśeṣa: nañ + śeṣa (VCP 'na0 ta0', SKD 'nāsti śeṣo yasya'); śeṣa ← √śiṣ 07.0014, the
        # root of avaśiṣyate: the echo is visible
        d = D("7.2", "aśeṣataḥ")
        self.assertEqual((d["base"], d["affix"], d["intro"]), ("aśeṣa", "tasi", "5.4.44"))
        b = d["base_derivation"]
        self.assertEqual((b["kind"], b["base"]), ("samāsa", ["a", "śeṣa"]))
        self.assertEqual({c["type"].split(" ")[0] for c in b["compound_type_candidates"]}, {"nañ-tatpuruṣa", "bahuvrīhi"})
        self.assertEqual(b["members"][1]["derivation"]["root"]["dp"], "07.0014")
        ech = W("7.2", "aśeṣataḥ")["analysis"]["root_echoes"]
        self.assertTrue(any(e["with"] == "avaśiṣyate" and e["dp"] == "07.0014" and e["same_entry"] for e in ech))
        # bhūyas: bahu + īyasun, 5.3.57; bahu → bhū by 6.4.158 bahor lopo bhū ca bahoḥ (VCP 'atiśayena bahuḥ īyasun')
        d = D("7.2", "bhūyaḥ")
        self.assertEqual((d["base"], d["affix"], d["intro"]), ("bahu", "īyasun", "5.3.57"))
        self.assertIn("6.4.158", ids(d))

    def test_compound_types_with_vigraha(self):
        c = W("7.1", "āsaktamanāḥ")["compound"]          # manas n., the word m.: 2.4.26 excludes the tatpuruṣas
        self.assertEqual(c["type"], "bahuvrīhi")
        live = [x for x in c["compound_type_candidates"] if "excluded" not in x]
        self.assertEqual([(x["type"], x["vigraha"]) for x in live], [("bahuvrīhi", "āsaktam manaḥ yasya saḥ")])
        self.assertTrue(any("2.4.26" in x.get("excluded", "") for x in c["compound_type_candidates"]))
        c = W("7.1", "madāśrayaḥ")["compound"]           # §7: open, both vigrahas grammatical
        self.assertNotIn("type", c)
        self.assertEqual({(x["type"], x["vigraha"]) for x in c["compound_type_candidates"]},
                         {("ṣaṣṭhī-tatpuruṣa", "mama āśrayaḥ"), ("bahuvrīhi", "aham āśrayaḥ yasya saḥ")})
        c = W("7.1", "asaṃśayam")["compound"]
        t = {x["type"]: x for x in c["compound_type_candidates"]}
        self.assertEqual(t["nañ-tatpuruṣa"]["stated_by"], ["lexicon:Vācaspatya"])        # VCP 'abhāve na0 ta0'
        self.assertIn("naño", t["bahuvrīhi (nañ)"]["sutra"])                              # the vārttika under 2.2.24
        c = W("7.2", "savijñānam")["compound"]
        self.assertEqual(c["type"], "bahuvrīhi")
        self.assertTrue(c["compound_type_candidates"][0]["vigraha"].startswith("vijñānena saha"))
        # mahā is mahat only in a samānādhikaraṇa compound (6.3.46): no ṣaṣṭhī-tatpuruṣa or dvandva
        live = [x["type"] for x in W("7.5", "mahābāho")["compound"]["compound_type_candidates"] if "excluded" not in x]
        self.assertEqual(sorted(live), ["bahuvrīhi", "karmadhāraya"])

    def test_case_roles_with_governor(self):
        cr = W("7.3", "siddhaye")["case_role"]            # vārttika under 2.3.13: tādarthye caturthī
        self.assertTrue(cr["settled"])
        self.assertEqual((cr["candidates"][0]["role"].split(":")[0], cr["candidates"][0]["governor"]["pada"]), ("tādarthya", "yatati"))
        for p in ("sahasreṣu", "siddhānām"):               # 2.3.41 yataś ca nirdhāraṇam: the group kaḥ is singled out of
            x = W("7.3", p)["case_role"]["candidates"][0]
            self.assertEqual((x["sutra"], x["governor"]["pada"]), ("2.3.41", "kaḥ"))
        cr = W("7.5", "yayā")["case_role"]                # instrumental with the passive dhāryate: agent or means
        self.assertFalse(cr["settled"])
        self.assertEqual({x["role"].split(":")[0] for x in cr["candidates"]}, {"kartṛ", "karaṇa"})
        self.assertEqual({x["governor"]["pada"] for x in cr["candidates"]}, {"dhāryate"})
        cr = W("7.2", "te")["case_role"]                  # dative/genitive form: the role is a candidate, not settled
        self.assertFalse(cr["settled"])
        self.assertEqual(cr["candidates"][0]["governor"]["pada"], "vakṣyāmi")
        x = W("7.1", "yogam")["case_role"]                # karman of the transitive participle yuñjan (1.4.49, 2.3.2)
        self.assertEqual((x["settled"], x["candidates"][0]["governor"]["pada"]), (True, "yuñjan"))

    def test_never_invented(self):
        """Every derivation has a known kind and source; a lexicon-sourced one names its affix in the lexicon's own
        line; an engine-sourced kṛt names a root; nothing derives a stem no source derives (virāṭa → unknown)."""
        n = 0
        for loc in [f"7.{v}" for v in range(1, 13)] + [f"1.{v}" for v in range(1, 48)]:
            for w in rec(loc)["words"]:
                ds = [w["analysis"].get("derivation")] if w.get("analysis") else []
                ds += [m.get("derivation") for m in (w.get("compound") or {}).get("members") or []]
                for d in ds:
                    if not d:
                        continue
                    n += 1
                    self.assertIn(d["kind"], KINDS, (loc, w["pada"]))
                    self.assertTrue(d["source"] in ("engine", "rule", "unknown", "split word list")
                                    or d["source"].startswith("lexicon:"), (loc, w["pada"], d["source"]))
                    if d["source"].startswith("lexicon:") and d.get("affix"):
                        self.assertIn(d["affix"], d["text"], (loc, w["pada"]))
                    if d["kind"] == "unknown":
                        self.assertEqual(d["source"], "unknown")
        self.assertGreater(n, 500)
        self.assertEqual(D("1.4", "virāṭaḥ")["kind"], "unknown")

    def test_grammar_line_carries_the_new_fields(self):
        sys.path.insert(0, str(HERE.parents[1] / "translate"))
        from translate import session as S
        line = S.grammar_line(W("7.1", "āsaktamanāḥ")["analysis"])
        for want in ("compound bahuvrīhi", "āsaktam manaḥ yasya saḥ", "member manas: uṇādi asun", "Uṇ 4.188", "3.2.102"):
            self.assertIn(want, line)
        self.assertIn("tādarthya", S.grammar_line(W("7.3", "siddhaye")["analysis"]))
        line = S.grammar_line(W("7.2", "aśeṣataḥ")["analysis"])
        for want in ("taddhita tasi on aśeṣa", "5.4.44", "07.0014", "root echo", "avaśiṣyate"):
            self.assertIn(want, line)
        self.assertIn("taddhita aṇ on pṛthā, 4.1.112", S.grammar_line(W("7.1", "pārtha")["analysis"]))
        self.assertIn("compound type open", S.grammar_line(W("7.1", "madāśrayaḥ")["analysis"]))

    def test_nominal_roots_need_a_derivation(self):
        """Bridge review 2026-11-11: a lexicon token that is the stem's own upasarga is no root (abhihita is abhi +
        √dhā, avaṣṭabhya ava + √stambh); a verbal kṛt keeps a root the engine derives it from; a compound member's
        root is its derivation's (saha has none)."""
        self.assertTrue(G._prefix_as_root("abhihita", "abhi~") and G._prefix_as_root("avaṣṭabhya", "ava~"))
        self.assertEqual(W("2.39", "abhihitā")["analysis"]["root"]["root"], "dhā")
        self.assertEqual(W("16.9", "avaṣṭabhya")["analysis"]["root"]["dp"], "09.0007")
        m = next(m for m in W("3.10", "sahayajñāḥ")["compound"]["members"] if m["stem"] == "saha")
        self.assertNotIn("root", m)
        for loc in [f"7.{v}" for v in range(1, 13)] + [f"1.{v}" for v in range(1, 48)]:
            for w in rec(loc)["words"]:
                for m in (w.get("compound") or {}).get("members") or []:
                    if m.get("root"):
                        self.assertEqual(m["root"]["dp"], (m["derivation"].get("root") or {}).get("dp"), (loc, m["stem"]))


class TestLeadDecisions(unittest.TestCase):
    """Lead 2026-11-11: no verb reading chosen over a nominal one without a rule; roots open unless one source
    states one; bhīmārjunasamāḥ."""
    def test_verb_never_wins_by_preference(self):
        w = W("13.5", "pañca")                      # pañcan nom. pl. (1.1.24, 7.1.22, 8.2.7) beside ca in a list
        self.assertEqual((w["status"], w["analysis"]["stem"]), ("checked", "pañcan"))
        self.assertIn("coordination.ca-like-items", [e["rule"] for e in w["eliminated"]])
        w = W("6.40", "tāta")                       # the clause has gacchati with its subject kaś cit
        self.assertEqual(w["analysis"]["vibhakti"], "sambodhana")
        self.assertIn("clause.one-finite-verb", [e["rule"] for e in w["eliminated"]])
        for loc, p in (("8.4", "vara"), ("13.12", "jñeyam")):   # no rule decides: both readings, with why_open
            w = W(loc, p)
            self.assertEqual(w["status"], "fork", p)
            kinds = {f["analysis"]["kind"] == "tinanta" for f in w["forks"]}
            self.assertEqual(kinds, {True, False}, p)
            self.assertIn("finite verb and a nominal", w["forks"][0]["why_open"])

    def test_bhimarjunasamah(self):
        w = W("1.4", "bhīmārjunasamāḥ")            # 1.2.48: no masculine -samā; sama, plural with śūrāḥ
        a = w["analysis"]
        self.assertEqual((a["stem"], a["vacana"], w["members"]), ("bhīmārjunasama", "bahuvacana", ["bhīma", "arjuna", "sama"]))
        self.assertIn("sutra.1.2.48-gostriyor-upasarjanasya", [e["rule"] for e in w["eliminated"]])

    def test_roots_open_unless_one_source_states_one(self):
        rc = W("2.6", "jayema")["analysis"]["root_choice"]      # ji 01.0642 and 10.0324 both derive it; no source names one
        self.assertEqual(rc["status"], "open")
        self.assertEqual({o["dp"] for o in rc["options"]}, {"01.0642", "10.0324"})
        self.assertTrue(all(o["source"] for o in rc["options"]))
        sys.path.insert(0, str(HERE.parents[1] / "translate"))
        from translate import session as S
        self.assertIn("root open:", S.grammar_line(W("2.6", "jayema")["analysis"]))
        rc = W("1.7", "viśiṣṭāḥ")["analysis"]["root_choice"]    # śiṣḷ named by the lexicons, śās not: stated
        self.assertEqual((rc["status"], rc["main"]), ("stated", "07.0014"))
        d = M("7.1", "āsaktamanāḥ", "āsakta")["derivation"]    # a member's root carries its sources
        self.assertIn("engine", d["root_choice"]["options"][0]["source"])


if __name__ == "__main__":
    unittest.main()
