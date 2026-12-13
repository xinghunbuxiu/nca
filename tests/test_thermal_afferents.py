import unittest

from nca.body_thermal_physiology import BodyThermalState
from nca.thermal_afferents import (
    ThermalAfferentSensor,
    ThermalPolarity,
    ThermalReceptorParameters,
    ThermalSite,
)


def parameters():
    return {
        (site, polarity): ThermalReceptorParameters(
            threshold_temperature_k=threshold,
            gain_per_k=2.0,
        )
        for site in ThermalSite
        for polarity, threshold in (
            (ThermalPolarity.COOL_SENSITIVE, 305.0),
            (ThermalPolarity.WARM_SENSITIVE, 308.0),
        )
    }


class ThermalAfferentTests(unittest.TestCase):
    def setUp(self):
        self.sensor = ThermalAfferentSensor(parameters())

    def test_skin_and_core_are_separate_inputs(self):
        frame = self.sensor.read(BodyThermalState(310.0, 300.0))
        values = {(r.site, r.polarity): r.activation for r in frame.responses}
        self.assertEqual(values[(ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE)], 1.0)
        self.assertEqual(values[(ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE)], 0.0)
        self.assertEqual(values[(ThermalSite.CORE, ThermalPolarity.COOL_SENSITIVE)], 0.0)
        self.assertEqual(values[(ThermalSite.CORE, ThermalPolarity.WARM_SENSITIVE)], 1.0)

    def test_channel_activation_is_bounded_and_directional(self):
        frame = self.sensor.read(BodyThermalState(306.0, 306.0))
        values = {(r.site, r.polarity): r.activation for r in frame.responses}
        self.assertEqual(values[(ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE)], 0.0)
        self.assertEqual(values[(ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE)], 0.0)
        self.assertEqual(values[(ThermalSite.CORE, ThermalPolarity.COOL_SENSITIVE)], 0.0)
        self.assertEqual(values[(ThermalSite.CORE, ThermalPolarity.WARM_SENSITIVE)], 0.0)
        self.assertTrue(all(0.0 <= r.activation <= 1.0 for r in frame.responses))

    def test_only_body_state_is_needed_not_ambient_temperature(self):
        frame = self.sensor.read(BodyThermalState(309.0, 304.0))
        self.assertEqual(len(frame.responses), 4)
        self.assertTrue(all(r.local_temperature_k in (309.0, 304.0) for r in frame.responses))

    def test_tick_and_reset(self):
        self.assertEqual(self.sensor.read(BodyThermalState(309.0, 304.0)).tick, 0)
        self.assertEqual(self.sensor.read(BodyThermalState(309.0, 304.0)).tick, 1)
        self.sensor.reset()
        self.assertEqual(self.sensor.read(BodyThermalState(309.0, 304.0)).tick, 0)

    def test_requires_exact_channel_configuration(self):
        with self.assertRaises(ValueError):
            ThermalAfferentSensor({})
        with self.assertRaises(ValueError):
            ThermalReceptorParameters(0.0, 1.0)
        with self.assertRaises(ValueError):
            ThermalReceptorParameters(300.0, -1.0)


if __name__ == "__main__":
    unittest.main()
