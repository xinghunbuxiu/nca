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


if __name__ == "__main__":
    unittest.main()
