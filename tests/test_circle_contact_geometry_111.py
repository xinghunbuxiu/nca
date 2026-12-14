import math
import unittest

from nca.circle_contact_geometry import circle_surface_contact_patch


class CircleContactGeometry111Tests(unittest.TestCase):
    def patch(self, *, d=0.6, body_radius=0.5, object_radius=0.2,
              body_center=(0.0, 0.0), object_center=None, body_rotation=0.0):
        if object_center is None:
            object_center = (body_center[0] + d, body_center[1])
        return circle_surface_contact_patch(
            body_center=body_center,
            body_radius=body_radius,
            object_center=object_center,
            object_radius=object_radius,
            body_rotation=body_rotation,
        )

    def test_partial_overlap_produces_finite_arc_not_single_point(self):
        result = self.patch()
        self.assertIsNotNone(result)
        self.assertFalse(result.covers_entire_surface)
        self.assertGreater(result.half_angle, 0.0)
        self.assertGreater(result.arc_length, 0.0)
        self.assertLess(result.arc_length, 2.0 * math.pi * 0.5)
        self.assertIsNotNone(result.boundary_endpoints_world)
        for point in result.boundary_endpoints_world:
            self.assertAlmostEqual(math.dist((0.0, 0.0), point), 0.5)

    def test_external_tangency_is_zero_length_boundary_contact(self):
        result = self.patch(d=0.7)
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result.half_angle, 0.0)
        self.assertAlmostEqual(result.arc_length, 0.0)

    def test_object_inside_body_without_reaching_boundary_has_no_surface_patch(self):
        self.assertIsNone(self.patch(d=0.1, body_radius=0.5, object_radius=0.2))

    def test_object_covering_entire_body_surface_has_full_circle_patch(self):
        result = self.patch(d=0.1, body_radius=0.5, object_radius=0.7)
        self.assertIsNotNone(result)
        self.assertTrue(result.covers_entire_surface)
        self.assertIsNone(result.center_angle_local)
        self.assertAlmostEqual(result.arc_length, 2.0 * math.pi * 0.5)

    def test_concentric_object_does_not_receive_fabricated_contact_direction(self):
        self.assertIsNone(self.patch(d=0.0, body_radius=0.5, object_radius=0.2))
        result = self.patch(d=0.0, body_radius=0.5, object_radius=0.8)
        self.assertTrue(result.covers_entire_surface)
        self.assertIsNone(result.center_angle_local)

    def test_translation_and_joint_rotation_preserve_local_material_patch(self):
        angle, rotation = 0.8, 1.1
        body_center = (3.0, -2.0)
        local_vector = (0.6 * math.cos(angle), 0.6 * math.sin(angle))
        c, s = math.cos(rotation), math.sin(rotation)
        world_vector = (c * local_vector[0] - s * local_vector[1],
                        s * local_vector[0] + c * local_vector[1])
        object_center = (body_center[0] + world_vector[0],
                         body_center[1] + world_vector[1])
        result = circle_surface_contact_patch(
            body_center=body_center, body_radius=0.5,
            object_center=object_center, object_radius=0.2,
            body_rotation=rotation,
        )
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result.center_angle_local, angle, places=12)
        baseline = self.patch()
        self.assertAlmostEqual(result.half_angle, baseline.half_angle, places=12)
        self.assertAlmostEqual(result.arc_length, baseline.arc_length, places=12)

    def test_contact_patch_wraps_across_zero_angle(self):
        angle = math.radians(2.0)
        object_center = (0.6 * math.cos(angle), 0.6 * math.sin(angle))
        result = circle_surface_contact_patch(
            body_center=(0.0, 0.0), body_radius=0.5,
            object_center=object_center, object_radius=0.2,
        )
        self.assertIsNotNone(result)
        self.assertGreater(result.start_coordinate, result.end_coordinate)

    def test_invalid_geometry_is_rejected(self):
        with self.assertRaises(ValueError):
            circle_surface_contact_patch(
                body_center=(0.0, 0.0), body_radius=0.0,
                object_center=(0.5, 0.0), object_radius=0.2,
            )
        with self.assertRaises(ValueError):
            circle_surface_contact_patch(
                body_center=(0.0, 0.0), body_radius=0.5,
                object_center=(float("nan"), 0.0), object_radius=0.2,
            )


if __name__ == "__main__":
    unittest.main()
