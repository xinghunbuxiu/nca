import unittest

from experiments.evaluate_density_aware_split_abstention import (
    GAP_RATIO_THRESHOLD,
    SEEDS,
    SCENARIOS,
    evaluate_case,
    projection_gap_ratio,
)


class DensityAwareSplitAbstentionTests(unittest.TestCase):
    def test_protocol_uses_new_seed_set(self):
        self.assertEqual(SEEDS, tuple(range(71, 79)))
        self.assertEqual(len(SCENARIOS), 8)

    def test_clear_projection_gap_is_large(self):
        values = ((-3.0,), (-2.9,), (-2.8,), (2.8,), (2.9,), (3.0,))
        ratio = projection_gap_ratio(values, (0, 0, 0, 1, 1, 1))
        self.assertIsNotNone(ratio)
        self.assertGreater(ratio, GAP_RATIO_THRESHOLD)

    def test_contiguous_partition_has_small_gap_ratio(self):
        values = ((0.0,), (1.0,), (2.0,), (3.0,))
        ratio = projection_gap_ratio(values, (0, 0, 1, 1))
        self.assertIsNotNone(ratio)
        self.assertLess(ratio, GAP_RATIO_THRESHOLD)

    def test_overlapping_projection_returns_zero_gap(self):
        values = ((0.0,), (1.0,), (2.0,), (3.0,))
        ratio = projection_gap_ratio(values, (0, 1, 0, 1))
        self.assertEqual(ratio, 0.0)

    def test_case_status_is_explicit(self):
        result = evaluate_case(71, "mixed_clear")
        self.assertIn(
            result["status"],
            {"SPLIT_SIGNAL_CORROBORATED", "WEAK_GAP_ABSTAIN", "NO_SPLIT_SIGNAL_NOT_PROOF"},
        )

    def test_hidden_group_count_does_not_enter_decision_fields(self):
        result = evaluate_case(71, "pure_elongated")
        self.assertNotIn("hidden_group_count", result)
        self.assertIn("baseline_split_signal", result)
        self.assertIn("corroborated_split_signal", result)


if __name__ == "__main__":
    unittest.main()
