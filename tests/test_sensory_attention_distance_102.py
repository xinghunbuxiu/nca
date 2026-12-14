import unittest

from experiments.sensory_attention_distance_102 import (
    DISTANCE_THRESHOLDS,
    continuous_components,
    observations,
    run_threshold,
)


class SensoryAttentionDistance102Tests(unittest.TestCase):
    def test_threshold_sweep_exposes_continuous_group_boundary(self):
        results = [run_threshold(value) for value in DISTANCE_THRESHOLDS]
        counts = [item["candidate_region_count"] for item in results]
        self.assertEqual(counts, [4, 3, 2, 2])
        self.assertEqual([item["input_signal_count"] for item in results], [5] * 4)

    def test_rigid_rotation_preserves_distance_components(self):
        baseline = continuous_components(observations(), distance_threshold=0.4)
        rotated = continuous_components(
            observations(73.0), distance_threshold=0.4
        )
        normalize = lambda groups: sorted(
            sorted((round(item.activation, 6) for item in group))
            for group in groups
        )
        self.assertEqual(normalize(baseline), normalize(rotated))

    def test_zero_threshold_keeps_distinct_locations_separate(self):
        groups = continuous_components(observations(), distance_threshold=0.0)
        self.assertEqual(len(groups), 5)

    def test_invalid_threshold_is_rejected(self):
        with self.assertRaises(ValueError):
            continuous_components(observations(), distance_threshold=-0.1)
        with self.assertRaises(ValueError):
            continuous_components(observations(), distance_threshold=True)

    def test_group_count_never_increases_as_threshold_grows(self):
        counts = [
            len(continuous_components(observations(), distance_threshold=value))
            for value in DISTANCE_THRESHOLDS
        ]
        self.assertEqual(counts, sorted(counts, reverse=True))


if __name__ == "__main__":
    unittest.main()
