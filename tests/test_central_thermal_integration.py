import unittest

from nca.thermal_afferents import ThermalPolarity, ThermalSite
from nca.thermal_signal_integration import ThermalChannelSpatialSummary, ThermalSignalField
from nca.central_thermal_integration import CentralThermalIntegrator


def field(tick, values=None):
    values = values or {}
    summaries = tuple(
        ThermalChannelSpatialSummary(
            site=site, polarity=polarity,
            active_location_count=1 if values.get((site, polarity), 0.0) else 0,
            peak_activation=values.get((site, polarity), 0.0),
            mean_activation=values.get((site, polarity), 0.0),
            centroid_x=0.0, centroid_y=0.0,
        )
        for site in ThermalSite for polarity in ThermalPolarity
    )
    return ThermalSignalField(tick, (), summaries)


class CentralThermalIntegrationTests(unittest.TestCase):
    def test_skin_and_core_inputs_remain_separate(self):
        integrator = CentralThermalIntegrator(integration_rate=1.0)
        frame = integrator.integrate(field(0, {
            (ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE): 0.8,
            (ThermalSite.CORE, ThermalPolarity.WARM_SENSITIVE): 0.3,
        }))
        get = lambda site, polarity: next(
            c for c in frame.channels if c.site is site and c.polarity is polarity
        )
        self.assertEqual(get(ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE).integrated_activity, 0.8)
        self.assertEqual(get(ThermalSite.CORE, ThermalPolarity.WARM_SENSITIVE).integrated_activity, 0.3)
        self.assertEqual(get(ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE).pathway, "cutaneous_ascending")
        self.assertEqual(get(ThermalSite.CORE, ThermalPolarity.WARM_SENSITIVE).pathway, "core_temperature_feedback")

    def test_leaky_temporal_integration(self):
        integrator = CentralThermalIntegrator(integration_rate=0.5)
        first = integrator.integrate(field(0, {(ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE): 0.8}))
        second = integrator.integrate(field(1, {(ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE): 0.8}))
        third = integrator.integrate(field(2))
        get = lambda frame: next(
            c.integrated_activity for c in frame.channels
            if c.site is ThermalSite.SKIN and c.polarity is ThermalPolarity.WARM_SENSITIVE
        )
        self.assertAlmostEqual(get(first), 0.4)
        self.assertAlmostEqual(get(second), 0.6)
        self.assertAlmostEqual(get(third), 0.3)

    def test_opposing_channels_are_not_cancelled(self):
        integrator = CentralThermalIntegrator(integration_rate=1.0)
        frame = integrator.integrate(field(0, {
            (ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE): 0.7,
            (ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE): 0.6,
        }))
        values = {(c.site, c.polarity): c.integrated_activity for c in frame.channels}
        self.assertEqual(values[(ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE)], 0.7)
        self.assertEqual(values[(ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE)], 0.6)

    def test_source_tick_must_increase(self):
        integrator = CentralThermalIntegrator()
        integrator.integrate(field(3))
        with self.assertRaises(ValueError):
            integrator.integrate(field(3))
        with self.assertRaises(ValueError):
            integrator.integrate(field(2))

    def test_rejects_missing_duplicate_or_invalid_channels(self):
        integrator = CentralThermalIntegrator()
        valid = field(0)
        with self.assertRaises(ValueError):
            integrator.integrate(ThermalSignalField(0, (), valid.summaries[:-1]))
        duplicate = ThermalSignalField(0, (), valid.summaries + (valid.summaries[0],))
        with self.assertRaises(ValueError):
            integrator.integrate(duplicate)
        invalid_summary = ThermalChannelSpatialSummary(
            ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE, 1, 0.2, 0.4, 0, 0
        )
        invalid = ThermalSignalField(0, (), (invalid_summary,) + valid.summaries[1:])
        with self.assertRaises(ValueError):
            integrator.integrate(invalid)

    def test_reset_clears_internal_state_and_source_sequence(self):
        integrator = CentralThermalIntegrator(integration_rate=1.0)
        integrator.integrate(field(8, {(ThermalSite.CORE, ThermalPolarity.COOL_SENSITIVE): 0.9}))
        integrator.reset()
        result = integrator.integrate(field(0))
        self.assertEqual(result.tick, 0)
        self.assertEqual(result.source_tick, 0)
        self.assertTrue(all(c.integrated_activity == 0.0 for c in result.channels))


if __name__ == "__main__":
    unittest.main()
