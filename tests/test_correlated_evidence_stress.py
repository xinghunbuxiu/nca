import unittest

from experiments.evaluate_correlated_evidence_stress import (
    CHANNEL_ERROR_RATE, CORRELATIONS, MISSING_RATE, PAIR_COUNT, SEEDS,
    _channel_status, _paired_errors, run_experiment,
)


class CorrelatedEvidenceStressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run_experiment()

    def test_channel_error_marginal_is_preserved(self):
        import random
        for rho in CORRELATIONS:
            rng = random.Random(100 + int(rho * 100))
            samples = [_paired_errors(rng, rho) for _ in range(20000)]
            left = sum(pair[0] for pair in samples) / len(samples)
            right = sum(pair[1] for pair in samples) / len(samples)
            self.assertAlmostEqual(left, CHANNEL_ERROR_RATE, delta=0.015)
            self.assertAlmostEqual(right, CHANNEL_ERROR_RATE, delta=0.015)

    def test_correlation_changes_joint_error_frequency(self):
        import random
        frequencies = []
        for rho in CORRELATIONS:
            rng = random.Random(300 + int(rho * 100))
            samples = [_paired_errors(rng, rho) for _ in range(20000)]
            frequencies.append(sum(a and b for a, b in samples) / len(samples))
        self.assertTrue(all(a <= b + 0.005 for a, b in zip(frequencies, frequencies[1:])))
        self.assertGreater(frequencies[-1], frequencies[0] * 3)

    def test_unknown_channel_statuses_are_not_decisive(self):
        self.assertEqual(_channel_status(True, False, True, "geometry"),
                         "UNKNOWN_GEOMETRY")
        self.assertEqual(_channel_status(False, True, True, "attribute"),
                         "UNKNOWN_INSUFFICIENT")

    def test_all_seed_correlation_combinations_are_evaluated(self):
        result = run_experiment()
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["runs"]), len(SEEDS) * len(CORRELATIONS))
        self.assertEqual(result["protocol"]["total_pairs"],
                         len(SEEDS) * len(CORRELATIONS) * PAIR_COUNT)

    def test_empirical_marginal_error_rates_stay_near_target(self):
        result = run_experiment()
        self.assertTrue(all(
            abs(result["grouped_summary"][str(rho)]["geometry_empirical_error_rate"] - CHANNEL_ERROR_RATE) < 0.01
            and abs(result["grouped_summary"][str(rho)]["attribute_empirical_error_rate"] - CHANNEL_ERROR_RATE) < 0.01
            for rho in CORRELATIONS
        ))
        self.assertTrue(result["assertions"]["joint_error_rate_increases_with_correlation"])

    def test_missingness_is_declared_in_protocol(self):
        result = run_experiment()
        self.assertEqual(result["protocol"]["missing_rate_per_channel"], MISSING_RATE)

    def test_false_consensus_rises_under_shared_errors(self):
        result = run_experiment()
        summary = result["grouped_summary"]
        self.assertGreater(summary["1.0"]["false_consensus_rate"],
                           summary["0.0"]["false_consensus_rate"])

    def test_production_code_is_not_changed(self):
        result = run_experiment()
        self.assertTrue(result["assertions"][
            "production_fusion_and_learning_modules_unchanged"
        ])


if __name__ == "__main__":
    unittest.main()
