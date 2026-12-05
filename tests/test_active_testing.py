import unittest

from nca.active_testing import TestProposal, rank_discriminating_tests
from nca.hypotheses import Hypothesis


class ActiveTestSelectionTests(unittest.TestCase):
    def setUp(self):
        self.hypotheses = (
            Hypothesis("h-a", "q-1", "claim A", "outcome A", "scope"),
            Hypothesis("h-b", "q-1", "claim B", "outcome B", "scope"),
            Hypothesis("h-c", "q-1", "claim C", "outcome C", "scope"),
        )

    def test_ranks_test_that_separates_most_hypothesis_pairs(self):
        proposals = (
            TestProposal("weak", "q-1", (("h-a", "yes"), ("h-b", "yes"), ("h-c", "no"))),
            TestProposal("strong", "q-1", (("h-a", "red"), ("h-b", "blue"), ("h-c", "green"))),
            TestProposal("useless", "q-1", (("h-a", "same"), ("h-b", "same"), ("h-c", "same"))),
        )
        ranked = rank_discriminating_tests(self.hypotheses, proposals)
        self.assertEqual([item.test_id for item in ranked], ["strong", "weak"])
        self.assertEqual(ranked[0].separated_pairs, 3)
        self.assertEqual(ranked[0].separation_ratio, 1.0)
        self.assertEqual(ranked[1].separated_pairs, 2)

    def test_used_tests_are_not_recommended_again(self):
        proposal = TestProposal("t-1", "q-1", (("h-a", "x"), ("h-b", "y"), ("h-c", "y")))
        self.assertEqual(rank_discriminating_tests(self.hypotheses, [proposal], ["t-1"]), ())

    def test_identical_predictions_are_not_discriminating(self):
        proposal = TestProposal("t-1", "q-1", (("h-a", "x"), ("h-b", "x"), ("h-c", "x")))
        self.assertEqual(rank_discriminating_tests(self.hypotheses, [proposal]), ())

    def test_every_hypothesis_must_have_exactly_one_prediction(self):
        missing = TestProposal("t-1", "q-1", (("h-a", "x"), ("h-b", "y")))
        with self.assertRaisesRegex(ValueError, "every hypothesis"):
            rank_discriminating_tests(self.hypotheses, [missing])

    def test_wrong_question_is_rejected(self):
        proposal = TestProposal("t-1", "q-2", (("h-a", "x"), ("h-b", "y"), ("h-c", "z")))
        with self.assertRaisesRegex(ValueError, "different question"):
            rank_discriminating_tests(self.hypotheses, [proposal])

    def test_duplicate_hypothesis_prediction_is_rejected(self):
        proposal = TestProposal("t-1", "q-1", (("h-a", "x"), ("h-a", "y"), ("h-c", "z")))
        with self.assertRaisesRegex(ValueError, "duplicate hypothesis"):
            rank_discriminating_tests(self.hypotheses, [proposal])


if __name__ == "__main__":
    unittest.main()
