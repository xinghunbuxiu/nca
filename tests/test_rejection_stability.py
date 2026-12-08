import unittest

from experiments.evaluate_rejection_stability import (
    CONDITIONS, SEEDS, evaluate_condition, run_experiment,
)


class RejectionStabilityTests(unittest.TestCase):
    def test_conditions_cover_sample_size_noise_and_imbalance(self):
        self.assertIn("small_balanced", CONDITIONS)
        self.assertIn("medium_noisy", CONDITIONS)
        self.assertIn("imbalanced", CONDITIONS)
        self.assertEqual(len(SEEDS), 5)

    def test_condition_reports_threshold_and_coverage_ranges(self):
        result = evaluate_condition("small_balanced", *CONDITIONS["small_balanced"])
        self.assertEqual(len(result["runs"]), 5)
        self.assertGreaterEqual(result["summary"]["density_threshold_mean"]["range"], 0)
        self.assertGreaterEqual(result["summary"]["prototype_margin_threshold"]["range"], 0)
        for policy in ("fixed_distance", "local_density", "uncertainty_boundary"):
            self.assertIn(policy, result["summary"]["known_coverage"])
            self.assertIn(policy, result["summary"]["ood_acceptance_rate"])

    def test_full_experiment_protocol(self):
        result = run_experiment()
        self.assertTrue(result["passed"])
        self.assertEqual(set(result["conditions"]), set(CONDITIONS))


if __name__ == "__main__":
    unittest.main()
