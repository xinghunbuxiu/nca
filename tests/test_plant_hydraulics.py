import unittest

from nca.layered_soil import SoilLayerProperties, SoilLayerState
from nca.local_air import AirColumnProperties
from nca.vapour_thermodynamics import AirMoistureState
from nca.plant_hydraulics import PlantHydraulicProperties, PlantState, advance_plant_spac


def soil_layer():
    return SoilLayerProperties(
        thickness_m=0.2, porosity=0.45, residual_water_content=0.05,
        van_genuchten_alpha_per_m=2.0, van_genuchten_n=1.6,
        saturated_hydraulic_conductivity_m_s=1e-6,
        thermal_conductivity_w_m_k=1.0,
        dry_volumetric_heat_capacity_j_m3_k=1.2e6,
    )


def plant():
    return PlantHydraulicProperties(
        root_fraction_by_layer=(0.8, 0.2),
        root_soil_conductance_kg_m2_s_m_per_layer=(2e-7, 2e-7),
        plant_storage_capacity_kg_m2=5.0,
        plant_water_potential_dry_m=-150.0,
        plant_water_potential_full_m=-1.0,
        stem_leaf_conductance_kg_m2_s_m=2e-7,
        leaf_area_index=2.0,
        leaf_vapour_conductance_kg_m2_leaf_s_pa=1e-8,
        leaf_heat_capacity_j_m2_leaf_k=20000.0,
        leaf_longwave_emissivity=0.96,
        leaf_shortwave_absorptance=0.5,
        leaf_sensible_heat_transfer_w_m2_leaf_k=5.0,
    )


class PlantHydraulicsTests(unittest.TestCase):
    def test_root_uptake_depletes_soil_and_fills_plant_store(self):
        props = (soil_layer(), soil_layer())
        soil = (SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 290.0))
        air = AirMoistureState(295.0, 0.01)
        result = advance_plant_spac(
            properties=plant(), plant_state=PlantState(1.0, 295.0),
            soil_properties=props, soil_states=soil, air_state=air,
            air_properties=AirColumnProperties(depth_m=10.0, dry_air_density_kg_m3=1.2,
                                                dry_air_specific_heat_j_kg_k=1005.0),
            elapsed_seconds=60.0, absorbed_shortwave_w_m2_leaf=100.0,
            downwelling_longwave_w_m2=350.0, air_temperature_k=295.0,
            step_latent_heat_j_kg=2.45e6,
        )
        self.assertGreater(result.root_zone_uptake_kg_m2, 0.0)
        self.assertGreater(result.root_uptake_by_layer_kg_m2[0], 0.0)\n        self.assertGreater(result.root_uptake_by_layer_kg_m2[1], 0.0)
        self.assertAlmostEqual(result.plant_water_residual_kg_m2, 0.0, places=10)
        self.assertAlmostEqual(result.soil_water_residual_kg_m2, 0.0, places=10)

    def test_transpiration_moves_plant_water_into_air_and_closes_plant_ledger(self):
        result = advance_plant_spac(
            properties=plant(), plant_state=PlantState(2.0, 300.0),
            soil_properties=(soil_layer(), soil_layer()),
            soil_states=(SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 290.0)),
            air_state=AirMoistureState(295.0, 0.01),
            air_properties=AirColumnProperties(depth_m=10.0, dry_air_density_kg_m3=1.2,
                                                dry_air_specific_heat_j_kg_k=1005.0),
            elapsed_seconds=60.0, absorbed_shortwave_w_m2_leaf=100.0,
            downwelling_longwave_w_m2=350.0, air_temperature_k=295.0,
            step_latent_heat_j_kg=2.45e6,
        )
        self.assertGreater(result.transpiration_kg_m2, 0.0)
        self.assertAlmostEqual(result.air_water_gain_kg_m2, result.transpiration_kg_m2)
        self.assertAlmostEqual(result.plant_water_residual_kg_m2, 0.0, places=10)
        self.assertAlmostEqual(result.leaf_energy_residual_j_m2_ground, 0.0, places=7)

    def test_no_root_conductance_means_no_soil_uptake(self):
        p = plant()
        p = PlantHydraulicProperties(**{
            **p.__dict__,
            "root_soil_conductance_kg_m2_s_m_per_layer": (0.0, 0.0),
        })
        result = advance_plant_spac(
            properties=p, plant_state=PlantState(1.0, 295.0),
            soil_properties=(soil_layer(), soil_layer()),
            soil_states=(SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 290.0)),
            air_state=AirMoistureState(295.0, 0.01),
            air_properties=AirColumnProperties(depth_m=10.0, dry_air_density_kg_m3=1.2,
                                                dry_air_specific_heat_j_kg_k=1005.0),
            elapsed_seconds=60.0, absorbed_shortwave_w_m2_leaf=100.0,
            downwelling_longwave_w_m2=350.0, air_temperature_k=295.0,
            step_latent_heat_j_kg=2.45e6,
        )
        self.assertEqual(result.root_zone_uptake_kg_m2, 0.0)

    def test_empty_plant_store_prevents_transpiration_without_root_supply(self):
        p = plant()
        p = PlantHydraulicProperties(**{
            **p.__dict__,
            "root_soil_conductance_kg_m2_s_m_per_layer": (0.0, 0.0),
        })
        result = advance_plant_spac(
            properties=p, plant_state=PlantState(0.0, 300.0),
            soil_properties=(soil_layer(), soil_layer()),
            soil_states=(SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 290.0)),
            air_state=AirMoistureState(295.0, 0.01),
            air_properties=AirColumnProperties(depth_m=10.0, dry_air_density_kg_m3=1.2,
                                                dry_air_specific_heat_j_kg_k=1005.0),
            elapsed_seconds=60.0, absorbed_shortwave_w_m2_leaf=100.0,
            downwelling_longwave_w_m2=350.0, air_temperature_k=295.0,
            step_latent_heat_j_kg=2.45e6,
        )
        self.assertEqual(result.transpiration_kg_m2, 0.0)


if __name__ == "__main__":
    unittest.main()
