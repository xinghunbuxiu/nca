import unittest

from nca.temporal_cell_signals import TemporalCellSignalNetwork


class TemporalCellSignalNetworkTests(unittest.TestCase):
    def test_signal_crosses_only_one_edge_per_tick(self):
        network = TemporalCellSignalNetwork((
            ("skin", "relay", 0.5),
            ("relay", "central", 0.4),
        ))
        first = network.advance((("stimulus-1", "skin", 0.8),))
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
        transient.advance((("transient-1", "skin", 0.8),))
        transient.advance()
        transient.advance()
        sustained.advance((("sustained-1", "skin", 0.8),))
        sustained.advance((("sustained-2", "skin", 0.8),))
        sustained.advance((("sustained-3", "skin", 0.8),))
        self.assertEqual(transient.history("skin"), (0.8, 0.0, 0.0))
        self.assertEqual(sustained.history("skin"), (0.8, 0.8, 0.8))
        self.assertEqual(sustained.history("relay"), (0.0, 0.4, 0.4))

    def test_spatial_channels_remain_distinct(self):
        network = TemporalCellSignalNetwork((
            ("left-skin", "left-relay", 0.5),
            ("right-skin", "right-relay", 0.5),
        ))
        frame = network.advance((
            ("left-event", "left-skin", 0.6),
            ("right-event", "right-skin", 0.9),
        ))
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
        network.advance((("cycle-event", "a", 1.0),))
        network.advance()
        third = network.advance()
        self.assertEqual([item.cell_id for item in third.activity], ["c"])
        self.assertEqual(network.history("a"), (1.0, 0.0, 0.0))

    def test_invalid_values_are_rejected(self):
        with self.assertRaises(ValueError):
            TemporalCellSignalNetwork((("a", "b", 1.2),))
        network = TemporalCellSignalNetwork(())
        with self.assertRaises(ValueError):
            network.advance((("bad-amplitude", "a", float("nan")),))

    def test_converging_paths_keep_stimulus_identity_and_path_identity(self):
        network = TemporalCellSignalNetwork((
            ("origin", "left", 0.5),
            ("origin", "right", 0.5),
            ("left", "junction", 0.5),
            ("right", "junction", 0.5),
        ))
        network.advance((("stimulus-main", "origin", 0.8),))
        second = network.advance()
        self.assertEqual(
            {(item.stimulus_event_id, item.source_cell, item.target_cell,
              item.path, item.amplitude) for item in second.delivered},
            {
                ("stimulus-main", "origin", "left", ("origin", "left"), 0.4),
                ("stimulus-main", "origin", "right", ("origin", "right"), 0.4),
            },
        )
        third = network.advance()
        arrivals = [item for item in third.delivered if item.target_cell == "junction"]
        self.assertEqual(len(arrivals), 2)
        self.assertEqual({item.stimulus_event_id for item in arrivals}, {"stimulus-main"})
        self.assertEqual(
            {item.propagation_id for item in arrivals},
            {
                ("stimulus-main", ("origin", "left", "junction")),
                ("stimulus-main", ("origin", "right", "junction")),
            },
        )
        junction = next(item for item in third.activity if item.cell_id == "junction")
        self.assertEqual(junction.event_count, 2)
        self.assertEqual(junction.stimulus_count, 1)
        self.assertAlmostEqual(junction.amplitude, 0.4)

    def test_same_source_cell_at_different_ticks_is_two_stimuli(self):
        network = TemporalCellSignalNetwork((("source", "target", 0.5),))
        first = network.advance((("stimulus-early", "source", 0.8),))
        second = network.advance((("stimulus-late", "source", 0.4),))
        self.assertEqual(
            {event.stimulus_event_id for event in first.delivered},
            {"stimulus-early"},
        )
        self.assertEqual(
            {event.stimulus_event_id for event in second.delivered},
            {"stimulus-early", "stimulus-late"},
        )
        source_activity = next(
            item for item in second.activity if item.cell_id == "source"
        )
        self.assertEqual(source_activity.event_count, 1)
        self.assertEqual(source_activity.stimulus_count, 1)
        self.assertAlmostEqual(source_activity.amplitude, 0.4)
        early_arrival = [
            event for event in second.delivered if event.target_cell == "target"
        ]
        self.assertEqual(
            {event.stimulus_event_id for event in early_arrival},
            {"stimulus-early"},
        )
        third = network.advance()
        late_arrival = [
            event for event in third.delivered if event.target_cell == "target"
        ]
        self.assertEqual(
            {event.stimulus_event_id for event in late_arrival},
            {"stimulus-late"},
        )
        late_activity = next(
            item for item in third.activity if item.cell_id == "target"
        )
        self.assertEqual(late_activity.event_count, 1)
        self.assertEqual(late_activity.stimulus_count, 1)
        self.assertAlmostEqual(late_activity.amplitude, 0.2)

    def test_same_stimulus_id_cannot_be_reused_at_a_later_tick(self):
        network = TemporalCellSignalNetwork(())
        network.advance((("one-time-only", "cell", 0.5),))
        with self.assertRaises(ValueError):
            network.advance((("one-time-only", "cell", 0.5),))

    def test_duplicate_ids_in_one_batch_are_rejected_without_partial_reservation(self):
        network = TemporalCellSignalNetwork(())
        with self.assertRaises(ValueError):
            network.advance((
                ("duplicate", "a", 0.2),
                ("duplicate", "b", 0.3),
            ))
        # The failed batch did not reserve the ID or advance the network.
        self.assertEqual(network.tick, 0)
        frame = network.advance((("duplicate", "a", 0.2),))
        self.assertEqual(frame.activity[0].stimulus_count, 1)

    def test_invalid_stimulus_batch_does_not_consume_pending_deliveries(self):
        network = TemporalCellSignalNetwork((("source", "target", 0.5),))
        network.advance((("pending-event", "source", 0.8),))
        with self.assertRaises(ValueError):
            network.advance((("invalid-event", "source", float("nan")),))
        # The pending arrival is still delivered on the next valid advance.
        frame = network.advance()
        self.assertEqual(
            {event.stimulus_event_id for event in frame.delivered},
            {"pending-event"},
        )
        self.assertEqual(network.tick, 2)

    def test_zero_transmission_does_not_deliver_a_signal(self):
        network = TemporalCellSignalNetwork((("a", "b", 0.0),))
        network.advance((("zero-edge-event", "a", 1.0),))
        second = network.advance()
        self.assertEqual(second.activity, ())
        self.assertEqual(network.history("b"), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
