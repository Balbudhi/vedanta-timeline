"""english_select: the English candidate engine (plan §7.1 T1).

The behaviour tests run the real index, dictionaries and embedding model; they are skipped when the
semantic index is incomplete or the local Ollama server does not answer. The junk words asserted
against are the ones the ch15-v4 cards showed (solarization for ādityagata, discharged and dismission
for vimukta, bight and buy for √bhuj, meek for √muc, the "merchandise" sense of release)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import english_bench as B  # noqa: E402
import english_select as S  # noqa: E402


def _ready() -> str | None:
    try:
        if not B.index_state()["complete"]:
            return "semantic index incomplete (english_bench.py build-index)"
    except Exception as e:  # noqa: BLE001
        return f"semantic index unreadable: {e!r}"
    try:
        import ollama
        ollama.Client().embed(model=B.MODEL, input=["probe"])
    except Exception as e:  # noqa: BLE001
        return f"Ollama with {B.MODEL} not answering: {e!r}"[:200]
    return None


_WHY = _ready()
live = pytest.mark.skipif(_WHY is not None, reason=_WHY or "")
RARE = {"archaic", "poetic", "literary", "dated", "obsolete", "rare", "biblical"}


def words(res):
    return [r["word"] for r in res]


# ---------------------------------------------------------------- pure helpers (no index, no model)
def test_pos_codes():
    assert S.pos_code("v. t.") == S.V and S.pos_code("verb") == S.V and S.pos_code("v") == S.V
    assert S.pos_code("n.") == S.N and S.pos_code("noun") == S.N
    assert S.pos_code("a.") == S.A and S.pos_code("s") == S.A and S.pos_code("p. p.") == S.A
    assert S.pos_code("adv.") == S.R and S.pos_code("prep_phrase") == S.PH
    assert S.pos_code("name") == 0


def test_wrappers_and_glosses():
    assert S.strip_wrappers("I sustain") == "sustain"
    assert S.strip_wrappers("having entered into") == "entered into"
    assert S.strip_wrappers("not deluded") == "not deluded"          # a negation is meaning, not a wrapper
    assert S._glosses("To free or liberate; to set free.") == {"free", "liberate", "set free"}


def test_negation_detection():
    assert S.negated("not wasting away") and S.negated("without awareness")
    assert not S.negated("released")
    assert S.neg_core("free of desire") == "desire"


def test_contexts_blend_only_close_senses():
    a = np.array([1.0, 0.0, 0.0])
    b = np.array([0.8, 0.6, 0.0])      # close to a (cos 0.8): paraphrases blend
    c = np.array([0.0, 0.0, 1.0])      # unrelated: left alone
    ctx = S.contexts(np.stack([a, b, c]))
    assert np.allclose(ctx[2], c)
    assert ctx[0] @ b > a @ b          # a's context moved toward b


def test_participle_form():
    assert S._form("release", "participle", S.V, "released") == "released"
    assert S._form("freed", "participle", S.V, "released") == "freed"          # already a form
    assert S._form("dispread", "participle", S.V, "spread forth") == "dispread"  # inflects as its tail
    assert S._form("spread", "participle", S.V, "spreading forth") == "spreading"
    assert S._form("release", "verb", S.V, "release") == "release"


# ---------------------------------------------------------------- behaviour on the real data
@live
def test_sun_junk_rejected():
    res = S.select({"senses": [{"words": "gone into the sun", "pos": "participle"},
                               {"words": "dwelling in the sun", "pos": "adj"}], "image": "going to the sun"}, "√gam")
    assert not {"solarization", "sunburnt", "daylight", "sunny"} & set(words(res))


@live
def test_released_junk_rejected_and_pos_matched_definition():
    res = S.select({"senses": [{"words": "released", "pos": "participle"}, {"words": "set free", "pos": "participle"}],
                    "image": "letting go"}, "√muc")
    ws = words(res)
    assert not {"discharged", "dismission", "meek", "removed", "leaving"} & set(ws)
    assert "released" in ws or "set free" in ws
    for r in res:
        assert "merchandise" not in r["definition"]
        assert r["pos"] in ("verb", "adj")
    rel = next(r for r in res if r["word"] in ("released", "set free"))
    assert "free" in rel["definition"].lower() or "liberat" in rel["definition"].lower()
    assert rel["source"] and rel["locus"]


@live
def test_bhuj_homonymous_cognates_rejected():
    res = S.select({"senses": [{"words": "enjoying", "pos": "participle"},
                               {"words": "experiencing", "pos": "participle"}]}, "√bhuj")
    assert not {"bight", "buy", "elbow", "bow", "bee"} & set(words(res))
    assert {"enjoying", "enjoy", "experiencing", "experience"} & set(words(res))


@live
@pytest.mark.parametrize("sense,root,word", [
    ({"senses": [{"words": "stand", "pos": "verb"}, {"words": "remain in place", "pos": "verb"}]}, "√sthā", "stand"),
    ({"senses": [{"words": "yoke", "pos": "noun"}]}, "√yuj", "yoke"),
    ({"senses": [{"words": "know", "pos": "verb"}, {"words": "understand", "pos": "verb"}]}, "√jñā", "know"),
])
def test_live_root_echo_passes(sense, root, word):
    res = S.select(sense, root)
    hit = next((r for r in res if r["word"] == word), None)
    assert hit is not None, words(res)
    assert any(w.startswith("root echo") for w in hit["why"])


@live
def test_archaic_exact_word_surfaces():
    # Wiktionary: abide (verb) "To stay; to continue in a place …", tagged archaic: the scriptural word
    res = S.select({"senses": [{"words": "remain", "pos": "verb"}, {"words": "stay in place", "pos": "verb"}]}, "√sthā")
    hit = next((r for r in res if r["word"] == "abide"), None)
    assert hit is not None and hit["register"] == "archaic", res
    assert "arrest" not in words(res)          # its obsolete "to stay, remain" is misheard (step 4)


@live
def test_negated_sense_gets_negative_words_only():
    res = S.select({"senses": [{"words": "not deluded", "pos": "adj"}, {"words": "unbewildered", "pos": "adj"}]})
    ws = set(words(res))
    assert "undeluded" in ws
    assert not {"naive", "innocent", "pure", "bewildered", "deluded", "confused"} & ws


@live
def test_output_shape_and_threshold():
    res = S.select({"senses": [{"words": "radiance", "pos": "noun"}, {"words": "brilliance", "pos": "noun"}]}, k=4)
    assert 1 <= len(res) <= 4
    keys = {"word", "pos", "definition", "source", "locus", "score", "why", "found_by", "zipf", "stress", "origin",
            "register"}
    for r in res:
        assert keys <= set(r)
        assert S.THRESHOLD <= r["score"] <= 1.0
        assert len(r["definition"]) <= 160
        assert r["found_by"] in ("meaning", "thesaurus", "rare", "root-echo", "image", "remembered")
    assert [r["score"] for r in res] == sorted((r["score"] for r in res), reverse=True)


# ---------------------------------------------------------------- the meaning call's real senses (ch15-v5)
def test_variants_normalise_descriptive_senses():
    def rows(words, pos):
        return {(r["words"], r["pos"]) for r in S.variants(words, pos) if r["own"]}
    assert ("moon", "noun") in rows("the moon", "noun")
    assert ("leaves", "noun") in rows("tree leaves", "noun")
    assert ("light", "noun") in rows("shining light", "noun")
    assert ("know", "verb") in rows("have knowledge of", "verb")
    assert ("nourish", "verb") in rows("give nourishment", "verb")
    assert ("perceive", "verb") in rows("do not perceive", "verb")      # the line carries the negation
    assert ("perishable", "adj") in rows("perishable one", "noun")
    assert ("bewildered", "participle") in rows("thoroughly bewildered", "participle")
    assert {("whole", "adjective"), ("complete", "adjective")} <= rows("whole and complete", "adjective")
    assert ("hearing", "noun") in rows("hearing faculty", "noun")      # a generic head gives way
    assert not any(w == "faculty" for w, _ in rows("hearing faculty", "noun"))
    assert ("come", "verb") not in rows("come back", "verb")           # a phrasal verb is not its verb
    assert ("shine", "verb") not in rows("makes shine", "verb")        # causative, not "shine"
    neg = [r for r in S.variants("free from decay", "adjective") if r["neg"]]
    assert neg and neg[0]["neg"] == "decay"


def test_light_verb_noun_is_not_offered_for_a_verb():
    r = {x["words"]: x for x in S.variants("give nourishment", "verb")}
    assert r["nourishment"]["gen"] and not r["nourishment"]["own"]


@live
@pytest.mark.parametrize("sense,want", [
    ({"senses": [{"words": "shining light", "pos": "noun"}], "remembered": ["radiance", "light", "brilliance", "splendour"]},
     {"radiance", "light"}),
    ({"senses": [{"words": "tree leaves", "pos": "noun"}], "remembered": ["leaves", "foliage"]}, {"leaves", "leaf"}),
    ({"senses": [{"words": "the moon", "pos": "noun"}]}, {"moon"}),
    ({"senses": [{"words": "free from decay", "pos": "adjective"}],
      "remembered": ["imperishable", "undecaying", "unfailing", "without decay"]}, {"imperishable", "undecaying"}),
    ({"senses": [{"words": "have knowledge of", "pos": "verb"}], "remembered": ["knows", "understands", "has knowledge of"]},
     {"know"}),
])
def test_live_real_senses_are_not_starved(sense, want):
    ws = set(words(S.select(sense)))
    assert want & ws, ws


@live
def test_live_heads_are_used_and_optional():
    base = {"senses": [{"words": "strength as means", "pos": "noun"}]}
    with_heads = {"senses": [{"words": "strength as means", "pos": "noun", "heads": ["might", "vigour"]}]}
    assert {"might", "vigour", "vigor"} & set(words(S.select(with_heads)))
    assert isinstance(S.select(base), list)


@live
def test_live_closed_class_sense_has_no_candidates():
    assert S.select({"senses": [{"words": "and also", "pos": "particle"}]}) == []
