import unittest

from experiments.evaluate_unknown_rejection import (
    SCENARIOS,
    SEEDS,
    evaluate_one,
    fit_boundary_threshold,
    fit_density_thresholds,
    make_training,
    run_experiment,
)


class UnknownRejectionTests(unittest.TestCase):
    def test_calibration_is_training_only_and_per_concept(self):
        train, _ = make_training(SEEDS[0])
        from experiments.evaluate_unknown_rejection import fit_model
        learner, members = fit_model(train)
        density = fit_density_thresholds(members)
        boundary = fit_boundary_threshold(members)
        self.assertEqual(set(density), set(members))
        self.assertTrue(all(value > 0 for value in density.values()))
        self.assertGreaterEqual(boundary, 1.0)
        self.assertGreaterEqual(len(learner.concepts), 2)

    def test_each_scenario_reports_all_rejection_policies(self):
        result = evaluate_one(SEEDS[0], "far_outliers")
        self.assertEqual(set(result["policies"]), {
            "fixed_distance", "local_density", "uncertainty_boundary"
        })
        self.assertEqual(result["policies"]["fixed_distance"]["ood_total"], 24)

    def test_far_directional_outliers_expose_margin_only_risk(self):
        result = evaluate_one(SEEDS[0], "far_outliers")
        margin = result["policies"]["uncertainty_boundary"]
        self.assertGreater(margin["accepted_ood"], 0)
        self.assertGreater(margin["false_confident_rate_all"], 0)

    def test_no_policy_collapses_to_zero_known_coverage_on_baseline(self):
        result = evaluate_one(SEEDS[0], "in_distribution")
        for metrics in result["policies"].values():
            self.assertGreater(metrics["known_coverage"], 0.25)

    def test_all_scenarios_and_seeds_run(self):
        result = run_experiment()
        self.assertTrue(result["passed"])
        self.assertEqual(set(result["scenarios"]), set(SCENARIOS))
        for scenario in result["scenarios"].values():
            self.assertEqual(len(scenario["runs"]), len(SEEDS))


if __name__ == "__main__":
    unittest.main()
