import unittest

from nca.thermal_afferents import ThermalPolarity, ThermalSite
from nca.thermal_signal_integration import ThermalChannelSpatialSummary, ThermalSignalField
from nca.thermal_afferent_relay import ThermalAfferentRelay
from nca.preoptic_thermal_input import (
    PreopticThermalInputIntegrator,
    PreopticUnitParameters,
)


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


class PreopticThermalInputTests(unittest.TestCase):
    def setUp(self):
        self.model = PreopticThermalInputIntegrator({
            "unit-a": PreopticUnitParameters(310.15, 0.2),
            "unit-b": PreopticUnitParameters(311.15, 0.1),
        })
        self.relay = ThermalAfferentRelay()

    def test_local_temperature_component_is_unit_specific(self):
        relay = self.relay.relay(make_field(0))
        frame = self.model.integrate(312.15, relay)
        values = {u.unit_id: u.intrinsic_local_component for u in frame.units}
        self.assertAlmostEqual(values["unit-a"], 0.4)
        self.assertAlmostEqual(values["unit-b"], 0.1)

    def test_peripheral_input_is_preserved_separately(self):
        relay = self.relay.relay(make_field(0, {
            (ThermalSite.SKIN, ThermalPolarity.COOL_SENSITIVE): 0.7,
            (ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE): 0.4,
        }))
        frame = self.model.integrate(310.15, relay)
        unit = frame.units[0]
        self.assertEqual(unit.intrinsic_local_component, 0.0)
        self.assertEqual(unit.peripheral_synaptic_components, (
            ("preoptic_cooling_responsive_population", 0.7),
            ("preoptic_warming_responsive_population", 0.4),
        ))

    def test_local_and_peripheral_components_coexist_without_forced_sum(self):
        relay = self.relay.relay(make_field(0, {
            (ThermalSite.SKIN, ThermalPolarity.WARM_SENSITIVE): 0.6,
        }))
        unit = self.model.integrate(312.15, relay).units[0]
        self.assertAlmostEqual(unit.intrinsic_local_component, 0.4)
        self.assertEqual(unit.peripheral_synaptic_components[0][1], 0.6)
        self.assertFalse(hasattr(unit, "firing_rate"))

    def test_no_peripheral_signal_does_not_erase_local_response(self):
        relay = self.relay.relay(make_field(0))
        unit = self.model.integrate(312.15, relay).units[0]
        self.assertAlmostEqual(unit.intrinsic_local_component, 0.4)
        self.assertEqual(unit.peripheral_synaptic_components, ())

    def test_invalid_temperature_and_repeated_relay_tick_rejected(self):
        relay = self.relay.relay(make_field(0))
        with self.assertRaises(ValueError):
            self.model.integrate(float("nan"), relay)
        self.model.integrate(310.15, relay)
        with self.assertRaises(ValueError):
            self.model.integrate(310.15, relay)

    def test_reset(self):
        relay = self.relay.relay(make_field(5))
        self.model.integrate(310.15, relay)
        self.model.reset()
        self.relay.reset()
        frame = self.model.integrate(310.15, self.relay.relay(make_field(0)))
        self.assertEqual(frame.tick, 0)
        self.assertEqual(frame.relay_source_tick, 0)


if __name__ == "__main__":
    unittest.main()
