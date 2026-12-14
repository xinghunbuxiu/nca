import math
import unittest
from nca.matrix_rank_audit_117f import audit_matrix_rank


class MatrixRankAuditTests(unittest.TestCase):
    def test_rectangular_full_rank(self):
        r = audit_matrix_rank([[1, 0, 0], [0, 2, 0]])
        self.assertEqual((r.rows, r.columns, r.numerical_rank), (2, 3, 2))
        self.assertAlmostEqual(r.condition_number, 2.0)

    def test_rank_deficient_duplicate_rows(self):
        r = audit_matrix_rank([[1, 2], [2, 4]])
        self.assertEqual(r.numerical_rank, 1)
        self.assertTrue(math.isinf(r.condition_number))

    def test_rank_depends_on_tolerance(self):
        a = [[1.0, 0.0], [0.0, 1e-9]]
        self.assertEqual(audit_matrix_rank(a, relative_tolerance=1e-8).numerical_rank, 1)
        self.assertEqual(audit_matrix_rank(a, relative_tolerance=1e-12).numerical_rank, 2)

    def test_row_scale_changes_spectrum(self):
        a = audit_matrix_rank([[1, 0], [0, 1]])
        b = audit_matrix_rank([[100, 0], [0, 1]])
        self.assertNotEqual(a.singular_values, b.singular_values)
        self.assertAlmostEqual(b.condition_number, 100.0)

    def test_uniform_scale_and_orthogonal_transform(self):
        a = audit_matrix_rank([[1, 2], [3, 4], [2, -1]])
        b = audit_matrix_rank([[10, 20], [30, 40], [20, -10]])
        c = audit_matrix_rank([[2, -1], [4, -3], [-1, -2]])
        self.assertEqual(a.numerical_rank, b.numerical_rank)
        self.assertAlmostEqual(a.condition_number, b.condition_number)
        for x, y in zip(a.singular_values, b.singular_values):
            self.assertAlmostEqual(10*x, y)
        for x, y in zip(a.singular_values, c.singular_values):
            self.assertAlmostEqual(x, y, places=12)

    def test_zero_and_empty(self):
        z = audit_matrix_rank([[0, 0], [0, 0]])
        e = audit_matrix_rank([])
        self.assertEqual(z.numerical_rank, 0)
        self.assertTrue(math.isinf(z.condition_number))
        self.assertEqual((e.rows, e.columns, e.numerical_rank, e.condition_number), (0, 0, 0, 1.0))

    def test_invalid_inputs(self):
        for a in ([[1, 2], [3]], [[1], [2, 3]], [[float("nan")]]):
            with self.assertRaises(ValueError):
                audit_matrix_rank(a)
        with self.assertRaises(ValueError):
            audit_matrix_rank([[1]], relative_tolerance=-1)
        with self.assertRaises(ValueError):
            audit_matrix_rank([[1]], max_sweeps=0)

    def test_iteration_state_is_reported(self):
        r = audit_matrix_rank([[1, 1], [1, 1.0001]], max_sweeps=1)
        self.assertGreaterEqual(r.sweeps, 1)
        self.assertIsInstance(r.converged, bool)


if __name__ == "__main__":
    unittest.main()
