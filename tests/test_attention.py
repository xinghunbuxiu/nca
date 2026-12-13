import unittest

from nca.attention import AttentionSelector, AttentionSignal


class AttentionSelectorTests(unittest.TestCase):
    def setUp(self):
        self.selector = AttentionSelector()

    def test_finite_capacity_selects_stronger_measurable_changes(self):
        signals = (
            AttentionSignal("steady", "visual", 0.2, 0.1),
            AttentionSignal("sudden", "auditory", 0.8, 0.9),
            AttentionSignal("touch", "tactile", 0.6, 0.5),
        )
        result = self.selector.select(signals, capacity=2)
        self.assertEqual({x.signal_id for x in result.attended}, {"sudden", "touch"})
        self.assertEqual(result.unattended_signal_ids, ("steady",))
        self.assertAlmostEqual(result.used_capacity, 2.0)

    def test_capacity_cost_changes_allocation(self):
        signals = (
            AttentionSignal("expensive", "visual", 1.0, 1.0, cost=3.0),
            AttentionSignal("small-a", "auditory", 0.6, 0.6, cost=1.0),
            AttentionSignal("small-b", "tactile", 0.6, 0.6, cost=1.0),
        )
        result = self.selector.select(signals, capacity=2)
        self.assertEqual({x.signal_id for x in result.attended}, {"small-a", "small-b"})

    def test_zero_capacity_attends_to_nothing(self):
        result = self.selector.select(
            (AttentionSignal("x", "visual", 1.0, 1.0),), capacity=0
        )
        self.assertEqual(result.attended, ())
        self.assertEqual(result.unattended_signal_ids, ("x",))

    def test_equal_priority_is_deterministic(self):
        signals = (
            AttentionSignal("b", "visual", 0.5, 0.5),
            AttentionSignal("a", "auditory", 0.5, 0.5),
        )
        result = self.selector.select(signals, capacity=1)
        self.assertEqual(tuple(x.signal_id for x in result.attended), ("b",))

    def test_weights_are_normalized_and_can_emphasize_change(self):
        selector = AttentionSelector(magnitude_weight=0.0, change_weight=1.0)
        result = selector.select((
            AttentionSignal("large-steady", "visual", 1.0, 0.1),
            AttentionSignal("small-change", "auditory", 0.1, 0.9),
        ), capacity=1)
        self.assertEqual(result.attended[0].signal_id, "small-change")

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            self.selector.select((), capacity=-1)
        with self.assertRaises(ValueError):
            self.selector.select((AttentionSignal("x", "visual", 1.2, 0.0),), capacity=1)
        with self.assertRaises(ValueError):
            self.selector.select((
                AttentionSignal("x", "visual", 0.5, 0.5),
                AttentionSignal("x", "audio", 0.5, 0.5),
            ), capacity=2)
        with self.assertRaises(ValueError):
            AttentionSelector(magnitude_weight=0, change_weight=0)


if __name__ == "__main__":
    unittest.main()
