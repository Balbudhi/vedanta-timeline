"""Tests for scripts/gita/sources/commentary.py (spec §2.4, build step B2).

Expected values come from the commentary study (study/commentaries/REPORT.md, handcheck.tsv) and the
doctrine survey, and from the hand-check gold in tests/data/commentary_handcheck_gold.json, which was written
by reading the cleaned passages, not from the aligner's output. Each measured defect of the report has a
regression test here.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import commentary as C  # noqa: E402

GOLD = json.loads((HERE / "data/commentary_handcheck_gold.json").read_text(encoding="utf-8"))
UNIT_VERSES = sorted({u["verse"] for u in GOLD["units"]} | {"1.1", "7.4", "7.6", "7.7", "7.8", "7.10"},
                     key=C.vorder)


@pytest.fixture(scope="session")
def records():
    return {v: C.build_record(v) for v in UNIT_VERSES}


# ------------------------------------------------------------------------------------------- helpers
def _letters(s: str) -> tuple[str, list[int]]:
    out, pos = [], []
    for i, ch in enumerate(s):
        n = C.norm_word(ch)
        if n and re.match(rf"[{C.IAST_LETTERS}]", n):
            out.append(n)
            pos.append(i)
    return "".join(out), pos


def find_spans(text: str, excerpt: str) -> list[tuple[int, int]]:
    """Every occurrence of `excerpt` in `text`, compared on letters only (punctuation, spacing, hyphens and
    avagraha ignored)."""
    t, tp = _letters(text)
    e, _ = _letters(excerpt)
    spans, k = [], t.find(e)
    while e and k >= 0:
        spans.append((tp[k], tp[k + len(e) - 1] + 1))
        k = t.find(e, k + 1)
    return spans


def gold_spans(rec: dict, work: str, excerpts: list[str]) -> list[tuple[int, int, int]]:
    out = []
    for pi, p in enumerate(rec["passages"]):
        if p["work"] != work:
            continue
        for ex in excerpts:
            out += [(pi, a, b) for a, b in find_spans(p["text"], ex)]
    return out


def unit_records(rec: dict, tokens: list[int]) -> list[dict]:
    return [g for g in rec["word_glosses"] if g["token"] in tokens or set(g.get("tokens", [])) & set(tokens)]


def on_target(g: dict, spans: list[tuple[int, int, int]]) -> bool:
    a, b = g["span"]
    return any(pi == g["passage"] and a < y and x < b for pi, x, y in spans)


def evaluate(records: dict) -> dict:
    pairs = hit = 0
    attached = correct = 0
    misses, false = [], []
    for u in GOLD["units"]:
        rec = records[u["verse"]]
        recs = unit_records(rec, u["tokens"])
        spans = {w: gold_spans(rec, w, ex) for w, ex in u["works"].items()}
        for w in u["works"]:
            pairs += 1
            if any(g["work"] == w and on_target(g, spans[w]) for g in recs):
                hit += 1
            else:
                misses.append((u["unit"], w))
        for g in recs:
            attached += 1
            if g["work"] in spans and on_target(g, spans[g["work"]]):
                correct += 1
            else:
                false.append((u["unit"], g["work"], g["pratika"], g["gloss"][:80]))
    return {"pairs": pairs, "recall_hits": hit, "recall": hit / pairs, "attached": attached, "correct": correct,
            "precision": correct / max(attached, 1), "misses": misses, "false": false}


# ------------------------------------------------------------------------------------------- gold sanity
def test_gold_excerpts_are_in_the_passages(records):
    """Every gold excerpt is text of that work's passage on that verse (guards the cleaning, too)."""
    missing = []
    for u in GOLD["units"]:
        rec = records[u["verse"]]
        for w, exs in u["works"].items():
            for ex in exs:
                if not gold_spans(rec, w, [ex]):
                    missing.append((u["unit"], w, ex[:50]))
    assert not missing, missing


# ------------------------------------------------------------------------------------------- B2 tests
def test_gloss_recall_and_precision_on_handcheck(records):
    """B2 hand-check, an overlap measure: a gloss 'hits' when its span overlaps a gold excerpt sentence. It
    rewarded uncut spans, so it overstated precision (audit 2). Since the glosses are cut at the
    commentators' markers (2026-11-10) recall fell from 131/143 (91.6%) to 108/143 (75.5%). Of the 23 pairs
    lost: 8 overlapped the gold sentence without glossing (the pratīka repeated, a lead-in, 'tān sarvān',
    'mayi' after another compound); 5 are 'kaścid eva', a particle alone, which the rule now drops; 10 are
    real glosses the cut misses (sāttvikabhāvāḥ -> śamadamādayaḥ; dharmeṇa -> śāstrārthena; kaścid -> eko …
    vivekaḥ san; kāmarāgādeḥ -> kāmarāgādinā; maddāsya…bhāvena; jñānavijñāne -> jñānakriye eva; bhāvā ->
    … romāñcādayaḥ; vibhāvasur agniḥ in three copies).
    Precision on the gloss itself is measured by hand in test_gloss_precision_on_200_labels."""
    r = evaluate(records)
    print(f"\nhand-check: recall {r['recall_hits']}/{r['pairs']} = {r['recall']:.1%}; "
          f"precision {r['correct']}/{r['attached']} = {r['precision']:.1%}")
    print("misses:", r["misses"])
    print("false:", r["false"][:40])
    assert r["recall"] >= 0.75
    assert r["precision"] >= 0.95


MADHVA_GOLD = {
    "7.1": "atīva snehayuktamanāḥ", "7.2": "viśeṣajñānam", "7.3": "daurlabhyaṃ jñānasyāha",
    "7.4": "mahato'haṅkāra evāntarbhāvaḥ", "7.5": "jīvabhūtā – śrīḥ", "7.6": "na kevalaṃ te jagatprakṛtī",
    "7.7": "ahameva parataraḥ", "7.8": "raso'hamityādi vijñānam", "7.9": "puṇyo gandhaḥ",
    "7.10": "raso'hamityādi vijñānam", "7.11": "kāmarāgavivarjitam", "7.12": "tadanādhāratvamucyate",
}


def test_madhva_aligned_12_of_12(records):
    """B2: Madhva sits on the right verse in 12 of 12 (study: 5 of 12). 7.5's comment closed '॥ 05 ॥', the
    7.8-7.11 comment closed '॥ 08-11 ॥', and 7.12's own gloss must each reach their verse."""
    ok = 0
    for v, needle in MADHVA_GOLD.items():
        rec = records.get(v) or C.build_record(v)
        ps = [p for p in rec["passages"] if p["work"] == "madhva.gbh"]
        assert len(ps) == 1, (v, [p["covers"] for p in ps])
        assert v in ps[0]["covers"]
        ok += needle in ps[0]["text"]
        # no Madhva passage is just the verse
        assert not C.is_verse_line(ps[0]["text"], [v])
    assert ok == 12


def test_madhva_group_stored_once_with_covers():
    lib = C.library()
    grp = [p for p in lib.passages if p.work == "madhva.gbh" and "7.9" in p.covers]
    assert len(grp) == 1 and grp[0].covers == ["7.8", "7.9", "7.10", "7.11"]


def test_madhva_tag_pattern():
    assert C.MADHVA_TAG.findall("॥ 05 ॥ x ॥08-11॥ ॥ 08-11 ॥ ॥12॥") == [("05", ""), ("08", "11"), ("08", "11"),
                                                                       ("12", "")]


def test_no_duplicate_work(records):
    """B2: no work appears twice (study: Śaṅkara, Rāmānuja and Madhva twice in every packet)."""
    for v, rec in records.items():
        works = [p["work"] for p in rec["passages"]]
        covers_by_work = {}
        for p in rec["passages"]:
            covers_by_work.setdefault(p["work"], []).append(tuple(p["covers"]))
        dup = {w: c for w, c in covers_by_work.items() if len(c) > 1 and len(set(c)) < len(c)}
        assert not dup, (v, dup)
        assert all(p["copy"] == "primary" for p in rec["passages"]), v
        assert len(set(rec["works"])) == len(C.WORKS)
        del works


def test_all_700_records_have_no_duplicate_copy():
    """Every verse: one passage per (work, covers); the second copy only as variants."""
    lib = C.library()
    seen = {}
    for p in lib.passages:
        key = (p.work, tuple(p.covers), p.text[:80])
        assert key not in seen, key
        seen[key] = 1
    for ref, idxs in lib.by_verse.items():
        srcs = {}
        for i in idxs:
            p = lib.passages[i]
            srcs.setdefault(p.work, set()).add(p.src)
        both = {w: s for w, s in srcs.items() if len(s) > 1}
        assert not both, (ref, both)
        keys = [(lib.passages[i].work, tuple(lib.passages[i].covers)) for i in idxs]
        assert len(keys) == len(set(keys)), (ref, keys)


def test_visvanatha_baladeva_yamuna_present(records):
    """B2: Viśvanātha and Baladeva are present (study: complete and unused); Yāmuna at chapter level."""
    rec = records["7.2"]
    works = {p["work"] for p in rec["passages"]}
    assert {"visvanatha.ssv", "baladeva.gbh"} <= works
    assert rec["chapter_context"] and "saptama ucyate" in rec["chapter_context"][0]["text"]
    lib = C.library()
    cov = {w: {r for p in lib.passages if p.work == w for r in p.covers} for w in ("visvanatha.ssv", "baladeva.gbh")}
    # survey counts 691 / 692 verses with text; Viśvanātha's 'nothing.' blocks are no_comment, not text
    assert len(cov["baladeva.gbh"]) >= 685
    assert len(cov["visvanatha.ssv"]) >= 640


def test_every_gita_commentary_in_the_library_is_included():
    lib = C.library()
    present = {p.work for p in lib.passages}
    assert present == set(C.WORKS) - {"yamuna.gas"}
    assert len(lib.yamuna) == 18


def test_4comm_chapter1_offset_and_unheaded_verses():
    """GRETIL 4comm: 1.37-1.46 are BORI 1.38-1.47 (survey); 2.35 has no heading of its own."""
    ps, mula, st, nc = C.read_4comm()
    sri = {tuple(p.covers): p for p in ps if p.work == "sridhara.sub"}
    assert any(c == ("2.35",) for c in sri), "2.35 split from the 2.34 section"
    assert ("1.47",) in sri or any("1.47" in c for c in sri)
    assert st["unheaded"] >= 10
    assert all(n["reason"] == "the file reads 'nothing.'" for n in nc)


def test_sankara_negation_variant_7_11(records):
    """The 7.11 reversal (VT 'tṛṣṇā-saṃnikṛṣṭeṣu' against gita/gita 'tṛṣṇā asaṃnikṛṣṭeṣu') is a variant."""
    p = next(p for p in records["7.11"]["passages"] if p["work"] == "sankara.gbh")
    hits = [v for v in p["variants"] if "saṃnikṛṣṭeṣu" in v.get("this", "") and "asaṃnikṛṣṭeṣu" in v.get("other", "")]
    assert hits, [v for v in p["variants"]][:10]
    assert "tṛṣṇā-saṃnikṛṣṭeṣu" in hits[0]["this"]


def test_sankara_gg_introduction_moved_to_next_verse():
    """gita/gita Śaṅkara ends 7.1 with '…||tacca madviṣayam' (gg#4464): it is 7.2's avatarana."""
    ps, _ = C.read_gg(14)
    p71 = next(p for p in ps if p.covers == ["7.1"])
    p72 = next(p for p in ps if p.covers == ["7.2"])
    assert "tacca madviṣayam" not in p71.text
    assert p72.avatarana and p72.avatarana.startswith("tacca madviṣayam")
    # chapter 18 exists only in gita/gita: it is the primary copy there
    lib = C.library()
    assert any(lib.passages[i].work == "sankara.gbh" for i in lib.by_verse["18.66"])


def test_desika_7_1_7_2_split(records):
    """Deśika's comment on 7.1 sat in the 7.2 record after the six-chapter introduction (gg#4475)."""
    p1 = next(p for p in records["7.1"]["passages"] if p["work"] == "desika.tc")
    p2 = next(p for p in records["7.2"]["passages"] if p["work"] == "desika.tc")
    assert "ābhimukhyamupasargavivakṣitam" in p1["text"]
    assert p1["avatarana"] and "ṣaṭkasaṅgatim" in p1["avatarana"]
    assert "ābhimukhyamupasargavivakṣitam" not in p2["text"]
    assert "viviktākāraviṣayaṃ jñānam" in p2["text"]


def test_placeholders_dropped(records):
    """778 placeholder passages ('No commentary.', 'did not comment on this sloka') become no_comment."""
    lib = C.library()
    assert not any(re.search(r"did not comment|No commentary|Sanskrit Commentary By", p.text) for p in lib.passages)
    assert sum(1 for n in lib.no_comment if n["reason"].startswith("placeholder")) >= 700


def test_text_is_clean_iast(records):
    """One script, NFC, ṃ; no Devanāgarī, Bengali, CSS or ===== lines; citations as [cite …]."""
    lib = C.library()
    for p in lib.passages:
        t = p.text
        assert not re.search(r"[ऀ-ॿঀ-৿]", t), (p.work, p.locus)
        assert "ṁ" not in t and "=====" not in t and "{" not in t
        assert not re.search(r"\d+\s?\|\s?\d+", t), (p.work, p.locus, re.search(r".{20}\d+\s?\|\s?\d+.{10}", t))
        assert t == C.unicodedata.normalize("NFC", t)


def test_citation_rewrite():
    assert C.rewrite_citations("yoge tv imāṃ śṛṇu 2|39 iti")[0] == "yoge tv imāṃ śṛṇu [cite BhG 2.39] iti"
    assert C.rewrite_citations("chāṃ.u.7.26|2 ityādi")[0] == "[cite chāṃ.u. 7.26.2] ityādi"
    assert C.rewrite_citations("(gītā 7|19)")[0] == "[cite BhG 7.19]"          # the report's example
    assert C.rewrite_citations("kaścana manuḥ8|351 iti")[0] == "kaścana manuḥ [cite 8.351] iti"
    assert C.rewrite_citations("bṛ.u.2|4|5 ity")[0] == "[cite bṛ.u. 2.4.5] ity"
    assert "[cite" not in C.rewrite_citations("||7.1||")[0]


def test_sigla_moved_to_variants():
    """Abhinavagupta's manuscript sigla (study: 1,164 inline) go to variants."""
    text, notes = C.extract_sigla("sāṃsārikadharmāṇāṃ (S sāṃsārikatvadharmāṇāṃ) sarveṣāṃ (S omits sā)", "abhinava.gas")
    assert "(S" not in text and len(notes) == 2
    lib = C.library()
    ab = [p for p in lib.passages if p.work == "abhinava.gas"]
    assert not any(re.search(r"\(\s*S\b|\bomits\b", p.text) for p in ab)
    assert sum(1 for p in ab for v in p.variants if v["kind"] == "siglum") > 500


def test_hyphens_kept_as_member_boundaries():
    text, members = C.strip_hyphens("sa-vijñānaṃ vijñāna-sahitaṃ – iti")
    assert text == "savijñānaṃ vijñānasahitaṃ – iti"
    assert members == [2, 18]


def test_bengali_danda_mapped():
    assert C.deva_to_iast("इति৷") == "iti|"


def test_disputes_reach_the_right_token(records):
    """Every disputed reading the report quotes reaches its token, as kind 'dispute'."""
    for d in GOLD["disputes"]:
        rec = records[d["verse"]]
        cands = [g for g in rec["word_glosses"] if g["work"] == d["work"] and g["token"] == d["token"]]
        spans = gold_spans(rec, d["work"], [d["excerpt"]])
        hit = [g for g in cands if on_target(g, spans)]
        assert hit, (d["note"], [(g["pratika"], g["gloss"][:60], g["kind"]) for g in cands])
        assert any(g["kind"] == "dispute" for g in hit), (d["note"], [(g["kind"], g["gloss"][:60]) for g in hit])
        if "against" in d:
            assert any(g.get("against") == d["against"] for g in hit), (d["note"], [g.get("against") for g in hit])


def test_abhinava_adhyatma_reading_on_1_1(records):
    """Abhinavagupta's 1.1 reading (kuru = karaṇa; the body as kṣetra; pāṇḍuḥ śuddhaḥ) glosses each word."""
    rec = records["1.1"]
    for x in GOLD["abhinava_1_1"]:
        gs = [g for g in rec["word_glosses"] if g["work"] == "abhinava.gas" and g["token"] == x["token"]]
        p = next(i for i, q in enumerate(rec["passages"]) if q["work"] == "abhinava.gas")
        spans = [(p, a, b) for a, b in find_spans(rec["passages"][p]["text"], x["excerpt"])]
        assert any(on_target(g, spans) for g in gs), (x, [(g["pratika"], g["gloss"][:60]) for g in gs])


def test_avagraha_and_kascid_units():
    """'nalo is matched as analaḥ; kaś cid is one unit (study: 10 tokens had no gloss, incl. 'nalo and kaś cid)."""
    _, units = C.verse_units("7.4")
    m = C.Matcher(units)
    assert units[m.match("analaḥ").unit].pada == "'nalo"
    _, units = C.verse_units("7.3")
    m = C.Matcher(units)
    h = m.match("kaścid")
    assert h and units[h.unit].tokens == [2, 3]


def test_matcher_members_and_inflections():
    """Compound members, inflected and run-together forms resolve (study's list of causes)."""
    _, u2 = C.verse_units("7.2")
    m = C.Matcher(u2)
    assert u2[m.match("vijñānaṃ").unit].pada == "savijñānam" and m.match("vijñānaṃ").member == "vijñāna"
    _, u1 = C.verse_units("7.1")
    m = C.Matcher(u1)
    assert u1[m.match("madāśrayeṇa").unit].pada == "madāśrayaḥ"
    assert u1[m.match("madāśrayo'ham").unit].pada == "madāśrayaḥ"
    _, u9 = C.verse_units("7.9")
    m = C.Matcher(u9)
    assert u9[m.match("vibhāvasāvagnau").unit].pada == "vibhāvasau"
    _, u11 = C.verse_units("7.11")
    m = C.Matcher(u11)
    assert u11[m.match("śāstrārthenāviruddhaḥ").unit].pada == "dharmāviruddho"
    _, u12 = C.verse_units("7.12")
    m = C.Matcher(u12)
    assert m.match("svabhāvānām") is None and m.match("avaśyaṃbhāvāt") is None     # the study's 4 false hits


def test_no_three_per_author_cap(records):
    rec = records["7.2"]
    per = {}
    for g in rec["word_glosses"]:
        per[(g["token"], g["work"])] = per.get((g["token"], g["work"]), 0) + 1
    assert max(per.values()) > 3


def test_glosses_not_duplicated(records):
    """Study: 55% of gloss records were one clause attached to 3+ tokens. Now no span is attached to 3+ tokens."""
    for v, rec in records.items():
        by_span = {}
        for g in rec["word_glosses"]:
            by_span.setdefault((g["passage"], tuple(g["span"])), set()).add(g["token"])
        assert max((len(t) for t in by_span.values()), default=0) <= 2, v


def test_locus_and_bad_input():
    with pytest.raises(ValueError):
        C.parse_locus("7.31")
    with pytest.raises(ValueError):
        C.parse_locus("seven")
    with pytest.raises(KeyError):
        C.term_passages("nonexistent-term")


def test_term_passages():
    r = C.term_passages("prakṛti")
    assert r["term"] == "prakṛti" and "7.4" in r["gita_verses"]
    assert any(d["work_id"] == "samkhyakarika" for d in r["defining_passages"])
    assert all("ṁ" not in d["quote"] for d in r["defining_passages"])
    assert sum(1 for d in r["defining_passages"] if d["verified"]) >= len(r["defining_passages"]) - 2


def test_record_schema(records):
    rec = records["7.2"]
    assert rec["schema"] == "commentary-witness-v2" and rec["verse"] == "7.2"
    for g in rec["word_glosses"]:
        assert set(g) >= {"token", "pada", "member", "work", "pratika", "gloss", "kind", "locus", "passage", "span"}
        assert g["kind"] in C.KIND_ORDER
        p = rec["passages"][g["passage"]]
        assert p["work"] == g["work"]
        assert g["pratika"] == "" or g["pratika"] in p["text"][g["span"][0]:g["span"][1]]
        assert re.match(r"(VT/\S+:\d+|GG#[\d,]+)$", g["locus"]), g["locus"]
    for p in rec["passages"]:
        assert p["covers"] and all(re.fullmatch(r"\d+\.\d+", c) for c in p["covers"])



# ------------------------------------------------------------------------------------------- audit 2 (2026-11-10)
LABELS = json.loads((HERE / "fixtures/commentary_gloss_labels_200.json").read_text(encoding="utf-8"))


def _present(row: dict) -> bool:
    rec = C.verse_witnesses(row["verse"])
    return any(g["work"] == row["work"] and g["token"] == row["token"] and g["pratika"] == row["pratika"]
               and g["gloss"] == row["gloss"] for g in rec["word_glosses"])


def test_gloss_precision_on_200_labels():
    """Precision on the gloss itself, by hand on 200 random glosses before and 200 after the cut
    (fixtures/commentary_gloss_labels_200.json): before 97/200 usable (48.5%); after 106/200 (53.0%) at the
    draw, and 101/183 (55.2%) of the drawn rows the final build still produces (later rules removed 17 rows,
    12 of them unusable). The rows still produced must stay ≥ 90% of the sample (else label a fresh one)
    and ≥ 55% usable."""
    before, after = LABELS["before"]["rows"], LABELS["after"]["rows"]
    assert sum(r["usable"] for r in before) == 97 and len(before) == 200
    present = [r for r in after if _present(r)]
    assert len(present) >= 0.90 * len(after), "the glosses changed: label a fresh sample"
    prec = sum(r["usable"] for r in present) / len(present)
    print(f"\nafter: {sum(r['usable'] for r in present)}/{len(present)} = {prec:.1%} (before 48.5%)")
    assert prec >= 0.55


def test_verb_and_particle_glosses_are_dropped():
    """Audit 2: Śaṅkara āsaktamanāḥ -> 'bhavati', adhikāro -> ''stu', saṅgo -> ''stv', te -> 'syāt tadā'."""
    for v in ("7.1", "7.2", "7.3", "2.47", "11.6"):
        for g in C.verse_witnesses(v)["word_glosses"]:
            words = [C.norm_word(w) for w in C.WORD_TOKEN.findall(g["gloss"])]
            if (words and words[0] == "yathā") or C._verbal(g["pada"]) or C._verbal(g["pratika"]):
                continue                          # the adverb idiom; a verb glossed by a verb (vakṣyāmi)
            assert not (words and all(C._verbal(w) or w in C.STOP or w in C.GLUE for w in words)), (v, g["pratika"], g["gloss"])
    r = C.verse_witnesses("7.1")
    assert not any(g["work"] == "sankara.gbh" and g["gloss"] == "bhavati" for g in r["word_glosses"])


@pytest.mark.parametrize("pratika,pada,text,expect,mode", [
    ("udapāne", "udapāne", "kṣudrajalāśaye | jātāv ekavacanam", "kṣudrajalāśaye", "apposition"),
    ("vaco", "vacaḥ", "vākyaṃ śruṇu", "vākyaṃ", "apposition"),
    ("āsaktaṃ", "āsaktamanāḥ", "mano yasya saḥ mayy āsaktamanāḥ", "mano yasya saḥ", "vigraha"),
    ("avyayam", "avyayam", "akṣayaphalam ity arthaḥ | karmaṇā tu", "akṣayaphalam", "closer"),
    ("asaṃśayaṃ", "asaṃśayaṃ", "yathā syāt tathā | kṛṣṇa eva", "yathā syāt tathā", "adverbial"),
    ("spṛhā", "spṛhā", "viṣayecchā – rajasi pravṛddhe", "viṣayecchā", "apposition"),
    ("āsaktamanā", "āsaktamanāḥ", "bhavati", "", "none"),
    ("phalāt", "phaleṣu", "duḥkhāt", "", "none"),
    ("yuddhasya", "yuddhāc", "pāpahetutvasya", "", "none"),
    ("pārtha", "pārtha", "mayi paramātmani bhagavati", "", "none"),
])
def test_cut_gloss_at_the_commentators_markers(pratika, pada, text, expect, mode):
    """X iti, ity arthaḥ, the daṇḍa, X – Y, a vigraha, case agreement; a verb alone, another case of the
    word (phalāt for phaleṣu, yuddhasya for yuddhāt) and another word's gloss (mayi … under pārtha) are not
    glosses."""
    end = text.find("|")
    gl = [(m.start(), m.end(), m.group(0)) for m in C.WORD_TOKEN.finditer(text[:end] if end > 0 else text)]
    kept, how = C.cut_gloss(pratika, pada, gl, text)
    assert (" ".join(w[2] for w in kept), how) == (expect, mode)


def test_glosses_align_by_word_not_index_3_3():
    """Audit 2: at 3.3 the grammar's word 7 is anagha, the commentary's token 7 is jñānayogena; the study
    joined by index and gave anagha Śaṅkara's gloss of jñānayogena. glosses_for_word aligns by the word."""
    rec = C.verse_witnesses("3.3")
    assert rec["tokens"][7]["pada"] == "jñānayogena" and rec["tokens"][6]["pada"] == "mayānagha"
    for form in ("anagha", "mayānagha"):
        gs = C.glosses_for_word("3.3", form, stem="anagha")
        assert gs and all(g["aligned_by"] == "pratika" for g in gs)
        assert all("anagh" in C.norm_word(g["pratika"]) for g in gs), [g["pratika"] for g in gs]
        assert not any(g["token"] == 7 for g in gs)
    j = C.glosses_for_word("3.3", "jñānayogena", stem="jñānayoga")
    assert j and all(g["token"] == 7 and g["aligned_by"] == "token" for g in j)
    m = C.glosses_for_word("3.3", "mayā", stem="asmad")
    assert m and not any("anagh" in C.norm_word(g["pratika"]) for g in m)
    with pytest.raises(ValueError):
        C.glosses_for_word("3.3", "")


# ------------------------------------------------------------------------------------------- witness selection (M4)
# unittest classes (run with `python -m unittest sources.tests.test_commentary`; the pytest functions above run under
# pytest). Expected values come from the hand labels, not from the selection's output.
import unittest  # noqa: E402

LABELS_226 = json.loads((HERE / "fixtures/commentary_gloss_labels_226.json").read_text(encoding="utf-8"))
STMT_LABELS = json.loads((HERE / "fixtures/commentary_statement_labels.json").read_text(encoding="utf-8"))
_CATS = ("vigraha", "construal", "disputes", "synonyms")


def _locate(rec: dict, r: dict):
    return next((g for g in rec["word_glosses"] if g["work"] == r["work"] and g["token"] == r["token"]
                 and g["pratika"] == r["pratika"] and g["gloss"] == r["gloss"]), None)


def _evaluate(rows: list[dict]) -> dict:
    """Gloss items (synonyms, vigraha): an item is labelled by the hand-labelled row whose span it was cut from
    (D, a duplicate of a usable row, counts as usable). Rows kept: a row is kept when an item of a word of its
    BORI token comes from its span, or a statement item's sentence overlaps it."""
    by_verse: dict[str, list] = {}
    for r in rows:
        by_verse.setdefault(r["verse"], []).append(r)
    items = {"usable": 0, "not": 0}
    kept: dict[int, bool] = {}
    for verse, rs in by_verse.items():
        rec = C.verse_witnesses(verse)
        words = C._grammar_words(verse)
        tok = {w["i"]: w["bori_token"] for w in words}
        located = [(r, g) for r in rs if (g := _locate(rec, r)) is not None]
        sel = C._select(verse, rec, words, provenance=True)
        for i, m in sel["per_word"].items():
            for cat in _CATS:
                for it in m[cat]:
                    labels = set()
                    for r, g in located:
                        if tok[i] not in set(g.get("tokens") or []) | {g["token"]}:
                            continue
                        for s in it["sources"]:
                            if s["work"] != g["work"] or s["passage"] != g["passage"]:
                                continue
                            gloss_item = cat in ("vigraha", "synonyms") or it["kind"].startswith("adverb")
                            if (gloss_item and s["span"] == g["span"]) or \
                                    (not gloss_item and s["span"][0] < g["span"][1] and g["span"][0] < s["span"][1]):
                                labels.add(r["label"])
                                kept[id(r)] = True
                    if cat in ("vigraha", "synonyms") and labels:
                        items["usable" if labels & {"OK", "D"} else "not"] += 1
    return {"items": items, "kept": kept}


class WitnessSelection(unittest.TestCase):
    """witnesses_for_word / verse_witnesses_selected (DESIGN.md §5.1, AUDIT_DOWNSTREAM.md §1.4)."""

    @classmethod
    def setUpClass(cls):
        cls.sel = {v: C.verse_witnesses_selected(v, provenance=False) for v in ("7.1", "7.2", "7.3")}

    def word(self, verse, pada):
        return next(w for w in self.sel[verse]["words"] if w["pada"] == pada)

    def texts(self, verse, pada, cat):
        try:
            return [it["text"] for it in self.word(verse, pada)[cat]]
        except StopIteration:
            return []

    def test_gloss_precision_on_the_226_labels(self):
        """Tuning set (7.1-7.3): the synonym and vigraha items cut from labelled rows are >= 90% usable
        (today's prompt: 124 of 226 rows usable, 54.9%)."""
        ev = _evaluate(LABELS_226["rows"])
        u, n = ev["items"]["usable"], ev["items"]["not"]
        print(f"\n226: gloss items usable {u}/{u + n} = {u / (u + n):.1%}")
        self.assertGreaterEqual(u / (u + n), 0.90)

    def test_gloss_precision_on_the_200_labels_held_out(self):
        """Held out (the 200 random rows of the whole Gītā, not used to write the rules): >= 90% usable."""
        rows = [dict(r, label="OK" if r["usable"] else "W") for r in LABELS["after"]["rows"]]
        ev = _evaluate(rows)
        u, n = ev["items"]["usable"], ev["items"]["not"]
        print(f"\n200: gloss items usable {u}/{u + n} = {u / (u + n):.1%}")
        self.assertGreaterEqual(u / (u + n), 0.90)

    def test_construal_and_dispute_rows_are_kept(self):
        """Recall: the usable rows that are construal, dispute or derivation statements or vigrahas (classed by
        hand from their text, LABELS_226['true_kind']) are kept, >= 90% of the construal and dispute rows."""
        rows = LABELS_226["rows"]
        ev = _evaluate(rows)
        for kind, ids in LABELS_226["true_kind"].items():
            got = sum(1 for r in rows if r["row"] in ids and ev["kept"].get(id(r)))
            print(f"\n{kind}: {got}/{len(ids)} kept")
        cd = [r for r in rows if r["row"] in LABELS_226["true_kind"]["construal"] + LABELS_226["true_kind"]["dispute"]]
        self.assertGreaterEqual(sum(1 for r in cd if ev["kept"].get(id(r))) / len(cd), 0.90)

    def test_statement_precision_on_hand_labels(self):
        """Statement items, labelled by hand (fixtures/commentary_statement_labels.json). Measured: 7.1-7.3
        24/27; held-out sample 34/40 (85%). The 90% target is not reached for statements (WORK_commentary.md)."""
        for key, floor in (("tuning_7_1_3", 0.85), ("sample_3_heldout", 0.80)):
            got = []
            for x in STMT_LABELS[key]:
                r = C.verse_witnesses_selected(x["verse"])
                pool = r["verse_construal"] if x["i"] is None else \
                    [it for w in r["words"] if w["i"] == x["i"] for c in ("construal", "disputes") for it in w[c]]
                if any(it["text"] == x["text"] for it in pool):
                    got.append(x["label"] == "OK")
            self.assertGreaterEqual(len(got), 0.9 * len(STMT_LABELS[key]), "the selection changed: relabel")
            self.assertGreaterEqual(sum(got) / len(got), floor, key)

    def test_joined_by_word_not_index(self):
        """7.2: grammar splits neha into na + iha, so grammar word 11 (bhūyaḥ) is BORI token 10; at 3.3 every
        item of grammar word 6 (mayānagha) comes from BORI token 6, none from token 7 (jñānayogena)."""
        words = C._grammar_words("7.2")
        self.assertEqual([w["bori_token"] for w in words if w["i"] == 11], [10])
        b = C.witnesses_for_word("7.2", 11)
        self.assertEqual(b["word"]["pada"], "bhūyaḥ")
        self.assertFalse(any("anyat" in C.norm_word(it["text"]) for c in _CATS for it in b[c]))
        a = next(w for w in C._grammar_words("3.3") if w["i"] == 6)
        self.assertEqual((a["pada"], a["bori_token"]), ("mayānagha", 6))
        m = C.witnesses_for_word("3.3", 6, provenance=True)
        rec = C.verse_witnesses("3.3")
        n = 0
        for c in ("synonyms", "vigraha"):
            for it in m[c]:
                for s in it["sources"]:
                    g = next(g for g in rec["word_glosses"] if g["passage"] == s["passage"] and g["span"] == s["span"])
                    self.assertEqual(g["token"], 6)
                    n += 1
        self.assertGreater(n, 0)

    def test_the_audit_misattachments_are_gone(self):
        """AUDIT §1.2: manaḥsamādhānaṃ (yogaṃ's gloss) under yuñjan; yuñjann abhyasan under yogaṃ; tubhyam (te's)
        under jñānaṃ; tena sahitaṃ (savijñānam's) under jñānaṃ; 'saṃbandhaḥ', 'odanapākaṃ', 'ityatra' as glosses."""
        self.assertNotIn("manaḥsamādhānaṃ", self.texts("7.1", "yuñjan", "synonyms"))
        self.assertFalse(any("yuñjann" in t for t in self.texts("7.1", "yogam", "synonyms")))
        self.assertNotIn("tubhyam", self.texts("7.2", "jñānam", "synonyms"))
        self.assertFalse(self.texts("7.2", "jñānam", "vigraha"))
        for v in self.sel.values():
            for w in v["words"]:
                for it in w["synonyms"]:
                    self.assertNotIn(C.norm_word(it["text"]), {"saṃbaṃdhaḥ", "odanapākaṃ", "ityatra", "jñānamiti"})

    def test_kind_by_text_not_by_the_stored_label(self):
        """Śaṅkara's te -> tubhyam and aśeṣataḥ -> kārtsnyena are stored as 'dispute'; they are synonyms."""
        syn = {it["text"]: it["works"] for it in self.word("7.2", "te")["synonyms"]}
        self.assertIn("Śaṅkara", syn.get("tubhyam", []))
        self.assertIn("kārtsnyena", self.texts("7.2", "aśeṣataḥ", "synonyms"))
        self.assertFalse(any("kārtsnyena" in t for t in self.texts("7.2", "aśeṣataḥ", "disputes")))

    def test_construal_and_disputes_are_whole_sentences_naming_the_word(self):
        c6 = self.texts("7.1", "asaṃśayam", "construal")
        self.assertIn("asaṃśayaṃ samagram ityubhayaṃ kriyāviśeṣaṇam", c6)
        self.assertIn("asaṃśayaṃ samagram ityubhayaṃ kriyāviśeṣaṇam", self.texts("7.1", "samagram", "construal"))
        self.assertIn("yathā syāttathā", c6)                     # the adverb idiom
        self.assertTrue(any("bhāskaro vyākhyātavān" in t for t in self.texts("7.1", "asaṃśayam", "disputes")))
        self.assertTrue(any("bhāskaro vyākhyātavān" in t for t in self.texts("7.1", "samagram", "disputes")))
        second_cit = next(w for w in self.sel["7.3"]["words"] if w["i"] == 10)       # the second kaś cit
        self.assertTrue(any(it["text"].startswith("kaścinmāṃ vetti ityatra") for it in second_cit["disputes"]))
        self.assertTrue(all(len(it["text"]) <= C.MAX_STATEMENT_CHARS for v in self.sel.values() for w in v["words"]
                            for c in ("construal", "disputes") for it in w[c]))

    def test_identical_text_is_one_item_naming_every_work(self):
        syn = {it["text"]: it["works"] for it in self.word("7.1", "mayi")["synonyms"]}
        self.assertEqual(syn["vakṣyamāṇaviśeṣaṇe parameśvare"], ["Śaṅkara", "Dhanapati"])

    def test_no_loci_paths_spans_or_schema_for_the_model(self):
        for v, r in self.sel.items():
            blob = json.dumps(r, ensure_ascii=False)
            for bad in ("/Users", "VT/", "GG#", '"span"', '"locus"', "schema", "members_at", "variants", "avatarana"):
                self.assertNotIn(bad, blob, (v, bad))
            cited = {n for w in r["words"] for c in _CATS for it in w[c] for n in it["works"]} | \
                {n for it in r["verse_construal"] for n in it["works"]}
            self.assertEqual(set(r["works"]), cited)
            self.assertTrue(all("\n" not in line and " — " in line for line in r["works"].values()))
        self.assertEqual(self.sel["7.1"]["works"]["Jayatīrtha"], "Jayatīrtha, Prameyadīpikā — Dvaita; explains Madhva")

    def test_every_item_carries_an_alignment(self):
        for r in self.sel.values():
            for w in r["words"]:
                for c in _CATS:
                    for it in w[c]:
                        self.assertIn(it["alignment"], {"exact", "by_pratika", "ambiguous"})
                        self.assertEqual(set(it), {"text", "works", "kind", "alignment"})

    def test_glosses_for_word_reports_misalignment(self):
        """Engineering review: an occurrence that does not exist is 'misaligned', not a clamped neighbour."""
        out = C.glosses_for_word("7.3", "kaś", occurrence=5)
        self.assertEqual([x["alignment"] for x in out], ["misaligned"])
        out = C.glosses_for_word("7.3", "kaś", token=99)
        self.assertEqual([x["alignment"] for x in out], ["misaligned"])
        ok = C.glosses_for_word("3.3", "jñānayogena", stem="jñānayoga", occurrence=0)
        self.assertTrue(ok and all(g["alignment"] == "exact" for g in ok))
        amb = C.glosses_for_word("7.3", "māṃ")
        self.assertTrue(all(g["alignment"] in ("exact", "ambiguous", "by_pratika") for g in amb))

    def test_errors(self):
        with self.assertRaises(IndexError):
            C.witnesses_for_word("7.1", 99)
        with self.assertRaises(ValueError):
            C.witnesses_for_word("7.99", 0)
        with self.assertRaises(ValueError):
            C.verse_witnesses_selected("19.1")


if __name__ == "__main__":
    unittest.main()
