import unittest

from nca.convex_qp import solve_strictly_convex_qp


class QPCoupledRowScaling117JTests(unittest.TestCase):
    H = [[2.0, 0.8], [0.8, 1.5]]
    A = [[1.0, 0.0], [1.0, 1.0]]
    B = [1.0, 2.0]
    X_STAR = (1.0, 1.0)
    LAMBDA_STAR = (0.5, 2.3)

    def _scaled_problem(self, scales):
        return (
            [[scales[i] * value for value in self.A[i]] for i in range(2)],
            [scales[i] * self.B[i] for i in range(2)],
        )

    def test_reference_problem_solves_with_coupled_hessian_and_active_rows(self):
        result = solve_strictly_convex_qp(self.H, self.A, self.B, tolerance=1e-10)
        self.assertEqual(result.status, "solved")
        for actual, expected in zip(result.solution, self.X_STAR):
            self.assertAlmostEqual(actual, expected, places=7)
        for actual, expected in zip(result.multipliers, self.LAMBDA_STAR):
            self.assertAlmostEqual(actual, expected, places=7)

    def test_moderate_and_extreme_positive_scaling_preserves_original_kkt(self):
        for scales in ((1e-3, 1e3), (1e3, 1e-3), (0.1, 10.0), (10.0, 0.1)):
            scaled_a, scaled_b = self._scaled_problem(scales)
            result = solve_strictly_convex_qp(
                self.H, scaled_a, scaled_b, tolerance=1e-10, max_iterations=100000
            )
            self.assertEqual(result.status, "solved", msg=f"scales={scales}: {result.message}")
            for actual, expected in zip(result.solution, self.X_STAR):
                self.assertAlmostEqual(actual, expected, places=6)
            mapped = [scales[i] * result.multipliers[i] for i in range(2)]
            for actual, expected in zip(mapped, self.LAMBDA_STAR):
                self.assertAlmostEqual(actual, expected, places=5)
            slacks = [
                sum(self.A[i][j] * result.solution[j] for j in range(2)) - self.B[i]
                for i in range(2)
            ]
            stationarity = [
                sum(self.H[i][j] * result.solution[j] for j in range(2))
                - sum(mapped[k] * self.A[k][i] for k in range(2))
                for i in range(2)
            ]
            self.assertGreaterEqual(min(slacks), -1e-7)
            self.assertLess(max(abs(v) for v in stationarity), 1e-6)
            self.assertLess(max(abs(mapped[i] * slacks[i]) for i in range(2)), 1e-6)

    def test_extreme_row_scaling_reproduces_premature_scaled_unit_stop(self):
        scales = (1e6, 1.0)
        scaled_a, scaled_b = self._scaled_problem(scales)
        result = solve_strictly_convex_qp(
            self.H, scaled_a, scaled_b, tolerance=1e-10, max_iterations=100000
        )
        self.assertEqual(result.status, "solved")
        mapped = [scales[i] * result.multipliers[i] for i in range(2)]
        slacks = [
            sum(self.A[i][j] * result.solution[j] for j in range(2)) - self.B[i]
            for i in range(2)
        ]
        original_complementarity = max(
            abs(mapped[i] * slacks[i]) for i in range(2)
        )
        solution_error = max(
            abs(result.solution[i] - self.X_STAR[i]) for i in range(2)
        )
        # This deliberately records the current defect: a scaled-unit stop
        # can report solved while the original-unit KKT error exceeds tol.
        self.assertGreater(original_complementarity, 1e-7)
        self.assertGreater(solution_error, 1e-6)

    def test_known_reference_is_stationary_and_strictly_feasible_boundary(self):
        gradient = [
            sum(self.H[i][j] * self.X_STAR[j] for j in range(2))
            for i in range(2)
        ]
        dual_gradient = [
            sum(self.LAMBDA_STAR[k] * self.A[k][i] for k in range(2))
            for i in range(2)
        ]
        for actual, expected in zip(gradient, dual_gradient):
            self.assertAlmostEqual(actual, expected, places=12)
        for i in range(2):
            self.assertAlmostEqual(
                sum(self.A[i][j] * self.X_STAR[j] for j in range(2)),
                self.B[i], places=12
            )


if __name__ == "__main__":
    unittest.main()
