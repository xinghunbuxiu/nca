import dataclasses
import tempfile
import unittest
from pathlib import Path

from nca.learning_action_review import ActionOutcomeAssessment, ObservedLearningAction
from nca.learning_cost_ledger import CostEntry, CostedResult
from nca.learning_action_selection import LearningActionOption, LearningGapRequirement
from nca.learning_decision_cycle import CriterionClaimProposal, LearningActionExecution, run_learning_decision_cycle
from nca.learning_event_ledger import AppendOnlyLearningLedger
from nca.learning_gap_diagnosis import CriterionAssessment, EvidenceLineage, SuccessCriterion
from nca.learning_decision_persistence import (
    LearningDecisionPersistenceError, persist_learning_decision_report,
)


class LearningDecisionPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.ledger = AppendOnlyLearningLedger(Path(self.temp.name) / "decision-events.jsonl")

    def tearDown(self):
        self.temp.cleanup()

    def report(self):
        return run_learning_decision_cycle(
            task_id="empty-task",
            criteria=(SuccessCriterion("criterion-1", "A test criterion already met"),),
            initial_assessments=(CriterionAssessment("assessment-1", "criterion-1", "SUPPORTS", ("evidence-1",)),),
            initial_evidence_lineage=(EvidenceLineage("evidence-1", "source-root-1"),),
            targets=(),
            gap_requirements=(),
            actions=(),
            available_permissions=(),
            budget=10,
            budget_unit="credits",
            action_executor_id="executor",
            action_executor_version="1",
            max_actions=0,
            claim_proposals=(),
            execute_action=lambda option, questions: None,
            review_evidence=lambda bundles: None,
            review_action_outcome=lambda observed: None,
            qualify_action_reviewer=lambda *args: False,
        )

    def test_persists_complete_report_and_cost_entries(self):
        report = dataclasses.replace(
            self.report(),
            actual_cost=2,
            cost_entries=(CostEntry("review:1", "ACTION_OUTCOME_REVIEW", 2, "credits", "reviewer", "v1"),),
        )
        result = persist_learning_decision_report(
            session_id="session-1", report=report, event_ledger=self.ledger, actor="worker:test",
        )
        stored = self.ledger.read_events()[0]
        self.assertFalse(result["idempotent_replay"])
        self.assertEqual(stored["payload"]["report"]["actual_cost"], 2)
        self.assertEqual(stored["payload"]["report"]["cost_entries"][0]["provider_version"], "v1")
        self.assertEqual(stored["payload"]["report"]["stop_reason"], report.stop_reason)

    def test_identical_retry_is_idempotent(self):
        report = self.report()
        first = persist_learning_decision_report(
            session_id="session-2", report=report, event_ledger=self.ledger, actor="worker:test",
        )
        second = persist_learning_decision_report(
            session_id="session-2", report=report, event_ledger=self.ledger, actor="worker:test",
        )
        self.assertFalse(first["idempotent_replay"])
        self.assertTrue(second["idempotent_replay"])
        self.assertEqual(len(self.ledger.read_events()), 1)

    def test_changed_report_under_same_session_is_rejected(self):
        report = self.report()
        persist_learning_decision_report(
            session_id="session-3", report=report, event_ledger=self.ledger, actor="worker:test",
        )
        changed = dataclasses.replace(report, stop_reason="CHANGED")
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "different"):
            persist_learning_decision_report(
                session_id="session-3", report=changed, event_ledger=self.ledger, actor="worker:test",
            )

    def test_mismatched_cost_total_is_rejected(self):
        report = dataclasses.replace(
            self.report(),
            actual_cost=2,
            cost_entries=(CostEntry("review:1", "REVIEW", 1, "credits", "reviewer", "v1"),),
        )
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "sum"):
            persist_learning_decision_report(
                session_id="session-4", report=report, event_ledger=self.ledger, actor="worker:test",
            )

    def test_mixed_units_are_rejected(self):
        report = dataclasses.replace(
            self.report(),
            actual_cost=2,
            cost_entries=(
                CostEntry("review:1", "REVIEW", 1, "credits", "reviewer", "v1"),
                CostEntry("search:1", "SEARCH", 1, "tokens", "search", "v1"),
            ),
        )
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "mixed"):
            persist_learning_decision_report(
                session_id="session-5", report=report, event_ledger=self.ledger, actor="worker:test",
            )

    def test_write_ahead_events_classify_interrupted_action_as_unknown(self):
        from nca.learning_decision_cycle import LearningDecisionEvent
        from nca.learning_decision_persistence import LearningDecisionEventWriter, inspect_learning_decision_recovery
        writer = LearningDecisionEventWriter(session_id="session-wa-1", event_ledger=self.ledger, actor="worker:test")
        writer(LearningDecisionEvent(1, "GAPS_DIAGNOSED", None, ("gap:UNKNOWN",)))
        writer(LearningDecisionEvent(2, "ACTION_SELECTED", "action-1", ("selected",)))
        writer(LearningDecisionEvent(3, "ACTION_EXECUTION_STARTED", "action-1", ("question-1",)))
        state = inspect_learning_decision_recovery(session_id="session-wa-1", event_ledger=self.ledger)
        self.assertEqual(state["actions"][0]["status"], "OUTCOME_UNKNOWN_REQUIRES_RECONCILIATION")
        self.assertFalse(state["automatic_replay_authorized"])

    def test_write_ahead_events_classify_review_pending(self):
        from nca.learning_decision_cycle import LearningDecisionEvent
        from nca.learning_decision_persistence import LearningDecisionEventWriter, inspect_learning_decision_recovery
        writer = LearningDecisionEventWriter(session_id="session-wa-2", event_ledger=self.ledger, actor="worker:test")
        writer(LearningDecisionEvent(1, "GAPS_DIAGNOSED", None, ()))
        writer(LearningDecisionEvent(2, "ACTION_SELECTED", "action-2", ("selected",)))
        writer(LearningDecisionEvent(3, "ACTION_EXECUTION_STARTED", "action-2", ()))
        writer(LearningDecisionEvent(4, "ACTION_EXECUTION_OBSERVED", "action-2", ("EXECUTION_STATUS:SUCCEEDED",)))
        state = inspect_learning_decision_recovery(session_id="session-wa-2", event_ledger=self.ledger)
        self.assertEqual(state["actions"][0]["status"], "ACTION_REVIEW_PENDING")

    def test_write_ahead_writer_refuses_session_replay(self):
        from nca.learning_decision_cycle import LearningDecisionEvent
        from nca.learning_decision_persistence import LearningDecisionEventWriter, LearningDecisionPersistenceError
        writer = LearningDecisionEventWriter(session_id="session-wa-3", event_ledger=self.ledger, actor="worker:test")
        writer(LearningDecisionEvent(1, "GAPS_DIAGNOSED", None, ()))
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "inspect recovery"):
            LearningDecisionEventWriter(session_id="session-wa-3", event_ledger=self.ledger, actor="worker:test")


if __name__ == "__main__":
    unittest.main()
    def test_recovery_rejects_session_sequence_gaps(self):
        self.ledger.append(
            operation_id="learning-decision-event:session-gap:1",
            event_id="learning-decision-event-id:session-gap:1",
            event_type="LEARNING_DECISION_STAGE",
            occurred_at="2026-12-10T00:00:00Z", actor="worker:test",
            payload={"schema_version": 1, "session_id": "session-gap", "sequence": 1,
                     "event_type": "GAPS_DIAGNOSED", "action_id": None, "details": []},
        )
        self.ledger.append(
            operation_id="learning-decision-event:session-gap:3",
            event_id="learning-decision-event-id:session-gap:3",
            event_type="LEARNING_DECISION_STAGE",
            occurred_at="2026-12-10T00:00:01Z", actor="worker:test",
            payload={"schema_version": 1, "session_id": "session-gap", "sequence": 3,
                     "event_type": "QUESTIONS_GENERATED", "action_id": None, "details": []},
        )
        from nca.learning_decision_persistence import inspect_learning_decision_recovery
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "discontinuity"):
            inspect_learning_decision_recovery(session_id="session-gap", event_ledger=self.ledger)

    def test_recovery_rejects_unknown_event_types(self):
        self.ledger.append(
            operation_id="learning-decision-event:session-unknown:1",
            event_id="learning-decision-event-id:session-unknown:1",
            event_type="LEARNING_DECISION_STAGE",
            occurred_at="2026-12-10T00:00:00Z", actor="worker:test",
            payload={"schema_version": 1, "session_id": "session-unknown", "sequence": 1,
                     "event_type": "GAPS_DIAGNOSED", "action_id": None, "details": []},
        )
        self.ledger.append(
            operation_id="learning-decision-event:session-unknown:2",
            event_id="learning-decision-event-id:session-unknown:2",
            event_type="LEARNING_DECISION_STAGE",
            occurred_at="2026-12-10T00:00:01Z", actor="worker:test",
            payload={"schema_version": 1, "session_id": "session-unknown", "sequence": 2,
                     "event_type": "UNRECOGNIZED_STAGE", "action_id": None, "details": []},
        )
        from nca.learning_decision_persistence import inspect_learning_decision_recovery
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "unknown"):
            inspect_learning_decision_recovery(session_id="session-unknown", event_ledger=self.ledger)

    def test_recovery_rejects_execution_without_selection(self):
        from nca.learning_decision_cycle import LearningDecisionEvent
        from nca.learning_decision_persistence import LearningDecisionEventWriter, inspect_learning_decision_recovery
        writer = LearningDecisionEventWriter(session_id="session-order", event_ledger=self.ledger, actor="worker:test")
        writer(LearningDecisionEvent(1, "GAPS_DIAGNOSED", None, ()))
        writer(LearningDecisionEvent(2, "ACTION_EXECUTION_STARTED", "action-order", ()))
        with self.assertRaisesRegex(LearningDecisionPersistenceError, "prior unique action selection"):
            inspect_learning_decision_recovery(session_id="session-order", event_ledger=self.ledger)

