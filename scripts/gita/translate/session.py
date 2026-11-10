#!/usr/bin/env python3
"""The staged session (docs/GITA_RULEBOOK.md W1; docs/GITA_PIPELINE_SPEC.md §4): one passage, one model
conversation, six stages. Code shows each stage's material only after the model has committed the previous
stage's answer, so later sources (above all the commentaries) cannot bias earlier understanding.

    python3 session.py RUN 7.1 7.2 [--dry]      run (or, with --dry, only assemble and save) every stage's prompt

Specification
-------------
run_passage(loci, run, provider, call=codex_call) -> dict
  Input: consecutive loci (one passage), a run name, a RecordProvider (the source layer), a call function.
  For stage k = 1..6: prompt_k = rules_k (verbatim from the rulebook; stage 1 also gets §0) + material_k
  (from the provider and the earlier commitments) + the stage's JSON contract. The answer is parsed,
  validated against the contract and saved before stage k+1 is built. Stage 1 starts a conversation;
  stages 2-6 resume it.
  Output: {"loci", "stages": [{"stage", "prompt_chars", "answer", "errors", "usage", "seconds"}],
           "commentary_changes": [...]} saved to internal/gita_pipeline/run/RUN/session/<first>-<last>/.
  Invariants: no stage's prompt contains material of a later stage (commentary text appears only in stage 6);
  every commitment is on disk before the next prompt is built; stage-6 lines may differ from stage-5 lines
  only where a reading was marked "added" (W2) - other changes are reported as faults.
  Failure: an unparsable or invalid answer gets one correction turn in the same conversation; if it is still
  invalid the passage stops at that stage with the errors recorded (no silent continuation).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RULEBOOK = ROOT / "docs/GITA_RULEBOOK.md"
RUNS = ROOT / "internal/gita_pipeline/run"
MODEL = os.environ.get("GITA_MODEL", "gpt-6-astra")
EFFORT = os.environ.get("GITA_EFFORT", "high")
CODEX_HOME = os.environ.get("GITA_CODEX_HOME", str(Path.home() / ".codex-gita"))

# rulebook rules per stage (rule ids are the bold prefixes in the rulebook)
STAGE_RULES = {
    1: ["U1", "U2", "U9", "R11"],
    2: ["U3"],
    3: ["U4", "U6", "U7", "U10"],
    4: ["U5"],
    5: ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11",
        "L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8", "L9", "L10"],
    6: ["U8", "U9"],
}
STAGE_NAMES = {1: "text and grammar", 2: "morpheme meanings", 3: "lexical texts", 4: "usage",
               5: "English and the line", 6: "commentaries as witnesses"}

CONTRACTS = {
    1: ('{"verses":[{"locus":"","construal":"<who does what to whom, in plain words>",'
        '"words":[{"i":0,"form":"","accept":true,"challenge":null,"role":"<relation to its head>"}],'
        '"forks":[{"words":[0],"readings":["",""],"warrant":""}]}]}', ["verses"]),
    2: ('{"words":[{"locus":"","i":0,"from_parts":"<what the word says, built from root and affixes>",'
        '"image":null}]}', ["words"]),
    3: ('{"words":[{"locus":"","i":0,"admitted":[{"sense":"","source":""}],"active":[{"sense":"","source":""}],'
        '"english_can_carry_all":true,"study":"<what the word is, in plain words>","needs_usage":false,'
        '"senses_for_english":[{"words":"<2-6 plain English words>","pos":"noun|verb|adjective|adverb|participle","heads":[""],"known":[""]}]}]}',
        ["words"]),
    4: ('{"words":[{"locus":"","i":0,"settled":[""],"usage_basis":""}]}', ["words"]),
    5: ('{"verses":[{"locus":"","line":"<one line>","slotted":"<{0:english} {1:english} ...>",'
        '"second":null,'
        '"decisions":[{"lemma":"","rendering":"","kind":"translate|formation|keep","carries":[""],'
        '"loses":[""],"why":""}]}]}  (second, only for a construal fork the line cannot hold: '
        '{"line":"","slotted":"","fork":"<which fork>"})', ["verses"]),
    6: ('{"verses":[{"locus":"","readings":[{"unit":"","reading":"","who":[""],'
        '"status":"held|added|doctrinal","basis":"","how":"in the line|second line|-"}],"line":"<one line>",'
        '"slotted":"","second":null}]}', ["verses"]),
}


# ------------------------------------------------------------------ rulebook
def rulebook_rules(ids: list[str], text: str | None = None) -> str:
    """The rulebook's rules with these ids, verbatim, in rulebook order. A rule is the bullet that starts
    `**ID.` (optionally as a bullet) and runs to the next rule bullet or heading. Raises KeyError for an id the rulebook lacks."""
    text = text if text is not None else RULEBOOK.read_text(encoding="utf-8")
    rules = {}
    for m in re.finditer(r"^(?:- )?\*\*([URLCWJ]\d+)\.(.*?)(?=^(?:- )?\*\*[URLCWJ]\d+\.|^#{1,3} |\Z)", text, re.S | re.M):
        rules[m.group(1)] = ("**" + m.group(1) + "." + m.group(2)).rstrip()
    missing = [i for i in ids if i not in rules]
    if missing:
        raise KeyError(f"rulebook has no rule {missing}")
    order = list(rules)
    return "\n".join(rules[i] for i in sorted(ids, key=order.index))


WORD_READING = re.compile(r"Aditi|ādity|Abhinav")   # a reading of a particular word: stage 6, not the position


def rulebook_position(text: str | None = None, witnesses: bool = True) -> str:
    """Rulebook §0. With witnesses=False (stages 1-5), the bullets that report a commentator's reading are
    left out, with any lines that continue them, so no commentary reaches the model before stage 6 (U1)."""
    text = text if text is not None else RULEBOOK.read_text(encoding="utf-8")
    a = text.index("## 0.")
    b = text.index("## 1.")
    sec = text[a:b].strip()
    if witnesses:
        return sec
    out, skip = [], False
    for line in sec.split("\n"):
        if line.lstrip().startswith("- "):
            skip = bool(WITNESS.search(line) or WORD_READING.search(line))
        elif not line.startswith(" "):
            skip = False
        if not skip and not WITNESS.search(line) and not WORD_READING.search(line):
            out.append(line)
    return "\n".join(out)


# ------------------------------------------------------------------ records
class RecordProvider:
    """The source layer seen by the session (scripts/gita/sources/*). Each method returns JSON-serialisable
    records for one stage; none of stages 1-5 may return commentary text."""

    def __init__(self):
        self.g, self.lx, self.us, self.cm, self.en = (load_source(n) for n in
                                                      ("grammar", "lexical", "usage", "commentary", "english"))
        self.library = Library()

    def stage1(self, loci):
        verses = [self.g.verse_grammar(l) for l in loci]
        lemmas = {st for v in verses for w in v["words"] for st, _ in readings(w)}
        return {"verses": [stage1_view(v) for v in verses], "library": self.library.rows(lemmas),
                "chapter_so_far": chapter_context(loci)}

    def stage2(self, loci, s1):
        out, seen = [], set()
        for l in loci:
            for w in self.g.verse_grammar(l)["words"]:
                for _, root in readings(w):
                    if root and root.get("dp") and (root["dp"], tuple(root.get("upasargas") or ())) not in seen:
                        seen.add((root["dp"], tuple(root.get("upasargas") or ())))
                        out.append({"locus": l, "i": w["i"], "root": self.lx.root_record(root["dp"], root.get("upasargas") or ()),
                                    "affixes": (w.get("decode") or {}).get("affix_meanings")})
        return {"words": out}

    def stage3(self, loci, s1):
        out, seen = [], set()
        for l in loci:
            for w in self.g.verse_grammar(l)["words"]:
                for st, _ in readings(w):
                    if st and st not in seen and not self.library.has(st):
                        seen.add(st)
                        mem = compound_members(self.lx, w, st)
                        out.append({"locus": l, "i": w["i"], "lemma": st, "members": mem,
                                    "record": self.lx.lexical_record(st, members=mem or None)})
        return {"words": out}

    def stage4(self, loci, s3):
        want = {(x["locus"], x["i"]) for x in (s3 or {}).get("words", []) if x.get("needs_usage")}
        out = []
        for l in loci:
            for w in self.g.verse_grammar(l)["words"]:
                if (l, w["i"]) in want:
                    for st, _ in readings(w):
                        if st:
                            out.append({"locus": l, "i": w["i"], "lemma": st, "sheet": cached_usage(self.us, st)})
        return {"words": out, "parallels": {l: self.us.gita_parallels(l) for l in loci}}

    def stage5(self, loci, s3):
        """English options for every sense stage 3 asked English for (english.options contract: locus C.V#i,
        lemma, description, senses with an open-class pos), and the verse's root echoes. A request the
        English layer rejects is recorded with its reason, never dropped silently."""
        words = {(l, w["i"]): w for l in loci for w in self.g.verse_grammar(l)["words"]}
        opts, refused = [], []
        for x in (s3 or {}).get("words", []):
            w = words.get((x.get("locus"), x.get("i")))
            if not w:
                continue
            st, root = (readings(w) or [(None, None)])[0]
            lemma = st or (root or {}).get("dhatu") or w.get("pada") or w.get("form")
            for sn in x.get("senses_for_english") or []:
                pos = open_pos(sn.get("pos"))
                if pos is None:
                    refused.append({"locus": x["locus"], "i": x["i"], "why": f"closed class ({sn.get('pos')}): no English word to find"})
                    continue
                req = {"locus": f"{x['locus']}#{x['i']}", "lemma": lemma, "form": w.get("pada") or w.get("form"),
                       "description": sn.get("words") or "", "senses": [{"words": sn.get("words") or "", "pos": pos}],
                       "remembered": [r for r in (sn.get("known") or []) if r][:8]}
                if root and plain_root(root):
                    req["root"] = plain_root(root)
                try:
                    opts.append({"locus": x["locus"], "i": x["i"], "options": self.en.options(req)})
                except ValueError as e:
                    refused.append({"locus": x["locus"], "i": x["i"], "request": req, "why": str(e)})
        echoes = {}
        for l in loci:
            vw = [{"i": w["i"], "form": w.get("pada") or w.get("form"), "roots": [plain_root(r) for _, r in readings(w) if r and plain_root(r)]}
                  for w in self.g.verse_grammar(l)["words"]]
            vw = [x for x in vw if x["roots"] and x["form"]]
            try:
                echoes[l] = self.en.root_echoes(vw) if vw else []
            except ValueError as e:
                echoes[l] = {"error": str(e)}
        return {"options": opts, "refused": refused, "root_echoes": echoes}

    def stage6(self, loci):
        lemmas = {st for l in loci for w in self.g.verse_grammar(l)["words"] for st, _ in readings(w) if st}
        return {"witnesses": {l: self.cm.verse_witnesses(l) for l in loci},
                "sri_aurobindo": aurobindo_readings(lemmas)}


WITNESS = re.compile(r"(?i)commentat|gita/gita|gloss|śaṅkara|rāmānuja|madhva|madhusūdan|madhusudan|śrīdhara|sridhara|"
                     r"abhinav|jayat[iī]rth|deśika|desika|vallabh|nīlakaṇṭh|neelkanth|dhanpati|dhanapati|ānandagiri|anandgiri|"
                     r"puruṣottam|purushottam|viśvanāth|baladev|bhāskara")


def _analysis_view(a: dict | None) -> dict | None:
    if not isinstance(a, dict):
        return None
    r = a.get("root") if isinstance(a.get("root"), dict) else None
    keep = {k: a.get(k) for k in ("kind", "stem", "vibhakti", "vacana", "linga", "linga_options", "lakara", "purusha",
                                  "voice", "prayoga", "krt", "taddhita", "members", "avyaya") if a.get(k) not in (None, [], False)}
    if r:
        keep["root"] = {k: r.get(k) for k in ("dhatu", "gana_name", "dp", "artha", "upasargas", "sanadi") if r.get(k)}
    return keep


def stage1_view(v: dict) -> dict:
    """The grammar record as stage 1 shows it: the split, each word's checked analysis or its fork options with
    grammatical warrants, and the decode as (sūtra, text) pairs with the affix-meaning sūtras. No commentator
    and no gloss appears (rulebook U1, W1): warrants that rest on the commentaries are left out here and come
    back at stage 6 as readings."""
    words = []
    for w in v["words"]:
        d = w.get("decode") or {}
        item = {"i": w["i"], "form": w.get("form"), "pada": w.get("pada"), "status": w.get("status")}
        if w.get("analysis"):
            item["analysis"] = _analysis_view(w["analysis"])
        forks = []
        for o in w.get("forks") or []:
            if not isinstance(o, dict):
                continue
            warrant = o.get("warrant") or ""
            forks.append({"reading": o.get("reading"), "analysis": _analysis_view(o.get("analysis")),
                          "warrant": "admitted by the grammar" if WITNESS.search(warrant) else warrant})
        if forks:
            item["options"] = forks
        steps = [{"sutra": x.get("sutra"), "text": x.get("text"), "result": x.get("result")} for x in d.get("steps") or []]
        if steps:
            item["derivation"] = steps
        means = [{k: x.get(k) for k in ("affix", "sutra", "text") if x.get(k)} for x in d.get("affix_meanings") or []]
        if means:
            item["affix_meanings"] = means
        words.append(item)
    return {"locus": v["locus"], "text": v.get("text"), "split": [w.get("pada") for w in v["words"]], "words": words}


def open_pos(pos: str | None) -> str | None:
    """The model's part-of-speech wording mapped to english.options' open classes; None for a closed class."""
    t = (pos or "").lower()
    for keys, cls in ((("particip",), "participle"), (("adverb",), "adverb"),
                      (("adjectiv", "possessive", "attributive", "gerundive"), "adjective"), (("verb",), "verb"),
                      (("noun", "vocative", "name", "substantive", "compound"), "noun")):
        if any(k in t for k in keys):
            return cls
    return None


def plain_root(r: dict) -> str | None:
    """The root in plain IAST (jñā, yuj), without the Dhātupāṭha's markers (yujam̐, yujim̐r, yatīm̐, śiṣḷ~): the
    record's plain `root` when it has one, else the marked form with nasal and it-markers removed."""
    if r.get("root") and not re.search(r"[~̐ँ]", r["root"]):
        return r["root"]
    x = re.sub(r"[~̐ँ]", "", r.get("dhatu") or r.get("root") or "")
    x = re.sub(r"(imr|ir|īm|im|am|um|ḷ|ī)$", "", x)
    return x or None


def compound_members(lx, w: dict, stem: str) -> list[str]:
    """The members of a compound word: the grammar record's members, else the lexical layer's split; members of
    one or two letters (sa-, vi-, a-) are prefixes or particles whose records are noise, and are left out."""
    a = w.get("analysis") if isinstance(w.get("analysis"), dict) else {}
    mem = list(a.get("members") or []) or list(lx.split_compound(stem) or [])
    return [m for m in mem if len(m) > 2 and m != stem]


def readings(w: dict) -> list[tuple[str | None, dict | None]]:
    """(stem, root) of a grammar-record word: its checked analysis, or every fork option's analysis."""
    cands = [w.get("analysis")] if w.get("analysis") else [o.get("analysis") for o in w.get("forks") or [] if isinstance(o, dict)]
    out = []
    for a in cands:
        if isinstance(a, dict):
            r = a.get("root") if isinstance(a.get("root"), dict) else None
            if (a.get("stem"), (r or {}).get("dp")) not in [(x, (y or {}).get("dp")) for x, y in out]:
                out.append((a.get("stem"), r))
    return out


def load_source(name: str):
    """A module of scripts/gita/sources under a private name (sources_<name>), so it cannot shadow or be shadowed
    by a same-named module elsewhere on the path (translate/english.py, prakriya's grammar.py)."""
    import importlib.util
    key = f"sources_{name}"
    if key in sys.modules:
        return sys.modules[key]
    src = HERE.parent / "sources"
    if str(src) not in sys.path:
        sys.path.append(str(src))          # after translate/: plain `import english` keeps meaning translate/english.py
    spec = importlib.util.spec_from_file_location(key, src / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def cached_usage(us, lemma: str) -> dict:
    """The usage sheet built by usage.py build-sheets (internal/gita_pipeline/sources/usage/sheets/), so the
    session needs no Vidyut at query time; a live query only when no sheet was built."""
    f = ROOT / "internal/gita_pipeline/sources/usage/sheets" / f"{us._slug(lemma)}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    try:
        return us.usage_sheet(lemma)
    except Exception as e:                                   # recorded, not hidden
        return {"lemma": lemma, "missing": f"no usage sheet built and no live query: {e}"}


AUROBINDO = ROOT / "internal/gita_pipeline/sources/aurobindo/term_index.json"


def aurobindo_readings(lemmas) -> dict:
    """Sri Aurobindo's readings of these terms (survey/aurobindo term index: work, file:line locus, quote of at most
    40 words, reading): an attributed witness, shown with the commentaries at stage 6 and in the word studies."""
    if not AUROBINDO.exists():
        return {}
    idx = json.loads(AUROBINDO.read_text(encoding="utf-8"))
    return {l: idx[l] for l in lemmas if l in idx}


class Library:
    """Decisions with precedents: owner rows (data/glossary/term_policy.json), seed rows, provisional rows
    (internal/gita_pipeline/library/library.json)."""

    def __init__(self):
        import pipeline as P  # term_rows reads term_policy + seeds
        self._rows = P.term_rows
        p = ROOT / "internal/gita_pipeline/library/library.json"
        self.provisional = json.loads(p.read_text()) if p.exists() else {}

    def has(self, lemma: str) -> bool:
        return bool(self._rows(lemma) or self.provisional.get(lemma))

    def rows(self, lemmas) -> dict:
        return {l: (self._rows(l) or []) + (self.provisional.get(l) or []) for l in lemmas if l and self.has(l)}


def chapter_context(loci: list[str]) -> dict:
    """The Sanskrit of the chapter so far and our English for it (from the library of lines, when present)."""
    import compile as C
    ch, v = loci[0].split(".")
    prev = [f"{ch}.{i}" for i in range(1, int(v))]
    lines_p = ROOT / "internal/gita_pipeline/library/lines.json"
    lines = json.loads(lines_p.read_text()) if lines_p.exists() else {}
    return {"sanskrit": {l: C.verse_packet(l)["iast"] for l in prev}, "english": {l: lines[l] for l in prev if l in lines}}


# ------------------------------------------------------------------ model calls
def codex_call(prompt: str, thread: str | None, workdir: Path) -> tuple[str, str | None, dict, float]:
    """One turn: a new conversation (thread None) or a resumed one. Returns (raw answer, thread id, usage, s)."""
    t = time.time()
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "out.txt"
        if thread is None:
            cmd = ["codex", "exec", "--skip-git-repo-check", "-s", "read-only", "-C", str(workdir), "-m", MODEL,
                   "-c", f"model_reasoning_effort={EFFORT}", "-c", "project_doc_max_bytes=0", "--json", "-o", str(out), prompt]
        else:
            cmd = ["codex", "exec", "resume", thread, "--skip-git-repo-check", "-m", MODEL,
                   "-c", f"model_reasoning_effort={EFFORT}", "--json", "-o", str(out), prompt]
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           env={**os.environ, "CODEX_HOME": CODEX_HOME}, timeout=3600)
        raw = out.read_text(encoding="utf-8") if out.exists() else ""
    tid = thread
    usage = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0}
    for line in r.stdout.splitlines():
        try:
            j = json.loads(line)
        except json.JSONDecodeError:
            continue
        if j.get("type") == "thread.started":
            tid = j.get("thread_id") or tid
        if j.get("type") == "turn.completed":
            for k in usage:
                usage[k] += (j.get("usage") or {}).get(k, 0)
    if not raw:
        usage["error"] = f"codex exit {r.returncode}: {r.stderr[-300:]}"
    return raw, tid, usage, round(time.time() - t, 1)


def parse_answer(raw: str, stage: int) -> tuple[dict | None, list[str]]:
    """The answer's JSON object and its contract errors (top-level keys present and lists)."""
    m = re.search(r"\{.*\}", raw or "", re.S)
    if not m:
        return None, ["no JSON object in the answer"]
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        return None, [f"invalid JSON: {e}"]
    errs = [f"missing or non-list key {k!r}" for k in CONTRACTS[stage][1] if not isinstance(d.get(k), list)]
    return d, errs


def parse_answer_keys(raw: str, keys: list[str]) -> tuple[dict | None, list[str]]:
    m = re.search(r"\{.*\}", raw or "", re.S)
    if not m:
        return None, ["no JSON object in the answer"]
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        return None, [f"invalid JSON: {e}"]
    return d, [f"missing or non-list key {k!r}" for k in keys if not isinstance(d.get(k), list)]


DIGEST_FIELDS = {1: ("verses", ("locus", "construal", "words", "forks")),
                 2: ("words", ("locus", "i", "from_parts", "image")),
                 3: ("words", ("locus", "i", "active", "english_can_carry_all", "study")),
                 4: ("words", ("locus", "i", "settled")),
                 5: ("verses", ("locus", "line", "slotted", "second", "decisions"))}


def digest(ans: dict, upto: int) -> dict:
    """What the model committed at stages 1..upto, reduced to the fields later stages build on. Each stage is a
    fresh call: the earlier stages' material is not sent again, only these commitments (rulebook W1)."""
    out = {}
    for k in range(1, upto + 1):
        if k in ans and k in DIGEST_FIELDS:
            key, fields = DIGEST_FIELDS[k]
            out[f"stage{k}_{STAGE_NAMES[k].replace(' ', '_')}"] = [{f: x.get(f) for f in fields if f in x}
                                                               for x in (ans[k] or {}).get(key, [])]
    return out


ONE_LINE = ("Each verse has ONE line. A second line is allowed only for a construal fork that changes the English "
            "and that one line cannot hold (U9), at most one per verse, in `second`. Never put several lines in "
            "`line`; never list variants.")


def build_prompt(stage: int, loci: list[str], material: dict, rule_text: str | None = None,
                 committed: dict | None = None) -> str:
    rules = rulebook_rules(STAGE_RULES[stage], rule_text)
    head = rulebook_position(rule_text, witnesses=False) + "\n\n"
    mine = (f"WHAT YOU HAVE COMMITTED AT THE EARLIER STAGES:\n{json.dumps(committed, ensure_ascii=False)}\n\n"
            if committed else "")
    return (f"{head}STAGE {stage} OF 6: {STAGE_NAMES[stage]}. Passage {loci[0]}–{loci[-1]}.\n"
            f"Work only from what you are shown. You may revise an earlier commitment only with a reason drawn from "
            f"this stage's material.\n\n"
            f"RULES FOR THIS STAGE (from the rulebook, verbatim):\n{rules}\n\n{mine}"
            f"MATERIAL FOR THIS STAGE:\n{json.dumps(material, ensure_ascii=False, indent=0)}\n\n"
            + (ONE_LINE + "\n\n" if stage in (5, 6) else "")
            + f"Return only this JSON:\n{CONTRACTS[stage][0]}")


def commentary_changes(s5: dict, s6: dict) -> list[dict]:
    """W2: lines that changed at stage 6 without a reading marked 'added' for that verse."""
    before = {v["locus"]: v.get("line", "") for v in (s5 or {}).get("verses", [])}
    out = []
    for v in (s6 or {}).get("verses", []):
        added = [r for r in v.get("readings", []) if r.get("status") == "added"]
        if v.get("line", "") != before.get(v["locus"], "") and not added:
            out.append({"locus": v["locus"], "before": before.get(v["locus"]), "after": v.get("line"),
                        "fault": "line changed at the commentary stage with no reading added (W2)"})
    return out


REVIEW_CONTRACT = ('{"findings":[{"severity":"S1|S2|S3","locus":"","words":[0],"rule":"<rule id>","says":"",'
                   '"edit":{"old":"<exact text in the line>","new":""}}],'
                   '"scores":[{"locus":"","fidelity":1,"english":1}]}')


def line_checks(loci: list[str], final: dict, grammar_words: dict) -> list[str]:
    """Rulebook W3 (exact checks): every word of the verse placed once in `slotted`, the slots joined equal the
    line, and no Sanskrit hybrid. grammar_words: {locus: [i, ...]}."""
    errs = []
    for v in (final or {}).get("verses", []):
        loc = v.get("locus")
        if "\n" in (v.get("line") or "").strip():
            errs.append(f"{loc}: several lines in `line`; one line, and at most one second line (U9)")
        sec = v.get("second")
        if isinstance(sec, dict) and sec.get("line"):
            bare2 = re.sub(r"\{\d+:([^{}]*)\}", r"\1", sec.get("slotted") or "")
            if " ".join(bare2.split()) != " ".join(sec["line"].split()):
                errs.append(f"{loc}: the second line's slotted form does not equal it")
        slots = [int(x) for x in re.findall(r"\{(\d+):", v.get("slotted") or "")]
        want = set(grammar_words.get(loc, []))
        missing = sorted(want - set(slots))
        if missing:
            errs.append(f"{loc}: words {missing} have no place in the line (L1)")
        bare = re.sub(r"\{\d+:([^{}]*)\}", r"\1", v.get("slotted") or "")
        if " ".join(bare.split()) != " ".join((v.get("line") or "").split()):
            errs.append(f"{loc}: the slotted line does not equal the line")
        if re.search(r"\b[A-Za-zāīūṛṝḷṅñṭḍṇśṣḥṃ]+-(?=[a-z])", v.get("line") or "") and re.search(r"[āīūṛṝḷṅñṭḍṇśṣḥṃ][a-z]*-[a-z]+", v.get("line") or ""):
            errs.append(f"{loc}: a Sanskrit–English hybrid compound (R8)")
    return errs


def review_prompt(loci, s1, s3, final, rule_text=None) -> str:
    rules = rulebook_rules(["J1", "J2", "J3"], rule_text)
    full = rulebook_rules(sorted(set(sum(STAGE_RULES.values(), [])), key=lambda x: (x[0], int(x[1:]))), rule_text)
    return (f"You are a fresh reviewer of a word-by-word translation of Bhagavad-Gītā {loci[0]}–{loci[-1]}. You have not "
            f"seen the writer's reasons. Judge the lines against the Sanskrit and read them aloud.\n\n"
            f"THE RULES THE LINES MUST MEET:\n{full}\n\nHOW TO JUDGE:\n{rules}\n\n"
            f"THE SANSKRIT AS CONSTRUED:\n{json.dumps(s1, ensure_ascii=False)}\n\n"
            f"EACH WORD'S ACTIVE SENSES:\n{json.dumps(s3, ensure_ascii=False)}\n\n"
            f"THE LINES:\n{json.dumps(final, ensure_ascii=False)}\n\nReturn only this JSON:\n{REVIEW_CONTRACT}")


def update_library(loci: list[str], final: dict, decisions: list[dict]) -> None:
    """Rulebook W5: new decisions become provisional rows with their place; the lines enter the line library
    (the chapter-so-far context of later passages)."""
    lib_dir = ROOT / "internal/gita_pipeline/library"
    lib_dir.mkdir(parents=True, exist_ok=True)
    lp, ln = lib_dir / "library.json", lib_dir / "lines.json"
    lib = json.loads(lp.read_text()) if lp.exists() else {}
    lines = json.loads(ln.read_text()) if ln.exists() else {}
    for d in decisions or []:
        lem = d.get("lemma")
        if not lem:
            continue
        rows = lib.setdefault(lem, [])
        row = next((r for r in rows if r.get("rendering") == d.get("rendering")), None)
        if row:
            row["loci"] = sorted(set(row.get("loci", []) + loci))
        else:
            rows.append({**d, "status": "provisional", "loci": loci})
    for v in (final or {}).get("verses", []):
        lines[v["locus"]] = v.get("line")
    lp.write_text(json.dumps(lib, ensure_ascii=False, indent=1), encoding="utf-8")
    ln.write_text(json.dumps(lines, ensure_ascii=False, indent=1), encoding="utf-8")


def run_passage(loci: list[str], run: str, provider, call=codex_call, dry: bool = False) -> dict:
    outdir = RUNS / run / "session" / f"{loci[0]}-{loci[-1]}"
    outdir.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp())          # an empty folder: the model reads nothing but the prompts
    rec = {"loci": loci, "stages": [], "commentary_changes": []}
    thread, ans = None, {}
    for k in range(1, 7):
        material = {1: lambda: provider.stage1(loci), 2: lambda: provider.stage2(loci, ans.get(1)),
                    3: lambda: provider.stage3(loci, ans.get(1)), 4: lambda: provider.stage4(loci, ans.get(3)),
                    5: lambda: provider.stage5(loci, ans.get(3)), 6: lambda: provider.stage6(loci)}[k]()
        prompt = build_prompt(k, loci, material, committed=digest(ans, k - 1))
        (outdir / f"stage{k}.prompt.txt").write_text(prompt, encoding="utf-8")
        st = {"stage": k, "prompt_chars": len(prompt)}
        if dry:
            rec["stages"].append(st)
            continue
        raw, tid, usage, secs = call(prompt, None, work)          # a fresh call per stage
        d, errs = parse_answer(raw, k)
        if errs:
            raw, tid, u2, s2 = call("Your answer did not meet the contract: " + "; ".join(errs)
                                    + ". Return only the JSON for this stage.", tid, work)
            d, errs = parse_answer(raw, k)
            usage = {x: usage.get(x, 0) + u2.get(x, 0) for x in ("input_tokens", "cached_input_tokens", "output_tokens")}
            secs += s2
        (outdir / f"stage{k}.answer.txt").write_text(raw, encoding="utf-8")
        st.update({"answer": d, "errors": errs, "usage": usage, "seconds": secs})
        rec["stages"].append(st)
        (outdir / "record.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        if errs:
            break
        ans[k] = d
    if 5 in ans and 6 in ans:
        rec["commentary_changes"] = commentary_changes(ans[5], ans[6])
        gw = {l: [w["i"] for w in provider.g.verse_grammar(l)["words"]] for l in loci} if hasattr(provider, "g") else {}
        final = ans[6]
        rec["code_errors"] = line_checks(loci, final, gw)
        # W4: a fresh reviewer (new conversation), then one revision by the writer in its own conversation
        rp = review_prompt(loci, ans.get(1), ans.get(3), final)
        (outdir / "review.prompt.txt").write_text(rp, encoding="utf-8")
        raw, _, ru, rs = call(rp, None, work)
        review, rerr = parse_answer_keys(raw, ["findings"])
        rec["review"] = {"answer": review, "errors": rerr, "usage": ru, "seconds": rs}
        blocking = [f for f in (review or {}).get("findings", []) if f.get("severity") in ("S1", "S2")]
        if blocking or rec["code_errors"]:
            fix = ("REVISION. A fresh reviewer and the code checks found these. Apply each edit you accept; answer each "
                   "you reject with its reason. Keep everything else as it is.\n"
                   f"CODE: {json.dumps(rec['code_errors'], ensure_ascii=False)}\nREVIEW: {json.dumps(blocking, ensure_ascii=False)}\n"
                   'Return only JSON: {"verses":[{"locus":"","line":"","slotted":""}],"answers":[{"finding":0,"accepted":true,"why":""}]}')
            fix = (f"You wrote these lines for Bhagavad-Gītā {loci[0]}–{loci[-1]}. RULES:\n"
                   f"{rulebook_rules(STAGE_RULES[5], None)}\n\nWHAT YOU COMMITTED:\n{json.dumps(digest(ans, 4), ensure_ascii=False)}\n\n"
                   f"THE LINES:\n{json.dumps(final, ensure_ascii=False)}\n\n{ONE_LINE}\n\n" + fix)
            raw, thread, fu, fs = call(fix, None, work)
            revised, ferr = parse_answer_keys(raw, ["verses"])
            rec["revision"] = {"answer": revised, "errors": ferr, "usage": fu, "seconds": fs}
            if revised and not ferr:
                final = {"verses": [{**v, **next((r for r in revised["verses"] if r.get("locus") == v["locus"]), {})}
                                    for v in final.get("verses", [])]}
                rec["code_errors_after"] = line_checks(loci, final, gw)
        rec["final"] = final
        decisions = [d for v in (ans[5] or {}).get("verses", []) for d in v.get("decisions") or []]
        update_library(loci, final, decisions)
    rec["thread"] = thread
    (outdir / "record.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("loci", nargs="+")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, str(HERE))
    rec = run_passage(a.loci, a.run, RecordProvider(), dry=a.dry)
    print(json.dumps({"stages": [{k: s.get(k) for k in ("stage", "prompt_chars", "errors", "usage", "seconds")}
                                 for s in rec["stages"]], "commentary_changes": rec["commentary_changes"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
