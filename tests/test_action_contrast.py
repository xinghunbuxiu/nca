import unittest

from nca.active_exploration import ActionExperience, MotorCommand
from nca.action_contrast import compare_matched_action_outcomes


class ActionContrastTests(unittest.TestCase):
    def setUp(self):
        self.left = MotorCommand("left", (-0.1, 0.0))
        self.right = MotorCommand("right", (0.1, 0.0))

    def test_matches_only_identical_starting_perceptions(self):
        items = (
            ActionExperience(1, frozenset({"start:a"}), self.left, frozenset({"out:a"})),
            ActionExperience(2, frozenset({"start:a"}), self.right, frozenset({"out:a"})),
            ActionExperience(3, frozenset({"start:b"}), self.left, frozenset({"out:b"})),
        )
        result = compare_matched_action_outcomes(items, self.left, self.right)
        self.assertEqual(result.matched_pair_count, 1)
        self.assertEqual(result.status, "INSUFFICIENT_MATCHED_EXPERIENCE")

    def test_similar_outcomes_need_repeated_matched_pairs(self):
        items = (
            ActionExperience(1, frozenset({"start"}), self.left, frozenset({"a", "b"})),
            ActionExperience(2, frozenset({"start"}), self.right, frozenset({"a", "b"})),
            ActionExperience(3, frozenset({"start"}), self.left, frozenset({"a", "c"})),
            ActionExperience(4, frozenset({"start"}), self.right, frozenset({"a", "c"})),
        )
        result = compare_matched_action_outcomes(items, self.left, self.right)
        self.assertEqual(result.matched_pair_count, 2)
        self.assertEqual(result.status, "SIMILAR_OBSERVED_OUTCOMES")
        self.assertEqual(result.mean_outcome_similarity, 1.0)

    def test_different_outcomes_are_reported_without_causal_claim(self):
        items = (
            ActionExperience(1, frozenset({"start"}), self.left, frozenset({"out:left"})),
            ActionExperience(2, frozenset({"start"}), self.right, frozenset({"out:right"})),
            ActionExperience(3, frozenset({"start"}), self.left, frozenset({"out:left"})),
            ActionExperience(4, frozenset({"start"}), self.right, frozenset({"out:right"})),
        )
        result = compare_matched_action_outcomes(items, self.left, self.right)
        self.assertEqual(result.status, "DIFFERENT_OBSERVED_OUTCOMES")
        self.assertEqual(result.mean_outcome_similarity, 0.0)

    def test_mixed_results_are_not_collapsed_to_one_answer(self):
        items = (
            ActionExperience(1, frozenset({"start"}), self.left, frozenset({"a"})),
            ActionExperience(2, frozenset({"start"}), self.right, frozenset({"a"})),
            ActionExperience(3, frozenset({"start"}), self.left, frozenset({"b"})),
            ActionExperience(4, frozenset({"start"}), self.right, frozenset({"c"})),
        )
        result = compare_matched_action_outcomes(items, self.left, self.right)
        self.assertEqual(result.status, "MIXED_OBSERVED_OUTCOMES")

    def test_unmatched_starting_contexts_are_not_paired(self):
        items = (
            ActionExperience(1, frozenset({"start:a"}), self.left, frozenset({"out"})),
            ActionExperience(2, frozenset({"start:b"}), self.right, frozenset({"out"})),
        )
        result = compare_matched_action_outcomes(items, self.left, self.right)
        self.assertEqual(result.matched_pair_count, 0)
        self.assertEqual(result.status, "INSUFFICIENT_MATCHED_EXPERIENCE")

    def test_rejects_invalid_commands_thresholds_and_duplicate_sequences(self):
        with self.assertRaises(ValueError):
            compare_matched_action_outcomes((), self.left, self.left)
        with self.assertRaises(ValueError):
            compare_matched_action_outcomes((), self.left, self.right, similarity_threshold=2)
        duplicate = (
            ActionExperience(1, frozenset({"s"}), self.left, frozenset({"a"})),
            ActionExperience(1, frozenset({"s"}), self.right, frozenset({"b"})),
        )
        with self.assertRaises(ValueError):
            compare_matched_action_outcomes(duplicate, self.left, self.right)


if __name__ == "__main__":
    unittest.main()
