"""Tests for scripts/gita/sources/lexical.py (spec §2.2, build B3).

Run: /Users/eeshan/Dev/prakriya/tmp/english/benchenv/bin/python -m pytest scripts/gita/sources/tests/test_lexical.py

Expected values come from the study and survey reports (study/lexical/REPORT.md, survey/meaning/REPORT.md),
from the 221 hand-labelled items of study/lexical/precision.py (fixtures/lexical_labels_7_1-12.json) and from
the source files themselves, not from this module's output."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lexical as L  # noqa: E402

DEVA = re.compile(r"[ऀ-ॿ]")


def _all_texts(obj, key=None):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _all_texts(v, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from _all_texts(v, key)
    elif isinstance(obj, str):
        yield key, obj


@pytest.fixture(scope="module")
def rec():
    cache = {}

    def get(lemma, members=None, base=None):
        k = (lemma, tuple(members or ()), base)
        if k not in cache:
            cache[k] = L.lexical_record(lemma, members, base)
        return cache[k]
    return get


# ---------------------------------------------------------------- tokens: avagraha and whole words
def test_avagraha_restores_the_elided_a():
    assert L.tokens("आश्रयाशो बृहद्भानुः कृशानुः पावकोऽनलः") == ["आश्रयाशो", "बृहद्भानुः", "कृशानुः", "पावको", "अनलः"]
    assert L.tokens("पावको ऽनलः") == ["पावको", "अनलः"]


def test_iti_sandhi_is_split_into_whole_words():
    assert L.tokens("अनित्यनेन लोक इत्यनलः") == ["अनित्यनेन", "लोक", "इति", "अनलः"]
    assert L.tokens("इत्याश्रयाशः") == ["इति", "आश्रयाशः"]


def test_nominal_forms_cover_the_genders_and_sandhi():
    assert {"analaḥ", "analam", "anala", "analo"} <= L.nominal_forms("anala")
    assert {"śaśī", "śaśi"} <= L.nominal_forms("śaśin")
    assert {"manaḥ", "mano"} <= L.nominal_forms("manas")
    assert "ātmā" in L.nominal_forms("ātman")


# ---------------------------------------------------------------- measured defects (study/lexical §3)
def test_anala_amara_entry_is_restored(rec):
    """Defect 4: the tokenizer read ऽनलः as नलः and lost Amara 1.1.127-128 (gretil:43)."""
    r = rec("anala")
    amara = [k for k in r["senses"]["kosha"] if k["work"] == "Amarakośa"]
    assert any(k["num"] == "1.1.66" and k["gretil"] == "Amara 1.1.127–128" and k["concept"] == ["agniḥ"]
               for k in amara)
    assert any(k["gretil_locus"].endswith("amarakosha_gretil_clean.txt:43") for k in amara)


def test_anala_has_no_mention_junk(rec):
    """The old page showed vaḍavānala, tuṣānala, laṅganalaṅghana and two Nirukta lines with -anal- inside
    other words (dhanalābhāya, analpān): none is a whole word anala."""
    r = rec("anala")
    texts = " ".join(t for _, t in _all_texts(r["senses"]))
    for junk in ("vaḍavānala", "tuṣānala", "laṃganalaṃghana", "dhanalābhāya", "analpān"):
        assert junk not in texts
    assert r["senses"]["nirukta"] == []


def test_anala_commentaries_give_both_nirvacanas(rec):
    r = rec("anala")
    com = r["senses"]["amara_commentaries"]
    assert any(c["work"].startswith("Kṣīrasvāmin") and "anityanena loka ityanalaḥ" in c["text"]
               and c["locus"].endswith("amarakoshodghatana_kshirasvamin.txt:571") for c in com)
    assert any(c["work"].startswith("Sarvānanda") and "‘ana ca’" in c["text"]
               and c["locus"].endswith("amaratikasarvasva_sarvananda.html:1363") for c in com)
    # SKD and VCP give the 'never sated' nirvacana
    assert any("tṛpti" in d["text"] for d in r["derivations"] if d["source"] == "Śabdakalpadruma")
    assert {c["dp"] for c in r["root_candidates"]} >= {"02.0065"}


@pytest.mark.parametrize("lemma", ["āśraya", "śaśin", "vijñāna", "pāṇḍu", "arjuna", "dhṛtarāṣṭra", "saṃjaya", "kuru"])
def test_named_lemmas_get_records(rec, lemma):
    """Defect 1: āśraya, śaśin and vijñāna had no page; the owner's names must have records."""
    r = rec(lemma)
    assert not L.is_empty(r), lemma
    assert r["lemma"] == lemma


@pytest.mark.parametrize("lemma", ["pāṇḍu", "arjuna"])
def test_amara_words_for_white(rec, lemma):
    """Amara 1.5.342-343 (GRETIL half-verse numbers): avadātaḥ sito gauro 'valakṣo dhavalo 'rjunaḥ /
    hariṇaḥ pāṇḍuraḥ pāṇḍur īṣatpāṇḍus tu dhūsaraḥ."""
    k = [x for x in rec(lemma)["senses"]["kosha"] if x.get("gretil") == "Amara 1.5.342–343"]
    assert k and "dhavalo'rjunaḥ" in k[0]["text"] and k[0]["gretil_locus"].endswith("amarakosha_gretil_clean.txt:149")


def test_vijnana_amara_and_reverse_senses(rec):
    r = rec("vijñāna")
    assert any(k.get("gretil") == "Amara 1.5.328–329" and "śilpaśāstrayoḥ" in k["text"] for k in r["senses"]["kosha"])
    # reverse senses the labeller marked relevant: pratyaya, upalabdhi, saṃvid can mean vijñāna (Vaijayantī)
    assert {"pratyaya", "upalabdhi", "saṃvid"} <= {x["headword"] for x in r["reverse_senses"]}
    vcp = [x for x in r["senses"]["skd_vcp"] if x["work"] == "Vācaspatya"][0]
    assert any("vedāntokte" in s["gloss"] for s in vcp["senses"])


def test_sasin_chain_from_the_root(rec):
    """śaśin: Dhātupradīpa 'śaśaḥ mṛgabhedaḥ | tadyogāc śaśī candraḥ' (dhatupradipa:531); SKD śaśa + iniḥ."""
    r = rec("śaśin")
    d = [x for x in r["derivations"] if x["source"].startswith("Dhātupradīpa")]
    assert d and d[0]["locus"].endswith("dhatupradipa_samsaadhanii_clean.txt:531") and d[0]["root"]["dp"] == "01.0827"
    assert "śaśa" in r["base_candidates"]
    assert any(x["work"] == "Vācaspatya" for x in r["senses"]["skd_vcp"])


def test_punya_two_roots_and_fragrance(rec):
    r = rec("puṇya")
    assert any(x.get("sutra") == "Uṇ 5.15" and x["locus"].endswith("unadi_wikisource_clean.txt:713")
               for x in r["derivations"])
    dps = {c["dp"] for c in r["root_candidates"]}
    assert "06.0059" in dps and ({"09.0014", "01.1121"} & dps)  # √puṇ and √pū
    vcp = [x for x in r["senses"]["skd_vcp"] if x["work"] == "Vācaspatya"][0]
    assert any(s["n"] == 6 and "gandhau" in s["gloss"] for s in vcp["senses"])
    assert any(x["kind"] == "gloss" and x["khanda"] == "9.2" for x in r["senses"]["nirukta"])


def test_unadi_file_is_cut_at_line_770(rec):
    """Defect 8: lines from 770 are Dayānanda's modern Uṇādikoṣa."""
    for lemma in ("puṇya", "arjuna", "puruṣa", "anala"):
        for d in rec(lemma)["derivations"]:
            if "unadi_wikisource_clean.txt:" in d["locus"]:
                assert int(d["locus"].rsplit(":", 1)[1]) < L.UNADI_CUT
    assert rec("arjuna")["excluded"].get("unadikosa_modern_hits (Dayānanda, lines ≥ 770)", 0) > 0


def test_bhava_root_is_bhu_not_as(rec):
    """Defect 2: the root was chosen alphabetically (√as over √bhū for bhāva, bhūta …)."""
    for lemma in ("bhāva", "bhūta"):
        cands = [c["dp"] for c in rec(lemma)["root_candidates"]]
        assert cands[0] == "01.0001", (lemma, cands)
        assert not {"02.0060", "01.1029", "04.0106"} & set(cands)


def test_pauruṣa_follows_its_base_to_the_nirukta(rec):
    r = rec("pauruṣa", base="puruṣa")
    assert "puruṣa" in r["base_candidates"]
    assert any(x["kind"] == "nirvacana" and "puri" in x["text"] and x["locus"].endswith(":221")
               for x in r["base"]["derivations"] if x["source"] == "Nirukta")
    assert any(x.get("sutra") == "5.2.38" and "pramāṇamasya pauruṣam" in x["text"] for x in r["derivations"])


def test_bhava_nirukta_doctrine_and_bhuta_nighantu(rec):
    assert any(x["kind"] == "doctrine" and x["khanda"] == "1.14" for x in rec("bhāva")["senses"]["nirukta"])
    assert any(x["khanda"] == "1.12" for x in rec("bhūta")["senses"]["nighantu"])


def test_vaijayanti_is_shown_once(rec):
    """Defect 7: each Vaijayantī verse came again from the Yādava copy (17 of 93 items)."""
    for lemma in ("puṇya", "bhāva", "pauruṣa", "vijñāna"):
        works = [x["locus"] for x in rec(lemma)["senses"]["kosha"]]
        assert not any("vaijayanti_sanskrit_kosha" in w for w in works)
        assert len(works) == len(set(works))


def test_compound_members_are_followed(rec):
    """Defect 5: jīvabhūta, savijñāna, aśeṣatas got empty pages."""
    assert L.split_compound("jīvabhūta") == ("jīva", "bhūta")
    assert L.split_compound("madāśraya") == ("mad", "āśraya")
    r = rec("jīvabhūta", members=["jīva", "bhūta"])
    assert [m["lemma"] for m in r["members"]] == ["jīva", "bhūta"]
    assert any(k.get("gretil") == "Amara 3.3.502–503" for k in r["members"][1]["senses"]["kosha"])
    assert L._base_of("aśeṣatas") == "aśeṣa"
    a = rec("aśeṣatas", base="aśeṣa")
    assert any("viśvamaśeṣaṃ" in k["text"] for k in a["base"]["senses"]["kosha"])


# ---------------------------------------------------------------- one script, loci, no English
@pytest.mark.parametrize("lemma", ["anala", "puṇya", "vijñāna", "bhāva", "kuru"])
def test_records_are_iast_with_loci(rec, lemma):
    r = rec(lemma)
    for key, t in _all_texts(r):
        if key == "devanagari":
            continue
        assert not DEVA.search(t), (key, t[:80])
    for t, loc in L._quotes(r):
        assert re.search(r"(:\d+|#\S+)", loc), loc
        assert not loc.startswith("/"), loc


def test_no_bilingual_dictionary_or_english_gloss(rec):
    """Defect 6: MW, AP90, PW and artha_english reached the model."""
    blob = json.dumps([rec(w) for w in ("anala", "vijñāna", "bhāva")] +
                      [L.root_record("01.0001"), L.root_record("07.0007")], ensure_ascii=False)
    assert "artha_english" not in blob and "artha_hindi" not in blob
    for d in ("mw.json", "ap90", "pw.json", "Monier", "Apte"):
        assert d not in blob
    assert not re.search(r"\bto (exist|be|bind|know|kill)\b", blob)


# ---------------------------------------------------------------- root records: homonyms separated
@pytest.mark.parametrize("a,b,artha_a,artha_b", [
    ("07.0007", "04.0074", "yoge", "samādhau"),
    ("02.0059", "04.0067", "jñāne", "sattāyām"),
    ("07.0014", "01.0783", "viśeṣaṇe", "hiṃsāyām"),
])
def test_root_records_separate_homonyms(a, b, artha_a, artha_b):
    ra, rb = L.root_record(a), L.root_record(b)
    assert ra["dhatupatha"]["artha"] == artha_a and rb["dhatupatha"]["artha"] == artha_b
    assert ra["dhatuvrtti"], a
    assert all(b not in x.get("shared_with", []) for x in ra["dhatuvrtti"])
    la = {x["locus"] for x in ra["dhatuvrtti"]}
    lb = {x["locus"] for x in rb["dhatuvrtti"]}
    assert not la & lb
    hom = {h["dp"]: h for h in ra["homonyms"]}
    assert b in hom and hom[b]["artha"] == artha_b


def test_homonym_discrimination_comes_from_the_vrttis():
    """The Kṣīrataraṅgiṇī on vida sattāyām names all the vid roots (line 1056); the Mādhavīya on śiṣ
    asarvopayoge sets aside 'śeṣati … daṇḍake hiṃsāyām' (line 1295 region, study/lexical §2)."""
    vid = {h["dp"]: h for h in L.root_record("04.0067")["homonyms"]}
    assert any(d["locus"].endswith("kshiratarangini_samsaadhanii_clean.txt:1056") for d in vid["02.0059"]["discrimination"])
    sis = {h["dp"]: h for h in L.root_record("07.0014")["homonyms"]}
    assert any("hiṃsāyāṃ" in d["text"] and "daṇḍake" in d["text"] for d in sis["01.0783"]["discrimination"])
    assert L.root_record("01.0001")["daiva"]["text"].startswith("sattāyāṃ bhavati")


def test_yuj_samadhau_entry_is_its_own():
    r = L.root_record("04.0074")
    m = [x for x in r["dhatuvrtti"] if x["work"] == "Mādhavīya Dhātuvṛtti"][0]
    assert m["locus"].endswith("madhaviya_dhatuvrtti_samsaadhanii_clean.txt:995")
    assert "samādhiścittanirodhaḥ" in m["text"]


def test_akhyatacandrika_by_dp_and_upasarga():
    """vijñāna: the bare jñā group 1.2.2 jñāne is shown; abhi-jñā (smaraṇe) and prati-jñā are not."""
    r = L.root_record("09.0043", ["vi"])
    groups = {g["group"] for g in r["akhyatacandrika"]}
    assert "1.2.2" in groups and "1.2.20" not in groups and "1.2.21" not in groups
    assert all(g["upasargas"] in ([], ["vi"]) for g in r["akhyatacandrika"])
    assert r["upasargarthacandrika"] and r["upasargarthacandrika"][0]["upasargas"] == ["vi"]
    # prakṛti: urarī-karoti and tiras-karoti carry a gati the JSON does not record
    k = L.root_record("08.0010", ["pra"])
    assert not any(g["form"].startswith(("urarī", "aṅgī", "tiras", "adhaḥ", "haste")) for g in k["akhyatacandrika"])


def test_root_dhatuvrtti_lines_are_verbatim():
    r = L.root_record("09.0043")
    for x in r["dhatuvrtti"]:
        path, line = x["locus"].rsplit(":", 1)
        src = (L.PRAKRIYA / path).read_text(encoding="utf-8").split("\n")[int(line) - 1]
        assert L.iast(re.sub(r"\s+", " ", src).strip())[:200] == x["text"][:200]


# ---------------------------------------------------------------- failure cases
def test_malformed_inputs_raise():
    with pytest.raises(ValueError):
        L.root_record("7.7")
    with pytest.raises(KeyError):
        L.root_record("11.0001")
    with pytest.raises(ValueError):
        L.lexical_record("")
    with pytest.raises(ValueError):
        L.lexical_record("अनल")


def test_empty_fields_say_why(rec):
    r = rec("dhṛtarāṣṭra")
    assert r["senses"]["kosha"] == [] and "kosha" in r["empty_reason"]
    assert "Bhānujī, Vyākhyāsudhā" in r["missing"]


# ---------------------------------------------------------------- the decisive measurement (spec §5, B3)
@pytest.fixture(scope="module")
def evaluation():
    return L.evaluate_labels()


def test_relevance_on_the_221_labelled_items(evaluation):
    """B3: relevance ≥ 90% on the 221 items labelled in study/lexical (was 64% kośa, 37% Dhātuvṛtti,
    23% Nirukta)."""
    assert evaluation["items"] == 221
    assert evaluation["relevance"] >= 0.90, evaluation["shown_junk"]


def test_recall_is_held(evaluation):
    """Every relevant item that is no longer shown is lost for a stated reason (a source dropped by
    instruction, a verse only in the copy not used, the whole-word rule, or a root keyed to another
    number); none for an unexplained one. Over the sources kept, recall stays ≥ 85%."""
    assert "other" not in evaluation["lost_by_reason"], evaluation["lost_relevant"]
    assert evaluation["recall_sources_kept"] >= 0.85


# ---------------------------------------------------------------- built outputs
MANIFEST = L.OUT_DIR / "manifest.json"


@pytest.mark.skipif(not MANIFEST.exists(), reason="run `lexical.py build` first")
def test_build_manifest_covers_the_named_lemmas():
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert m["provisional"] is True
    for lemma in ("āśraya", "śaśin", "vijñāna", "pāṇḍu", "arjuna", "dhṛtarāṣṭra", "saṃjaya", "kuru", "anala",
                  "jīvabhūta"):
        e = m["lemmas"][lemma]
        assert e["status"] == "provisional" and not e["empty"], lemma
        assert (L.OUT_DIR / e["file"]).exists()
    assert m["lemmas"]["jīvabhūta"]["members"] == ["jīva", "bhūta"]
    assert len(m["roots"]) == 2259


# ---------------------------------------------------------------- audit 2 (2026-11-10): SKD/VCP whole, naming, splits
def _skd_vcp(r, work):
    return [x for x in r["senses"]["skd_vcp"] if x["work"] == work]


def test_tattva_vcp_head_with_bracketed_variant(rec):
    """VCP files tattva under the head 'तत्त्व(त्व)' and SKD under 'त(त्व)त्त्वं'; both were dropped as head
    mismatches. VCP's senses are 1 yāthārthye, 2 svarūpe, 3 brahmaṇi (vcp.json#21955)."""
    r = rec("tattva")
    v = _skd_vcp(r, "Vācaspatya")
    assert v and v[0]["locus"].endswith("#21955 (3210,a)") and v[0]["head"] == "tattva"
    glosses = {s["n"]: s["gloss"] for s in v[0]["senses"]}
    assert glosses[1].startswith("yāthārthye") and glosses[2].startswith("svarūpe") and "brahmaṇi" in glosses[3]
    assert len(v[0]["senses"]) >= 8                        # … 8 sāṅkhyokteṣu prakṛtyādiṣu
    assert _skd_vcp(r, "Śabdakalpadruma")


@pytest.mark.parametrize("lemma,n_min,first,later", [
    ("karman", 5, "vyākaraṇaparibhāṣite", (4, "śāstravihite")),   # sense 1 is unnumbered in the source
    ("siddhi", 12, "ṛddhināmauṣadhe", (8, "mokṣe")),               # '१ऋद्धि…': no space after the digit
])
def test_long_vcp_entries_keep_their_numbered_senses(rec, lemma, n_min, first, later):
    """65 VCP entries over 2,000 characters had collapsed to one unnumbered sense (karman 27,036 chars)."""
    v = _skd_vcp(rec(lemma), "Vācaspatya")[0]
    assert not v.get("unnumbered") and len(v["senses"]) >= n_min
    assert v["senses"][0]["n"] == 1 and v["senses"][0]["gloss"].startswith(first)
    assert any(s["n"] == later[0] and s["gloss"].startswith(later[1]) for s in v["senses"])


@pytest.mark.parametrize("lemma", ["karman", "pāṇḍu", "tattva", "siddhi", "adhikāra", "dhanaṃjaya"])
def test_skd_vcp_entries_are_whole(rec, lemma):
    """The record keeps the whole text of every entry it cites: head, etymology, preamble and senses
    together hold every letter of the entry (was 7.1% of the text over the 115 entries the studies cite)."""
    for e in rec(lemma)["senses"]["skd_vcp"]:
        work = "skd" if e["work"] == "Śabdakalpadruma" else "vcp"
        i = re.search(r"#(\d+)", e["locus"]).group(1)
        full = L._iast_letters(L.iast(L._dict(work)["text"][i][0]))
        kept = L._iast_letters(" ".join([e["head"], e["gender"], e.get("etymology") or "", e.get("preamble") or ""] +
                                        [s["text"] for s in e["senses"]]))
        assert len(kept) >= 0.97 * len(full), (lemma, e["locus"], len(kept), len(full))
        assert all("truncated_chars" not in s for s in e["senses"])


@pytest.mark.parametrize("lemma", ["karman", "āśraya", "yoga", "siddhi", "pāṇḍu", "tattva", "anala", "puṇya"])
def test_skd_head_is_the_entry_head(rec, lemma):
    """The SKD 'head' was overwritten by the last sense segment ('anīpsitañca 4 yathā pāpaṃ…')."""
    for e in _skd_vcp(rec(lemma), "Śabdakalpadruma"):
        assert L._head_key(L.deva(e["head"])) in {L._degeminate(k) for k in L._lemma_keys(lemma)} | \
            {L._degeminate(k).rstrip("ःं") for k in L._lemma_keys(lemma)}, (lemma, e["head"])


def test_skd_head_with_a_space_is_another_word(rec):
    """SKD 'पाण्डु रः' (#21065) is pāṇḍura; it was filed under pāṇḍu by its first space-separated word."""
    assert not any("#21065 " in e["locus"] for e in rec("pāṇḍu")["senses"]["skd_vcp"])


def test_naming_passages_of_pandu(rec):
    """Vyāsa's naming of Pāṇḍu sits in SKD #21051 and VCP #31573 and in the epic at 1.100.17; the record
    dropped it, and the pāṇḍu study said the explanation was not available."""
    r = rec("pāṇḍu")
    srcs = {(x["source"], x.get("ref")) for x in r["naming"]}
    assert ("Śabdakalpadruma", None) in srcs and ("Vācaspatya", None) in srcs
    assert any(x.get("ref", "").startswith("MBh 1.100.") for x in r["naming"])
    for x in r["naming"]:
        t = x.get("text") or " ".join(v["text"] for v in x["verses"])
        assert "pāṇḍutvam" in t or "pāṇḍutva" in t.replace("-", ""), x


def test_naming_passages_of_dhanamjaya_and_pancajanya(rec):
    d = rec("dhanaṃjaya")["naming"]
    assert any("tenāhurmāṃ dhanañjayam" in (x.get("text") or "") for x in d)          # SKD #17570 nirukti
    assert any(x.get("ref", "").startswith("MBh 4.39.") for x in d)
    p = rec("pāñcajanya")["naming"]
    assert any("pāñcajanya iti śrutaḥ" in (x.get("text") or "") for x in p)          # Harivaṃśa via VCP/SKD


@pytest.mark.parametrize("lemma", ["karman", "siddhi", "manas"])
def test_definitions_are_not_naming(rec, lemma):
    """A quotation that defines or classifies ('karma kīrtyate', 'siddhayo 'ṣṭādaśa smṛtāḥ', 'pāṇḍurogāḥ
    smṛtāḥ pañca') is a sense, not a naming passage."""
    for x in rec(lemma)["naming"]:
        assert x["source"].startswith("Mahābhārata") or x["why"].startswith("labelled"), x


@pytest.mark.parametrize("lemma", ["sahasra", "vāyu", "anala", "apara", "mattaḥ", "yathā"])
def test_split_compound_leaves_plain_words_whole(lemma):
    """sahasra -> hasra, vāyu -> ayu, anala -> ala, apara -> ara, mattaḥ -> taḥ, yathā -> hā were fed to
    the session as compound members."""
    assert L.split_compound(lemma) is None


@pytest.mark.parametrize("lemma,members", [
    ("dharmakṣetra", ("dharma", "kṣetra")), ("dhanaṃjaya", ("dhana", "jaya")), ("asaṃśaya", ("a", "saṃśaya")),
    ("akarman", ("a", "karman")), ("hṛṣīkeśa", ("hṛṣīka", "īśa")), ("pāṇḍuputra", ("pāṇḍu", "putra")),
    ("yogeśvara", ("yoga", "īśvara")),
])
def test_split_compound_finds_real_members(lemma, members):
    assert L.split_compound(lemma) == members


# ---------------------------------------------------------------- the epic's own name derivations
NAMES = json.loads((HERE / "fixtures/name_passages_20_names.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def name_hits():
    out = {}
    for n in NAMES["names"]:
        out[n] = {v["ref"]: v for p in L.name_passages(n)["passages"] for v in p["verses"] if v["hit"]}
    return out


def test_name_passages_hits_are_hand_labelled(name_hits):
    """Every hit for the 20 names was read and labelled; a new hit must be labelled before it is trusted."""
    for n, hits in name_hits.items():
        assert set(hits) <= set(NAMES["labels"][n]), (n, sorted(set(hits) - set(NAMES["labels"][n])))


def test_name_passages_precision_and_reference_recall(name_hits):
    """Measured by hand: of the hits, derivations (D) and namings without a reason (N) ≥ 80%; derivations
    alone ≥ 55%; of the 22 reference derivations, ≥ 19 found."""
    labels = [NAMES["labels"][n][r] for n, hits in name_hits.items() for r in hits]
    assert labels.count("D") + labels.count("N") >= 0.8 * len(labels)
    assert labels.count("D") >= 0.55 * len(labels)
    ref = [(n, r) for n, rs in NAMES["reference"].items() for r in rs]
    assert sum(1 for n, r in ref if r in name_hits[n]) >= 19


def test_name_passages_known_derivations(name_hits):
    for n, r in [("arjuna", "MBh 4.39.18"), ("dhanaṃjaya", "MBh 4.39.11"), ("pāṇḍu", "MBh 1.100.17"),
                 ("keśava", "MBh 12.328.43"), ("vāsudeva", "MBh 5.68.3"), ("acyuta", "MBh 12.330.16"),
                 ("madhusūdana", "MBh 6.63.13"), ("saṃjaya", "MBh 5.132.7"), ("hṛṣīkeśa", "MBh 5.68.9")]:
        assert r in name_hits[n], (n, r)
    v = name_hits["arjuna"]["MBh 4.39.18"]
    assert "tena mām arjunaṃ viduḥ" in v["text"] and re.search(r"mahabharata_bori_constituted_iast\.txt:\d+", v["locus"])


def test_name_passages_never_count_addresses_or_the_gita():
    """pārtha and kaunteya are vocatives thousands of times; an address is not a naming. The Gītā
    (MBh 6.23–6.40) is not searched."""
    assert L.name_passages("pārtha")["passages"] == []
    for p in L.name_passages("arjuna")["passages"] + L.name_passages("kṛṣṇa")["passages"]:
        assert not re.match(r"MBh 6\.(2[3-9]|3\d|40)\.", p["ref"])
    with pytest.raises(ValueError):
        L.name_passages("")
