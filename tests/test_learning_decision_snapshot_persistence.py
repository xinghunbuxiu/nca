import tempfile
import unittest
from pathlib import Path

from nca.learning_decision_snapshot import (
    DecisionSessionSnapshot,
    DecisionSessionSnapshotError,
    load_decision_session_snapshot,
    persist_decision_session_snapshot,
)
from nca.learning_event_ledger import AppendOnlyLearningLedger


class DecisionSessionSnapshotPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.ledger = AppendOnlyLearningLedger(Path(self.temp.name) / "events.jsonl")
        self.inputs = {
            "criteria": [{"criterion_id": "c1", "description": "Explain"}],
            "initial_assessments": [],
            "initial_evidence_lineage": [],
            "targets": [],
            "gap_requirements": [{"gap_id": "c1"}],
            "actions": [{"action_id": "search"}],
            "available_permissions": ["search"],
            "budget": 4,
            "budget_unit": "credits",
            "max_actions": 1,
            "claim_proposals": [{"criterion_id": "c1", "claim": {"text": "x"}}],
        }
        self.versions = {"cycle": "1.0", "review_policy": "policy-3"}
        self.snapshot = DecisionSessionSnapshot.create(
            session_id="session-1", task_id="task-1",
            inputs=self.inputs, component_versions=self.versions,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_persists_and_reloads_identical_snapshot(self):
        result = persist_decision_session_snapshot(
            snapshot=self.snapshot, event_ledger=self.ledger, actor="worker:test",
        )
        restored = load_decision_session_snapshot(
            session_id="session-1", event_ledger=self.ledger,
        )
        self.assertFalse(result["idempotent_replay"])
        self.assertEqual(restored.input_digest, self.snapshot.input_digest)
        self.assertEqual(restored.inputs(), self.inputs)
        self.assertEqual(restored.component_versions(), self.versions)
        events = self.ledger.read_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "DECISION_SESSION_CREATED")

    def test_identical_snapshot_persistence_is_idempotent(self):
        first = persist_decision_session_snapshot(
            snapshot=self.snapshot, event_ledger=self.ledger, actor="worker:test",
        )
        second = persist_decision_session_snapshot(
            snapshot=self.snapshot, event_ledger=self.ledger, actor="worker:test",
        )
        self.assertFalse(first["idempotent_replay"])
        self.assertTrue(second["idempotent_replay"])
        self.assertEqual(len(self.ledger.read_events()), 1)

    def test_changed_snapshot_under_same_session_is_rejected(self):
        persist_decision_session_snapshot(
            snapshot=self.snapshot, event_ledger=self.ledger, actor="worker:test",
        )
        changed = dict(self.inputs, budget=99)
        other = DecisionSessionSnapshot.create(
            session_id="session-1", task_id="task-1",
            inputs=changed, component_versions=self.versions,
        )
        with self.assertRaisesRegex(DecisionSessionSnapshotError, "different immutable snapshot"):
            persist_decision_session_snapshot(
                snapshot=other, event_ledger=self.ledger, actor="worker:test",
            )

    def test_missing_session_fails_closed(self):
        with self.assertRaisesRegex(DecisionSessionSnapshotError, "exactly one"):
            load_decision_session_snapshot(
                session_id="missing", event_ledger=self.ledger,
            )

    def test_reloaded_snapshot_detects_payload_digest_mismatch(self):
        self.ledger.append(
            operation_id="learning-decision-session:session-1",
            event_id="learning-decision-session-created:session-1",
            event_type="DECISION_SESSION_CREATED",
            occurred_at="2026-12-10T00:00:00Z",
            actor="worker:test",
            payload={
                **self.snapshot.to_event_payload(),
                "input_digest": "sha256:" + "0" * 64,
            },
        )
        with self.assertRaisesRegex(DecisionSessionSnapshotError, "digest mismatch"):
            load_decision_session_snapshot(
                session_id="session-1", event_ledger=self.ledger,
            )


if __name__ == "__main__":
    unittest.main()
