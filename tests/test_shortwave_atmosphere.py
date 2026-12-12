import math
import unittest

from nca.shortwave_atmosphere import (
    ShortwaveAtmosphere,
    transmit_shortwave,
)


class ShortwaveAtmosphereTests(unittest.TestCase):
    def atmosphere(self, **overrides):
        values = {
            "vertical_optical_depth": 0.2,
            "single_scattering_albedo": 0.8,
            "downward_scatter_fraction": 0.5,
        }
        values.update(overrides)
        return ShortwaveAtmosphere(**values)

    def test_clear_column_preserves_direct_beam(self):
        result = transmit_shortwave(
            1000.0, math.pi / 2,
            self.atmosphere(
                vertical_optical_depth=0.0,
                single_scattering_albedo=0.0,
            ),
        )
        self.assertAlmostEqual(result.direct_normal_w_m2, 1000.0)
        self.assertAlmostEqual(result.direct_horizontal_w_m2, 1000.0)
        self.assertEqual(result.diffuse_horizontal_w_m2, 0.0)
        self.assertEqual(result.atmospheric_absorption_w_m2, 0.0)

    def test_extinction_reduces_direct_beam(self):
        result = transmit_shortwave(1000.0, math.pi / 2, self.atmosphere())
        self.assertLess(result.direct_normal_w_m2, 1000.0)
        self.assertAlmostEqual(
            result.direct_normal_w_m2, 1000.0 * math.exp(-0.2)
        )

    def test_extinguished_energy_is_partitioned(self):
        result = transmit_shortwave(1000.0, math.pi / 2, self.atmosphere())
        total_at_surface_and_absorbed = (
            result.direct_horizontal_w_m2
            + result.diffuse_horizontal_w_m2
            + result.atmospheric_absorption_w_m2
            + result.upward_scattered_w_m2
        )
        self.assertAlmostEqual(total_at_surface_and_absorbed, 1000.0)

    def test_low_sun_has_greater_attenuation(self):
        high = transmit_shortwave(
            1000.0, math.pi / 2, self.atmosphere()
        )
        low = transmit_shortwave(
            1000.0, math.radians(10), self.atmosphere()
        )
        self.assertLess(low.direct_normal_w_m2, high.direct_normal_w_m2)
        self.assertLess(low.direct_horizontal_w_m2, high.direct_horizontal_w_m2)

    def test_night_has_no_shortwave(self):
        result = transmit_shortwave(
            1000.0, -0.1, self.atmosphere()
        )
        self.assertEqual(result.direct_horizontal_w_m2, 0.0)
        self.assertEqual(result.diffuse_horizontal_w_m2, 0.0)

    def test_parameter_and_input_validation(self):
        with self.assertRaises(ValueError):
            self.atmosphere(vertical_optical_depth=-0.1)
        with self.assertRaises(ValueError):
            self.atmosphere(single_scattering_albedo=1.1)
        with self.assertRaises(ValueError):
            transmit_shortwave(-1.0, 0.5, self.atmosphere())
        with self.assertRaises(ValueError):
            transmit_shortwave(100.0, math.inf, self.atmosphere())


if __name__ == "__main__":
    unittest.main()
