import unittest

from nca.brain_state import BrainSession, BrainStateError


class FakeSink:
    def __init__(self):
        self.events = []
        self.fail = False

    def append(self, **kwargs):
        if self.fail:
            raise RuntimeError("ledger unavailable")
        self.events.append(kwargs)
        return kwargs


class BrainStateTests(unittest.TestCase):
    def test_full_cognitive_cycle_and_terminal_completion(self):
        session = BrainSession("Learn a supplied article", ["claims are evidence-backed"],
                                max_cycles=2, session_id="brain:test")
        transitions = [
            ("OBSERVING", "material received"),
            ("HYPOTHESIZING", "candidate claims extracted"),
            ("PLANNING", "test plan selected"),
            ("EXECUTING", "capabilities executed"),
            ("EVALUATING", "evidence assessed"),
            ("LEARNING", "knowledge updates prepared"),
            ("COMPLETED", "acceptance criteria satisfied"),
        ]
        for target, reason in transitions:
            session.transition(target, reason=reason)
        snapshot = session.snapshot()
        self.assertEqual(snapshot["state"], "COMPLETED")
        self.assertEqual(snapshot["revision"], 7)
        self.assertEqual(snapshot["cycles"], 1)
        self.assertEqual(len(snapshot["history"]), 7)

    def test_revision_loop_is_explicit_and_bounded(self):
        session = BrainSession("Test a hypothesis", ["evaluation recorded"], max_cycles=1)
        for target in ("OBSERVING", "HYPOTHESIZING", "PLANNING", "EXECUTING",
                       "EVALUATING", "REVISING", "HYPOTHESIZING", "PLANNING"):
            session.transition(target, reason="test transition")
        with self.assertRaisesRegex(BrainStateError, "maximum cognitive"):
            session.transition("EXECUTING", reason="cycle limit reached")
        self.assertEqual(session.state, "PLANNING")

    def test_illegal_transition_rejected(self):
        session = BrainSession("objective", ["criterion"])
        with self.assertRaisesRegex(BrainStateError, "illegal transition"):
            session.transition("COMPLETED", reason="cannot skip phases")

    def test_terminal_state_cannot_transition(self):
        session = BrainSession("objective", ["criterion"])
        session.transition("FAILED", reason="test failure")
        with self.assertRaises(BrainStateError):
            session.transition("OBSERVING", reason="terminal state")

    def test_revision_compare_and_swap(self):
        session = BrainSession("objective", ["criterion"])
        with self.assertRaisesRegex(BrainStateError, "revision conflict"):
            session.transition("OBSERVING", reason="stale writer", expected_revision=9)
        session.transition("OBSERVING", reason="valid writer", expected_revision=0)
        self.assertEqual(session.revision, 1)

    def test_evidence_and_decision_refs_are_recorded(self):
        session = BrainSession("objective", ["criterion"])
        event = session.transition("OBSERVING", reason="input arrived",
                                   evidence_refs=["sha256:source"],
                                   decision_ref="sha256:decision")
        self.assertEqual(event["evidence_refs"], ["sha256:source"])
        self.assertEqual(event["decision_ref"], "sha256:decision")

    def test_event_sink_append_precedes_state_mutation(self):
        sink = FakeSink()
        session = BrainSession("objective", ["criterion"], event_sink=sink)
        sink.fail = True
        with self.assertRaisesRegex(RuntimeError, "ledger unavailable"):
            session.transition("OBSERVING", reason="persist first")
        self.assertEqual(session.state, "CREATED")
        self.assertEqual(session.revision, 0)
        self.assertEqual(session.history, [])
        sink.fail = False
        session.transition("OBSERVING", reason="retry")
        self.assertEqual(len(sink.events), 1)
        self.assertEqual(sink.events[0]["event_type"], "BRAIN_STATE_TRANSITION")

    def test_invalid_transition_argument_types_rejected(self):
        session = BrainSession("objective", ["criterion"])
        with self.assertRaises(BrainStateError):
            session.transition([], reason="bad target")
        with self.assertRaisesRegex(BrainStateError, "evidence_refs must be an array"):
            session.transition("OBSERVING", reason="bad refs", evidence_refs="not-an-array")

    def test_snapshot_is_detached(self):
        session = BrainSession("objective", ["criterion"])
        session.transition("OBSERVING", reason="input")
        snapshot = session.snapshot()
        snapshot["history"][0]["evidence_refs"].append("mutated")
        self.assertEqual(session.history[0]["evidence_refs"], [])


if __name__ == "__main__":
    unittest.main()
