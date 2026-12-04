import unittest

from nca.cognition import Observation
from nca.candidate_revision import (
    CandidateRevisionEvent, CandidateRevisionLedger, CandidateSpec,
)


class CandidateRevisionTests(unittest.TestCase):
    def setUp(self):
        self.candidate = CandidateSpec("parity", "modulo-2:v1", "integer probe domain")
        self.ledger = CandidateRevisionLedger((self.candidate,))

    def event(self, event_id, observation_id, predicted, observed):
        return CandidateRevisionEvent(
            event_id=event_id,
            candidate_id="parity",
            test_id=event_id,
            observation=Observation.create(
                observation_id=observation_id,
                content=f"observed={observed}",
                source_id="controlled-test",
                modality="controlled_environment",
            ),
            predicted_outcome=predicted,
            observed_outcome=observed,
        )

    def test_support_then_challenge_preserves_both_revisions(self):
        self.ledger.append(self.event("e1", "o1", "A", "A"))
        first = self.ledger.current("parity")
        self.ledger.append(self.event("e2", "o2", "A", "B"))
        history = self.ledger.history("parity")
        self.assertEqual([item.status for item in history],
                         ["CANDIDATE", "SUPPORTED", "CONFLICTED"])
        self.assertEqual(history[1], first)
        self.assertEqual(history[2].previous_revision_id, first.revision_id)
        self.assertEqual((history[2].support_count, history[2].challenge_count), (1, 1))

    def test_challenge_then_support_also_becomes_conflicted(self):
        self.ledger.append(self.event("e1", "o1", "A", "B"))
        self.ledger.append(self.event("e2", "o2", "A", "A"))
        self.assertEqual(self.ledger.current("parity").status, "CONFLICTED")

    def test_duplicate_event_is_idempotent_and_conflicting_reuse_rejected(self):
        event = self.event("e1", "o1", "A", "A")
        self.assertTrue(self.ledger.append(event))
        self.assertFalse(self.ledger.append(event))
        with self.assertRaises(ValueError):
            self.ledger.append(self.event("e1", "o2", "A", "B"))
        self.assertEqual(len(self.ledger.history("parity")), 2)

    def test_unknown_candidate_rejected(self):
        event = CandidateRevisionEvent(
            "e1", "missing", "t1",
            Observation.create("o1", "x", "s", "text"), "A", "A"
        )
        with self.assertRaises(ValueError):
            self.ledger.append(event)

    def test_candidate_id_conflict_rejected(self):
        with self.assertRaises(ValueError):
            self.ledger.add_candidate(CandidateSpec("parity", "other:v2", "other scope"))

    def test_snapshot_restore_replays_identically(self):
        self.ledger.append(self.event("e1", "o1", "A", "A"))
        self.ledger.append(self.event("e2", "o2", "A", "B"))
        snapshot = self.ledger.snapshot()
        restored = CandidateRevisionLedger.restore(snapshot)
        self.assertEqual(restored.snapshot(), snapshot)
        self.assertEqual(restored.history("parity"), self.ledger.history("parity"))

    def test_snapshot_rejects_extra_fields(self):
        payload = self.ledger.snapshot()
        payload["unexpected"] = True
        with self.assertRaises(ValueError):
            CandidateRevisionLedger.restore(payload)

    def test_model_version_and_scope_are_fixed_for_candidate_identity(self):
        self.assertEqual(self.ledger.candidates, (self.candidate,))
        self.ledger.append(self.event("e1", "o1", "A", "A"))
        self.assertEqual(self.ledger.candidates[0].model_version, "modulo-2:v1")


if __name__ == "__main__":
    unittest.main()
