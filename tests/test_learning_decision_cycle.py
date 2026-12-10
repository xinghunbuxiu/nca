import unittest

from nca.learning_action_review import ObservedLearningAction
from nca.learning_action_selection import LearningActionOption, LearningGapRequirement
from nca.learning_gap_diagnosis import CriterionAssessment, EvidenceLineage, SuccessCriterion
from nca.learning_question_generation import LearningTarget
from nca.learning_decision_cycle import LearningActionExecution, run_learning_decision_cycle


class LearningDecisionCycleTests(unittest.TestCase):
    def inputs(self, *, permissions=("web.search",), budget=5, max_actions=3):
        return {
            "task_id": "task-water",
            "criteria": (SuccessCriterion("freshwater", "Explain regional freshwater availability"),),
            "initial_assessments": (),
            "initial_evidence_lineage": (),
            "targets": (LearningTarget(
                "freshwater", "regional freshwater availability", "EXPLAIN_MECHANISM",
                "mechanism and evidence", "independent hydrological data",
            ),),
            "gap_requirements": (LearningGapRequirement(
                "freshwater", ("source", "assessment"), priority=2,
            ),),
            "actions": (LearningActionOption(
                "search-water", ("freshwater",), ("source", "assessment"),
                1, ("web.search",), "search-water-v1",
            ),),
            "available_permissions": permissions,
            "budget": budget,
            "max_actions": max_actions,
        }

    def successful_executor(self, calls):
        def execute(option, questions):
            calls.append((option.action_id, questions))
            return LearningActionExecution(
                observed=ObservedLearningAction(
                    action_id=option.action_id, execution_status="SUCCEEDED",
                    actual_artifact_types=("source", "assessment"),
                    evidence_ids=("evidence-1",), actual_cost=1,
                    usefulness="USEFUL", reviewer_id="reviewer-1",
                    assessment_basis="Primary source reviewed against the criterion",
                ),
                assessments=(CriterionAssessment(
                    "assessment-1", "freshwater", "SUPPORTS", ("evidence-1",),
                ),),
                evidence_lineage=(EvidenceLineage("evidence-1", "primary-root-1"),),
            )
        return execute

    def test_runs_gap_to_question_to_action_to_review_to_rediagnosis(self):
        calls = []
        report = run_learning_decision_cycle(
            **self.inputs(), execute_action=self.successful_executor(calls),
        )
        self.assertEqual(report.initial_diagnosis.gap_criterion_ids, ("freshwater",))
        self.assertEqual(report.final_diagnosis.gap_criterion_ids, ())
        self.assertEqual(report.stop_reason, "ALL_CRITERIA_SUPPORTED")
        self.assertEqual(report.actual_cost, 1)
        self.assertFalse(report.automatic_knowledge_acceptance)
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(calls[0][1]), 1)
        self.assertEqual(
            [event.event_type for event in report.events],
            ["GAPS_DIAGNOSED", "QUESTIONS_GENERATED", "ACTION_SELECTED",
             "ACTION_REVIEWED", "GAPS_REASSESSED"],
        )

    def test_unassessed_action_is_held_and_does_not_change_knowledge_state(self):
        def execute(option, questions):
            return LearningActionExecution(
                observed=ObservedLearningAction(
                    option.action_id, "SUCCEEDED", ("source", "assessment"), (),
                    1, "UNASSESSED",
                ),
                assessments=(),
                evidence_lineage=(),
            )
        report = run_learning_decision_cycle(
            **self.inputs(), execute_action=execute,
        )
        self.assertEqual(report.stop_reason, "HOLD_FOR_REVIEW")
        self.assertEqual(report.final_diagnosis.gap_criterion_ids, ("freshwater",))

    def test_not_useful_action_stops_for_replanning(self):
        def execute(option, questions):
            return LearningActionExecution(
                observed=ObservedLearningAction(
                    option.action_id, "SUCCEEDED", ("source", "assessment"),
                    ("evidence-1",), 1, "NOT_USEFUL",
                    reviewer_id="reviewer-1", assessment_basis="Irrelevant source",
                ),
                assessments=(CriterionAssessment(
                    "assessment-1", "freshwater", "SUPPORTS", ("evidence-1",),
                ),),
                evidence_lineage=(EvidenceLineage("evidence-1", "root-1"),),
            )
        report = run_learning_decision_cycle(
            **self.inputs(), execute_action=execute,
        )
        self.assertEqual(report.stop_reason, "REPLAN")
        self.assertEqual(report.final_diagnosis.gap_criterion_ids, ("freshwater",))

    def test_missing_permission_prevents_execution(self):
        called = []
        report = run_learning_decision_cycle(
            **self.inputs(permissions=()),
            execute_action=lambda option, questions: called.append(option),
        )
        self.assertEqual(called, [])
        self.assertEqual(report.stop_reason, "no eligible action can cover the remaining requirements")
        self.assertEqual(report.final_diagnosis.gap_criterion_ids, ("freshwater",))

    def test_action_cannot_assess_an_uncovered_criterion(self):
        def execute(option, questions):
            return LearningActionExecution(
                observed=ObservedLearningAction(
                    option.action_id, "SUCCEEDED", ("source", "assessment"),
                    ("evidence-1",), 1, "USEFUL", "reviewer-1", "reviewed",
                ),
                assessments=(CriterionAssessment(
                    "assessment-1", "other-gap", "SUPPORTS", ("evidence-1",),
                ),),
                evidence_lineage=(EvidenceLineage("evidence-1", "root-1"),),
            )
        with self.assertRaisesRegex(ValueError, "did not cover"):
            run_learning_decision_cycle(**self.inputs(), execute_action=execute)

    def test_actual_cost_overrun_is_recorded_and_stops(self):
        def execute(option, questions):
            return LearningActionExecution(
                observed=ObservedLearningAction(
                    option.action_id, "SUCCEEDED", ("source", "assessment"),
                    ("evidence-1",), 6, "USEFUL", "reviewer-1", "reviewed",
                ),
                assessments=(CriterionAssessment(
                    "assessment-1", "freshwater", "SUPPORTS", ("evidence-1",),
                ),),
                evidence_lineage=(EvidenceLineage("evidence-1", "root-1"),),
            )
        report = run_learning_decision_cycle(
            **self.inputs(budget=5), execute_action=execute,
        )
        self.assertEqual(report.stop_reason, "ACTUAL_COST_EXCEEDED_BUDGET")
        self.assertEqual(report.actual_cost, 6)
        self.assertEqual(report.final_diagnosis.gap_criterion_ids, ("freshwater",))

    def test_no_open_gaps_never_calls_executor(self):
        inputs = self.inputs()
        inputs["initial_assessments"] = (CriterionAssessment(
            "initial-assessment", "freshwater", "SUPPORTS", ("initial-evidence",),
        ),)
        inputs["initial_evidence_lineage"] = (EvidenceLineage(
            "initial-evidence", "initial-root",
        ),)
        called = []
        report = run_learning_decision_cycle(
            **inputs, execute_action=lambda option, questions: called.append(option),
        )
        self.assertEqual(called, [])
        self.assertEqual(report.stop_reason, "ALL_CRITERIA_SUPPORTED")

    def test_action_evidence_must_have_matching_lineage(self):
        def execute(option, questions):
            return LearningActionExecution(
                observed=ObservedLearningAction(
                    option.action_id, "SUCCEEDED", ("source", "assessment"),
                    ("evidence-1",), 1, "USEFUL", "reviewer-1", "reviewed",
                ),
                assessments=(),
                evidence_lineage=(),
            )
        with self.assertRaisesRegex(ValueError, "exactly match"):
            run_learning_decision_cycle(**self.inputs(), execute_action=execute)


if __name__ == "__main__":
    unittest.main()
