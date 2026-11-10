"""formations.py (plan §7.1 T2): formations and rival phrases for a Sanskrit compound, checked by
ENGLISH_CRAFT §2 step 3d. Expected results come from the dictionaries (english.db), read independently:
'mineless' is Wiktionary 'Without mines'; 'unwasting', 'undeluded', 'unproud' are Wiktionary headwords."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import formations as F  # noqa: E402

if not F.bench.DB.exists():
    pytest.skip(f"English index {F.bench.DB} not built", allow_module_level=True)

NEG = {"stem": "nañ", "words": [], "pos": "particle", "negative": True}


def by_form(cands):
    return {c["form"]: c for c in cands}


# ---------------------------------------------------------------- test 3: collision
def test_mineless_collides_with_mines():
    members = [{"stem": "nir", "words": [], "pos": "particle", "negative": True},
               {"stem": "mama", "words": ["mine"], "pos": "noun", "gloss": "what is mine; possessiveness, ownership"}]
    c = by_form(F.candidates(members, "bahuvrihi"))["mineless"]
    assert c["attested"] and c["collision"] and "mines" in c["collision"]
    assert c["rejected"] and "collides" in c["rejected"]
    assert "mineless" not in by_form(F.formations(members, "bahuvrihi", 5))


def test_attested_in_sense_is_not_a_collision():
    """Control for the collision test: 'houseless' (without a house) is offered as an existing word."""
    members = [NEG, {"stem": "gṛha", "words": ["house"], "pos": "noun"}]
    c = by_form(F.formations(members, "bahuvrihi", 5))["houseless"]
    assert c["kind"] == "attested" and c["collision"] is None


def test_existing_word_of_another_part_of_speech_collides():
    groups = [{"neg": True, "stems": set(), "gloss": set()},
              {"neg": False, "stems": F._stems("waste"), "gloss": set()}]
    ex = F.existing("unwaste", groups, "adj")          # Wiktionary: a verb only
    assert ex["attested"] and ex["collision"].startswith("exists only as another part of speech")


def test_usual_modern_sense_counts():
    """'lossless' fits 'free from loss' (Webster) but its usual modern sense is energy/data."""
    groups = [{"neg": True, "stems": set(), "gloss": set()}, {"neg": False, "stems": F._stems("loss"), "gloss": set()}]
    ex = F.existing("lossless", groups, "adj")
    assert ex["attested"] and ex["collision"] is None and ex["dominant"]


# ---------------------------------------------------------------- test 1–2: un-ADJ, attested status, models
@pytest.mark.parametrize("members, relation, form", [
    ([NEG, {"stem": "vyaya", "words": ["wasting", "decay"], "pos": "noun"}], "bahuvrihi", "unwasting"),
    ([NEG, {"stem": "mūḍha", "words": ["deluded"], "pos": "participle"}], "nan", "undeluded"),
    ([NEG, {"stem": "māna", "words": ["pride", "proud"], "pos": "noun"}], "bahuvrihi", "unproud"),
])
def test_un_adj_found_with_models_and_honest_attestation(members, relation, form):
    c = by_form(F.formations(members, relation, 5))[form]
    assert c["pattern"] == "un-ADJ"
    assert c["attested"] is True and c["kind"] == "attested"      # all three are Wiktionary headwords
    assert len(c["models"]) == 2 and form not in c["models"]
    assert all(m.startswith("un") and F.attested(m) for m in c["models"])


def test_unattested_formation_is_marked_as_a_formation():
    members = [NEG, {"stem": "māna", "words": ["pride"], "pos": "noun"},
               {"stem": "moha", "words": ["delusion"], "pos": "noun", "role": "and"}]
    c = by_form(F.candidates(members, "bahuvrihi"))["prideless and delusionless"]
    assert c["kind"] == "formation" and not c["attested"]
    assert {"useless", "endless"} & set(c["models"]) or len(c["models"]) >= 2


def test_two_models_required(monkeypatch):
    monkeypatch.setattr(F, "models", lambda *a, **k: ("homeless",))
    members = [NEG, {"stem": "moha", "words": ["delusion"], "pos": "noun"}]
    c = by_form(F.candidates(members, "bahuvrihi"))["delusionless"]
    assert c["rejected"] and "two attested models" in c["rejected"]
    assert "delusionless" not in by_form(F.formations(members, "bahuvrihi", 5))


def test_models_share_the_pattern():
    less = F.models("N-less", "delusion", "", "delusionless")
    assert len(less) == 2 and all(m.endswith("less") and "noun" in F.pos_of(m[:-4]) for m in less)
    minded = F.models("ADJ-N-ed", "steady", "minded", "steady-minded")
    assert len(minded) == 2 and all(m.endswith("-minded") for m in minded)


# ---------------------------------------------------------------- bahuvrīhi: possessive -ed
def test_bahuvrihi_yields_possessive_ed():
    members = [{"stem": "jñāna", "words": ["knowledge"], "pos": "noun"},
               {"stem": "cakṣus", "words": ["eye"], "pos": "noun"}]
    c = by_form(F.formations(members, "bahuvrihi", 3))["knowledge-eyed"]
    assert c["pattern"] == "N-N-ed" and c["kind"] == "formation" and len(c["models"]) == 2
    assert all(m.endswith("-eyed") for m in c["models"])
    adj = [{"stem": "ūrdhva", "words": ["high"], "pos": "adv"}, {"stem": "mūla", "words": ["root"], "pos": "noun"}]
    assert by_form(F.formations(adj, "bahuvrihi", 5))["high-rooted"]["pattern"] == "ADJ-N-ed"


def test_ed_without_possessive_sense_is_refused():
    """'desired' means wished-for, not 'having desire'."""
    members = [{"stem": "dhīra", "words": ["steady"], "pos": "adj"}, {"stem": "kāma", "words": ["desire"], "pos": "noun"}]
    forms = by_form(F.candidates(members, "bahuvrihi"))
    assert "steady-desired" not in forms
    assert forms["*-desire+ed"]["rejected"]


def test_up_rooted_collides_with_uprooted():
    """'up' is a preposition, so no ADJ-N-ed is built from it; and the checker calls the closed
    form an existing word of another sense ('uprooted': removed with the roots)."""
    members = [{"stem": "ūrdhva", "words": ["up"], "pos": "adv"}, {"stem": "mūla", "words": ["root"], "pos": "noun"}]
    assert "up-rooted" not in by_form(F.candidates(members, "bahuvrihi"))
    groups = [{"neg": False, "stems": F._stems("up above high"), "gloss": set()},
              {"neg": False, "stems": F._stems("root"), "gloss": set()}]
    assert F.existing("up-rooted", groups, "adj")["collision"]


# ---------------------------------------------------------------- whole words: hybrids
def test_sanskrit_english_hybrid_rejected():
    members = [{"stem": "veda", "words": ["Veda", "scripture"], "pos": "noun", "role": "object"},
               {"stem": "vid", "words": ["know"], "pos": "verb"}]
    forms = by_form(F.candidates(members, "upapada"))
    assert "hybrid" in forms["veda-knowing"]["rejected"]
    assert "scripture-knowing" in by_form(F.formations(members, "upapada", 3))
    diacritic = [{"stem": "guṇa", "words": ["guṇa"], "pos": "noun", "role": "with"},
                 {"stem": "anvita", "words": ["joined"], "pos": "participle"}]
    assert not [c for c in F.candidates(diacritic, "kta-tatpurusa") if c["kind"] != "phrase"]  # not an English word
    assert "diacritics" in F._hybrid("guṇa-joined", set())
    assert "Sanskrit member" in F._hybrid("guna-joined", {"guna"})
    loan = [{"stem": "kriyā", "words": ["karma"], "pos": "noun", "role": "object"},
            {"stem": "bandhin", "words": ["bind"], "pos": "verb"}]
    assert "loanword" in by_form(F.candidates(loan, "upapada"))["karma-binding"]["rejected"]


# ---------------------------------------------------------------- adds nothing; one thing
def test_n_part_only_where_english_reads_agent_means_or_place():
    goal = [{"stem": "āditya", "words": ["sun"], "pos": "noun", "role": "to"},
            {"stem": "gata", "words": ["gone"], "pos": "participle"}]
    assert "adds a relation" in by_form(F.candidates(goal, "kta-tatpurusa"))["sun-gone"]["rejected"]
    agent = [{"stem": "sūrya", "words": ["sun"], "pos": "noun", "role": "by"},
             {"stem": "śuṣka", "words": ["dried"], "pos": "participle"}]
    assert by_form(F.formations(agent, "kta-tatpurusa", 3))["sun-dried"]["kind"] == "attested"


def test_partial_rendering_rejected():
    """a-kṛta-ātman: 'unformed' alone drops the mind."""
    members = [NEG, {"stem": "kṛta", "words": ["formed"], "pos": "participle"},
               {"stem": "ātman", "words": ["mind"], "pos": "noun"}]
    c = by_form(F.candidates(members, "bahuvrihi"))["unformed"]
    assert "drops 'mind'" in c["rejected"]
    assert "unformed-minded" in by_form(F.candidates(members, "bahuvrihi"))


# ---------------------------------------------------------------- the comparison
def test_formation_and_phrase_both_offered_long_phrase_ranks_below():
    members = [{"stem": "jñāna", "words": ["knowledge"], "pos": "noun"},
               {"stem": "cakṣus", "words": ["eye"], "pos": "noun"}]
    top = F.formations(members, "bahuvrihi", 3)
    kinds = [c["kind"] for c in top]
    assert "phrase" in kinds and ("formation" in kinds or "attested" in kinds)
    phrase = next(c for c in top if c["kind"] == "phrase")
    assert phrase["words"] >= 4 and phrase["score"] < top[0]["score"]
    assert all(c["paraphrase"] == "whose eye is knowledge" for c in top)


def test_absolute_phrase_for_participle_bahuvrihi():
    members = [{"stem": "jita", "words": ["conquered"], "pos": "participle"},
               {"stem": "saṅga", "words": ["clinging"], "pos": "noun"},
               {"stem": "doṣa", "words": ["fault"], "pos": "noun"}]
    c = by_form(F.formations(members, "bahuvrihi", 3))["clinging's fault conquered"]
    assert c["pattern"] == "absolute" and c["words"] == 3


# ---------------------------------------------------------------- relation mapping
@pytest.mark.parametrize("compound_type, relation", [
    ("karmadhāraya; 2.1.57 viśeṣaṇaṃ viśeṣyeṇa bahulam; internal asaṅga is nañ-tatpuruṣa, 2.2.6 nañ", "karmadharaya"),
    ("bahuvrīhi, 2.2.24 anekam anyapadārthe; internal akṛta is nañ-tatpuruṣa, 2.2.6 nañ", "bahuvrihi"),
    ("nañ-bahuvrīhi (2.2.24 anekam anyapadārthe)", "bahuvrihi"),
    ("akṣara-pada: nañ-tatpuruṣa (2.2.6)", "nan"),
    ("saptamy-upapada-tatpuruṣa (2.2.19 upapadam atiṅ; √sthā + ka, 3.2.4 supi sthaḥ)", "upapada"),
    ("tṛtīyā-tatpuruṣa (2.1.32 kartṛkaraṇe kṛtā bahulam), containing an itaretara-dvandva", "kta-tatpurusa"),
    ("ṣaṣṭhī-tatpuruṣa (2.2.8, ṣaṣṭhī)", "tatpurusa"),
    ("two words joined by sandhi", None),
])
def test_relation_of(compound_type, relation):
    assert F.relation_of(compound_type) == relation


def test_case_role():
    assert F.case_role("dvitīyā-tatpuruṣa; 2.1.24") == "to"
    assert F.case_role("upapada-tatpuruṣa, 2.2.19 upapadam atiṅ; internal vedānta is ṣaṣṭhī-tatpuruṣa") is None


def test_rare_part_and_floor_keep_ugly_forms_off_the_card():
    """viṣaya-pravāla: 'shooted' (Zipf 1.4) is not heard as a word; 'object-sprouted' piles up five
    consonants. Neither is offered; the phrase remains as the comparison."""
    members = [{"stem": "viṣaya", "words": ["object"], "pos": "noun"},
               {"stem": "pravāla", "words": ["shoot", "sprout"], "pos": "noun"}]
    forms = by_form(F.candidates(members, "bahuvrihi"))
    assert "unintelligible" in forms["object-shooted"]["rejected"]
    top = F.formations(members, "bahuvrihi", 3)
    assert not [c for c in top if c["kind"] == "formation"] and top and top[0]["kind"] == "phrase"


def test_threads():
    """The pipeline calls from worker threads (ch15-v4 failed 15.14 on a shared sqlite connection)."""
    from concurrent.futures import ThreadPoolExecutor
    members = [NEG, {"stem": "mūḍha", "words": ["deluded", "bewildered"], "pos": "participle"}]
    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(lambda _: [c["form"] for c in F.formations(members, "nan", 3)], range(16)))
    assert all(r == results[0] for r in results) and "undeluded" in results[0]
