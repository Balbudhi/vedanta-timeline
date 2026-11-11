"""Checkpoints of model calls (DESIGN v2 §6; CRITIQUE_1_engineering item 7): every call is persisted before it is
dispatched, its raw answer and usage are saved before parsing, and a resumed run reuses a validated call only
when its request, thread and dependencies are unchanged.

Specification
-------------
States: prepared -> dispatched -> received -> validated -> committed; failed; outcome_unknown.
A checkpoint (calls/<seq>-<call_id>.json):
  {seq, call_id, stage, request_sha256, deps {input_sha256, source_sha256, policy_sha256, library_sha256, ...},
   model {settings}, thread_in, thread_out, state, attempts [{n, prompt_file, prompt_sha256, thread_in, state,
   raw_file, usage, seconds, errors, thread_out}], payload, payload_sha256, errors, history [[state, unix time]]}
run_call(store, seq=, call_id=, stage=, prompt=, deps=, thread_in=, model=, validate=, correction=,
         max_corrections=1, retry=False, meta=None, reuse_only=False) -> CallResult(payload, thread, ckpt, reused)
  reuse_only: return a matching validated checkpoint or raise Blocked; never invalidate, never call (rebuilding
  passages for the book-end pass).
  model.call(prompt, thread, meta) -> Reply; meta = {**meta, seq, call_id, stage, attempt}.
  - A checkpoint at `seq` with another call_id, request hash, thread_in, deps or model settings is stale: it and
    every later checkpoint of the passage move to calls/stale/<time>/ (descendants invalidated), and the call
    is made afresh.
  - validated/committed: the stored payload is returned; no call.
  - received (a crash after the answer was saved): re-validated from the saved raw answer; no call.
  - dispatched found on load (the process died during the call) or outcome_unknown: model.reconcile(ckpt) may
    return the answer (no new payment); otherwise Blocked, unless retry=True (then the same request is made
    again, recorded as a new attempt). Never re-paid silently.
  - failed: Blocked, unless retry=True.
  - An answer that fails validate() gets at most `max_corrections` correction turns in the call's own thread
    (correction(errors) gives the prompt); still invalid -> failed and Blocked.
  - model.call raising OutcomeUnknown (a timeout) -> outcome_unknown and Blocked; raising Pending (an exported
    prompt awaiting a pasted answer) -> back to prepared, and Pending propagates.
store.commit(seq) marks a validated call committed once the session has consumed it.
"""
from __future__ import annotations

import json
import os
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

import contracts as K

STATES = ("prepared", "dispatched", "received", "validated", "committed", "failed", "outcome_unknown")


class OutcomeUnknown(Exception):
    """The call may or may not have completed (a timeout): the thread id, when known."""
    def __init__(self, msg: str = "outcome unknown", thread: str | None = None):
        super().__init__(msg)
        self.thread = thread


class Pending(Exception):
    """The prompt was exported for a person to paste; the answer is not here yet."""


class Blocked(Exception):
    def __init__(self, msg: str, ckpt: dict | None = None, errors: list | None = None):
        super().__init__(msg)
        self.ckpt = ckpt
        self.errors = errors or []


@dataclass
class Reply:
    raw: str
    thread: str | None
    usage: dict = field(default_factory=dict)
    seconds: float = 0.0


@dataclass
class CallResult:
    payload: dict
    thread: str | None
    ckpt: dict
    reused: bool


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


class CallStore:
    def __init__(self, directory: Path):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)

    def path(self, seq: int, call_id: str) -> Path:
        return self.dir / f"{seq:02d}-{call_id}.json"

    def find(self, seq: int) -> dict | None:
        hits = sorted(self.dir.glob(f"{seq:02d}-*.json"))
        return json.loads(hits[0].read_text(encoding="utf-8")) if hits else None

    def all(self) -> list[dict]:
        return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(self.dir.glob("[0-9][0-9]-*.json"))]

    def save(self, ck: dict) -> None:
        write_atomic(self.path(ck["seq"], ck["call_id"]), json.dumps(ck, ensure_ascii=False, indent=1))

    def text(self, name: str, text: str) -> str:
        write_atomic(self.dir / name, text)
        return name

    def read(self, name: str) -> str:
        return (self.dir / name).read_text(encoding="utf-8")

    def invalidate_from(self, seq: int) -> list[str]:
        """Move every checkpoint (and its files) with seq >= `seq` to stale/<time>/."""
        moved = []
        dest = self.dir / "stale" / time.strftime("%Y%m%dT%H%M%S") / str(time.time_ns())
        for p in sorted(self.dir.iterdir()):
            if p.is_file() and p.name[:2].isdigit() and int(p.name[:2]) >= seq:
                dest.mkdir(parents=True, exist_ok=True)
                shutil.move(str(p), dest / p.name)
                moved.append(p.name)
        return moved

    def commit(self, seq: int) -> None:
        ck = self.find(seq)
        if ck and ck["state"] == "validated":
            _set(ck, "committed")
            self.save(ck)


def _set(ck: dict, state: str) -> None:
    assert state in STATES, state
    ck["state"] = state
    ck.setdefault("history", []).append([state, round(time.time(), 3)])


def usage_total(ck: dict) -> dict:
    out = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "seconds": 0.0}
    for a in ck.get("attempts", []):
        for k in ("input_tokens", "cached_input_tokens", "output_tokens"):
            out[k] += int((a.get("usage") or {}).get(k, 0) or 0)
        out["seconds"] += float(a.get("seconds") or 0)
    out["seconds"] = round(out["seconds"], 1)
    return out


def run_call(store: CallStore, *, seq: int, call_id: str, stage: str, prompt: str, deps: dict,
             thread_in: str | None, model, validate, correction, max_corrections: int = 1,
             retry: bool = False, meta: dict | None = None, reuse_only: bool = False) -> CallResult:
    req = K.sha256(prompt)
    settings = model.settings() if hasattr(model, "settings") else {}
    ck = store.find(seq)
    same = ck is not None and ck["call_id"] == call_id and ck["request_sha256"] == req and \
        ck["thread_in"] == thread_in and ck["deps"] == deps and (reuse_only or ck.get("model") == settings)
    if reuse_only:
        if same and ck["state"] in ("validated", "committed"):
            return CallResult(ck["payload"], ck["thread_out"], ck, True)
        raise Blocked(f"{call_id}: no matching validated checkpoint (reuse only: nothing is invalidated or called)", ck)
    if ck is not None and not same:
        store.invalidate_from(seq)
        ck = None
    if ck is None:
        ck = {"seq": seq, "call_id": call_id, "stage": stage, "request_sha256": req, "deps": deps, "model": settings,
              "thread_in": thread_in, "thread_out": None, "state": None, "attempts": [], "payload": None,
              "payload_sha256": None, "errors": [], "history": []}
        ck["attempts"].append(_attempt(store, ck, prompt, thread_in))
        _set(ck, "prepared")
        store.save(ck)
    if ck["state"] in ("validated", "committed"):
        return CallResult(ck["payload"], ck["thread_out"], ck, True)
    if ck["state"] == "failed":
        if not retry:
            raise Blocked(f"{call_id}: the call failed its contract", ck, ck["errors"])
        ck["attempts"].append(_attempt(store, ck, prompt, thread_in))
        _set(ck, "prepared")
        store.save(ck)
    if ck["state"] in ("dispatched", "outcome_unknown"):
        last = ck["attempts"][-1]
        raw = model.reconcile(ck) if hasattr(model, "reconcile") else None
        if raw is not None:
            last["raw_file"] = store.text(f"{seq:02d}-{call_id}.a{last['n']}.raw.txt", raw)
            last["state"] = "received"
            last["reconciled"] = True
            _set(ck, "received")
            store.save(ck)
        elif not retry:
            if ck["state"] != "outcome_unknown":
                _set(ck, "outcome_unknown")
                store.save(ck)
            raise Blocked(f"{call_id}: outcome unknown (thread {last.get('thread_out')}); reconcile it, or rerun "
                          f"with --retry to pay for the call again", ck)
        else:
            last["state"] = "abandoned"
            ck["attempts"].append(_attempt(store, ck, store.read(last["prompt_file"]), last["thread_in"]))
            _set(ck, "prepared")
            store.save(ck)
    while True:
        last = ck["attempts"][-1]
        if last["state"] == "prepared":
            _dispatch(store, ck, last, model, meta)
        payload, errs = validate(store.read(last["raw_file"]))
        last["errors"] = errs
        if not errs:
            ck["payload"], ck["payload_sha256"], ck["errors"] = payload, K.sha256(payload), []
            ck["thread_out"] = last.get("thread_out")
            last["state"] = "validated"
            _set(ck, "validated")
            store.save(ck)
            return CallResult(payload, ck["thread_out"], ck, False)
        last["state"] = "invalid"
        if len(ck["attempts"]) > max_corrections:
            ck["errors"] = errs
            _set(ck, "failed")
            store.save(ck)
            raise Blocked(f"{call_id}: the answer failed its contract after {max_corrections} correction(s)", ck, errs)
        ck["attempts"].append(_attempt(store, ck, correction(errs), last.get("thread_out")))
        store.save(ck)


def _attempt(store: CallStore, ck: dict, prompt: str, thread_in: str | None) -> dict:
    n = len(ck["attempts"])
    name = store.text(f"{ck['seq']:02d}-{ck['call_id']}.a{n}.prompt.txt", prompt)
    return {"n": n, "prompt_file": name, "prompt_sha256": K.sha256(prompt), "thread_in": thread_in,
            "state": "prepared", "raw_file": None, "usage": {}, "seconds": 0.0, "errors": [], "thread_out": None}


def _dispatch(store: CallStore, ck: dict, att: dict, model, extra: dict | None = None) -> None:
    att["state"] = "dispatched"
    _set(ck, "dispatched")
    store.save(ck)
    meta = {**(extra or {}), "seq": ck["seq"], "call_id": ck["call_id"], "stage": ck["stage"], "attempt": att["n"]}
    try:
        reply = model.call(store.read(att["prompt_file"]), att["thread_in"], meta)
    except OutcomeUnknown as e:
        att["thread_out"] = e.thread
        att["state"] = "outcome_unknown"
        _set(ck, "outcome_unknown")
        store.save(ck)
        raise Blocked(f"{ck['call_id']}: outcome unknown ({e})", ck)
    except Pending:
        att["state"] = "prepared"
        _set(ck, "prepared")
        store.save(ck)
        raise
    att["raw_file"] = store.text(f"{ck['seq']:02d}-{ck['call_id']}.a{att['n']}.raw.txt", reply.raw)
    att["usage"], att["seconds"], att["thread_out"] = dict(reply.usage or {}), float(reply.seconds or 0), reply.thread
    att["state"] = "received"
    _set(ck, "received")
    store.save(ck)
