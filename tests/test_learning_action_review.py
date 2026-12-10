import unittest

from nca.learning_action_review import (
    ObservedLearningAction,
    PlannedLearningAction,
    review_learning_action,
)


class LearningActionReviewTests(unittest.TestCase):
    def plan(self):
        return PlannedLearningAction("search-1", ("source", "evidence"), 5)

    def test_complete_useful_result_moves_to_evidence_assessment(self):
        observed = ObservedLearningAction(
            "search-1", "SUCCEEDED", ("source", "evidence"),
            ("ev-1",), 4, "USEFUL", "reviewer-1", "Evidence is relevant to the diagnosed gap.",
        )
        review = review_learning_action(self.plan(), observed)
        self.assertEqual(review.findings, ("EXPECTED_OUTPUTS_OBSERVED",))
        self.assertEqual(review.next_step, "ASSESS_EVIDENCE")
        self.assertFalse(review.gap_solved)

    def test_missing_output_and_not_useful_result_requires_replanning(self):
        observed = ObservedLearningAction(
            "search-1", "PARTIAL", ("source",), ("ev-1",), 7,
            "NOT_USEFUL", "reviewer-1", "The source does not address the question.",
        )
        review = review_learning_action(self.plan(), observed)
        self.assertEqual(review.missing_artifact_types, ("evidence",))
        self.assertEqual(review.findings, (
            "EXECUTION_PARTIAL", "EXPECTED_OUTPUT_MISSING", "COST_OVERRUN",
            "OUTPUT_ASSESSED_NOT_USEFUL",
        ))
        self.assertEqual(review.cost_delta, 2)
        self.assertEqual(review.next_step, "REPLAN")

    def test_unassessed_result_is_held_not_counted_as_learning(self):
        observed = ObservedLearningAction(
            "search-1", "SUCCEEDED", ("source", "evidence"),
            ("ev-1",), 5, "UNASSESSED",
        )
        review = review_learning_action(self.plan(), observed)
        self.assertEqual(review.next_step, "HOLD_FOR_REVIEW")
        self.assertIn("OUTPUT_USEFULNESS_UNASSESSED", review.findings)
        self.assertFalse(review.gap_solved)

    def test_failed_execution_requires_replanning_even_without_outputs(self):
        observed = ObservedLearningAction(
            "search-1", "FAILED", (), (), 1, "UNASSESSED",
        )
        review = review_learning_action(self.plan(), observed)
        self.assertIn("EXECUTION_FAILED", review.findings)
        self.assertIn("EXPECTED_OUTPUT_MISSING", review.findings)
        self.assertEqual(review.next_step, "REPLAN")

    def test_unexpected_outputs_are_preserved_and_reported(self):
        observed = ObservedLearningAction(
            "search-1", "SUCCEEDED", ("source", "evidence", "dataset"),
            ("ev-1",), 5, "USEFUL", "reviewer-1", "Dataset may support follow-up analysis.",
        )
        review = review_learning_action(self.plan(), observed)
        self.assertEqual(review.unexpected_artifact_types, ("dataset",))
        self.assertIn("UNEXPECTED_OUTPUT_OBSERVED", review.findings)

    def test_action_identity_must_match(self):
        observed = ObservedLearningAction(
            "other", "FAILED", (), (), 0, "UNASSESSED",
        )
        with self.assertRaisesRegex(ValueError, "IDs must match"):
            review_learning_action(self.plan(), observed)

    def test_useful_assessment_requires_evidence_and_basis(self):
        observed = ObservedLearningAction(
            "search-1", "SUCCEEDED", ("source",), (), 5,
            "USEFUL", "reviewer-1", "Looks good.",
        )
        with self.assertRaisesRegex(ValueError, "evidence references"):
            review_learning_action(self.plan(), observed)

    def test_invalid_cost_and_duplicate_artifacts_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-negative integer"):
            PlannedLearningAction("search-1", ("source",), -1).validate()
        with self.assertRaisesRegex(ValueError, "duplicates"):
            ObservedLearningAction(
                "search-1", "SUCCEEDED", ("source", "source"),
                (), 1, "UNASSESSED",
            ).validate()


if __name__ == "__main__":
    unittest.main()
