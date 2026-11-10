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


# ---------------------------------------------------------------- nested members and negation (ch15-v8 audit)
NEG_FORM = __import__("re").compile(r"\b(?:non\w*|un\w+|im\w+|in\w+|\w+less|not|without|free)\b|\bdetachment\b")
SASTRA = {"stem": "śastra", "words": ["weapon"], "pos": "noun"}


def test_nested_nan_in_karmadharaya_keeps_the_negation():
    """a-saṅga-śastra: the particle negates saṅga only; every offered form keeps the negation, and the
    weapon is not negated. 'nonattachment' is a Wiktionary headword ('Lack of attachment')."""
    members = [{"stem": "a", "words": [], "pos": "particle", "negative": True},
               {"stem": "saṅga", "words": ["attachment"], "pos": "noun"}, SASTRA]
    cands = F.candidates(members, "karmadharaya")
    forms = by_form(cands)
    assert "weapon of nonattachment" in forms and "nonattachment's weapon" in forms
    assert "attachment's weapon" not in forms and "weapon of the attachment" not in forms
    assert all(NEG_FORM.search(c["form"]) for c in cands)
    assert not any("drops" in (c["rejected"] or "") for c in cands)
    assert all(c["paraphrase"] == "weapon that is nonattachment" for c in cands)


def test_member_carrying_its_own_negation():
    """asaṅga passed as one negated member: English that already negates is used as given ('detachment'
    for a stem that is itself the privative word), never negated again ('detachmentless')."""
    members = [{"stem": "asaṅga", "words": ["detachment", "nonattachment"], "pos": "noun", "negative": True}, SASTRA]
    forms = by_form(F.candidates(members, "karmadharaya"))
    for f in ("detachment's weapon", "weapon of detachment", "detachment-weapon", "weapon of nonattachment"):
        assert f in forms and not forms[f]["rejected"], f
    assert not [f for f in forms if "nonnon" in f or "less" in f]
    positive = [{"stem": "saṅga", "words": ["attachment"], "pos": "noun", "negative": True}, SASTRA]
    assert "weapon of nonattachment" in by_form(F.candidates(positive, "karmadharaya"))


def test_negative_looking_word_of_a_negated_member_is_not_the_rendering():
    """a-kṣara with kṣara = 'impermanent': 'impermanent' is kṣara, not a-kṣara; 'imperishable' (an
    attested in- word, Wiktionary 'Not perishable') is offered."""
    members = [NEG, {"stem": "kṣara", "words": ["perishable", "impermanent"], "pos": "adjective"}]
    forms = by_form(F.formations(members, "nan", 6))
    assert "impermanent" not in forms and "unimpermanent" not in forms
    assert forms["imperishable"]["kind"] == "attested"


def test_three_member_upapada_renders_every_member():
    """veda-anta-kṛt: the modifiers form 'the Veda's end'; 'Vedanta' is the joined stems' English headword."""
    members = [{"stem": "veda", "words": ["Veda"], "pos": "noun"}, {"stem": "anta", "words": ["end"], "pos": "noun"},
               {"stem": "kṛt", "words": ["maker"], "pos": "noun"}]
    cands = F.candidates(members, "upapada")
    forms = by_form(cands)
    assert not any("drops" in (c["rejected"] or "") for c in cands)
    assert "maker of Vedanta" in by_form(F.formations(members, "upapada", 3))
    assert "maker of the Veda's end" in forms and not forms["maker of the Veda's end"]["rejected"]
    assert "hybrid" in forms["veda-end-maker"]["rejected"]


def test_number_and_kind_bahuvrihi():
    """catur-vidha: 'fourfold' (an attested -fold word) and 'of four kinds' (the plural after a number)."""
    members = [{"stem": "catur", "words": ["four"], "pos": "adjective"},
               {"stem": "vidhā", "words": ["kind", "sort"], "pos": "noun"}]
    forms = by_form(F.formations(members, "bahuvrihi", 3))
    assert forms["fourfold"]["pattern"] == "N-fold" and forms["fourfold"]["kind"] == "attested"
    assert "of four kinds" in forms
    other = [{"stem": "catur", "words": ["four"], "pos": "adj"}, {"stem": "mukha", "words": ["face"], "pos": "noun"}]
    assert "fourfold" not in by_form(F.candidates(other, "bahuvrihi"))      # -fold is only for kind/part heads


def test_dvandva_modifier_with_participle_head():
    """prāṇa-apāna-samāyukta: both breaths are 'breath' -> 'breath-joined' renders all three members;
    with different English and the internal dvandva named, the phrase coordinates them."""
    same = [{"stem": "prāṇa", "words": ["breath"], "pos": "noun", "role": "by"},
            {"stem": "apāna", "words": ["breath"], "pos": "noun", "role": "by"},
            {"stem": "samāyukta", "words": ["joined"], "pos": "participle"}]
    forms = by_form(F.candidates(same, "kta-tatpurusa"))
    assert not forms["breath-joined"]["rejected"] and "joined with breaths" in forms
    diff = [{"stem": "sukha", "words": ["pleasure"], "pos": "noun", "role": "by"},
            {"stem": "duḥkha", "words": ["pain"], "pos": "noun", "role": "by"},
            {"stem": "yukta", "words": ["joined"], "pos": "participle"}]
    typ = "tṛtīyā-tatpuruṣa (2.1.32), containing an itaretara-dvandva"
    forms = by_form(F.candidates(diff, "kta-tatpurusa", typ))
    assert "joined with pleasure and pain" in forms and not forms["joined with pleasure and pain"]["rejected"]


def test_internal_dvandva_attribute_in_bahuvrihi():
    members = [{"stem": "sukha", "words": ["pleasure"], "pos": "noun"}, {"stem": "duḥkha", "words": ["pain"], "pos": "noun"},
               {"stem": "saṃjñā", "words": ["name"], "pos": "noun"}]
    typ = "bahuvrīhi (2.2.24 anekam anyapadārthe), with internal dvandva"
    assert "named pleasure and pain" in by_form(F.candidates(members, "bahuvrihi", typ))


@pytest.mark.parametrize("short, long", [("adj", "adjective"), ("adv", "adverb")])
def test_long_pos_names_accepted(short, long):
    mk = lambda p: [{"stem": "ūrdhva", "words": ["high"], "pos": p}, {"stem": "mūla", "words": ["root"], "pos": "noun"}]  # noqa: E731
    a = [c["form"] for c in F.formations(mk(short), "bahuvrihi", 5)]
    assert a and a == [c["form"] for c in F.formations(mk(long), "bahuvrihi", 5)]


# ---------------------------------------------------------------- articles and number
def test_articles_and_number():
    veda = [{"stem": "veda", "words": ["Veda"], "pos": "noun", "role": "object"},
            {"stem": "vid", "words": ["knower"], "pos": "noun"}]
    assert {"knowing the Veda", "knower of the Veda"} <= set(by_form(F.candidates(veda, "upapada")))
    assert F.the("Krishna") == "" and F.the("Vedanta") == ""            # names that are not one of a class
    soul = [{"stem": "jīva", "words": ["soul"], "pos": "noun"}, {"stem": "bhūta", "words": ["become"], "pos": "participle"}]
    assert "become a soul" in by_form(F.candidates(soul, "karmadharaya"))
    fold = [{"stem": "loka", "words": ["worlds"], "pos": "noun", "role": "of"},
            {"stem": "traya", "words": ["threefold"], "pos": "noun"}]
    forms = by_form(F.candidates(fold, "tatpurusa"))
    assert "threefold world" in forms and "threefold worlds" not in forms
    triad = [{"stem": "loka", "words": ["world"], "pos": "noun", "role": "of"},
             {"stem": "traya", "words": ["triad"], "pos": "noun"}]
    forms = by_form(F.candidates(triad, "tatpurusa"))
    assert "three worlds" in forms and "triad of worlds" in forms and "triad of the world" not in forms
    sun = [{"stem": "āditya", "words": ["sun"], "pos": "noun", "role": "to"},
           {"stem": "gata", "words": ["reached", "gone"], "pos": "participle"}]
    forms = by_form(F.candidates(sun, "kta-tatpurusa"))
    assert "reached the sun" in forms and "reached to the sun" not in forms and "gone to the sun" in forms
    arrived = [{"stem": "āditya", "words": ["sun"], "pos": "noun", "role": "to"},
               {"stem": "gata", "words": ["arrived"], "pos": "participle"}]
    assert "arrived at the sun" in by_form(F.candidates(arrived, "kta-tatpurusa"))      # 'arrive at': a headword
    place = [{"stem": "prakṛti", "words": ["nature"], "pos": "noun", "role": "in"},
             {"stem": "stha", "words": ["situated"], "pos": "adjective"}]
    forms = by_form(F.candidates(place, "upapada"))
    assert "situated in nature" in forms and "situating in nature" not in forms
