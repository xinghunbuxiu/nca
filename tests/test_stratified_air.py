import unittest

from nca.local_air import AirColumnProperties
from nca.stratified_air import (
    AirLayer, AirLayerExchange, AirLayerSource, advance_stratified_air,
)
from nca.vapour_thermodynamics import AirMoistureState


class StratifiedAirTests(unittest.TestCase):
    def layer(self, layer_id, bottom, top, temperature, vapour):
        properties = AirColumnProperties(1.2, top - bottom, 1005.0)
        return AirLayer(
            layer_id, bottom, top, properties,
            AirMoistureState(temperature, vapour),
        )

    def test_adjacent_heat_and_vapour_exchange_are_equal_and_opposite(self):
        layers = (
            self.layer("lower", 0.0, 1.0, 290.0, 0.001),
            self.layer("upper", 1.0, 2.0, 300.0, 0.020),
        )
        result = advance_stratified_air(
            layers_bottom_to_top=layers,
            adjacent_exchanges=(AirLayerExchange("lower", "upper", 10.0, 0.01),),
            local_sources=(), elapsed_seconds=10.0,
            latent_heat_vaporization_j_kg=2.45e6,
        )
        lower, upper = result.layers_after
        self.assertGreater(lower.state.temperature_k, 290.0)
        self.assertLess(upper.state.temperature_k, 300.0)
        self.assertGreater(lower.state.water_vapour_kg_m2, 0.001)
        self.assertLess(upper.state.water_vapour_kg_m2, 0.020)
        self.assertAlmostEqual(result.sensible_exchange_residual_j_m2, 0.0, places=12)
        self.assertAlmostEqual(result.vapour_exchange_residual_kg_m2, 0.0, places=12)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=12)
        self.assertAlmostEqual(result.sensible_energy_balance_residual_j_m2, 0.0, places=7)

    def test_local_leaf_like_sources_enter_only_their_assigned_layer(self):
        layers = (
            self.layer("lower", 0.0, 1.0, 295.0, 0.005),
            self.layer("upper", 1.0, 2.0, 295.0, 0.005),
        )
        result = advance_stratified_air(
            layers_bottom_to_top=layers,
            adjacent_exchanges=(AirLayerExchange("lower", "upper", 0.0, 0.0),),
            local_sources=(AirLayerSource("upper", 500.0, 0.002),),
            elapsed_seconds=10.0, latent_heat_vaporization_j_kg=2.45e6,
        )
        self.assertEqual(result.layers_after[0].state, layers[0].state)
        self.assertGreater(result.layers_after[1].state.temperature_k, 295.0)
        self.assertAlmostEqual(
            result.layers_after[1].state.water_vapour_kg_m2, 0.007, places=12
        )
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=12)

    def test_condensation_is_diagnosed_independently_in_each_layer(self):
        layers = (
            self.layer("lower", 0.0, 1.0, 293.15, 0.020),
            self.layer("upper", 1.0, 2.0, 293.15, 0.005),
        )
        result = advance_stratified_air(
            layers_bottom_to_top=layers,
            adjacent_exchanges=(AirLayerExchange("lower", "upper", 0.0, 0.0),),
            local_sources=(), elapsed_seconds=1.0,
            latent_heat_vaporization_j_kg=2.45e6,
        )
        self.assertGreater(result.layer_steps[0].condensation.condensed_kg_m2, 0.0)
        self.assertEqual(result.layer_steps[1].condensation.condensed_kg_m2, 0.0)
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=10)
        self.assertAlmostEqual(result.sensible_energy_balance_residual_j_m2, 0.0, places=6)

    def test_vapour_transport_carries_latent_energy_equal_and_opposite(self):
        layers = (self.layer("lower", 0.0, 1.0, 295.0, 0.001), self.layer("upper", 1.0, 2.0, 295.0, 0.020))
        result = advance_stratified_air(layers_bottom_to_top=layers, adjacent_exchanges=(AirLayerExchange("lower", "upper", 0.0, 0.01),), local_sources=(), elapsed_seconds=10.0, latent_heat_vaporization_j_kg=2.45e6)
        lower, upper = result.layer_steps
        self.assertGreater(lower.interlayer_vapour_latent_energy_j_m2, 0.0)
        self.assertAlmostEqual(lower.interlayer_vapour_latent_energy_j_m2 + upper.interlayer_vapour_latent_energy_j_m2, 0.0, places=8)
        self.assertAlmostEqual(result.moist_energy_balance_residual_j_m2, 0.0, places=7)
        for step in result.layer_steps:
            self.assertAlmostEqual(step.moist_energy_balance_residual_j_m2, 0.0, places=7)

    def test_evaporation_source_adds_vapour_latent_storage_without_air_sensible_heating(self):
        layers = (self.layer("lower", 0.0, 1.0, 295.0, 0.005),)
        result = advance_stratified_air(layers_bottom_to_top=layers, adjacent_exchanges=(), local_sources=(AirLayerSource("lower", 0.0, 0.002),), elapsed_seconds=10.0, latent_heat_vaporization_j_kg=2.45e6)
        step = result.layer_steps[0]
        self.assertAlmostEqual(step.source_vapour_latent_energy_j_m2, 4900.0, places=9)
        self.assertAlmostEqual(step.vapour_latent_energy_after_j_m2 - step.vapour_latent_energy_before_j_m2, 4900.0, places=8)
        self.assertAlmostEqual(step.sensible_storage_change_j_m2, 0.0, places=8)
        self.assertAlmostEqual(result.moist_energy_balance_residual_j_m2, 0.0, places=7)

    def test_condensation_converts_vapour_latent_storage_to_sensible_heat(self):
        layers = (self.layer("lower", 0.0, 1.0, 293.15, 0.020),)
        result = advance_stratified_air(layers_bottom_to_top=layers, adjacent_exchanges=(), local_sources=(), elapsed_seconds=1.0, latent_heat_vaporization_j_kg=2.45e6)
        step = result.layer_steps[0]
        self.assertGreater(step.condensation.condensed_kg_m2, 0.0)
        self.assertAlmostEqual(step.sensible_storage_change_j_m2, step.condensation.latent_heat_released_j_m2, places=6)
        self.assertAlmostEqual(step.vapour_latent_energy_before_j_m2 - step.vapour_latent_energy_after_j_m2, step.condensation.latent_heat_released_j_m2, places=6)
        self.assertAlmostEqual(result.moist_energy_balance_residual_j_m2, 0.0, places=6)

    def test_explicit_exchange_stability_limits_are_enforced(self):
        layers = (
            self.layer("lower", 0.0, 1.0, 290.0, 0.001),
            self.layer("upper", 1.0, 2.0, 300.0, 0.020),
        )
        with self.assertRaisesRegex(ValueError, "thermal exchange timestep"):
            advance_stratified_air(
                layers_bottom_to_top=layers,
                adjacent_exchanges=(AirLayerExchange("lower", "upper", 1000.0, 0.0),),
                local_sources=(), elapsed_seconds=10.0,
                latent_heat_vaporization_j_kg=2.45e6,
            )

    def test_non_adjacent_or_missing_exchange_definitions_are_rejected(self):
        layers = (
            self.layer("lower", 0.0, 1.0, 290.0, 0.001),
            self.layer("upper", 1.0, 2.0, 300.0, 0.020),
        )
        with self.assertRaisesRegex(ValueError, "exactly one exchange"):
            advance_stratified_air(
                layers_bottom_to_top=layers, adjacent_exchanges=(),
                local_sources=(), elapsed_seconds=1.0,
                latent_heat_vaporization_j_kg=2.45e6,
            )


if __name__ == "__main__":
    unittest.main()
