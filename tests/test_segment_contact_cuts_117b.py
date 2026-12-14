import math
import unittest

from nca.segment_contact_cuts import generate_segment_contact_cut


class SegmentContactCutTests(unittest.TestCase):
    def test_cut_coefficients_reconstruct_the_supporting_projection(self):
        values = [0.0, -0.1] + [0.0] * 14
        cut = generate_segment_contact_cut(
            values, segment_index=0, interpolation=0.5,
            body_center=(0.0, 0.0), body_radius=1.0,
            obstacle_center=(1.3, 0.0), obstacle_radius=0.5,
        )
        self.assertIsNotNone(cut)
        projected = sum(a * x for a, x in zip(cut.coefficients, values))
        self.assertAlmostEqual(
            projected - cut.lower_bound,
            cut.current_distance - cut.required_distance,
            places=12,
        )
        self.assertLess(cut.current_distance, cut.required_distance)

    def test_generated_cut_excludes_the_current_penetrating_state(self):
        values = [0.0] * 16
        cut = generate_segment_contact_cut(
            values, segment_index=0, interpolation=0.5,
            body_center=(0.0, 0.0), body_radius=1.0,
            obstacle_center=(1.3, 0.0), obstacle_radius=0.5,
        )
        self.assertIsNotNone(cut)
        slack = sum(a * x for a, x in zip(cut.coefficients, values)) - cut.lower_bound
        self.assertLess(slack, 0.0)

    def test_half_space_satisfaction_guarantees_clearance_at_fixed_point(self):
        values = [0.0] * 12
        cut = generate_segment_contact_cut(
            values, segment_index=0, interpolation=0.4,
            body_center=(0.0, 0.0), body_radius=1.0,
            obstacle_center=(1.25, 0.0), obstacle_radius=0.45,
            safety_gap=0.02,
        )
        self.assertIsNotNone(cut)
        candidate = [0.0] * 12
        candidate[0] = -0.5
        candidate[1] = -0.5
        lhs = sum(a * x for a, x in zip(cut.coefficients, candidate))
        self.assertGreaterEqual(lhs + 1e-12, cut.lower_bound)
        t, i, n = cut.interpolation, cut.segment_index, len(candidate)
        j = (i + 1) % n
        ai, aj = 2 * math.pi * i / n, 2 * math.pi * j / n
        point = (
            (1-t) * (1+candidate[i]) * math.cos(ai) + t * (1+candidate[j]) * math.cos(aj),
            (1-t) * (1+candidate[i]) * math.sin(ai) + t * (1+candidate[j]) * math.sin(aj),
        )
        relative = (point[0] - 1.25, point[1])
        normal_projection = cut.normal[0] * relative[0] + cut.normal[1] * relative[1]
        distance = math.hypot(*relative)
        self.assertGreaterEqual(normal_projection + 1e-12, cut.required_distance)
        self.assertGreaterEqual(distance + 1e-12, cut.required_distance)

    def test_safe_current_interpolation_does_not_create_a_cut(self):
        cut = generate_segment_contact_cut(
            [0.0] * 8, segment_index=0, interpolation=0.5,
            body_center=(0.0, 0.0), body_radius=1.0,
            obstacle_center=(4.0, 0.0), obstacle_radius=0.5,
        )
        self.assertIsNone(cut)

    def test_normal_is_undefined_at_obstacle_center(self):
        with self.assertRaisesRegex(ValueError, "normal is undefined"):
            generate_segment_contact_cut(
                [0.0] * 8, segment_index=0, interpolation=0.5,
                body_center=(0.0, 0.0), body_radius=1.0,
                obstacle_center=((1.0 + math.cos(math.pi/4)) / 2.0, math.sin(math.pi/4) / 2.0),
                obstacle_radius=0.5,
            )

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            generate_segment_contact_cut(
                [0.0, 0.0], segment_index=0, interpolation=0.5,
                body_center=(0.0, 0.0), body_radius=1.0,
                obstacle_center=(1.0, 0.0), obstacle_radius=0.5,
            )
        with self.assertRaises(ValueError):
            generate_segment_contact_cut(
                [0.0] * 8, segment_index=8, interpolation=0.5,
                body_center=(0.0, 0.0), body_radius=1.0,
                obstacle_center=(1.0, 0.0), obstacle_radius=0.5,
            )


if __name__ == "__main__":
    unittest.main()
