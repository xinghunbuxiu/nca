import math
import unittest

from nca.radial_boundary_separation import analyze_radial_boundary


class RadialBoundarySeparationTests(unittest.TestCase):
    def test_clear_boundary_reports_all_segments_without_cut(self):
        report = analyze_radial_boundary(
            [0.0] * 16, body_center=(0.0, 0.0), body_radius=1.0,
            obstacle_center=(3.0, 0.0), obstacle_radius=0.25,
        )
        self.assertEqual(len(report.segments), 16)
        self.assertEqual(report.status, "no_penetration")
        self.assertEqual(report.penetrating_segment_indices, ())
        self.assertIsNone(report.worst_segment_index)
        self.assertIsNone(report.suggested_cut)

    def test_multiple_penetrations_and_worst_segment_selection(self):
        report = analyze_radial_boundary(
            [0.0] * 16, body_center=(0.0, 0.0), body_radius=1.0,
            obstacle_center=(1.25, 0.0), obstacle_radius=0.45,
        )
        self.assertGreaterEqual(len(report.penetrating_segment_indices), 2)
        self.assertEqual(report.status, "cut_suggested")
        selected = report.segments[report.worst_segment_index]
        self.assertAlmostEqual(report.minimum_clearance, selected.clearance.clearance)
        self.assertEqual(report.suggested_cut.segment_index, report.worst_segment_index)
        self.assertEqual(report.suggested_cut.interpolation, selected.clearance.interpolation)
        self.assertLess(report.minimum_clearance, 0.0)

    def test_cut_normal_points_from_obstacle_toward_closest_boundary_point(self):
        report = analyze_radial_boundary(
            [0.0] * 16, body_center=(0.0, 0.0), body_radius=1.0,
            obstacle_center=(1.25, 0.0), obstacle_radius=0.45,
        )
        cut = report.suggested_cut
        point = report.segments[cut.segment_index].clearance.closest_point
        vx, vy = point[0] - 1.25, point[1]
        norm = math.hypot(vx, vy)
        self.assertAlmostEqual(cut.normal[0], vx / norm)
        self.assertAlmostEqual(cut.normal[1], vy / norm)

    def test_exact_nearest_point_parameter_is_forwarded(self):
        report = analyze_radial_boundary(
            [0.0] * 16, body_center=(0.0, 0.0), body_radius=1.0,
            obstacle_center=(1.25, 0.0), obstacle_radius=0.45,
        )
        self.assertIsNotNone(report.suggested_cut)
        selected = report.segments[report.worst_segment_index]
        self.assertGreaterEqual(selected.clearance.interpolation, 0.0)
        self.assertLessEqual(selected.clearance.interpolation, 1.0)
        self.assertEqual(report.suggested_cut.interpolation, selected.clearance.interpolation)

    def test_repeated_invocation_is_deterministic(self):
        args = dict(body_center=(0.0, 0.0), body_radius=1.0,
                    obstacle_center=(1.25, 0.0), obstacle_radius=0.45)
        first = analyze_radial_boundary([0.0] * 16, **args)
        second = analyze_radial_boundary([0.0] * 16, **args)
        self.assertEqual(first.worst_segment_index, second.worst_segment_index)
        self.assertEqual(first.penetrating_segment_indices, second.penetrating_segment_indices)
        self.assertEqual(first.suggested_cut, second.suggested_cut)

    def test_invalid_inputs_are_rejected(self):
        base = dict(body_center=(0.0, 0.0), body_radius=1.0,
                    obstacle_center=(1.0, 0.0), obstacle_radius=0.5)
        with self.assertRaises(ValueError):
            analyze_radial_boundary([0.0, 0.0], **base)
        with self.assertRaises(ValueError):
            analyze_radial_boundary([0.0] * 8, **{**base, "body_radius": 0.0})
        with self.assertRaises(ValueError):
            analyze_radial_boundary([0.0] * 8, **{**base, "safety_gap": -0.1})
        bad = [0.0] * 8
        bad[0] = -1.0
        with self.assertRaises(ValueError):
            analyze_radial_boundary(bad, **base)


if __name__ == "__main__":
    unittest.main()
