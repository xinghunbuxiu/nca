import dataclasses
import tempfile
import unittest
from pathlib import Path

from nca.learning_cost_ledger import CostEntry
from nca.learning_decision_cycle import (
    CriterionClaimProposal, LearningDecisionEvent, run_learning_decision_cycle,
)
from nca.learning_decision_persistence import (
    LearningDecisionEventWriter, LearningDecisionPersistenceError,
    inspect_learning_decision_recovery, persist_learning_decision_report,
)
from nca.learning_decision_snapshot import (
    DecisionSessionSnapshot, persist_decision_session_snapshot,
)
from nca.learning_event_ledger import AppendOnlyLearningLedger
from nca.learning_gap_diagnosis import (
    CriterionAssessment, EvidenceLineage, SuccessCriterion,
)


class LearningDecisionPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.ledger = AppendOnlyLearningLedger(Path(self.temp.name) / "decision-events.jsonl")

    def tearDown(self):
        self.temp.cleanup()

    def create_session(self, session_id):
        inputs = {
            "criteria": [{"criterion_id": "criterion-1", "description": "Explain mechanism"}],
            "initial_assessments": [],
            "initial_evidence_lineage": [],
            "targets": [],
            "gap_requirements": [{"gap_id": "criterion-1"}],
            "actions": [{"action_id": "action-1"}],
            "available_permissions": ["search"],
            "budget": 10,
            "budget_unit": "credits",
            "max_actions": 1,
            "claim_proposals": [{"criterion_id": "criterion-1", "claim": {"text": "candidate"}}],
        }
        snapshot = DecisionSessionSnapshot.create(
            session_id=session_id, task_id="task-1",
            inputs=inputs, component_versions={"cycle": "1.0", "review": "policy-1"},
        )
        persist_decision_session_snapshot(
            snapshot=snapshot, event_ledger=self.ledger, actor="worker:test",
        )
        return snapshot

    def report(self):
        return run_learning_decision_cycle(
            task_id="empty-task",
            criteria=(SuccessCriterion("criterion-1", "A test criterion already met"),),
            initial_assessments=(CriterionAssessment("assessment-1", "criterion-1", "SUPPORTS", ("evidence-1",)),),
            initial_evidence_lineage=(EvidenceLineage("evidence-1", "source-root-1"),),
            targets=(), gap_requirements=(), actions=(), available_permissions=(),
            budget=10, budget_unit="credits", action_executor_id="executor",
            action_executor_version="1", max_actions=0, claim_proposals=(),
            execute_action=lambda option, questions: None,
            review_evidence=lambda bundles: None,
            review_action_outcome=lambda observed: None,
            qualify_action_reviewer=lambda *args: False,
        )

    def test_persists_complete_report_and_cost_entries(self):
        report = dataclasses.replace(
            self.report(), actual_cost=2,
            cost_entries=(CostEntry("review:1", "ACTION_OUTCOME_REVIEW", 2, "credits", "reviewer", "v1"),),
        )
        result = persist_learning_decision_report(
            session_id="report-1", report=report, event_ledger=self.ledger, actor="worker:test",
        )
        stored = self.ledger.read_events()[0]
        self.assertFalse(result["idempotent_replay"])
        self.assertEqual(stored["payload"]["report"]["actual_cost"], 2)
        self.assertEqual(stored["payload"]["report"]["cost_entries"][0]["provider_version"], "v1")

    def test_identical_report_retry_is_idempotent(self):
        report = self.report()
        first = persist_learning_decision_report(
            session_id="report-2", report=report, event_ledger=self.ledger, actor="worker:test",
        )
        second = persist_learning_decision_report(
            session_id="report-2", report=report, event_ledger=self.ledger, actor="worker:test",
        )
        self.assertFalse(first["idempotent_replay"])
        self.assertTrue(second["idempotent_replay"])
        self.assertEqual(len(self.ledger.read_events()), 1)

    def test_changed_report_under_same_id_is_rejected(self):
        report = self.report()
        persist_learning_decision_report(
            session_id="report-3", report=report, event_ledger=self.ledger, actor="worker:test",
        )
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "different"):
            persist_learning_decision_report(
                session_id="report-3", report=dataclasses.replace(report, stop_reason="CHANGED"),
                event_ledger=self.ledger, actor="worker:test",
            )

    def test_mismatched_cost_total_is_rejected(self):
        report = dataclasses.replace(
            self.report(), actual_cost=2,
            cost_entries=(CostEntry("review:1", "REVIEW", 1, "credits", "reviewer", "v1"),),
        )
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "sum"):
            persist_learning_decision_report(
                session_id="report-4", report=report, event_ledger=self.ledger, actor="worker:test",
            )

    def test_mixed_cost_units_are_rejected(self):
        report = dataclasses.replace(
            self.report(), actual_cost=2,
            cost_entries=(
                CostEntry("review:1", "REVIEW", 1, "credits", "reviewer", "v1"),
                CostEntry("search:1", "SEARCH", 1, "tokens", "search", "v1"),
            ),
        )
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "mixed"):
            persist_learning_decision_report(
                session_id="report-5", report=report, event_ledger=self.ledger, actor="worker:test",
            )

    def test_writer_requires_preexisting_snapshot(self):
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "snapshot must be persisted"):
            LearningDecisionEventWriter(
                session_id="missing-session", event_ledger=self.ledger, actor="worker:test",
            )

    def test_stage_events_include_snapshot_digest(self):
        snapshot = self.create_session("session-digest")
        writer = LearningDecisionEventWriter(
            session_id="session-digest", event_ledger=self.ledger, actor="worker:test",
        )
        writer(LearningDecisionEvent(1, "GAPS_DIAGNOSED", None, ()))
        stored = self.ledger.read_events()[-1]
        self.assertEqual(stored["payload"]["input_digest"], snapshot.input_digest)
        state = inspect_learning_decision_recovery(
            session_id="session-digest", event_ledger=self.ledger,
        )
        self.assertEqual(state["event_count"], 1)
        self.assertFalse(state["automatic_replay_authorized"])

    def test_interrupted_provider_action_requires_reconciliation(self):
        self.create_session("session-unknown")
        writer = LearningDecisionEventWriter(
            session_id="session-unknown", event_ledger=self.ledger, actor="worker:test",
        )
        writer(LearningDecisionEvent(1, "GAPS_DIAGNOSED", None, ()))
        writer(LearningDecisionEvent(2, "ACTION_SELECTED", "action-1", ()))
        writer(LearningDecisionEvent(3, "ACTION_EXECUTION_STARTED", "action-1", ()))
        state = inspect_learning_decision_recovery(
            session_id="session-unknown", event_ledger=self.ledger,
        )
        self.assertEqual(state["actions"][0]["status"], "OUTCOME_UNKNOWN_REQUIRES_RECONCILIATION")
        self.assertFalse(state["automatic_replay_authorized"])

    def test_observed_action_is_classified_for_review(self):
        self.create_session("session-review")
        writer = LearningDecisionEventWriter(
            session_id="session-review", event_ledger=self.ledger, actor="worker:test",
        )
        writer(LearningDecisionEvent(1, "GAPS_DIAGNOSED", None, ()))
        writer(LearningDecisionEvent(2, "ACTION_SELECTED", "action-1", ()))
        writer(LearningDecisionEvent(3, "ACTION_EXECUTION_STARTED", "action-1", ()))
        writer(LearningDecisionEvent(4, "ACTION_EXECUTION_OBSERVED", "action-1", ()))
        state = inspect_learning_decision_recovery(
            session_id="session-review", event_ledger=self.ledger,
        )
        self.assertEqual(state["actions"][0]["status"], "ACTION_REVIEW_PENDING")

    def test_writer_refuses_to_reopen_existing_stage_stream(self):
        self.create_session("session-reopen")
        writer = LearningDecisionEventWriter(
            session_id="session-reopen", event_ledger=self.ledger, actor="worker:test",
        )
        writer(LearningDecisionEvent(1, "GAPS_DIAGNOSED", None, ()))
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "inspect recovery"):
            LearningDecisionEventWriter(
                session_id="session-reopen", event_ledger=self.ledger, actor="worker:test",
            )

    def test_recovery_rejects_event_digest_from_another_snapshot(self):
        snapshot = self.create_session("session-tamper")
        payload = {
            "schema_version": 1, "session_id": "session-tamper",
            "input_digest": "sha256:" + "0" * 64,
            "sequence": 1, "event_type": "GAPS_DIAGNOSED",
            "action_id": None, "details": [],
        }
        self.ledger.append(
            operation_id="learning-decision-event:session-tamper:1",
            event_id="learning-decision-event-id:session-tamper:1",
            event_type="LEARNING_DECISION_STAGE",
            occurred_at="2026-12-10T00:00:00Z", actor="worker:test", payload=payload,
        )
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "input_digest"):
            inspect_learning_decision_recovery(
                session_id="session-tamper", event_ledger=self.ledger,
            )

    def test_recovery_rejects_sequence_gaps(self):
        snapshot = self.create_session("session-gap")
        for sequence in (1, 3):
            payload = {
                "schema_version": 1, "session_id": "session-gap",
                "input_digest": snapshot.input_digest, "sequence": sequence,
                "event_type": "GAPS_DIAGNOSED" if sequence == 1 else "QUESTIONS_GENERATED",
                "action_id": None, "details": [],
            }
            self.ledger.append(
                operation_id=f"learning-decision-event:session-gap:{sequence}",
                event_id=f"learning-decision-event-id:session-gap:{sequence}",
                event_type="LEARNING_DECISION_STAGE",
                occurred_at=f"2026-12-10T00:00:0{sequence}Z",
                actor="worker:test", payload=payload,
            )
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "discontinuity"):
            inspect_learning_decision_recovery(
                session_id="session-gap", event_ledger=self.ledger,
            )

    def test_recovery_rejects_unknown_event_types(self):
        snapshot = self.create_session("session-unknown-type")
        for sequence, event_type in ((1, "GAPS_DIAGNOSED"), (2, "NOT_A_STAGE")):
            payload = {
                "schema_version": 1, "session_id": "session-unknown-type",
                "input_digest": snapshot.input_digest, "sequence": sequence,
                "event_type": event_type, "action_id": None, "details": [],
            }
            self.ledger.append(
                operation_id=f"learning-decision-event:session-unknown-type:{sequence}",
                event_id=f"learning-decision-event-id:session-unknown-type:{sequence}",
                event_type="LEARNING_DECISION_STAGE",
                occurred_at=f"2026-12-10T00:00:0{sequence}Z",
                actor="worker:test", payload=payload,
            )
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "unknown"):
            inspect_learning_decision_recovery(
                session_id="session-unknown-type", event_ledger=self.ledger,
            )

    def test_recovery_rejects_execution_without_selection(self):
        self.create_session("session-order")
        writer = LearningDecisionEventWriter(
            session_id="session-order", event_ledger=self.ledger, actor="worker:test",
        )
        writer(LearningDecisionEvent(1, "GAPS_DIAGNOSED", None, ()))
        writer(LearningDecisionEvent(2, "ACTION_EXECUTION_STARTED", "action-1", ()))
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "prior unique action selection"):
            inspect_learning_decision_recovery(
                session_id="session-order", event_ledger=self.ledger,
            )


if __name__ == "__main__":
    unittest.main()
