import unittest

from experiments.evaluate_feature_robustness import (
    SEEDS,
    evaluate_seed,
    heldout_distance_auc,
    make_partition,
    run_experiment,
)


class FeatureRobustnessTests(unittest.TestCase):
    def test_pairwise_auc_treats_equal_distances_as_half(self):
        from nca.concepts import Observation
        rows = [
            Observation("a1", (0.0,)),
            Observation("a2", (0.0,)),
            Observation("b1", (0.0,)),
            Observation("b2", (0.0,)),
        ]
        labels = {"a1": 0, "a2": 0, "b1": 1, "b2": 1}
        self.assertEqual(heldout_distance_auc(rows, labels), 0.5)

    def test_each_seed_has_disjoint_train_and_test_observation_ids(self):
        train, _ = make_partition("gaussian_baseline", SEEDS[0], split="train")
        test, _ = make_partition("gaussian_baseline", SEEDS[0], split="test")
        self.assertTrue({row.observation_id for row in train}.isdisjoint(
            row.observation_id for row in test))

    def test_dimension_growth_scenario_has_thirty_dimensions(self):
        train, _ = make_partition("dimensionality_30", SEEDS[0], split="train")
        self.assertEqual(len(train[0].values), 30)

    def test_each_method_scores_only_heldout_partition(self):
        result = evaluate_seed("gaussian_baseline", SEEDS[0])
        self.assertEqual(result["train_observations"], 108)
        self.assertEqual(result["heldout_observations"], 108)
        self.assertEqual(set(result["heldout_pairwise_distance_auc"]), {
            "raw", "zscore", "robust"
        })
        self.assertTrue(all(0.0 <= value <= 1.0 for value in
                            result["heldout_pairwise_distance_auc"].values()))

    def test_all_scenarios_and_seeds_are_evaluated(self):
        result = run_experiment()
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["scenarios"]), 6)
        for scenario in result["scenarios"].values():
            self.assertEqual(len(scenario["runs"]), len(SEEDS))
            self.assertEqual(len(scenario["summary"]["robust"]["per_seed"]), len(SEEDS))


if __name__ == "__main__":
    unittest.main()
