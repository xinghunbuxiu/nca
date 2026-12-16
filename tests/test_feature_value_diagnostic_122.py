import unittest

from experiments.feature_value_diagnostic_122 import (
    ActionPrediction, FeatureObservation, analyze_feature_value,
)


def obs(identifier, track, sequence, context, *features):
    return FeatureObservation(identifier, track, sequence, context, tuple(features))


class FeatureValueDiagnostic122Tests(unittest.TestCase):
    def test_stability_is_context_coverage_not_raw_repetition(self):
        report = analyze_feature_value((
            obs("a1", "a", 1, "front", "stable"),
            obs("a2", "a", 2, "side", "stable"),
            obs("a3", "a", 3, "dim", "stable"),
            obs("b1", "b", 1, "front", "stable"),
            obs("b2", "b", 2, "side"),
            obs("b3", "b", 3, "dim"),
        ))
        row = next(x for x in report.features if x.feature == "stable")
        self.assertAlmostEqual(row.mean_context_coverage, 2 / 3)

    def test_high_track_coverage_is_not_misreported_as_discriminability(self):
        report = analyze_feature_value((
            obs("a1", "a", 1, "front", "common", "specific-a"),
            obs("b1", "b", 1, "front", "common", "specific-b"),
            obs("c1", "c", 1, "front", "common", "specific-c"),
        ))
        common = next(x for x in report.features if x.feature == "common")
        rare = next(x for x in report.features if x.feature == "specific-a")
        self.assertEqual(common.discriminability_index, 0.0)
        self.assertAlmostEqual(rare.discriminability_index, 2 / 3)

    def test_prediction_success_and_failure_are_both_retained(self):
        report = analyze_feature_value(
            (obs("a1", "a", 1, "front", "cue"),),
            (
                ActionPrediction("p1", "table", "push", ("cue",), "moves", "moves"),
                ActionPrediction("p2", "soft", "push", ("cue",), "moves", "stays"),
            ),
        )
        row = next(x for x in report.features if x.feature == "cue")
        self.assertEqual((row.prediction_successes, row.prediction_failures), (1, 1))
        self.assertEqual(row.prediction_accuracy, 0.5)

    def test_unseen_prediction_cue_is_reported_without_fake_perceptual_support(self):
        report = analyze_feature_value(
            (obs("a1", "a", 1, "front", "seen"),),
            (ActionPrediction("p1", "ctx", "act", ("forecast-only",), "yes", "yes"),),
        )
        row = next(x for x in report.features if x.feature == "forecast-only")
        self.assertEqual(row.observed_track_count, 0)
        self.assertIsNone(row.prediction_accuracy if row.prediction_trial_count == 0 else None)
        self.assertEqual(row.prediction_trial_count, 1)

    def test_each_track_requires_strictly_increasing_sequences(self):
        with self.assertRaises(ValueError):
            analyze_feature_value((
                obs("a1", "a", 2, "front", "x"),
                obs("a2", "a", 1, "side", "x"),
            ))

    def test_duplicate_observation_and_trial_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            analyze_feature_value((
                obs("same", "a", 1, "front", "x"),
                obs("same", "b", 1, "front", "y"),
            ))
        with self.assertRaises(ValueError):
            analyze_feature_value(
                (obs("a1", "a", 1, "front", "x"),),
                (
                    ActionPrediction("same", "c", "act", ("x",), "a", "a"),
                    ActionPrediction("same", "d", "act", ("x",), "b", "b"),
                ),
            )

    def test_prediction_is_not_attributed_to_features_absent_from_cue(self):
        report = analyze_feature_value(
            (obs("a1", "a", 1, "front", "x", "y"),),
            (ActionPrediction("p1", "ctx", "act", ("x",), "ok", "ok"),),
        )
        x = next(x for x in report.features if x.feature == "x")
        y = next(x for x in report.features if x.feature == "y")
        self.assertEqual(x.prediction_trial_count, 1)
        self.assertEqual(y.prediction_trial_count, 0)

    def test_deterministic_feature_order(self):
        left = (obs("a1", "a", 1, "front", "z", "a"),)
        right = (obs("a1", "a", 1, "front", "a", "z"),)
        self.assertEqual(
            analyze_feature_value(left).features,
            analyze_feature_value(right).features,
        )


if __name__ == "__main__":
    unittest.main()
