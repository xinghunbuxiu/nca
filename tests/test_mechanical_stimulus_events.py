import unittest

from nca.mechanical_stimulus_events import MechanicalStimulusEventDetector


class MechanicalStimulusEventDetectorTests(unittest.TestCase):
    def detector(self):
        return MechanicalStimulusEventDetector(source_namespace="body-A", sectors=4)

    def test_initial_zero_frame_and_unchanged_load_emit_no_events(self):
        detector = self.detector()
        self.assertEqual(detector.observe((0, 0, 0, 0)), ())
        onset = detector.observe((0.6, 0, 0, 0))
        self.assertEqual([event.kind for event in onset], ["onset"])
        self.assertEqual(detector.observe((0.6, 0, 0, 0)), ())

    def test_onset_change_and_release_are_distinct_transitions(self):
        detector = self.detector()
        onset = detector.observe((0.4, 0, 0, 0))[0]
        change = detector.observe((0.9, 0, 0, 0))[0]
        release = detector.observe((0, 0, 0, 0))[0]
        self.assertEqual((onset.kind, onset.delta), ("onset", 0.4))
        self.assertEqual((change.kind, change.delta), ("change", 0.5))
        self.assertEqual((release.kind, release.delta), ("release", -0.9))
        self.assertEqual(len({onset.stimulus_event_id, change.stimulus_event_id,
                              release.stimulus_event_id}), 3)

    def test_independent_sectors_emit_independent_events_in_one_frame(self):
        events = self.detector().observe((0.2, 0, 0.7, 0))
        self.assertEqual([(event.sector, event.kind) for event in events],
                         [(0, "onset"), (2, "onset")])
        self.assertEqual(len({event.stimulus_event_id for event in events}), 2)

    def test_same_sector_same_tick_has_one_scalar_transition_event(self):
        # Upstream sector aggregation currently collapses multiple contacts
        # to a maximum; the detector must not pretend it can recover them.
        event = self.detector().observe((0.8, 0, 0, 0))[0]
        self.assertEqual(event.current_strain, 0.8)
        self.assertEqual(event.sector, 0)

    def test_ids_are_unique_across_ticks_and_sectors_in_one_namespace(self):
        detector = self.detector()
        first = detector.observe((0.3, 0, 0, 0))[0]
        second = detector.observe((0.5, 0.4, 0, 0))
        ids = [first.stimulus_event_id] + [item.stimulus_event_id for item in second]
        self.assertEqual(len(ids), len(set(ids)))

    def test_invalid_frame_does_not_advance_or_change_previous_state(self):
        detector = self.detector()
        detector.observe((0.4, 0, 0, 0))
        with self.assertRaises(ValueError):
            detector.observe((0.8, 0, float("nan"), 0))
        self.assertEqual(detector.tick, 1)
        event = detector.observe((0.4, 0, 0, 0))
        self.assertEqual(event, ())

    def test_wrong_length_and_out_of_range_values_are_rejected(self):
        detector = self.detector()
        with self.assertRaises(ValueError):
            detector.observe((0.1, 0.2))
        with self.assertRaises(ValueError):
            detector.observe((0, 0, 1.1, 0))
        self.assertEqual(detector.tick, 0)

    def test_reset_clears_previous_load_and_tick(self):
        detector = self.detector()
        detector.observe((0.6, 0, 0, 0))
        detector.reset()
        self.assertEqual(detector.tick, 0)
        event = detector.observe((0.6, 0, 0, 0))[0]
        self.assertEqual(event.kind, "onset")
        self.assertEqual(event.stimulus_event_id, "body-A:0:0")


if __name__ == "__main__":
    unittest.main()
