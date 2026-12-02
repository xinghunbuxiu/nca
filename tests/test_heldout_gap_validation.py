import unittest

from experiments.evaluate_heldout_gap_validation import (
    SCENARIOS,
    SEEDS,
    evaluate_case,
    make_dataset,
)


class HeldoutGapValidationTests(unittest.TestCase):
    def test_uses_untouched_seed_range(self):
        self.assertEqual(SEEDS, tuple(range(91, 99)))

    def test_eight_scenarios_are_declared(self):
        self.assertEqual(len(SCENARIOS), 8)

    def test_curved_ring_and_multilobed_controls_are_single_group(self):
        for scenario in ("pure_curved_arc", "pure_ring", "pure_two_lobed_bridge", "pure_skewed"):
            rows, labels = make_dataset(91, scenario)
            self.assertEqual(len(rows), 48)
            self.assertEqual(set(labels.values()), {0})

    def test_mixed_controls_have_two_groups(self):
        for scenario in (
            "mixed_clear",
            "mixed_partial_overlap",
            "mixed_irrelevant_dimensions",
            "mixed_scale_imbalance",
        ):
            rows, labels = make_dataset(91, scenario)
            self.assertEqual(len(rows), 48)
            self.assertEqual(set(labels.values()), {0, 1})

    def test_filter_never_creates_a_baseline_candidate(self):
        for scenario in SCENARIOS:
            result = evaluate_case(91, scenario)
            self.assertFalse(
                result["corroborated_split_signal"] and not result["baseline_split_signal"]
            )

    def test_hidden_labels_not_in_decision_output(self):
        result = evaluate_case(91, "pure_ring")
        self.assertNotIn("labels", result)
        self.assertIn("baseline_split_signal", result)
        self.assertIn("corroborated_split_signal", result)


if __name__ == "__main__":
    unittest.main()
