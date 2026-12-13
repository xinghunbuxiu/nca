import unittest

from nca.thermal_afferents import ThermalPolarity, ThermalSite
from nca.thermal_signal_integration import (
    RegionalThermalInput,
    ThermalSignalIntegrator,
)


def sample(location, x, y, polarity, activation, site=ThermalSite.SKIN):
    return RegionalThermalInput(location, x, y, site, polarity, activation)


class ThermalSignalIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.integrator = ThermalSignalIntegrator()

    def test_preserves_local_activity_and_computes_centroid(self):
        field = self.integrator.integrate([
            sample("left", -1.0, 0.0, ThermalPolarity.WARM_SENSITIVE, 0.8),
            sample("right", 1.0, 0.0, ThermalPolarity.WARM_SENSITIVE, 0.2),
        ])
        rows = [r for r in field.locations
                if r.site is ThermalSite.SKIN
                and r.polarity is ThermalPolarity.WARM_SENSITIVE]
        self.assertEqual([(r.location_id, r.activation) for r in rows],
                         [("left", 0.8), ("right", 0.2)])
        summary = next(s for s in field.summaries
                       if s.site is ThermalSite.SKIN
                       and s.polarity is ThermalPolarity.WARM_SENSITIVE)
        self.assertAlmostEqual(summary.centroid_x, -0.6)
        self.assertEqual(summary.active_location_count, 2)

    def test_channels_and_sites_are_not_collapsed(self):
        field = self.integrator.integrate([
            sample("skin-a", 0, 0, ThermalPolarity.WARM_SENSITIVE, 0.7),
            sample("core", 0, 1, ThermalPolarity.COOL_SENSITIVE, 0.4, ThermalSite.CORE),
        ])
        warm_skin = next(s for s in field.summaries
                         if s.site is ThermalSite.SKIN
                         and s.polarity is ThermalPolarity.WARM_SENSITIVE)
        cool_core = next(s for s in field.summaries
                         if s.site is ThermalSite.CORE
                         and s.polarity is ThermalPolarity.COOL_SENSITIVE)
        self.assertEqual(warm_skin.peak_activation, 0.7)
        self.assertEqual(cool_core.peak_activation, 0.4)

    def test_temporal_change_and_stimulus_removal(self):
        first = self.integrator.integrate([
            sample("back", 0, 0, ThermalPolarity.COOL_SENSITIVE, 0.6),
        ])
        second = self.integrator.integrate([
            sample("back", 0, 0, ThermalPolarity.COOL_SENSITIVE, 0.9),
        ])
        third = self.integrator.integrate([])
        get = lambda field: next(r for r in field.locations
                                 if r.site is ThermalSite.SKIN
                                 and r.polarity is ThermalPolarity.COOL_SENSITIVE)
        self.assertEqual(get(first).change, 0.6)
        self.assertAlmostEqual(get(second).change, 0.3)
        self.assertAlmostEqual(get(third).change, -0.9)
        self.assertEqual(get(third).activation, 0.0)

    def test_empty_first_frame_and_tick_sequence(self):
        first = self.integrator.integrate([])
        self.assertEqual(first.tick, 0)
        self.assertEqual(first.locations, ())
        second = self.integrator.integrate([
            sample("arm", 1, 2, ThermalPolarity.WARM_SENSITIVE, 0.5),
        ])
        self.assertEqual(second.tick, 1)

    def test_rejects_duplicate_and_invalid_inputs(self):
        item = sample("arm", 0, 0, ThermalPolarity.WARM_SENSITIVE, 0.5)
        with self.assertRaises(ValueError):
            self.integrator.integrate([item, item])
        with self.assertRaises(ValueError):
            self.integrator.integrate([
                sample("arm", 0, 0, ThermalPolarity.WARM_SENSITIVE, 1.2)
            ])
        with self.assertRaises(ValueError):
            self.integrator.integrate([
                sample("arm", 0, 0, ThermalPolarity.WARM_SENSITIVE, 0.5),
                sample("arm", 1, 0, ThermalPolarity.COOL_SENSITIVE, 0.2),
            ])

    def test_reset_clears_history_and_coordinates(self):
        self.integrator.integrate([
            sample("arm", 0, 0, ThermalPolarity.WARM_SENSITIVE, 0.8)
        ])
        self.integrator.reset()
        field = self.integrator.integrate([
            sample("arm", 2, 3, ThermalPolarity.WARM_SENSITIVE, 0.4)
        ])
        row = next(r for r in field.locations
                   if r.site is ThermalSite.SKIN
                   and r.polarity is ThermalPolarity.WARM_SENSITIVE)
        self.assertEqual(field.tick, 0)
        self.assertEqual(row.previous_activation, 0.0)
        self.assertEqual(row.change, 0.4)


if __name__ == "__main__":
    unittest.main()
