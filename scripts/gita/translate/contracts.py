"""The shared schema of the passage loop (DESIGN v2 §1; CRITIQUE_1_engineering items 5-7): word references,
the answer envelope, each call's payload, renderings, `slotted` parsing and edits. Plain Python validation.

Specification
-------------
WordRef = {"locus": str, "i": int >= 0, "member_path": [int >= 0, ...]}; `ref_key(ref)` -> (locus, i, path).

Every model answer is one JSON object
    {"schema_version": SCHEMA_VERSION, "stage": <stage>, "passage_id": <"7.1-7.3">, "input_sha256": <hex>,
     "payload": {...}}
`read_answer(raw, stage, passage_id, input_sha256, spec)` -> (payload | None, errors). Unknown keys are
rejected at every level; every key in a spec is required (a nullable value is written `Null(...)`, an optional
key `Opt(...)`). Coverage (every required verse / word / fork / finding exactly once, no unknown or duplicate
reference) is checked by the `check_*` functions below, which take the context code knows and return errors.

A rendering: primary = {line, slotted, reading_ids}; second = null | {line, slotted, fork_ids, reading_ids}.
`slotted` is the line with each Sanskrit word's English in a slot `{i:english}`; text outside slots is English
the grammar needs (articles, "of", punctuation). `parse_slotted` -> (slots {i: text}, bare line, errors): every
content word exactly once, a closed-class word at most once, no unknown index, no duplicate, no stray brace, and
the slots joined equal the line (whitespace-normalised).

An edit: {id, locus, base_sha256, old, new, reason_ids}; `old` and `new` carry some of the keys primary /
second / decisions of the verse bundle; `new.second: null` deletes the second line.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

SCHEMA_VERSION = "gita-session/2"
STAGES = ("M1", "M2A", "M2B", "M2C", "M2D", "M4", "M5R", "M5V", "M5X", "CC")
MAX_CANDIDATES = 3                       # CRITIQUE_2 N2: at most three candidates per word


# ------------------------------------------------------------------ spec language
class Opt:
    """An optional key."""
    def __init__(self, spec):
        self.spec = spec


class Null:
    """A value that may be null."""
    def __init__(self, spec):
        self.spec = spec


class Enum:
    def __init__(self, *values):
        self.values = values


REF = "WordRef"
STR, INT, BOOL = str, int, bool


def validate(v, spec, path: str = "payload") -> list[str]:
    """Errors of value `v` against `spec` (types, exact keys, enum values)."""
    if isinstance(spec, Null):
        return [] if v is None else validate(v, spec.spec, path)
    if isinstance(spec, Opt):
        return validate(v, spec.spec, path)
    if spec == REF:
        return ref_errors(v, path)
    if isinstance(spec, Enum):
        return [] if v in spec.values else [f"{path}: {v!r} is not one of {list(spec.values)}"]
    if spec is BOOL:
        return [] if isinstance(v, bool) else [f"{path}: expected true/false, got {type(v).__name__}"]
    if spec is INT:
        return [] if isinstance(v, int) and not isinstance(v, bool) else [f"{path}: expected an integer"]
    if spec is STR:
        return [] if isinstance(v, str) else [f"{path}: expected a string, got {type(v).__name__}"]
    if isinstance(spec, list):
        if not isinstance(v, list):
            return [f"{path}: expected a list, got {type(v).__name__}"]
        return [e for k, x in enumerate(v) for e in validate(x, spec[0], f"{path}[{k}]")]
    if isinstance(spec, dict):
        if not isinstance(v, dict):
            return [f"{path}: expected an object, got {type(v).__name__}"]
        errs = [f"{path}: unknown field {k!r}" for k in v if k not in spec]
        for k, s in spec.items():
            if k not in v:
                if not isinstance(s, Opt):
                    errs.append(f"{path}: missing field {k!r}")
                continue
            errs += validate(v[k], s, f"{path}.{k}")
        return errs
    raise TypeError(f"bad spec {spec!r}")


def render(spec) -> str:
    """A readable example of a spec for the prompt's contract, generated so prompt and checks agree. JSON, except
    that 'X | null' means X or null, a key ending in '?' is optional, and "a|b" lists the allowed values."""
    if isinstance(spec, Null):
        return f"{render(spec.spec)} | null"
    if isinstance(spec, Opt):
        return render(spec.spec)
    if spec == REF:
        return '{"locus": "7.1", "i": 0, "member_path": []}'
    if isinstance(spec, Enum):
        return json.dumps("|".join(spec.values), ensure_ascii=False)
    if spec is BOOL:
        return "true"
    if spec is INT:
        return "0"
    if spec is STR:
        return '""'
    if isinstance(spec, list):
        return f"[{render(spec[0])}]"
    return "{" + ", ".join(f'"{k}{"?" if isinstance(s, Opt) else ""}": {render(s)}' for k, s in spec.items()) + "}"


def contract_text(stage: str, passage_id: str, input_sha256: str, spec) -> str:
    return ("Return only one JSON object, exactly in this shape (every key is required unless marked '?'; "
            "'X | null' means X or null; \"a|b\" means one of the values; no other keys at any level):\n"
            f'{{"schema_version": "{SCHEMA_VERSION}", "stage": "{stage}", "passage_id": "{passage_id}", '
            f'"input_sha256": "{input_sha256}", "payload": {render(spec)}}}')


# ------------------------------------------------------------------ references
def ref_errors(v, path: str = "ref") -> list[str]:
    if not isinstance(v, dict):
        return [f"{path}: a WordRef must be an object"]
    errs = [f"{path}: unknown field {k!r}" for k in v if k not in ("locus", "i", "member_path")]
    if not isinstance(v.get("locus"), str):
        errs.append(f"{path}.locus: expected a string")
    if not (isinstance(v.get("i"), int) and not isinstance(v.get("i"), bool) and v["i"] >= 0):
        errs.append(f"{path}.i: expected an integer >= 0")
    mp = v.get("member_path")
    if not (isinstance(mp, list) and all(isinstance(x, int) and not isinstance(x, bool) and x >= 0 for x in mp)):
        errs.append(f"{path}.member_path: expected a list of integers >= 0")
    return errs


def word_ref(locus: str, i: int, member_path=()) -> dict:
    return {"locus": locus, "i": int(i), "member_path": [int(x) for x in member_path]}


def ref_key(ref: dict) -> tuple:
    return (ref["locus"], ref["i"], tuple(ref.get("member_path") or ()))


def ref_str(ref) -> str:
    """'7.1#4' or '7.1#1.0' (word 1, member 0)."""
    loc, i, path = ref if isinstance(ref, tuple) else ref_key(ref)
    return f"{loc}#{i}" + ("." + ".".join(map(str, path)) if path else "")


def word_of_ref_str(s: str) -> str:
    """The top-level word of a ref string: '7.1#1.0' -> '7.1#1'."""
    loc, _, rest = s.partition("#")
    return f"{loc}#{rest.split('.')[0]}"


# ------------------------------------------------------------------ hashing
def canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256(obj) -> str:
    data = obj if isinstance(obj, str) else canonical(obj)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def norm_ws(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s or "").split())


# ------------------------------------------------------------------ the envelope
def parse_json(raw: str) -> tuple[object | None, list[str]]:
    """The JSON object in an answer: the whole text, or the text inside one ```json fence."""
    t = (raw or "").strip()
    m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", t, re.S)
    if m:
        t = m.group(1)
    if not t:
        return None, ["empty answer"]
    try:
        return json.loads(t), []
    except json.JSONDecodeError:
        a, b = t.find("{"), t.rfind("}")
        if 0 <= a < b:
            try:
                return json.loads(t[a:b + 1]), []
            except json.JSONDecodeError as e:
                return None, [f"invalid JSON: {e}"]
        return None, ["no JSON object in the answer"]


def read_answer(raw: str, stage: str, passage_id: str, input_sha256: str, spec) -> tuple[dict | None, list[str]]:
    obj, errs = parse_json(raw)
    if errs:
        return None, errs
    if not isinstance(obj, dict):
        return None, ["the answer is not a JSON object"]
    env = {"schema_version": STR, "stage": STR, "passage_id": STR, "input_sha256": STR, "payload": dict}
    errs = [f"envelope: unknown field {k!r}" for k in obj if k not in env]
    errs += [f"envelope: missing field {k!r}" for k in env if k not in obj]
    if errs:
        return None, errs
    for k, want in (("schema_version", SCHEMA_VERSION), ("stage", stage), ("passage_id", passage_id),
                    ("input_sha256", input_sha256)):
        if obj[k] != want:
            errs.append(f"envelope: {k} is {obj[k]!r}, expected {want!r}")
    errs += validate(obj["payload"], spec)
    return (obj["payload"] if not errs else None), errs


# ------------------------------------------------------------------ payload specs
EVIDENCE_IDS = [STR]

M1 = {"verses": [{"locus": STR, "construal": STR,
                  "relations": [{"ref": REF, "head": Null(REF), "relation": STR}]}],
      "forks": [{"fork_id": STR, "chosen_option_ids": [STR], "warrant": STR, "evidence_ids": EVIDENCE_IDS}],
      "words": [{"ref": REF, "active_senses": [{"sense_id": STR, "text": STR, "evidence_ids": EVIDENCE_IDS}],
                 "root_image": Null(STR), "names_by": Null(STR), "rich": BOOL}],
      "open": [{"ref": REF, "question": STR, "blocking": BOOL}],
      "usage_requests": Opt([REF])}

M2A = {"words": [{"ref": REF, "senses": [STR], "english_form": {"pos": STR, "form": STR},
                  "root_image": Null(STR), "register": STR, "candidates": [STR],
                  "formations": [{"form": STR, "parts": [STR]}], "phrases": [STR]}]}

PRIMARY = {"line": STR, "slotted": STR, "reading_ids": [STR]}
SECOND = Null({"line": STR, "slotted": STR, "fork_ids": [STR], "reading_ids": [STR]})
CANDIDATE = {"word": STR, "sense_lacking": Null(STR), "wrong_sense_brought": Null(STR), "cites": [STR]}
DECISION = {"ref": REF, "senses": [STR], "span": STR, "how": Enum("translate", "form", "keep"), "english": STR,
            "pos": STR, "sense_cited": Null(STR), "candidates_checked": [CANDIDATE], "why": STR}
VERSE = {"locus": STR, "primary": PRIMARY, "second": SECOND, "decisions": [DECISION]}

M2B = {"verses": [VERSE]}
M2C = {"verses": [VERSE], "answers": [{"id": STR, "disposition": Enum("kept", "changed"), "why": STR}]}
M2D = {"verses": [VERSE], "placements": [{"reading_id": STR, "placed": Enum("primary", "second", "rejected"),
                                          "why": STR}]}

# M4 classifies every reading a witness advocates (after the first real run, 2026-11-11): held by the line,
# missing_valid (the Sanskrit itself supports it: `evidence_ids` must include a non-witness id — grammar, morpheme,
# lexical, usage evidence or a fork option — or code moves it to doctrinal), or doctrinal. `reading` states the
# reading in terms of the Sanskrit word, with no commentator named; only it and its evidence reach the writer.
M4 = {"readings": [{"id": STR, "ref": REF, "fork_id": Null(STR), "option_ids": Null([STR]),
                    "status": Enum("held", "missing_valid", "doctrinal"), "reading": STR, "evidence_ids": [STR],
                    "witness_ids": [STR], "validity_basis": STR}]}

BUNDLE_PART = {"primary": Opt(PRIMARY), "second": Opt(SECOND), "decisions": Opt([DECISION])}
EDIT = {"id": STR, "locus": STR, "base_sha256": STR, "old": BUNDLE_PART, "new": BUNDLE_PART, "reason_ids": [STR]}

M5R = {"findings": [{"id": STR, "severity": Enum("S1", "S2", "S3"), "rule_id": STR, "ref": Null(REF), "says": STR,
                     "evidence_ids": [STR], "edit": Null(EDIT)}],
       "scores": [{"locus": STR, "fidelity": INT, "english": INT}]}
# cites: for an accepted edit that changes a word's English without giving its decision, the headword and the
# dictionary sense the new English relies on (from the records code looked up); otherwise code marks it needs_cite.
M5V = {"decisions": [{"finding_id": STR, "accepted": BOOL, "why": STR,
                      "cites": Opt([{"ref": REF, "english": STR, "sense_cited": Null(STR)}])}]}
CC = {"items": [{"key_id": STR, "verdict": Enum("unify", "distinct"), "why": STR, "edits": [EDIT]}]}
# M5X, the repair turn (after run ch7-v3): for each accepted finding whose edit code rejected, a corrected edit
# against the current base_sha256, or null to withdraw it (the finding then stays open; the line is kept).
M5X = {"repairs": [{"finding_id": STR, "edit": Null(EDIT), "why": STR,
                    "cites": Opt([{"ref": REF, "english": STR, "sense_cited": Null(STR)}])}]}

SPECS = {"M1": M1, "M2A": M2A, "M2B": M2B, "M2C": M2C, "M2D": M2D, "M4": M4, "M5R": M5R, "M5V": M5V, "M5X": M5X,
         "CC": CC}


# ------------------------------------------------------------------ coverage
def exact_cover(items, key, required: set, allowed: set | None, what: str) -> list[str]:
    """Every required key exactly once; nothing outside `allowed` (default: required); no duplicate."""
    allowed = required if allowed is None else allowed
    seen, errs = set(), []
    for x in items:
        k = key(x)
        if k not in allowed:
            errs.append(f"unknown {what} {k!r}")
        elif k in seen:
            errs.append(f"duplicate {what} {k!r}")
        seen.add(k)
    errs += [f"missing {what} {k!r}" for k in sorted(required - seen, key=str)]
    return errs


def _rk(x):
    return ref_str(ref_key(x["ref"]))


def check_m1(p: dict, ctx: dict) -> list[str]:
    """ctx: loci, content_refs {ref_str}, all_refs {ref_str}, forks {fork_id: {option ids}}, evidence_ids."""
    errs = exact_cover(p["verses"], lambda v: v["locus"], set(ctx["loci"]), None, "verse")
    errs += exact_cover(p["forks"], lambda f: f["fork_id"], set(ctx["forks"]), None, "fork")
    errs += exact_cover(p["words"], _rk, set(ctx["content_refs"]), set(ctx["all_refs"]), "word")
    ev = ctx["evidence_ids"]
    for f in p["forks"]:
        opts = ctx["forks"].get(f["fork_id"], set())
        if not f["chosen_option_ids"]:
            errs.append(f"fork {f['fork_id']}: no option chosen")
        errs += [f"fork {f['fork_id']}: unknown option {o!r}" for o in f["chosen_option_ids"] if o not in opts]
        errs += [f"fork {f['fork_id']}: evidence id {e!r} does not resolve" for e in f["evidence_ids"] if e not in ev]
    for w in p["words"]:
        ids = [s["sense_id"] for s in w["active_senses"]]
        if not ids:
            errs.append(f"word {_rk(w)}: no active sense")
        if len(ids) != len(set(ids)):
            errs.append(f"word {_rk(w)}: duplicate sense id")
        for s in w["active_senses"]:
            errs += [f"word {_rk(w)} sense {s['sense_id']}: evidence id {e!r} does not resolve"
                     for e in s["evidence_ids"] if e not in ev]
    for v in p["verses"]:
        for r in v["relations"]:
            for x in (r["ref"], r["head"]):
                if x is not None and ref_str(ref_key(x)) not in ctx["all_refs"]:
                    errs.append(f"verse {v['locus']}: relation names unknown word {ref_str(ref_key(x))}")
    for o in p["open"]:
        if _rk(o) not in ctx["all_refs"]:
            errs.append(f"open question on unknown word {_rk(o)}")
    for r in p.get("usage_requests") or []:
        if ref_str(ref_key(r)) not in ctx["all_refs"]:
            errs.append(f"usage request for unknown word {ref_str(ref_key(r))}")
    return errs


def check_m2a(p: dict, ctx: dict) -> list[str]:
    """ctx: required_refs (content words without a fixed precedent), allowed_refs, senses {ref_str: {ids}}."""
    errs = exact_cover(p["words"], _rk, set(ctx["required_refs"]), set(ctx["allowed_refs"]), "word")
    for w in p["words"]:
        known = ctx["senses"].get(_rk(w))
        if not w["senses"]:
            errs.append(f"word {_rk(w)}: no sense named")
        if known is not None:
            errs += [f"word {_rk(w)}: sense {s!r} is not one of M1's active senses" for s in w["senses"] if s not in known]
        if len(w["candidates"]) > MAX_CANDIDATES:
            errs.append(f"word {_rk(w)}: {len(w['candidates'])} candidates (at most {MAX_CANDIDATES})")
    return errs


def check_verses(p: dict, ctx: dict) -> list[str]:
    """Shape and coverage of B/C/D verses (line-level checks are checks.py): every verse once (C and D: every verse
    in ctx['required_loci'], any other verse of the passage at most once); decisions cover every content word exactly
    once (members allowed); decision senses are M1's."""
    required = set(ctx["required_loci"]) if "required_loci" in ctx else set(ctx["loci"])
    errs = exact_cover(p["verses"], lambda v: v["locus"], required, set(ctx["loci"]), "verse")
    for v in p["verses"]:
        loc = v["locus"]
        req = {r for r in ctx["content_refs"] if r.startswith(loc + "#")}
        allowed = {r for r in ctx["all_refs"] if r.startswith(loc + "#")}
        errs += [f"{loc}: {e}" for e in exact_cover(v["decisions"], _rk, req, allowed, "decision")]
        for d in v["decisions"]:
            known = ctx["senses"].get(_rk(d))
            if not d["senses"]:
                errs.append(f"{loc}: decision {_rk(d)} names no sense")
            if known is not None:
                errs += [f"{loc}: decision {_rk(d)}: sense {s!r} is not one of M1's" for s in d["senses"] if s not in known]
    return errs


def check_m2c(p: dict, ctx: dict) -> list[str]:
    """ctx adds answer_ids: every hard error and fact shown, answered exactly once."""
    return check_verses(p, ctx) + exact_cover(p["answers"], lambda a: a["id"], set(ctx["answer_ids"]), None, "answer")


def check_m2d(p: dict, ctx: dict) -> list[str]:
    """ctx adds missing_readings {id: fork_id | None}: each placed once; a reading without a fork in the primary
    line or rejected (CRITIQUE_2 N5)."""
    errs = check_verses(p, ctx)
    errs += exact_cover(p["placements"], lambda a: a["reading_id"], set(ctx["missing_readings"]), None, "placement")
    for a in p["placements"]:
        if a["placed"] == "second" and ctx["missing_readings"].get(a["reading_id"]) is None:
            errs.append(f"reading {a['reading_id']} has no grammatical fork: it goes in the primary line or is rejected")
    return errs


def check_m4(p: dict, ctx: dict) -> list[str]:
    """ctx: all_refs, forks {fork_id: options}, witness_ids (every one accounted for by some reading, none
    unknown), evidence_ids (the non-witness ids of the material), names (a regex of commentator names, optional).
    Evidence ids must resolve (to material evidence, a fork option or a witness). Whether a missing_valid reading
    has non-witness support is code's demotion step (session), not a contract error."""
    errs = exact_cover(p["readings"], lambda r: r["id"], {r["id"] for r in p["readings"]}, None, "reading id")
    options = {o for opts in ctx["forks"].values() for o in opts}
    resolvable = set(ctx.get("evidence_ids") or ()) | options | set(ctx["witness_ids"])
    names = ctx.get("names")
    used = set()
    for r in p["readings"]:
        if _rk(r) not in ctx["all_refs"]:
            errs.append(f"reading {r['id']}: unknown word {_rk(r)}")
        if r["id"] in ctx.get("reserved_ids", ()):
            errs.append(f"reading {r['id']}: the id is already a fork option id")
        if r["fork_id"] is not None:
            if r["fork_id"] not in ctx["forks"]:
                errs.append(f"reading {r['id']}: unknown fork {r['fork_id']!r}")
            else:
                errs += [f"reading {r['id']}: unknown option {o!r}" for o in r["option_ids"] or []
                         if o not in ctx["forks"][r["fork_id"]]]
        elif r["option_ids"]:
            errs.append(f"reading {r['id']}: option_ids without a fork_id")
        if not r["witness_ids"]:
            errs.append(f"reading {r['id']}: no witness")
        errs += [f"reading {r['id']}: evidence id {e!r} does not resolve" for e in r["evidence_ids"] if e not in resolvable]
        if names is not None and r["status"] == "missing_valid" and names.search(r["reading"]):
            errs.append(f"reading {r['id']}: `reading` names a commentator; state the reading of the Sanskrit word only")
        used.update(r["witness_ids"])
    errs += [f"unknown witness id {w!r}" for w in sorted(used - set(ctx["witness_ids"]))]
    errs += [f"witness {w!r} is not accounted for by any reading" for w in sorted(set(ctx["witness_ids"]) - used)]
    return errs


def check_m5r(p: dict, ctx: dict) -> list[str]:
    """ctx: loci, known_ids (ids a finding may cite)."""
    errs = exact_cover(p["findings"], lambda f: f["id"], {f["id"] for f in p["findings"]}, None, "finding id")
    errs += exact_cover(p["scores"], lambda s: s["locus"], set(ctx["loci"]), None, "score")
    for s in p["scores"]:
        for k in ("fidelity", "english"):
            if not 1 <= s[k] <= 5:
                errs.append(f"score {s['locus']}.{k} = {s[k]} is outside 1-5")
    for f in p["findings"]:
        errs += [f"finding {f['id']}: evidence id {e!r} does not resolve" for e in f["evidence_ids"]
                 if e not in ctx["known_ids"]]
        if f["edit"] is not None and f["edit"]["locus"] not in ctx["loci"]:
            errs.append(f"finding {f['id']}: edit for unknown verse {f['edit']['locus']!r}")
        if f["edit"] is None and f["severity"] in ("S1", "S2"):
            errs.append(f"finding {f['id']}: an {f['severity']} finding must carry the edit that fixes the line "
                        f"(else it is S3)")
    return errs


def check_m5v(p: dict, ctx: dict) -> list[str]:
    return exact_cover(p["decisions"], lambda d: d["finding_id"], set(ctx["finding_ids"]), None, "finding")


def check_m5x(p: dict, ctx: dict) -> list[str]:
    """ctx: finding_ids (the accepted findings whose edits were rejected), loci."""
    errs = exact_cover(p["repairs"], lambda x: x["finding_id"], set(ctx["finding_ids"]), None, "repair")
    for x in p["repairs"]:
        if x["edit"] is not None and x["edit"]["locus"] not in ctx["loci"]:
            errs.append(f"repair {x['finding_id']}: edit for unknown verse {x['edit']['locus']!r}")
    return errs


def check_cc(p: dict, ctx: dict) -> list[str]:
    errs = exact_cover(p["items"], lambda x: x["key_id"], set(ctx["key_ids"]), None, "key")
    for x in p["items"]:
        errs += [f"key {x['key_id']}: edit for a verse outside the listing {e['locus']!r}" for e in x["edits"]
                 if e["locus"] not in ctx["loci"]]
    return errs


CHECKS = {"M1": check_m1, "M2A": check_m2a, "M2B": check_verses, "M2C": check_m2c, "M2D": check_m2d,
          "M4": check_m4, "M5R": check_m5r, "M5V": check_m5v, "M5X": check_m5x, "CC": check_cc}


def validate_answer(raw: str, stage: str, passage_id: str, input_sha256: str, ctx: dict) -> tuple[dict | None, list[str]]:
    """The envelope, the payload spec and the stage's coverage check."""
    p, errs = read_answer(raw, stage, passage_id, input_sha256, SPECS[stage])
    if errs:
        return None, errs
    errs = CHECKS[stage](p, ctx)
    return (p if not errs else None), errs


# ------------------------------------------------------------------ slotted
SLOT = re.compile(r"\{(\d+):([^{}]*)\}")


def parse_slotted(slotted: str, line: str, content: set[int], closed: set[int]) -> tuple[dict, list[str]]:
    """(slots {i: text}, errors). Content words exactly once, closed-class at most once, no other index."""
    errs, slots = [], {}
    for m in SLOT.finditer(slotted or ""):
        i = int(m.group(1))
        if i not in content and i not in closed:
            errs.append(f"unknown slot index {i}")
        elif i in slots:
            errs.append(f"duplicate slot index {i}")
        else:
            slots[i] = m.group(2)
            if i in content and not m.group(2).strip():
                errs.append(f"word {i} has an empty slot (a content word must be rendered)")
    rest = SLOT.sub("", slotted or "")
    if "{" in rest or "}" in rest:
        errs.append("a brace outside a well-formed {i:text} slot")
    errs += [f"word {i} has no slot" for i in sorted(content - set(slots))]
    bare = SLOT.sub(lambda m: m.group(2), slotted or "")
    if norm_ws(bare) != norm_ws(line):
        errs.append("the slotted line joined does not equal the line")
    if "\n" in (line or "").strip():
        errs.append("several lines in one line")
    return slots, errs


def bundle(v: dict) -> dict:
    """The verse rendering + decision bundle an edit is made against."""
    return {"primary": v["primary"], "second": v["second"], "decisions": v["decisions"]}


def bundle_sha(v: dict) -> str:
    return sha256(bundle(v))
