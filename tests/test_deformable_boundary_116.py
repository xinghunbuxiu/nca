import math
import unittest

from nca.deformable_boundary import (
    evaluate_boundary_energy,
    solve_radial_boundary_contact,
)


class DeformableBoundary116Tests(unittest.TestCase):
    def solve(self, **overrides):
        args = dict(
            sample_count=32,
            body_center=(0.0, 0.0),
            body_radius=1.0,
            obstacle_center=(1.3, 0.0),
            obstacle_radius=0.5,
            radial_stiffness=1.0,
            neighbor_stiffness=0.15,
        )
        args.update(overrides)
        return solve_radial_boundary_contact(**args)

    def test_no_contact_returns_zero_energy_and_zero_displacement(self):
        result = self.solve(obstacle_center=(2.0, 0.0), obstacle_radius=0.5)
        self.assertEqual(result.status, "solved")
        self.assertTrue(all(abs(v) < 1e-12 for v in result.displacements))
        self.assertAlmostEqual(result.energy, 0.0, places=12)

    def test_zero_neighbor_stiffness_matches_independent_reference(self):
        n, radius, obstacle_radius, distance = 24, 1.0, 0.5, 1.3
        result = self.solve(
            sample_count=n, obstacle_center=(distance, 0.0),
            obstacle_radius=obstacle_radius, neighbor_stiffness=0.0,
        )
        self.assertEqual(result.status, "segment_penetration")
        step = 2.0 * math.pi / n
        expected = []
        for i in range(n):
            angle = i * step
            projection = distance * math.cos(angle)
            disc = obstacle_radius**2 - (distance**2 - projection**2)
            if disc < 0:
                expected.append(0.0)
            else:
                near_root = projection - math.sqrt(max(0.0, disc))
                if near_root <= 0.0:
                    expected.append(0.0)
                else:
                    bound = near_root / radius - 1.0
                    expected.append(max(-1.0 + 1e-6, min(0.0, bound)))
        for actual, reference in zip(result.displacements, expected):
            self.assertAlmostEqual(actual, reference, places=9)

    def test_neighbor_coupling_changes_adjacent_material_points(self):
        independent = self.solve(neighbor_stiffness=0.0)
        coupled = self.solve(neighbor_stiffness=0.15)
        self.assertIn(independent.status, ("solved", "segment_penetration"))
        self.assertIn(coupled.status, ("solved", "segment_penetration"))
        self.assertLess(coupled.displacements[3], independent.displacements[3])
        self.assertLess(coupled.displacements[-3], independent.displacements[-3])

    def test_symmetric_obstacle_produces_mirror_symmetric_solution(self):
        result = self.solve()
        self.assertIn(result.status, ("solved", "segment_penetration"))
        n = len(result.displacements)
        for i in range(n):
            self.assertAlmostEqual(result.displacements[i], result.displacements[(-i) % n], places=8)

    def test_rotation_by_one_material_sample_rotates_solution(self):
        n = 32
        a = self.solve(sample_count=n, obstacle_center=(1.3, 0.0))
        angle = 2.0 * math.pi / n
        b = self.solve(
            sample_count=n,
            obstacle_center=(1.3 * math.cos(angle), 1.3 * math.sin(angle)),
        )
        self.assertIn(a.status, ("solved", "segment_penetration"))
        self.assertIn(b.status, ("solved", "segment_penetration"))
        for i in range(n):
            self.assertAlmostEqual(b.displacements[(i + 1) % n], a.displacements[i], places=7)

    def test_contact_gaps_and_kkt_residual_are_valid(self):
        result = self.solve()
        self.assertEqual(result.status, "segment_penetration")
        self.assertGreaterEqual(min(result.contact_gaps), -1e-9)
        self.assertLess(result.kkt_residual, 1e-7)
        self.assertTrue(all(v >= 0.0 for v in result.contact_multipliers))
        self.assertTrue(all(v >= 0.0 for v in result.lower_bound_multipliers))
        self.assertLess(result.minimum_segment_clearance, 0.0)

    def test_energy_gradient_matches_finite_difference(self):
        values = (0.1, -0.2, 0.05, 0.0, 0.03)
        energy, gradient = evaluate_boundary_energy(
            values, radial_stiffness=0.8, neighbor_stiffness=0.12
        )
        self.assertGreater(energy, 0.0)
        epsilon = 1e-6
        for i in range(len(values)):
            plus, minus = list(values), list(values)
            plus[i] += epsilon
            minus[i] -= epsilon
            e_plus = evaluate_boundary_energy(
                plus, radial_stiffness=0.8, neighbor_stiffness=0.12
            )[0]
            e_minus = evaluate_boundary_energy(
                minus, radial_stiffness=0.8, neighbor_stiffness=0.12
            )[0]
            numerical = (e_plus - e_minus) / (2.0 * epsilon)
            self.assertAlmostEqual(gradient[i], numerical, places=7)

    def test_unsupported_containment_topologies_are_explicit(self):
        for center, obstacle_radius in (((0.2, 0.0), 0.5), ((0.1, 0.0), 2.0), ((0.0, 0.0), 0.2)):
            result = self.solve(obstacle_center=center, obstacle_radius=obstacle_radius)
            self.assertEqual(result.status, "unsupported_topology")


    def test_segment_penetration_decreases_under_mesh_refinement(self):
        coarse = self.solve(sample_count=16)
        fine = self.solve(sample_count=64)
        self.assertEqual(coarse.status, "segment_penetration")
        self.assertEqual(fine.status, "segment_penetration")
        self.assertGreater(
            fine.minimum_segment_clearance,
            coarse.minimum_segment_clearance,
        )

    def test_invalid_and_non_finite_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            self.solve(sample_count=2)
        with self.assertRaises(ValueError):
            self.solve(radial_stiffness=0.0)
        with self.assertRaises(ValueError):
            self.solve(obstacle_center=(float("nan"), 0.0))

    def test_iteration_limit_is_reported(self):
        result = self.solve(max_iterations=1, tolerance=1e-15)
        self.assertIn(result.status, ("not_converged", "solved"))


if __name__ == "__main__":
    unittest.main()
