import unittest

from nca.canopy_radiation import CanopyOpticalLayer, advance_canopy_shortwave


class CanopyRadiationTests(unittest.TestCase):
    def layer(self, layer_id, lai, k_direct=0.5, k_diffuse=0.7,
              absorptance=0.8, downward=0.25):
        return CanopyOpticalLayer(
            layer_id, lai, k_direct, k_diffuse, absorptance, downward
        )

    def test_direct_and_diffuse_fluxes_attenuate_through_ordered_layers(self):
        result = advance_canopy_shortwave(
            layers_top_to_bottom=(self.layer("upper", 2.0), self.layer("lower", 1.0)),
            direct_shortwave_w_m2=600.0, diffuse_shortwave_w_m2=120.0,
        )
        self.assertGreater(result.layer_exchanges[0].direct_absorbed_w_m2_ground,
                           result.layer_exchanges[1].direct_absorbed_w_m2_ground)
        self.assertLess(result.bottom_direct_w_m2, 600.0)
        self.assertLess(result.bottom_diffuse_w_m2, 120.0)

    def test_direct_and_diffuse_energy_ledgers_close(self):
        result = advance_canopy_shortwave(
            layers_top_to_bottom=(
                self.layer("top", 1.4, 0.6, 0.8, 0.75, 0.3),
                self.layer("middle", 0.9, 0.5, 0.7, 0.82, 0.2),
                self.layer("lower", 0.4, 0.4, 0.6, 0.9, 0.1),
            ),
            direct_shortwave_w_m2=710.0, diffuse_shortwave_w_m2=95.0,
        )
        self.assertAlmostEqual(result.direct_energy_residual_w_m2, 0.0, places=10)
        self.assertAlmostEqual(result.diffuse_energy_residual_w_m2, 0.0, places=10)
        self.assertAlmostEqual(
            result.incoming_direct_w_m2,
            result.bottom_direct_w_m2
            + sum(e.direct_absorbed_w_m2_ground + e.direct_upward_loss_w_m2
                  for e in result.layer_exchanges),
            places=10,
        )
        self.assertAlmostEqual(
            result.incoming_diffuse_w_m2,
            result.bottom_diffuse_w_m2
            + sum(e.diffuse_absorbed_w_m2_ground + e.diffuse_upward_loss_w_m2
                  for e in result.layer_exchanges),
            places=10,
        )

    def test_zero_lai_transmits_without_interception(self):
        result = advance_canopy_shortwave(
            layers_top_to_bottom=(self.layer("empty", 0.0),),
            direct_shortwave_w_m2=400.0, diffuse_shortwave_w_m2=80.0,
        )
        self.assertEqual(result.bottom_direct_w_m2, 400.0)
        self.assertEqual(result.bottom_diffuse_w_m2, 80.0)
        self.assertEqual(result.total_leaf_absorption_w_m2_ground, 0.0)

    def test_layer_order_changes_absorption_distribution(self):
        upper = self.layer("A", 1.0, 0.9, 0.9, 0.8, 0.0)
        lower = self.layer("B", 1.0, 0.2, 0.2, 0.8, 0.0)
        top_first = advance_canopy_shortwave(
            layers_top_to_bottom=(upper, lower),
            direct_shortwave_w_m2=500.0, diffuse_shortwave_w_m2=100.0,
        )
        reversed_order = advance_canopy_shortwave(
            layers_top_to_bottom=(lower, upper),
            direct_shortwave_w_m2=500.0, diffuse_shortwave_w_m2=100.0,
        )
        self.assertNotAlmostEqual(
            top_first.layer_exchanges[0].direct_absorbed_w_m2_ground,
            reversed_order.layer_exchanges[0].direct_absorbed_w_m2_ground,
        )

    def test_invalid_duplicate_layer_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            advance_canopy_shortwave(
                layers_top_to_bottom=(self.layer("same", 1.0), self.layer("same", 1.0)),
                direct_shortwave_w_m2=100.0, diffuse_shortwave_w_m2=20.0,
            )


if __name__ == "__main__":
    unittest.main()
