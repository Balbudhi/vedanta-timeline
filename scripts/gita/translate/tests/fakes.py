"""A fake source layer, fake English dictionary and a scripted fake model for the passage-loop tests.

The fake verse is 7.1, cut to six words (expected values are written from DESIGN v2 and the owner rows, not from
the code's output):
  0 mayi (asmad, closed class)     1 āsaktamanāḥ (members āsakta, manas: owner row manas.faculty, preserve)
  2 pārtha                          3 yogam (yoga: owner row yoga.system, preserve; root yuj 04.0074)
  4 yuñjan (śatṛ of yuj 07.0007; a grammatical fork with options 7.1#4:0 / 7.1#4:1)     5 śṛṇu (śru)
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import contracts as K  # noqa: E402
import session as SS  # noqa: E402
import state as S  # noqa: E402

SENTINEL = "SENTINEL-WITNESS-TEXT"
POLICY = {"terms": {
    "manas": {"match": "(^|-)(manas|mano|manaḥ|mana$|mana-|manā)",
              "senses": {"faculty": {"policy": "preserve", "iast": "manas", "forbidden_english": ["mind", "heart"]}}},
    "yoga": {"match": "(^|-)yog(a|e|ena|am|aḥ|asya)\\b|yoga",
             "senses": {"system": {"policy": "preserve", "iast": "yoga", "forbidden_english": ["union", "discipline"]}}}}}


def ref(i, *path, locus="7.1"):
    return K.word_ref(locus, i, path)


def word(i, pada, stem, kind, root=None, krt=None, members=(), locus="7.1"):
    w = {"ref": ref(i, locus=locus), "form": pada, "pada": pada, "stem": stem, "kind": kind, "krt": krt,
         "root": root, "grammar_line": f"{pada}: {stem} {kind}",
         "members": [{"ref": ref(i, k, locus=locus), "stem": m, "kind": "subanta"} for k, m in enumerate(members)]}
    return SS.finish_word(w)


def verse_71():
    yuj4 = {"dp": "04.0074", "root": "yuj", "upasargas": [], "sanadi": []}
    yuj7 = {"dp": "07.0007", "root": "yuj", "upasargas": [], "sanadi": []}
    sru = {"dp": "01.1092", "root": "śru", "upasargas": [], "sanadi": []}
    words = [word(0, "mayi", "asmad", "subanta"),
             word(1, "āsaktamanāḥ", "āsaktamanas", "samasa", members=("āsakta", "manas")),
             word(2, "pārtha", "pārtha", "subanta"),
             word(3, "yogam", "yoga", "krdanta", root=yuj4, krt="gha"),
             word(4, "yuñjan", "yuñjat", "krdanta", root=yuj7, krt="śatṛ"),
             word(5, "śṛṇu", None, "tinanta", root=sru)]
    forks = [{"fork_id": "7.1#4", "ref": ref(4), "why_open": "3.2.126: lakṣaṇa or hetu",
              "options": [{"option_id": "7.1#4:0", "reading": "while yoking"}, {"option_id": "7.1#4:1", "reading": "by yoking"}]}]
    return {"locus": "7.1", "text": "mayy āsaktamanāḥ pārtha yogaṃ yuñjan … śṛṇu", "words": words, "forks": forks,
            "form_facts": SS.form_facts("7.1", "", words)}


class FakeProvider:
    def __init__(self, lexical_note="kośa: āsakta 'attached'", usage_chars=0, grammar_chars=0, witness_text=SENTINEL):
        self.lexical_note, self.usage_chars, self.grammar_chars, self.witness_text = \
            lexical_note, usage_chars, grammar_chars, witness_text
        self.calls = []

    def prepare(self, loci):
        self.calls.append(("prepare", tuple(loci)))
        v = verse_71()
        if self.grammar_chars:
            v["words"][1]["grammar_line"] += "x" * self.grammar_chars
        layers = {"grammar": [{"locus": "7.1", "id": "gram:7.1",
                               "evidence": [{"id": f"gram:7.1#{i}", "work": "grammar", "locator": f"7.1#{i}",
                                             "text": "…"} for i in range(6)]}],
                  "morphemes": [{"locus": "7.1", "ref": ref(4), "id": "morph:7.1#4", "root": {"artha": "yoge"}}],
                  "lexical": [{"locus": "7.1", "ref": ref(1), "id": "lex:7.1#1", "lemma": "āsaktamanas",
                               "record": {"senses": self.lexical_note}},
                              {"locus": "7.1", "ref": ref(3), "id": "lex:7.1#3", "lemma": "yoga", "record": {"senses": "…"}}],
                  "usage": [{"locus": "7.1", "ref": ref(3), "id": "use:7.1#3", "lemma": "yoga", "flagged": False,
                             "sheet": "u" * self.usage_chars, "summary": "yoga: 120 epic verses"}]}
        return {"verses": [v], "layers": layers}

    def more_usage(self, refs):
        return [{"locus": r["locus"], "ref": r, "id": f"use+:{K.ref_str(K.ref_key(r))}", "sheet": "more"} for r in refs]

    def witnesses(self, loci, prepared):
        return {"items": [{"id": "w:7.1#4:construal0", "ref": ref(4), "kind": "construal",
                           "content": f"{self.witness_text} Śaṅkara: yuñjan = by yoking"},
                          {"id": "w:7.1#2:synonyms0", "ref": ref(2), "kind": "synonyms",
                           "content": f"{self.witness_text} pārtha = pṛthāputra"}]}

    # english_facts
    WORDS = {"fastened": "verb", "son": "noun", "yoking": "verb", "hear": "verb", "attached": "verb", "mind": "noun",
             "practising": "verb", "child": "noun"}

    def dictionary_record(self, w, pos=None, form=None):
        """english_facts' shape: senses {entry_id: ["n [tags] text"]}, capped at two senses (a third exists)."""
        self.calls.append(("dictionary", w))
        if w.lower() not in self.WORDS:
            return {"status": "empty", "word": w}
        p = self.WORDS[w.lower()]
        return {"status": "ok", "word": w, "lemma": w.lower(),
                "senses": {f"wiktionary:{w.lower()}/{p}": [f"1 {w}: first sense", f"2 [archaic] {w}: second sense"]},
                "more": {f"wiktionary:{w.lower()}/{p}": 1}}

    def resolve_sense(self, sid):
        m = re.match(r"^wiktionary:(\w+)/(\w+)#(\d+)$", sid or "")
        if not m or self.WORDS.get(m.group(1)) != m.group(2) or not 1 <= int(m.group(3)) <= 3:
            return None
        n = int(m.group(3))
        return {"id": sid, "pos": m.group(2), "headword": m.group(1), "tags": "archaic" if n == 2 else "",
                "text": f"{m.group(1)}: sense {n}"}

    def root_family(self, r, pos=None, form=None):
        self.calls.append(("family", r))
        if r in ("yuj", "07.0007", "04.0074"):
            return {"status": "ok", "bridge": "found", "members": ["yoking [verb present_participle] of yoke",
                                                                   "joining [verb present_participle] of join"]}
        return {"status": "empty", "bridge": "no_mapping"}

    def formation_record(self, form, parts):
        return {"status": "attested" if form == "unbewildered" else "unattested", "form": form}

    def phrase_record(self, text):
        return {"status": "unknown", "text": text}


class FakeProviderAL(FakeProvider):
    """With english_facts.answer_lookups' shape: {status, records {"w|pos|form"}, families, by_ref, chars}."""
    def __init__(self, **kw):
        super().__init__(**kw)
        self.al_calls = []

    def answer_lookups(self, requests, total_chars):
        self.al_calls.append(requests)
        out = {"status": "ok", "records": {}, "families": {}, "formations": {}, "phrases": {}, "by_ref": {}}
        for r in requests:
            ef = r.get("english_form") or {}
            e = {}
            for w in r["candidates"]:
                k = f"{w}|{ef.get('pos') or ''}|{ef.get('form') or ''}"
                out["records"][k] = self.dictionary_record(w, ef.get("pos"), ef.get("form"))
                e.setdefault("candidates", []).append(k)
            if r.get("root"):
                k = f"{r['root']}|{ef.get('pos') or ''}|{ef.get('form') or ''}"
                out["families"][k] = self.root_family(r["root"])
                e["family"] = k
            out["by_ref"][r["ref"]] = e
        out["chars"] = len(json.dumps(out, ensure_ascii=False))
        return out


# ------------------------------------------------------------------ the scripted model
def material(prompt: str) -> dict:
    a = prompt.index("MATERIAL:\n") + len("MATERIAL:\n")
    b = prompt.index("\n\nReturn only one JSON object", a)
    return json.loads(prompt[a:b])


def envelope_of(prompt: str) -> tuple[str, str, str]:
    st = re.findall(r'"stage": ?"(\w+)"', prompt)[-1]
    pid = re.findall(r'"passage_id": ?"([^"]+)"', prompt)[-1]
    sha = re.findall(r'"input_sha256": ?"([0-9a-f]{64})"', prompt)[-1]
    return st, pid, sha


def wrap(prompt: str, payload: dict) -> str:
    st, pid, sha = envelope_of(prompt)
    return json.dumps({"schema_version": K.SCHEMA_VERSION, "stage": st, "passage_id": pid, "input_sha256": sha,
                       "payload": payload}, ensure_ascii=False)


def decision(i, english, span, how="translate", sense=None, senses=("s1",), cands=(), path=()):
    return {"ref": ref(i, *path), "senses": list(senses), "span": span, "how": how, "english": english, "pos": "verb",
            "sense_cited": sense, "candidates_checked": list(cands), "why": "w"}


def good_verse(reading_ids=("7.1#4:0", "7.1#4:1"), mind_in=None):
    one = "with manas fastened" if mind_in != 1 else "with mind fastened"
    five = "hear" if mind_in != 5 else "hear with mind"
    line = f"On me, {one}, son of Pṛthā, yoking yoga, {five}."
    slotted = f"{{0:On me}}, {{1:{one}}}, {{2:son of Pṛthā}}, {{4:yoking}} {{3:yoga}}, {{5:{five}}}."
    return {"locus": "7.1", "primary": {"line": line, "slotted": slotted, "reading_ids": list(reading_ids)},
            "second": None,
            "decisions": [decision(1, "fastened", one, sense="wiktionary:fastened/verb#1"),
                          decision(2, "son", "son of Pṛthā", sense="wiktionary:son/noun#1"),
                          decision(3, "yoga", "yoga", how="keep", senses=("system",)),
                          decision(4, "yoking", "yoking", sense="wiktionary:yoking/verb#2"),
                          decision(5, "hear", five, sense="wiktionary:hear/verb#1")]}


M1_GOOD = {"verses": [{"locus": "7.1", "construal": "Hear, Pārtha, how you will know me.", "relations": []}],
           "forks": [{"fork_id": "7.1#4", "chosen_option_ids": ["7.1#4:0", "7.1#4:1"], "warrant": "both hold",
                      "evidence_ids": ["gram:7.1#4"]}],
           "words": [{"ref": ref(i), "active_senses": [{"sense_id": "system" if i == 3 else "s1", "text": "t",
                                                        "evidence_ids": ["lex:7.1#1" if i == 1 else "gram:7.1#%d" % i]}],
                      "root_image": None, "names_by": None, "rich": False} for i in (1, 2, 3, 4, 5)],
           "open": []}

M2A_GOOD = {"words": [{"ref": ref(i), "senses": ["s1"], "english_form": {"pos": "verb", "form": f},
                       "root_image": None, "register": "plain", "candidates": [c], "formations": [], "phrases": []}
                      for i, c, f in ((1, "fastened", "past participle"), (2, "son", "noun"),
                                      (4, "yoking", "present participle"), (5, "hear", "imperative"))]}


class Script:
    """Answers per stage; each entry is a payload, a callable(prompt) -> payload or raw str, or a list consumed in
    order. Defaults give a passage that commits with one missing reading (M2-D) and one accepted review edit."""

    def __init__(self, **over):
        self.over = over
        self.log = []                      # (call_id, stage, thread_in, prompt)
        self.n = 0

    def settings(self):
        return {"provider": "fake"}

    def default(self, stage, prompt):
        if stage == "M1":
            return copy.deepcopy(M1_GOOD)
        if stage == "M2A":
            return copy.deepcopy(M2A_GOOD)
        if stage in ("M2B", "M2C"):
            p = {"verses": [good_verse()]}
            if stage == "M2C":
                ids = re.findall(r'"id": ?"([EF]\d+)"', prompt.split("HARD ERRORS:")[1].split("LINE")[0] if "HARD ERRORS:" in prompt else "")
                p["answers"] = [{"id": i, "disposition": "changed", "why": "fixed"} for i in dict.fromkeys(ids)]
            return p
        if stage == "M4":
            return {"readings": [
                {"id": "r1", "ref": ref(4), "fork_id": "7.1#4", "option_ids": ["7.1#4:1"], "status": "held",
                 "reading": "yuñjan as the hetu of 3.2.126: by yoking", "evidence_ids": ["7.1#4:1"],
                 "witness_ids": ["w:7.1#4:construal0"], "validity_basis": "3.2.126 hetu"},
                {"id": "r2", "ref": ref(2), "fork_id": None, "option_ids": None, "status": "missing_valid",
                 "reading": "pārtha: the son of Pṛthā (the taddhita of descent)", "evidence_ids": ["gram:7.1#2"],
                 "witness_ids": ["w:7.1#2:synonyms0"], "validity_basis": "the name's derivation"}]}
        if stage == "M2D":
            return {"verses": [good_verse(("7.1#4:0", "7.1#4:1", "r2"))],
                    "placements": [{"reading_id": "r2", "placed": "primary", "why": "son of Pṛthā holds it"}]}
        if stage == "M5R":
            m = material(prompt)
            line = m["lines"][0]
            d4 = next(d for d in line["decisions"] if d["ref"]["i"] == 4)
            new = dict(d4, why="the śatṛ of 3.2.126 kept as -ing")
            return {"findings": [{"id": "f1", "severity": "S2", "rule_id": "R10", "ref": ref(4), "says": "reason",
                                  "evidence_ids": ["wiktionary:yoking/verb#2"],
                                  "edit": {"id": "e1", "locus": "7.1", "base_sha256": line["base_sha256"],
                                           "old": {"decisions": [d4]}, "new": {"decisions": [new]},
                                           "reason_ids": ["f1"]}}],
                    "scores": [{"locus": "7.1", "fidelity": 5, "english": 4}]}
        if stage == "M5V":
            return {"decisions": [{"finding_id": "f1", "accepted": True, "why": "yes"}]}
        raise KeyError(stage)

    def answer(self, call_id, stage, prompt):
        o = self.over.get(call_id, self.over.get(stage))
        if isinstance(o, list):
            o = o.pop(0) if o else None
        if o is None:
            p = self.default(stage, prompt)
        elif callable(o):
            p = o(prompt)
        else:
            p = copy.deepcopy(o)
        if isinstance(p, Exception):
            raise p
        return p if isinstance(p, str) else wrap(prompt, p)

    def call(self, prompt, thread, meta):
        self.n += 1
        stage = envelope_of(prompt)[0]
        self.log.append((meta["call_id"], stage, thread, prompt))
        raw = self.answer(meta["call_id"], stage, prompt)
        return S.Reply(raw, thread or f"T{self.n}", {"input_tokens": 10, "output_tokens": 2}, 1.5)


class Refuse:
    """A model that must not be called (resume tests)."""
    def settings(self):
        return {"provider": "fake"}

    def call(self, prompt, thread, meta):
        raise AssertionError(f"unexpected model call {meta['call_id']}")
