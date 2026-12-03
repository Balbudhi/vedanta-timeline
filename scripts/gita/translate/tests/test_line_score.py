"""line_score.py: the line pass measured (ENGLISH_CRAFT §2 L1–L9). Run with the bench environment:
prakriya/tmp/english/benchenv/bin/python -m pytest scripts/gita/translate/tests/test_line_score.py"""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
spacy = pytest.importorskip("spacy")
pytest.importorskip("pronouncing")
if not spacy.util.is_package("en_core_web_lg"):
    pytest.skip("spaCy model en_core_web_lg not installed", allow_module_level=True)
import line_score as L  # noqa: E402

SK_15_5 = ("nirmānamohā jitasaṅgadoṣā; adhyātmanityā vinivṛttakāmāḥ |\n"
           "dvaṃdvair vimuktāḥ sukhaduḥkhasaṃjñair; gacchanty amūḍhāḥ padam avyayaṃ tat ||")
SK_12_16 = ("anapekṣaḥ śucir dakṣa udāsīno gatavyathaḥ |\n"
            "sarvārambhaparityāgī yo madbhaktaḥ sa me priyaḥ ||")
CURRENT_15_5 = ("Those who are not deluded, from whom pride and delusion have departed, by whom the fault that is "
                "clinging has been conquered, constant in what concerns the self, whose kāmas have ceased, released by "
                "the pairs bearing the names pleasure and pain—go to that place that has no wasting away.")
BETTER_15_5 = ("Unproud, undeluded, clinging's fault conquered, ever in the self, their desires stilled, freed from the "
               "pairs called pleasure and pain, the undeluded go to that unwasting place.")


# ---------------------------------------------------------------- the Sanskrit side
def test_sanskrit_syllables_match_the_metre():
    assert L.sanskrit_measures(SK_15_5)["syllables"] == 44          # triṣṭubh, 4 × 11
    assert L.sanskrit_measures(SK_12_16)["syllables"] == 32         # anuṣṭubh, 4 × 8
    assert L.sanskrit_measures(SK_15_5)["words"] == 12
    assert L.sanskrit_measures(SK_12_16)["wh"] == 1                 # yo


# ---------------------------------------------------------------- required behaviour
def test_better_15_5_outranks_the_current_line():
    cur, bet = L.score(CURRENT_15_5, SK_15_5), L.score(BETTER_15_5, SK_15_5)
    assert bet["total"] > cur["total"]
    assert [x for x, _ in L.rank([CURRENT_15_5, BETTER_15_5], SK_15_5)][0] == BETTER_15_5
    assert any("relative clauses beyond the Sanskrit's 0" in f for f in cur["flags"])
    assert any("expanded" in f for f in cur["flags"])


def test_of_chain_is_flagged_and_saxon_genitive_is_not():
    chain = L.score("Above meditation stands the relinquishment of the fruit of the actions of all.")
    saxon = L.score("Above meditation stands the relinquishment of all action's fruit.")
    assert chain["metrics"]["max_of_chain"] == 3
    assert any(f.startswith("of-chain of 3") for f in chain["flags"])
    assert not any("of-chain" in f for f in saxon["flags"])
    assert saxon["total"] > chain["total"]


def test_of_chain_does_not_run_through_out_of_or_a_dash():
    s = L.score("I become the upbearer of these out of the sea of death — of those whose awareness is lodged in me.")
    assert not any("of-chain" in f for f in s["flags"])


def test_clause_ends_on_function_words_score_lower_than_on_stressed_content_words():
    content = "From whom the world does not shrink, and who does not shrink from the world, he is dear."
    function = "Whom the world does not shrink from, and who the world does not shrink from, dear is he."
    a, b = L.score(content), L.score(function)
    assert a["metrics"]["weak_ends"] == 0
    assert b["metrics"]["weak_ends"] == 3
    assert any("ends on a function word" in f for f in b["flags"])
    assert a["total"] > b["total"]


def test_object_pronoun_end_and_interrupting_comma_are_not_weak_ends():
    # ENGLISH_CRAFT §3 keeps "he too is dear to me"; "those who, …" is an interruption, not an end.
    s = L.score("But those who, laying down all actions in me, attend upon me—he too is dear to me.")
    assert s["metrics"]["weak_ends"] == 0


def test_expansion_relative_to_the_sanskrit_is_penalised():
    plain = "He who is my bhakta, looking to nothing, pure, deft, sitting apart, his trembling gone, relinquishing all undertakings—he is dear to me."
    padded = ("He who is a bhakta of mine, who is without any expectation, who is pure, who is deft, who is one sitting "
              "apart, from whom trembling has gone, who is a thorough relinquisher of all of the undertakings, is one "
              "who is dear to me.")
    p, q = L.score(plain, SK_12_16), L.score(padded, SK_12_16)
    assert q["metrics"]["expansion"] > 0.5 and p["metrics"]["expansion"] < q["metrics"]["expansion"]
    assert any("expanded" in f for f in q["flags"])
    assert p["total"] > q["total"]
    # the same line is more expanded against a shorter verse
    assert L.score(plain, SK_12_16)["total"] < L.score(plain, SK_15_5)["total"]


def test_without_sanskrit_rank_prefers_the_shorter_exact_version():
    plain = "having reined in the host of indriyas, they reach me alone."
    padded = "having in a thorough manner reined in the whole of the host of the indriyas, it is me alone that they attain."
    assert L.rank([padded, plain])[0][0] == plain


def test_kept_root_echo_is_rewarded():
    kept = "He from whom the world does not shrink, and who does not shrink from the world, is dear to me."
    lost = "He from whom the world does not shrink, and who does not flinch from the world, is dear to me."
    rep = [["shrink", "shrink"]]
    a, b = L.score(kept, repeats=rep), L.score(lost, repeats=rep)
    assert (a["metrics"]["echo_kept"], b["metrics"]["echo_kept"]) == (1, 0)
    assert any("root echo lost" in f for f in b["flags"])
    gap_with = a["total"] - b["total"]
    gap_without = L.score(kept)["total"] - L.score(lost)["total"]
    assert gap_with - gap_without == pytest.approx(L.WEIGHTS["echo_kept"] + L.WEIGHTS["echo_lost"], abs=1e-3)
    assert a["total"] > b["total"]


def test_echo_matches_derived_forms_of_one_root():
    s = L.score("Unproud, undeluded, the undeluded go.", repeats=[["delusion"]])
    assert s["metrics"]["echo_kept"] == 1


# ---------------------------------------------------------------- other line-pass checks
def test_telegraphese_loses_to_the_wordy_line():
    tele = ("Unproud-undeluded, clinging-fault-conquered, self-constant, desire-ceased, pair-freed pleasure-pain, "
            "undeluded go unwasting place.")
    ranked = [x for x, _ in L.rank([tele, CURRENT_15_5, BETTER_15_5], SK_15_5)]
    assert ranked == [BETTER_15_5, CURRENT_15_5, tele]


def test_sibilant_cluster_is_flagged():
    s = L.score("The wind's sweep sweeps scents from its seats.")
    t = L.score("The wind takes scents from their seat.")
    assert s["metrics"]["sibilant_peak"] >= 5 and any("sibilant" in f for f in s["flags"])
    assert t["total"] > s["total"]


def test_split_word_is_not_a_collision():
    assert L.score("If you cannot hold your mind steady.")["metrics"]["collisions"] == 0


def test_kept_terms_are_neutral_and_other_sanskrit_is_flagged():
    kept = L.score("whose kāmas have ceased, the indriyas reined in, their buddhi steady")
    other = L.score("I become their samuddhartṛ before long, O son of Pṛthā.")
    assert kept["metrics"]["sanskrit_left"] == 0
    assert other["metrics"]["sanskrit_left"] == 1                   # Pṛthā is a name
    assert any("samuddhartṛ" in f for f in other["flags"])


def test_dashes_and_register_mix():
    one = L.score("The sun does not light that, nor the moon, nor fire; reaching it they do not return—that is my abode.")
    three = L.score("The sun does not light that—nor the moon—nor fire; reaching it they do not return—that is my abode.")
    assert one["metrics"]["dash_excess"] == 0 and three["metrics"]["dash_excess"] == 2
    mixed = L.score("He who neither exulteth nor gets kinda mad is dear unto me.")
    assert mixed["metrics"]["register_mix"] == 1


def test_score_shape_and_speed():
    lines = [CURRENT_15_5, BETTER_15_5, "Above meditation stands the relinquishment of all action's fruit."]
    for x in lines:
        L.score(x, SK_15_5)                                         # warm-up: model and lookups
    t = time.perf_counter()
    for _ in range(5):
        for x in lines:
            r = L.score(x, SK_15_5)
    ms = (time.perf_counter() - t) * 1000 / 15
    assert ms <= 50, ms
    assert set(r) == {"total", "metrics", "flags"} and isinstance(r["total"], float)
