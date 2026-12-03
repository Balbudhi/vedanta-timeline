#!/usr/bin/env python3
"""Verse form facts (DESIGN v2 §2.5; CRITIQUE_1_intent F12): what code can state exactly about a verse's form, for
the reader (M1) and the writer (M2) — and, for an English line, what the line does with that form (M2-C, M5).
Facts only: nothing here is an error or a threshold the line must meet.

Specification
-------------
verse_facts(record, meter=None) -> dict
  Input: a grammar-store record (sources/grammar/verses/<locus>.json: locus, text — BORI half-verse lines
  separated by '\\n', each ending in '|' or '||' —, split.tokens[].bori, words[] with i, form, pada, bori_token,
  analysis, forks, formation, compound, members); meter: the verse packet's {name, syllables_per_line} or None.
  Output:
    status        "ok" | "partial" (a gap below means a fact could not be stated)
    metre         {name, packet_syllables_per_line, counted_syllables_per_line}
    padas         [{n, line, syllables, weights ("G"/"L" per syllable, the final one anceps as counted), text,
                    words: [i], irregular: bool}] — two pādas per BORI line (every Gītā line is a half-verse);
                  the cut is the text's own pāda mark ';' where BORI writes one (triṣṭubh lines), else at 8
                  (anuṣṭubh) or 11 (triṣṭubh) syllables when the line has exactly twice that, else at the token
                  start nearest that point; irregular: the line is not two pādas of the metre's length.
    emphatic      [{ref, position: verse_initial | verse_final | pada_initial, pada}] — the verse's first and
                  last word, and the first word of each later pāda.
    sound         {alliteration: [{sound, refs, tokens}] — runs of adjacent BORI tokens that begin with the same
                   consonant; repeated_syllables: [{syllable, pada, refs}] — a syllable (onset + vowel) heard in
                   two or more tokens of one pāda; repeated_sequences: [{syllables, refs}] — two consecutive
                   syllables inside one token heard again inside another token of the verse}
    echoes        [{id, root, refs, entries: {ref_str: [dp]}, basis: {ref_str: [how]}, same_entry: bool}] — words
                  (and compound members) whose roots, as the grammar record gives them, are the same root:
                  the analysis root, each fork option's root, a kṛt formation's root, a member's root, or the
                  root a lexicon etymology in the record names ('jñā + bhāve lyuṭ'). same_entry: one Dhātupāṭha
                  entry for all (homonymous roots are listed with their entries).
    gaps          [{ref, what}] — a derived word whose root the record does not give (a taddhita of a nominal
                  base, a compound member without a root, a kṛdanta without one), so an echo through it cannot
                  be found; and any token or count mismatch.
  WordRef = {"locus", "i", "member_path": [k]} (contracts.word_ref's shape).
english_facts(sanskrit, rendering, pron=None) -> dict | None
  Input: verse_facts' output and a rendering {line, slotted} ({i:text} slots; None -> None).
  Output: {words: [{word, syllables | None, stress | None, alternatives?, unknown?}] — every English word in line
  order, stress from CMU ('1' primary, '2' secondary, '0' none) and syllables from it; a word CMU lacks is
  unknown (no guess);
  segments: [{i | None, pada | None, text, syllables | None, stress}] — each slot (with its word's pāda) and
  each run of text outside the slots, in line order;
  padas: [{n, words: [i, in English order], text, syllables, syllables_known, stress, contiguous}] — the English
  of each pāda's words, aggregated through the slots; contiguous: its slots are adjacent in the English;
  order: {sanskrit: [i], english: [i], inversions, pairs, pada_sequence, emphatic: [{ref, position, kept,
  english_rank}]} — inversions = pairs of slotted words whose English order reverses the Sanskrit order;
  kept: the emphatic word is first (verse_initial), last (verse_final), or first of its pāda's words
  (pada_initial) in the English.}
  pron: a function word -> [CMU phone strings] (default: the `pronouncing` package).
load(locus) -> (record, meter) from the grammar store and the verse packet.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
GRAMMAR = REPO / "internal/gita_pipeline/sources/grammar/verses"
PACKETS = REPO / "internal/gita_pipeline/packets/verses"

LONG = ("ā", "ī", "ū", "ṝ", "ḹ", "e", "o")
DIPH = ("ai", "au")
SHORT = ("a", "i", "u", "ṛ", "ḷ")
ASPIRATES = ("kh", "gh", "ch", "jh", "ṭh", "ḍh", "th", "dh", "ph", "bh")
CONSONANTS = set("kgṅcjñṭḍṇtdnpbmyrlvśṣsh")
PADA_LEN = {"anuṣṭubh": 8, "triṣṭubh": 11, "jagatī": 12}


def ref(locus: str, i: int, member_path=()) -> dict:
    return {"locus": locus, "i": int(i), "member_path": [int(x) for x in member_path]}


def ref_str(r: dict) -> str:
    return f"{r['locus']}#{r['i']}" + ("." + ".".join(str(x) for x in r["member_path"]) if r["member_path"] else "")


# ------------------------------------------------------------------ IAST syllables
def phonemes(s: str) -> list[tuple[str, str]]:
    """[(phoneme, 'V' long | 'v' short | 'C' | 'M' anusvāra/visarga)] of an IAST string; other marks dropped."""
    s = unicodedata.normalize("NFC", s.lower()).replace("ṁ", "ṃ").replace("m̐", "ṃ")
    out, k = [], 0
    while k < len(s):
        two = s[k:k + 2]
        if two in DIPH:
            out.append((two, "V"))
            k += 2
        elif two in ASPIRATES:
            out.append((two, "C"))
            k += 2
        elif s[k] in LONG:
            out.append((s[k], "V"))
            k += 1
        elif s[k] in SHORT:
            out.append((s[k], "v"))
            k += 1
        elif s[k] in ("ṃ", "ḥ"):
            out.append((s[k], "M"))
            k += 1
        elif s[k] in CONSONANTS:
            out.append((s[k], "C"))
            k += 1
        else:
            k += 1                                    # space, avagraha, punctuation
    return out


def syllables(tokens: list[str]) -> list[dict]:
    """The syllables of a line read continuously (sandhi joins the words): [{text, core, weight, token}], where
    core = the onset within the vowel's own token + the vowel, token = the index of the token holding the vowel, weight G (long vowel, anusvāra or
    visarga, or two or more consonants before the next vowel) or L."""
    seq = [(p, t, k) for k, tok in enumerate(tokens) for p, t in phonemes(tok)]
    out, onset = [], []
    for n, (p, t, k) in enumerate(seq):
        if t == "C":
            onset.append((p, k))
        elif t in ("V", "v"):
            out.append({"text": "".join(c for c, _ in onset) + p,
                        "core": "".join(c for c, kc in onset if kc == k) + p,     # the vowel's own token's onset
                        "long": t == "V", "token": k, "after": 0})
            onset = []
        elif t == "M" and out:
            out[-1]["text"] += p
            out[-1]["long"] = True
    # consonants after each vowel, up to the next vowel
    vi = [n for n, (_, t, _) in enumerate(seq) if t in ("V", "v")]
    for s, (a, b) in zip(out, zip(vi, vi[1:] + [len(seq)])):
        s["after"] = sum(1 for _, t, _ in seq[a + 1:b] if t == "C")
    for s, nxt in zip(out, out[1:] + [None]):
        s["weight"] = "G" if s["long"] or s["after"] >= 2 or (nxt is None and s["after"] >= 1) else "L"
        del s["long"], s["after"]
    return out


def _lines(text: str) -> list[list[str]]:
    """The BORI half-verse lines as tokens, punctuation stripped."""
    return [[t.rstrip(";,") for t in ln.split() if not re.fullmatch(r"[|।॥;,]+", t)]
            for ln in (text or "").split("\n") if ln.strip()]


def _breaks(text: str) -> list[int | None]:
    """Per line, the number of tokens before the text's own pāda mark ';' (BORI marks it in triṣṭubh lines), or None."""
    out = []
    for ln in (text or "").split("\n"):
        if not ln.strip():
            continue
        toks = [t for t in ln.split() if not re.fullmatch(r"[|।॥,]+", t)]
        k = next((n for n, t in enumerate(toks) if t.endswith(";")), None)
        out.append(None if k is None else k + 1)
    return out


# ------------------------------------------------------------------ roots of a word
def _root_name(r: dict) -> str | None:
    x = r.get("root") or r.get("dhatu")
    return unicodedata.normalize("NFC", x) if isinstance(x, str) and x else None


# bases and members that are pronouns, prefixes or particles: no root is expected, so none is a gap
NO_ROOT = frozenset("a an sa saha su dus dur nis nir yad tad idam etad adas kim asmad yuṣmad mad mat tvad tvat sva "
                    "sarva anya eka".split())


def _derivable(stem) -> bool:
    return isinstance(stem, str) and len(stem) > 2 and stem not in NO_ROOT


ETYM_ROOT = re.compile(r"([a-zāīūṛṝḷṃḥṅñṭḍṇśṣ]+)\s*\+")


def word_roots(w: dict) -> tuple[list[tuple[tuple, str, str | None, str]], list[str]]:
    """([(member_path, root, dp | None, how)], [gap text]) from a grammar-record word."""
    out, gaps = [], []
    a = w.get("analysis") if isinstance(w.get("analysis"), dict) else None

    def add(path, r, how):
        if isinstance(r, dict) and _root_name(r):
            out.append((tuple(path), _root_name(r), r.get("dp"), how))

    if a:
        add((), a.get("root"), "analysis")
    for k, o in enumerate(w.get("forks") or []):
        if isinstance(o, dict) and isinstance(o.get("analysis"), dict):
            add((), o["analysis"].get("root"), f"fork option {k}")
    for f in w.get("formation") or []:
        if not isinstance(f, dict):
            continue
        if f.get("kind") == "kṛt":
            add((), f.get("root"), f"kṛt {f.get('affix')}")
        elif f.get("kind") == "lexicon etymology":
            m = ETYM_ROOT.search(unicodedata.normalize("NFC", f.get("text") or ""))
            if m:
                out.append(((), m.group(1), None, f"lexicon etymology ({f.get('source')})"))
        elif f.get("kind") == "taddhita" and not any(p == () for p, *_ in out) and _derivable(f.get("base")):
            gaps.append(f"taddhita from {f.get('base')!r}: the record gives no root for the base")
    comp = w.get("compound") if isinstance(w.get("compound"), dict) else {}
    for k, m in enumerate(comp.get("members") or []):
        if isinstance(m, dict):
            if isinstance(m.get("root"), dict):
                add((k,), m["root"], "member")
            for f in m.get("formation") or []:
                if isinstance(f, dict) and f.get("kind") == "kṛt":
                    add((k,), f.get("root"), f"member kṛt {f.get('affix')}")
            if not any(p == (k,) for p, *_ in out) and _derivable(m.get("stem")):
                gaps.append(f"member {k} {m.get('stem')!r}: the record gives no root or derivation")
    kinds = {a.get("kind")} if a else {(o.get("analysis") or {}).get("kind") for o in w.get("forks") or [] if isinstance(o, dict)}
    if not out and kinds & {"krdanta"}:
        gaps.append("a kṛdanta without a root in the record")
    return out, gaps


# ------------------------------------------------------------------ the verse
def verse_facts(record: dict, meter: dict | None = None) -> dict:
    loc = record["locus"]
    words = sorted(record.get("words") or [], key=lambda w: w["i"])
    lines = _lines(record.get("text") or "")
    toks = [t for ln in lines for t in ln]
    gaps = []
    bori = [unicodedata.normalize("NFC", t.get("bori") or "") for t in (record.get("split") or {}).get("tokens") or []]
    if bori and [unicodedata.normalize("NFC", t) for t in toks] != bori:
        gaps.append({"ref": None, "what": f"the text's {len(toks)} tokens differ from split.tokens ({len(bori)}); "
                                          f"word positions follow split.tokens' order"})
    tok_of = {w["i"]: (w["bori_token"] if isinstance(w.get("bori_token"), int) else n) for n, w in enumerate(words)}
    words_of_tok = {}
    for w in words:
        words_of_tok.setdefault(tok_of[w["i"]], []).append(w["i"])

    name = (meter or {}).get("name") or ""
    packet_spl = list((meter or {}).get("syllables_per_line") or [])
    padas, counted, base = [], [], 0
    syl_all = []
    marks = _breaks(record.get("text") or "")
    for li, ln in enumerate(lines):
        syl = syllables(ln)
        counted.append(len(syl))
        L = PADA_LEN.get(name) or (8 if len(syl) <= 18 else 11)
        starts = sorted({next(n for n, s in enumerate(syl) if s["token"] == t) for t in {s["token"] for s in syl}})
        mark = marks[li] if li < len(marks) else None
        if mark is not None and any(s["token"] >= mark for s in syl):
            cut = next(n for n, s in enumerate(syl) if s["token"] >= mark)          # the text's own pāda mark
        elif len(syl) == 2 * L:
            cut = L
        else:
            cut = min((s for s in starts if 0 < s < len(syl)), key=lambda s: (abs(s - L), s), default=L)
        regular = cut == L and len(syl) == 2 * L
        for s in syl:
            s["token"] += base
        for n, (a, b) in enumerate(((0, cut), (cut, len(syl)))):
            part = syl[a:b]
            padas.append({"n": len(padas), "line": li, "syllables": len(part),
                          "weights": "".join(s["weight"] for s in part), "text": " ".join(s["text"] for s in part),
                          "irregular": not regular, "_syl": part})
        syl_all += syl
        base += len(ln)
    if packet_spl and packet_spl != counted:
        gaps.append({"ref": None, "what": f"syllables counted per line {counted} differ from the packet's {packet_spl}"})
    # each token belongs to the pāda where its first syllable falls
    first_syl = {}
    for p in padas:
        for s in p["_syl"]:
            first_syl.setdefault(s["token"], p["n"])
    pada_of_tok = {}
    for t in range(len(toks)):
        pada_of_tok[t] = first_syl.get(t, pada_of_tok.get(t - 1, 0))
    for p in padas:
        p["words"] = [i for t in sorted(k for k, v in pada_of_tok.items() if v == p["n"]) for i in words_of_tok.get(t, [])]
    pada_of_word = {i: pada_of_tok.get(tok_of[i], 0) for i in tok_of}

    emphatic = []
    if words:
        emphatic.append({"ref": ref(loc, words[0]["i"]), "position": "verse_initial", "pada": pada_of_word[words[0]["i"]]})
        emphatic.append({"ref": ref(loc, words[-1]["i"]), "position": "verse_final", "pada": pada_of_word[words[-1]["i"]]})
    for p in padas[1:]:
        if p["words"]:
            emphatic.append({"ref": ref(loc, p["words"][0]), "position": "pada_initial", "pada": p["n"]})

    # sound
    allit, run = [], []
    for t in range(len(toks) + 1):
        ph = phonemes(toks[t]) if t < len(toks) else []
        first = ph[0][0] if ph and ph[0][1] == "C" else None
        if run and first == run[0][1]:
            run.append((t, first))
            continue
        if len(run) >= 2:
            allit.append({"sound": run[0][1], "tokens": [toks[x] for x, _ in run],
                          "refs": [ref(loc, i) for x, _ in run for i in words_of_tok.get(x, [])]})
        run = [(t, first)] if first else []
    rep_syl = []
    for p in padas:
        by = {}
        for s in p["_syl"]:
            by.setdefault(s["core"], set()).add(s["token"])
        for core, ts in by.items():
            if len(ts) >= 2:
                rep_syl.append({"syllable": core, "pada": p["n"],
                                "refs": [ref(loc, i) for t in sorted(ts) for i in words_of_tok.get(t, [])[:1]]})
    bigrams = {}
    for a, b in zip(syl_all, syl_all[1:]):
        if a["token"] == b["token"]:
            bigrams.setdefault((a["core"], b["core"]), set()).add(a["token"])
    rep_seq = [{"syllables": list(k), "refs": [ref(loc, i) for t in sorted(ts) for i in words_of_tok.get(t, [])[:1]]}
               for k, ts in bigrams.items() if len(ts) >= 2]

    # root echoes
    by_root = {}
    for w in words:
        roots, wg = word_roots(w)
        gaps += [{"ref": ref(loc, w["i"]), "what": g} for g in wg]
        for path, root, dp, how in roots:
            e = by_root.setdefault(root, {})
            rs = ref_str(ref(loc, w["i"], path))
            x = e.setdefault(rs, {"ref": ref(loc, w["i"], path), "dp": [], "how": []})
            if dp and dp not in x["dp"]:
                x["dp"].append(dp)
            if how not in x["how"]:
                x["how"].append(how)
    echoes = []
    for root, e in sorted(by_root.items()):
        if len({x["ref"]["i"] for x in e.values()}) < 2:
            continue
        dps = {d for x in e.values() for d in x["dp"]}
        echoes.append({"id": f"{loc}:{root}", "root": root, "refs": [x["ref"] for x in e.values()],
                       "entries": {k: x["dp"] for k, x in e.items()}, "basis": {k: x["how"] for k, x in e.items()},
                       "same_entry": len(dps) == 1 and all(x["dp"] for x in e.values())})
    for p in padas:
        del p["_syl"]
    return {"status": "partial" if gaps else "ok",
            "metre": {"name": name or None, "packet_syllables_per_line": packet_spl or None,
                      "counted_syllables_per_line": counted},
            "padas": padas, "emphatic": emphatic,
            "sound": {"alliteration": allit, "repeated_syllables": rep_syl, "repeated_sequences": rep_seq},
            "echoes": echoes, "gaps": gaps}


# ------------------------------------------------------------------ the English line
SLOT = re.compile(r"\{(\d+):([^{}]*)\}")
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")


def _cmu():
    import pronouncing
    return pronouncing.phones_for_word


def word_stress(word: str, pron) -> dict:
    w = word.replace("’", "'")
    parts = [x for x in w.split("-") if x]
    out = {"word": word}
    stresses = []
    for part in parts:
        ph = pron(part.lower())
        if not ph:
            out.update({"syllables": None, "stress": None, "unknown": True})
            return out
        pats = list(dict.fromkeys("".join(c for c in p if c.isdigit()) for p in ph))
        stresses.append(pats)
    main = "-".join(p[0] for p in stresses)
    out.update({"syllables": sum(len(p[0]) for p in stresses), "stress": main})
    alts = ["-".join(x) for x in _product([p for p in stresses])][1:]
    if alts:
        out["alternatives"] = sorted(set(alts) - {main})
    return out


def _product(lists):
    res = [[]]
    for xs in lists:
        res = [r + [x] for r in res for x in xs]
    return res


def english_facts(sanskrit: dict, rendering: dict | None, pron=None) -> dict | None:
    if not rendering or not rendering.get("slotted"):
        return None
    pron = pron or _cmu()
    pada_of = {i: p["n"] for p in sanskrit.get("padas") or [] for i in p["words"]}
    s = rendering["slotted"]
    segs, pos = [], 0
    for m in SLOT.finditer(s):
        if m.start() > pos and s[pos:m.start()].strip():
            segs.append({"i": None, "pada": None, "text": s[pos:m.start()].strip()})
        segs.append({"i": int(m.group(1)), "pada": pada_of.get(int(m.group(1))), "text": m.group(2)})
        pos = m.end()
    if s[pos:].strip():
        segs.append({"i": None, "pada": None, "text": s[pos:].strip()})
    words = []
    for g in segs:
        ws = [word_stress(w, pron) for w in WORD.findall(g["text"])]
        words += ws
        g["syllables"] = sum(w["syllables"] for w in ws) if ws and all(w["syllables"] is not None for w in ws) else None
        g["stress"] = " ".join(w["stress"] or "?" for w in ws)
        g["_w"] = ws
    english = [g["i"] for g in segs if g["i"] is not None]
    padas = []
    for p in sanskrit.get("padas") or []:
        mine = [g for g in segs if g["i"] is not None and g["pada"] == p["n"]]
        idx = [k for k, g in enumerate(segs) if g["i"] is not None and g["pada"] == p["n"]]
        slot_pos = [english.index(g["i"]) for g in mine]
        ws = [w for g in mine for w in g["_w"]]
        padas.append({"n": p["n"], "words": [g["i"] for g in mine], "text": " ".join(g["text"] for g in mine),
                      "syllables": sum(w["syllables"] or 0 for w in ws),
                      "syllables_known": all(w["syllables"] is not None for w in ws),
                      "stress": " | ".join(g["stress"] for g in mine),
                      "contiguous": bool(idx) and slot_pos == list(range(min(slot_pos), max(slot_pos) + 1))})
    sk = sorted(english)
    inv = sum(1 for a in range(len(english)) for b in range(a + 1, len(english)) if english[a] > english[b])
    seq = []
    for g in segs:
        if g["pada"] is not None and (not seq or seq[-1] != g["pada"]):
            seq.append(g["pada"])
    emph = []
    for e in sanskrit.get("emphatic") or []:
        i = e["ref"]["i"]
        if i not in english:
            emph.append({**e, "kept": False, "english_rank": None})
            continue
        r = english.index(i)
        if e["position"] == "verse_initial":
            kept = r == 0
        elif e["position"] == "verse_final":
            kept = r == len(english) - 1
        else:
            same = [x for x in english if pada_of.get(x) == e["pada"]]
            kept = bool(same) and same[0] == i
        emph.append({**e, "kept": kept, "english_rank": r})
    for g in segs:
        del g["_w"]
    return {"words": words, "segments": segs, "padas": padas,
            "unknown_words": sorted({w["word"] for w in words if w.get("unknown")}),
            "order": {"sanskrit": sk, "english": english, "inversions": inv,
                      "pairs": len(english) * (len(english) - 1) // 2, "pada_sequence": seq, "emphatic": emph}}


# ------------------------------------------------------------------ loading
def load(locus: str) -> tuple[dict, dict | None]:
    rec = json.loads((GRAMMAR / f"{locus}.json").read_text(encoding="utf-8"))
    p = PACKETS / f"{locus}.json"
    meter = json.loads(p.read_text(encoding="utf-8")).get("meter") if p.exists() else None
    return rec, meter


if __name__ == "__main__":
    import sys
    r, m = load(sys.argv[1])
    print(json.dumps(verse_facts(r, m), ensure_ascii=False, indent=1))
