import unittest

from experiments.evaluate_concept_robustness import (
    generic_agglomeration,
    make_data,
    pairwise_metrics,
    standardize,
)
from nca.concepts import Observation


class ConceptRobustnessTests(unittest.TestCase):
    def test_training_only_standardization_preserves_observation_ids(self):
        train, _ = make_data(per_group=6)
        scaled = [Observation(row.observation_id,
                              (row.values[0] * 1000.0, *row.values[1:]))
                  for row in train]
        normalized_train, normalized_test, scales = standardize(scaled, scaled)
        self.assertEqual([r.observation_id for r in normalized_train],
                         [r.observation_id for r in scaled])
        self.assertEqual([r.values for r in normalized_train],
                         [r.values for r in normalized_test])
        self.assertEqual(len(scales), 4)
        self.assertTrue(all(scale > 0 for scale in scales))

    def test_pairwise_metrics_count_unassigned_points_as_singletons(self):
        labels = {"a1": 0, "a2": 0, "b1": 1, "b2": 1}
        metrics = pairwise_metrics([("a1", "a2")], labels)
        self.assertEqual(metrics["true_positive_pairs"], 1)
        self.assertEqual(metrics["false_negative_pairs"], 2)
        self.assertEqual(metrics["false_positive_pairs"], 0)
        self.assertAlmostEqual(metrics["recall"], 1 / 3)

    def test_single_and_centroid_linkage_are_deterministic(self):
        rows, _ = make_data(per_group=6, seed=27)
        for linkage in ("single", "centroid"):
            first = generic_agglomeration(rows, 2.5, linkage)
            second = generic_agglomeration(list(reversed(rows)), 2.5, linkage)
            self.assertEqual(first, second)

    def test_missing_numeric_measurement_is_rejected_not_silently_imputed(self):
        with self.assertRaises(ValueError):
            Observation("missing", (1.0, float("nan"), 2.0))


if __name__ == "__main__":
    unittest.main()
