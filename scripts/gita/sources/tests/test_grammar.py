"""Tests for scripts/gita/sources/grammar.py and grammar_sutras.py (spec §2.1, build B1).

Expected values come from the grammar study's gold (tests/data/gold_7_1-12.json, 168 padas of
BhG 7.1–7.12, worked out from the grammar), from the accepted construe parses of chapter 15
(internal/gita_pipeline/run/ch15-v10/construe/*/output.json), from the prakriya source files
(sūtra texts and line numbers read with sed), and from the defects the study measured
(study/grammar/REPORT.md §2–3). Nothing is taken from the module's own output.

The verse records need the grammar engine (prakriya tmp/vidyut-venv, through the gitapipe worker);
those tests are skipped when it is absent. Run:
    /Users/eeshan/Dev/prakriya/tmp/english/benchenv/bin/python -m pytest scripts/gita/sources/tests/test_grammar.py
"""
from __future__ import annotations

import difflib
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.append(str(HERE.parents[1]))

import grammar as G  # noqa: E402
import grammar_sutras as GS  # noqa: E402
from gitapipe import common as C  # noqa: E402
from gitapipe import names as N  # noqa: E402

GOLD = json.loads((HERE / "data/gold_7_1-12.json").read_text(encoding="utf-8"))["verses"]
CONSTRUE = C.PIPE / "run/ch15-v10/construe"


def _engine_ok() -> bool:
    try:
        G._default_engine()
        return True
    except Exception:  # noqa: BLE001
        return False


needs_engine = pytest.mark.skipif(not _engine_ok(), reason="grammar engine (Vidyut venv worker) unavailable")


# ---------------------------------------------------------------- sūtra index (no engine)
def test_sutra_text_and_loci_match_the_sources():
    # read with: sed -n 895p ashtadhyayi_collated_clean.txt → लक्षणहेत्वोः क्रियायाः
    s = GS.sutra("3.2.126")
    assert s["text"] == "lakṣaṇahetvoḥ kriyāyāḥ"
    assert s["ashtadhyayi"].endswith("ashtadhyayi_collated_clean.txt:895")
    assert s["kashika"]["locus"].endswith("kashika_collated_clean.txt:1073-1073")
    assert "arjayan vasati" in s["kashika"]["text"]
    assert s["sk"]["number"] == 3103 and "hariṃ paśyanmucyate" in s["sk"]["text"]


def test_lsk_found_by_devanagari_digits():
    # the LSK file writes 'लसक_८९३ = पा_१,४.४९॥' (line 5652); the old lookup searched ASCII digits
    s = GS.sutra("1.4.49")
    assert s["lsk"]["number"] == 893
    assert s["lsk"]["locus"].endswith("laghusiddhantakaumudi_collated_clean.txt:5652-5657")
    assert s["lsk"]["text"].startswith("karturīpsitatamaṃ karma")


def test_prakriya_lookup_lsk_fixed():
    lk = C.import_lookup()
    assert any(x.endswith(":5652") for x in lk.sutra_lookup("1.4.49")["lsk"])


def test_index_coverage_and_script():
    idx = GS._index()
    assert len(idx) == 3983
    assert sum(1 for e in idx.values() if e["kashika"]) == 3983
    assert sum(1 for e in idx.values() if e["lsk"]) >= 1260
    for e in list(idx.values())[::97]:
        for t in (e["text"], (e["kashika"] or {}).get("text"), (e["sk"] or {}).get("text")):
            assert t is None or not any("ऀ" <= ch <= "ॿ" for ch in t), (e["sutra"], t[:40])


def test_non_sutra_codes_are_none():
    assert GS.sutra("1.3.3.1") is None          # a vārttika code
    assert GS.sutra("10.0498") is None          # a Dhātupāṭha code
    assert GS.sutra("9.9.9") is None


def test_extra_meaning_rows_cite_the_right_sutras():
    assert GS.check_extra_meanings() == []
    rows = GS.affix_meanings("krt", "śatṛ", when="prathamā")
    assert {"3.2.124", "3.2.126"} <= {r["sutra"] for r in rows}
    assert "3.2.126" not in {r["sutra"] for r in GS.affix_meanings("krt", "śatṛ")}
    tav = {r["sutra"] for r in GS.affix_meanings("krt", "tavya")}
    assert {"3.1.96", "3.4.70", "3.3.169", "3.3.172"} <= tav
    assert {r["sutra"] for r in GS.affix_meanings("taddhita", "tasil")} >= {"5.3.7", "7.2.98"}
    assert GS.affix_meanings("krt", "no-such-affix") == []


def test_affix_name_accepts_the_krt_dict():
    # defect (d): names.affix_name received the engine's dict and returned its repr
    assert N.affix_name({"name": "kvip", "engine": "kvip"}) == "kvip"
    assert N.affix_name({"name": "śatṛ", "engine": "Satf"}) == "śatṛ"
    assert N.affix_name("ghañ") == "ghañ"
    assert N.affix_name(None) is None


def test_malformed_locus_raises():
    for bad in ("7", "7.x", "19.1", "7.31", "", "7.0"):
        with pytest.raises(ValueError):
            G.verse_grammar(bad)


def test_vowel_junction_rule():
    assert G._vowel_junction("ca", "aham") and G._vowel_junction("aparā", "iyam")
    assert not G._vowel_junction("sa", "vijñānam") and not G._vowel_junction("kāma", "rāga")


# ---------------------------------------------------------------- gold 7.1–7.12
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


@pytest.fixture(scope="module")
def gold_records():
    if not _engine_ok():
        pytest.skip("grammar engine unavailable")
    return {loc: G.verse_grammar(loc) for loc in GOLD}


def _align(rec: dict, gl: list[dict]) -> dict[int, dict]:
    words = rec["words"]
    a = [_norm(g["form"]) for g in gl]
    b = [_norm(w["pada"]) for w in words]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    got = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            got[blk.a + k] = words[blk.b + k]
    for i, g in enumerate(gl):              # a gold key spelling (mat-āśrayaḥ, dhanañjaya …)
        if i not in got:
            keys = {_norm(k) for k in g["keys"]}
            hit = [w for w in words if _norm(w["pada"]) in keys]
            if hit:
                got[i] = hit[0]
    return got


@needs_engine
@pytest.mark.parametrize("locus", sorted(GOLD, key=lambda l: int(l.split(".")[1])))
def test_gold_split_and_analysis(gold_records, locus):
    rec = gold_records[locus]
    gl = GOLD[locus]
    got = _align(rec, gl)
    bad = []
    for i, gd in enumerate(gl):
        w = got.get(i)
        if w is None:
            bad.append(f"{gd['form']}: not a pada of the split {rec['split']['padas']}")
            continue
        cands = _candidates(w)
        check = SPECIAL.get((locus, gd["form"]))
        ok = any(check(a) for a in cands) if check else any(_match(a, gd) for a in cands)
        if not ok:
            bad.append(f"{gd['form']} ({w['status']}): gold not among {[G.describe_public(a) for a in cands][:6]}")
    assert not bad, f"{locus}: " + "; ".join(bad)


@needs_engine
def test_gold_record_invariants(gold_records):
    for loc, rec in gold_records.items():
        assert rec["schema"] == G.SCHEMA and rec["locus"] == loc
        assert [w["i"] for w in rec["words"]] == list(range(len(rec["words"])))
        for w in rec["words"]:
            if w["status"] == "checked":
                assert w["analysis"] and w["decode"] is not None
                assert all(f["kind"] in ("meaning", "derivation") for f in w["forks"])
            elif w["status"] == "fork":
                assert w["analysis"] is None
                assert len([f for f in w["forks"] if f["kind"] in ("analysis", "root")]) >= 2
            else:
                assert w["reason"]
            for d in w["dispositions"].values():
                assert d == "kept" or d.startswith("merged into") or d.startswith("dropped: ")
            text = json.dumps(w, ensure_ascii=False)
            assert C.nfc(text) == text


@needs_engine
def test_measured_split_defects_fixed(gold_records):
    pad = {loc: rec["split"]["padas"] for loc, rec in gold_records.items()}
    assert "madāśrayaḥ" in pad["7.1"] and "mada" not in pad["7.1"]          # mada · aśrayaḥ
    assert "jñātvā" in pad["7.2"] and "jñātvāḥ" not in pad["7.2"]          # spurious visarga
    assert pad["7.2"][pad["7.2"].index("na") + 1] == "iha"                 # neha missed
    assert pad["7.4"][pad["7.4"].index("iti") + 1] == "iyam"               # itīyam unsplit
    assert {"aparā", "iyam", "mahābāho", "yayā"} <= set(pad["7.5"])
    assert "kaunteya" in pad["7.8"] and "prabhā" in pad["7.8"]             # kā aunta iya, prabha
    assert {"ca", "aham", "kāmarāgavivarjitam", "dharmāviruddhaḥ", "bharatarṣabha"} <= set(pad["7.11"])


@needs_engine
def test_measured_analysis_defects_fixed(gold_records):
    def word(loc, pada, n=0):
        return [w for w in gold_records[loc]["words"] if w["pada"] == pada][n]
    # kvip/vic root nouns and open-class homographs no longer shown for ca, na, aham, khe
    for loc, p in (("7.4", "ca"), ("7.2", "na"), ("7.8", "aham")):
        w = word(loc, p)
        assert w["status"] == "checked", (loc, p, w["status"])
    assert word("7.3", "vetti")["analysis"]["kind"] == "tinanta"
    v = word("7.5", "viddhi")
    assert any(a["kind"] == "tinanta" for a in _candidates(v))
    # personal pronouns carry no gender
    assert word("7.1", "mām")["analysis"]["linga"] is None
    # yatatām: the ārṣa śatṛ, glossed yatamānānām by Madhusūdana
    y = word("7.3", "yatatām")
    assert any((a.get("krt") or {}).get("name") == "śatṛ" for a in _candidates(y))
    # avaśiṣyate: karmakartṛ beside karmaṇi; dhāryate (7.5, with yayā): karmaṇi only
    av = _candidates(word("7.2", "avaśiṣyate"))
    assert {"karmaṇi", "karmakartari"} <= {a.get("prayoga") for a in av}
    assert all(a.get("prayoga") != "karmakartari" for a in _candidates(word("7.5", "dhāryate")))
    # yuñjan: 3.2.126 for the nominative, with the lakṣaṇa/hetu meaning forks
    yj = word("7.1", "yuñjan")
    cands = [a for a in _candidates(yj) if a.get("vibhakti") == "prathamā"]
    assert cands
    dec = yj["decode"] if yj["status"] == "checked" else next(f["decode"] for f in yj["forks"] if f["analysis"]["vibhakti"] == "prathamā")
    assert "3.2.126" in {r["sutra"] for r in dec["affix_meanings"]}
    assert "lakṣaṇahetvoḥ" in gold_records["7.1"]["sutra_texts"]["3.2.126"]["text"]


@needs_engine
def test_decode_joins_text(gold_records):
    w = next(w for w in gold_records["7.2"]["words"] if w["pada"] == "jñātvā")
    steps = {s["sutra"]: s for s in w["decode"]["steps"]}
    assert "3.4.21" in steps and steps["3.4.21"]["text"] == "samānakartṛkayoḥ pūrvakāle"
    assert steps["3.4.21"]["kashika"].endswith(":1360-1360")
    assert steps["3.4.21"]["sk"].endswith("siddhantakaumudi_wikisource_clean.txt:7049-7050")
    st = gold_records["7.2"]["sutra_texts"]["3.4.21"]
    assert "bhuktvā vrajati" in st["kashika"]["text"] and st["sk"]["number"] == 3320
    assert all(not s["sutra"].startswith(("1.3.2", "1.3.9", "8.")) for s in w["decode"]["steps"])


# ---------------------------------------------------------------- accepted ch15 parses
def _same_reading(acc: dict, a: dict) -> bool:
    """The accepted analysis and a record analysis say the same thing about the form: kind of word,
    stem (spelling of compound joins aside), case and number or verb categories, gender compatible."""
    def cls(x):
        return "verb" if x["kind"] == "tinanta" else "avyaya" if x.get("avyaya") else "noun"
    if cls(acc) != cls(a):
        return False
    if cls(a) == "verb":
        return all(acc.get(k) == a.get(k) for k in ("lakara", "purusha", "vacana")) and \
            (acc.get("dhatu") or {}).get("root") == (a.get("root") or {}).get("root")
    if G._okey(acc.get("stem") or "") != G._okey(a.get("stem") or ""):
        return False
    if cls(a) == "avyaya":
        return True
    gs = a.get("linga_options") or ([a["linga"]] if a.get("linga") else [])
    return acc.get("vibhakti") == a.get("vibhakti") and acc.get("vacana") == a.get("vacana") and \
        (not acc.get("linga") or not gs or acc["linga"] in gs)


@needs_engine
@pytest.mark.parametrize("locus", [f"15.{v}" for v in range(1, 21)])
def test_accepted_parses_never_dropped(locus):
    """Every reading the ch15 construe stage accepted is still offered: its analysis id is kept or
    merged, or (where the record analyses a corrected spelling, e.g. 'ca oṣadhīḥ' for the accepted
    'cauṣadhīḥ', 'caturvidham' for 'catuḥvidham') a reading saying the same is among the word's
    candidates."""
    from gitapipe import store as S
    st = S.Store()
    out = json.loads((CONSTRUE / locus / "output.json").read_text(encoding="utf-8"))
    rec = G.verse_grammar(locus)
    disp = {}
    for w in rec["words"]:
        disp.update(w["dispositions"])
    lost = []
    for cw in out["words"]:
        aid = cw.get("analysis_id")
        if not aid:
            continue
        d = disp.get(aid)
        if d and not d.startswith("dropped"):
            continue
        acc = st.get(aid)[0]
        keys = {_norm(cw["form"]), _norm(acc.get("pausal") or ""), _norm(acc.get("form") or "")}
        near = [w for w in rec["words"] if _norm(w["pada"]) in keys or _norm(w["form"]) in keys
                or any(_norm(w["pada"]) == _norm(k) for k in keys)]
        near += [w for w in rec["words"] if G._okey(w["pada"]) in {G._okey(k) for k in keys}]
        if not any(_same_reading(acc, a) for w in near for a in _candidates(w)):
            lost.append(f"{cw['form']} {aid} ({acc['kind']} {acc.get('stem')} {acc.get('vibhakti')} "
                        f"{acc.get('vacana')} {acc.get('linga')}): {d or 'no word of the record'}")
    assert not lost, f"{locus}: " + "; ".join(lost)


# ---------------------------------------------------------------- audit 2026-11-10 (audit2/sources, audit2/studies)
# Each test reproduces a failure the audits measured on the records built before this fix; the expected values are
# the grammar's (sūtra or Monier-Williams entry named in the test), not the module's output.
def test_mw_genders_index():
    assert G.lexicon_entry("yoga")["g"] == ["puṃliṅga"]                 # MW 'yoga b m.'
    assert G.lexicon_entry("asaṃśaya")["g"] == ["puṃliṅga"]             # MW 'a-saṃśaya m.'
    sg = G.lexicon_entry("samagra")
    assert sg["adj"] and not sg["noun"]                                  # MW 'sam-agra mf(ā)n.'
    assert G.lexicon_entry("no-such-stem") is None


def test_pada_starts():
    # 2.47: each mā begins a pāda (16-syllable half-lines: karmaṇy evādhikāras te | mā phaleṣu kadā cana)
    toks = [t for t in G._bori(2, 47)["iast"].replace("|", " ").split() if t]
    assert [toks[i] for i in sorted(G._pada_starts(G._bori(2, 47)["iast"]))] == ["karmaṇy", "mā", "mā", "mā"]


@needs_engine
def test_code_particle_split_spares_known_words():
    eng = G._default_engine()
    # defect: mahābāho split as mahāba + aho, jñeyam as jña + iyam, aprameyam as aprama + iyam (checked)
    for w in ("mahābāho", "jñeyam", "aprameyam"):
        assert G._particle_splits(w, eng) == [], w
    # two closed-class words fused stay splittable
    assert ["na", "eva"] in G._particle_splits("naiva", eng)
    assert ["vā", "api"] in G._particle_splits("vāpi", eng)
    assert ["ca", "enam"] in G._particle_splits("cainam", eng)


@needs_engine
def test_gita_gita_loose_alignment():
    from gitapipe import common as C2
    b = C2.import_builder()
    # 5.3: the list writes nirdvandvaḥ for nirdvaṃdvo, which defeated the whole-verse alignment
    gg = ["jñeyaḥ", "saḥ", "nitya", "sanyāsī", "yaḥ", "na", "dveṣṭi", "na", "kāṅkṣati", "nirdvandvaḥ", "hi",
          "mahā-bāho", "sukham", "bandhāt", "pramucyate"]
    txt = G._bori(5, 3)["iast"]
    assert G._align(b, txt, gg) is None
    al = G._align_loose(b, txt, gg)
    assert al[gg.index("mahā-bāho")] == 10 and al[gg.index("bandhāt")] == 12
    assert al[2] is None and al[3] is None          # sanyāsī misspelt: no gita/gita evidence for that token


@pytest.fixture(scope="module")
def audit_records():
    if not _engine_ok():
        pytest.skip("grammar engine unavailable")
    return {loc: G.verse_grammar(loc) for loc in ("2.47", "11.6", "5.3", "3.28", "18.1", "2.45", "10.42", "6.11", "6.46")}


def _w(rec, pada, n=0):
    return [w for w in rec["words"] if w["pada"] == pada][n]


def _stems(w):
    """The stems a word sends to stages 2-4 (session.readings): its analysis, or its fork options."""
    a = [w["analysis"]] if w["status"] == "checked" else [f["analysis"] for f in w["forks"] if f.get("analysis")]
    return {x.get("stem") for x in a}


@needs_engine
def test_forks_only_for_different_meanings(gold_records, audit_records):
    recs = {**gold_records, **audit_records}
    for loc, rec in recs.items():
        for w in rec["words"]:
            if w["status"] != "fork":
                continue
            opts = [f["analysis"] for f in w["forks"] if f["kind"] in ("analysis", "root")]
            nominal = [o for o in opts if o["kind"] != "tinanta" and not o.get("avyaya")]
            # never two options of one nominal stem that differ only in case, number or gender
            assert len({(o["stem"] or "").replace("-", "") for o in nominal}) == len(nominal), (loc, w["pada"])
    r = gold_records["7.1"]
    # tat: the accusative of śṛṇu; a neuter nominative has no verb of its own (both verbs are 2nd person)
    tat = _w(r, "tat")
    assert tat["status"] == "checked" and tat["analysis"]["vibhakti"] == "dvitīyā"
    # yogam: yoga is masculine (MW), so the accusative; asaṃśayam: the adverb, its avyaya reading a variant
    yg = _w(r, "yogam")
    assert yg["status"] == "checked" and yg["analysis"]["vibhakti"] == "dvitīyā" and yg["analysis"]["linga"] == "puṃliṅga"
    asm = _w(r, "asaṃśayam")
    assert asm["status"] == "checked" and any(v["analysis"].get("avyaya") for v in asm.get("variants") or [])
    assert all(w["status"] == "checked" for w in r["words"]), [w["pada"] for w in r["words"] if w["status"] != "checked"]
    # 11.6: aśvinau the dual of aśvin (aśvinī is feminine: no neuter locative), bahūni … one reading each
    r = audit_records["11.6"]
    assert _w(r, "aśvinau")["status"] == "checked" and _stems(_w(r, "aśvinau")) == {"aśvin"}
    for p in ("ādityān", "rudrān", "bahūni", "āścaryāṇi", "paśya"):
        assert _w(r, p)["status"] == "checked", p


@needs_engine
def test_ungrammatical_options_dropped(gold_records, audit_records):
    r = gold_records["7.1"]
    # yuñjan before madāśrayaḥ: the masculine nominative; the neuter is yuñjat (7.1.70 needs sarvanāmasthāna)
    cands = _candidates(_w(r, "yuñjan"))
    assert cands and all("napuṃsakaliṅga" not in (a.get("linga_options") or [a.get("linga")]) for a in cands)
    r = audit_records["2.47"]
    assert _w(r, "cana")["status"] == "checked" and _w(r, "cana")["analysis"]["avyaya"]       # not √can
    for k in range(3):                                   # pāda-initial mā: the particle, never asmad or √mā
        m = _w(r, "mā", k)
        assert m["status"] == "checked" and m["analysis"]["avyaya"], k
    bh = _w(r, "bhūḥ")                                   # 3.3.175 māṅi luṅ: the verb, augment dropped (6.4.74)
    assert bh["status"] == "checked" and bh["analysis"]["kind"] == "tinanta" and bh["analysis"]["lakara"] == "luṅ"
    assert _w(r, "karmaṇi")["analysis"]["stem"] == "karman"                                    # not a stem karmaṇi
    # marutaḥ had 5 options (maruta nom., marut nom./acc. pl., abl./gen. sg.): two words remain, maruta and marut
    mar = _w(audit_records["11.6"], "marutaḥ")
    assert mar["status"] == "checked" or len([f for f in mar["forks"] if f["kind"] == "analysis"]) <= 2
    # junk stems that reached stages 2-4
    assert "bhūya" not in _stems(_w(gold_records["7.2"], "bhūyaḥ"))
    assert "asaṃśayam" not in _stems(_w(gold_records["7.1"], "asaṃśayam"))
    assert not any(s and s.startswith("ahankār") for s in _stems(_w(gold_records["7.4"], "ahaṃkāraḥ")))
    assert "pralā" not in _stems(_w(gold_records["7.6"], "pralayaḥ"))
    assert "astin" not in _stems(_w(gold_records["7.7"], "asti"))
    assert _w(audit_records["6.11"], "ati")["status"] == "checked"                             # not √at luṅ


@needs_engine
def test_vocatives_not_split(audit_records):
    for loc in ("5.3", "3.28", "18.1"):
        w = _w(audit_records[loc], "mahābāho")
        assert w["status"] == "checked" and w["analysis"]["stem"] == "mahābāhu" and w["analysis"]["vibhakti"] == "sambodhana"
    for loc, first in (("2.45", "bhava"), ("10.42", "tava"), ("6.46", "bhava")):
        p = audit_records[loc]["split"]["padas"]
        assert p[p.index(first) + 1] == "arjuna", (loc, p)


@needs_engine
def test_compound_members(gold_records):
    assert _w(gold_records["7.1"], "āsaktamanāḥ").get("members") == ["āsakta", "manas"]
    assert "āśraya" in (_w(gold_records["7.1"], "madāśrayaḥ").get("members") or [])
    assert _w(gold_records["7.11"], "kāmarāgavivarjitam").get("members") == ["kāma", "rāga", "vivarjita"]
    assert "members" not in _w(gold_records["7.1"], "yogam")
