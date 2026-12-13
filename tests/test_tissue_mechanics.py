import unittest

from nca.embodied_world import PerceivedObject
from nca.tissue_mechanics import SurfaceTissueMechanics, TissueMechanicalParameters


class SurfaceTissueMechanicsTests(unittest.TestCase):
    def make_perception(self, *, contact=True, strain=1.0, location=(1.0, 0.0)):
        return PerceivedObject(
            observation_id="perception",
            sequence=1,
            features=(),
            position=(0.0, 0.0),
            contact=contact,
            mechanical_strain=strain,
            body_surface_location=location if contact else None,
        )

    def test_step_load_has_delayed_internal_response(self):
        tissue = SurfaceTissueMechanics(TissueMechanicalParameters(response_rate=0.5))
        frame = tissue.update((1.0,) + (0.0,) * 7)
        self.assertAlmostEqual(frame.internal_sector_strains[0], 0.5)
        frame = tissue.update((1.0,) + (0.0,) * 7)
        self.assertAlmostEqual(frame.internal_sector_strains[0], 0.75)

    def test_unloading_produces_gradual_recovery(self):
        tissue = SurfaceTissueMechanics(TissueMechanicalParameters(response_rate=0.5))
        tissue.update((1.0,) + (0.0,) * 7)
        frame = tissue.update((0.0,) * 8)
        self.assertAlmostEqual(frame.internal_sector_strains[0], 0.25)
        frame = tissue.update((0.0,) * 8)
        self.assertAlmostEqual(frame.internal_sector_strains[0], 0.125)

    def test_sectors_keep_independent_internal_states(self):
        tissue = SurfaceTissueMechanics(TissueMechanicalParameters(response_rate=1.0))
        frame = tissue.update((0.2, 0.8) + (0.0,) * 6)
        self.assertEqual(frame.internal_sector_strains[:2], (0.2, 0.8))

    def test_perception_filter_does_not_add_hidden_fields(self):
        tissue = SurfaceTissueMechanics()
        original = self.make_perception()
        filtered, frame = tissue.filter_perceptions((original,))
        self.assertEqual(filtered[0].mechanical_strain, 0.5)
        self.assertEqual(filtered[0].observation_id, original.observation_id)
        self.assertEqual(frame.external_sector_strains[0], 1.0)
        self.assertFalse(hasattr(filtered[0], "object_id"))

    def test_release_is_processed_when_contact_disappears(self):
        tissue = SurfaceTissueMechanics(TissueMechanicalParameters(response_rate=0.5))
        tissue.filter_perceptions((self.make_perception(),))
        filtered, frame = tissue.filter_perceptions(())
        self.assertAlmostEqual(frame.internal_sector_strains[0], 0.25)
        self.assertEqual(filtered, ())

    def test_rejects_invalid_values_and_sector_counts(self):
        tissue = SurfaceTissueMechanics()
        with self.assertRaises(ValueError):
            tissue.update((0.1, 0.2))
        with self.assertRaises(ValueError):
            tissue.update((float("nan"),) + (0.0,) * 7)
        with self.assertRaises(ValueError):
            TissueMechanicalParameters(response_rate=0.0)

    def test_reset_clears_state_and_tick(self):
        tissue = SurfaceTissueMechanics()
        tissue.update((1.0,) + (0.0,) * 7)
        tissue.reset()
        frame = tissue.update((0.0,) * 8)
        self.assertEqual(frame.tick, 0)
        self.assertEqual(frame.internal_sector_strains, (0.0,) * 8)


if __name__ == "__main__":
    unittest.main()
