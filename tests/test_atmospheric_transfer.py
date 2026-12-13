import math
import unittest

from nca.atmospheric_transfer import (
    NeutralVapourTransferProperties,
    estimate_neutral_vapour_transfer,
)
from nca.vapour_thermodynamics import WATER_VAPOUR_GAS_CONSTANT_J_KG_K


class NeutralVapourTransferTests(unittest.TestCase):
    def properties(self, **changes):
        values = dict(
            wind_speed_m_s=2.0,
            measurement_height_m=2.0,
            momentum_roughness_length_m=0.1,
            scalar_roughness_length_m=0.01,
            air_temperature_k=293.15,
        )
        values.update(changes)
        return NeutralVapourTransferProperties(**values)

    def test_log_profile_resistance_and_pressure_coefficient(self):
        props = self.properties()
        result = estimate_neutral_vapour_transfer(props)
        expected_ra = (
            math.log(20.0) * math.log(200.0)
            / (0.4 ** 2 * 2.0)
        )
        self.assertAlmostEqual(result.aerodynamic_resistance_s_m, expected_ra)
        self.assertAlmostEqual(
            result.pressure_mass_transfer_coefficient_kg_m2_s_pa,
            1.0 / (expected_ra * WATER_VAPOUR_GAS_CONSTANT_J_KG_K * 293.15),
        )

    def test_stronger_wind_reduces_resistance_and_increases_transfer(self):
        calm = estimate_neutral_vapour_transfer(self.properties(wind_speed_m_s=1.0))
        windy = estimate_neutral_vapour_transfer(self.properties(wind_speed_m_s=4.0))
        self.assertGreater(calm.aerodynamic_resistance_s_m, windy.aerodynamic_resistance_s_m)
        self.assertGreater(
            windy.pressure_mass_transfer_coefficient_kg_m2_s_pa,
            calm.pressure_mass_transfer_coefficient_kg_m2_s_pa,
        )

    def test_higher_measurement_height_increases_resistance(self):
        low = estimate_neutral_vapour_transfer(self.properties(measurement_height_m=1.0))
        high = estimate_neutral_vapour_transfer(self.properties(measurement_height_m=3.0))
        self.assertGreater(high.aerodynamic_resistance_s_m, low.aerodynamic_resistance_s_m)

    def test_rougher_surface_reduces_neutral_resistance(self):
        smooth = estimate_neutral_vapour_transfer(self.properties(
            momentum_roughness_length_m=0.01,
            scalar_roughness_length_m=0.001,
        ))
        rough = estimate_neutral_vapour_transfer(self.properties(
            momentum_roughness_length_m=0.2,
            scalar_roughness_length_m=0.1,
        ))
        self.assertGreater(smooth.aerodynamic_resistance_s_m, rough.aerodynamic_resistance_s_m)

    def test_pressure_difference_converts_to_mass_flux(self):
        result = estimate_neutral_vapour_transfer(self.properties())
        pressure_difference_pa = 500.0
        mass_flux = result.pressure_mass_transfer_coefficient_kg_m2_s_pa * pressure_difference_pa
        density_difference = pressure_difference_pa / (
            WATER_VAPOUR_GAS_CONSTANT_J_KG_K * 293.15
        )
        self.assertAlmostEqual(
            mass_flux,
            density_difference / result.aerodynamic_resistance_s_m,
        )

    def test_invalid_wind_roughness_height_and_temperature_are_rejected(self):
        invalid = (
            {"wind_speed_m_s": 0.0},
            {"wind_speed_m_s": -1.0},
            {"momentum_roughness_length_m": 2.0},
            {"scalar_roughness_length_m": 0.0},
            {"measurement_height_m": -1.0},
            {"air_temperature_k": 0.0},
            {"air_temperature_k": math.inf},
        )
        for changes in invalid:
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    self.properties(**changes)


if __name__ == "__main__":
    unittest.main()
