import unittest
from dataclasses import replace

from nca.canopy_radiation import CanopyOpticalLayer
from nca.canopy_plant_air import (
    CanopyPlantLayer, advance_canopy_plant_air,
)
from nca.layered_soil import SoilLayerProperties, SoilLayerState
from nca.local_air import AirColumnProperties
from nca.plant_hydraulics import PlantHydraulicProperties, PlantState
from nca.vapour_thermodynamics import AirMoistureState


def soil():
    return SoilLayerProperties(
        thickness_m=0.2, porosity=0.45, residual_water_content=0.05,
        van_genuchten_alpha_per_m=2.0, van_genuchten_n=1.6,
        saturated_hydraulic_conductivity_m_s=1e-6,
        thermal_conductivity_w_m_k=1.0,
        dry_volumetric_heat_capacity_j_m3_k=1.2e6,
    )


def plant(lai=1.0, root=(0.5, 0.5), root_conductance=(1e-5, 1e-5),
          vapour=1e-8, sensible=5.0):
    return PlantHydraulicProperties(
        root_fraction_by_layer=root,
        root_soil_conductance_kg_m2_s_m_per_layer=root_conductance,
        plant_storage_capacity_kg_m2=5.0,
        plant_water_potential_dry_m=-150.0,
        plant_water_potential_full_m=-1.0,
        stem_leaf_conductance_kg_m2_s_m=2e-7,
        leaf_area_index=lai,
        leaf_vapour_conductance_kg_m2_leaf_s_pa=vapour,
        leaf_heat_capacity_j_m2_leaf_k=20000.0,
        leaf_longwave_emissivity=0.96,
        leaf_shortwave_absorptance=0.5,
        leaf_sensible_heat_transfer_w_m2_leaf_k=sensible,
    )


def setup(layers=None, soil_states=None, air=None):
    optical = layers or (
        CanopyOpticalLayer("upper", 1.0, 0.5, 0.7, 0.5, 0.25),
        CanopyOpticalLayer("lower", 0.5, 0.4, 0.6, 0.5, 0.2),
    )
    plants = tuple(
        CanopyPlantLayer(x.layer_id, plant(x.leaf_area_index),
                         PlantState(2.0, 300.0), 350.0)
        for x in optical
    )
    return advance_canopy_plant_air(
        optical_layers_top_to_bottom=optical,
        plant_layers_top_to_bottom=plants,
        soil_properties=(soil(), soil()),
        soil_states=soil_states or (SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 290.0)),
        air_state=air or AirMoistureState(295.0, 0.01),
        air_properties=AirColumnProperties(1.2, 10.0, 1005.0),
        elapsed_seconds=60.0,
        direct_shortwave_w_m2=500.0,
        diffuse_shortwave_w_m2=100.0,
        latent_heat_vaporization_j_kg=2.45e6,
    )


class CanopyPlantAirTests(unittest.TestCase):
    def test_canopy_absorption_is_converted_to_leaf_area_without_double_absorption(self):
        optical = (CanopyOpticalLayer("one", 1.0, 0.5, 0.5, 0.5, 0.0),)
        result = setup(optical)
        expected_ground_energy = result.radiation.layer_exchanges[0].total_absorbed_w_m2_ground * 60.0
        self.assertAlmostEqual(result.exchanges[0].absorbed_shortwave_from_canopy_j_m2_ground,
                               expected_ground_energy, places=9)
        self.assertAlmostEqual(result.leaf_shortwave_absorption_j_m2,
                               expected_ground_energy, places=9)

    def test_transpiration_enters_shared_air_exactly_once(self):
        result = setup()
        self.assertAlmostEqual(
            result.air_state_after_leaf_sensible.water_vapour_kg_m2
            - result.air_state_before.water_vapour_kg_m2,
            result.transpiration_kg_m2, places=12,
        )
        self.assertAlmostEqual(result.air_water_residual_kg_m2, 0.0, places=10)

    def test_leaf_sensible_heat_changes_shared_air_once(self):
        result = setup()
        expected = result.air_state_before.temperature_k + (
            result.leaf_sensible_heat_j_m2
            / AirColumnProperties(1.2, 10.0, 1005.0).areal_heat_capacity_j_m2_k
        )
        self.assertAlmostEqual(result.air_state_after_leaf_sensible.temperature_k,
                               expected, places=12)

    def test_root_uptake_and_plant_storage_close(self):
        result = setup()
        self.assertGreater(sum(result.root_uptake_by_soil_layer_kg_m2), 0.0)
        self.assertAlmostEqual(result.soil_water_residual_kg_m2, 0.0, places=10)
        self.assertAlmostEqual(result.plant_water_residual_kg_m2, 0.0, places=10)

    def test_vertical_layers_can_overlap_ground_area_without_area_fraction(self):
        result = setup()
        self.assertEqual(len(result.layers_after), 2)
        self.assertEqual(tuple(x.layer_id for x in result.layers_after), ("upper", "lower"))

    def test_optical_and_plant_lai_must_match(self):
        optical = (CanopyOpticalLayer("one", 1.0, 0.5, 0.5, 0.5, 0.0),)
        plants = (CanopyPlantLayer("one", plant(0.8), PlantState(2.0, 300.0), 350.0),)
        with self.assertRaises(ValueError):
            advance_canopy_plant_air(
                optical_layers_top_to_bottom=optical,
                plant_layers_top_to_bottom=plants,
                soil_properties=(soil(), soil()),
                soil_states=(SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 290.0)),
                air_state=AirMoistureState(295.0, 0.01),
                air_properties=AirColumnProperties(1.2, 10.0, 1005.0),
                elapsed_seconds=60.0, direct_shortwave_w_m2=500.0,
                diffuse_shortwave_w_m2=100.0, latent_heat_vaporization_j_kg=2.45e6,
            )

    def test_competing_vertical_layers_share_finite_root_supply(self):
        high = replace(plant(1.0, root_conductance=(1e-2, 1e-2)), leaf_area_index=1.0)
        optical = (
            CanopyOpticalLayer("upper", 1.0, 0.5, 0.5, 0.5, 0.0),
            CanopyOpticalLayer("lower", 1.0, 0.5, 0.5, 0.5, 0.0),
        )
        plants = (
            CanopyPlantLayer("upper", high, PlantState(0.0, 295.0), 350.0),
            CanopyPlantLayer("lower", high, PlantState(0.0, 295.0), 350.0),
        )
        result = advance_canopy_plant_air(
            optical_layers_top_to_bottom=optical, plant_layers_top_to_bottom=plants,
            soil_properties=(soil(), soil()),
            soil_states=(SoilLayerState(30.0, 290.0), SoilLayerState(30.0, 290.0)),
            air_state=AirMoistureState(295.0, 0.01),
            air_properties=AirColumnProperties(1.2, 10.0, 1005.0),
            elapsed_seconds=60.0, direct_shortwave_w_m2=500.0,
            diffuse_shortwave_w_m2=100.0, latent_heat_vaporization_j_kg=2.45e6,
        )
        self.assertLessEqual(sum(result.root_uptake_by_soil_layer_kg_m2), 60.0)
        self.assertAlmostEqual(result.soil_water_residual_kg_m2, 0.0, places=10)
        self.assertAlmostEqual(result.plant_water_residual_kg_m2, 0.0, places=10)


if __name__ == "__main__":
    unittest.main()
