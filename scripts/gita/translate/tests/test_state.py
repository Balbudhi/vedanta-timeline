"""state.py: checkpoints persisted before dispatch, raw answers saved before parsing, resume, invalidation of
descendants, outcome_unknown reconciled rather than re-paid (DESIGN v2 §6; CRITIQUE_1_engineering item 7)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import state as S  # noqa: E402


def ok(raw):
    try:
        d = json.loads(raw)
    except json.JSONDecodeError:
        return None, ["invalid JSON"]
    return (d, []) if "x" in d else (None, ["missing x"])


class Model:
    def __init__(self, answers, store=None, reconcile=None):
        self.answers, self.store, self.seen, self._rec = list(answers), store, [], reconcile

    def settings(self):
        return {"m": 1}

    def call(self, prompt, thread, meta):
        if self.store is not None:                         # what is on disk at dispatch time
            ck = self.store.find(meta["seq"])
            self.seen.append((ck["state"], (self.store.dir / ck["attempts"][-1]["prompt_file"]).exists(), prompt, thread))
        else:
            self.seen.append((None, None, prompt, thread))
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return S.Reply(a, thread or "T1", {"input_tokens": 3}, 2.0)

    def reconcile(self, ck):
        return self._rec


class RunCall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = S.CallStore(Path(self.tmp.name) / "calls")

    def tearDown(self):
        self.tmp.cleanup()

    def go(self, model, seq=1, prompt="P", deps=None, thread=None, retry=False, call_id="M1"):
        return S.run_call(self.store, seq=seq, call_id=call_id, stage="M1", prompt=prompt, deps=deps or {"input_sha256": "a"},
                          thread_in=thread, model=model, validate=ok, correction=lambda errs: "FIX: " + "; ".join(errs),
                          retry=retry)

    def test_persisted_before_dispatch_and_raw_before_parse(self):
        m = Model(['{"x": 1}'], self.store)
        r = self.go(m)
        self.assertEqual(m.seen[0][:2], ("dispatched", True))
        self.assertEqual(r.payload, {"x": 1})
        ck = self.store.find(1)
        self.assertEqual(ck["state"], "validated")
        self.assertEqual([h[0] for h in ck["history"]], ["prepared", "dispatched", "received", "validated"])
        self.assertEqual(self.store.read(ck["attempts"][0]["raw_file"]), '{"x": 1}')
        self.assertEqual(ck["deps"], {"input_sha256": "a"})

    def test_one_correction_in_the_same_thread_then_failed(self):
        m = Model(["nope", "still nope"])
        with self.assertRaises(S.Blocked) as cm:
            self.go(m)
        self.assertEqual([s[2] for s in m.seen], ["P", "FIX: invalid JSON"])
        self.assertEqual(m.seen[1][3], "T1")                       # the correction resumes the call's thread
        ck = self.store.find(1)
        self.assertEqual(ck["state"], "failed")
        self.assertEqual(cm.exception.errors, ["invalid JSON"])
        self.assertEqual(self.store.read(ck["attempts"][0]["raw_file"]), "nope")
        with self.assertRaises(S.Blocked):                         # failed stays failed without --retry
            self.go(Model([]))
        self.assertEqual(self.go(Model(['{"x": 2}']), retry=True).payload, {"x": 2})

    def test_correction_succeeds(self):
        r = self.go(Model(["nope", '{"x": 3}']))
        self.assertEqual(r.payload, {"x": 3})
        self.assertEqual(len(r.ckpt["attempts"]), 2)

    def test_resume_reuses_a_validated_call(self):
        self.go(Model(['{"x": 1}']))
        self.store.commit(1)
        r = self.go(Model([]))                                     # any call would pop from an empty list
        self.assertTrue(r.reused)
        self.assertEqual(r.ckpt["state"], "committed")

    def test_changed_dependency_invalidates_the_call_and_its_descendants(self):
        self.go(Model(['{"x": 1}']), seq=1)
        self.go(Model(['{"x": 2}']), seq=2, prompt="Q", call_id="M2A")
        r = self.go(Model(['{"x": 9}']), seq=1, deps={"input_sha256": "changed"})
        self.assertFalse(r.reused)
        self.assertIsNone(self.store.find(2))
        stale = list((self.store.dir / "stale").rglob("02-M2A.json"))
        self.assertEqual(len(stale), 1)
        # a changed thread or prompt is also a change
        r = self.go(Model(['{"x": 8}']), seq=1, deps={"input_sha256": "changed"}, thread="other")
        self.assertEqual(r.payload, {"x": 8})

    def test_timeout_is_outcome_unknown_and_not_repaid(self):
        with self.assertRaises(S.Blocked):
            self.go(Model([S.OutcomeUnknown("timeout", "T7")]))
        self.assertEqual(self.store.find(1)["state"], "outcome_unknown")
        m = Model([])
        with self.assertRaises(S.Blocked) as cm:
            self.go(m)
        self.assertEqual(m.seen, [])                               # not re-sent
        self.assertIn("outcome unknown", str(cm.exception))
        r = self.go(Model([], reconcile='{"x": 5}'))               # reconciled: the answer is recovered, not re-paid
        self.assertEqual(r.payload, {"x": 5})
        self.assertTrue(r.ckpt["attempts"][0]["reconciled"])

    def test_retry_after_unknown_pays_again_as_a_new_attempt(self):
        with self.assertRaises(S.Blocked):
            self.go(Model([S.OutcomeUnknown("timeout")]))
        m = Model(['{"x": 6}'])
        r = self.go(m, retry=True)
        self.assertEqual(len(m.seen), 1)
        self.assertEqual([a["state"] for a in r.ckpt["attempts"]], ["abandoned", "validated"])

    def test_a_crash_during_dispatch_is_outcome_unknown(self):
        class Crash(Exception):
            pass
        with self.assertRaises(Crash):
            self.go(Model([Crash()]))
        self.assertEqual(self.store.find(1)["state"], "dispatched")
        with self.assertRaises(S.Blocked):
            self.go(Model([]))
        self.assertEqual(self.store.find(1)["state"], "outcome_unknown")

    def test_received_but_not_validated_is_revalidated_without_a_call(self):
        self.go(Model(['{"x": 1}']))
        ck = self.store.find(1)
        ck["state"] = "received"
        ck["attempts"][0]["state"] = "received"
        self.store.save(ck)
        self.assertEqual(self.go(Model([])).payload, {"x": 1})

    def test_pending_returns_to_prepared(self):
        with self.assertRaises(S.Pending):
            self.go(Model([S.Pending("exported")]))
        self.assertEqual(self.store.find(1)["state"], "prepared")
        self.assertEqual(self.go(Model(['{"x": 4}'])).payload, {"x": 4})

    def test_usage_total(self):
        r = self.go(Model(["nope", '{"x": 3}']))
        self.assertEqual(S.usage_total(r.ckpt), {"input_tokens": 6, "cached_input_tokens": 0, "output_tokens": 0,
                                                 "seconds": 4.0})


if __name__ == "__main__":
    unittest.main()
