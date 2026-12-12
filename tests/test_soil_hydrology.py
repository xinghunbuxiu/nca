import unittest

from nca.soil_hydrology import (
    SoilHydrologyProperties,
    SoilWaterForcing,
    SoilWaterState,
    advance_soil_water,
)


class SoilHydrologyTests(unittest.TestCase):
    def properties(self, **overrides):
        values = {
            "water_capacity_kg_m2": 100.0,
            "infiltration_capacity_kg_m2_s": 1.0,
            "saturated_drainage_rate_kg_m2_s": 0.1,
            "drainage_exponent": 2.0,
        }
        values.update(overrides)
        return SoilHydrologyProperties(**values)

    def forcing(self, **overrides):
        values = {
            "precipitation_rate_kg_m2_s": 0.5,
            "potential_evaporation_rate_kg_m2_s": 0.1,
        }
        values.update(overrides)
        return SoilWaterForcing(**values)

    def test_rain_enters_soil_and_increases_storage(self):
        result = advance_soil_water(
            SoilWaterState(10.0), self.properties(),
            self.forcing(potential_evaporation_rate_kg_m2_s=0.0), 10.0,
        )
        self.assertGreater(result.storage_after_kg_m2, 10.0)
        self.assertAlmostEqual(result.precipitation_kg_m2, 5.0)
        self.assertAlmostEqual(result.infiltration_kg_m2, 5.0)

    def test_rainfall_exceeding_infiltration_capacity_runs_off(self):
        result = advance_soil_water(
            SoilWaterState(0.0), self.properties(
                infiltration_capacity_kg_m2_s=0.2,
                saturated_drainage_rate_kg_m2_s=0.0,
            ),
            self.forcing(
                precipitation_rate_kg_m2_s=1.0,
                potential_evaporation_rate_kg_m2_s=0.0,
            ),
            10.0,
        )
        self.assertAlmostEqual(result.infiltration_kg_m2, 2.0)
        self.assertAlmostEqual(result.runoff_kg_m2, 8.0)

    def test_full_soil_routes_additional_rain_to_runoff(self):
        result = advance_soil_water(
            SoilWaterState(100.0), self.properties(saturated_drainage_rate_kg_m2_s=0.0),
            self.forcing(potential_evaporation_rate_kg_m2_s=0.0), 10.0,
        )
        self.assertEqual(result.storage_after_kg_m2, 100.0)
        self.assertAlmostEqual(result.runoff_kg_m2, 5.0)

    def test_evaporation_is_limited_by_available_water(self):
        result = advance_soil_water(
            SoilWaterState(1.0), self.properties(
                saturated_drainage_rate_kg_m2_s=0.0,
            ),
            self.forcing(
                precipitation_rate_kg_m2_s=0.0,
                potential_evaporation_rate_kg_m2_s=1.0,
            ),
            10.0,
        )
        self.assertAlmostEqual(result.evaporation_kg_m2, 1.0)
        self.assertEqual(result.storage_after_kg_m2, 0.0)

    def test_drainage_increases_with_saturation(self):
        props = self.properties(saturated_drainage_rate_kg_m2_s=0.1)
        forcing = self.forcing(
            precipitation_rate_kg_m2_s=0.0,
            potential_evaporation_rate_kg_m2_s=0.0,
        )
        low = advance_soil_water(SoilWaterState(20.0), props, forcing, 1.0)
        high = advance_soil_water(SoilWaterState(80.0), props, forcing, 1.0)
        self.assertGreater(high.drainage_kg_m2, low.drainage_kg_m2)

    def test_mass_balance_is_conserved(self):
        result = advance_soil_water(
            SoilWaterState(40.0), self.properties(),
            self.forcing(), 100.0,
        )
        self.assertAlmostEqual(result.mass_balance_residual_kg_m2, 0.0)
        self.assertGreaterEqual(result.storage_after_kg_m2, 0.0)
        self.assertLessEqual(result.storage_after_kg_m2, 100.0)

    def test_invalid_values_are_rejected(self):
        with self.assertRaises(ValueError):
            self.properties(water_capacity_kg_m2=0.0)
        with self.assertRaises(ValueError):
            self.forcing(precipitation_rate_kg_m2_s=-1.0)
        with self.assertRaises(ValueError):
            advance_soil_water(
                SoilWaterState(0.0), self.properties(),
                self.forcing(), 0.0,
            )
        with self.assertRaises(ValueError):
            advance_soil_water(
                SoilWaterState(101.0), self.properties(),
                self.forcing(), 1.0,
            )


if __name__ == "__main__":
    unittest.main()
