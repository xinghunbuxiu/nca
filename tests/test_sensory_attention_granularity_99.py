import unittest
from math import cos, pi, sin

from nca.sensory_signal_bridge import SensorySignalObservation
from experiments.sensory_attention_granularity_99 import (
    _regions,
    select_grouped_signals,
)


def signal(sector, channel, activation=0.6, change=0.4, sectors=8):
    angle = 2.0 * pi * (sector + 0.5) / sectors
    return SensorySignalObservation(
        source_tick=1,
        modality="mechanical_receptor",
        channel=channel,
        location=(cos(angle), sin(angle)),
        activation=activation,
        change_magnitude=change,
    )


class SensoryAttentionGranularity99Tests(unittest.TestCase):
    def test_local_position_selects_all_active_channels_at_one_sector(self):
        inputs = (
            signal(2, "change"),
            signal(2, "sustained"),
            signal(5, "change"),
            signal(5, "sustained"),
        )
        selected, groups = select_grouped_signals(
            inputs, granularity="local_position", capacity=1
        )
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(selected), 2)
        self.assertTrue(all(item.location == inputs[0].location for item in selected))

    def test_spatial_regions_join_adjacent_sectors_across_circular_boundary(self):
        regions = _regions({0, 7, 3}, 8)
        self.assertEqual(regions[0], regions[7])
        self.assertNotEqual(regions[0], regions[3])

    def test_spatial_region_selects_both_channels_in_adjacent_sectors(self):
        inputs = (
            signal(7, "change"),
            signal(7, "sustained"),
            signal(0, "change"),
            signal(0, "sustained"),
            signal(3, "change"),
        )
        selected, groups = select_grouped_signals(
            inputs, granularity="spatial_region", capacity=1
        )
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(selected), 4)
        self.assertEqual({7, 0}, {
            int((__import__("math").atan2(item.location[1], item.location[0]) % (2*pi))
                / (2*pi/8))
            for item in selected
        })

    def test_separated_sectors_remain_separate_regions(self):
        self.assertEqual(len(set(_regions({0, 2}, 8).values())), 2)

    def test_group_priority_uses_maximum_not_sum(self):
        inputs = (
            signal(1, "high", activation=0.8, change=0.8),
            signal(1, "low", activation=0.1, change=0.1),
            signal(4, "middle", activation=0.7, change=0.7),
        )
        selected, groups = select_grouped_signals(
            inputs, granularity="local_position", capacity=1
        )
        self.assertEqual(groups, ("position:01",))
        self.assertEqual(len(selected), 2)

    def test_tie_break_is_independent_of_input_order(self):
        inputs = (signal(1, "a"), signal(4, "b"))
        first, first_groups = select_grouped_signals(
            inputs, granularity="local_position", capacity=1
        )
        reverse, reverse_groups = select_grouped_signals(
            tuple(reversed(inputs)), granularity="local_position", capacity=1
        )
        self.assertEqual(first_groups, reverse_groups)
        self.assertEqual(
            {item.channel for item in first},
            {item.channel for item in reverse},
        )

    def test_inactive_channels_do_not_consume_group_capacity(self):
        inputs = (signal(1, "active"), signal(4, "silent", 0.0, 0.0))
        selected, groups = select_grouped_signals(
            inputs, granularity="local_position", capacity=1
        )
        self.assertEqual(len(groups), 1)
        self.assertEqual([item.channel for item in selected], ["active"])

    def test_invalid_granularity_and_capacity_are_rejected(self):
        with self.assertRaises(ValueError):
            select_grouped_signals((), granularity="semantic_object", capacity=1)
        with self.assertRaises(ValueError):
            select_grouped_signals((), granularity="channel", capacity=-1)


if __name__ == "__main__":
    unittest.main()
