#!/usr/bin/env python3
"""Usage of a Gītā word across the Mahābhārata (plan §3.1 M4): how many verse-lines of the epic use the
word, by parvan, with example lines. Code counts; the model reads the counts and examples.

    python3 mbh_usage.py lemmas RUN [RUN …]                       list the runs' lemmas (pipeline environment)
    tmp/vidyut-venv/bin/python mbh_usage.py forms [--redo]       generate their paradigms (Vidyut environment)
    python3 mbh_usage.py show LEMMA                              print one lemma's usage

Method. The grammar engine (Vidyut, the same engine as the parse) generates every inflected form of the
lemma: a nominal stem in its genders (an -a stem masculine and neuter, and feminine -ā when the lemma is a
participle, kṛtya or comparative; an -ā/-ī/-ū stem feminine through ṅyāp; -is/-us stems with their ṣ;
other stems in all three), eight cases, three numbers; a verbal lemma (root with its upasargas, in SLP1,
ā as āṅ) in the finite forms of laṭ, laṅ, liṭ, luṅ, lṛṭ, loṭ and vidhiliṅ, active and passive, both
padas, and its ktvā/lyap and tumun. The Mahābhārata text (BORI critical edition, GRETIL; prakriya
corpus/acquisition-20261109) is tokenised on spaces and indexed by each token's pausal key (skey):
word-final sandhi undone without merging endings (-s/-ś/-ṣ and -r after i, u, e, o, ai, au → -ḥ; -o →
-aḥ; -ṃ → -m; a final voiced or assimilated stop → voiceless), an avagraha's a restored, a nasal before
a consonant written as anusvāra (saṃmūḍha / sammūḍha). kṛtaḥ, kṛtam and kṛtoḥ stay three keys (the kit's
`fold`, the earlier key, merged them, so kṛtoḥ of kṛt counted every kṛtaḥ). A form also matches
the bare vowel its -aḥ/-āḥ leaves before a vowel (gata āsīt). So whole words are counted; a word inside
a compound, or fused with the next word by vowel sandhi (caiva), is not. Lines of the Gītā itself
(6.23–6.40) are counted apart.

Homographs. A form the grammar's lexicon (Vidyut kosha) also reads as another word is classified when
the paradigm is generated:
  * not another word: a reading of the lemma's own stem (any gender of it, either nasal spelling), a
    kṛdanta whose stem is the lemma (bhakta from bhaj), or the stem Aṣṭādhyāyī 6.1.63 replaces by the
    lemma (hṛd for hṛdaya, pad for pāda: SAME_WORD);
  * a competitor is a plain stem the lexicon lists, a finite verb, or a kṛdanta the lexicon reads;
    it is COMMON when the epic has ≥ COMMON verse-lines of its forms that are neither forms of the lemma
    nor read as a third plain stem (keys of ≥ 4 letters, or a vowel stem's own nominative: āśā); a rare
    competitor cannot account for many lines and is ignored;
  * a form with a common competitor is EXCLUDED when the lemma's own reading is not plausible: the
    lemma's certain forms have fewer than 1/PLAUSIBLE of the competitor's lines (stha, sthaḥ: 'you are',
    409 lines, against one of stha); otherwise it is counted and marked SHARED (kṛtaḥ, kṛtam of kṛt beside
    kṛta; gataḥ beside gati). The card reports certain and shared lines apart and names the excluded
    forms and the competitors.
Examples are chosen by relevance: lines sharing the most words with the Gītā verse (context), certain
before shared, one per parvan while other parvans remain; without context, by parvan spread.

Paradigms are cached in internal/gita_pipeline/packets/usage/forms.json (private working state; record
version 2: forms, shared, excluded, competitors); the epic's token index in
internal/gita_pipeline/packets/usage/mbh_tokens.json.
"""
from __future__ import annotations

import functools
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRAKRIYA = ROOT.parent / "prakriya"
MBH = PRAKRIYA / "corpus/acquisition-20261109/itihasa/mahabharata_bori_gretil/mahabharata_bori_constituted_iast.txt"
USAGE = ROOT / "internal/gita_pipeline/packets/usage"
FORMS = USAGE / "forms.json"
TOKENS = USAGE / "mbh_tokens.json"
GITA = re.compile(r"^6\.(2[3-9]|3\d|40)\.")
EXAMPLES = 3
COMMON = 20
PLAUSIBLE = 10
# Aṣṭādhyāyī 6.1.63 padannomāshṛnniśasanyūṣandoṣanyakañchakannudannāsañchasprabhṛtiṣu: these stems replace
# the second of each pair in the weak cases, so a form read under the pair's other stem is the same word.
SAME_WORD = {frozenset(p) for p in (("hfd", "hfdaya"), ("pad", "pAda"), ("dat", "danta"), ("nas", "nAsikA"),
                                    ("mAs", "mAsa"), ("niS", "niSA"), ("asan", "asfj"), ("yUzan", "yUza"),
                                    ("dozan", "dos"), ("yakan", "yakft"), ("Sakan", "Sakft"), ("udan", "udaka"),
                                    ("Asan", "Asya"))}
ADJECTIVAL = {"kta", "ktavatu", "śānac", "tavya", "tavyat", "anīyar", "yat", "ṇyat", "kyap", "tamap", "tarap",
              "iṣṭhan", "īyasun", "kṛdanta", "taddhitānta"}
UPASARGA_SLP = {"ā": "AN", "āṅ": "AN", "parā": "parA", "saṃ": "sam", "nir": "nis", "dur": "dus", "ut": "ud"}


def _kit():
    sys.path.insert(0, str(PRAKRIYA / "scripts/gita_kit"))
    sys.path.insert(0, str(PRAKRIYA / "scripts/lookup"))
    import meaning as M
    return M


_CONS = "kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzsh"
_VOWELS = "aAiIuUfFxXeEoO"
_HOMORGANIC = {**dict.fromkeys("kKgGN", "N"), **dict.fromkeys("cCjJY", "Y"), **dict.fromkeys("wWqQR", "R"),
               **dict.fromkeys("tTdDn", "n"), **dict.fromkeys("pPbBm", "m")}
_FINAL_STOP = {"d": "t", "g": "k", "b": "p", "q": "w", "c": "t", "j": "t", "l": "t"}
INDEX_VERSION = 2


def skey(slp: str) -> str:
    """The index key of an SLP1 word: word-final sandhi undone to the pausal form, keeping the ending's
    identity (kṛtaḥ, kṛtam and kṛtoḥ stay three keys): -s/-ś/-ṣ and -r after i, u, e, o, ai, au are -ḥ;
    -o is -aḥ; -ṃ is -m; a voiced or assimilated final stop is voiceless (tad, tac → tat); -nn is -n; a
    nasal before a consonant is anusvāra."""
    t = slp
    if len(t) > 2:
        if t[-1] in "sSz" and t[-2] in _VOWELS:
            t = t[:-1] + "H"
        elif t[-1] == "r" and t[-2] in "iIuUeEoO":
            t = t[:-1] + "H"
        elif t[-1] == "o":
            t = t[:-1] + "aH"
        elif t[-1] == "M":
            t = t[:-1] + "m"
        elif t[-1] in _FINAL_STOP and t[-2] in _VOWELS:
            t = t[:-1] + _FINAL_STOP[t[-1]]
        elif t.endswith("nn"):
            t = t[:-1]
    return re.sub(rf"[NYRnm](?=[{_CONS}])", "M", t)


@functools.lru_cache(maxsize=None)
def norm(token_iast: str) -> str:
    M = _kit()
    t = token_iast.strip(".,;:|!?()[]\"“”")
    if t.startswith("'"):
        t = "a" + t[1:]
    t = t.replace("'", "")
    return skey(M.to_slp(t)) if t else ""


def spellings(form: str) -> set[str]:
    """An SLP1 form in both nasal conventions: a nasal before a consonant as anusvāra, and an anusvāra
    before a stop or m as the homorganic nasal (saMmUQa / sammUQa, saMgrAma / saNgrAma)."""
    anus = re.sub(rf"[NYRnm](?=[{_CONS}])", "M", form)
    homo = re.sub(r"M(?=([kKgGNcCjJYwWqQRtTdDnpPbBm]))", lambda m: _HOMORGANIC[m.group(1)], anus)
    return {form, anus, homo}


def keys(form: str) -> set[str]:
    """Index keys a token of this form can have: its own, and for -aḥ/-āḥ the bare vowel the visarga
    leaves before a vowel or (-āḥ) a voiced sound (gata āsīt, gatā yānti)."""
    out = {skey(form)}
    if form.endswith(("aH", "AH")) and len(form) > 3:
        out.add(skey(form[:-1]))
    return out


# ------------------------------------------------------------------ the epic's token index
def build_tokens() -> dict:
    idx: dict[str, list[str]] = defaultdict(list)
    for line in MBH.read_text(encoding="utf-8").splitlines():
        locus, _, text = line.partition("\t")
        for k in {norm(tok) for tok in text.split()}:
            if k:
                idx[k].append(locus)
    USAGE.mkdir(parents=True, exist_ok=True)
    TOKENS.write_text(json.dumps({"version": INDEX_VERSION, "index": idx}, ensure_ascii=False), encoding="utf-8")
    return idx


@functools.lru_cache(maxsize=1)
def tokens() -> dict:
    """key -> loci of the epic's verse-lines with a token of that key (skey); rebuilt when the text is
    newer or the index was made with another key rule."""
    if not MBH.exists():
        return {}
    if TOKENS.exists() and TOKENS.stat().st_mtime >= MBH.stat().st_mtime:
        data = json.loads(TOKENS.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("version") == INDEX_VERSION:
            return data["index"]
    return build_tokens()


@functools.lru_cache(maxsize=1)
def lines() -> dict:
    return dict(l.split("\t", 1) for l in MBH.read_text(encoding="utf-8").splitlines() if "\t" in l)


@functools.lru_cache(maxsize=1)
def forms() -> dict:
    return json.loads(FORMS.read_text(encoding="utf-8")) if FORMS.exists() else {}


def epic_lines(fs, idx: dict) -> set[str]:
    """Loci of the epic's verse-lines (Gītā included) with a token matching one of the forms `fs`."""
    out: set[str] = set()
    for f in fs:
        for k in keys(f):
            out.update(idx.get(k, []))
    return out


# ------------------------------------------------------------------ usage
def usage(lemma: str, context: set[str] | None = None) -> dict | None:
    """{lines, certain_lines, shared_lines, gita_lines, by_parvan, examples, excluded, method} for a lemma
    whose paradigm was generated; None when the text or the paradigm is missing (the card then says so).
    `context`: the Gītā verse's other words as index keys (norm), to choose the examples (see the module docstring)."""
    rec = forms().get(lemma)
    idx = tokens()
    if not rec or not idx or not (rec.get("forms") or rec.get("shared")):  # no paradigm: never "no use"
        return None
    shared = rec.get("shared") or {}
    old = isinstance(rec.get("ambiguous"), list)           # a version-1 record: 'ambiguous' were excluded
    excluded = {f: [] for f in rec["ambiguous"]} if old else (rec.get("excluded") or {})
    certain = {l for l in epic_lines(rec.get("forms") or [], idx) if not GITA.match(l)}
    either = {l for l in epic_lines(shared, idx) if not GITA.match(l)}
    gita = {l for l in epic_lines(list(rec.get("forms") or []) + list(shared), idx) if GITA.match(l)}
    epic = certain | either
    by = Counter(l.split(".")[0] for l in epic)
    out = {"lines": len(epic), "certain_lines": len(certain), "shared_lines": len(either - certain),
           "gita_lines": len(gita), "by_parvan": {p: by[p] for p in sorted(by, key=int)},
           "examples": [f"{l}: {lines()[l]}" for l in examples(certain, either - certain, context)]}
    if shared:
        out["shared_with"] = _describe(shared, rec, 4)
    if excluded:
        out["excluded"] = _describe(excluded, rec, 4) if not old else f"{len(excluded)} forms"
    out["method"] = ("whole words in any generated form; a form a common other word shares is counted as shared, or "
                     "excluded when this word's own use is implausible; compound members, vowel-fused words not counted")
    return out


def _describe(forms_to: dict, rec: dict, cap: int) -> str:
    """'kṛtaḥ, kṛtam … (also kṛta, 843 lines)': the forms (IAST, ≤ cap) and their competitors."""
    comp = rec.get("competitors") or {}
    who = Counter(c for cs in forms_to.values() for c in cs)
    shown = ", ".join(_iast(f) for f in sorted(forms_to)[:cap]) + (" …" if len(forms_to) > cap else "")
    also = "; ".join(f"{_iast(c)}, {comp[c]} lines" if c in comp else _iast(c) for c, _ in who.most_common(3))
    return f"{shown} (also {also})" if also else shown


def _iast(label: str) -> str:
    """An SLP1 form or stem in IAST; a verb label 'apa-an (liṭ)' keeps its parenthesis."""
    M = _kit()
    import lookup as L
    head, _, rest = label.partition(" ")
    return L.to_iast(M.slp_to_deva(head)) + (f" {rest}" if rest else "")


def examples(certain: set[str], shared: set[str], context: set[str] | None = None, n: int = EXAMPLES) -> list[str]:
    """Up to n loci: by the number of the verse's words (context: index keys) the line shares, certain before
    shared, then by locus; one per parvan while lines of other parvans remain. Without context the same
    order is by parvan spread alone: the parvans with most uses first."""
    ctx = {k for k in (context or set()) if len(k) >= 3}
    by_parvan = Counter(l.split(".")[0] for l in certain | shared)

    def score(l: str) -> int:
        if not ctx:
            return 0
        return len(ctx & {norm(t) for t in lines().get(l, "").split()})
    pool = sorted(certain | shared, key=lambda l: (-score(l), l in shared, -by_parvan[l.split(".")[0]], _key(l)))
    out, seen = [], set()
    for l in pool:
        if len(out) >= n:
            break
        if l.split(".")[0] not in seen:
            out.append(l)
            seen.add(l.split(".")[0])
    out += [l for l in pool if l not in out][: n - len(out)]
    return sorted(out, key=_key)


def _key(locus: str) -> tuple:
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r"[.]", re.sub(r"[a-zA-Z]+$", "", locus)))


# ------------------------------------------------------------------ paradigms (Vidyut)
VIB = ("Prathama", "Dvitiya", "Trtiya", "Caturthi", "Panchami", "Sasthi", "Saptami", "Sambodhana")


def _subanta(eng, V, prati, lingas) -> set[str]:
    out: set[str] = set()
    for lin in lingas:
        for vib in VIB:
            for vac in ("Eka", "Dvi", "Bahu"):
                try:
                    out.update(x.text for x in eng.derive(V.Pada.Subanta(prati, getattr(V.Linga, lin),
                                                                          getattr(V.Vibhakti, vib), getattr(V.Vacana, vac))))
                except BaseException:  # Vidyut raises Rust panics, not Exception
                    pass
    return out


def nominal_paradigm(eng, V, stem: str, kinds=()) -> set[str]:
    """The case forms of a nominal stem in the genders of the module docstring."""
    if stem[-1:] in "AIU" and len(stem) > 2:
        out = _subanta(eng, V, V.Pratipadika.nyap(stem), ["Stri"])
        return out | (_subanta(eng, V, V.Pratipadika.basic(stem), ["Stri"]) if stem[-1] != "A" else set())
    if re.search(r"[iu]s$", stem):
        return _subanta(eng, V, V.Pratipadika.basic(stem[:-1] + "z"), ["Pum", "Napumsaka"])
    if stem.endswith("a"):
        out = _subanta(eng, V, V.Pratipadika.basic(stem), ["Pum", "Napumsaka"])
        if ADJECTIVAL & set(kinds):
            out |= _subanta(eng, V, V.Pratipadika.nyap(stem[:-1] + "A"), ["Stri"])
        return out
    return _subanta(eng, V, V.Pratipadika.basic(stem), ["Pum", "Stri", "Napumsaka"])


def verbal_paradigm(eng, V, e: dict) -> set[str]:
    fs: set[str] = set()
    ups = [UPASARGA_SLP.get(u, u) for u in (e.get("upasargas") or [])]
    for aup, gn in e.get("roots") or []:
        try:
            d = V.Dhatu.mula(aup, getattr(V.Gana, G_GANA[int(gn)]), prefixes=ups)
        except BaseException:
            continue
        for lak in ("Lat", "Lan", "Lit", "Lun", "Lrt", "Lot", "VidhiLin"):
            for pra in ("Kartari", "Karmani"):
                fs |= _tinanta(eng, V, d, getattr(V.Prayoga, pra), getattr(V.Lakara, lak))
        for k in ("ktvA", "tumun"):
            try:
                fs.update(x.text for x in eng.derive(V.Pratipadika.krdanta(d, getattr(V.Krt, k))))
            except BaseException:
                pass
    return fs


def _tinanta(eng, V, d, prayoga, lakara) -> set[str]:
    out: set[str] = set()
    for pur in ("Prathama", "Madhyama", "Uttama"):
        for vac in ("Eka", "Dvi", "Bahu"):
            for dp in (V.DhatuPada.Parasmaipada, V.DhatuPada.Atmanepada):
                try:
                    out.update(x.text for x in eng.derive(V.Pada.Tinanta(d, prayoga, lakara, getattr(V.Purusha, pur),
                                                                         getattr(V.Vacana, vac), dhatu_pada=dp)))
                except BaseException:
                    pass
    return out


_NASAL = re.compile(rf"[MNYRnm](?=[{_CONS}])")


def same_stem(a: str, b: str) -> bool:
    """Two SLP1 stems are one word: equal up to the nasal spelling, a gender's final vowel (-a/-ā, -i/-ī,
    -u/-ū), the ṣ of an -is/-us stem, or a 6.1.63 pair (SAME_WORD)."""
    a, b = _NASAL.sub("M", a or ""), _NASAL.sub("M", b or "")
    if a == b or frozenset((a, b)) in SAME_WORD:
        return True
    if a[:-1] == b[:-1] and {a[-1:], b[-1:]} in ({"a", "A"}, {"i", "I"}, {"u", "U"}, {"s", "z"}):
        return True
    return False


def readings(kosha, eng, form: str) -> list[tuple[str, str, object]]:
    """(kind, competitor stem or label, entry) of every reading the Vidyut kosha gives for the form:
    kind 'basic' (a plain stem), 'krdanta' (its derived stem), 'tinanta' (a finite verb)."""
    out = []
    for key in {form, re.sub(r"H$", "s", form)}:
        for ent in kosha.get(key):
            kind = type(ent).__name__
            pe = getattr(ent, "pratipadika_entry", None)
            if "Tinanta" in kind:
                out.append(("tinanta", f"{ent.dhatu_entry.clean_text} ({ent.lakara})", ent))
            elif pe is not None and type(pe).__name__.endswith("Basic"):
                out.append(("basic", pe.lemma or "", pe))
            elif pe is not None:
                try:
                    stem = next(iter(x.text for x in eng.derive(pe)), "")
                except BaseException:
                    stem = ""
                out.append(("krdanta", stem, pe))
    return out


def classify(lemma_forms: set[str], e: dict, kosha, eng, V, idx: dict, cache: dict) -> dict:
    """{forms, shared, excluded, competitors} for one lemma's paradigm (module docstring, Homographs)."""
    comp_keys: dict[str, set[str]] = {}      # competitor -> the index keys of its forms
    comp_alone: dict[str, set[str]] = {}     # competitor -> the keys of its forms no third word shares
    for f in sorted(lemma_forms):
        for kind, stem, ent in readings(kosha, eng, f):
            if (e.get("verbal") and kind != "basic") or (kind != "tinanta" and same_stem(stem, e["slp"])):
                continue
            if stem not in cache:
                cfs = _competitor_forms(kind, stem, ent, eng, V)
                # Its frequency counts only its forms no third plain stem shares (the kvip 'gat' of gam has
                # gatiḥ among its forms, and those lines are gati's; a form's kṛdanta readings are not
                # consulted: the engine derives one from almost any root), and of those only keys of ≥ 4
                # letters or a vowel stem's own (āśā): a short key is usually a third word's (cet 'if' for
                # a stem cet; apāṃ, of ap, for apān).
                alone = {x for x in cfs if all(k != "basic" or same_stem(s, stem) for k, s, _ in readings(kosha, eng, x))}
                own_head = skey(stem) if kind == "basic" and stem[-1:] in _VOWELS else None
                alone_keys = {k for x in alone for k in keys(x) if len(k) >= 4 or k == own_head}
                cache[stem] = (set().union(*(keys(x) for x in cfs)), alone_keys)
            comp_keys[stem], comp_alone[stem] = cache[stem]
    return decide(lemma_forms, comp_keys, comp_alone, idx)


def decide(lemma_forms, comp_keys: dict[str, set[str]], comp_alone: dict[str, set[str]], idx: dict) -> dict:
    """The classification of the module docstring from the competitors' index keys (all of them, and those
    no third word shares) and the epic's index: a homograph is an index KEY (skey) the lemma shares with
    a competitor; a competitor is common by the lines of its unshared keys."""
    form_keys = {f: keys(f) for f in lemma_forms}
    own_keys = set().union(*form_keys.values()) if form_keys else set()
    freq = {c: len({l for k in comp_alone[c] - own_keys for l in idx.get(k, []) if not GITA.match(l)})
            for c in comp_keys}
    common = {c for c, n in freq.items() if n >= COMMON}
    rivals = {k: sorted(c for c in common if k in comp_keys[c]) for k in own_keys}
    certain = sorted(f for f, ks in form_keys.items() if not any(rivals[k] for k in ks))
    own = len({l for l in epic_lines(certain, idx) if not GITA.match(l)})
    shared, excluded = {}, {}
    for f, ks in form_keys.items():
        top = sorted({c for k in ks for c in rivals[k]})
        if top:
            (shared if own * PLAUSIBLE >= max(freq[c] for c in top) else excluded)[f] = top
    return {"v": 2, "forms": certain, "shared": shared, "excluded": excluded,
            "competitors": {c: freq[c] for c in sorted(common)}}


def _competitor_forms(kind: str, stem: str, ent, eng, V) -> set[str]:
    try:
        if kind == "basic":
            lingas = [str(x).split(".")[-1] for x in (getattr(ent, "lingas", None) or [])] or ["Pum", "Stri", "Napumsaka"]
            if stem[-1:] in "AIU":
                return _subanta(eng, V, V.Pratipadika.nyap(stem), ["Stri"]) | _subanta(eng, V, ent.pratipadika, lingas)
            return _subanta(eng, V, ent.pratipadika, lingas)
        if kind == "krdanta":
            return nominal_paradigm(eng, V, stem, ADJECTIVAL) if stem else set()
        return _tinanta(eng, V, ent.dhatu_entry.dhatu, ent.prayoga, ent.lakara)
    except BaseException:
        return set()


def generate(lemmas: dict) -> dict:
    """lemma -> record (classify). `lemmas` maps lemma -> {"verbal", "roots" [(aupadeśika, gaṇa)],
    "upasargas" (IAST), "slp", "kinds"}."""
    import vidyut.prakriya as V
    from vidyut.kosha import Kosha
    eng = V.Vyakarana()
    kosha = Kosha(str(PRAKRIYA / "tmp/vidyut-data/kosha"))
    idx = tokens()
    out, cache = {}, {}
    for lemma, e in lemmas.items():
        try:
            if e.get("verbal"):
                fs = verbal_paradigm(eng, V, e)
            else:
                stem = e["slp"]
                if not re.fullmatch(r"[a-zA-Z~]+", stem or ""):
                    out[lemma] = {"error": f"stem {stem!r} is not plain SLP1"}
                    continue
                fs = nominal_paradigm(eng, V, stem, e.get("kinds") or [])
        except BaseException as ex:  # recorded, never silent (Vidyut raises Rust panics)
            out[lemma] = {"error": repr(ex)[:200]}
            continue
        out[lemma] = classify(fs, e, kosha, eng, V, idx, cache) if fs else {"v": 2, "forms": [], "shared": {},
                                                                            "excluded": {}, "competitors": {}}
    return out


G_GANA = {1: "Bhvadi", 2: "Adadi", 3: "Juhotyadi", 4: "Divadi", 5: "Svadi", 6: "Tudadi", 7: "Rudhadi", 8: "Tanadi",
          9: "Kryadi", 10: "Curadi"}


def lemmas_of_runs(runs: list[str]) -> dict:
    """The lemmas of the runs' accepted construals with what the paradigm needs (root's Dhātupāṭha
    aupadeśika and gaṇa from the kit for a verbal lemma; the kinds, for the gender rule)."""
    sys.path.insert(0, str(HERE))
    import evidence as E
    import pipeline as P
    out = {}
    for run in runs:
        cons, _ = P.accepted_construals(run)
        for stem, e in E.lemmas_from_construals(cons).items():
            if stem in out:
                continue
            item = {"verbal": bool(e.get("verbal")), "upasargas": e.get("upasargas") or [], "slp": E.M.to_slp(stem),
                    "kinds": e.get("kinds") or []}
            if e.get("verbal") and e.get("root"):
                dps = E.M.root_dp_entries(e["root"].lstrip("√"))
                ganas = (e.get("hints") or {}).get("ganas") or []
                sel = [d for d in dps if d["gana"] in ganas] or dps  # the parse's gaṇa, else every root of that form
                item["roots"] = [[d["aup_slp"], d["gana"]] for d in sel]
            out[stem] = item
    return out


def main(argv: list[str]) -> int:
    if argv[:1] == ["lemmas"]:
        want = lemmas_of_runs(argv[1:])
        USAGE.mkdir(parents=True, exist_ok=True)
        old = json.loads((USAGE / "lemmas.json").read_text()) if (USAGE / "lemmas.json").exists() else {}
        (USAGE / "lemmas.json").write_text(json.dumps({**old, **want}, ensure_ascii=False), encoding="utf-8")
        tokens()  # build the epic's token index in this environment
        print(json.dumps({"lemmas": len({**old, **want})}))
        return 0
    if argv[:1] == ["forms"]:
        want = json.loads((USAGE / "lemmas.json").read_text(encoding="utf-8"))
        have = {k: v for k, v in forms().items() if isinstance(v, dict) and v.get("v") == 2 and "--redo" not in argv}
        todo = {k: v for k, v in want.items() if k not in have}
        new = generate(todo)
        FORMS.parent.mkdir(parents=True, exist_ok=True)
        FORMS.write_text(json.dumps({**have, **new}, ensure_ascii=False), encoding="utf-8")
        errs = sum(1 for v in new.values() if "error" in v)
        print(json.dumps({"lemmas": len(want), "generated": len(new), "errors": errs,
                          "empty": sum(1 for v in new.values() if not (v.get("forms") or v.get("shared"))),
                          "with_shared": sum(1 for v in new.values() if v.get("shared")),
                          "with_excluded": sum(1 for v in new.values() if v.get("excluded"))}))
        return 0
    if argv[:1] == ["show"]:
        print(json.dumps(usage(argv[1]), ensure_ascii=False, indent=1))
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
