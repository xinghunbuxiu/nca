import unittest

from nca.layered_soil import (
    SoilLayerProperties, SoilLayerState, advance_layered_soil,
)


def layer(thickness=0.2, k=1e-6, thermal=1.0):
    return SoilLayerProperties(
        thickness_m=thickness,
        porosity=0.45,
        residual_water_content=0.05,
        van_genuchten_alpha_per_m=2.0,
        van_genuchten_n=1.6,
        saturated_hydraulic_conductivity_m_s=k,
        thermal_conductivity_w_m_k=thermal,
        dry_volumetric_heat_capacity_j_m3_k=1.2e6,
    )


class LayeredSoilTests(unittest.TestCase):
    def test_downward_water_transfer_conserves_mass_between_layers(self):
        props = (layer(), layer())
        states = (SoilLayerState(60.0, 290.0), SoilLayerState(30.0, 290.0))
        result = advance_layered_soil(properties=props, states=states, elapsed_seconds=600.0)
        moved = result.interface_water_exchanges[0].net_downward_kg_m2
        self.assertGreater(moved, 0)
        self.assertLess(result.states_after[0].water_storage_kg_m2, states[0].water_storage_kg_m2)
        self.assertGreater(result.states_after[1].water_storage_kg_m2, states[1].water_storage_kg_m2)
        self.assertAlmostEqual(result.total_water_residual_kg_m2, 0.0, places=9)
        for residual in result.layer_water_residuals_kg_m2:
            self.assertAlmostEqual(residual, 0.0, places=9)

    def test_water_potential_gradient_can_drive_upward_transfer(self):
        props = (layer(), layer())
        states = (SoilLayerState(30.0, 290.0), SoilLayerState(65.0, 290.0))
        result = advance_layered_soil(properties=props, states=states, elapsed_seconds=600.0)
        self.assertLess(result.interface_water_exchanges[0].net_downward_kg_m2, 0)

    def test_top_boundary_and_bottom_drainage_are_explicit_and_conservative(self):
        props = (layer(), layer())
        states = (SoilLayerState(40.0, 290.0), SoilLayerState(50.0, 290.0))
        result = advance_layered_soil(
            properties=props, states=states, elapsed_seconds=300.0,
            top_infiltration_kg_m2=5.0, top_evaporation_kg_m2=2.0,
        )
        self.assertEqual(result.top_infiltration_kg_m2, 5.0)
        self.assertEqual(result.top_evaporation_kg_m2, 2.0)
        self.assertGreaterEqual(result.bottom_drainage_kg_m2, 0)
        self.assertAlmostEqual(result.total_water_residual_kg_m2, 0.0, places=9)

    def test_heat_moves_down_gradient_and_energy_closes(self):
        props = (layer(thermal=0.8), layer(thermal=1.6))
        states = (SoilLayerState(40.0, 300.0), SoilLayerState(40.0, 280.0))
        result = advance_layered_soil(properties=props, states=states, elapsed_seconds=60.0)
        heat = result.interface_heat_exchanges[0].downward_energy_j_m2
        self.assertGreater(heat, 0)
        self.assertLess(result.states_after[0].temperature_k, states[0].temperature_k)
        self.assertGreater(result.states_after[1].temperature_k, states[1].temperature_k)
        self.assertAlmostEqual(result.total_energy_residual_j_m2, 0.0, places=9)
        self.assertAlmostEqual(result.layer_energy_changes_j_m2[0], -heat)
        self.assertAlmostEqual(result.layer_energy_changes_j_m2[1], heat)
        self.assertAlmostEqual(sum(result.layer_energy_changes_j_m2), 0.0)

    def test_boundary_heat_fluxes_close_energy_accounting(self):
        props = (layer(), layer())
        states = (SoilLayerState(40.0, 290.0), SoilLayerState(40.0, 290.0))
        result = advance_layered_soil(
            properties=props, states=states, elapsed_seconds=10.0,
            top_heat_flux_w_m2=100.0, bottom_heat_flux_w_m2=20.0,
        )
        self.assertAlmostEqual(sum(result.layer_energy_changes_j_m2), 800.0)
        self.assertAlmostEqual(result.total_energy_residual_j_m2, 0.0, places=9)

    def test_invalid_layer_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            SoilLayerProperties(
                thickness_m=0.2, porosity=0.45, residual_water_content=0.5,
                van_genuchten_alpha_per_m=2.0, van_genuchten_n=1.6,
                saturated_hydraulic_conductivity_m_s=1e-6,
                thermal_conductivity_w_m_k=1.0,
                dry_volumetric_heat_capacity_j_m3_k=1.2e6,
            )
        with self.assertRaises(ValueError):
            SoilLayerState(-1.0, 290.0)


if __name__ == "__main__":
    unittest.main()
