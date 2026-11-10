#!/usr/bin/env python3
"""The Sanskrit card for one word at one place, in the owner's order for meaning
(docs/GITA_FULL_TRANSLATION_PLAN.md §3.1, M1–M5). Code finds and cites; the model only judges.

    word_card(entry, locus, word)  -> {"M1_decode", "M2_morphemes", "M3_lexical_texts", "M4_usage",
                                       "M5_commentaries_last", "sources"}
    member_card(entry)             -> M2 and M3 only (a compound member; its commentary is the compound's)
    audit(entry, card)             -> [error], every source with an entry for the lemma is on the card, and
                                      every sense list (nānārtha verse, SKD/VCP senses) whole

    python3 -I sanskrit_card.py RUN LOCUS I     print one card (RUN holds construe/<locus>/output.json)

Specification
-------------
Input. `entry` is one value of evidence.lemmas_from_construals (stem, root, upasargas, kinds, places,
verbal); `word` is the accepted construal's word (form, analysis_id or manual gram, compound).

M1 decode. The analysis the construal chose (analyses.sqlite by analysis_id; for a manual analysis, the
verse packet's analysis of the same form whose gram equals the manual gram): its grammar, its prakṛti
(root with gaṇa, Dhātupāṭha number and artha, or the nominal stem) and affixes, and the derivation
steps of the pratyaya chapters (Aṣṭādhyāyī 3.1.1–5.4.160) with their sūtras: the prakṛti + pratyaya
sequence. A compound adds its type and vigraha from the construal. A nominal stem the Aṣṭādhyāyī does not
derive (no kṛt or taddhita in the analysis, or a manual Uṇādi affix: asun, uṇ) gets the Uṇādi sūtra
whose vṛtti names it (`unadi`; Uṇādisūtra Pañcapādī with its Siddhāntakaumudī-style vṛtti, prakriya
sources/primary/panini/unadi/unadi_wikisource_clean.txt): the stem's nominative (neuter -am too) must be
a whole token of the vṛtti that begins a sentence or follows a nirvacana ending in iti ('vātīti vāyuḥ');
a word named only as a gloss of another ('bhargas tejaḥ') is not matched. ≤ 2 sūtras, the vṛtti cut
around the word.

M2 morpheme meanings. The root's Dhātupāṭha entries; Dhātuvṛtti windows, 2 per work from the
Mādhavīya, Kṣīrataraṅgiṇī and Dhātupradīpa, and Daiva/Puruṣakāra when it treats the root; and for every
affix, lakāra, prayoga, sanādi suffix and case the sūtras that state its meaning
(affix_meanings.json), with the sūtra text read from the clean Aṣṭādhyāyī and a Kāśikā gloss (the
vṛtti's first sentence, with the next when the first is only an anuvṛtti note; ≤ 200 characters). The
affixes come from the engine analysis, or for a manual analysis from the parse's own record: its krt
and taddhita fields (a name or {name}), else affix names in its gram ('pari + mṛg + ṇic + tavya'); the
lakāra, prayoga and case from the whole gram (a case after ';' counts: 'laṭ kartari śatṛ; dvitīyā …').
For a word of several padas the pada of this lemma is read. `case_uses`: the special uses of the case
the verse's structure points to (affix_meanings.json case_uses, verified sūtras), each with its
condition: 2.3.42 when the head word is a comparative or superlative (-tara, -tama, -īyas, uttama,
śreyas, viśiṣyate), 2.3.29 when it is anya/itara/ṛte/ārāt or a direction word, 2.3.32 with pṛthak, vinā,
nānā in the verse, 1.4.25 with a head verb of fear or protection, 2.3.19 with saha (or a head -yukta,
-upeta, -sahita, -anvita), 2.3.16 with namaḥ, svasti, svāhā, svadhā, alam, vaṣaṭ, 2.3.65 when the head is
a kṛt noun of agent or action (tṛc, ṇvul, lyuṭ, ktin, ghañ, ac, ap), 2.3.67 with a present-sense kta of
man, budh, jñā, pūj, arc, iṣ (3.2.188), 2.3.41 a plural genitive or locative with a superlative or
interrogative head, 2.3.37 a locative participle. The head is the construal's relation head (the verse
packet's token at that index and its analyses).

M3 lexical texts. Every kośa (Amarakośa, Amaraviveka, Halāyudha, Vaijayantī, Yādavakośa,
Ākhyātacandrikā), the Nirukta and Nighaṇṭu, and the Śabdakalpadruma and Vācaspatya: entries in which
the lemma is a word, ≤ 2 per work, ≤ 320 characters around the word. A word is (in this order, each
work's hits ranked so) the stem or one of its citation forms as a whole token
(evidence.citation_forms: the nominative singular, gauḥ, vāk, candramāḥ; for a monosyllabic stem the
nominative plural, and in the Nirukta/Nighaṇṭu the accusative singular, genitive plural and the
nirvacana token 'gaur iti'); any other case form as a whole token (evidence.inflected_keys: Amarakośa
2.4.20 'aśvatthe'; forms of ≥ 4 letters, never one that is another SKD/VCP headword or that
mbh_usage gives to a common other word); a sandhi-joined token that begins with the lemma and a case
ending ('bhaktamandho'); a sandhi-joined token that ends with a form of it after a sound only a separate
word ends in ('dyumnam ojaḥ', 'nābher ūrdhvam': evidence._end_joined_hits). A key of two letters matches
whole tokens only. Joined hits count beside whole tokens in every work. Every sense the texts give
reaches the card: each homonym-section verse holding the lemma (HOMONYM: Amarakośa 3.3 nānārtha,
Halāyudha's anekārtha kāṇḍa, the Vaijayantī's kāṇḍas by syllables; an Amaraviveka unit commenting on
such an Amarakośa verse) is shown, ≤ 3, beside the 2 best other hits; every Nighaṇṭu synonym group
holding the word (each is one sense), ≤ 8, with the group's name; the Nirukta's nirvacana first; every
SKD/VCP record of the lemma (headword = stem, citation form or SKD's nominative headword गौः [गो]), ≤ 6
per dictionary, as its sense list (evidence.kosha_senses: the VCP numbered senses with the kośa each
cites and the record's head with its derivation; the SKD gloss segments to its last kośa citation, with
its etymology, the parenthesis after 'headword, gender,', ≤ 240 characters, evidence.skd_etymology:
for aśvattha 'śvo 'pi sthāsyatīti viśvāsānarhatvāt … saṃsāravṛkṣaḥ'; quotations and encyclopedic
matter dropped), a root's record of the same spelling after it, cut short. A verb's Ākhyātacandrikā
group comes through its root, and so does a nominal kṛdanta's (any nominal lemma with a root), ≤ 1,
≤ 200 characters, labelled 'via the root'. A non-finite verb form (lyap, ktvā, tumun: adhiṣṭhāya) is verbal here: its
SKD/VCP entry is its root's paragraph for its upasargas. A derived word with no entry of its own in any
lexical text is looked up through its base: the stem with its upasargas peeled one by one (sampratiṣṭhā →
pratiṣṭhā, vimūḍha → mūḍha), or a taddhita's base (guhyatama → guhya); the first base with entries gives
≤ 1 hit per work and ≤ 1 record per dictionary, labelled 'via the base X'; a kṛdanta also gets its root's
SKD/VCP paragraph for its upasargas, labelled 'via the root'. Hits where the lemma is only part of
another word (a compound member, a derivative) are not entries; their number is recorded per work. Caps
reached are recorded ("shown N of M").

M4 usage. Number of places in the Gītā (this verse included) and up to six other lines, standalone uses
first; the rest by locus. In the Mahābhārata (BORI critical text): the number of verse-lines using the
word in any generated inflected form, certain and shared with a homograph counted apart, the forms
excluded as another word's named, by parvan, with three examples chosen by the words they share with
this verse (mbh_usage.py).

M5 commentaries, last. Every commentator's clause on this word in this verse, one per commentator,
identical clauses merged. Witnesses: they choose among senses M1–M4 allow and may supply a fork.

sources. Every source of the inventory with its status: "shown N", "no entry", "not applicable" (no
root, a verb in a nominal kośa), "partial matches only (N)", "not in the library". Nothing is left
out unrecorded. audit() recomputes the kit's exact kośa and Nirukta hits independently and reports
any work with an entry that the card does not show; sense_errors() reports a missing Amarakośa nānārtha
verse, an SKD record (found through its headword bracket, independently of evidence.headwords) or VCP
record not shown without a recorded cap, a VCP sense number or an SKD kośa citation cut off.

The card is Sanskrit only: no English translation, no Sanskrit–English dictionary (Monier-Williams,
Apte, PW are never read here), no reader renderings. Tests: tests/test_sanskrit_card.py.
"""
from __future__ import annotations

import functools
import json
import re
import sqlite3
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evidence as E  # noqa: E402  (also puts prakriya's lookup and gita_kit on the path)
import compile as C  # noqa: E402

M, L = E.M, E.L
ANALYSES = E.PACKETS / "analyses.sqlite"
AFFIXES = json.loads((HERE / "affix_meanings.json").read_text(encoding="utf-8"))
KOSHAS = {"amarakosha": "Amarakośa", "amaraviveka": "Amaraviveka", "halayudha": "Halāyudha",
          "vaijayanti": "Vaijayantī", "yaadavakosha": "Yādavakośa", "akhyata_chandrika": "Ākhyātacandrikā"}
NIRUKTA = {"nirukta": "Nirukta", "nighantu": "Nighaṇṭu"}
DICTS = {"skd": "Śabdakalpadruma", "vcp": "Vācaspatya"}
DHATUVRTTIS = {"Mādhavīya": "Mādhavīya Dhātuvṛtti", "Kṣīrataraṅgiṇī": "Kṣīrataraṅgiṇī",
               "Dhātupradīpa": "Dhātupradīpa", "Daiva": "Daiva with Puruṣakāra"}
SOURCES = (["Dhātupāṭha", *DHATUVRTTIS.values(), "Aṣṭādhyāyī meaning sūtras", "Uṇādisūtra", *KOSHAS.values(),
            *NIRUKTA.values(), *DICTS.values(), "Gītā usage", "Mahābhārata usage", "Commentaries"])
CAP = {"per_work": 2, "text": 320, "vrtti": 6, "usage_lines": 6, "homonym": 3, "nighantu": 8, "dict_records": 6,
       "senses": 1500, "kashika": 200, "unadi": 2, "unadi_text": 160, "via": 1, "akhyata_nominal": 1, "akhyata_text": 200}
UNADI = E.PRAKRIYA / "sources/primary/panini/unadi/unadi_wikisource_clean.txt"
NONFINITE = {"lyap", "ktvā", "tumun"}
# Homonym (nānārtha) sections, whose verses list a word's senses: Amarakośa 3.3, Halāyudha's fifth kāṇḍa,
# the Vaijayantī's kāṇḍas by syllable count and its anekārtha chapter.
HOMONYM = re.compile(r"नानार्थ|अनेकार्थ|अक्षरकाण्ड")
VIBHAKTI = ("prathamā", "dvitīyā", "tṛtīyā", "caturthī", "pañcamī", "ṣaṣṭhī", "saptamī", "sambodhana")
PRATYAYA_CHAPTERS = re.compile(r"^(3|4|5)\.")


# ------------------------------------------------------------------ M1 decode
@functools.lru_cache(maxsize=1)
def _db() -> sqlite3.Connection:
    return sqlite3.connect(f"file:{ANALYSES}?mode=ro", uri=True, check_same_thread=False)


def _blob(b):
    if b is None:
        return None
    try:
        return json.loads(b)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return json.loads(zlib.decompress(b))


def _row(aid: str | None) -> tuple[dict | None, dict | None]:
    if not aid:
        return None, None
    r = _db().execute("SELECT analysis, derivation FROM analyses WHERE id = ?", (aid,)).fetchone()
    return (_blob(r[0]), _blob(r[1])) if r else (None, None)


def _pausal(form: str) -> str:
    return re.sub(r"ṃ$", "m", re.sub(r"r$", "ḥ", form.rstrip(";").strip()))


def resolve(locus: str, word: dict) -> tuple[dict | None, dict | None, str | None]:
    """(analysis, derivation, gram) of the construal's chosen analysis. The analysis is read from the
    analysis store by analysis_id, and its gram built from the record's own fields in the verse packet's
    order (gitapipe.store.summary: lakāra puruṣa vibhakti vacana liṅga, the pada of a tiṅanta, a prayoga
    other than kartari; equal to the packet's gram on all 96,511 packet analyses). The packet is only the
    fallback for an id the store lacks, searched under every form: looking the id up under the token's
    sandhi spelling missed 71 of chapter 15's words, and the packet's top 8 another 20. A manual
    analysis keeps its own gram and is matched to the packet's analysis of the same form (or pausal
    form) with the same gram and stem, when there is exactly one."""
    def gram_of(a: dict) -> str | None:
        return " ".join(str(x) for x in (a.get("lakara"), a.get("purusha"), a.get("vibhakti"), a.get("vacana"),
                                         a.get("linga"), a.get("pada") if a.get("kind") == "tinanta" else None,
                                         a.get("prayoga") if a.get("prayoga") not in (None, "kartari") else None) if x) or None
    aid = word.get("analysis_id")
    a, d = _row(aid)
    manual = word.get("manual") or {}
    gram = manual.get("gram")
    forms = C.verse_packet(locus)["forms"]
    if a is None and aid and not gram:
        gram = next((x.get("gram") for f in forms.values() for x in f.get("analyses", []) if x.get("id") == aid), None)
    if a is None and gram and not aid:
        f = forms.get(word["form"]) or forms.get(_pausal(word["form"])) or {}
        same = [x for x in f.get("analyses", []) if x.get("gram") == gram.split(";")[0].strip()
                and (not word.get("stem") or x.get("stem") == word.get("stem"))]
        if len(same) == 1:
            a, d = _row(same[0]["id"])
    if a is not None and not gram:
        gram = gram_of(a)
    return a, d, gram


def _derivation(d: dict | None) -> list[str]:
    """The pratyaya steps (Aṣṭādhyāyī chapters 3–5) with their sūtras, then the derived form."""
    if not d or not d.get("matches"):
        return []
    out, last = [], None
    for s in d.get("steps") or []:
        if PRATYAYA_CHAPTERS.match(s["sutra"]) and s["result"] != last:
            out.append(f"{s['sutra']}: {s['result']}")
            last = s["result"]
    return out + [f"→ {d.get('form_derived')}"] if out else []


def decode(locus: str, word: dict, analysis: dict | None, derivation: dict | None, gram: str | None) -> dict:
    out = {"form": word["form"], "grammar": gram}
    if analysis:
        dh = analysis.get("dhatu") or {}
        if dh:
            out["prakrti"] = (f"√{dh.get('root')} ({E.iast(dh.get('aupadeshika') or '')}, {dh.get('gana_name')} "
                              f"{dh.get('code')}, {E.iast(dh.get('artha') or '')})")
            if dh.get("upasargas"):
                out["upasargas"] = dh["upasargas"]
            if dh.get("sanadi"):
                out["sanadi"] = dh["sanadi"]
        elif analysis.get("stem"):
            out["prakrti"] = analysis["stem"]
        for k in ("krt", "taddhita"):
            if analysis.get(k):
                out[k] = analysis[k]["name"] + (f" (base {analysis[k]['base']})" if analysis[k].get("base") else "")
        steps = _derivation(derivation)
        if steps:
            out["derivation"] = steps
        if derivation and derivation.get("scope"):
            out["derivation_scope"] = derivation["scope"]
    else:
        out["prakrti"] = word.get("stem") or None
        if word.get("root"):
            out["root"] = word["root"]
        if word.get("upasargas"):
            out["upasargas"] = word["upasargas"]
        out["derivation"] = "none: the analysis was supplied by the parse, not derived by the grammar engine"
    comp = word.get("compound")
    if comp:
        out["compound"] = {k: v for k, v in (("type", comp.get("type")), ("vigraha", comp.get("vigraha"))) if v}
    return {k: v for k, v in out.items() if v not in (None, "", [])}


# ------------------------------------------------------------------ M2 morpheme meanings
@functools.lru_cache(maxsize=512)
def sutra_text(code: str) -> str | None:
    try:
        return E.iast(L.sutra_lookup(code)["ashtadhyayi_text"].strip())
    except (SystemExit, ValueError, KeyError):
        return None


@functools.lru_cache(maxsize=512)
def kashika_gloss(code: str) -> str | None:
    """The Kāśikā's gloss of a sūtra: the vṛtti's paraphrase sentence (the first of its first four that
    states what 'bhavati', the Kāśikā's form for a rule's operation; else its first sentence), with the
    sentence before it when that is a short anuvṛtti note ('karaṇādhikaraṇayor ity eva'), quotations
    dropped, in IAST, ≤ CAP kashika characters."""
    try:
        k = L.sutra_lookup(code).get("kashika_text") or ""
    except (SystemExit, ValueError, KeyError):
        return None
    sents = [s.strip() for s in re.split(r"(?<=[।॥])", re.sub(r"\s+", " ", k)) if s.strip(" ।॥")]
    if not sents:
        return None
    i = next((j for j, s in enumerate(sents[:4]) if re.search(r"भवति|भवतः|भवन्ति|स्यात्", s)), 0)
    text = (sents[i - 1] + " " if i and len(sents[i - 1]) < 40 else "") + sents[i]
    return E._cut(E.iast(E._strip_quotes(text)).strip(" |"), CAP["kashika"]) or None


def _meanings(table: str, name: str | None) -> list[dict]:
    rows = AFFIXES[table].get(name or "") or []
    return [{"sutra": r["sutra"], "text": sutra_text(r["sutra"]), "artha": r["artha"], "kashika": kashika_gloss(r["sutra"])}
            for r in rows]


_NAME_TOKEN = re.compile(r"[^\wāīūṛṝḷṅñṭḍṇśṣṃḥ]+")


def _affix_names(text, tables: tuple[str, ...]) -> list[tuple[str, str]]:
    """(table, name) of every affix named in a manual record's field or gram ('tavya', {'name': 'tamap'},
    'uttarapade tyaj + ghañ', 'pari + mṛg + ṇic + tavya'): whole tokens that are names in the tables, in
    the order of `tables`; a one-letter name only when it is the whole text."""
    if isinstance(text, dict):
        text = text.get("name") or ""
    text = str(text or "").strip()
    toks = [t for t in _NAME_TOKEN.split(text) if t]
    out = []
    for t in dict.fromkeys(toks):
        if len(t) < 2 and t != text:
            continue
        table = next((tb for tb in tables if t in AFFIXES[tb]), None)
        if table:
            out.append((table, t))
    return out


def affix_meanings(analysis: dict | None, gram: str | None, manual: dict | None = None,
                   root: bool = False) -> list[dict]:
    """Every affix of the word with the sūtras that state its meaning; unknown affixes are named with
    `sutras: []` so the gap is visible. Without an engine analysis the affixes come from the parse's
    manual record (krt / taddhita fields, else names in its gram; `root`: the word has a root, so an
    ambiguous name — yat, aṇ — is the kṛt one). The lakāra, prayoga and case are read from the whole gram."""
    out = []

    def add(kind: str, table: str, name: str | None):
        if name and not any(x["affix"] == name and x["kind"] == kind for x in out):
            out.append({"affix": name, "kind": kind, "sutras": _meanings(table, name)})
    a = analysis or {}
    g = gram or ""
    kinds = {"sanadi": "sanādi", "krt": "kṛt", "taddhita": "taddhita"}
    for s in ((a.get("dhatu") or {}).get("sanadi") or []):
        add("sanādi", "sanadi", s)
    if a.get("krt"):
        add("kṛt", "krt", a["krt"].get("substitute", {}).get("name") or a["krt"]["name"])
    if a.get("taddhita"):
        add("taddhita", "taddhita", a["taddhita"]["name"])
    if not a:
        manual = manual or {}
        named = _affix_names(manual.get("krt"), ("krt",)) + _affix_names(manual.get("taddhita"), ("taddhita",))
        order = ("sanadi", "krt", "taddhita") if root else ("sanadi", "taddhita", "krt")
        named += [x for x in _affix_names(g, order) if x[0] == "sanadi" or not any(y[0] == x[0] for y in named)]
        for table, name in sorted(named, key=lambda x: ("sanadi", "krt", "taddhita").index(x[0])):
            add(kinds[table], table, name)
    lak = a.get("lakara") or next((x for x in AFFIXES["lakara"] if re.search(rf"(^|[\s,;]){x}([\s,;]|$)", g)), None)
    add("lakāra", "lakara", lak)
    pra = a.get("prayoga") or ("karmaṇi" if "karmaṇi" in g and lak else None)
    if lak or pra:
        add("prayoga", "prayoga", pra or "kartari")
    vib = a.get("vibhakti") or next((x for x in VIBHAKTI if x in g), None)
    add("vibhakti", "vibhakti", vib)
    return out


# Special uses of a case (affix_meanings.json case_uses) and the code that detects each in the verse.
COMPARATIVE = re.compile(r"(tara|tama|īyas|eyas|jyāyas|uttama|śreṣṭha|jyeṣṭha|viśiṣṭa|adhika)$")
OTHER = {"anya", "itara", "ṛte", "ārāt", "pūrva", "para", "uttara", "dakṣiṇa", "paścima", "prāc", "pratyac",
         "udac", "avāc", "prāk", "ūrdhva"}
WITHOUT = {"pṛthak", "pṛthag", "vinā", "nānā"}
WITH = {"saha", "sārdham", "sākam", "samam"}
NAMAS = {"namaḥ", "namo", "namas", "svasti", "svāhā", "svadhā", "alam", "vaṣaṭ"}
FEAR_ROOTS = {"bhī", "trā", "vij", "tras", "rakṣ"}
KRT_HEAD = {"tṛc", "ṇvul", "lyuṭ", "ktin", "ghañ", "ac", "ap", "aṇ", "a", "yuc"}
KTA_PRESENT_ROOTS = {"man", "budh", "jñā", "pūj", "arc", "iṣ"}


def _head(locus: str, word: dict) -> tuple[str | None, list[dict]]:
    """(the head token, its candidate analyses in the verse packet) of the construal's relation."""
    rel = word.get("relation") or {}
    h = rel.get("head")
    if not isinstance(h, int):
        return None, []
    pk = C.verse_packet(locus)
    toks = pk.get("tokens") or []
    if not 0 <= h < len(toks):
        return None, []
    tok = toks[h]["token"]
    forms, _ = C.token_forms(pk, h, tok)          # its padas (parayopetās: parayā, upetāḥ), itself, pausal
    return tok, [a for f in forms for a in (pk["forms"].get(f) or pk["forms"].get(f.replace("-", "")) or {}).get("analyses", [])]


def case_uses(locus: str, word: dict, analysis: dict | None, gram: str | None, vib: str | None) -> list[dict]:
    """The special uses of the word's case the verse's structure points to (module docstring, M2)."""
    rows = AFFIXES.get("case_uses", {}).get(vib or "") or []
    if not rows:
        return []
    tok, cands = _head(locus, word)
    stems = {(c.get("stem") or "") for c in cands} - {""}
    head_krt = {((c.get("krt") or {}).get("name") or "") for c in cands} - {""}
    head_tad = {((c.get("taddhita") or {}).get("name") or "") for c in cands} - {""}
    head_roots = {E.parse_root(c.get("root"))["root"] for c in cands if c.get("root")} - {None}
    verse = {E._sig(t) for t in C.verse_packet(locus)["iast"].replace("|", " ").split()}
    plural = "bahuvacana" in (gram or "") or (analysis or {}).get("vacana") == "bahuvacana"
    own_krt = ((analysis or {}).get("krt") or {}).get("name")
    hit = {
        "comparative": bool(tok) and (any(COMPARATIVE.search(s) for s in stems) or bool(head_tad & {"tarap", "tamap", "īyasun", "iṣṭhan"})
                                      or bool(re.search(r"uttam|śrey|jyāy|garīy|viśiṣ|atiricy", tok or ""))),
        "other": bool(stems & OTHER),
        "without": bool({E._sig(w) for w in WITHOUT} & verse),
        "fear": bool(head_roots & FEAR_ROOTS),
        "with": bool({E._sig(w) for w in WITH} & verse) or any(s.endswith(("yukta", "upeta", "sahita", "anvita")) for s in stems),
        "namas": bool({E._sig(w) for w in NAMAS} & verse),
        "krt_head": bool(head_krt & KRT_HEAD) or any(re.search(r"[tṭ]ṛ$", s) for s in stems),   # adveṣṭṛ, samuddhartṛ
        "kta_present": "kta" in head_krt and bool(head_roots & KTA_PRESENT_ROOTS),
        "nirdharana": plural and bool(tok) and (any(re.search(r"(tama|śreṣṭha|uttama)$", s) for s in stems)
                                                or bool(head_tad & {"tamap", "iṣṭhan"}) or "kim" in stems),
        "participle": own_krt in ("kta", "śatṛ", "śānac", "ktavatu"),
    }
    out = []
    for r in rows:
        if hit.get(r["when"]):
            extra = {"kta_present": ["3.2.188"]}.get(r["when"], [])
            out.append({"sutra": r["sutra"], "text": sutra_text(r["sutra"]), "artha": r["artha"],
                        "kashika": kashika_gloss(r["sutra"]), "if": _CASE_IF[r["when"]].format(head=tok or "")}
                       | ({"with": [f"{x} {sutra_text(x)}" for x in extra]} if extra else {}))
    return out


_CASE_IF = {"comparative": "when {head} compares and this word is the standard",
            "other": "when this word is what {head} is other than or measured from",
            "without": "when pṛthak, vinā or nānā governs this word",
            "fear": "when this word is the cause of the fear {head} names",
            "with": "when this word is the accompanying, non-principal party",
            "namas": "when namaḥ, svasti, svāhā, svadhā, alam or vaṣaṭ governs this word",
            "krt_head": "when this word is the agent or the object of the action the kṛt noun {head} names",
            "kta_present": "when {head} is a present-sense kta (3.2.188) and this word its agent",
            "nirdharana": "when {head} is singled out from this group",
            "participle": "when this participle and its noun form a locative absolute"}


def morphemes(entry: dict, analysis: dict | None, gram: str | None, manual: dict | None = None,
              uses: list[dict] | None = None, unadi_rows: list[dict] | None = None) -> tuple[dict, dict]:
    """(M2 section, source statuses). `manual`: the parse's manual record of this word or pada; `uses`:
    case_uses; `unadi_rows`: the Uṇādi sūtras deriving the stem (its affix's meaning sūtras are added)."""
    st: dict = {}
    sec: dict = {}
    if entry.get("root"):
        dh = E.dhatu_section(entry, limit=CAP["vrtti"])
        if dh["entries"]:
            sec["root"] = [f"{x['aupadesika']} ({x['gana']}, DP {x['dp']}): {x['artha']}" for x in dh["entries"]]
        st["Dhātupāṭha"] = f"shown {len(dh['entries'])}" if dh["entries"] else "no entry"
        vr = [{"work": v["work"], "text": v["text"]} for v in dh["vrtti"]]
        vr += _missing_vrtti(entry, {v["work"].split(" ")[0] for v in vr})
        daiva = [x for x in _kit_dhatuvrtti(entry["root"].lstrip("√")) if x["work"] == "daiva_purushakara"][:1]
        vr += [{"work": "Daiva with Puruṣakāra", "text": _strip_label(x["text"])} for x in daiva]
        if vr:
            sec["dhatuvrtti"] = vr
        for short, name in DHATUVRTTIS.items():
            n = sum(1 for v in vr if v["work"].startswith(short) or v["work"] == name)
            st[name] = f"shown {n}" if n else "no entry"
    else:
        for name in ["Dhātupāṭha", *DHATUVRTTIS.values()]:
            st[name] = "not applicable (no root)"
    aff = affix_meanings(analysis, gram, manual, bool(entry.get("root")))
    if unadi_rows and not any(x["kind"] in ("kṛt", "taddhita") for x in aff):
        aff.insert(0, {"affix": "uṇādi", "kind": "kṛt", "sutras": _meanings("krt", "uṇ")})
    if aff:
        sec["affixes"] = aff
    if uses:
        sec["case_uses"] = uses
    n = sum(len(x["sutras"]) for x in aff) + len(uses or [])
    st["Aṣṭādhyāyī meaning sūtras"] = f"shown {n}" if n else "no affix analysed"
    return sec, st


def _missing_vrtti(entry: dict, shown: set[str]) -> list[dict]:
    """The opening of a Dhātuvṛtti's entry for the root when dhatu_section chose no window from that
    work: every work that treats the root is heard."""
    out = []
    for d in M.root_dp_entries(entry["root"].lstrip("√")):
        for r in E._vrtti_rows(d):
            name = E.DV_WORKS[r["work"]]
            if name in shown:
                continue
            text = E._cut(E.iast(E._clean_vrtti(E._strip_head(r["text"], d))), CAP["text"] // 2)
            if len(text) >= 12:
                own = re.search(r"own no\. (\d+)", r["label"])
                out.append({"work": name + (f" {own.group(1)}" if own else ""), "text": text})
                shown.add(name)
    return out


@functools.lru_cache(maxsize=2048)
def _kit_dhatuvrtti(root: str) -> list[dict]:
    dv, _ = M.dhatuvrtti_entries(root)
    return dv


@functools.lru_cache(maxsize=2048)
def _kit_akhyata(root: str) -> tuple:
    _, ak = M.dhatuvrtti_entries(root)
    return tuple(ak)


def _strip_label(text: str) -> str:
    return E._cut(E.iast(re.sub(r"^\[[^\]]*\]\s*", "", text)), CAP["text"])


# ------------------------------------------------------------------ M3 lexical texts
def _work_hits(stem: str, section: str) -> dict[str, tuple[list, int]]:
    """work -> (exact hits, number of partial hits) for the lemma in a kit section."""
    works = (KOSHAS if section == "kosha" else NIRUKTA)
    out: dict = {}
    ids = set()
    for work in works:  # per work: one work's whole-token hit must not hide another work's sandhi-joined entry
        exact = list(E._exact_hits(stem, section, work, inflected=True))
        ids |= {h[2]["uid"] for h in exact}
        if exact:
            out[work] = (exact, 0)
    for h in M._hits(M.to_slp(stem), section):
        if h[2]["uid"] not in ids:
            ex, n = out.get(h[2]["work"], ([], 0))
            out[h[2]["work"]] = (ex, n + 1)
    return out


def _label(r) -> str:
    return re.sub(r" = sanskrit_kosha.*$", "", r["label"])


@functools.lru_cache(maxsize=4096)
def _lexical(stem: str, root: str | None, verbal: bool) -> tuple[dict, dict]:
    sec: dict = {}
    st: dict = {}
    kosha = {} if verbal else _work_hits(stem, "kosha")
    hom_words = _homonym_words(kosha.get("amarakosha", ([], 0))[0])
    for work, name in KOSHAS.items():
        ex, partial = kosha.get(work, ([], 0))
        items = [{"work": name, "where": _label(r), "text": E._cut(E.iast(M._window(r["text"], needle, CAP["text"])), CAP["text"])}
                 for _, _, r, needle in _kosha_pick(ex, hom_words)]
        if work == "akhyata_chandrika" and root and verbal:
            items += [{"work": name, "where": "via the root", "text": _strip_label(x["text"])}
                      for x in _kit_akhyata(root)[:CAP["per_work"]]]
        sec.setdefault("koshas", []).extend(items)
        if items:
            st[name] = f"shown {len(items)}" + (f" of {len(ex)}" if len(ex) > len(items) else "")
        elif verbal and work != "akhyata_chandrika":
            st[name] = "not applicable (a verb; its synonyms are in the Ākhyātacandrikā)"
        else:
            st[name] = f"partial matches only ({partial}; compound members or derivatives, not entries)" if partial else "no entry"
    nir = {} if verbal else _work_hits(stem, "nirukta")
    for work, name in NIRUKTA.items():
        ex, partial = nir.get(work, ([], 0))
        ex = sorted(ex, key=lambda h: not (h[3].endswith("riti") or   # nirvacana first: gaur iti …, … kasmāt
                                           " kasmA" in " " + h[2]["slp"].split(M.to_slp(stem), 1)[-1][:12]))
        if work == "nighantu":   # each synonym group is one sense of the word: all of them, compactly
            items = [{"work": name, "where": h[2]["label"], "text": _nighantu_text(h[2]["text"], h[3])}
                     for h in sorted(ex, key=lambda h: h[2]["uid"])[:CAP["nighantu"]]]
        else:
            items = [{"work": name, "where": h[2]["label"],
                      "text": E._cut(E.iast(M._window(h[2]["text"], h[3], CAP["text"])), CAP["text"])}
                     for h in ex[:CAP["per_work"]]]
        sec.setdefault("nirukta_nighantu", []).extend(items)
        st[name] = (f"shown {len(items)}" + (f" of {len(ex)}" if len(ex) > len(items) else "")) if items else \
            (f"partial matches only ({partial})" if partial else ("not applicable (a verb)" if verbal else "no entry"))
    ks = E.kosha_section({"stem": stem, "root": f"√{root}" if root else None, "upasargas": [], "verbal": verbal},
                         CAP["senses"], senses=True, per_dict=99)
    for d, name in DICTS.items():
        recs = [k for k in ks if k["dict"] == d]
        items = [{"work": name, "headword": k["headword"], "where": k["locus"], "text": k["text"]}
                 for k in recs[:CAP["dict_records"]]]
        sec.setdefault("dictionaries", []).extend(items)
        st[name] = (f"shown {len(items)}" + (f" of {len(recs)}" if len(recs) > len(items) else "")) if items else "no entry"
    return {k: v for k, v in sec.items() if v}, st


def _homonym_words(amara_hits: list) -> frozenset:
    """Words (≥ 6 letters) of the Amarakośa nānārtha verses that hold the lemma: a commentary unit
    (Amaraviveka) sharing two of them comments on that verse."""
    return frozenset(t for h in amara_hits if h[1] == "=" and HOMONYM.search(h[2]["label"])
                     for t in h[2]["slp"].split() if len(t) >= 6)


def is_homonym(row, hom_words: frozenset = frozenset()) -> bool:
    return bool(HOMONYM.search(row["label"])) or len(set(row["slp"].split()) & hom_words) >= 2


def _kosha_pick(ex: list, hom_words: frozenset = frozenset()) -> list:
    """A kośa's hits to show: every homonym-section verse naming the lemma in its citation form (≤ CAP
    homonym; it lists the word's senses), then the best other hits (whole citation form, other case form,
    joined: evidence.HOW_ORDER, the order `ex` comes in) up to CAP per_work."""
    hom = [h for h in ex if h[1] == "=" and is_homonym(h[2], hom_words)][:CAP["homonym"]]
    return hom + [h for h in ex if h not in hom][:CAP["per_work"]]


def _nighantu_text(text: str, needle: str) -> str:
    """A Nighaṇṭu group: the window around the word and the group's name ('— gotrā iti pṛthivyāḥ')."""
    win = E._cut(E.iast(M._window(text, needle, 120)), 120)
    names = re.findall(r"—[^\[।]*?इति\s+([^\s\[।,]+)", text) or re.findall(r"इति\s+([^\s\[।,]+)", text)
    name = f"iti {E.iast(names[0])}" if names else ""
    return win if not name or name in win else f"{win.rstrip(' …')} … {name}"


def _nonfinite(entry: dict, analysis: dict | None) -> bool:
    """A lyap, ktvā or tumun form the lemma table keeps nominal (adhiṣṭhāya): verbal for the lexical texts."""
    krt = (analysis or {}).get("krt") or {}
    names = {krt.get("name"), (krt.get("substitute") or {}).get("name")} | set(entry.get("kinds") or [])
    return bool(entry.get("root")) and bool(names & NONFINITE)


def _root_paragraph(entry: dict, ups: list[str]) -> list[dict]:
    """The root's SKD/VCP paragraph for these upasargas (evidence.kosha_section's verbal rule)."""
    ks = E.kosha_section({**entry, "verbal": True, "upasargas": ups}, CAP["text"] * 2)
    return [{"work": DICTS[k["dict"]], "headword": k["headword"], "where": k["locus"], "text": k["text"]} for k in ks]


def _upasargas(entry: dict) -> list[str]:
    root = (entry.get("root") or "").lstrip("√")
    ups = list(entry.get("upasargas") or [])
    if not ups and root:
        ups = list(E.split_upasargas(entry["stem"], root) or ())
    return ups


_FUSED = {"ā": "aā", "e": "iī", "o": "uū", "ai": "e", "au": "o", "ar": "ṛ"}


def bases(entry: dict, analysis: dict | None = None, manual: dict | None = None) -> list[str]:
    """Bases of a derived stem, nearest first: a taddhita's base (analysis or the parse's manual record),
    the sibling action noun of a lyuṭ noun with upasargas, which keeps them and so their sense (apohana →
    apoha: apa + √ūh is removal, √ūh alone reasoning), then the stem with its upasargas peeled one at a time (sampratiṣṭhā → pratiṣṭhā; apohana → ūhana; the
    remainder must rejoin to the stem by evidence.join_upasargas). Bases of < 4 letters and the bare root
    are not bases."""
    stem, root = entry["stem"], (entry.get("root") or "").lstrip("√")
    out = []
    for src in (((analysis or {}).get("taddhita") or {}), ((manual or {}).get("taddhita") or {})):
        if isinstance(src, dict):
            out += [src.get(k) for k in ("base", "prakṛti", "prakriti", "prakrti") if src.get(k)]
    ups = _upasargas(entry)
    if root and ups and stem.endswith(("ana", "aṇa")) and len(stem) > 5:   # lyuṭ -> the bhāva noun in a/ghañ
        out.append(stem[:-3] + "a")                                         # (apohana -> apoha): upasargas kept
    target = E._norm(stem)
    for k in range(1, len(ups) + 1):      # per peel: the plain remainder if it rejoins, else a fused vowel restored
        rests = [stem[i:] for i in range(1, len(stem))]
        plain = [r for r in rests if E._norm(E.join_upasargas(ups[:k], r)) == target]
        out += plain or [c for r in rests for f, vs in _FUSED.items() if r.startswith(f) for v in vs
                         for c in [v + r[len(f):]] if E._norm(E.join_upasargas(ups[:k], c)) == target]
    return [b for b in dict.fromkeys(out) if len(b) >= 4 and b != root and b != stem]


def _has_entries(sec: dict) -> bool:
    return any(x.get("where") != "via the root" for s in ("koshas", "nirukta_nighantu", "dictionaries") for x in sec.get(s, []))


def lexical(entry: dict, analysis: dict | None = None, manual: dict | None = None) -> tuple[dict, dict]:
    root = (entry.get("root") or "").lstrip("√") or None
    if entry.get("verbal") or _nonfinite(entry, analysis):
        sec, st = _lexical(entry["stem"], root, True)
        # a verbal lemma's SKD/VCP entry is its root's paragraph for these upasargas
        ks = _root_paragraph(entry, _upasargas(entry))
        sec = {**sec, "dictionaries": ks}
        st = {**st, **{name: (f"shown {sum(1 for k in ks if k['work'] == name)}" if any(k["work"] == name for k in ks)
                              else "no entry") for name in DICTS.values()}}
        return {k: v for k, v in sec.items() if v}, st
    sec, st = _lexical(entry["stem"], root, False)
    sec = {k: list(v) for k, v in sec.items()}
    st = dict(st)
    if not _has_entries(sec):                       # a derived word without entries: its base, then its root
        for b in bases(entry, analysis, manual):
            bsec, _ = _lexical(b, None, False)
            if not _has_entries(bsec):
                continue
            via = f"via the base {b}"
            for s in ("koshas", "nirukta_nighantu", "dictionaries"):
                seen: set = set()
                for x in bsec.get(s, []):                 # ≤ CAP via (1) per work
                    if x["work"] not in seen and x.get("where") != "via the root":
                        seen.add(x["work"])
                        sec.setdefault(s, []).append({**x, "via": via})
                        st[x["work"]] = f"no entry; shown 1 {via}"
            break
        if root:
            for x in _root_paragraph(entry, _upasargas(entry)):
                if not any(y["work"] == x["work"] for y in sec.get("dictionaries", [])):
                    sec.setdefault("dictionaries", []).append({**x, "via": f"via the root √{root}"})
                    st[x["work"]] = f"no entry; shown 1 via the root √{root}"
    if root:                                        # a kṛdanta: its root's verb-synonym group
        name = KOSHAS["akhyata_chandrika"]
        ak = [{"work": name, "where": "via the root", "text": E._cut(_strip_label(x["text"]), CAP["akhyata_text"])}
              for x in _kit_akhyata(root)[:CAP["akhyata_nominal"]]]
        if ak and not any(x["work"] == name for x in sec.get("koshas", [])):
            sec.setdefault("koshas", []).extend(ak)
            st[name] = f"{st.get(name, 'no entry')}; shown {len(ak)} via the root √{root}"
    return {k: v for k, v in sec.items() if v}, st


# ------------------------------------------------------------------ M4 usage, M5 commentaries
def usage(entry: dict, locus: str | None = None) -> tuple[dict, dict]:
    shown, more = E.elsewhere_section(entry, CAP["usage_lines"])
    here = sorted({p["locus"] for p in entry["places"]}, key=E._locus_key)
    sec = {"gita_places": len(here) + len(shown) + len(more), "in_this_run": here,
           "other_lines": [f"{x['locus']}: {x['line']}" for x in shown]}
    if more:
        sec["more_loci"] = more
    import mbh_usage
    context = None
    if locus:              # the verse's other words choose the examples
        own = {mbh_usage.norm(p["form"]) for p in entry["places"] if p["locus"] == locus}
        context = {mbh_usage.norm(t) for t in C.verse_packet(locus)["iast"].replace("|", " ").split()} - own
        context -= {mbh_usage.norm(w) for w in E.FILLER} | {""}
    mbh = mbh_usage.usage(entry["stem"], context)
    if mbh is not None:
        sec["mahabharata"] = mbh
        st = (f"shown: {mbh['lines']} lines ({mbh['certain_lines']} certain, {mbh['shared_lines']} shared with a homograph)"
              if mbh["lines"] else "no whole-word use outside the Gītā")
    elif not mbh_usage.MBH.exists():
        sec["mahabharata"], st = "not in the library", "not in the library"
    else:
        sec["mahabharata"], st = "paradigm not generated (mbh_usage.py forms)", "paradigm not generated"
    return sec, {"Gītā usage": f"shown {len(shown)} of {len(shown) + len(more)} other lines", "Mahābhārata usage": st}


def commentaries(entry: dict, locus: str) -> tuple[list[str], dict]:
    occ = [o for o in E.occurrences_section(entry) if o["locus"] == locus]
    out = [f"{', '.join(g['who'])}: {g['clause']}" for o in occ for g in o.get("glosses", [])
           if g.get("clause") and not g.get("same_as")]
    return out, {"Commentaries": f"shown {len(out)}" if out else "no clause on this word in this verse"}


# ------------------------------------------------------------------ Uṇādi
_UNADI_LINE = re.compile(r"^([०-९]+)-([०-९]+)\s*[।\s]*(.+?)\s*॥\s*(.*)$")
_ITI = ("इति", "ीति", "ेति", "ैति", "ोति")
# Operations the vṛtti names in one-word sentences ('। गुणः ।' = guṇa applies): never a derived word.
_UNADI_TERMS = {"गुणः", "वृद्धिः", "लोपः", "आगमः", "आदेशः", "दीर्घः", "ह्रस्वः", "यण्", "सम्प्रसारणम्", "संप्रसारणम्"}
# The Uṇādi sūtra that gives an affix to every root: shown when the parse names that affix and no
# vṛtti names the stem (manas, tejas: asun).
UNADI_GENERAL = {"asun": "4.188", "in": "4.117"}


@functools.lru_cache(maxsize=1)
def _unadi_sutras() -> tuple:
    """(number 'pāda.n', sūtra, vṛtti) of the Pañcapādī with its vṛtti (the numbered first part of the file)."""
    if not UNADI.exists():
        return ()
    out = []
    for line in UNADI.read_text(encoding="utf-8").splitlines():
        m = _UNADI_LINE.match(line.strip())
        if m:
            num = f"{m.group(1)}.{m.group(2)}".translate(str.maketrans("०१२३४५६७८९", "0123456789"))
            out.append((num, m.group(3).strip(), m.group(4).strip()))
    return tuple(out)


def _deva_tokens(sentence: str) -> list[str]:
    return [t.strip("’‘'\"“”()[],;:.!?ऽ") for t in sentence.split() if t.strip("’‘'\"“”()[],;:.!?ऽ")]


@functools.lru_cache(maxsize=2048)
def unadi(stem: str) -> tuple:
    """Uṇādi sūtras whose vṛtti names the stem as the word it derives (module docstring, M1): ≤ CAP unadi
    of {"sutra": "Uṇādi P.N <sūtra>", "vrtti": <window around the word>}."""
    s = M.to_slp(stem)
    forms = set(E.nominatives(stem)) | ({s + "am"} if s.endswith("a") else set())
    targets = {M.slp_to_deva(f) for f in forms} | {M.slp_to_deva(f)[:-1] + "ं" for f in forms if f.endswith("m")}
    out = []
    for num, sutra, vrtti in _unadi_sutras():
        for sent in re.split(r"[।॥]", vrtti):
            toks = _deva_tokens(sent)
            ok = [i for i, t in enumerate(toks) if t in targets and t not in _UNADI_TERMS
                  and (i == 0 or toks[i - 1].endswith(_ITI))]
            if ok:
                win = E._cut(E.iast(M._window(vrtti, M.to_slp(toks[ok[0]]), CAP["unadi_text"])), CAP["unadi_text"])
                out.append({"sutra": f"Uṇādi {num} {E.iast(sutra)}", "vrtti": win})
                break
        if len(out) >= CAP["unadi"]:
            break
    return tuple(out)


def _unadi_for(entry: dict, word: dict, affixes: list[dict]) -> tuple[list[dict], str]:
    """(rows, status) of the Uṇādi sūtras for a nominal word the Aṣṭādhyāyī analysis does not derive."""
    if entry.get("verbal"):
        return [], "not applicable (a verb)"
    if word.get("compound") or word.get("members"):
        return [], "not applicable (a compound)"
    if any(x["kind"] in ("kṛt", "taddhita") and x["affix"] not in UNADI_AFFIXES for x in affixes):
        return [], "not applicable (derived by the Aṣṭādhyāyī)"
    rows = list(unadi(entry["stem"]))
    if not rows:
        for x in affixes:
            num = UNADI_GENERAL.get(x["affix"])
            sut = next(((n, s, v) for n, s, v in _unadi_sutras() if n == num), None)
            if sut:
                rows.append({"sutra": f"Uṇādi {sut[0]} {E.iast(sut[1])}",
                             "vrtti": f"(the rule for {x['affix']} after any root) " + E._cut(E.iast(sut[2]), CAP["unadi_text"] // 2)})
    return rows, (f"shown {len(rows)}" if rows else "no sūtra names this stem")


UNADI_AFFIXES = {"asun", "uṇ", "in"}


# ------------------------------------------------------------------ the card
_LOCK = None


def _pada(entry: dict, word: dict) -> dict | None:
    """The pada of a sandhi-joined word that is this lemma (its own fields over its nested manual)."""
    padas = (word.get("manual") or {}).get("padas") or []
    stem = entry["stem"]
    for p in padas:
        if not isinstance(p, dict):
            continue
        own = {**p, **(p.get("manual") or {})}
        if stem in (own.get("stem"), p.get("pada")) or E._norm(own.get("stem") or "") == E._norm(stem):
            return own
    return None


def word_card(entry: dict, locus: str, word: dict) -> dict:
    """The M1–M5 card for one word at one place (see the module docstring)."""
    analysis, derivation, gram = resolve(locus, word)
    manual = word.get("manual") or None
    pada = _pada(entry, word)
    if pada is not None:              # a sandhi-joined word: this lemma's pada
        manual = pada
        if pada.get("analysis_id") and (analysis is None or pada.get("analysis_id") != word.get("analysis_id")):
            analysis, derivation = _row(pada["analysis_id"])
        gram = pada.get("gram") or (None if analysis else gram)
        if analysis is not None and not gram:
            gram = next((x.get("gram") for f in C.verse_packet(locus)["forms"].values() for x in f.get("analyses", [])
                         if x.get("id") == pada.get("analysis_id")), None)
        content = [p for p in (word.get("manual") or {}).get("padas") or [] if isinstance(p, dict)
                   and p.get("word_class", "content") not in E.SKIP_CLASSES]
        if len(content) == 1 and not (pada.get("krt") or pada.get("taddhita")):   # the word's affix is its content pada's
            manual = {**pada, **{k: (word.get("manual") or {}).get(k) for k in ("krt", "taddhita")}}
    m1 = decode(locus, word, analysis, derivation, gram)
    aff_probe = affix_meanings(analysis, gram, manual, bool(entry.get("root")))
    un, un_status = _unadi_for(entry, word, aff_probe)
    if un:
        m1["unadi"] = [f"{x['sutra']}: {x['vrtti']}" for x in un]
    vib = (analysis or {}).get("vibhakti") or next((x for x in VIBHAKTI if x in (gram or "")), None)
    uses = case_uses(locus, word, analysis, gram, vib)
    m2, st = morphemes(entry, analysis, gram, manual, uses, un)
    m3, st3 = lexical(entry, analysis, manual)
    m4, st4 = usage(entry, locus)
    m5, st5 = commentaries(entry, locus)
    status = {**st, "Uṇādisūtra": un_status, **st3, **st4, **st5}
    return {"lemma": entry["stem"], "M1_decode": m1, "M2_morphemes": m2, "M3_lexical_texts": m3, "M4_usage": m4,
            "M5_commentaries_last": m5, "sources": {s: status.get(s, "not consulted") for s in SOURCES}}


def member_card(entry: dict) -> dict:
    """A compound member: its morpheme and lexical evidence (M2, M3) and the number of Gītā places."""
    m2, st = morphemes(entry, None, None)
    m3, st3 = lexical(entry)
    return {"lemma": entry["stem"], "M2_morphemes": m2, "M3_lexical_texts": m3,
            "sources": {s: v for s, v in {**st, **st3}.items()}}


def audit(entry: dict, card: dict) -> list[str]:
    """Independent coverage check: every inventory source has a status, and every kośa / Nirukta work in
    which the kit's index finds the lemma as a word (a whole token, or the start of a sandhi-joined
    token followed by a case ending) is shown on the card."""
    errs = [f"{entry['stem']}: source {s} has no status" for s in SOURCES if s not in card.get("sources", {})]
    if entry.get("verbal") or _nonfinite(entry, None):
        return errs
    shown = {x["work"] for sec in ("koshas", "nirukta_nighantu") for x in card.get("M3_lexical_texts", {}).get(sec, [])}
    names = {**KOSHAS, **NIRUKTA}
    errs += [f"{entry['stem']}: the kit has {names[w]} entries for it but the card shows none"
             for w in sorted(_entry_works(entry["stem"])) if names.get(w) and names[w] not in shown]
    return errs + sense_errors(entry, card)


@functools.lru_cache(maxsize=4096)
def _entry_works(stem: str) -> frozenset:
    works = set()
    for sp in E.spellings(stem):
        slp = M.to_slp(sp)
        keys = [k for k in M.lemma_keys(slp) if len(k) >= 3]
        for section in ("kosha", "nirukta"):
            for rank, how, r, needle in M._hits(slp, section):
                if rank == 0 or any(t.startswith(k) and M._inflected_residue(k, t[len(k):len(k) + 2])
                                    for t in r["slp"].split() for k in keys):
                    works.add(r["work"])
            for f in E.citation_forms(sp, section):       # gauḥ, gāvaḥ, gām, gaur iti for go
                works |= {h[2]["work"] for h in E._posting_hits(M.fold(f), section)}
            for k in E.inflected_keys(sp):                # aśvatthe, oṣadhyaḥ: another case form, a whole token
                works |= {h[2]["work"] for h in E._posting_hits(k, section)}
    return frozenset(works)


def sense_errors(entry: dict, card: dict) -> list[str]:
    """Every sense list the texts give for a nominal lemma is on the card: each Amarakośa nānārtha verse
    holding the lemma as a word (≤ CAP homonym); each SKD record whose headword bracket names the stem
    (गौः [गो], आत्मा [न्]) and each VCP record headed by the stem, unless the dictionary's status records a
    cap ('shown N of M'); every number of a shown VCP record's numbered senses; every kośa citation
    ('iti medinī') of a shown SKD record's sense part. Root (dhātu) records are the root's evidence."""
    stem = entry["stem"]
    if entry.get("verbal"):
        return []
    m3, st = card.get("M3_lexical_texts", {}), card.get("sources", {})
    errs = []
    kosha_where = {x["where"] for x in m3.get("koshas", [])}
    nan = [h for h in E._exact_hits(stem, "kosha", "amarakosha") if h[0] == 0 and HOMONYM.search(h[2]["label"])]
    errs += [f"{stem}: Amarakośa nānārtha verse {_label(h[2])} not on the card"
             for h in nan[:CAP["homonym"]] if _label(h[2]) not in kosha_where]
    shown = {x["where"]: x["text"] for x in m3.get("dictionaries", [])}
    variants = {v for sp in E.spellings(stem) for v in M.headword_variants(sp)}
    for name, work in DICTS.items():
        data = L.kosha(name)
        if name == "skd":
            ids = {i for v in variants for i in _skd_stems().get(v, [])}
        else:
            ids = {i for v in variants for i in str(data["words"].get(v, "")).split(",") if i}
        ids = {i for i in ids if i in data["text"] and not E._VERB_ENTRY.search(_record(data, i)[:160])}
        for i in sorted(ids, key=int):
            where = f"{name}#{i}"
            if where not in shown:
                if " of " not in st.get(work, ""):
                    errs.append(f"{stem}: {work} record {where} not on the card")
                continue
            raw = _record(data, i)
            if name == "vcp":
                nums = E.sense_numbers(E.iast(E._strip_quotes(raw)))
                lost = [n for n, _, _ in nums if not re.search(rf"(?<![\w.]){n} ", shown[where])]
                if lost:
                    errs.append(f"{stem}: {work} {where} senses {lost} of 1–{nums[-1][0]} not on the card")
            else:
                segs = re.split(r" \| ", E.skd_senses(raw))
                lost = [c for c in segs if E.KOSHA_CITATION.match(c) and c not in shown[where]]
                if lost:
                    errs.append(f"{stem}: {work} {where} sense part cut (lost citations {lost})")
    return errs


def _record(data: dict, i: str) -> str:
    rec = data["text"][i]
    return str(rec[0] if isinstance(rec, list) else rec)


@functools.lru_cache(maxsize=1)
def _skd_stems() -> dict[str, list[str]]:
    """SKD record ids by the stem the headword bracket gives (independent of evidence.headwords): the whole
    stem ('गौः, [गो]') or its final ('आत्मा, [न्]' आत्मन्; 'मनः, [स्]' मनस्; 'गरीयान्, [स्]' गरीयस्;
    'ऊर्म्मिमान्, [त्]' ऊर्म्मिमत्; 'पित्सन्, [त्]' पित्सत्; 'चक्री, [न्]' चक्रिन्; 'नेता, [ऋ]' नेतृ)."""
    out: dict[str, list[str]] = {}
    data = L.kosha("skd")
    for i in data["text"]:
        m = re.match(r"^([^,\s]{1,40}),\s*\[([^\]]+)\]", _record(data, i))
        if not m:
            continue
        head, br = m.group(1), m.group(2).strip(" ,")
        rules = [(br[:1] == head[:1], br), (br == "न्" and head.endswith("ा"), head[:-1] + "न्"),
                 (br == "न्" and head.endswith("ी"), head[:-1] + "िन्"), (br == "स्" and head.endswith("ः"), head[:-1] + "स्"),
                 (br == "स्" and head.endswith("ान्"), head[:-3] + "स्"), (br == "त्" and head.endswith("ान्"), head[:-3] + "त्"),
                 (br == "त्" and head.endswith("न्"), head[:-2] + "त्"), (br == "ऋ" and head.endswith("ा"), head[:-1] + "ृ")]
        stem = next((x for ok, x in rules if ok), None)
        if stem:
            out.setdefault(stem, []).append(i)
    return out


def main(argv: list[str]) -> None:
    run, locus, i = argv[0], argv[1], int(argv[2])
    import pipeline as P
    cons = [json.loads(p.read_text()) for p in sorted((P.RUNS / run / "construe").glob("*/output.json"))]
    pos, ents = P.lemma_map(cons)
    word = next(w for c in cons if c["locus"] == locus for w in c["words"] if w["i"] == i)
    lemma = pos[(locus, i)]["word"] or word.get("stem")
    card = word_card(ents[lemma], locus, word)
    print(json.dumps(card, ensure_ascii=False, indent=1))
    print("audit:", audit(ents[lemma], card) or "ok", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
