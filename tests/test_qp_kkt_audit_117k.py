import unittest

from nca.qp_kkt_audit import audit_qp_kkt
from nca.convex_qp import solve_strictly_convex_qp


class QPKKTAudit117KTests(unittest.TestCase):
    H = [[2.0, 0.8], [0.8, 1.5]]
    A = [[1.0, 0.0], [1.0, 1.0]]
    B = [1.0, 2.0]
    X = (1.0, 1.0)
    LAM = (0.5, 2.3)

    def _scaled(self, scales):
        a = [[scales[i] * v for v in self.A[i]] for i in range(2)]
        b = [scales[i] * self.B[i] for i in range(2)]
        return a, b

    def test_exact_kkt_reference_has_zero_residual(self):
        audit = audit_qp_kkt(self.H, self.A, self.B, self.X, self.LAM)
        self.assertLess(audit.max_normalized_residual, 1e-14)

    def test_all_normalized_components_are_invariant_under_positive_row_scaling(self):
        reference = audit_qp_kkt(self.H, self.A, self.B, self.X, self.LAM)
        for scales in (
            (1e-6, 1.0), (1e-3, 1.0), (1e3, 1.0), (1e6, 1.0),
            (1.0, 1e-6), (1.0, 1e3), (1.0, 1e6),
            (1e-3, 1e3), (1e3, 1e-3),
        ):
            a, b = self._scaled(scales)
            scaled_lam = [self.LAM[i] / scales[i] for i in range(2)]
            audit = audit_qp_kkt(self.H, a, b, self.X, scaled_lam)
            for name in (
                "primal_feasibility", "dual_feasibility",
                "stationarity", "complementarity", "max_normalized_residual",
            ):
                self.assertAlmostEqual(getattr(audit, name), getattr(reference, name), places=14)

    def test_audit_detects_solver_false_success_in_original_and_scaled_units(self):
        scales = (1e6, 1.0)
        a, b = self._scaled(scales)
        result = solve_strictly_convex_qp(
            self.H, a, b, tolerance=1e-10, max_iterations=100000
        )
        self.assertEqual(result.status, "solved")
        original_lam = [scales[i] * result.multipliers[i] for i in range(2)]
        original = audit_qp_kkt(self.H, self.A, self.B, result.solution, original_lam)
        scaled = audit_qp_kkt(self.H, a, b, result.solution, result.multipliers)
        self.assertGreater(original.max_normalized_residual, 1e-7)
        self.assertAlmostEqual(
            original.max_normalized_residual, scaled.max_normalized_residual, places=12
        )

    def test_audit_rejects_invalid_dimensions_and_nonfinite_values(self):
        with self.assertRaises(ValueError):
            audit_qp_kkt([[1.0]], [[1.0, 2.0]], [1.0], [0.0], [1.0])
        with self.assertRaises(ValueError):
            audit_qp_kkt([[1.0]], [[1.0]], [1.0], [0.0], [])
        with self.assertRaises(ValueError):
            audit_qp_kkt([[1.0]], [[1.0]], [1.0], [float("nan")], [1.0])


if __name__ == "__main__":
    unittest.main()
