"""sources/english.py (pipeline spec §2.5, build step B5). Expected results come from the English study's
gold (tests/data/english_gold.json: the 15 hard words of 7.1–7.12 with their labels, written before the
module was run) and from english.db read independently (the definitions quoted here are the dictionaries'
own text). Each measured defect of the study has a regression: the junk rate, the broken recall floor,
the hidden deciding sense of 'stay', the missing possessive formations, the inverted "rid by", the flat
phrase prior, and line_score's false flags."""
import importlib.util
import json
import re
import sqlite3
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
# Loaded by path under its own name: putting scripts/gita on sys.path would shadow the standard library's
# `queue` with scripts/gita/queue.py, and importing it as `english` would shadow translate/english.py.
_spec = importlib.util.spec_from_file_location("gita_sources_english", HERE.parent / "english.py")
E = importlib.util.module_from_spec(_spec)
sys.modules["gita_sources_english"] = E
_spec.loader.exec_module(E)

if not E.B.DB.exists():
    pytest.skip(f"English index {E.B.DB} not built", allow_module_level=True)

GOLD = json.loads((HERE / "data/english_gold.json").read_text(encoding="utf-8"))["words"]


def sense_of(name, remembered=True):
    return E._gold_sense(GOLD[name], remembered)


@pytest.fixture(scope="module")
def study():
    """options() on the 15 labelled words, as the pipeline passes them (with the meaning stage's
    remembered words) and without remembered words."""
    return {mode: {n: E.options(sense_of(n, mode == "with")) for n in GOLD} for mode in ("with", "without")}


def words(rec):
    return [c["word"] for c in rec["candidates"]]


# ---------------------------------------------------------------- validation: a malformed input raises
GOOD = {"locus": "7.1#5", "lemma": "āśraya", "description": "that on which one leans",
        "senses": [{"words": "refuge", "pos": "noun"}]}


@pytest.mark.parametrize("bad, what", [
    ("refuge", "dict"),
    ({**GOOD, "locus": "7.1"}, "locus"),
    ({**GOOD, "locus": "seven"}, "locus"),
    ({**GOOD, "lemma": "आश्रय"}, "IAST"),
    ({**GOOD, "lemma": ""}, "lemma"),
    ({**GOOD, "description": "  "}, "description"),
    ({**GOOD, "senses": []}, "senses"),
    ({**GOOD, "senses": [{"words": "and also", "pos": "particle"}]}, "closed class"),
    ({**GOOD, "senses": [{"words": "refuge", "pos": "nown"}]}, "pos"),
    ({**GOOD, "senses": [{"words": "", "pos": "noun"}]}, "words"),
    ({**GOOD, "remembered": "stay"}, "remembered"),
    ({**GOOD, "remembered": ["stay", ""]}, "remembered"),
    ({**GOOD, "colour": "blue"}, "unknown"),
    ({**GOOD, "construction": {"members": [{"stem": "śaśa", "words": ["hare"]}], "relation": "possessive"}}, "relation"),
    ({**GOOD, "construction": {"members": [], "relation": "nan"}}, "construction"),
])
def test_malformed_sense_raises(bad, what):
    with pytest.raises(E.SenseError, match=what):
        E.options(bad)


@pytest.mark.parametrize("k", [0, 13, "6", True, 2.5])
def test_bad_k_raises(k):
    with pytest.raises(E.SenseError):
        E.options(GOOD, k)


@pytest.mark.parametrize("bad", [[], "7.2", [{"form": "aśeṣataḥ", "root": "śiṣ"}], [{"i": -1, "form": "x", "root": "a"}],
                                 [{"i": 1, "form": "अशेषतः", "root": "śiṣ"}], [{"i": 1, "form": "aśeṣataḥ", "root": "śiṣ",
                                                                               "english": "remainder"}]])
def test_malformed_verse_words_raise(bad):
    with pytest.raises(E.SenseError):
        E.root_echoes(bad)


def test_define_sense_validates():
    with pytest.raises(E.SenseError):
        E.define_sense("", "a support")
    with pytest.raises(E.SenseError):
        E.define_sense("stay", "a support", "nown")


# ---------------------------------------------------------------- junk (spec B5: ≤ 10% on the 15 labelled words)
def test_junk_at_most_ten_percent(study):
    """As the pipeline passes a sense (with the meaning stage's remembered words). Junk = a word labelled junk,
    or shown with a definition its wrong_sense pattern names; an unlabelled word counts as junk here, so the
    bound cannot be met by words nobody has judged. Measured before: lookup.py english 63%, semantic find
    42%, english_select 23% + 11 wrong-sense definitions (the study's labels)."""
    m = E.gold_metrics(study["with"], GOLD)
    assert m["shown"] >= 30, m
    assert (m["junk"] + len(m["unlabelled"])) / m["shown"] <= 0.10, m


def _select_lists(remembered):
    out = {}
    for n in GOLD:
        s = sense_of(n, remembered)
        out[n] = E.S.select({"senses": s["senses"], "image": s.get("image"), "remembered": s["remembered"]},
                            s.get("root"), k=6)
    return out


def test_without_remembered_words_less_junk_than_select(study):
    """With no remembered words the old select() list is the floor (lead, 2026-11-10), so its junk comes in;
    the filters must still leave less junk than select() itself shows on the same words."""
    old = {n: {"candidates": [{"word": r["word"], "matches": {"text": r["definition"]}} for r in rs]}
           for n, rs in _select_lists(False).items()}
    mo, mn = E.gold_metrics(old, GOLD), E.gold_metrics(study["without"], GOLD)
    assert (mn["junk"] + len(mn["unlabelled"])) / mn["shown"] < (mo["junk"] + len(mo["unlabelled"])) / mo["shown"]


@pytest.mark.parametrize("mode", ["with", "without"])
def test_never_emptier_than_select(study, mode):
    """options() never returns no candidate where the old select() found one."""
    for n, rs in _select_lists(mode == "with").items():
        if rs:
            assert study[mode][n]["candidates"], n


def test_a_right_word_for_most_words(study):
    assert E.gold_metrics(study["with"], GOLD)["words_with_a_right_word"] == 15
    assert E.gold_metrics(study["without"], GOLD)["words_with_a_right_word"] >= 11


def test_record_shape(study):
    for name, rec in study["with"].items():
        assert set(rec) >= {"sense", "candidates", "constructions", "rejected", "not_found", "sources"}
        n_rem = sum(1 for c in rec["candidates"] if c["found_by"] == "remembered")
        assert len(rec["candidates"]) <= max(6, n_rem + E.MIN_FOUND)
        for c in rec["candidates"]:
            assert c["kind"] in ("a", "b", "c"), c
            assert c["matches"]["text"] and c["matches"]["locus"]
            assert c["matches"]["source"] in E.SHOWN                      # never Moby or Roget
            assert c["hears_first"] is None or c["hears_first"]["risk"] in ("none", "low", "HIGH")
            assert c["kind"] != "c" or " " in c["word"]


def test_quoted_definitions_are_verbatim(study):
    con = sqlite3.connect(f"file:{E.B.DB}?mode=ro", uri=True)
    for rec in study["with"].values():
        for c in rec["candidates"]:
            for q in (c["matches"], c["hears_first"]):
                if q:
                    assert con.execute("select 1 from defs where locus=? and definition=? and source=?",
                                       (q["locus"], q["text"], q["source"])).fetchone(), q


# ---------------------------------------------------------------- āśraya: stay and mainstay; the recall floor
def test_stay_and_mainstay_found_for_asraya(study):
    rec = study["with"]["asraya"]
    assert {"stay", "mainstay", "prop"} <= set(words(rec))        # dropped even when remembered, before
    stay = next(c for c in rec["candidates"] if c["word"] == "stay")
    assert re.search(r"\bprop\b|support", stay["matches"]["text"], re.I)   # the deciding sense, not the rope
    assert not re.search(r"rope|mast|vessel|corset|hospital", stay["matches"]["text"], re.I)


def test_mainstay_found_without_remembering_it(study):
    """Roget's categories Support (#215) and Refuge (#666), named by the sense's own words, both hold it."""
    assert "mainstay" in words(study["without"]["asraya"])


def test_remembered_word_survives_if_any_sense_matches(study):
    """No remembered word that is in the dictionaries disappears silently: it is a candidate, or rejected
    with a reason, or not found."""
    for name, rec in study["with"].items():
        seen = set(words(rec)) | {r["word"] for r in rec["rejected"]} | {n["query"] for n in rec["not_found"]}
        for w in GOLD[name]["remembered"]:
            w2 = E.S._remembered({"remembered": [w]})[0]
            assert w2 in seen or E.S._lemma_key(w2) in {E.S._lemma_key(x) for x in seen}, (name, w)


def test_support_and_moon_shown_in_the_right_sense(study):
    sup = next(c for c in study["without"]["asraya"]["candidates"] if c["word"] == "support")
    assert not re.search(r"money|financ", sup["matches"]["text"], re.I)
    moon = next(c for c in study["with"]["sasin"]["candidates"] if c["word"] == "moon")
    assert not re.search(r"month|crescent|representation", moon["matches"]["text"], re.I)
    assert re.search(r"satellite|orb", moon["matches"]["text"], re.I)


# ---------------------------------------------------------------- what a reader hears first (rulebook R6)
def test_hospital_sense_of_stay_is_what_a_reader_hears_first(study):
    stay = next(c for c in study["with"]["asraya"]["candidates"] if c["word"] == "stay")
    hf = stay["hears_first"]
    assert hf["risk"] == "HIGH" and stay["kind"] == "b"
    assert re.search(r"period of time spent in a place", hf["text"])          # Wiktionary's first noun sense
    assert "hospital stay" in hf["example"]["text"] and "oewn" in hf["example"]["locus"]


def test_resort_is_misheard_and_refuge_is_not():
    d = E.define_sense("resort", GOLD["asraya"]["description"], "noun")
    assert d["hears_first"]["risk"] == "HIGH" and "recreation" in d["hears_first"]["text"]
    d = E.define_sense("refuge", GOLD["asraya"]["description"], "noun")
    assert d["hears_first"]["risk"] == "none"


def test_define_sense_shows_one_matching_definition_deduplicated():
    d = E.define_sense("stay", GOLD["asraya"]["description"], "noun")
    assert d["attested"] and re.search(r"\bprop\b", d["matches"]["text"], re.I)
    assert d["deduplicated"]["gcide"] >= 20 and d["deduplicated"]["wordnet3.1"] >= 10   # stay: 25 GCIDE, 16 WN3.1 rows
    assert d["hidden"]["moby"] == 1
    assert d["roget"] and all(re.fullmatch(r"#\d+ [A-Za-z][\w ]* \([a-z]+\)", c) for c in d["roget"])
    assert "#215 Support (n)" in d["roget"]


def test_dedup_keeps_rows_only_one_source_has():
    rows = E.entries("stay")["rows"]
    srcs = {r["source"] for r in rows}
    assert {"wiktionary", "oewn2025", "webster1913"} <= srcs
    web = {E._norm_def(r["definition"])[:60] for r in rows if r["source"] == "webster1913"}
    for r in rows:
        if r["source"] == "gcide":                                        # a kept GCIDE row is not Webster's
            assert not any(w.startswith(E._norm_def(r["definition"])[:60]) for w in web)


def test_unattested_word():
    d = E.define_sense("hareish-moonward", "the moon")
    assert d["attested"] is False and d["matches"] is None


# ---------------------------------------------------------------- constructions (formations.py)
def cons(study, name):
    return study["with"][name]["constructions"]


def test_hare_bearing_moon_for_sasin(study):
    c = {x["with_referent"]: x for x in cons(study, "sasin")}
    assert "hare-bearing moon" in c
    assert c["hare-bearing moon"]["kind"] == "d" and len(c["hare-bearing moon"]["models"]) >= 2
    assert all(m.endswith("-bearing") for m in c["hare-bearing moon"]["models"])


def test_radiance_rich_fire_for_vibhavasu(study):
    c = {x["with_referent"]: x for x in cons(study, "vibhavasu")}
    assert "radiance-rich fire" in c and all(m.endswith("-rich") for m in c["radiance-rich fire"]["models"])
    assert "fire rich in radiance" in {x["with_referent"] for x in E.F.candidates(
        GOLD["vibhavasu"]["construction"]["members"], "bahuvrihi", referent="fire")}


def test_without_remainder_for_asesatah(study):
    assert "without remainder" in [x["form"] for x in cons(study, "asesatah")]


def test_no_inverted_rid_by(study):
    forms = [x["form"] for x in E.F.candidates(GOLD["kamaragavivarjita"]["construction"]["members"], "kta-tatpurusa",
                                               "tṛtīyā-tatpuruṣa")]
    assert "rid of desire and passion" in forms
    assert not [f for f in forms if re.search(r"\b(?:rid|free|devoid) (?:by|with)\b", f)]
    assert "by" not in E.F.paraphrase(E.F._normalize(GOLD["kamaragavivarjita"]["construction"]["members"],
                                                     "kta-tatpurusa"), "kta-tatpurusa").split()[:2]


def test_negation_inside_a_tatpurusa_is_kept(study):
    forms = [x["form"] for x in cons(study, "dharmaviruddha")]
    assert forms and all(re.match(r"(?:not |un)", f) for f in forms)          # never "contrary to right"
    assert any(f.startswith("not contrary to") for f in E.F.candidates(
        GOLD["dharmaviruddha"]["construction"]["members"], "tatpurusa") for f in [f["form"]])


def test_phrases_scored_by_use_not_a_flat_prior():
    """'sweet savour' is about 30x as frequent in books as 'pure scent' (Google Books, cached) and ranked
    last before; and the 'with N for N' phrases no longer share one score."""
    ms = [{"stem": "puṇya", "words": ["pure", "holy", "sweet", "hallowed"], "pos": "adj"},
          {"stem": "gandha", "words": ["scent", "fragrance", "savour"], "pos": "noun"}]
    c = {x["form"]: x for x in E.F.candidates(ms, "karmadharaya")}
    if c["sweet savour"]["ngram"] is None:
        pytest.skip("Google Books Ngram unreachable and not cached")
    assert c["sweet savour"]["ngram"] > 10 * c["pure scent"]["ngram"]
    assert c["sweet savour"]["score"] > c["pure scent"]["score"]
    vb = [x for x in E.F.candidates(GOLD["vibhavasu"]["construction"]["members"], "bahuvrihi")
          if x["pattern"] == "with N for N"]
    assert vb and all(x["score"] < 0.5 for x in vb)


# ---------------------------------------------------------------- root echoes (rulebook R9)
def test_root_echo_without_remainder_remains(study):
    def eng(name):
        r = study["with"][name]
        return words(r) + [x["form"] for x in r["constructions"]]
    vw = [{"i": 6, "form": "aśeṣataḥ", "root": "śiṣ", "english": eng("asesatah")},
          {"i": 14, "form": "avaśiṣyate", "root": "√śiṣ 7", "english": eng("avasisyate")},
          {"i": 0, "form": "jñānam", "root": "jñā", "english": ["knowledge"]},
          {"i": 3, "form": "savijñānam", "root": "jñā"},
          {"i": 10, "form": "bhūyaḥ", "root": "bhū"}]
    g = {x["root"]: x for x in E.root_echoes(vw)}
    assert set(g) == {"śiṣ", "jñā"}                                     # bhū occurs once: no echo
    pairs = g["śiṣ"]["pairs"]
    assert any(p["english"] == ["without remainder", "remain"] and p["shared"].startswith("remain") for p in pairs)
    assert [w["i"] for w in g["jñā"]["words"]] == [0, 3] and g["jñā"]["pairs"] == []


def test_root_echo_needs_two_distinct_words():
    assert E.root_echoes([{"i": 1, "form": "jñānam", "root": "jñā"}, {"i": 1, "form": "jñānam", "roots": ["jñā"]}]) == []


# ---------------------------------------------------------------- line checks (line_score.check)
def flags(line, sk=None):
    return E.line_checks(line, sk)["flags"]


def test_line_checks_have_no_total():
    r = E.line_checks("I am the strength of the strong.")
    assert set(r) == {"metrics", "flags"}
    with pytest.raises(ValueError):
        E.line_checks("  ")


def test_collision_false_positives_fixed():
    """3 of 11 collision flags in the study were false: 'opposed to', 'unopposed to' (a stop released into
    an unstressed function word). The true ones stay."""
    assert not [f for f in flags("I am kāma that is not opposed to dharma.") if "collide" in f]
    assert not [f for f in flags("I am kāma unopposed to dharma in beings.") if "collide" in f]
    assert [f for f in flags("Hear how you will know me entire, beyond doubt.") if "collide" in f]
    assert [f for f in flags("All this is strung on me like clusters of gems on a thread.") if "collide" in f]
    assert [f for f in flags("Know another prakṛti of mine, distinct from this.") if "collide" in f]


def test_weak_end_false_positives_fixed():
    """3 of 6 weak-ending flags were false: a noun 'being', a conjunction before a vocative, a subject
    pronoun before a gapped verb. A clause that ends on 'am' still ends on a word without news."""
    line = ("This is the lower; but know my highest prakṛti, other than this, existing as the living being, "
            "O great-armed one, by which this moving world is sustained.")
    assert not [f for f in flags(line) if "function word" in f]
    line = "This is the lower; but, O mighty-armed one, know another prakṛti of mine, higher than this."
    assert not [f for f in flags(line) if "function word" in f]
    line = "I am the buddhi of those who possess buddhi; I, the tejas of those who possess tejas."
    assert not [f for f in flags(line) if "function word" in f]
    assert [f for f in flags("Someone knows me as I truly am.") if "function word" in f]


def test_litany_is_not_telegraphese_and_jewels_are_not_slang():
    line = "Earth, waters, anala, wind, space, manas, buddhi, and indeed ahaṃkāra—thus is this my prakṛti divided eightfold."
    r = E.line_checks(line)
    assert r["metrics"]["telegraphic"] == 0 and not [f for f in r["flags"] if "telegraphic" in f]
    r = E.line_checks("All this is strung on me like clusters of jewels on a thread.")
    assert r["metrics"]["register_words"]["colloquial"] == []
    tele = E.line_checks("Self-controlled one, sense-objects quit, desire-free, peace attains swiftly.")
    assert tele["metrics"]["telegraphic"] > 0                           # a real telegraphic line still is
