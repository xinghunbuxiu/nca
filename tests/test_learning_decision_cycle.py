import unittest

from nca.learning_action_review import ObservedLearningAction
from nca.learning_action_selection import LearningActionOption, LearningGapRequirement
from nca.learning_evidence_review import CriterionEvidenceReview
from nca.learning_gap_diagnosis import CriterionAssessment, EvidenceLineage, SuccessCriterion
from nca.learning_question_generation import LearningTarget
from nca.learning_decision_cycle import (
    CriterionClaimProposal, LearningActionExecution, run_learning_decision_cycle,
)


def make_evidence(evidence_id="evidence-1", criterion_id="freshwater"):
    return {
        "criterion_id": criterion_id,
        "evidence_id": evidence_id,
        "provenance_root": "primary-root-1",
        "derived_from": [],
        "source_text": "A source excerpt relevant to the scoped claim.",
    }


def make_review(bundle, verdict="ACCEPTED"):
    evidence_ids = tuple(row["evidence_id"] for row in bundle.evidence)
    outcome = {
        "ACCEPTED": "SUPPORTS",
        "REJECTED": "CHALLENGES",
        "UNCERTAIN": "PARTIAL",
        "NEEDS_MORE_EVIDENCE": "PARTIAL",
    }[verdict]
    return CriterionEvidenceReview(
        assessment=CriterionAssessment(
            "review:" + bundle.criterion_id, bundle.criterion_id, outcome, evidence_ids,
        ),
        evidence_lineage=tuple(
            EvidenceLineage(row["evidence_id"], row["provenance_root"])
            for row in bundle.evidence
        ),
        adjudication={
            "verdict": verdict,
            "policy": {"id": "fixture-policy", "version": "1"},
            "evidence_refs": list(evidence_ids),
        },
    )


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
            "claim_proposals": (CriterionClaimProposal(
                "freshwater",
                {"claim_id": "claim-freshwater", "proposition": "Scoped freshwater availability claim"},
            ),),
        }

    def execution(self, option, *, evidence_rows=None, usefulness="USEFUL", cost=1):
        rows = tuple(evidence_rows or (make_evidence(),))
        ids = tuple(row["evidence_id"] for row in rows)
        return LearningActionExecution(
            observed=ObservedLearningAction(
                action_id=option.action_id, execution_status="SUCCEEDED",
                actual_artifact_types=("source", "assessment"),
                evidence_ids=ids, actual_cost=cost, usefulness=usefulness,
                reviewer_id="action-outcome-reviewer" if usefulness != "UNASSESSED" else "",
                assessment_basis="Output relevance reviewed" if usefulness != "UNASSESSED" else "",
            ),
            evidence_candidates=rows,
        )

    def reviewer(self, verdict="ACCEPTED", calls=None):
        def review(bundles):
            if calls is not None:
                calls.append(bundles)
            return tuple(make_review(bundle, verdict) for bundle in bundles)
        return review

    def test_runs_executor_then_independent_review_then_rediagnosis(self):
        calls = []
        report = run_learning_decision_cycle(
            **self.inputs(),
            execute_action=lambda option, questions: self.execution(option),
            review_evidence=self.reviewer(calls=calls),
        )
        self.assertEqual(report.initial_diagnosis.gap_criterion_ids, ("freshwater",))
        self.assertEqual(report.final_diagnosis.gap_criterion_ids, ())
        self.assertEqual(report.stop_reason, "ALL_CRITERIA_SUPPORTED")
        self.assertEqual(report.actual_cost, 1)
        self.assertFalse(report.automatic_knowledge_acceptance)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0].claim["claim_id"], "claim-freshwater")
        self.assertEqual(len(report.iterations[0].evidence_reviews), 1)
        self.assertIn("EVIDENCE_REVIEWED", [event.event_type for event in report.events])

    def test_executor_cannot_return_assessment_or_lineage_as_execution_fields(self):
        with self.assertRaises(TypeError):
            LearningActionExecution(
                observed=None, evidence_candidates=(),
                assessments=(), evidence_lineage=(),
            )

    def test_no_evidence_candidates_does_not_update_gap_state(self):
        report = run_learning_decision_cycle(
            **self.inputs(),
            execute_action=lambda option, questions: self.execution(
                option, evidence_rows=(), usefulness="UNASSESSED",
            ),
            review_evidence=self.reviewer(),
        )
        self.assertEqual(report.final_diagnosis.gap_criterion_ids, ("freshwater",))
        self.assertNotEqual(report.stop_reason, "ALL_CRITERIA_SUPPORTED")

    def test_reviewer_cannot_assess_criterion_outside_action_evidence(self):
        def wrong_review(bundles):
            result = make_review(bundles[0])
            bad = CriterionAssessment("bad", "other-gap", "SUPPORTS", ("evidence-1",))
            return (CriterionEvidenceReview(bad, result.evidence_lineage, result.adjudication),)
        with self.assertRaisesRegex(ValueError, "without action evidence"):
            run_learning_decision_cycle(
                **self.inputs(),
                execute_action=lambda option, questions: self.execution(option),
                review_evidence=wrong_review,
            )

    def test_reviewer_lineage_must_match_raw_candidates(self):
        def incomplete_review(bundles):
            result = make_review(bundles[0])
            return (CriterionEvidenceReview(
                result.assessment, (), result.adjudication,
            ),)
        with self.assertRaisesRegex(ValueError, "lineage must exactly match"):
            run_learning_decision_cycle(
                **self.inputs(),
                execute_action=lambda option, questions: self.execution(option),
                review_evidence=incomplete_review,
            )

    def test_unassessed_action_is_held(self):
        report = run_learning_decision_cycle(
            **self.inputs(),
            execute_action=lambda option, questions: self.execution(
                option, usefulness="UNASSESSED",
            ),
            review_evidence=self.reviewer(),
        )
        self.assertEqual(report.stop_reason, "HOLD_FOR_REVIEW")
        self.assertEqual(report.final_diagnosis.gap_criterion_ids, ("freshwater",))

    def test_missing_permission_prevents_execution(self):
        called = []
        report = run_learning_decision_cycle(
            **self.inputs(permissions=()),
            execute_action=lambda option, questions: called.append(option),
            review_evidence=self.reviewer(),
        )
        self.assertEqual(called, [])
        self.assertEqual(report.final_diagnosis.gap_criterion_ids, ("freshwater",))

    def test_actual_cost_overrun_does_not_update_diagnosis(self):
        report = run_learning_decision_cycle(
            **self.inputs(budget=5),
            execute_action=lambda option, questions: self.execution(option, cost=6),
            review_evidence=self.reviewer(),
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
            **inputs,
            execute_action=lambda option, questions: called.append(option),
            review_evidence=self.reviewer(),
        )
        self.assertEqual(called, [])
        self.assertEqual(report.stop_reason, "ALL_CRITERIA_SUPPORTED")


if __name__ == "__main__":
    unittest.main()
