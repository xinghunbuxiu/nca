import math
import unittest

from nca.segment_circle_clearance import segment_circle_clearance


class SegmentCircleClearanceTests(unittest.TestCase):
    def test_interior_projection_and_penetration(self):
        result = segment_circle_clearance(
            (-1.0, 0.0), (1.0, 0.0), (0.0, 0.2), 0.25
        )
        self.assertAlmostEqual(result.interpolation, 0.5)
        self.assertAlmostEqual(result.closest_point[0], 0.0)
        self.assertAlmostEqual(result.closest_point[1], 0.0)
        self.assertAlmostEqual(result.distance, 0.2)
        self.assertAlmostEqual(result.clearance, -0.05)

    def test_nearest_point_clamps_to_start_endpoint(self):
        result = segment_circle_clearance(
            (0.0, 0.0), (1.0, 0.0), (-2.0, 1.0), 0.5
        )
        self.assertEqual(result.interpolation, 0.0)
        self.assertEqual(result.closest_point, (0.0, 0.0))
        self.assertAlmostEqual(result.distance, math.sqrt(5.0))

    def test_nearest_point_clamps_to_end_endpoint(self):
        result = segment_circle_clearance(
            (0.0, 0.0), (1.0, 0.0), (3.0, 1.0), 0.5
        )
        self.assertEqual(result.interpolation, 1.0)
        self.assertEqual(result.closest_point, (1.0, 0.0))

    def test_zero_length_segment_is_a_point(self):
        result = segment_circle_clearance(
            (1.0, 2.0), (1.0, 2.0), (4.0, 6.0), 5.0
        )
        self.assertEqual(result.interpolation, 0.0)
        self.assertEqual(result.closest_point, (1.0, 2.0))
        self.assertAlmostEqual(result.distance, 5.0)
        self.assertAlmostEqual(result.clearance, 0.0)

    def test_tangent_and_clear_cases(self):
        tangent = segment_circle_clearance(
            (-1.0, 1.0), (1.0, 1.0), (0.0, 0.0), 1.0
        )
        clear = segment_circle_clearance(
            (-1.0, 2.0), (1.0, 2.0), (0.0, 0.0), 1.0
        )
        self.assertAlmostEqual(tangent.clearance, 0.0)
        self.assertGreater(clear.clearance, 0.0)

    def test_translation_and_rotation_invariance(self):
        original = segment_circle_clearance(
            (-1.0, 0.0), (1.0, 0.0), (0.1, 0.2), 0.3
        )
        angle = 0.73
        c, s = math.cos(angle), math.sin(angle)

        def transform(point):
            x, y = point
            return (4.0 + c*x - s*y, -3.0 + s*x + c*y)

        moved = segment_circle_clearance(
            transform((-1.0, 0.0)), transform((1.0, 0.0)),
            transform((0.1, 0.2)), 0.3
        )
        self.assertAlmostEqual(original.interpolation, moved.interpolation, places=12)
        self.assertAlmostEqual(original.distance, moved.distance, places=12)
        self.assertAlmostEqual(original.clearance, moved.clearance, places=12)

    def test_invalid_geometry_is_rejected(self):
        for radius in (0.0, -1.0, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                segment_circle_clearance((0, 0), (1, 0), (0, 1), radius)
        with self.assertRaises(ValueError):
            segment_circle_clearance((0, 0, 0), (1, 0), (0, 1), 1.0)
        with self.assertRaises(ValueError):
            segment_circle_clearance((0, 0), (1, 0), (0, float("nan")), 1.0)


if __name__ == "__main__":
    unittest.main()
