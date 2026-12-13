import unittest
from dataclasses import replace

from nca.layered_soil import SoilLayerProperties, SoilLayerState
from nca.local_air import AirColumnProperties
from nca.plant_hydraulics import PlantHydraulicProperties, PlantState
from nca.plant_community import (
    PlantCohort, PlantCohortForcing, advance_plant_community,
)
from nca.vapour_thermodynamics import AirMoistureState


def soil():
    return SoilLayerProperties(
        thickness_m=0.2, porosity=0.45, residual_water_content=0.05,
        van_genuchten_alpha_per_m=2.0, van_genuchten_n=1.6,
        saturated_hydraulic_conductivity_m_s=1e-6,
        thermal_conductivity_w_m_k=1.0,
        dry_volumetric_heat_capacity_j_m3_k=1.2e6,
    )


def plant(root=(0.5, 0.5), conductance=(1e-5, 1e-5)):
    return PlantHydraulicProperties(
        root_fraction_by_layer=root,
        root_soil_conductance_kg_m2_s_m_per_layer=conductance,
        plant_storage_capacity_kg_m2=5.0,
        plant_water_potential_dry_m=-150.0,
        plant_water_potential_full_m=-1.0,
        stem_leaf_conductance_kg_m2_s_m=2e-7,
        leaf_area_index=1.0,
        leaf_vapour_conductance_kg_m2_leaf_s_pa=1e-8,
        leaf_heat_capacity_j_m2_leaf_k=20000.0,
        leaf_longwave_emissivity=0.96,
        leaf_shortwave_absorptance=0.5,
        leaf_sensible_heat_transfer_w_m2_leaf_k=5.0,
    )


def run(cohorts, soil_states=None):
    return advance_plant_community(
        cohorts=cohorts,
        forcings=tuple(PlantCohortForcing(c.cohort_id, 80.0, 350.0) for c in cohorts),
        soil_properties=(soil(), soil()),
        soil_states=soil_states or (SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 290.0)),
        air_state=AirMoistureState(295.0, 0.01),
        air_properties=AirColumnProperties(
            depth_m=10.0, dry_air_density_kg_m3=1.2, specific_heat_j_kg_k=1005.0
        ),
        elapsed_seconds=60.0, air_temperature_k=295.0,
        step_latent_heat_j_kg=2.45e6,
    )


class PlantCommunityTests(unittest.TestCase):
    def test_competing_cohorts_share_finite_soil_supply_proportionally(self):
        cohorts = (
            PlantCohort("a", 0.5, plant(), PlantState(0.0, 295.0)),
            PlantCohort("b", 0.5, plant(), PlantState(0.0, 295.0)),
        )
        # High conductance makes combined offers exceed the available layer water.
        p = tuple(replace(c.properties,
                          root_soil_conductance_kg_m2_s_m_per_layer=(1e-2, 1e-2))
                  for c in cohorts)
        cohorts = tuple(replace(c, properties=pp) for c, pp in zip(cohorts, p))
        result = run(cohorts, (SoilLayerState(10.1, 290.0), SoilLayerState(10.1, 290.0)))
        self.assertAlmostEqual(
            result.exchanges[0].root_uptake_patch_basis_kg_m2,
            result.exchanges[1].root_uptake_patch_basis_kg_m2,
            places=12,
        )
        self.assertGreater(result.root_uptake_by_layer_patch_basis_kg_m2[0], 0.0)
        self.assertAlmostEqual(result.soil_water_residual_kg_m2, 0.0, places=10)
        self.assertAlmostEqual(result.plant_water_residual_kg_m2, 0.0, places=10)


    def test_total_root_uptake_cannot_exceed_each_cohorts_storage_room(self):
        p = plant(conductance=(1e-2, 1e-2))
        cohort = PlantCohort("nearly-full", 0.5, p, PlantState(4.9, 295.0))
        result = run((cohort,), (SoilLayerState(70.0, 290.0), SoilLayerState(40.0, 290.0)))
        self.assertLessEqual(
            result.exchanges[0].root_uptake_patch_basis_kg_m2,
            (p.plant_storage_capacity_kg_m2 - cohort.state.stored_water_kg_m2)
            * cohort.area_fraction + 1e-12,
        )

    def test_shared_air_receives_area_weighted_transpiration_once(self):
        cohorts = (
            PlantCohort("a", 0.4, plant(), PlantState(2.0, 300.0)),
            PlantCohort("b", 0.6, plant(), PlantState(2.0, 300.0)),
        )
        result = run(cohorts)
        self.assertAlmostEqual(
            result.air_state_after.water_vapour_kg_m2
            - result.air_state_before.water_vapour_kg_m2,
            sum(e.transpiration_patch_basis_kg_m2 for e in result.exchanges),
            places=12,
        )
        self.assertAlmostEqual(result.air_water_gain_kg_m2,
                               result.area_weighted_transpiration_kg_m2, places=12)

    def test_cohort_order_does_not_change_simultaneous_root_allocation(self):
        a = PlantCohort("a", 0.5, plant(), PlantState(0.0, 295.0))
        b = PlantCohort("b", 0.5, plant(), PlantState(0.0, 295.0))
        first = run((a, b), (SoilLayerState(10.1, 290.0), SoilLayerState(10.1, 290.0)))
        second = run((b, a), (SoilLayerState(10.1, 290.0), SoilLayerState(10.1, 290.0)))
        self.assertAlmostEqual(first.soil_states_after[0].water_storage_kg_m2,
                               second.soil_states_after[0].water_storage_kg_m2, places=12)
        first_by_id = {e.cohort_id: e.root_uptake_patch_basis_kg_m2 for e in first.exchanges}
        second_by_id = {e.cohort_id: e.root_uptake_patch_basis_kg_m2 for e in second.exchanges}
        self.assertEqual(first_by_id, second_by_id)

    def test_community_rejects_area_overbooking(self):
        cohorts = (
            PlantCohort("a", 0.7, plant(), PlantState(1.0, 295.0)),
            PlantCohort("b", 0.5, plant(), PlantState(1.0, 295.0)),
        )
        with self.assertRaises(ValueError):
            run(cohorts)


if __name__ == "__main__":
    unittest.main()
