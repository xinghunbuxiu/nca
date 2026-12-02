import unittest

from experiments.evaluate_secondary_view_geometry_stress import (
    SCENARIOS,
    SEEDS,
    THRESHOLD_SWEEP,
    evaluate_case,
    make_dataset,
)


class SecondaryViewGeometryStressTests(unittest.TestCase):
    def test_protocol_has_eight_scenarios_and_seeds(self):
        self.assertEqual(len(SCENARIOS), 8)
        self.assertEqual(len(SEEDS), 8)

    def test_pure_controls_have_one_hidden_group(self):
        for scenario in ("pure_isotropic", "pure_elongated", "pure_skewed"):
            rows, labels = make_dataset(61, scenario)
            self.assertEqual(len(rows), 48)
            self.assertEqual(set(labels.values()), {0})

    def test_mixed_controls_have_two_hidden_groups(self):
        for scenario in (
            "mixed_clear",
            "mixed_unequal_density",
            "mixed_partial_overlap",
            "mixed_irrelevant_dimensions",
            "mixed_scale_imbalance",
        ):
            rows, labels = make_dataset(61, scenario)
            self.assertEqual(len(rows), 48)
            self.assertEqual(set(labels.values()), {0, 1})

    def test_unequal_density_control_is_imbalanced(self):
        _, labels = make_dataset(61, "mixed_unequal_density")
        self.assertEqual(list(labels.values()).count(0), 36)
        self.assertEqual(list(labels.values()).count(1), 12)

    def test_irrelevant_dimension_stress_is_eight_dimensional(self):
        rows, _ = make_dataset(61, "mixed_irrelevant_dimensions")
        self.assertTrue(all(len(row.values) == 8 for row in rows))

    def test_threshold_sweep_is_ordered(self):
        self.assertEqual(tuple(sorted(THRESHOLD_SWEEP)), THRESHOLD_SWEEP)

    def test_evaluation_does_not_emit_positive_identity_claim(self):
        result = evaluate_case(61, "mixed_clear")
        self.assertIn(
            result["status"],
            {"MULTIMODAL_SPLIT_SIGNAL", "NO_SPLIT_SIGNAL_NOT_PROOF"},
        )
        self.assertNotIn("CONFIRMED_SAME_CONCEPT", result["status"])


if __name__ == "__main__":
    unittest.main()
