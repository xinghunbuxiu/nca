import unittest

from nca.convex_qp import solve_strictly_convex_qp


class QPRowScalingAudit117ITests(unittest.TestCase):
    def test_moderate_positive_row_scaling_preserves_primal_and_mapped_dual(self):
        hessian = [[2.0, 0.0], [0.0, 3.0]]
        constraints = [[1.0, 0.0], [0.0, 1.0]]
        bounds = [1.0, 2.0]
        scales = [0.1, 10.0]
        base = solve_strictly_convex_qp(hessian, constraints, bounds)
        scaled = solve_strictly_convex_qp(
            hessian,
            [[scales[i] * value for value in constraints[i]] for i in range(2)],
            [scales[i] * bounds[i] for i in range(2)],
        )
        self.assertEqual(base.status, "solved")
        self.assertEqual(scaled.status, "solved")
        for actual, expected in zip(scaled.solution, base.solution):
            self.assertAlmostEqual(actual, expected, places=8)
        mapped = [scales[i] * scaled.multipliers[i] for i in range(2)]
        for actual, expected in zip(mapped, base.multipliers):
            self.assertAlmostEqual(actual, expected, places=7)

    def test_original_unit_kkt_metrics_are_recomputed_after_scaling(self):
        hessian = [[2.0, 0.0], [0.0, 3.0]]
        constraints = [[1.0, 0.0], [0.0, 1.0]]
        bounds = [1.0, 2.0]
        scales = [0.1, 10.0]
        result = solve_strictly_convex_qp(
            hessian,
            [[scales[i] * value for value in constraints[i]] for i in range(2)],
            [scales[i] * bounds[i] for i in range(2)],
        )
        mapped = [scales[i] * result.multipliers[i] for i in range(2)]
        slacks = [
            sum(constraints[i][j] * result.solution[j] for j in range(2)) - bounds[i]
            for i in range(2)
        ]
        stationarity = [
            sum(hessian[i][j] * result.solution[j] for j in range(2))
            - sum(mapped[k] * constraints[k][i] for k in range(2))
            for i in range(2)
        ]
        self.assertLess(max(abs(value) for value in stationarity), 1e-7)
        self.assertGreaterEqual(min(slacks), -1e-8)
        self.assertLess(max(abs(mapped[i] * slacks[i]) for i in range(2)), 1e-7)


if __name__ == "__main__":
    unittest.main()
