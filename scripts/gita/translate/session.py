#!/usr/bin/env python3
"""The passage loop (DESIGN v2 §1, §3-§6; CRITIQUE_2_intent N2, N3, N5, N6): code prepares the Sanskrit, the model
understands it (M1), the writer declares what it is looking for (M2-A), code answers from the English dictionary,
the writer writes the line (M2-B), code checks it (M2-C only on hard errors), the witnesses are read (M4), missing
valid readings go back to the writer (M2-D), a fresh reviewer judges (M5), the writer decides each finding, code
applies the accepted edits atomically, and the final aligned rendering enters the run's library.

Specification
-------------
run_passage(loci, run, provider, model, *, runs_dir=RUNS, dry=False, retry=False, policy=None) -> Passage
  Input: consecutive loci; a run name; a provider (see Provider below); a model with
  call(prompt, thread, meta) -> state.Reply (CodexModel, FileModel, or a test's fake).
  Calls, in order (each a checkpoint, state.run_call):
    M1   fresh thread        the four Sanskrit layers; no English, no keep/translate policy, no commentary
    M1U  M1's thread         only if M1 asked for usage sheets (one follow-up); returns the full M1 answer
    M2A  fresh writer thread what the writer is looking for, per content word without a fixed precedent
    M2B  writer thread       code's dictionary answers -> the lines and decisions
    M2C  writer thread       only on hard errors; at most MAX_FIX rounds; facts shown with them
    M4   fresh thread        the witnesses (commentary material), readings only, no English
    M2D  writer thread       only if valid readings are missing from the lines
    M5R  fresh thread        the review (no commentary text); line-level facts are given to it (N3)
    M5V  writer thread       one decision per finding, after code looked up the replacement words
  Then code applies the accepted edits (checks.apply_edits) and re-checks, and writes the run library rows.
  Order guarantee: no prompt before M4 (M1, M1U, M2A, M2B, M2C, correction turns included) contains any
  witness material; witness ids/text never reach the writer or the reviewer.
  Output: a Passage with .record (saved as run/RUN/passages/<pid>/record.json); status is one of
  committed | blocked | pending (an exported prompt awaits its answer) | dry.
  Dry: prepares, applies the budget, writes the M1 prompt; no call, no library write.
  Budgets: M1 material <= M1_BUDGET chars per verse (cut rules on lexical/usage only, each recorded; still over
  -> blocked with the overrun per layer); the dictionary answer block <= DICT_BUDGET chars per verse.

Provider (the source layer seen by the session; sources/ modules slot in behind it):
  prepare(loci) -> {"verses": [prepared verse, checks.py], "layers": {grammar|morphemes|lexical|usage: [record]}}
      every layer record has "locus"; evidence ids are each record's "id" and any {"id"} in an "evidence" list.
  more_usage(refs) -> [usage record];  witnesses(loci, prepared) -> {"items": [{id, ref | null, kind, ...}]}
  dictionary_record(word, pos=None, form=None), root_family(sanskrit_root, pos=None, form=None),
  formation_record(form, parts), phrase_record(text) -> dict with "status"   (sources/english_facts.py)
  optional: answer_lookups(requests, max_chars) -> str; cut_rules; row_roots() -> {term: [root_id]};
  chapter_loci(n) -> [locus].
"""
from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import checks as C  # noqa: E402
import contracts as K  # noqa: E402
import library as L  # noqa: E402
import state as S  # noqa: E402

ROOT = HERE.parents[2]
RULEBOOK = ROOT / "docs/GITA_RULEBOOK.md"
RUNS = ROOT / "internal/gita_pipeline/run"
TERM_POLICY = ROOT / "data/glossary/term_policy.json"
BOOK_LIBRARY = ROOT / "internal/gita_pipeline/library/book.json"
MODEL = os.environ.get("GITA_MODEL", "gpt-6-astra")
EFFORT = os.environ.get("GITA_EFFORT", "high")
CODEX_HOME = os.environ.get("GITA_CODEX_HOME", str(Path.home() / ".codex-gita"))

M1_BUDGET = 35_000          # chars of M1 material per verse (coordinator, 2026-11-11)
DICT_BUDGET = 30_000        # chars of dictionary answers per verse (12k cut 'yoke' to 3 of 10 senses, 7.1 run b)
MAX_FIX = 2                 # M2-C rounds on hard errors
RULES = {"M1": ["U1", "U2", "U3", "U4", "U5", "U6", "U7", "U9"],
         "M2": ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12",
                "L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8", "L9", "L10"],
         "M4": ["U8", "U9"],
         "M5": ["J1", "J2", "J3"]}

# commentator names and commentary markers: never in a prompt before M4 (tests use it)
WITNESS = re.compile(r"(?i)(?<![^\W\d_])(?:commentat|gita/gita|śaṅkara|rāmānuja|madhva|madhusūdan|madhusudan|"
                     r"śrīdhara|sridhara|abhinav|jayat[iī]rth|deśika|desika|vallabh|nīlakaṇṭh|neelkanth|dhanpati|"
                     r"dhanapati|ānandagiri|anandgiri|puruṣottam|purushottam|viśvanāth|baladev|bhāskara)")
# names anchored at a word start: 'aupadesika' (the Dhātupāṭha's upadeśa form) and 'kṣetrajñabhāskaram' (a
# Mahābhārata usage line) are not witnesses (measured on the real 7.1-7.3 M1 prompts, 2026-11-11)


# ------------------------------------------------------------------ rulebook (kept names: study.py uses them)
def rulebook_rules(ids: list[str], text: str | None = None) -> str:
    """The rulebook's rules with these ids, verbatim, in rulebook order, examples stripped. KeyError for an id the
    rulebook lacks."""
    text = text if text is not None else RULEBOOK.read_text(encoding="utf-8")
    rules = {}
    for m in re.finditer(r"^(?:- )?\*\*([URLCWJ]\d+)\.(.*?)(?=^(?:- )?\*\*[URLCWJ]\d+\.|^#{1,3} |\Z)", text, re.S | re.M):
        rules[m.group(1)] = ("**" + m.group(1) + "." + m.group(2)).rstrip()
    missing = [i for i in ids if i not in rules]
    if missing:
        raise KeyError(f"rulebook has no rule {missing}")
    order = list(rules)
    return strip_examples("\n".join(rules[i] for i in sorted(ids, key=order.index)))


def strip_examples(text: str) -> str:
    """Remove every «…» span: examples for people, drawn from verses under test, never sent to a model."""
    return re.sub(r"[ \t]*«[^»]*»", "", text, flags=re.S)


def rulebook_position(text: str | None = None, witnesses: bool = True) -> str:
    """Rulebook §0.0 as the model receives it: the quoted block only, with no examples."""
    text = text if text is not None else RULEBOOK.read_text(encoding="utf-8")
    a = text.index("### 0.0")
    b = text.index("### 0.1", a)
    quoted = [l[1:].lstrip() if l.startswith(">") else None for l in text[a:b].split("\n")]
    body = "\n".join(l for l in quoted if l is not None).strip()
    return "POSITION (the rulebook's §0.0):\n" + strip_examples(body)


# ------------------------------------------------------------------ source helpers (kept names)
CLOSED_CLASS = frozenset("""
asmad yuṣmad tad yad etad idam adas kim bhavat sarva viśva ubha ubhaya anya anyatara itara katara katama
eka dvi tva sva pūrva avara dakṣiṇa uttara adhara nema sama sima
ca vā ha aha eva evam nūnam śaśvat yugapat sūpat kūpat kuvit net cet caṇ kaccit yatra kutra
naha hanta mākim nakim māṅ mā na nañ yāvat tāvat tvai dvai nvai rai śrauṣaṭ vauṣaṭ svāhā svadhā vaṣaṭ
tum tathā khalu kila atho atha suṣṭhu sma a iti hi tu api cid cit cana u uta vai nu kim ādi yathā iha
""".split())
# para, apara and bhūyas are content words with their own lexical records (WORK_lexical_usage §4; the rulebook's
# para/apara/bhūyas look-ups): not closed class.
UPASARGA = frozenset("pra parā apa sam anu ava nis nir dus dur vi ā ni adhi api ati su ud abhi prati pari upa "
                     "a an sa saha".split())


def load_source(name: str):
    """A module of scripts/gita/sources under a private name (sources_<name>)."""
    import importlib.util
    key = f"sources_{name}"
    if key in sys.modules:
        return sys.modules[key]
    src = HERE.parent / "sources"
    if str(src) not in sys.path:
        sys.path.append(str(src))
    spec = importlib.util.spec_from_file_location(key, src / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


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


def plain_root(r: dict) -> str | None:
    if r.get("root") and not re.search(r"[~̐ँ]", r["root"]):
        return r["root"]
    x = re.sub(r"[~̐ँ]", "", r.get("dhatu") or r.get("root") or "")
    x = re.sub(r"(imr|ir|īm|im|am|um|ḷ|ī)$", "", x)
    return x or None


def compound_members(lx, w: dict, stem: str) -> list[str]:
    a = w.get("analysis") if isinstance(w.get("analysis"), dict) else {}
    mem = list(a.get("members") or w.get("members") or [])
    if not mem and a.get("kind") not in ("krdanta", "tinanta", "avyaya"):
        mem = list(lx.split_compound(stem) or [])
    pron = CLOSED_CLASS | {"mat", "mad", "tvat", "tvad", "asmat", "yuṣmat"}
    return [m for m in mem if len(m) > 2 and m != stem and m not in UPASARGA and m not in pron]


STAGE3_KEEP = ("lemma", "devanagari", "derivations", "senses", "naming", "members")


def stage3_record(rec: dict) -> dict:
    """A lexical record without bookkeeping; a record with no entry says so in one line."""
    out = {}
    for k in STAGE3_KEEP:
        v = rec.get(k)
        if isinstance(v, dict) and k == "senses":
            v = {src: xs for src, xs in v.items() if xs}
        if k == "members" and isinstance(v, (list, dict)):
            items = v.items() if isinstance(v, dict) else enumerate(v)
            v = {(m.get("lemma") if isinstance(m, dict) else k2): stage3_record(m) if isinstance(m, dict) else m
                 for k2, m in items}
        if v:
            out[k] = v
    if not (out.get("senses") or out.get("derivations")):
        out["no_entry"] = True
    return out


def cached_usage(us, lemma: str) -> dict:
    """The usage sheet built by usage.py build-sheets, else a live query (recorded when it fails)."""
    f = ROOT / "internal/gita_pipeline/sources/usage/sheets" / f"{us._slug(lemma)}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    try:
        return us.usage_sheet(lemma)
    except Exception as e:
        return {"lemma": lemma, "missing": f"no usage sheet built and no live query: {e}"}


def verse_text(locus: str) -> str:
    import compile as CP
    return CP.verse_packet(locus)["iast"]


# ------------------------------------------------------------------ models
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


class CodexModel:
    """codex_call behind the checkpoint interface. A timeout, or an exit with no answer, is outcome_unknown:
    the turn may have been paid for, so it is never silently re-sent."""

    def __init__(self, call=codex_call):
        self._call = call
        self.work = Path(tempfile.mkdtemp())          # an empty folder: the model reads nothing but the prompt

    def settings(self) -> dict:
        return {"provider": "codex", "model": MODEL, "effort": EFFORT}

    def call(self, prompt: str, thread: str | None, meta: dict) -> S.Reply:
        try:
            raw, tid, usage, secs = self._call(prompt, thread, self.work)
        except subprocess.TimeoutExpired as e:
            raise S.OutcomeUnknown(f"timeout: {e}", thread)
        if not raw and usage.get("error"):
            raise S.OutcomeUnknown(usage["error"], tid)
        return S.Reply(raw, tid, usage, secs)

    def reconcile(self, ckpt: dict) -> str | None:
        return None


class FileModel:
    """ChatGPT mode, step-wise (CRITIQUE_2 N6). Without an answer: the next pending prompt is written to DIR
    (with whether to start a new conversation or continue one) and Pending is raised. With an answer file: it is
    used for the pending call it was exported for (its request hash must match), then the next prompt is exported."""

    def __init__(self, directory: Path, answer: Path | None = None):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.answer = Path(answer) if answer else None
        self.exported = None

    def settings(self) -> dict:
        return {"provider": "file"}

    def call(self, prompt: str, thread: str | None, meta: dict) -> S.Reply:
        pend = self.dir / "pending.json"
        tag = f"{meta.get('passage', 'run')}.{meta['seq']:02d}-{meta['call_id']}.a{meta['attempt']}"
        req = K.sha256(prompt)
        if self.answer is not None and pend.exists():
            p = json.loads(pend.read_text(encoding="utf-8"))
            if p["request_sha256"] != req:
                raise S.Blocked(f"{self.answer} answers {p['tag']}, but the pending call is {tag}")
            raw = self.answer.read_text(encoding="utf-8")
            self.answer = None
            pend.rename(self.dir / f"{p['tag']}.done.json")
            return S.Reply(raw, p["thread"], {}, 0.0)
        new_thread = thread or f"chat:{tag}"
        head = ("START A NEW CONVERSATION for this prompt." if thread is None else
                f"CONTINUE the conversation '{thread}' with this prompt.")
        name = f"{tag}.prompt.txt"
        S.write_atomic(self.dir / name, f"{head}\nSave the answer as a file and run: run.py --import <file>\n\n{prompt}")
        S.write_atomic(pend, json.dumps({"tag": tag, "request_sha256": req, "thread": new_thread, "prompt_file": name},
                                        ensure_ascii=False, indent=1))
        self.exported = self.dir / name
        raise S.Pending(str(self.dir / name))

    def reconcile(self, ckpt: dict) -> str | None:
        return None


# ------------------------------------------------------------------ the real provider (thin; sources/ change behind it)
def _analysis_view(a: dict | None) -> dict | None:
    if not isinstance(a, dict):
        return None
    r = a.get("root") if isinstance(a.get("root"), dict) else None
    keep = {k: a.get(k) for k in ("kind", "stem", "vibhakti", "vacana", "linga", "linga_options", "case_options",
                                  "lakara", "purusha", "voice", "prayoga", "krt", "taddhita", "members", "avyaya")
            if a.get(k) not in (None, [], False)}
    if r:
        keep["root"] = {k: r.get(k) for k in ("dhatu", "gana_name", "dp", "artha", "upasargas", "sanadi") if r.get(k)}
    return keep


def grammar_line(a: dict | None) -> str:
    """One line per word: the analysis view, then (where the grammar record has them) the stem's derivation, the
    compound's type or type candidates with their vigraha and each member's derivation, the case role with its
    sūtra and governor, and the verse's root echoes. Sūtras by number; the introducing and meaning sūtras with text."""
    v = _analysis_view(a) or {}
    root = v.pop("root", None)
    s = "; ".join(f"{k} {json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x}" for k, x in v.items())
    if root:
        s += f"; root {root.get('dhatu')} ({root.get('dp')}, {root.get('artha')})"
        if root.get("upasargas"):
            s += f" with {'+'.join(root['upasargas'])}"
    a = a if isinstance(a, dict) else {}

    def choice(rc):
        if not isinstance(rc, dict) or rc.get("status") in (None, "single"):
            return ""
        opts = " | ".join(f"√{o.get('root')} {o.get('dp')} '{o.get('artha')}' [{', '.join(o.get('source') or [])}]"
                          for o in rc.get("options") or [])
        return (f"root open: {opts}" if rc["status"] == "open" else f"root {rc['status']} {rc.get('main')} among: {opts}")
    if root and choice(a.get("root_choice")):
        s += "; " + choice(a.get("root_choice"))

    def src(d):
        out = str(d.get("source") or "unknown").replace("lexicon:", "")
        ag = [x.replace("lexicon:", "") for x in d.get("agrees") or []]
        return out + (f", agrees {'+'.join(ag)}" if ag else "")

    def rt(r):
        if not isinstance(r, dict):
            return ""
        ups = "+".join(r.get("upasargas") or [])
        return f"{ups + '+' if ups else ''}√{r.get('root')} {r.get('dp')} '{r.get('artha')}'"

    def drv(d, depth=0):
        if not isinstance(d, dict):
            return "unknown"
        k = d.get("kind")
        if k in ("unknown", None):
            lo = d.get("lexicon_other") or []
            return "unknown" + (" (lexicon names " + "; ".join(
                f"{o['source'].replace('lexicon:', '')} {'+'.join(o['affixes'])}" for o in lo[:2]) + ")" if lo else "")
        if k == "none":
            return "none (" + str(d.get("note") or "") + ")"
        if k == "samāsa":
            mem = d.get("members") or []
            t = "samāsa " + " + ".join(str(m.get("stem")) for m in mem) if mem else "samāsa " + " + ".join(d.get("base") or [])
            ct = d.get("compound_type_candidates") or []
            if ct:
                t += " [" + " | ".join(f"{c.get('type')} {c.get('vigraha') or ''}".strip()
                                       + (" (stated by " + "+".join(x.replace("lexicon:", "") for x in (
                                           [c["stated_by"]] if isinstance(c["stated_by"], str) else c["stated_by"])) + ")"
                                          if c.get("stated_by") else "") for c in ct) + "]"
            for m in mem:
                md = m.get("derivation") or {}
                if md.get("kind") not in ("none",):
                    t += f"; {m.get('stem')}: {drv(md, depth + 1)}"
            return t
        sut = [x.get("id") for x in d.get("sutras") or [] if x.get("id")]
        intro = d.get("intro") or (sut[0] if sut else None)
        it = next((x.get("text") for x in d.get("sutras") or [] if x.get("id") == intro), None)
        t = (f"(as {d['of']}) " if d.get("of") else "") + f"{k} {d.get('affix') or '(the affix of the sūtra below)'}"
        if d.get("base"):
            t += f" on {d['base']}"
        if d.get("root"):
            t += f" on {rt(d['root'])}"
        if intro:
            t += f", {intro}" + (f" {it}" if it else "")
            rest = [c for c in sut if c != intro]
            if rest:
                t += " (+ " + ", ".join(rest) + ")"
        elif not sut:
            t += ", no sūtra named"
        ms = d.get("meaning_sutra") or []
        if ms:
            t += "; meaning " + " | ".join(
                f"{m.get('id')} " + (f"{m.get('text')} ({m['artha'][4:]})" if (m.get("artha") or "").startswith("the ")
                                     else str(m.get("artha") or m.get("text") or "")) for m in ms)
        if d.get("varttikas"):
            t += "; vārttika " + " | ".join(d["varttikas"][:2])
        t += f" [{src(d)}]"
        if choice(d.get("root_choice")):
            t += f" ({choice(d.get('root_choice'))})"
        elif (d.get("root_choice") or {}).get("status") == "single":
            t += " (root source: " + ", ".join(d["root_choice"]["options"][0].get("source") or []) + ")"
        for alt in (d.get("alternatives") or [])[:3]:
            t += f"; or {alt.get('affix')} on {rt(alt.get('root')) or alt.get('base')} [{src(alt)}]"
        if len(d.get("alternatives") or []) > 3:
            t += f"; +{len(d['alternatives']) - 3} more"
        for o in d.get("lexicon_other") or []:
            t += f"; lexicon {o['source'].replace('lexicon:', '')} also: {'+'.join(o['affixes'])}" + (
                f" on {'/'.join(o['roots'])}" if o.get("roots") else "")
        if d.get("base_derivation") and depth < 2 and (d["base_derivation"].get("kind") not in ("unknown", None, "none")
                                                         or d["base_derivation"].get("lexicon_other")):
            t += f"; {d['base']} ← {drv(d['base_derivation'], depth + 1)}"
        return t

    extra = []
    d = a.get("derivation")
    if isinstance(d, dict) and d.get("kind") not in ("samāsa", "none"):
        extra.append("derivation " + drv(d))
    c = a.get("compound")
    if isinstance(c, dict):
        cs = c.get("compound_type_candidates") or []
        live = [x for x in cs if not x.get("excluded")]
        head = (f"compound {c['type']}" if c.get("type") else "compound type open")
        head += " [" + " | ".join(f"{x.get('type')} ({x.get('sutra')}): {x.get('vigraha') or '-'}"
                                  + (", stated by " + "+".join(y.replace("lexicon:", "") for y in x["stated_by"])
                                     if x.get("stated_by") else "") for x in live) + "]"
        exc = [x for x in cs if x.get("excluded")]
        if exc:
            head += "; excluded " + " | ".join(f"{x.get('type')}: {x['excluded']}" for x in exc[:2])
        extra.append(head)
        for m in c.get("members") or []:
            extra.append(f"member {m.get('stem')}: {drv(m.get('derivation'))}")
    cr = a.get("case_role")
    if isinstance(cr, dict) and cr.get("candidates"):
        parts = []
        for x in cr["candidates"]:
            g = x.get("governor") or {}
            gv = (f" (governor {g.get('pada')}" + (f", member {g['member']})" if g.get("member") else ")")) if g else ""
            parts.append(f"{x.get('case')} {x.get('role')}{gv}, {x.get('sutra')}")
        extra.append(("case role " if cr.get("settled") else "case role candidates ") + " | ".join(parts))
    ech = a.get("root_echoes") or []
    if ech:
        by = {}
        for e in ech:
            by.setdefault((e.get("root"), e.get("dp"), e.get("here")), []).append(
                str(e.get("there")) + ("" if e.get("same_entry") else f" {e.get('dp_there')}"))
        extra.append("root echo " + " | ".join(f"√{r} {dp} ({h}) with {', '.join(dict.fromkeys(w))}" for (r, dp, h), w in by.items()))
    return s + "".join("; " + e for e in extra)


def normalize_word(locus: str, w: dict, lx=None) -> dict:
    """A prepared Word (checks.py) from a grammar-record word."""
    a = w.get("analysis") if isinstance(w.get("analysis"), dict) else None
    if a is None:
        a = next((o.get("analysis") for o in w.get("forks") or [] if isinstance(o, dict) and o.get("analysis")), {}) or {}
    root = a.get("root") if isinstance(a.get("root"), dict) else None
    stem = a.get("stem")
    out = {"ref": K.word_ref(locus, w["i"]), "form": w.get("form"), "pada": w.get("pada"), "stem": stem,
           "kind": a.get("kind"), "krt": a.get("krt"), "homonym": a.get("homonym"),
           "root": ({"dp": root.get("dp"), "root": plain_root(root), "upasargas": list(root.get("upasargas") or []),
                     "sanadi": list(root.get("sanadi") or [])} if root else None),
           "grammar_line": grammar_line(a) if w.get("analysis") else "fork: see the options"}
    mem = compound_members(lx, w, stem) if (lx is not None and stem) else list(a.get("members") or [])
    out["members"] = [{"ref": K.word_ref(locus, w["i"], [k]), "stem": m, "kind": "subanta"} for k, m in enumerate(mem)]
    return finish_word(out)


def finish_word(w: dict) -> dict:
    """Identity fields every prepared word carries (library.py): closed, lexeme_id, construction, root_id."""
    w.setdefault("closed", (w.get("stem") or "") in CLOSED_CLASS)
    w.setdefault("lexeme_id", L.lexeme_id(w))
    w.setdefault("construction", L.construction_id(w))
    w.setdefault("root_id", (w.get("root") or {}).get("dp"))
    for m in w.get("members") or []:
        m.setdefault("closed", (m.get("stem") or "") in CLOSED_CLASS)
        m.setdefault("lexeme_id", L.lexeme_id(m))
        m.setdefault("construction", L.construction_id(m))
    return w


def form_facts(locus: str, text: str, words: list[dict]) -> dict:
    """Emphatic positions (verse-initial, verse-final, the first word of the second half) and root echoes."""
    facts = {"emphatic": [], "echoes": []}
    if words:
        facts["emphatic"].append({"ref": words[0]["ref"], "position": "verse_initial"})
        facts["emphatic"].append({"ref": words[-1]["ref"], "position": "verse_final"})
    by = {}
    for w in words:
        r = (w.get("root") or {}).get("root")
        if r:
            by.setdefault(r, []).append(w["ref"])
    facts["echoes"] = [{"id": f"{locus}:{r}", "root": r, "refs": refs} for r, refs in by.items() if len(refs) > 1]
    return facts


# Who gets a full usage sheet before M1 (DESIGN §2.4, CRITIQUE_1_intent F9): decided from what code knows.
RARE_MAX_VERSES = 5        # usage.RARE_MAX_VERSES when the usage module is loaded


def _epic_verses(sheet: dict) -> int | None:
    e = ((sheet or {}).get("counts") or {}).get("epic") if isinstance(sheet, dict) else None
    return e.get("verses") if isinstance(e, dict) and isinstance(e.get("verses"), int) else None


def flag_reasons(word: dict, raw: dict, *, fork_is: set, lexical: dict, sheet: dict, governed: set,
                 library_rich: set, names=frozenset(), rare_max: int = RARE_MAX_VERSES) -> list[str]:
    """The reasons a content word gets its full usage sheet (an empty list: a one-line summary).
    open fork: the grammar leaves a fork on the word; name: an address (sambodhana) or a lexicon name;
    rare: the corpus count is at most rare_max epic verses (or usage.py reports the compound rare);
    owner row: term_policy governs the word or a member; library row: the book or the run library has a form or
    keep row of its lexeme. (A sense-count flag was dropped: with
    the compact records it flagged 61 of 89 content words in 7.1-7.12 and so did not select; M1 asks for any other
    sheet it has a reason to see.)"""
    out = []
    if word["ref"]["i"] in fork_is:
        out.append("open fork")
    analyses = [raw.get("analysis")] + [o.get("analysis") for o in raw.get("forks") or [] if isinstance(o, dict)]
    if any(isinstance(a, dict) and a.get("vibhakti") == "sambodhana" for a in analyses) or word.get("stem") in names:
        out.append("name")
    n = _epic_verses(sheet)
    if (n is not None and n <= rare_max) or (isinstance(sheet, dict) and (sheet.get("rare") or "rare" in (sheet.get("flags") or {}))):
        out.append("rare" + (f" ({n} epic verses)" if n is not None else ""))
    if K.ref_str(K.ref_key(word["ref"])) in governed:
        out.append("owner row")
    if word.get("lexeme_id") in library_rich or any(m.get("lexeme_id") in library_rich for m in word.get("members") or []):
        out.append("library row")
    return out


class SourceProvider:
    """scripts/gita/sources behind the Provider interface. Every source failure is recorded, never hidden."""

    def __init__(self):
        self.g, self.lx, self.us, self.cm = (load_source(n) for n in ("grammar", "lexical", "usage", "commentary"))
        self.ff = load_source("form_facts")
        self._ef = None
        self.context = None

    def set_context(self, owner=None, library_rows=None):
        """What prepare needs from the session to decide who gets a full usage sheet: the owner rows and the
        library rows (book + earlier passages of the run). Without it, term_policy.json and the book library."""
        self.context = {"owner": owner, "library_rows": list(library_rows or [])}

    def _flag_context(self) -> tuple[list, set]:
        ctx = self.context or {}
        owner = ctx.get("owner")
        if owner is None:
            owner = C.owner_rows(policy_data(None))
        rows = ctx.get("library_rows")
        if rows is None:
            rows = list(L._load(BOOK_LIBRARY)["rows"].values())
        return owner, {r["lexeme_id"] for r in rows if r.get("how") in ("form", "keep")}

    def meter(self, locus: str) -> dict | None:
        p = ROOT / "internal/gita_pipeline/packets/verses" / f"{locus}.json"
        return json.loads(p.read_text(encoding="utf-8")).get("meter") if p.exists() else None

    @property
    def ef(self):
        if self._ef is None:
            self._ef = load_source("english_facts")
        return self._ef

    def verse_record(self, locus: str) -> dict:
        f = ROOT / "internal/gita_pipeline/sources/grammar/verses" / f"{locus}.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else self.g.verse_grammar(locus)

    def chapter_loci(self, n: int) -> list[str]:
        d = ROOT / "internal/gita_pipeline/sources/grammar/verses"
        return sorted((p.stem for p in d.glob(f"{n}.*.json")), key=lambda x: int(x.split(".")[1]))

    @staticmethod
    def _try(f, *a, **k):
        try:
            return f(*a, **k)
        except Exception as e:                         # recorded as missing, never as "none exists"
            return {"status": "missing_source", "error": f"{type(e).__name__}: {e}"}

    def prepare(self, loci) -> dict:
        verses, layers = [], {"grammar": [], "morphemes": [], "lexical": [], "usage": []}
        owner, library_rich = self._flag_context()
        rare_max = getattr(self.us, "RARE_MAX_VERSES", RARE_MAX_VERSES)
        names = getattr(self.lx, "NAMES", frozenset())
        affix_seen = {}                                   # one copy of an affix's meaning per passage
        for loc in loci:
            rec = self.verse_record(loc)
            words = [normalize_word(loc, w, self.lx) for w in rec["words"]]
            forks = []
            for w in rec["words"]:
                opts = [o for o in w.get("forks") or [] if isinstance(o, dict)]
                if len(opts) > 1:
                    warrants = [o.get("warrant") or "" for o in opts]
                    forks.append({"fork_id": f"{loc}#{w['i']}", "ref": K.word_ref(loc, w["i"]),
                                  "options": [{"option_id": f"{loc}#{w['i']}:{k}", "reading": o.get("reading"),
                                               "analysis": _analysis_view(o.get("analysis"))} for k, o in enumerate(opts)],
                                  "why_open": "; ".join(x for x in warrants if x and not WITNESS.search(x)) or None})
            ff = self._try(self.ff.verse_facts, rec, self.meter(loc))
            if ff.get("status") == "missing_source":          # recorded, and the plain positions still given
                ff = {**form_facts(loc, rec.get("text") or "", words), "status": "missing_source", "error": ff["error"]}
            verse = {"locus": loc, "text": rec.get("text"), "words": words, "forks": forks, "form_facts": ff}
            verses.append(verse)
            governed = {K.ref_str(K.ref_key(K.word_ref(loc, g["word_i"]))) for g in C.governing(verse, owner)
                        if g["via"] not in ("same_root", "pattern")}
            fork_is = {f["ref"]["i"] for f in forks}
            layers["grammar"].append({"locus": loc, "id": f"gram:{loc}",
                                      "evidence": [{"id": f"gram:{loc}#{w['ref']['i']}", "work": "grammar",
                                                    "locator": f"{loc}#{w['ref']['i']}", "text": w["grammar_line"]}
                                                   for w in words]})
            seen = set()
            for w, raw in zip(words, rec["words"]):
                r = w.get("root")
                if r and r.get("dp") and (r["dp"], tuple(r["upasargas"])) not in seen:
                    seen.add((r["dp"], tuple(r["upasargas"])))
                    mid = f"morph:{K.ref_str(K.ref_key(w['ref']))}"
                    layers["morphemes"].append({"locus": loc, "ref": w["ref"], "id": mid,
                                                "root": self._try(self.lx.root_record, r["dp"], r["upasargas"]),
                                                "affixes": affix_texts((raw.get("decode") or {}).get("affix_meanings"),
                                                                       self.lx.affix_record, affix_seen, mid)})
                if w["closed"] or not w.get("stem"):
                    continue
                lx = self._try(self.lx.lexical_record, w["stem"], members=[m["stem"] for m in w["members"]] or None)
                layers["lexical"].append({"locus": loc, "ref": w["ref"], "id": f"lex:{K.ref_str(K.ref_key(w['ref']))}",
                                          "lemma": w["stem"], "record": stage3_record(lx) if "status" not in lx else lx})
                sheet = self._try(self.us.session_sheet, w["stem"], [m["stem"] for m in w["members"]] or None,
                                  case=case_key(raw))
                reasons = flag_reasons(w, raw, fork_is=fork_is, lexical=layers["lexical"][-1]["record"], sheet=sheet,
                                       governed=governed, library_rich=library_rich, names=names, rare_max=rare_max)
                layers["usage"].append({"locus": loc, "ref": w["ref"], "id": f"use:{K.ref_str(K.ref_key(w['ref']))}",
                                        "lemma": w["stem"], "flagged": bool(reasons), "flag_reasons": reasons,
                                        "sheet": sheet, "summary": _usage_summary(sheet)})
        return {"verses": verses, "layers": layers}

    def more_usage(self, refs) -> list[dict]:
        out = []
        for r in refs:
            rec = self.verse_record(r["locus"])
            w = normalize_word(r["locus"], rec["words"][r["i"]], self.lx)
            stem = w["stem"] if not r["member_path"] else w["members"][r["member_path"][0]]["stem"]
            out.append({"locus": r["locus"], "ref": r, "id": f"use+:{K.ref_str(K.ref_key(r))}", "lemma": stem,
                        "flagged": True, "sheet": self._try(self.us.session_sheet, stem)})
        return out

    def witnesses(self, loci, prepared) -> dict:
        items = []
        for loc in loci:
            res = self._try(self.cm.verse_witnesses_selected, loc)
            for w in res.get("words") or []:
                for kind in ("vigraha", "construal", "disputes", "synonyms"):
                    for n, x in enumerate(w.get(kind) or []):
                        items.append({"id": f"w:{loc}#{w['i']}:{kind}{n}", "ref": K.word_ref(loc, w["i"]),
                                      "kind": kind, "content": x})
            for n, x in enumerate(res.get("verse_construal") or []):
                items.append({"id": f"w:{loc}:verse{n}", "ref": None, "kind": "verse_construal", "content": x})
            if res.get("status") == "missing_source":
                items.append({"id": f"w:{loc}:missing", "ref": None, "kind": "missing_source", "content": res["error"]})
        return {"items": items}

    def dictionary_record(self, word, pos=None, form=None):
        return self._try(self.ef.dictionary_record, word, pos=pos, form=form)

    def root_family(self, sanskrit_root, pos=None, form=None):
        return self._try(self.ef.root_family, sanskrit_root, pos=pos, form=form)

    def formation_record(self, form, parts):
        return self._try(self.ef.formation_record, form, parts)

    def phrase_record(self, text):
        return self._try(self.ef.phrase_record, text)

    def answer_lookups(self, requests, max_chars):
        # a weighed word's senses are what the writer needs: up to 8 per POS per source, 2,500 chars a record
        return self._try(self.ef.answer_lookups, requests, max_chars, max_senses=8, max_chars=2500)

    def resolve_sense(self, sense_id):
        try:
            return self.ef.resolve_sense(sense_id)
        except Exception:
            return None

    @property
    def FORMS(self):
        return tuple(getattr(self.ef, "FORMS", FORMS))


VACANA_KEY = {"ekavacana": "eka", "dvivacana": "dvi", "bahuvacana": "bahu"}


def case_key(raw: dict) -> str | None:
    """The word's case as usage.py keys its contexts ('saptamī bahu', 'sambodhanam eka'): from the analysis, or
    from the fork options when they all agree; None for a word without one case."""
    analyses = [raw.get("analysis")] if isinstance(raw.get("analysis"), dict) else \
        [o.get("analysis") for o in raw.get("forks") or [] if isinstance(o, dict) and isinstance(o.get("analysis"), dict)]
    keys = set()
    for a in analyses:
        if not a.get("vibhakti") or a.get("vacana") not in VACANA_KEY:
            return None
        v = "sambodhanam" if a["vibhakti"] == "sambodhana" else a["vibhakti"]
        keys.add(f"{v} {VACANA_KEY[a['vacana']]}")
    return keys.pop() if len(keys) == 1 else None


def affix_texts(rows, affix_record, seen: dict, owner_id: str) -> list[dict]:
    """The affix meanings of a word as text (lexical.affix_record: sūtra text, the Kāśikā's defining sentence,
    examples), in place of the grammar record's rows with file paths. A row affix_record has no verified meaning
    for keeps its own sūtra text and artha (no paths). An affix already given in the passage points to it."""
    out = []
    for r in rows or []:
        if not isinstance(r, dict) or not r.get("affix"):
            continue
        key = (r["affix"], r.get("sutra"))
        if key in seen:
            out.append({"affix": r["affix"], "sutra": r.get("sutra"), "same_as": seen[key]})
            continue
        seen[key] = owner_id
        try:
            rec = affix_record(r["affix"], sutra=r.get("sutra"))
        except Exception as e:
            rec = {"status": "missing_source", "error": f"{type(e).__name__}: {e}"}
        if rec.get("status") == "ok" and rec.get("meanings"):
            out += [{"affix": r["affix"], **m} for m in rec["meanings"]]
        else:
            out.append({"affix": r["affix"], "kind": r.get("kind"), "sutra": r.get("sutra"), "sutra_text": r.get("text"),
                        "artha": r.get("artha"), "source": "the grammar record's meaning row"})
    return out


def _usage_summary(sheet: dict) -> str:
    if not isinstance(sheet, dict):
        return ""
    if sheet.get("skipped") or sheet.get("missing") or sheet.get("same_as"):
        return json.dumps({k: sheet[k] for k in ("kind", "skipped", "missing", "same_as") if k in sheet}, ensure_ascii=False)
    c = sheet.get("counts")
    return json.dumps({"counts": c}, ensure_ascii=False)[:300] if c else "sheet available on request"


def compact_form(form: dict) -> dict:
    """The line form facts as a model reads them: per pāda (words, English, syllables, stress, contiguous) and the
    order facts; the per-word list is left out (it is in the record)."""
    out = {}
    for loc, f in (form or {}).items():
        if not isinstance(f, dict) or f.get("status") == "missing_source":
            out[loc] = f
            continue
        out[loc] = {which: (None if x is None else {"padas": x["padas"], "unknown_words": x["unknown_words"],
                                                    "order": x["order"]}) for which, x in f.items()}
    return out


# ------------------------------------------------------------------ budgets
class BudgetError(Exception):
    def __init__(self, msg, cuts=None, sizes=None):
        super().__init__(msg)
        self.cuts, self.sizes = cuts or [], sizes or {}


def _chars(x) -> int:
    return len(json.dumps(x, ensure_ascii=False))


def cut_usage_to_summaries(records):
    """Declared rule: full usage sheets only for flagged words; others keep their one-line summary."""
    return [r if r.get("flagged") else {k: r[k] for k in ("locus", "ref", "id", "lemma", "summary") if k in r}
            for r in records]


def cut_lexical_one_copy(records):
    """Declared rule: one copy of a lemma's lexical record per passage; later copies point to the first."""
    first, out = {}, []
    for r in records:
        if r.get("lemma") in first:
            out.append({"locus": r["locus"], "ref": r.get("ref"), "id": r["id"], "same_as": first[r["lemma"]]})
        else:
            first[r.get("lemma")] = r["id"]
            out.append(r)
    return out


DEFAULT_CUTS = [("usage", "full usage sheets only for flagged words", cut_usage_to_summaries),
                ("lexical", "one copy per lemma per passage", cut_lexical_one_copy)]


def apply_budget(material: dict, n_verses: int, cuts, budget: int | None = None) -> tuple[dict, list[dict], dict]:
    """(material, cuts applied, sizes). Grammar and morphemes are never cut. BudgetError names the overrun per layer."""
    budget = M1_BUDGET if budget is None else budget
    m = copy.deepcopy(material)
    applied = []
    limit = budget * n_verses

    def sizes():
        return {k: _chars(v) for k, v in m.items()}

    for layer, name, fn in cuts:
        if sum(sizes().values()) <= limit:
            break
        if layer not in ("lexical", "usage"):
            raise ValueError(f"cut rule {name!r} touches {layer}: only lexical and usage may be cut")
        before = _chars(m[layer])
        m[layer] = fn(m[layer])
        applied.append({"layer": layer, "rule": name, "chars_before": before, "chars_after": _chars(m[layer])})
    sz = sizes()
    if sum(sz.values()) > limit:
        raise BudgetError(f"M1 material is {sum(sz.values())} chars for {n_verses} verse(s), over {limit} "
                          f"({budget}/verse) after the declared cuts; per layer: {sz}", applied, sz)
    return m, applied, sz


# ------------------------------------------------------------------ prompts
def _j(x, depth: int = 0) -> str:
    """Material as the model reads it: the outer structure on separate lines (two levels of objects and lists),
    each inner item on one compact line. No padding whitespace: every character is content."""
    one = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    if depth >= 3 or not isinstance(x, (dict, list)) or not x:
        return one(x)
    if isinstance(x, dict):
        return "{\n" + ",\n".join(f"{one(k)}:{_j(v, depth + 1)}" for k, v in x.items()) + "\n}"
    return "[\n" + ",\n".join(_j(v, depth + 1) for v in x) + "\n]"


def _head(call: str, pid: str, rule_text: str | None) -> str:
    return f"{rulebook_position(rule_text)}\n\nCALL {call}. Passage {pid}.\n"


def prompt_m1(pid, material, sha, rule_text=None) -> str:
    return (_head("M1 — UNDERSTAND THE SANSKRIT", pid, rule_text) +
            "You read the Sanskrit on its own terms. Work through the material in the tradition's order — grammar, then "
            "morphemes (root and affix meanings), then the Sanskrit lexical texts, then usage — settling each before the "
            "next. Every sense you name cites the evidence ids (from the material) that give it; where your reading goes "
            "beyond every source, say so in its text. Several chosen option ids for a fork mean both readings hold.\n"
            "You know Sanskrit grammar and the tradition (U7). Where the material lacks a derivation, an affix rule or a "
            "case meaning, supply it from your own knowledge and mark it as yours; a gap in the material is never a "
            "reason to stop or to ask. Answer every content word (members may be added) and every fork. Put in `open` "
            "only what stays genuinely undecided after that, so the writer keeps every live reading; set `blocking` "
            "only if no faithful line could be written at all without the answer. Reuse a known sense id when it is the "
            "same sense. Ask for usage sheets in usage_requests only if a sense stays in doubt; you get one follow-up."
            "\n\n"
            f"RULES (from the rulebook, verbatim):\n{rulebook_rules(RULES['M1'], rule_text)}\n\n"
            f"MATERIAL:\n{_j(material)}\n\n" + K.contract_text("M1", pid, sha, K.M1))


def prompt_m1u(pid, sheets, sha) -> str:
    return (f"CALL M1 (usage follow-up). Passage {pid}. These are the usage sheets you asked for. Return your complete "
            f"M1 answer again, revised only where this usage gives a reason; usage_requests must be empty.\n\n"
            f"USAGE:\n{_j(sheets)}\n\n" + K.contract_text("M1", pid, sha, K.M1))


def prompt_m2a(pid, material, sha, rule_text=None) -> str:
    return (_head("M2-A — WHAT YOU ARE LOOKING FOR (the writer; no line yet)", pid, rule_text) +
            "You will write the English. First, for each word under `declare`, state what you are looking for: the "
            "active senses (M1's sense ids), the English part of speech (noun, verb, adj, adv) and form the Sanskrit "
            f"form requires (english_form.form one of {', '.join(FORMS)}, or \"\" for the base form; say a gerundive, "
            "an agent noun or a passive in the register line), the root image, the "
            f"register, and the English words you already have in mind (at most {K.MAX_CANDIDATES}), formations "
            "(with their parts) and phrases. Code will then give you the dictionary entries of exactly those words, the "
            "English words of the Sanskrit root's family, and attestation of the formations and phrases. Words under "
            "`decided` already have a binding English (an owner row or a precedent): include one only to depart from "
            "it, naming new candidates.\n\n"
            f"RULES (from the rulebook, verbatim):\n{rulebook_rules(RULES['M2'], rule_text)}\n\n"
            f"MATERIAL:\n{_j(material)}\n\n" + K.contract_text("M2A", pid, sha, K.M2A))


LINE_RULES = ("THE LINES. One line per verse, `primary`. `second` is null unless a grammatical fork that M1 resolved "
              "as both cannot be held in one line: then `second.fork_ids` names it. A second line only when English "
              "cannot hold both readings in one line; when the English difference between the readings is a single "
              "word's nuance that one rendering can carry (as 'is left over' covers both the passive and the "
              "karmakartṛ), use one line. `slotted` is the line with each "
              "Sanskrit word's English in a slot {i:english} (i = the word index); English outside slots is only what the "
              "grammar needs. Every content word has exactly one slot; a particle or pronoun at most one. reading_ids "
              "list the fork option ids (and later reading ids) each line holds; every chosen option must be held. "
              "One decision per content word (members may be added): span = the exact slot text; english = the "
              "headword whose sense you rely on; sense_cited = that sense's id from the dictionary answers "
              "(translate); a form or keep lists candidates_checked, each with the sense it lacks or the wrong sense "
              "it brings, citing sense ids.")


def prompt_m2b(pid, answers_block, verses_view, sha) -> str:
    return (f"CALL M2-B — THE LINE. Passage {pid}.\nDICTIONARY ANSWERS (code looked up what you named; 'not found' "
            f"means not in these dictionaries, never 'no such word'):\n{answers_block}\n\n"
            f"WORDS OF EACH VERSE (index, form, content or closed):\n{_j(verses_view)}\n\n{LINE_RULES}\n\n"
            + K.contract_text("M2B", pid, sha, K.M2B))


# declared caps of the fresh writer context (measured on run/ch7-v2b 7.1-7.3 to keep C, D and V near 40k chars)
GL_CAP, CONSTRUAL_CAP, SENSE_CAP, CITED_CAP, WHY_CAP, OPEN_CAP = 120, 600, 100, 160, 160, 160
V_DICT_BUDGET = 6_000      # the replacement words' records shown to M5V


def _cap(text, n) -> str:
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def _first_sentence(text, n) -> str:
    t = " ".join(str(text or "").split())
    m = re.match(r"(.+?[.;])(\s|$)", t)
    return _cap(m.group(1) if m else t, n)


def compact_decision(d: dict) -> dict:
    out = {"ref": K.ref_str(K.ref_key(d["ref"])), **{k: d[k] for k in ("senses", "span", "how", "english", "pos",
                                                                        "sense_cited")}}
    if d["candidates_checked"]:
        out["candidates_checked"] = d["candidates_checked"]
    out["why"] = _cap(d["why"], WHY_CAP)
    return out


def _writer_head(call: str, pid: str, context: dict, rule_text=None) -> str:
    """A fresh writer turn (after the first real run: resumed threads re-sent the whole history, 43k -> 477k input
    tokens): the position, the R/L rules and a compact, complete context instead of the thread."""
    return (_head(call, pid, rule_text) +
            "You continue the writer's work on this passage in a fresh turn: the context below is complete (the "
            "verses with one grammar line per word, the understanding, the owner rows and precedents that apply, and "
            "the current lines with every decision, its reason and the texts of the senses it cites). In the context a "
            "decision's ref is written 'locus#i' ('locus#i.k' for member k), a decision outside the verses this turn "
            "changes is summarised on one line, a reason is cut at "
            f"{WHY_CAP} characters, and empty candidates_checked are left out; in your answer write the full decision "
            "(the WordRef object, the reason in full, candidates_checked as a list).\n\n"
            f"RULES (from the rulebook, verbatim):\n{rulebook_rules(RULES['M2'], rule_text)}\n\n"
            f"CONTEXT:\n{_j(context)}\n\n")


def prompt_m2c(pid, errors, facts, answers_block, sha, line_form=None, context=None, rule_text=None) -> str:
    return (_writer_head("M2-C — CORRECTION", pid, context or {}, rule_text) +
            "Code checked the lines. Fix every hard error; answer every hard error and fact once (kept or changed, "
            "and why). Return every verse that has a hard error, complete, and any other verse you change.\n"
            f"HARD ERRORS:\n{_j(errors)}\n\nFACTS:\n{_j(facts)}\n\n"
            + (f"THE LINES' FORM (measured by code, not errors: syllables and stress of each pāda's English through "
               f"the slots, the word order against the Sanskrit, and whether each emphatic word kept its place):\n"
               f"{_j(line_form)}\n\n" if line_form else "")
            + (f"DICTIONARY RECORDS of words you used that you had not looked up:\n{answers_block}\n\n" if answers_block else "")
            + LINE_RULES + "\n\n" + K.contract_text("M2C", pid, sha, K.M2C))


def prompt_m4(pid, material, sha, rule_text=None) -> str:
    return (_head("M4 — THE WITNESSES (a fresh reader)", pid, rule_text) +
            "Our reading is committed: the construal, the forks and the lines are below. The line holds every VALID "
            "reading of the Sanskrit words, never a commentator's addition. Read the witness material and classify "
            "every reading a witness advocates:\n"
            "- held: the line already holds it;\n"
            "- missing_valid: the Sanskrit itself supports it and the line does not hold it. `evidence_ids` must cite "
            "the non-witness support from the material (gram:, morph:, lex:, use: ids, or a fork option id); a witness "
            "id alone is not support, and code moves such a reading to doctrinal;\n"
            "- doctrinal: everything else. Readings of degree or intensity, exclusivity ('only'), doctrine, the "
            "identity of a referent, or an added predicate or activity the words do not state are doctrinal, however "
            "well argued.\n"
            "`reading` states the reading as a reading of the Sanskrit word (its form, case, affix or sense), naming no "
            "commentator; only `reading` and its evidence reach the writer. `validity_basis` is your reasoning. Every "
            "witness id is accounted for by some reading. A reading of a fork names the fork and its option ids. Write "
            "no English for the line.\n\n"
            f"RULES (from the rulebook, verbatim):\n{rulebook_rules(RULES['M4'], rule_text)}\n\n"
            f"MATERIAL:\n{_j(material)}\n\n" + K.contract_text("M4", pid, sha, K.M4))


def prompt_m2d(pid, missing, answers_block, sha, context=None, rule_text=None) -> str:
    return (_writer_head("M2-D — READINGS TO ADD", pid, context or {}, rule_text) +
            "These readings of the Sanskrit words are valid and not yet in the lines; each comes with the Sanskrit "
            "evidence that supports it. Add each to the primary line in words that render the Sanskrit (the same "
            "dictionary discipline as the line: a word you weigh cites the sense it relies on; code looks up every new "
            "word), or, only for a reading of a grammatical fork M1 resolved as both, to a second line; or reject it "
            "with the reason. Add nothing the reading does not state. Return the verses you change (every verse "
            "named by a reading) and one placement per reading.\n"
            f"READINGS:\n{_j(missing)}\n\n"
            + (f"DICTIONARY RECORDS:\n{answers_block}\n\n" if answers_block else "")
            + LINE_RULES + "\n\n" + K.contract_text("M2D", pid, sha, K.M2D))


def prompt_m5r(pid, material, sha, rule_text=None) -> str:
    return (f"You are a fresh reviewer of a word-by-word translation of Bhagavad-Gītā, passage {pid}. You have not seen "
            f"the writer's thread. Judge the lines against the Sanskrit, the interpretation, the cited dictionary senses "
            f"and the owner rows, and read them aloud. Each finding names its rule, the evidence ids, and, where you "
            f"propose a change, an edit against the verse's base_sha256 (old = the current values you change, new = "
            f"their replacement; new.second null deletes a second line; reason_ids name the finding and anything "
            f"recorded on purpose the edit removes). An S1 or S2 finding is a fault in the LINE and must carry the edit "
            f"that fixes it; if you cannot name a better line, it is not S1/S2. Incomplete evidence (a lookup in the "
            f"wrong part of speech, a missing citation) is not a fault in the line: report it as S3. Score every "
            f"verse.\n\n"
            f"RULES:\n{rulebook_rules(RULES['M2'] + RULES['M5'], rule_text)}\n\n"
            f"MATERIAL:\n{_j(material)}\n\n" + K.contract_text("M5R", pid, sha, K.M5R))


def prompt_m5v(pid, findings, answers_block, sha, context=None, rule_text=None) -> str:
    return (_writer_head("M5 — REVISION", pid, context or {}, rule_text) +
            "A fresh reviewer found these. Decide each finding exactly once. Code applies the edits of the findings "
            "you accept exactly as written, re-derives each changed word's span from the new line, and re-checks "
            "everything; you cannot rewrite freely. Where an accepted edit changes a word's English without giving its "
            "decision, give in `cites` that word's headword and the dictionary sense it relies on (from the records "
            "below); otherwise code records it as needing a citation.\n"
            f"FINDINGS:\n{_j(findings)}\n\n"
            + (f"DICTIONARY RECORDS of the replacement words:\n{answers_block}\n\n" if answers_block else "")
            + K.contract_text("M5V", pid, sha, K.M5V))


def prompt_m5x(pid, items, verses, forks, answers_block, sha, context=None, rule_text=None) -> str:
    return (_writer_head("M5 — REPAIR OF REJECTED EDITS", pid, context or {}, rule_text) +
            "You accepted these findings, but code rejected their edits for the reasons given. For each, return a "
            "corrected edit against the verse's CURRENT bundle and base_sha256 below (old = the current values you "
            "change, exactly as shown; new = their replacement), or null to withdraw it (the line then stays as it "
            "is and the finding is reported open). A second line must name in `fork_ids` a fork of that verse that "
            "M1 resolved as both (listed below, with its option ids) and hold that fork's readings in reading_ids; "
            "if no listed fork is what the finding needs, carry it in the primary line or withdraw. Where an edit "
            "changes a word's English without giving its decision, give the headword and the sense it relies on in "
            "`cites`. Code applies the repairs together and re-checks them once more.\n"
            f"FINDINGS AND REJECTED EDITS:\n{_j(items)}\n\n"
            f"CURRENT VERSES (full bundle and base_sha256):\n{_j(verses)}\n\n"
            f"FORKS M1 RESOLVED AS BOTH (the only grounds for a second line):\n{_j(forks)}\n\n"
            + (f"DICTIONARY RECORDS of the words the edits add:\n{answers_block}\n\n" if answers_block else "")
            + K.contract_text("M5X", pid, sha, K.M5X))


def correction_prompt(stage: str, pid: str, sha: str, errors: list[str]) -> str:
    return (f"Your answer did not meet the contract of call {stage} (passage {pid}):\n- " + "\n- ".join(errors[:60]) +
            "\nReturn the corrected complete answer.\n" + K.contract_text(stage, pid, sha, K.SPECS[stage]))


# ------------------------------------------------------------------ dictionary lookups
def compact_record(rec: dict, max_senses: int) -> dict:
    """Declared fallback when english_facts has no answer_lookups: status and the first senses (id, pos, text)."""
    if not isinstance(rec, dict):
        return {"status": "missing_source"}
    senses = list(C.sense_index(rec).items())
    out = {"status": rec.get("status")}
    if senses:
        out["senses"] = [{"id": sid, "pos": s["pos"], "text": s["text"][:240], **({"tags": s["tags"]} if s["tags"] else {})}
                         for sid, s in senses[:max_senses]]
        if len(senses) > max_senses:
            out["omitted_senses"] = len(senses) - max_senses
    fam = sorted(C.family_words(rec))
    if fam:
        out["words"] = fam[:40]
    for k in ("etymology", "attested", "inflection", "note"):
        if k in rec and isinstance(rec[k], (str, bool, int)):
            out[k] = rec[k] if not isinstance(rec[k], str) else rec[k][:300]
    return out


def lookup(provider, lk: C.Lookups, requests: list[dict]) -> list[dict]:
    """Retrieve every request not already in `lk`; return the requests that were new."""
    new = []
    for q in requests:
        if q["kind"] == "dictionary":
            key = f"{q.get('pos') or ''}|{q.get('form') or ''}"
            slot = lk.dictionary.setdefault(q["word"].lower(), {})
            if key not in slot:
                slot[key] = provider.dictionary_record(q["word"], pos=q.get("pos"), form=q.get("form"))
                new.append(q)
        elif q["kind"] == "family":
            if q["ref"] not in lk.family:
                lk.family[q["ref"]] = provider.root_family(q["root"], pos=q.get("pos"), form=q.get("form"))
                new.append(q)
        elif q["kind"] == "formation":
            if q["form"] not in lk.formation:
                lk.formation[q["form"]] = provider.formation_record(q["form"], q.get("parts") or [])
                new.append(q)
        elif q["kind"] == "phrase":
            if q["text"] not in lk.phrase:
                lk.phrase[q["text"]] = provider.phrase_record(q["text"])
                new.append(q)
    return new


def _grouped(requests: list[dict]) -> list[dict]:
    """english_facts.answer_lookups requests: one per word {ref, root?, english_form, candidates, formations,
    phrases}, in first-seen order."""
    by = {}
    for q in requests:
        e = by.setdefault(q.get("ref") or "-", {"ref": q.get("ref") or "-", "english_form": {"pos": None, "form": None},
                                                "candidates": [], "formations": [], "phrases": []})
        if q["kind"] == "dictionary":
            e["candidates"].append(q["word"])
            if e["english_form"]["pos"] is None and (q.get("pos") or q.get("form")):
                e["english_form"] = {"pos": q.get("pos"), "form": q.get("form")}
        elif q["kind"] == "family":
            e["root"] = q["root"]
            e["english_form"] = {"pos": q.get("pos"), "form": q.get("form")}
        elif q["kind"] == "formation":
            e["formations"].append({"form": q["form"], "parts": q.get("parts") or []})
        else:
            e["phrases"].append(q["text"])
    return list(by.values())


def consult(provider, lk: C.Lookups, requests: list[dict], max_chars: int) -> str:
    """Code answers by key: the requests not yet in `lk` are looked up (english_facts.answer_lookups when the
    provider has it, one compact deduplicated block; else one call per key and a declared compact fallback),
    stored in `lk` for the checks, and returned as the block the writer reads (<= max_chars, else BudgetError)."""
    fresh = [q for q in requests if not _known(lk, q)]
    if not fresh:
        return ""
    f = getattr(provider, "answer_lookups", None)
    res = f(_grouped(fresh), int(max_chars * 0.9)) if f else None
    if isinstance(res, dict):
        for key, rec in (res.get("records") or {}).items():
            w, pos, form = (key.split("|") + ["", ""])[:3]
            lk.dictionary.setdefault(w.lower(), {})[f"{pos}|{form}"] = rec
        for ref, e in (res.get("by_ref") or {}).items():
            if e.get("family") in (res.get("families") or {}):
                lk.family[ref] = res["families"][e["family"]]
        lk.formation.update(res.get("formations") or {})
        lk.phrase.update(res.get("phrases") or {})
        block = json.dumps({k: v for k, v in res.items() if k != "chars"}, ensure_ascii=False)
    else:
        lookup(provider, lk, fresh)
        block = None
        for n in (12, 8, 5, 3, 2, 1):
            items = []
            for q in fresh:
                if q["kind"] == "dictionary":
                    rec = lk.dictionary.get(q["word"].lower(), {}).get(f"{q.get('pos') or ''}|{q.get('form') or ''}")
                    items.append({"ref": q.get("ref"), "word": q["word"], "pos": q.get("pos"), "form": q.get("form"),
                                  **compact_record(rec, n)})
                elif q["kind"] == "family":
                    items.append({"ref": q["ref"], "root_family": q["root"], **compact_record(lk.family.get(q["ref"]), n)})
                elif q["kind"] == "formation":
                    items.append({"formation": q["form"], "parts": q.get("parts"), **compact_record(lk.formation.get(q["form"]), n)})
                else:
                    items.append({"phrase": q["text"], **compact_record(lk.phrase.get(q["text"]), n)})
            block = json.dumps(items, ensure_ascii=False)
            if len(block) <= max_chars:
                break
    if len(block) > max_chars:
        raise BudgetError(f"dictionary answers are {len(block)} chars, over {max_chars}")
    return block


def _known(lk: C.Lookups, q: dict) -> bool:
    if q["kind"] == "dictionary":
        return f"{q.get('pos') or ''}|{q.get('form') or ''}" in lk.dictionary.get(q["word"].lower(), {})
    if q["kind"] == "family":
        return q["ref"] in lk.family
    if q["kind"] == "formation":
        return q["form"] in lk.formation
    return q["text"] in lk.phrase


FORMS = ("present_participle", "gerund", "past_participle", "past", "third_singular", "plural", "comparative",
         "superlative")


def content_words(text: str) -> list[str]:
    """The English content words of a span: no function word, a possessive 's dropped, a hyphenated word and its
    parts ('hare-bearing', 'hare', 'bearing'); an affix part ('un-', '-ness') is not a word."""
    if re.fullmatch(r"\s*(-\S+|\S+-)\s*", text or ""):          # an affix ('un-', '-ness'), not a word
        return []
    out = []
    for t in C._tokens(text or ""):
        t = re.sub(r"['’]s$", "", t).strip("-")
        for x in [t] + (t.split("-") if "-" in t else []):
            if len(x) > 1 and x not in C.STOP and x not in out:
                out.append(x)
    return out


def english_form(ef: dict, provider=None) -> dict:
    """The writer's {pos, form} as english_facts keys: 'present participle' -> 'present_participle'; a form
    english_facts does not know (or the base form) -> None."""
    forms = getattr(provider, "FORMS", None) or FORMS
    f = re.sub(r"[\s-]+", "_", (ef.get("form") or "").strip().lower()) or None
    return {"pos": (ef.get("pos") or "").strip().lower() or None, "form": f if f in forms else None}


# ------------------------------------------------------------------ the passage
class Blocked(Exception):
    pass


def policy_data(policy: dict | None) -> dict:
    return policy if policy is not None else json.loads(TERM_POLICY.read_text(encoding="utf-8"))


def collect_evidence_ids(layers: dict) -> set:
    ids = set()

    def walk(x, under_evidence=False):
        if isinstance(x, dict):
            if under_evidence and isinstance(x.get("id"), str):
                ids.add(x["id"])
            for k, v in x.items():
                walk(v, k == "evidence")
        elif isinstance(x, list):
            for v in x:
                walk(v, under_evidence)

    for recs in layers.values():
        for r in recs:
            if isinstance(r.get("id"), str):
                ids.add(r["id"])
            walk(r)
    return ids


LAYER_WORKS = {"grammar": ["Aṣṭādhyāyī"], "morphemes": ["Dhātupāṭha"], "usage": ["Mahābhārata"]}


def evidence_index(layers: dict) -> dict:
    """{evidence id: {layer, works}}: which layer each id belongs to and the works it rests on (a lexical record's
    works as it lists them; the fixed source of the other layers). Publication attributes meaning lines by it."""
    out = {}

    def works_of(rec):
        ws = []
        for k in ("senses", "synonym_lines"):
            for x in (rec or {}).get(k) or [] if isinstance((rec or {}).get(k), list) else []:
                for w in x.get("works") or []:
                    w = re.sub(r"\s+\d.*$", "", w) if isinstance(w, str) else None
                    if w and w not in ws:
                        ws.append(w)
        for x in (rec or {}).get("nirvacana") or []:
            if isinstance(x, dict) and x.get("source") and x["source"] not in ws:
                ws.append(x["source"])
        return ws

    for layer, recs in layers.items():
        for r in recs:
            works = works_of(r.get("record")) if layer == "lexical" else LAYER_WORKS.get(layer, [])
            ids = [r.get("id")] + [e.get("id") for e in r.get("evidence") or [] if isinstance(e, dict)]
            for i in ids:
                if isinstance(i, str):
                    out[i] = {"layer": layer, "works": works}
    return out


def evidence_texts(layers: dict) -> dict:
    """{evidence id: a short text} for the non-witness material (an evidence item's text, else its record, compact)."""
    out = {}
    for recs in layers.values():
        for r in recs:
            for e in r.get("evidence") or []:
                if isinstance(e, dict) and isinstance(e.get("id"), str):
                    out[e["id"]] = _cap(e.get("text") or json.dumps(e, ensure_ascii=False), 400)
            if isinstance(r.get("id"), str):
                body = {k: v for k, v in r.items() if k not in ("id", "ref", "locus", "evidence")}
                out.setdefault(r["id"], _cap(json.dumps(body, ensure_ascii=False, separators=(",", ":")), 400))
    return out


def demote_unsupported(readings: list[dict], non_witness: set) -> tuple[list[dict], list[dict]]:
    """A missing_valid reading whose evidence is only witness ids is doctrinal (the owner's rule: the line holds the
    valid readings of the Sanskrit words, never a commentary's addition). Returns (readings, demoted report)."""
    out, demoted = [], []
    for r in readings:
        if r["status"] == "missing_valid" and not any(e in non_witness for e in r["evidence_ids"]):
            r = {**r, "status": "doctrinal"}
            demoted.append({"id": r["id"], "ref": r["ref"], "reading": r["reading"],
                            "why": "no grammar, morpheme, lexical, usage or fork evidence: witness support only"})
        out.append(r)
    return out, demoted


def reading_view(r: dict, non_witness: set) -> dict:
    """An M4 reading as the record and the reviewer see it: no validity_basis, no witness id."""
    return {**{k: r[k] for k in ("id", "ref", "fork_id", "option_ids", "status", "reading")},
            "evidence_ids": [e for e in r["evidence_ids"] if e in non_witness]}


class KnownIds(set):
    """Ids a reviewer may cite: the given set, plus any dictionary sense id english_facts resolves."""
    def __init__(self, ids, sense_info):
        super().__init__(ids)
        self._info = sense_info

    def __contains__(self, x):
        return set.__contains__(self, x) or (isinstance(x, str) and "#" in x and self._info(x) is not None)


def locus_key(locus: str) -> tuple:
    return tuple(int(x) for x in locus.split("."))


class Passage:
    def __init__(self, loci, run, provider, model, *, runs_dir=RUNS, dry=False, retry=False, policy=None,
                 book_path=None, rule_text=None, reuse_only=False):
        self.loci, self.run, self.provider, self.model = list(loci), run, provider, model
        self.pid = f"{self.loci[0]}-{self.loci[-1]}"
        self.run_dir = Path(runs_dir) / run
        self.dir = self.run_dir / "passages" / self.pid
        self.dry, self.retry, self.reuse_only = dry, retry, reuse_only
        self.policy = policy_data(policy)
        self.book_path = Path(book_path or BOOK_LIBRARY)
        self.rule_text = rule_text
        self.store = S.CallStore(self.dir / "calls")
        self.seq = 0
        self.calls = []
        self.record = {"passage_id": self.pid, "loci": self.loci, "run": run, "status": None}
        self.states, self.m1, self.m2a, self.readings, self.facts, self.hard = {}, None, None, [], [], []
        self.lk = C.Lookups()
        self.writer = None
        self.required, self.unasked, self.rows = {}, "", []

    # ---------------------------------------------------------- shared pieces
    def pins(self) -> dict:
        """The run's pinned policy and book-library snapshot (run/RUN/run.json), written once."""
        p = self.run_dir / "run.json"
        if p.exists():
            pins = json.loads(p.read_text(encoding="utf-8"))
        else:
            pins = {"policy_sha256": K.sha256(self.policy), "book_sha256": L.book_sha(self.book_path)}
            if not self.dry:
                S.write_atomic(p, json.dumps(pins, indent=1))
                base = self.run_dir / "library" / "base.json"
                S.write_atomic(base, json.dumps(L._load(self.book_path), ensure_ascii=False, indent=1))
        return pins

    def library_rows(self) -> tuple[dict, dict]:
        base = self.run_dir / "library" / "base.json"
        book = L._load(base if base.exists() else self.book_path)["rows"]
        first = locus_key(self.loci[0])                # only passages before this one: a later passage never
        run_rows = {k: r for k, r in L.RunLibrary(self.run_dir).rows().items()      # invalidates an earlier one
                    if locus_key(r["occurrence"].split("#")[0]) < first}
        return book, run_rows

    def call(self, call_id, stage, prompt, sha, ctx, thread):
        self.seq += 1
        res = S.run_call(self.store, seq=self.seq, call_id=call_id, stage=stage, prompt=prompt, deps=self.deps(sha, stage),
                         thread_in=thread, model=self.model, retry=self.retry, meta={"passage": self.pid},
                         reuse_only=self.reuse_only,
                         validate=lambda raw: K.validate_answer(raw, stage, self.pid, sha, ctx),
                         correction=lambda errs: correction_prompt(stage, self.pid, sha, errs))
        self.calls.append({"seq": self.seq, "call_id": call_id, "stage": stage, "reused": res.reused,
                           "prompt_chars": len(prompt), **S.usage_total(res.ckpt)})
        self.store.commit(self.seq)
        return res.payload, res.thread

    def deps(self, sha, stage) -> dict:
        d = {"input_sha256": sha, "source_sha256": self.source_sha, "policy_sha256": self.pin["policy_sha256"],
             "library_sha256": self.library_sha}
        if stage in ("M4", "M2D", "M5R", "M5V", "M2C") and getattr(self, "witness_sha", None):
            d["witness_sha256"] = self.witness_sha
        return d

    def ctx(self, **kw) -> C.Ctx:
        return C.Ctx(self.prepared, m1=self.m1, owner=self.owner, row_roots=self.row_roots, lookups=self.lk,
                     precedents=self.fixed, writer_words={K.ref_str(K.ref_key(w["ref"])): w for w in (self.m2a or {}).get("words", [])},
                     readings=self.readings, required_readings=kw.get("required", getattr(self, "required", {})),
                     resolve=getattr(self.provider, "resolve_sense", None))

    def refs(self):
        content, allr = set(), set()
        for v in self.prepared["verses"]:
            for w in v["words"]:
                allr.add(K.ref_str(K.ref_key(w["ref"])))
                if not w["closed"]:
                    content.add(K.ref_str(K.ref_key(w["ref"])))
                for m in w.get("members") or []:
                    allr.add(K.ref_str(K.ref_key(m["ref"])))
        return content, allr

    def m1_senses(self) -> dict:
        return {K.ref_str(K.ref_key(w["ref"])): {s["sense_id"] for s in w["active_senses"]} for w in self.m1["words"]}

    def verse_ctx(self, **extra):
        content, allr = self.refs()
        return {"loci": self.loci, "content_refs": content, "all_refs": allr, "senses": self.m1_senses(), **extra}

    def save(self):
        form = self.line_form() if self.states else {}
        self.record["final"] = {"verses": [{"locus": loc, "line": st["primary"]["line"], "slotted": st["primary"]["slotted"],
                                            "second": st["second"], "decisions": st["decisions"],
                                            "reading_ids": st["primary"]["reading_ids"], "form": form.get(loc)}
                                           for loc, st in self.states.items()]} if self.states else None
        self.record["cost"] = self.cost()
        S.write_atomic(self.dir / "record.json", json.dumps(self.record, ensure_ascii=False, indent=1))

    def cost(self) -> dict:
        tot = {k: sum(c[k] for c in self.calls) for k in ("input_tokens", "cached_input_tokens", "output_tokens")}
        return {"calls": self.calls, **tot, "model_seconds": round(sum(c["seconds"] for c in self.calls), 1),
                "prepare_seconds": self.record.get("prepare_seconds"),
                "end_to_end_seconds": round(time.time() - self.t0, 1)}

    # ---------------------------------------------------------- the loop
    def run_loop(self):
        self.t0 = time.time()
        try:
            self._run()
        except S.Pending as e:
            self.record["status"] = "pending"
            self.record["pending_prompt"] = str(e)
        except (S.Blocked, Blocked, BudgetError) as e:
            self.record["status"] = "blocked"
            self.record["blocked"] = str(e)
            if isinstance(e, S.Blocked):
                self.record["blocked_errors"] = e.errors
        self.save()
        return self

    def _run(self):
        self.pin = self.pins()
        self.owner = C.owner_rows(self.policy)
        book_rows, run_rows = self.library_rows()
        if hasattr(self.provider, "set_context"):         # who gets a full usage sheet (DESIGN §2.4)
            self.provider.set_context(owner=self.owner, library_rows=[*book_rows.values(), *run_rows.values()])
        t = time.time()
        prepared = self.provider.prepare(self.loci)
        for v in prepared["verses"]:
            for w in v["words"]:
                finish_word(w)
        self.prepared = prepared
        self.record["prepare_seconds"] = round(time.time() - t, 2)
        self.row_roots = self.provider.row_roots() if hasattr(self.provider, "row_roots") else {}
        self.record["prepared"] = {"verses": prepared["verses"], "row_roots": self.row_roots}
        self.record["evidence"] = evidence_index(prepared["layers"])
        self.record["usage_flags"] = {K.ref_str(K.ref_key(r["ref"])): r.get("flag_reasons") or ([] if not r.get("flagged")
                                                                                              else ["provider"])
                                      for r in prepared["layers"].get("usage", []) if r.get("ref")}
        self.library_sha = K.sha256([book_rows, run_rows])
        self.source_sha = K.sha256(prepared)
        self.evidence = collect_evidence_ids(prepared["layers"])
        self.fixed = {}

        # ---- M1
        material = {"verses": [{"locus": v["locus"], "text": v["text"],
                                "words": [{"ref": w["ref"], "evidence_id": f"gram:{v['locus']}#{w['ref']['i']}",
                                           "form": w["form"], "pada": w["pada"], "grammar": w["grammar_line"],
                                           "lexeme_id": w["lexeme_id"], "closed": w["closed"],
                                           "members": [{"ref": m["ref"], "stem": m["stem"]} for m in w.get("members") or []]}
                                          for w in v["words"]],
                                "forks": v["forks"], "form_facts": v["form_facts"]} for v in prepared["verses"]],
                    "morphemes": prepared["layers"].get("morphemes", []),
                    "lexical": prepared["layers"].get("lexical", []),
                    "usage": prepared["layers"].get("usage", [])}
        cuts = getattr(self.provider, "cut_rules", None) or DEFAULT_CUTS
        self.record["budget"] = {"m1_per_verse": M1_BUDGET}
        try:
            material, applied, sizes = apply_budget(material, len(self.loci), cuts)
        except BudgetError as e:
            self.record["budget"].update({"cuts": e.cuts, "m1_chars_by_layer": e.sizes})
            raise
        self.record["budget"].update({"cuts": applied, "m1_chars_by_layer": sizes})
        lexemes = {w["lexeme_id"] for v in prepared["verses"] for w in v["words"]} | \
                  {m["lexeme_id"] for v in prepared["verses"] for w in v["words"] for m in w.get("members") or []}
        known = {}
        for g in (x for v in prepared["verses"] for x in C.governing(v, self.owner, self.row_roots)):
            if g["via"] not in ("same_root", "pattern"):
                w = C.Ctx(prepared).word_of(g["ref"]) or {}
                known.setdefault(w.get("lexeme_id"), []).append({"sense_id": g["row"]["sense_id"], "source": "owner row"})
        for lex, ps in L.precedents(lexemes, book_rows, run_rows).items():
            for p in ps:
                for sid in p["sense_id"].split("+"):
                    known.setdefault(lex, []).append({"sense_id": sid, "text": (p.get("sense_text") or {}).get(sid)})
        # sorted, so identical input gives an identical prompt hash in every process (set order varies by hash seed)
        material["known_senses"] = {k: [dict(t) for t in sorted({tuple(sorted(x.items())) for x in v}, key=repr)]
                                    for k, v in sorted(known.items(), key=lambda kv: repr(kv[0]))}
        self.evidence |= collect_evidence_ids({"x": material["usage"]})
        sha = K.sha256(material)
        prompt = prompt_m1(self.pid, material, sha, self.rule_text)
        content, allr = self.refs()
        forks = {f["fork_id"]: {o["option_id"] for o in f["options"]} for v in prepared["verses"] for f in v["forks"]}
        m1ctx = {"loci": self.loci, "content_refs": content, "all_refs": allr, "forks": forks, "evidence_ids": self.evidence}
        if self.dry:
            S.write_atomic(self.dir / "dry" / "M1.prompt.txt", prompt)
            self.record["status"] = "dry"
            self.record["m1_prompt_chars"] = len(prompt)
            return
        self.m1, m1_thread = self.call("M1", "M1", prompt, sha, m1ctx, None)
        if self.m1.get("usage_requests"):
            sheets = self.provider.more_usage(self.m1["usage_requests"])
            m1ctx = {**m1ctx, "evidence_ids": self.evidence | collect_evidence_ids({"x": sheets})}
            self.evidence = m1ctx["evidence_ids"]
            sha = K.sha256(sheets)
            self.m1, _ = self.call("M1U", "M1", prompt_m1u(self.pid, sheets, sha), sha, m1ctx, m1_thread)
        self.record["m1"] = self.m1
        # Open questions never stop the passage (the owner is not waited on): they go to the writer and the reviewer
        # so the line keeps every live reading, and they are reported. A 'blocking' one is recorded for the report.
        self.record["m1_open"] = self.m1["open"]
        self.record["m1_blocking_reported"] = [o for o in self.m1["open"] if o["blocking"]]

        # ---- precedents and owner rows for the writer
        senses = self.m1_senses()
        words = {K.ref_str(K.ref_key(w["ref"])): w for v in prepared["verses"] for w in v["words"]}
        words.update({K.ref_str(K.ref_key(m["ref"])): m for v in prepared["verses"] for w in v["words"] for m in w.get("members") or []})
        owner_view, decided = [], {}
        for v in prepared["verses"]:
            for g in C.governing(v, self.owner, self.row_roots):
                r = g["row"]
                owner_view.append({"ref": g["ref"], "via": g["via"], "row_id": r["row_id"], "policy": r["policy"],
                                   "keep": r["forms"], "english": r["english"], "forbidden": r["forbidden"]})
                rs = K.ref_str(K.ref_key(g["ref"]))
                if g["via"] not in ("same_root", "pattern") and (r["policy"] == "preserve" or r["english"]):
                    decided[rs] = {"by": r["row_id"], "english": r["english"][0] if r["english"] else r["forms"][0],
                                   "how": "translate" if r["policy"] == "translate" else "keep"}
        for rs in content:
            w = words[rs]
            if rs in senses and rs not in decided:
                fx = L.fixed_precedent(L.key_id(w["lexeme_id"], senses[rs], w["construction"]), book_rows, run_rows)
                if fx:
                    self.fixed[rs] = {"english": fx["headword"] or fx["english"], "how": fx["how"],
                                      "sense_cited": fx["sense_cited"]}
                    decided[rs] = {"by": "precedent", "english": fx["english"], "how": fx["how"],
                                   "sense_cited": fx["sense_cited"]}
        precedent_view = L.precedents(lexemes, book_rows, run_rows)
        self.owner_view, self.decided = owner_view, decided

        # ---- M2-A
        a_material = {"verses": [{"locus": v["locus"], "text": v["text"],
                                  "words": [{"ref": w["ref"], "pada": w["pada"], "grammar": w["grammar_line"],
                                             "closed": w["closed"]} for w in v["words"]],
                                  "forks": v["forks"], "form_facts": v["form_facts"]} for v in prepared["verses"]],
                      "understanding": self.m1, "owner_rows": owner_view, "precedents": precedent_view,
                      "declare": sorted(content - set(decided)), "decided": decided}
        sha = K.sha256(a_material)
        actx = {"required_refs": content - set(decided), "allowed_refs": allr, "senses": senses}
        self.m2a, self.writer = self.call("M2A", "M2A", prompt_m2a(self.pid, a_material, sha, self.rule_text), sha, actx, None)
        self.record["m2a"] = self.m2a

        # ---- code answers by key (forward lookup only)
        reqs = []
        for w in self.m2a["words"]:
            rs = K.ref_str(K.ref_key(w["ref"]))
            ef = english_form(w["english_form"], self.provider)
            fixed_eng = (decided.get(rs) or {}).get("english")
            for c in w["candidates"]:
                if fixed_eng and c.lower() == fixed_eng.lower():
                    continue
                reqs.append({"kind": "dictionary", "ref": rs, "word": c, **ef})
            word = words.get(rs) or {}
            root_key = word.get("root_id") or (word.get("root") or {}).get("root")   # the Dhātupāṭha id: no homonym
            if root_key and rs not in decided:
                reqs.append({"kind": "family", "ref": rs, "root": root_key, **ef})
            reqs += [{"kind": "formation", "ref": rs, "form": f["form"], "parts": f["parts"]} for f in w["formations"]]
            reqs += [{"kind": "phrase", "ref": rs, "text": p} for p in w["phrases"]]
            # every content word inside a phrase or formation, and each formation's word parts, gets its own record
            # (run ch7-v3: 'insatiable fire' was asked for, the modifier's record never came back)
            inner = [x for p in w["phrases"] for x in content_words(p)] + \
                    [x for f in w["formations"] for x in content_words(f["form"]) + [q for part in f["parts"]
                                                                                    for q in content_words(part)]]
            named = {c.lower() for c in w["candidates"]}
            reqs += [{"kind": "dictionary", "ref": rs, "word": x, "pos": None, "form": None}
                     for x in dict.fromkeys(inner) if x not in named]
        block = consult(self.provider, self.lk, reqs, DICT_BUDGET * len(self.loci))
        self.record["dictionary_chars"] = len(block)
        view = [{"locus": v["locus"], "words": [{"i": w["ref"]["i"], "pada": w["pada"], "content": not w["closed"]}
                                                for w in v["words"]]} for v in prepared["verses"]]
        sha = K.sha256({"answers": block, "verses": view})
        b, self.writer = self.call("M2B", "M2B", prompt_m2b(self.pid, block, view, sha), sha, self.verse_ctx(), self.writer)
        self.take(b)
        self.fix_loop("B")

        # ---- M4 witnesses (fresh thread; the first prompt that carries commentary material)
        wit = self.provider.witnesses(self.loci, prepared)
        self.witness_sha = K.sha256(wit)
        m4_material = {"verses": [{"locus": v["locus"], "text": v["text"]} for v in prepared["verses"]],
                       "construal": self.m1["verses"], "forks": [f for v in prepared["verses"] for f in v["forks"]],
                       "chosen": self.m1["forks"], "lines": self.lines_view(), "witnesses": wit["items"]}
        sha = K.sha256(m4_material)
        option_ids = {o for opts in forks.values() for o in opts}
        m4ctx = {"all_refs": allr, "forks": forks, "witness_ids": [x["id"] for x in wit["items"]],
                 "reserved_ids": option_ids, "evidence_ids": self.evidence, "names": WITNESS}
        m4, _ = self.call("M4", "M4", prompt_m4(self.pid, m4_material, sha, self.rule_text), sha, m4ctx, None)
        self.readings, demoted = demote_unsupported(m4["readings"], self.evidence | option_ids)
        self.record["readings"] = [reading_view(r, self.evidence | option_ids) for r in self.readings]
        self.record["readings_demoted"] = demoted
        self.record["doctrinal"] = sum(r["status"] == "doctrinal" for r in self.readings)
        missing = [self.sanskrit_side(r) for r in self.readings if r["status"] == "missing_valid"]
        if missing:
            sha = K.sha256(missing)
            dctx = self.verse_ctx(missing_readings={r["id"]: r["fork_id"] for r in missing},
                                  required_loci=sorted({r["ref"]["locus"] for r in missing}, key=locus_key))
            d, _ = self.call("M2D", "M2D", prompt_m2d(self.pid, missing, "", sha,
                                                      self.writer_context(full_loci=dctx["required_loci"]), self.rule_text),
                             sha, dctx, None)
            self.required = {p["reading_id"]: ("any" if next(r for r in missing if r["id"] == p["reading_id"])["fork_id"]
                                               else "primary") for p in d["placements"] if p["placed"] != "rejected"}
            self.record["placements"] = d["placements"]
            self.take(d)
            self.fix_loop("D")

        # ---- M5 review (fresh; no commentary text) and revision
        ctx = self.ctx()
        self.facts = C.writer_facts(self.states, ctx)
        cited = {d["sense_cited"]: ctx.sense_info(d["sense_cited"]) for st in self.states.values()
                 for d in st["decisions"] if d.get("sense_cited")}
        r_material = {"verses": [{"locus": v["locus"], "text": v["text"]} for v in prepared["verses"]],
                      "interpretation": {"construal": self.m1["verses"], "forks": self.m1["forks"], "words": self.m1["words"], "open": self.m1["open"],
                                         "readings": self.record["readings"]},
                      "owner_rows": owner_view, "lines": self.lines_view(with_sha=True), "cited_senses": cited,
                      "facts": self.facts, "line_form": compact_form(self.line_form())}
        sha = K.sha256(r_material)
        known_ids = (self.evidence | set(self.lk.all_senses()) | ctx.reading_ids() | {f["id"] for f in self.facts} |
                     {s for w in self.m1["words"] for s in (x["sense_id"] for x in w["active_senses"])})
        review, _ = self.call("M5R", "M5R", prompt_m5r(self.pid, r_material, sha, self.rule_text), sha,
                              {"loci": self.loci, "known_ids": KnownIds(known_ids, ctx.sense_info)}, None)
        self.record["review"] = review
        findings = review["findings"]
        if findings:
            reqs = []
            for f in findings:
                reqs += self.replacement_requests(f.get("edit"))
                for d in ((f.get("edit") or {}).get("new") or {}).get("decisions") or []:
                    if d["how"] == "translate" and not self.lk.has_word(d["english"]):
                        reqs.append({"kind": "dictionary", "ref": K.ref_str(K.ref_key(d["ref"])), "word": d["english"],
                                     "pos": d["pos"], "form": None})
                    reqs += [{"kind": "dictionary", "ref": K.ref_str(K.ref_key(d["ref"])), "word": c["word"],
                              "pos": None, "form": None} for c in d["candidates_checked"] if not self.lk.has_word(c["word"])]
            block = consult(self.provider, self.lk, reqs, V_DICT_BUDGET)
            shown = [self.finding_view(f) for f in findings]
            sha = K.sha256({"findings": shown, "answers": block})
            touched = {r["ref"] for r in reqs} | {K.ref_str(K.ref_key(f["ref"])) for f in findings if f.get("ref")}
            rev, _ = self.call("M5V", "M5V", prompt_m5v(self.pid, shown, block, sha,
                                                        self.writer_context(full_loci=(), focus_refs=touched),
                                                        self.rule_text), sha,
                               {"finding_ids": [f["id"] for f in findings]}, None)
            self.apply_review(findings, rev["decisions"])
        self.finish()

    def line_form(self) -> dict:
        """The English facts of each verse's lines (sources/form_facts.english_facts): syllables and stress per word
        (CMU), per pāda through the slots, and the order facts. A missing module or CMU is recorded, not hidden."""
        out = {}
        verses = {v["locus"]: v for v in self.prepared["verses"]} if hasattr(self, "prepared") else {}
        try:
            ff = load_source("form_facts")
            for loc, st in self.states.items():
                fx = (verses.get(loc) or {}).get("form_facts") or {}
                out[loc] = {"primary": ff.english_facts(fx, st["primary"]), "second": ff.english_facts(fx, st.get("second"))}
        except Exception as e:
            return {loc: {"status": "missing_source", "error": f"{type(e).__name__}: {e}"} for loc in self.states}
        return out

    def cited_senses(self) -> dict:
        """{sense id: {text, head, pos}} of every sense the final decisions cite (milestone and publication read them)."""
        ctx = self.ctx()
        out = {}
        for st in self.states.values():
            for d in st["decisions"]:
                for sid in [d.get("sense_cited")] + [c for x in d["candidates_checked"] for c in x["cites"]]:
                    if sid and sid not in out:
                        i = ctx.sense_info(sid) or {}
                        out[sid] = {k: i.get(k) for k in ("text", "head", "pos")}
        return out

    def writer_context(self, full_loci=None, focus_refs=None) -> dict:
        """The compact, complete context of a fresh writer turn (C, D, V): the verses with one grammar line per word,
        M1's construal / forks / active senses (first sentence), the owner rows and precedents that apply, and the
        current lines with every decision and the texts of the senses they cite. Caps: GL_CAP, CONSTRUAL_CAP,
        SENSE_CAP, CITED_CAP, WHY_CAP characters (declared; the full texts are in the record). Decisions are given in
        full for the verses in `full_loci` (all by default) and the refs in `focus_refs`; every other decision as one
        line 'ref: english -> span (how, sense)'."""
        full_loci = set(self.loci if full_loci is None else full_loci)
        focus_refs = set(focus_refs or ())

        def dec(loc, d):
            if loc in full_loci or K.ref_str(K.ref_key(d["ref"])) in focus_refs:
                return compact_decision(d)
            return (f"{K.ref_str(K.ref_key(d['ref']))}: {d['english']} -> {d['span']!r} ({d['how']}"
                    + (f", {d['sense_cited']}" if d.get("sense_cited") else "") + ")")
        ctx = self.ctx()
        cited = {}
        for st in self.states.values():
            for d in st["decisions"]:
                for sid in [d.get("sense_cited")] + [c for x in d["candidates_checked"] for c in x["cites"]]:
                    if sid and sid not in cited:
                        cited[sid] = _cap((ctx.sense_info(sid) or {}).get("text"), CITED_CAP)
        m1 = self.m1 or {"verses": [], "forks": [], "words": [], "open": []}
        return {"verses": [{"locus": v["locus"], "text": v["text"],
                            "words": [f"{w['ref']['i']} {w['pada']}{' (closed class)' if w['closed'] else ''}: "
                                      f"{_cap(w['grammar_line'], GL_CAP)}" for w in v["words"]]}
                           for v in self.prepared["verses"]],
                "understanding": {
                    "construal": {v["locus"]: _cap(v["construal"], CONSTRUAL_CAP) for v in m1["verses"]},
                    "forks": {f["fork_id"]: f["chosen_option_ids"] for f in m1["forks"]},
                    "senses": {K.ref_str(K.ref_key(w["ref"])): [f"{s['sense_id']}: {_first_sentence(s['text'], SENSE_CAP)}"
                                                                for s in w["active_senses"]]
                               + (["rich"] if w.get("rich") else []) for w in m1["words"]},
                    "open": [f"{K.ref_str(K.ref_key(o['ref']))}: {_cap(o['question'], OPEN_CAP)}" for o in m1.get("open") or []]},
                "owner_rows": getattr(self, "owner_view", []), "decided": getattr(self, "decided", {}),
                "lines": [{"locus": loc, "primary": st["primary"], "second": st["second"],
                           "decisions": [dec(loc, d) for d in st["decisions"]]} for loc, st in self.states.items()],
                "cited_senses": cited}

    def sanskrit_side(self, r: dict) -> dict:
        """A missing_valid reading as the writer receives it: the word, the reading of the Sanskrit and the texts of
        its non-witness evidence. Never M4's validity_basis or witness ids (they carry the commentaries' wording)."""
        word = C.Ctx(self.prepared).word_of(r["ref"]) or {}
        options = {o["option_id"]: o.get("reading") for v in self.prepared["verses"] for f in v["forks"]
                   for o in f["options"]}
        texts = evidence_texts(self.prepared["layers"])
        ev = [{"id": e, "text": options.get(e) or texts.get(e)} for e in r["evidence_ids"] if e in options or e in texts]
        return {"id": r["id"], "ref": r["ref"], "word": word.get("pada") or word.get("stem"), "fork_id": r["fork_id"],
                "option_ids": r["option_ids"], "reading": r["reading"], "evidence": ev}

    def finding_view(self, f: dict) -> dict:
        """A finding as the writer reads it in M5V: the edit as the slots it changes (from -> to), the decisions it
        gives, a deleted second line, and its reasons — not two copies of the bundle."""
        out = {k: f[k] for k in ("id", "severity", "rule_id", "says", "evidence_ids")}
        out["ref"] = K.ref_str(K.ref_key(f["ref"])) if f.get("ref") else None
        e = f.get("edit")
        if e is None or e["locus"] not in self.states:
            out["edit"] = e
            return out
        ctx, st = self.ctx(), self.states[e["locus"]]
        view = {"locus": e["locus"], "reason_ids": e["reason_ids"]}
        for which in ("primary", "second"):
            if which in e["new"]:
                if e["new"][which] is None:
                    view[which] = "deleted"
                    continue
                before = C._slots(e["locus"], st.get(which), ctx)[0]
                after = C._slots(e["locus"], e["new"][which], ctx)[0]
                view[which] = {"line": e["new"][which]["line"],
                               "slots_changed": {i: f"{before.get(i)!r} -> {t!r}" for i, t in after.items()
                                                 if K.norm_ws(before.get(i) or "") != K.norm_ws(t)}}
        if e["new"].get("decisions"):
            view["decisions"] = [compact_decision(d) for d in e["new"]["decisions"]]
        out["edit"] = view
        return out

    def replacement_requests(self, edit: dict | None) -> list[dict]:
        """Dictionary requests for the content words an edit's new line adds to a word's slot (looked up before the
        writer decides, so a citation can be given)."""
        if not edit or "primary" not in edit.get("new", {}) or edit["locus"] not in self.states:
            return []
        ctx = self.ctx()
        before = C.aligned(edit["locus"], self.states[edit["locus"]], ctx)["primary"]
        after = C._slots(edit["locus"], edit["new"]["primary"], ctx)[0]
        out = []
        for i, text in after.items():
            old = set(C._tokens(before.get(i, "")))
            for t in C._tokens(text):
                if t not in old and t not in C.STOP:
                    out.append({"kind": "dictionary", "ref": f"{edit['locus']}#{i}", "word": t, "pos": None, "form": None})
        return out

    def lines_view(self, with_sha=False) -> list:
        return [{"locus": loc, **K.bundle(st), **({"base_sha256": K.bundle_sha(st)} if with_sha else {})}
                for loc, st in self.states.items()]

    def take(self, payload):
        """A writer turn's complete verses become the state; vocabulary it used without asking is looked up now,
        and those records are shown with the next correction turn."""
        self.states = {**self.states, **{v["locus"]: {"primary": v["primary"], "second": v["second"],
                                                     "decisions": v["decisions"]} for v in payload["verses"]}}
        self.states = {loc: self.states[loc] for loc in self.loci if loc in self.states}
        self.unasked = self.lookup_new_vocabulary()

    def lookup_new_vocabulary(self) -> str:
        """Code looks up vocabulary a writer turn used without having asked for it; the block shows it."""
        reqs = []
        for st in self.states.values():
            for d in st["decisions"]:
                rs = K.ref_str(K.ref_key(d["ref"]))
                if d["how"] == "translate" and not self.lk.has_word(d["english"]):
                    reqs.append({"kind": "dictionary", "ref": rs, "word": d["english"], "pos": d["pos"], "form": None})
                if d["how"] == "form" and d["english"] not in self.lk.formation:
                    reqs.append({"kind": "formation", "ref": rs, "form": d["english"], "parts": []})
                reqs += [{"kind": "dictionary", "ref": rs, "word": c["word"], "pos": None, "form": None}
                         for c in d["candidates_checked"] if not self.lk.has_word(c["word"])]
        block = consult(self.provider, self.lk, reqs, DICT_BUDGET * len(self.loci))
        self.lookup_line_words()
        return block

    def lookup_line_words(self) -> None:
        """Every English content word in the lines' slots (both lines, inside multi-word spans, the parts of a
        hyphenated word) that has no record yet is looked up, deduplicated, for the checks and the evidence; the
        records are not shown to the writer (the correction turn's size budget)."""
        ctx, reqs, seen = self.ctx(), [], set()
        for loc, st in self.states.items():
            for which, slots in C.aligned(loc, st, ctx).items():
                for i, text in slots.items():
                    for x in content_words(text):
                        if x not in seen and not self.lk.has_word(x):
                            seen.add(x)
                            reqs.append({"kind": "dictionary", "ref": f"{loc}#{i}", "word": x, "pos": None, "form": None})
        consult(self.provider, self.lk, reqs, DICT_BUDGET * len(self.loci))

    def fix_loop(self, after: str):
        """Turn C: only on hard errors (CRITIQUE_2 N3), with the facts when there are any; at most MAX_FIX rounds;
        exhausted errors block the passage."""
        for n in range(1, MAX_FIX + 2):
            ctx = self.ctx()
            self.hard = C.hard_errors(self.states, ctx)
            if not self.hard:
                return
            if n > MAX_FIX:
                self.record["hard_errors"] = self.hard
                raise Blocked(f"hard errors remain after {MAX_FIX} correction round(s): {[e['msg'] for e in self.hard][:5]}")
            facts = C.writer_facts(self.states, ctx)
            block = self.unasked
            bad = {e["locus"] for e in self.hard}
            form = {loc: f for loc, f in compact_form(self.line_form()).items() if loc in bad}
            sha = K.sha256({"errors": self.hard, "facts": facts, "answers": block, "form": form})
            cctx = self.verse_ctx(answer_ids=[e["id"] for e in self.hard] + [f["id"] for f in facts],
                                  required_loci=sorted({e["locus"] for e in self.hard}, key=locus_key))
            c, _ = self.call(f"M2C{after}{n}", "M2C", prompt_m2c(self.pid, self.hard, facts, block, sha, form,
                                                                  self.writer_context(full_loci=bad), self.rule_text),
                             sha, cctx, None)
            self.record.setdefault("corrections", []).append({"after": after, "round": n, "errors": len(self.hard),
                                                              "answers": c["answers"]})
            self.take(c)

    def apply_review(self, findings, decisions):
        """Code applies the accepted edits atomically. If code rejects any accepted edit, one repair turn (M5X, a
        fresh compact writer call) gets the findings, the rejected edits and code's errors and returns corrected
        edits, applied atomically once more. Whatever still fails keeps the line as it was (it passes the hard
        checks) and is reported in open_findings; it does not block the passage (run ch7-v3, 2026-11-11)."""
        by = {f["id"]: f for f in findings}
        cites = {d["finding_id"]: self._cites(d.get("cites")) for d in decisions}
        edits, declined = [], []
        for d in decisions:
            f = by[d["finding_id"]]
            if not d["accepted"]:
                declined.append({"finding_id": f["id"], "severity": f["severity"], "why": d["why"]})
            elif f["edit"] is None:
                # nothing to apply: the writer agreed with a finding that proposes no change to the line (the contract
                # requires an edit for S1/S2, so this is S3 or evidence-only); recorded, never blocking
                declined.append({"finding_id": f["id"], "severity": f["severity"], "why": "acknowledged; no edit: " + d["why"]})
            else:
                edits.append({"edit": f["edit"], "finding_id": f["id"], "cites": cites.get(f["id"])})
        self.states, results = C.apply_edits(self.states, edits, self.ctx())
        self.lookup_new_vocabulary()
        self.record["edits"] = results
        rejected = [r for r in results if not r["applied"]]
        if rejected:
            rejected = self.repair(by, rejected)
        self.record["open_findings"] = [{"finding_id": r["finding_id"], "severity": by[r["finding_id"]]["severity"],
                                         "locus": (by[r["finding_id"]].get("edit") or {}).get("locus"),
                                         "why": r.get("why") or "edit rejected by code", "errors": r["errors"]}
                                        for r in rejected]
        done = [r for r in self.record["edits"] + (self.record.get("repair") or {}).get("results", []) if r["applied"]]
        self.record["needs_cite"] = [n for r in done for n in r["resynced"] if n.get("needs_cite")]
        self.record["declined_findings"] = declined

    @staticmethod
    def _cites(cs) -> dict:
        return {K.ref_str(K.ref_key(c["ref"])): {"english": c["english"], "sense_cited": c["sense_cited"]} for c in cs or []}

    def repair(self, by: dict, rejected: list[dict]) -> list[dict]:
        """One repair round (M5X). Returns the results that still failed (each with its finding id and errors)."""
        loci = sorted({by[r["finding_id"]]["edit"]["locus"] for r in rejected}, key=locus_key)
        items = [{"finding": self.finding_view(by[r["finding_id"]]), "errors": r["errors"]} for r in rejected]
        verses = [{"locus": loc, **K.bundle(self.states[loc]), "base_sha256": K.bundle_sha(self.states[loc])} for loc in loci]
        both = {f["fork_id"]: f["chosen_option_ids"] for f in self.m1["forks"] if len(f["chosen_option_ids"]) >= 2}
        forks = [{"fork_id": f["fork_id"], "ref": K.ref_str(K.ref_key(f["ref"])), "option_ids": both[f["fork_id"]],
                  "options": {o["option_id"]: o.get("reading") for o in f["options"] if o["option_id"] in both[f["fork_id"]]},
                  "why_open": f.get("why_open")}
                 for v in self.prepared["verses"] if v["locus"] in loci for f in v["forks"] if f["fork_id"] in both]
        sha = K.sha256({"items": items, "verses": verses, "forks": forks})
        ids = [r["finding_id"] for r in rejected]
        x, _ = self.call("M5X", "M5X", prompt_m5x(self.pid, items, verses, forks, "", sha,
                                                  self.writer_context(full_loci=loci), self.rule_text), sha,
                         {"finding_ids": ids, "loci": self.loci}, None)
        reqs = [q for r in x["repairs"] for q in self.replacement_requests(r["edit"])]
        consult(self.provider, self.lk, reqs, V_DICT_BUDGET)
        edits = [{"edit": r["edit"], "finding_id": r["finding_id"], "cites": self._cites(r.get("cites"))}
                 for r in x["repairs"] if r["edit"] is not None]
        self.states, results = C.apply_edits(self.states, edits, self.ctx())
        self.lookup_new_vocabulary()
        self.record["repair"] = {"repairs": x["repairs"], "results": results}
        failed = [{"finding_id": r["finding_id"], "errors": r["errors"], "why": "repaired edit rejected by code"}
                  for r in results if not r["applied"]]
        failed += [{"finding_id": r["finding_id"], "errors": [], "why": "withdrawn by the writer: " + r["why"]}
                   for r in x["repairs"] if r["edit"] is None]
        return failed

    def finish(self):
        ctx = self.ctx()
        self.hard = C.hard_errors(self.states, ctx)
        self.facts = C.writer_facts(self.states, ctx)
        self.record["hard_errors"] = self.hard
        self.record["facts"] = self.facts
        self.record["cited_senses"] = self.cited_senses()
        rows, refused = L.rows_from_state(self.prepared, self.states, self.m1, self.hard, self.run)
        open_loci = {f["locus"] for f in self.record.get("open_findings") or [] if f.get("locus")}
        for r in rows:                     # a verse with an open finding: written, but never a binding precedent
            if r["occurrence"].split("#")[0] in open_loci:
                r["provisional"] = True
        self.rows = rows
        self.record["library"] = {"rows": len(rows), "refused": refused,
                                  "provisional": sum(1 for r in rows if r.get("provisional"))}
        # only hard errors in the final state block; open findings are reported (the line kept passes every check)
        self.record["status"] = "blocked" if self.hard else "committed"
        if self.hard:
            self.record["blocked"] = "hard errors remain in the final state; no library rows written"
            return
        L.RunLibrary(self.run_dir).add_passage(self.loci, rows)


def run_passage(loci, run, provider, model, **kw) -> Passage:
    return Passage(loci, run, provider, model, **kw).run_loop()


# ------------------------------------------------------------------ chapter-end and book-end consistency
def prompt_cc(scope, listing, lines, sha) -> str:
    return (f"CALL CC — CONSISTENCY ({scope}). Each key below (lexeme | sense | construction) is rendered in more than "
            f"one way, with no recorded difference of sense. For each, decide: unify (give the edits that make the "
            f"renderings one), or distinct (the senses differ: give the edits that record the different sense ids in "
            f"the decisions). Edits use the verse bundles and base_sha256 shown; reason_ids name the key and anything "
            f"recorded on purpose an edit removes.\nKEYS:\n{_j(listing)}\n\nVERSES:\n{_j(lines)}\n\n"
            + K.contract_text("CC", scope, sha, K.CC))


def consistency_pass(scope: str, passages: list[Passage], rows: list[dict], model, store_dir: Path,
                     retry: bool = False) -> dict:
    """List keys rendered differently (library.consistency_listing); if any, one call decides; edits go through
    checks.apply_edits per passage, are re-checked, and the passages' run-library rows are rewritten."""
    listing = L.consistency_listing(rows)
    rep = {"scope": scope, "listing": listing, "applied": [], "rejected": []}
    if not listing:
        return rep
    occ_loci = {o.split("#")[0] for k in listing for r in k["renderings"] for o in r["occurrences"]}
    by_locus = {loc: p for p in passages for loc in p.loci}
    lines = [{"locus": loc, **K.bundle(by_locus[loc].states[loc]), "base_sha256": K.bundle_sha(by_locus[loc].states[loc])}
             for loc in sorted(occ_loci, key=locus_key) if loc in by_locus]
    sha = K.sha256({"listing": listing, "lines": lines})
    store = S.CallStore(store_dir)
    res = S.run_call(store, seq=1, call_id="CC", stage="CC", prompt=prompt_cc(scope, listing, lines, sha),
                     deps={"input_sha256": sha}, thread_in=None, model=model, retry=retry, meta={"passage": scope},
                     validate=lambda raw: K.validate_answer(raw, "CC", scope, sha,
                                                            {"key_ids": [k["key_id"] for k in listing],
                                                             "loci": {x["locus"] for x in lines}}),
                     correction=lambda errs: correction_prompt("CC", scope, sha, errs))
    store.commit(1)
    rep["decisions"] = res.payload["items"]
    for p in passages:
        edits = [{"edit": e, "finding_id": it["key_id"]} for it in res.payload["items"] for e in it["edits"]
                 if e["locus"] in p.loci]
        if not edits:
            continue
        p.states, results = C.apply_edits(p.states, edits, p.ctx())
        rep["applied"] += [r for r in results if r["applied"]]
        rep["rejected"] += [r for r in results if not r["applied"]]
        p.finish()
        p.record["consistency"] = {"scope": scope, "results": results}
        p.save()
    S.write_atomic(store_dir / "report.json", json.dumps(rep, ensure_ascii=False, indent=1))
    return rep
