import unittest

from experiments.sensory_attention_granularity_99 import select_grouped_signals
from experiments.sensory_attention_competition_100 import (
    run_scenario,
    make_observations,
)


class SensoryAttentionCompetition100Tests(unittest.TestCase):
    def row(self, scenario, granularity):
        return next(item for item in run_scenario(scenario)
                    if item["granularity"] == granularity)

    def test_adjacent_weak_signal_hitchhikes_with_strong_region(self):
        region = self.row("weak_neighbor_hitchhiking", "spatial_region")
        position = self.row("weak_neighbor_hitchhiking", "local_position")
        self.assertEqual(region["selected_signal_count"], 2)
        self.assertEqual(region["selected_weak_signal_count"], 1)
        self.assertEqual(region["missed_salient_signal_count"], 1)
        self.assertEqual(position["selected_signal_count"], 1)
        self.assertEqual(position["selected_weak_signal_count"], 0)
        self.assertEqual(position["missed_salient_signal_count"], 1)

    def test_contiguous_region_expansion_carries_multiple_weak_signals(self):
        region = self.row("expanding_contiguous_region", "spatial_region")
        position = self.row("expanding_contiguous_region", "local_position")
        self.assertEqual(region["selected_signal_count"], 3)
        self.assertEqual(region["selected_weak_signal_count"], 2)
        self.assertEqual(region["missed_salient_signal_count"], 1)
        self.assertEqual(position["selected_signal_count"], 1)
        self.assertEqual(position["selected_weak_signal_count"], 0)

    def test_channel_attention_does_not_expand_to_neighboring_signals(self):
        channel = self.row("weak_neighbor_hitchhiking", "channel")
        self.assertEqual(channel["selected_signal_count"], 1)
        self.assertEqual(channel["selected_weak_signal_count"], 0)

    def test_independent_competitors_are_not_merged_across_inactive_gap(self):
        region = self.row("independent_competitors", "spatial_region")
        self.assertEqual(region["selected_signal_count"], 1)
        self.assertEqual(region["selected_weak_signal_count"], 0)
        self.assertEqual(region["selected_sectors"], [0])

    def test_invalid_scenario_is_rejected(self):
        with self.assertRaises(ValueError):
            run_scenario("made_up_scenario")


if __name__ == "__main__":
    unittest.main()
