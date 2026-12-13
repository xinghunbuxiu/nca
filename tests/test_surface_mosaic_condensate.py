import unittest

from nca.condensate_fate import CondensateSettlingProperties, SurfaceLiquidWaterProperties, SurfaceLiquidWaterState
from nca.surface_energy import SurfaceThermalProperties, SurfaceThermalState
from nca.surface_mosaic import SurfacePatchElement
from nca.surface_mosaic_condensate import (
    PatchCondensateCapture, distribute_condensate_to_patches,
)
from nca.surface_patch import SurfacePatchProperties, SurfacePatchState
from nca.vapour_thermodynamics import AirMoistureState


class SurfaceMosaicCondensateTests(unittest.TestCase):
    def setUp(self):
        self.settling = CondensateSettlingProperties(
            droplet_radius_m=10e-6,
            liquid_water_density_kg_m3=1000.0,
            air_dynamic_viscosity_pa_s=1.81e-5,
            air_density_kg_m3=1.2,
            column_depth_m=10.0,
        )

    def patch(self, patch_id, fraction, capacity, storage=0.0):
        properties = SurfacePatchProperties(
            thermal=SurfaceThermalProperties(0.2, 0.95, 100000.0, 10.0),
            liquid_water=SurfaceLiquidWaterProperties(capacity),
            momentum_roughness_length_m=0.1,
            scalar_roughness_length_m=0.01,
        )
        return SurfacePatchElement(
            patch_id, fraction, properties,
            SurfacePatchState(
                SurfaceThermalState(290.0), SurfaceLiquidWaterState(storage)
            ),
        )

    def distribute(self, patches, *, liquid=0.01, efficiencies=(1.0, 1.0), step=10.0):
        captures = tuple(
            PatchCondensateCapture(p.patch_id, efficiency)
            for p, efficiency in zip(patches, efficiencies)
        )
        return distribute_condensate_to_patches(
            air_state=AirMoistureState(290.0, 0.01, liquid),
            patches=patches,
            capture_properties=captures,
            settling_properties=self.settling,
            step_seconds=step,
            droplet_temperature_k=280.0,
        )

    def test_uniform_capture_adds_same_local_deposit_per_patch_area(self):
        patches = (
            self.patch("a", 0.25, 0.1),
            self.patch("b", 0.75, 0.1),
        )
        result = self.distribute(patches)
        self.assertLess(result.patch_deposits[0].patch_after.state.thermal.temperature_k, 290.0)
        self.assertLess(result.area_weighted_droplet_sensible_heat_j_m2, 0.0)
        self.assertAlmostEqual(
            result.patch_deposits[0].settled_kg_m2,
            result.patch_deposits[1].settled_kg_m2,
        )
        self.assertAlmostEqual(
            result.area_weighted_retained_kg_m2,
            result.settled_kg_m2,
        )

    def test_patch_capture_efficiency_controls_retained_water_and_runoff(self):
        patches = (
            self.patch("capturing", 0.5, 0.1),
            self.patch("rejecting", 0.5, 0.1),
        )
        result = self.distribute(patches, efficiencies=(1.0, 0.0))
        first, second = result.patch_deposits
        self.assertGreater(first.retained_kg_m2, 0.0)
        self.assertEqual(second.retained_kg_m2, 0.0)
        self.assertGreater(second.rejected_kg_m2, 0.0)
        self.assertGreater(second.total_runoff_kg_m2, 0.0)

    def test_surface_retention_capacity_produces_overflow_runoff(self):
        patches = (
            self.patch("limited", 1.0, 0.000001, storage=0.0),
        )
        result = self.distribute(patches, efficiencies=(1.0,))
        deposit = result.patch_deposits[0]
        self.assertGreater(deposit.overflow_runoff_kg_m2, 0.0)
        self.assertAlmostEqual(
            deposit.patch_after.state.liquid_water.storage_kg_m2,
            0.000001,
        )

    def test_airborne_condensate_and_surface_stores_conserve_mass(self):
        patches = (
            self.patch("a", 0.2, 0.001, storage=0.0005),
            self.patch("b", 0.8, 0.02, storage=0.001),
        )
        result = self.distribute(patches, efficiencies=(0.3, 0.9))
        self.assertAlmostEqual(result.water_balance_residual_kg_m2, 0.0, places=12)
        self.assertAlmostEqual(
            result.air_state_after.liquid_condensate_kg_m2
            + result.settled_kg_m2,
            0.01,
        )

    def test_no_airborne_condensate_produces_no_deposition(self):
        patches = (self.patch("only", 1.0, 0.1),)
        result = self.distribute(patches, liquid=0.0, efficiencies=(1.0,))
        self.assertEqual(result.settled_kg_m2, 0.0)
        self.assertEqual(result.patch_deposits[0].retained_kg_m2, 0.0)

    def test_cold_droplets_exchange_heat_with_substrate_and_existing_film(self):
        patches = (self.patch("wet", 1.0, 0.1, storage=0.01),)
        result = distribute_condensate_to_patches(
            air_state=AirMoistureState(290.0, 0.01, 0.02), patches=patches,
            capture_properties=(PatchCondensateCapture("wet", 1.0),),
            settling_properties=self.settling, step_seconds=60.0,
            droplet_temperature_k=280.0,
        )
        deposit = result.patch_deposits[0]
        self.assertLess(deposit.patch_after.state.thermal.temperature_k, 290.0)
        self.assertLess(result.area_weighted_droplet_sensible_heat_j_m2, 0.0)
        self.assertAlmostEqual(deposit.energy_balance_residual_j_m2, 0.0, places=8)
        self.assertAlmostEqual(result.energy_balance_residual_j_m2, 0.0, places=8)

    def test_capacity_overflow_exports_liquid_sensible_energy(self):
        patches = (self.patch("limited", 1.0, 0.000001, storage=0.0),)
        result = distribute_condensate_to_patches(
            air_state=AirMoistureState(290.0, 0.01, 0.2), patches=patches,
            capture_properties=(PatchCondensateCapture("limited", 1.0),),
            settling_properties=self.settling, step_seconds=3600.0,
            droplet_temperature_k=300.0,
        )
        deposit = result.patch_deposits[0]
        self.assertGreater(deposit.overflow_runoff_kg_m2, 0.0)
        self.assertGreater(deposit.runoff_sensible_energy_j_m2, 0.0)
        self.assertAlmostEqual(deposit.energy_balance_residual_j_m2, 0.0, places=7)
        self.assertAlmostEqual(result.energy_balance_residual_j_m2, 0.0, places=7)

    def test_uncaptured_droplets_leave_with_incident_sensible_energy(self):
        patches = (self.patch("reject", 1.0, 0.1),)
        result = distribute_condensate_to_patches(
            air_state=AirMoistureState(290.0, 0.01, 0.02), patches=patches,
            capture_properties=(PatchCondensateCapture("reject", 0.0),),
            settling_properties=self.settling, step_seconds=60.0,
            droplet_temperature_k=280.0,
        )
        deposit = result.patch_deposits[0]
        self.assertEqual(deposit.retained_kg_m2, 0.0)
        self.assertAlmostEqual(deposit.runoff_sensible_energy_j_m2,
                               deposit.total_runoff_kg_m2 * 4186.0 * 280.0)
        self.assertAlmostEqual(result.energy_balance_residual_j_m2, 0.0, places=8)

    def test_energy_ledger_is_independent_of_patch_iteration_order(self):
        a, b = self.patch("a", 0.3, 0.01, storage=0.002), self.patch("b", 0.7, 0.03)
        captures = (PatchCondensateCapture("a", 0.4), PatchCondensateCapture("b", 0.9))
        kwargs = dict(air_state=AirMoistureState(290.0, 0.01, 0.05),
                      capture_properties=captures, settling_properties=self.settling,
                      step_seconds=300.0, droplet_temperature_k=285.0)
        first = distribute_condensate_to_patches(patches=(a, b), **kwargs)
        second = distribute_condensate_to_patches(patches=(b, a), **kwargs)
        self.assertAlmostEqual(first.energy_balance_residual_j_m2, second.energy_balance_residual_j_m2, places=12)
        self.assertAlmostEqual(first.area_weighted_surface_storage_energy_change_j_m2,
                               second.area_weighted_surface_storage_energy_change_j_m2, places=10)

    def test_area_fraction_and_capture_mapping_are_validated(self):
        patches = (
            self.patch("a", 0.4, 0.1),
            self.patch("b", 0.4, 0.1),
        )
        with self.assertRaises(ValueError):
            self.distribute(patches)
        with self.assertRaises(ValueError):
            distribute_condensate_to_patches(
                air_state=AirMoistureState(290.0, 0.01, 0.01),
                patches=(self.patch("a", 1.0, 0.1),),
                capture_properties=(PatchCondensateCapture("other", 1.0),),
                settling_properties=self.settling,
                step_seconds=10.0,
                droplet_temperature_k=280.0,
            )


if __name__ == "__main__":
    unittest.main()
