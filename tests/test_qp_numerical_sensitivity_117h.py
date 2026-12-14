import math
import unittest

from nca.convex_qp import solve_strictly_convex_qp


class QPNumericalSensitivity117HTests(unittest.TestCase):
    def test_known_feasible_near_dependent_case_solves(self):
        epsilon = 0.2
        result = solve_strictly_convex_qp(
            [[1.0, 0.0], [0.0, 1.0]],
            [[1.0, 0.0], [1.0, epsilon]],
            [1.0, 1.0 + epsilon],
            tolerance=1e-9,
            max_iterations=50000,
        )
        self.assertEqual(result.status, "solved")
        self.assertGreaterEqual(result.solution[0], 1.0 - 1e-7)
        self.assertGreaterEqual(result.solution[0] + epsilon * result.solution[1],
                                1.0 + epsilon - 1e-7)
        self.assertLess(result.kkt_residual, 1e-6)

    def test_positive_row_scaling_preserves_primal_solution(self):
        hessian = [[2.0, 0.0], [0.0, 3.0]]
        constraints = [[1.0, 0.0], [0.0, 1.0]]
        bounds = [1.0, 2.0]
        base = solve_strictly_convex_qp(hessian, constraints, bounds)
        scaled = solve_strictly_convex_qp(
            hessian, [[1000.0, 0.0], [0.0, 0.01]], [1000.0, 0.02]
        )
        self.assertEqual(base.status, "solved")
        self.assertEqual(scaled.status, "solved")
        for left, right in zip(base.solution, scaled.solution):
            self.assertAlmostEqual(left, right, places=8)

    def test_row_scaling_changes_multiplier_units(self):
        base = solve_strictly_convex_qp([[1.0]], [[1.0]], [1.0])
        scaled = solve_strictly_convex_qp([[1.0]], [[10.0]], [10.0])
        self.assertEqual(base.status, "solved")
        self.assertEqual(scaled.status, "solved")
        self.assertAlmostEqual(base.solution[0], scaled.solution[0], places=9)
        self.assertAlmostEqual(base.multipliers[0], 10.0 * scaled.multipliers[0], places=8)

    def test_known_contradiction_is_not_labeled_solved_or_certified(self):
        result = solve_strictly_convex_qp(
            [[1.0, 0.0], [0.0, 1.0]],
            [[1.0, 0.0], [-1.0, 0.0]],
            [1.0, 1.0],
            max_iterations=500,
        )
        self.assertEqual(result.status, "not_converged")
        self.assertNotEqual(result.status, "infeasible")

    def test_near_dependent_sensitivity_report_has_finite_metrics_when_solved(self):
        result = solve_strictly_convex_qp(
            [[1.0, 0.0], [0.0, 1.0]],
            [[1.0, 0.0], [1.0, 0.1]],
            [1.0, 1.1],
            tolerance=1e-8,
            max_iterations=50000,
        )
        self.assertIn(result.status, ("solved", "not_converged"))
        self.assertTrue(math.isfinite(result.energy))
        self.assertTrue(math.isfinite(result.kkt_residual))
        self.assertGreaterEqual(result.iterations, 1)


if __name__ == "__main__":
    unittest.main()
