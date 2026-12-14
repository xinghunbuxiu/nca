import math
import unittest

from nca.circle_boundary_overlap_profile import sample_circle_boundary_overlap


class CircleBoundaryOverlapProfile114Tests(unittest.TestCase):
    def test_no_contact_returns_zero_profile(self):
        profile = sample_circle_boundary_overlap(
            body_center=(0, 0), body_radius=1,
            object_center=(3, 0), object_radius=1,
            sample_count=64,
        )
        self.assertEqual(profile.maximum_overlap_depth, 0.0)
        self.assertEqual(profile.contact_sample_count, 0)
        self.assertEqual(profile.overlap_depths, (0.0,) * 64)

    def test_aligned_partial_overlap_has_expected_peak_depth(self):
        profile = sample_circle_boundary_overlap(
            body_center=(0, 0), body_radius=1,
            object_center=(1.5, 0), object_radius=0.75,
            sample_count=128,
        )
        self.assertAlmostEqual(profile.overlap_depths[0], 0.25, places=12)
        self.assertEqual(profile.maximum_overlap_depth, profile.overlap_depths[0])
        self.assertGreater(profile.contact_sample_count, 0)
        self.assertLess(profile.contact_sample_count, 128)

    def test_external_tangency_has_no_positive_depth(self):
        profile = sample_circle_boundary_overlap(
            body_center=(0, 0), body_radius=1,
            object_center=(2, 0), object_radius=1,
            sample_count=64,
        )
        self.assertEqual(profile.maximum_overlap_depth, 0.0)

    def test_full_circumference_containment_is_uniform(self):
        profile = sample_circle_boundary_overlap(
            body_center=(0, 0), body_radius=1,
            object_center=(0, 0), object_radius=1.5,
            sample_count=32,
        )
        self.assertTrue(all(math.isclose(v, 0.5, abs_tol=1e-12)
                            for v in profile.overlap_depths))
        self.assertEqual(profile.contact_sample_count, 32)

    def test_body_rotation_preserves_local_profile(self):
        base = sample_circle_boundary_overlap(
            body_center=(0, 0), body_radius=1,
            object_center=(1.4, 0.2), object_radius=0.8,
            sample_count=96,
        )
        angle = 0.73
        rotated_object = (
            1.4 * math.cos(angle) - 0.2 * math.sin(angle),
            1.4 * math.sin(angle) + 0.2 * math.cos(angle),
        )
        rotated = sample_circle_boundary_overlap(
            body_center=(0, 0), body_radius=1,
            object_center=rotated_object, object_radius=0.8,
            sample_count=96, body_rotation=angle,
        )
        for a, b in zip(base.overlap_depths, rotated.overlap_depths):
            self.assertAlmostEqual(a, b, places=12)

    def test_translation_does_not_change_profile(self):
        base = sample_circle_boundary_overlap(
            body_center=(0, 0), body_radius=1,
            object_center=(1.4, 0.2), object_radius=0.8,
            sample_count=96,
        )
        shifted = sample_circle_boundary_overlap(
            body_center=(5, -3), body_radius=1,
            object_center=(6.4, -2.8), object_radius=0.8,
            sample_count=96,
        )
        for original, translated in zip(base.overlap_depths, shifted.overlap_depths):
            self.assertAlmostEqual(original, translated, places=12)

    def test_material_coordinates_are_evenly_spaced_and_periodic(self):
        profile = sample_circle_boundary_overlap(
            body_center=(0, 0), body_radius=2,
            object_center=(1, 0), object_radius=2,
            sample_count=16,
        )
        spacing = 4 * math.pi / 16
        for i in range(1, 16):
            self.assertAlmostEqual(
                profile.material_coordinates[i] - profile.material_coordinates[i - 1],
                spacing, places=12,
            )
        self.assertAlmostEqual(profile.material_coordinates[-1] + spacing, 4 * math.pi)

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            sample_circle_boundary_overlap(
                body_center=(0, 0), body_radius=1,
                object_center=(1, 0), object_radius=1, sample_count=2,
            )
        with self.assertRaises(ValueError):
            sample_circle_boundary_overlap(
                body_center=(0, 0), body_radius=0,
                object_center=(1, 0), object_radius=1,
            )
        with self.assertRaises(ValueError):
            sample_circle_boundary_overlap(
                body_center=(0, 0), body_radius=1,
                object_center=(1, 0), object_radius=float("nan"),
            )


if __name__ == "__main__":
    unittest.main()
