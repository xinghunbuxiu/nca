import unittest

from nca.segmentation06_source_calibration import (
    CalibrationRecord, estimate_source_reliability,
)


class Segmentation06CalibrationTests(unittest.TestCase):
    def test_known_counts_produce_exact_beta_posterior(self):
        records = [
            CalibrationRecord("c1", "A", "yes", "yes"),
            CalibrationRecord("c2", "A", "no", "yes"),
            CalibrationRecord("c3", "A", "yes", "yes"),
        ]
        result = estimate_source_reliability(records, {"A": "group-a"})
        estimate = result["source_estimates"]["A"]
        self.assertEqual((estimate["posterior_alpha"], estimate["posterior_beta"]), (3.0, 2.0))
        self.assertAlmostEqual(estimate["posterior_mean"], 0.6)
        self.assertEqual(estimate["calibration_count"], 3)
        self.assertEqual(result["target_evidence_used"], False)

    def test_zero_samples_leave_prior_and_mark_uncalibrated(self):
        result = estimate_source_reliability([], {"A": "group-a"}, alpha_prior=2, beta_prior=3)
        estimate = result["source_estimates"]["A"]
        self.assertEqual((estimate["posterior_alpha"], estimate["posterior_beta"]), (2.0, 3.0))
        self.assertEqual(estimate["calibration_status"], "UNCALIBRATED")
        self.assertAlmostEqual(estimate["posterior_mean"], 0.4)

    def test_uncertainty_band_is_reported_and_bounded(self):
        result = estimate_source_reliability([], {"A": "g"})
        low, high = result["source_estimates"]["A"]["normal_approx_95_interval"]
        self.assertGreaterEqual(low, 0.0)
        self.assertLessEqual(high, 1.0)
        self.assertLess(low, 0.5)
        self.assertGreater(high, 0.5)
        self.assertIn("NOT_EXACT", result["interval_method"])

    def test_shared_correlation_group_is_explicit(self):
        result = estimate_source_reliability([], {"A": "same", "B": "same"})
        self.assertEqual(result["source_estimates"]["A"]["dependence_status"], "SHARED_CORRELATION_GROUP")
        self.assertEqual(result["group_sizes"]["same"], 2)
        self.assertIn("Do not multiply", result["aggregation_warning"])

    def test_unique_group_does_not_claim_independence(self):
        result = estimate_source_reliability([], {"A": "g1", "B": "g2"})
        self.assertEqual(result["source_estimates"]["A"]["dependence_status"],
                         "GROUP_UNIQUE_NOT_PROOF_OF_INDEPENDENCE")

    def test_duplicate_calibration_id_rejected(self):
        records = [CalibrationRecord("x", "A", "y", "y"), CalibrationRecord("x", "A", "n", "y")]
        with self.assertRaisesRegex(ValueError, "unique"):
            estimate_source_reliability(records, {"A": "g"})

    def test_unknown_source_and_invalid_prior_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown"):
            estimate_source_reliability([CalibrationRecord("x", "B", "y", "y")], {"A": "g"})
        with self.assertRaisesRegex(ValueError, "positive"):
            estimate_source_reliability([], {"A": "g"}, alpha_prior=0)

    def test_target_feedback_cannot_be_silently_passed_as_calibration(self):
        with self.assertRaisesRegex(ValueError, "CalibrationRecord"):
            estimate_source_reliability([{"source_id": "A", "target_answer": "yes"}], {"A": "g"})


if __name__ == "__main__":
    unittest.main()
