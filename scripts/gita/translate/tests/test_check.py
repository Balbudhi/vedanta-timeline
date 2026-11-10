import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check  # noqa: E402

ROW = {"sense_id": "bhakta.partaker", "signification": ["sense", "image:sharing"],
       "rendering_set": [{"english": "partaker", "carries": ["sense", "image:sharing"]},
                         {"english": "devotee", "carries": ["sense"]}]}
INP = {"verses": [{"locus": "12.14", "construal": {"forks": [], "words": [
    {"i": 0, "form": "madbhaktaḥ", "word_class": "content"},
    {"i": 1, "form": "na", "word_class": "particle"}]}}]}


def out(line, words, alt=None):
    return {"lines": {"12.14": line}, "words": words, "alternative": alt}


def w(i, english, rendering=None, sid="bhakta.partaker", lost=None, deviation=None):
    return {"locus": "12.14", "i": i, "english": english, "rendering": rendering, "sense_id": sid,
            "lost": lost or [], "deviation": deviation}


ROWS = {"bhakta.partaker": ROW}


def test_clean_line_passes():
    o = out("not my partaker", [w(0, "my partaker", "partaker"), w(1, "not", sid=None)])
    assert check.verse(o, INP, ROWS) == []


def test_addition_is_caught():
    o = out("not my true partaker", [w(0, "my partaker", "partaker"), w(1, "not", sid=None)])
    assert any("L0" in e and "true" in e for e in check.verse(o, INP, ROWS))


def test_repeated_word_counts():  # multiset: a word used twice must be rendered twice
    o = out("not my partaker, partaker", [w(0, "my partaker", "partaker"), w(1, "not", sid=None)])
    assert any("L0" in e for e in check.verse(o, INP, ROWS))


def test_dropped_particle_is_caught():
    o = out("my partaker", [w(0, "my partaker", "partaker")])
    assert any("na" in e and "not rendered" in e for e in check.verse(o, INP, ROWS))


def test_flatter_rendering_must_show_loss():
    o = out("not my devotee", [w(0, "my devotee", "devotee"), w(1, "not", sid=None)])
    assert any("image:sharing" in e for e in check.verse(o, INP, ROWS))


def test_shown_loss_needs_all_three_steps():
    lost = [{"component": "image:sharing", "existing_searched": "english 'one who shares'", "new_attempted": ""}]
    o = out("not my devotee", [w(0, "my devotee", "devotee", lost=lost), w(1, "not", sid=None)])
    assert any("new_attempted" in e for e in check.verse(o, INP, ROWS))


def test_rendering_outside_row_needs_deviation():
    o = out("not my worshipper", [w(0, "my worshipper", "worshipper"), w(1, "not", sid=None)])
    assert any("W6" in e for e in check.verse(o, INP, ROWS))


def test_second_line_needs_grammatical_fork():
    o = out("not my partaker", [w(0, "my partaker", "partaker"), w(1, "not", sid=None)],
            alt={"fork": "doctrine", "lines": {"12.14": "x"}})
    assert any("M3" in e for e in check.verse(o, INP, ROWS))


def test_lexicon_default_must_carry_or_show():
    row = {**ROW, "default": "devotee", "searches": [{"query": "q"}], "loss": []}
    errs = check.lexicon({"rows": [row]}, {}, [{"cmd": "english", "args": ["q"]}, {"cmd": "define", "args": ["devotee"]}])
    assert any("image:sharing" in e for e in errs)


def test_lexicon_requires_search_and_define():
    row = {**ROW, "default": "partaker", "searches": [{"query": "q"}], "loss": []}
    errs = check.lexicon({"rows": [row]}, {}, [])
    assert any("english" in e for e in errs) and any("define" in e for e in errs)


# ---------------------------------------------------------------- parse card: every candidate form (gap 3)
def _construe_inp(padas, splits=()):
    return {"words": [{"i": 0, "form": "x", "candidates": [{"id": "a1"}, {"id": "a2"}, {"id": "a3"}], "padas": list(padas),
                       **({"other_splits": [list(s) for s in splits]} if splits else {})}]}


def _construe_out(padas):
    return {"words": [{"i": 0, "stem": "s", "word_class": "content", "manual": {"padas": padas}}], "forks": [],
            "continues_into_next": False}


def test_construe_accepts_padas_of_another_split():
    one = [{"pada": "sarvabhāvena", "analysis_id": "a1"}]
    assert any("needs manual.padas" in e for e in check.construe(_construe_out(one), _construe_inp(["saru", "abhāvena"])))
    assert check.construe(_construe_out(one), _construe_inp(["saru", "abhāvena"], [["sarva-bhāvena"]])) == []
    three = [{"pada": "a"}, {"pada": "b"}, {"pada": "c"}]
    assert any("needs manual.padas" in e
               for e in check.construe(_construe_out(three), _construe_inp(["saru", "abhāvena"], [["sarva-bhāvena"]])))


# Each token's correct analysis, one set per pada (any id of the set is right), read from the analysis store:
# chapter 15's sixteen words the primary split had analysed wrongly or not at all.
GAP3 = {
    ("15.6", 9): [{"g-acf11e8b14c3e24a"}],                                    # gatvā: ktvā of √gam, not gatvāḥ
    ("15.10", 4): [{"g-695a9449ec93903c"}],                                   # vā: the avyaya, not vāḥ
    ("15.19", 10): [{"g-cb17180c3edfabb4", "g-7c691ebb8531d94e"}],            # sarvabhāvena: tṛtīyā of sarvabhāva (m.)
    ("15.19", 11): [{"g-4c2571b4b15cd69b"}],                                  # bhārata: sambodhana, not bha + ārata
    ("15.20", 12): [{"g-4c2571b4b15cd69b"}],
    ("15.17", 4): [{"g-a274db6bb3f5621f", "g-0f83038073e6e48b"}, {"g-dd3839cbdaf02412"}],  # paramātmā + iti
    ("15.5", 2): [{"g-73486c0968b3bbb7", "g-29accac0361a5ca2"}],              # adhyātmanityāḥ, not adhī + ātmanityāḥ
    ("15.8", 4): [{"g-a1112d935bd6ffce"}, {"g-33af66c0441cb5e7"}],            # cāpy: ca + api
    ("15.10", 2): [{"g-695a9449ec93903c"}, {"g-33af66c0441cb5e7"}],           # vāpi: vā + api
    ("15.9", 10): [{"g-a1112d935bd6ffce"}, {"g-e5fab9993c587cae"}],           # cāyaṃ: ca + ayam (idam)
    ("15.15", 1): [{"g-a1112d935bd6ffce"}, {"g-2562fa72a2fe5d0f"}],           # cāhaṃ: ca + aham (asmad)
    ("15.15", 18): [{"g-a1112d935bd6ffce"}, {"g-2562fa72a2fe5d0f"}],
    ("15.16", 5): [{"g-a1112d935bd6ffce"}, {"g-c81a38ea47535bdc", "g-91ad138240d1e051"}],  # ca + akṣaraḥ
    ("15.18", 6): [{"g-a1112d935bd6ffce"}, {"g-91bf6768bbe4da3b"}],           # ca + uttamaḥ (the nominal uttama)
    ("15.20", 5): [{"g-be766e249ed526f1", "g-8eb7d3bc7900cbe2", "g-6b244f24cb8811ba"}, {"g-155293c52c9abfc4"}],  # mayā + anagha
    ("15.4", 2): [{"g-3e0ef620f76a28e6"}, {"g-2ea86116f766d81d"}],            # tat + parimārgitavyam (tavya, pari-√mārg)
}


@pytest.mark.skipif(not (Path(__file__).resolve().parents[4] / "internal/gita_pipeline/packets/analyses.sqlite").exists(),
                    reason="verse packets not present")
def test_parse_card_offers_the_correct_analysis_of_every_form():
    import compile as C
    missing = {}
    for (loc, i), need in GAP3.items():
        w = C.construe_input(loc)["words"][i]
        ids = {c["id"] for c in w["candidates"]}
        if not all(ids & s for s in need):
            missing[(loc, i, w["form"])] = [sorted(s) for s in need if not ids & s]
    assert missing == {}
    w = C.construe_input("15.19")["words"][10]                        # the other split is offered for manual.padas
    assert w["padas"] == ["saru", "abhāvena"] and ["sarva-bhāvena"] in w["other_splits"]
    assert len({c["id"] for c in w["candidates"]}) == len(w["candidates"])   # deduplicated across forms
