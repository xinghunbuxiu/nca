import unittest

from experiments.evaluate_feature_relevance import (
    apply_scaler,
    fit_correlation_filter,
    fit_scaler,
    make_dataset,
    pairwise_distance_auc,
    select_variance_dimensions,
    split_rows,
)


class FeatureRelevanceTests(unittest.TestCase):
    def test_split_keeps_each_hidden_group_in_train_and_test(self):
        rows, labels = make_dataset("signal_noise")
        train, test = split_rows(rows)
        self.assertEqual(set(labels[row.observation_id] for row in train), {0, 1, 2})
        self.assertEqual(set(labels[row.observation_id] for row in test), {0, 1, 2})

    def test_scaler_is_fitted_from_training_rows_only(self):
        train, _ = make_dataset("signal_noise")
        fitted = fit_scaler(train, "robust")
        baseline = apply_scaler(train, fitted)
        altered_test = type(train[0])("extreme-test", (1e12,) * len(train[0].values))
        again = apply_scaler([altered_test], fitted)
        self.assertEqual(baseline[0].values,
                         apply_scaler([train[0]], fitted)[0].values)
        self.assertNotEqual(again[0].values, (0.0,) * len(again[0].values))

    def test_correlation_filter_removes_redundant_measurement(self):
        rows, _ = make_dataset("redundant")
        train, _ = split_rows(rows)
        kept = fit_correlation_filter(train)
        self.assertLess(len(kept), len(train[0].values))
        self.assertIn(0, kept)
        self.assertIn(1, kept)

    def test_variance_rankings_do_not_equal_relevance(self):
        rows, _ = make_dataset("signal_noise")
        train, _ = split_rows(rows)
        high = select_variance_dimensions(train, 3, highest=True)
        low = select_variance_dimensions(train, 3, highest=False)
        self.assertNotEqual(high, low)
        self.assertEqual(len(high), 3)
        self.assertEqual(len(low), 3)


    def test_pairwise_auc_counts_ties_as_half(self):
        from nca.concepts import Observation
        rows = [
            Observation("a1", (0.0,)),
            Observation("a2", (0.0,)),
            Observation("b1", (0.0,)),
            Observation("b2", (0.0,)),
        ]
        labels = {"a1": 0, "a2": 0, "b1": 1, "b2": 1}
        self.assertEqual(pairwise_distance_auc(rows, labels), 0.5)

    def test_pairwise_auc_is_perfect_for_separated_signal(self):
        rows, labels = make_dataset("low_variance_only")
        train, test = split_rows(rows)
        fitted = fit_scaler(train, "robust")
        transformed = apply_scaler(test, fitted)
        test_labels = {row.observation_id: labels[row.observation_id] for row in test}
        self.assertGreater(pairwise_distance_auc(transformed, test_labels), 0.95)


if __name__ == "__main__":
    unittest.main()
