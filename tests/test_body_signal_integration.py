import unittest

from nca.cellular_touch_adaptation import AdaptiveCellularTouchSensor
from nca.body_signal_integration import BodySignalIntegrator
from nca.embodied_world import PerceivedObject
from nca.receptor_adaptation import AdaptationMode


def contact(sequence, angle, strain=0.7):
    from math import cos, sin
    return PerceivedObject(
        observation_id=f"p-{sequence}", sequence=sequence, features=(),
        position=(0.0, 0.0), contact=True, mechanical_strain=strain,
        body_surface_location=(cos(angle), sin(angle)),
    )


class BodySignalIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.sensor = AdaptiveCellularTouchSensor(sectors=8)
        self.integrator = BodySignalIntegrator(sectors=8)

    def test_preserves_separate_channels_and_all_sectors(self):
        sensor_frame = self.sensor.read((contact(1, 0.1),))
        field = self.integrator.integrate(sensor_frame)
        self.assertEqual(len(field.sectors), 8)
        self.assertEqual(len(field.summaries), 2)
        self.assertEqual(field.sectors[0].change_sensitive, 0.7)
        self.assertAlmostEqual(field.sectors[0].sustained, 0.56)
        self.assertEqual(field.sectors[4].change_sensitive, 0.0)

    def test_distributed_stimuli_produce_multiple_active_sectors(self):
        frame = self.sensor.read((
            contact(1, 0.1, 0.6),
            contact(1, 3.3, 0.4),
        ))
        field = self.integrator.integrate(frame)
        change = next(s for s in field.summaries
                      if s.mode is AdaptationMode.CHANGE_SENSITIVE)
        self.assertEqual(change.active_sector_count, 2)
        self.assertGreater(change.peak_amplitude, 0.0)
        self.assertLess(change.mean_amplitude, change.peak_amplitude)

    def test_opposite_sectors_cancel_direction_without_erasing_field(self):
        frame = self.sensor.read((
            contact(1, 0.1, 0.5),
            contact(1, 3.3, 0.5),
        ))
        field = self.integrator.integrate(frame)
        summary = next(s for s in field.summaries
                       if s.mode is AdaptationMode.CHANGE_SENSITIVE)
        self.assertEqual(summary.direction_x, 0.0)
        self.assertEqual(summary.direction_y, 0.0)
        self.assertEqual(summary.active_sector_count, 2)

    def test_adjacent_sector_pattern_is_reported(self):
        frame = self.sensor.read((
            contact(1, 0.1),
            contact(1, 0.9),
        ))
        field = self.integrator.integrate(frame)
        self.assertIn((0, 1, AdaptationMode.CHANGE_SENSITIVE),
                      field.adjacent_active_pairs)

    def test_rejects_mismatched_sector_count(self):
        frame = self.sensor.read(())
        with self.assertRaises(ValueError):
            BodySignalIntegrator(sectors=6).integrate(frame)


if __name__ == "__main__":
    unittest.main()
