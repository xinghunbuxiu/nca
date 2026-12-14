import unittest

from nca.temporal_cell_signals import TemporalCellSignalNetwork


class TemporalCellSignalNetworkTests(unittest.TestCase):
    def test_signal_crosses_only_one_edge_per_tick(self):
        network = TemporalCellSignalNetwork((
            ("skin", "relay", 0.5),
            ("relay", "central", 0.4),
        ))
        first = network.advance((("skin", 0.8),))
        self.assertEqual([(a.cell_id, a.amplitude) for a in first.activity],
                         [("skin", 0.8)])
        second = network.advance()
        self.assertEqual([(a.cell_id, a.amplitude) for a in second.activity],
                         [("relay", 0.4)])
        third = network.advance()
        self.assertEqual([a.cell_id for a in third.activity], ["central"])
        self.assertAlmostEqual(third.activity[0].amplitude, 0.16)

    def test_sustained_and_transient_inputs_have_distinct_temporal_traces(self):
        transient = TemporalCellSignalNetwork((("skin", "relay", 0.5),))
        sustained = TemporalCellSignalNetwork((("skin", "relay", 0.5),))
        transient.advance((("skin", 0.8),))
        transient.advance()
        transient.advance()
        sustained.advance((("skin", 0.8),))
        sustained.advance((("skin", 0.8),))
        sustained.advance((("skin", 0.8),))
        self.assertEqual(transient.history("skin"), (0.8, 0.0, 0.0))
        self.assertEqual(sustained.history("skin"), (0.8, 0.8, 0.8))
        self.assertEqual(sustained.history("relay"), (0.0, 0.4, 0.4))

    def test_spatial_channels_remain_distinct(self):
        network = TemporalCellSignalNetwork((
            ("left-skin", "left-relay", 0.5),
            ("right-skin", "right-relay", 0.5),
        ))
        frame = network.advance((("left-skin", 0.6), ("right-skin", 0.9)))
        self.assertEqual(
            {item.cell_id: item.amplitude for item in frame.activity},
            {"left-skin": 0.6, "right-skin": 0.9},
        )
        next_frame = network.advance()
        self.assertEqual(
            {item.cell_id: item.amplitude for item in next_frame.activity},
            {"left-relay": 0.3, "right-relay": 0.45},
        )

    def test_no_stimulus_creates_no_new_activity(self):
        network = TemporalCellSignalNetwork((("a", "b", 0.5),))
        frame = network.advance()
        self.assertEqual(frame.activity, ())
        self.assertEqual(frame.delivered, ())

    def test_cycles_do_not_recirculate_one_event(self):
        network = TemporalCellSignalNetwork((
            ("a", "b", 1.0), ("b", "c", 1.0),
        ))
        network.advance((("a", 1.0),))
        network.advance()
        third = network.advance()
        self.assertEqual([item.cell_id for item in third.activity], ["c"])
        self.assertEqual(network.history("a"), (1.0, 0.0, 0.0))

    def test_invalid_values_are_rejected(self):
        with self.assertRaises(ValueError):
            TemporalCellSignalNetwork((("a", "b", 1.2),))
        network = TemporalCellSignalNetwork(())
        with self.assertRaises(ValueError):
            network.advance((("a", float("nan")),))


    def test_converging_paths_remain_distinct_and_keep_original_source(self):
        network = TemporalCellSignalNetwork((
            ("origin", "left", 0.5),
            ("origin", "right", 0.5),
            ("left", "junction", 0.5),
            ("right", "junction", 0.5),
        ))
        network.advance((("origin", 0.8),))
        second = network.advance()
        self.assertEqual(
            {(item.source_cell, item.target_cell, item.path, item.amplitude)
             for item in second.delivered},
            {
                ("origin", "left", ("origin", "left"), 0.4),
                ("origin", "right", ("origin", "right"), 0.4),
            },
        )
        third = network.advance()
        arrivals = [item for item in third.delivered if item.target_cell == "junction"]
        self.assertEqual(len(arrivals), 2)
        self.assertEqual({item.source_cell for item in arrivals}, {"origin"})
        self.assertEqual(
            {item.path for item in arrivals},
            {
                ("origin", "left", "junction"),
                ("origin", "right", "junction"),
            },
        )
        junction = next(item for item in third.activity if item.cell_id == "junction")
        self.assertEqual(junction.event_count, 2)
        self.assertAlmostEqual(junction.amplitude, 0.4)

    def test_zero_transmission_does_not_deliver_a_signal(self):
        network = TemporalCellSignalNetwork((("a", "b", 0.0),))
        network.advance((("a", 1.0),))
        second = network.advance()
        self.assertEqual(second.activity, ())
        self.assertEqual(network.history("b"), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
