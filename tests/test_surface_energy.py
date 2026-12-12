import unittest

from nca.surface_energy import (
    SurfaceEnergyForcing,
    SurfaceThermalProperties,
    SurfaceThermalState,
    advance_surface_temperature,
)


class SurfaceEnergyTests(unittest.TestCase):
    def properties(self, **overrides):
        values = {
            "albedo": 0.2,
            "emissivity": 0.95,
            "areal_heat_capacity_j_m2_k": 100000.0,
            "sensible_heat_transfer_w_m2_k": 5.0,
        }
        values.update(overrides)
        return SurfaceThermalProperties(**values)

    def forcing(self, **overrides):
        values = {
            "direct_shortwave_w_m2": 500.0,
            "diffuse_shortwave_w_m2": 50.0,
            "downwelling_longwave_w_m2": 300.0,
            "air_temperature_k": 290.0,
            "latent_heat_flux_w_m2": 20.0,
            "ground_heat_flux_w_m2": 0.0,
        }
        values.update(overrides)
        return SurfaceEnergyForcing(**values)

    def test_absorbed_shortwave_respects_albedo(self):
        result = advance_surface_temperature(
            SurfaceThermalState(290.0), self.properties(albedo=0.2),
            self.forcing(), 1.0,
        )
        self.assertAlmostEqual(result.absorbed_shortwave_w_m2, 440.0)

    def test_incoming_solar_energy_warms_surface_in_isolated_case(self):
        props = self.properties(
            albedo=0.0, emissivity=0.0,
            sensible_heat_transfer_w_m2_k=0.0,
        )
        forcing = self.forcing(
            direct_shortwave_w_m2=100.0,
            diffuse_shortwave_w_m2=0.0,
            downwelling_longwave_w_m2=0.0,
            latent_heat_flux_w_m2=0.0,
        )
        result = advance_surface_temperature(
            SurfaceThermalState(280.0), props, forcing, 10.0
        )
        self.assertAlmostEqual(result.temperature_after_k, 280.01)

    def test_larger_heat_capacity_reduces_temperature_change(self):
        state = SurfaceThermalState(280.0)
        forcing = self.forcing(
            direct_shortwave_w_m2=100.0,
            diffuse_shortwave_w_m2=0.0,
            downwelling_longwave_w_m2=0.0,
            air_temperature_k=280.0,
            latent_heat_flux_w_m2=0.0,
        )
        small = advance_surface_temperature(
            state, self.properties(
                albedo=0.0, emissivity=0.0,
                sensible_heat_transfer_w_m2_k=0.0,
                areal_heat_capacity_j_m2_k=1000.0,
            ), forcing, 1.0,
        )
        large = advance_surface_temperature(
            state, self.properties(
                albedo=0.0, emissivity=0.0,
                sensible_heat_transfer_w_m2_k=0.0,
                areal_heat_capacity_j_m2_k=10000.0,
            ), forcing, 1.0,
        )
        self.assertGreater(
            small.temperature_after_k - state.temperature_k,
            large.temperature_after_k - state.temperature_k,
        )

    def test_positive_outgoing_latent_flux_cools_surface(self):
        base = self.forcing(
            direct_shortwave_w_m2=0.0,
            diffuse_shortwave_w_m2=0.0,
            downwelling_longwave_w_m2=0.0,
            air_temperature_k=280.0,
            latent_heat_flux_w_m2=0.0,
        )
        evaporation = self.forcing(
            direct_shortwave_w_m2=0.0,
            diffuse_shortwave_w_m2=0.0,
            downwelling_longwave_w_m2=0.0,
            air_temperature_k=280.0,
            latent_heat_flux_w_m2=50.0,
        )
        props = self.properties(
            albedo=0.0, emissivity=0.0,
            sensible_heat_transfer_w_m2_k=0.0,
        )
        initial = SurfaceThermalState(280.0)
        without = advance_surface_temperature(initial, props, base, 1.0)
        with_evaporation = advance_surface_temperature(
            initial, props, evaporation, 1.0
        )
        self.assertLess(
            with_evaporation.temperature_after_k,
            without.temperature_after_k,
        )

    def test_invalid_time_step_and_nonphysical_step_are_rejected(self):
        with self.assertRaises(ValueError):
            advance_surface_temperature(
                SurfaceThermalState(280.0), self.properties(),
                self.forcing(), 0.0,
            )
        with self.assertRaises(ValueError):
            advance_surface_temperature(
                SurfaceThermalState(280.0),
                self.properties(
                    albedo=0.0, emissivity=0.0,
                    sensible_heat_transfer_w_m2_k=0.0,
                    areal_heat_capacity_j_m2_k=1.0,
                ),
                self.forcing(
                    direct_shortwave_w_m2=0.0,
                    diffuse_shortwave_w_m2=0.0,
                    downwelling_longwave_w_m2=0.0,
                    latent_heat_flux_w_m2=1e9,
                ),
                1000.0,
            )

    def test_invalid_physical_properties_are_rejected(self):
        with self.assertRaises(ValueError):
            self.properties(albedo=1.1)
        with self.assertRaises(ValueError):
            self.properties(areal_heat_capacity_j_m2_k=0.0)
        with self.assertRaises(ValueError):
            self.forcing(air_temperature_k=-1.0)


if __name__ == "__main__":
    unittest.main()
