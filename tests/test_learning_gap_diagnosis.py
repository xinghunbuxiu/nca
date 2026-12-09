import unittest

from nca.learning_gap_diagnosis import (
    CriterionAssessment, EvidenceLineage, SuccessCriterion, diagnose_learning_gaps,
)


class LearningGapDiagnosisTests(unittest.TestCase):
    def setUp(self):
        self.criteria = (
            SuccessCriterion("c-supported", "Demonstrate capability", 2),
            SuccessCriterion("c-partial", "Demonstrate partial capability"),
            SuccessCriterion("c-unknown", "No evidence yet"),
            SuccessCriterion("c-conflict", "Resolve contradictory results"),
        )
        self.lineage = (
            EvidenceLineage("e1", "root-a"),
            EvidenceLineage("e2", "root-a"),
            EvidenceLineage("e3", "root-b"),
            EvidenceLineage("e4", "root-c"),
            EvidenceLineage("e5", "root-d"),
        )

    def test_classifies_all_four_states_and_deduplicates_lineage(self):
        assessments = (
            CriterionAssessment("a1", "c-supported", "SUPPORTS", ("e1",)),
            CriterionAssessment("a2", "c-supported", "SUPPORTS", ("e2",)),
            CriterionAssessment("a3", "c-supported", "SUPPORTS", ("e3",)),
            CriterionAssessment("a4", "c-partial", "PARTIAL", ("e4",)),
            CriterionAssessment("a5", "c-conflict", "SUPPORTS", ("e4",)),
            CriterionAssessment("a6", "c-conflict", "CHALLENGES", ("e5",)),
        )
        result = diagnose_learning_gaps(
            task_id="task-1", criteria=self.criteria,
            assessments=assessments, evidence_lineage=self.lineage,
        )
        statuses = {item.criterion_id: item.status for item in result.criteria}
        self.assertEqual(statuses, {
            "c-supported": "SUPPORTED", "c-partial": "PARTIAL",
            "c-unknown": "UNKNOWN", "c-conflict": "CONFLICTED",
        })
        supported = result.criteria[0]
        self.assertEqual(supported.independent_provenance_roots, ("root-a", "root-b"))
        self.assertEqual(result.gap_criterion_ids, ("c-partial", "c-unknown", "c-conflict"))
        self.assertEqual(result.unresolved_criterion_ids, ("c-unknown", "c-conflict"))

    def test_same_upstream_source_does_not_meet_independence_threshold(self):
        result = diagnose_learning_gaps(
            task_id="task", criteria=(self.criteria[0],),
            assessments=(
                CriterionAssessment("a1", "c-supported", "SUPPORTS", ("e1",)),
                CriterionAssessment("a2", "c-supported", "SUPPORTS", ("e2",)),
            ), evidence_lineage=self.lineage,
        )
        self.assertEqual(result.criteria[0].status, "PARTIAL")

    def test_challenge_alone_is_a_gap_not_support(self):
        result = diagnose_learning_gaps(
            task_id="task", criteria=(SuccessCriterion("c", "goal"),),
            assessments=(CriterionAssessment("a", "c", "CHALLENGES", ("e4",)),),
            evidence_lineage=self.lineage,
        )
        self.assertEqual(result.criteria[0].status, "PARTIAL")

    def test_unknown_evidence_reference_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown evidence"):
            diagnose_learning_gaps(
                task_id="task", criteria=(SuccessCriterion("c", "goal"),),
                assessments=(CriterionAssessment("a", "c", "SUPPORTS", ("missing",)),),
                evidence_lineage=self.lineage,
            )

    def test_unknown_criterion_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown criterion"):
            diagnose_learning_gaps(
                task_id="task", criteria=(SuccessCriterion("c", "goal"),),
                assessments=(CriterionAssessment("a", "other", "SUPPORTS", ("e1",)),),
                evidence_lineage=self.lineage,
            )

    def test_duplicate_provenance_is_not_duplicate_evidence_id(self):
        with self.assertRaisesRegex(ValueError, "evidence IDs must be unique"):
            diagnose_learning_gaps(
                task_id="task", criteria=(SuccessCriterion("c", "goal"),),
                assessments=(),
                evidence_lineage=(EvidenceLineage("e1", "root"), EvidenceLineage("e1", "root")),
            )

    def test_empty_assessments_leave_criterion_unknown(self):
        result = diagnose_learning_gaps(
            task_id="task", criteria=(SuccessCriterion("c", "goal"),),
            assessments=(), evidence_lineage=(),
        )
        self.assertEqual(result.criteria[0].status, "UNKNOWN")

    def test_invalid_threshold_rejected(self):
        with self.assertRaises(ValueError):
            SuccessCriterion("c", "goal", 0).validate()


if __name__ == "__main__":
    unittest.main()
