import unittest

from experiments.compare_learners import make_partition
from experiments.robustness_sweep import run_sweep


class RobustnessSweepTests(unittest.TestCase):
    def test_noise_probability_is_validated_and_deterministic(self):
        clean_a = make_partition(11, 5, 0.0)
        clean_b = make_partition(11, 5, 0.0)
        noisy = make_partition(11, 5, 0.7)
        self.assertEqual(clean_a, clean_b)
        self.assertNotEqual(clean_a, noisy)
        with self.assertRaises(ValueError):
            make_partition(11, 5, 1.1)

    def test_sweep_records_every_seed_noise_model_and_comparison(self):
        report = run_sweep(
            train_seeds=(41, 42),
            test_seeds=(141, 142),
            noise_levels=(0.0, 0.5),
        )
        self.assertEqual(report["scenario_count"], 4)
        self.assertEqual(len(report["per_scenario"]), 4)
        for scenario in report["per_scenario"]:
            self.assertTrue(scenario["train_test_ids_disjoint"])
            self.assertEqual(
                set(scenario["models"]), {"NCA-0.9", "NCA-1.1", "NCA-1.2"}
            )
            self.assertEqual(scenario["train_size"], 90)
            self.assertEqual(scenario["test_size"], 60)
            self.assertEqual(
                set(scenario["comparisons"]),
                {
                    "nca_11_coverage_gt_09",
                    "nca_11_accuracy_gt_09",
                    "nca_12_coverage_gt_09",
                    "nca_12_accuracy_gt_09",
                    "nca_12_matches_11_coverage_accuracy",
                    "nca_12_rule_count_le_11",
                },
            )
        self.assertEqual(
            report["aggregate"]["comparison_rates"]["nca_12_accuracy_gt_09"]["total"],
            4,
        )
        for model in ("NCA-0.9", "NCA-1.1", "NCA-1.2"):
            self.assertEqual(
                report["aggregate"]["metrics"][model]["accuracy"]["count"], 4
            )

    def test_sweep_rejects_invalid_seed_pairing(self):
        with self.assertRaises(ValueError):
            run_sweep(train_seeds=(1,), test_seeds=())
        with self.assertRaises(ValueError):
            run_sweep(train_seeds=(1,), test_seeds=(1,))


if __name__ == "__main__":
    unittest.main()
