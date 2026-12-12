import unittest

from nca.concept_formation import PerceptualObservation
from nca.perceptual_variation import analyze_feature_frequency


class PerceptualVariationTests(unittest.TestCase):
    def observations(self):
        return (
            PerceptualObservation("o1", 1, ("signal:a", "signal:x"), (0.0, 0.0)),
            PerceptualObservation("o2", 2, ("signal:a", "signal:y"), (0.1, 0.0)),
            PerceptualObservation("o3", 3, ("signal:a", "signal:x"), (0.2, 0.0)),
            PerceptualObservation("o4", 4, ("signal:b", "signal:y"), (0.3, 0.0)),
            PerceptualObservation("o5", 5, ("signal:a", "signal:y"), (0.4, 0.0)),
        )

    def test_reports_recurrence_without_semantic_interpretation(self):
        profile = analyze_feature_frequency(self.observations())
        by_feature = {item.feature: item for item in profile.features}
        self.assertEqual(by_feature["signal:a"].status, "RECURRENT")
        self.assertEqual(by_feature["signal:b"].status, "OCCASIONAL")
        self.assertEqual(by_feature["signal:x"].status, "INTERMITTENT")
        self.assertEqual(by_feature["signal:a"].present_count, 4)

    def test_small_sample_is_insufficient(self):
        profile = analyze_feature_frequency(self.observations()[:2])
        self.assertTrue(all(item.status == "INSUFFICIENT" for item in profile.features))

    def test_never_observed_feature_is_not_invented(self):
        profile = analyze_feature_frequency(self.observations())
        self.assertNotIn("signal:never-seen", {item.feature for item in profile.features})

    def test_rejects_duplicate_observation_ids(self):
        items = self.observations()
        duplicate = PerceptualObservation("o1", 5, ("signal:a",), (0.0, 0.0))
        with self.assertRaises(ValueError):
            analyze_feature_frequency((items[0], duplicate))

    def test_rejects_non_monotonic_sequences(self):
        items = self.observations()
        with self.assertRaises(ValueError):
            analyze_feature_frequency((items[1], items[0]))

    def test_rejects_invalid_thresholds(self):
        with self.assertRaises(ValueError):
            analyze_feature_frequency(self.observations(), occasional_threshold=0.9)


if __name__ == "__main__":
    unittest.main()
