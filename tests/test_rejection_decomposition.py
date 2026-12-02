import unittest

from experiments.evaluate_rejection_decomposition import (
    MODES, POLICIES, SCENARIOS, evaluate_condition, run_experiment,
)


class RejectionDecompositionTests(unittest.TestCase):
    def test_three_controlled_modes_are_distinct(self):
        self.assertEqual(set(MODES), {
            "refit_and_recalibrate", "freeze_concepts_recalibrate", "refit_freeze_calibration"
        })
        self.assertEqual(set(POLICIES), {"local_density", "uncertainty_boundary"})

    def test_four_geometries_remain_separate(self):
        self.assertEqual(set(SCENARIOS), {
            "directional_ood", "radial_ood", "dense_novel_cluster", "ambiguous_boundary"
        })

    def test_condition_has_structure_and_prediction_metrics(self):
        result = evaluate_condition("clean", 0.35)
        self.assertEqual(result["fit_count"], 48)
        self.assertIsNotNone(result["structural_stability"]["partition_jaccard"]["mean"])
        for scenario in SCENARIOS:
            for mode in MODES:
                for policy in POLICIES:
                    self.assertIn("known_coverage", result["scenarios"][scenario][mode][policy])

    def test_full_experiment(self):
        result = run_experiment()
        self.assertTrue(result["passed"])
        self.assertEqual(set(result["conditions"]), {"clean", "noisy"})


if __name__ == "__main__":
    unittest.main()
