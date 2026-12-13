import unittest

from nca.embodied_world import PerceivedObject
from nca.receptor_adaptation import AdaptationMode, AdaptationParameters
from nca.cellular_touch_adaptation import AdaptiveCellularTouchSensor


def perception(sequence, *, strain=0.0, location=(1.0, 0.0), contact=True):
    return PerceivedObject(
        observation_id=f"perception-{sequence}", sequence=sequence,
        features=(), position=(0.0, 0.0), contact=contact,
        mechanical_strain=strain, body_surface_location=location if contact else None,
    )


class AdaptiveCellularTouchTests(unittest.TestCase):
    def sensor(self):
        return AdaptiveCellularTouchSensor(
            sectors=8,
            sustained_parameters=AdaptationParameters(
                mode=AdaptationMode.SUSTAINED, adaptation_rate=0.3,
                adaptation_depth=0.8,
            ),
        )

    def channels(self, result, sector=0):
        return {item.mode: item.response for item in result.channel_responses
                if item.sector == sector}

    def test_no_contact_advances_all_channels_without_signal(self):
        result = self.sensor().read(())
        self.assertEqual(result.sector_strains, (0.0,) * 8)
        self.assertEqual(len(result.channel_responses), 16)
        self.assertTrue(all(item.response.signal == 0.0
                            for item in result.channel_responses))

    def test_onset_hold_and_release_distinguish_channels(self):
        sensor = self.sensor()
        onset = sensor.read((perception(1, strain=0.7),))
        held1 = sensor.read((perception(2, strain=0.7),))
        held2 = sensor.read((perception(3, strain=0.7),))
        release = sensor.read(())
        self.assertGreater(self.channels(onset)[AdaptationMode.CHANGE_SENSITIVE].signal, 0)
        self.assertGreater(self.channels(onset)[AdaptationMode.SUSTAINED].signal, 0)
        self.assertEqual(self.channels(held1)[AdaptationMode.CHANGE_SENSITIVE].signal, 0)
        self.assertEqual(self.channels(held2)[AdaptationMode.CHANGE_SENSITIVE].signal, 0)
        self.assertGreater(self.channels(held2)[AdaptationMode.SUSTAINED].signal, 0)
        self.assertGreater(self.channels(release)[AdaptationMode.CHANGE_SENSITIVE].signal, 0)
        self.assertEqual(self.channels(release)[AdaptationMode.SUSTAINED].signal, 0)

    def test_sectors_are_independent_and_multiple_contacts_use_maximum(self):
        sensor = self.sensor()
        result = sensor.read((
            perception(1, strain=0.3, location=(1.0, 0.0)),
            perception(1, strain=0.8, location=(1.0, 0.1)),
            perception(1, strain=0.4, location=(-1.0, 0.0)),
        ))
        self.assertAlmostEqual(result.sector_strains[0], 0.8)
        self.assertAlmostEqual(result.sector_strains[4], 0.4)
        self.assertEqual(sum(value > 0 for value in result.sector_strains), 2)

    def test_reset_clears_tick_and_release_history(self):
        sensor = self.sensor()
        sensor.read((perception(1, strain=0.6),))
        sensor.reset()
        result = sensor.read(())
        self.assertEqual(result.tick, 0)
        self.assertTrue(all(item.response.signal == 0
                            for item in result.channel_responses))

    def test_non_contact_perception_does_not_activate_sensor(self):
        result = self.sensor().read((perception(1, strain=0.9, contact=False),))
        self.assertTrue(all(value == 0 for value in result.sector_strains))


if __name__ == "__main__":
    unittest.main()
