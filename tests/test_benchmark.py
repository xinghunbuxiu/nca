import unittest

from experiments.compare_learners import (
    NOISE_FEATURES,
    NOISE_PROBABILITY,
    SAMPLES_PER_GROUP_TEST,
    SAMPLES_PER_GROUP_TRAIN,
    make_partition,
    run_benchmark,
)


class ComparativeBenchmarkTests(unittest.TestCase):
    def test_partitions_are_reproducible_and_disjoint(self):
        train_a = make_partition(1301, SAMPLES_PER_GROUP_TRAIN)
        train_b = make_partition(1301, SAMPLES_PER_GROUP_TRAIN)
        test = make_partition(1302, SAMPLES_PER_GROUP_TEST)
        self.assertEqual(train_a, train_b)
        self.assertFalse(
            {row.entity for row in train_a} & {row.entity for row in test}
        )
        self.assertEqual(len(train_a), 3 * SAMPLES_PER_GROUP_TRAIN)
        self.assertEqual(len(test), 3 * SAMPLES_PER_GROUP_TEST)

    def test_benchmark_compares_all_three_models_on_same_test_size(self):
        report = run_benchmark()
        results = report["results"]
        self.assertEqual(set(results), {"NCA-0.9", "NCA-1.1", "NCA-1.2"})
        self.assertEqual(report["train_size"], 90)
        self.assertEqual(report["test_size"], 60)
        self.assertEqual(report["noise_features"], NOISE_FEATURES)
        self.assertEqual(report["noise_probability"], NOISE_PROBABILITY)
        for metrics in results.values():
            self.assertEqual(metrics["total"], 60)
            self.assertGreaterEqual(metrics["fit_time_ms"], 0)
            self.assertGreaterEqual(metrics["search_size"], 0)
            self.assertGreaterEqual(metrics["rule_count"], 0)

    def test_combination_learners_cover_more_than_single_feature_baseline(self):
        results = run_benchmark()["results"]
        baseline = results["NCA-0.9"]
        for version in ("NCA-1.1", "NCA-1.2"):
            self.assertGreater(
                results[version]["coverage"], baseline["coverage"]
            )
            self.assertGreater(
                results[version]["accuracy"], baseline["accuracy"]
            )

    def test_nca_12_prunes_redundant_rules_without_losing_test_coverage(self):
        results = run_benchmark()["results"]
        self.assertLessEqual(
            results["NCA-1.2"]["rule_count"],
            results["NCA-1.1"]["rule_count"],
        )
        self.assertEqual(
            results["NCA-1.2"]["coverage"],
            results["NCA-1.1"]["coverage"],
        )
        self.assertEqual(
            results["NCA-1.2"]["accuracy"],
            results["NCA-1.1"]["accuracy"],
        )


if __name__ == "__main__":
    unittest.main()
