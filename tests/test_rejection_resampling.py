import unittest

from experiments.evaluate_rejection_resampling import (
    NOISE_LEVELS, POLICIES, RESAMPLES, SCENARIOS, SEEDS, TRAIN_FRACTION,
    evaluate_noise_condition, run_experiment,
)


class RejectionResamplingTests(unittest.TestCase):
    def test_protocol_has_repeated_unstratified_resampling(self):
        self.assertEqual(len(SEEDS), 6)
        self.assertEqual(RESAMPLES, 8)
        self.assertEqual(TRAIN_FRACTION, 0.80)
        self.assertEqual(set(NOISE_LEVELS), {"clean", "noisy"})

    def test_four_ood_and_ambiguity_geometries_are_defined(self):
        self.assertEqual(
            set(SCENARIOS),
            {"directional_ood", "radial_ood", "dense_novel_cluster", "ambiguous_boundary"},
        )
        self.assertEqual(set(POLICIES), {"fixed_distance", "local_density", "uncertainty_boundary"})

    def test_condition_reports_instability_and_coverage(self):
        result = evaluate_noise_condition("clean", NOISE_LEVELS["clean"])
        self.assertEqual(result["fit_count"], 48)
        for scenario in SCENARIOS:
            for policy in POLICIES:
                metrics = result["scenarios"][scenario][policy]
                self.assertIn("outcome_instability", metrics)
                self.assertIn("known_coverage", metrics)

    def test_full_experiment_protocol(self):
        result = run_experiment()
        self.assertTrue(result["passed"])
        self.assertEqual(set(result["conditions"]), {"clean", "noisy"})


if __name__ == "__main__":
    unittest.main()
