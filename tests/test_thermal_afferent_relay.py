import unittest

from nca.thermal_afferents import ThermalPolarity, ThermalSite
from nca.thermal_signal_integration import ThermalChannelSpatialSummary, ThermalSignalField
from nca.thermal_afferent_relay import ThermalAfferentRelay


def make_field(tick, values=None):
    values = values or {}
    summaries = tuple(
        ThermalChannelSpatialSummary(
            site, polarity, int(values.get((site, polarity), 0.0) > 0),
            values.get((site, polarity), 0.0),
            values.get((site, polarity), 0.0), 0.0, 0.0
        )
        for site in ThermalSite for polarity in ThermalPolarity
    )
    return ThermalSignalField(tick, (), summaries)


class ThermalAfferentRelayTests(unittest.TestCase):
    def test_skin_cooling_uses_external_lateral_parabrachial_path(self):
        frame = ThermalAfferentRelay().relay(make_field(0, {
            (ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE): 0.7
        }))
        self.assertEqual(len(frame.signals), 1)
        signal = frame.signals[0]
        self.assertIn("lateral_parabrachial_external_lateral", signal.relay_path)
        self.assertEqual(signal.target_population, "preoptic_cooling_responsive_population")
        self.assertEqual(signal.source_activity, 0.7)

    def test_skin_warming_uses_dorsal_parabrachial_path(self):
        frame = ThermalAfferentRelay().relay(make_field(0, {
            (ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE): 0.6
        }))
        signal = frame.signals[0]
        self.assertIn("lateral_parabrachial_dorsal", signal.relay_path)
        self.assertNotIn("lateral_parabrachial_external_lateral", signal.relay_path)

    def test_core_inputs_remain_a_separate_local_preoptic_source(self):
        frame = ThermalAfferentRelay().relay(make_field(0, {
            (ThermalSite.CORE, ThermalPolarity.WARM_SENSITIVE): 0.4
        }))
        signal = frame.signals[0]
        self.assertEqual(signal.source_site, ThermalSite.CORE)
        self.assertEqual(signal.relay_path,
                         ("deep_body_or_brain_thermal_input", "preoptic_area_local_input"))

    def test_simultaneous_inputs_are_not_averaged_or_cancelled(self):
        frame = ThermalAfferentRelay().relay(make_field(0, {
            (ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE): 0.8,
            (ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE): 0.3,
            (ThermalSite.CORE, ThermalPolarity.WARM_SENSITIVE): 0.5,
        }))
        self.assertEqual(len(frame.signals), 3)
        self.assertEqual(sorted(s.source_activity for s in frame.signals), [0.3, 0.5, 0.8])

    def test_empty_input_produces_no_relay_signal(self):
        self.assertEqual(ThermalAfferentRelay().relay(make_field(0)).signals, ())

    def test_rejects_bad_channels_and_nonincreasing_ticks(self):
        relay = ThermalAfferentRelay()
        valid = make_field(1)
        with self.assertRaises(ValueError):
            relay.relay(ThermalSignalField(1, (), valid.summaries[:-1]))
        relay.relay(valid)
        with self.assertRaises(ValueError):
            relay.relay(make_field(1))
        with self.assertRaises(ValueError):
            relay.relay(make_field(0))

    def test_reset(self):
        relay = ThermalAfferentRelay()
        relay.relay(make_field(9))
        relay.reset()
        frame = relay.relay(make_field(0))
        self.assertEqual(frame.tick, 0)
        self.assertEqual(frame.source_tick, 0)


if __name__ == "__main__":
    unittest.main()
