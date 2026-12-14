"""Cross-check the Jacobi SVD against an independent Decimal 2x2 Gram oracle.

The oracle is test-only. It deliberately forms A^T A (or A A^T) in
high-precision Decimal arithmetic for small, moderately conditioned matrices;
it is not a production numerical method.
"""
import unittest
from decimal import Decimal, localcontext

from nca.matrix_rank_audit_117f import audit_matrix_rank


def _decimal_two_column_spectrum(matrix):
    rows = [[Decimal(str(value)) for value in row] for row in matrix]
    m, n = len(rows), len(rows[0])
    if m < n:
        rows = [list(column) for column in zip(*rows)]
        m, n = len(rows), len(rows[0])
    if n != 2:
        raise ValueError("reference oracle supports exactly two columns after orientation")
    g00 = sum((row[0] * row[0] for row in rows), Decimal(0))
    g01 = sum((row[0] * row[1] for row in rows), Decimal(0))
    g11 = sum((row[1] * row[1] for row in rows), Decimal(0))
    trace = g00 + g11
    discriminant = (g00 - g11) ** 2 + Decimal(4) * g01 * g01
    root = discriminant.sqrt()
    eigenvalues = ((trace + root) / 2, (trace - root) / 2)
    return tuple(sorted((max(value, Decimal(0)).sqrt() for value in eigenvalues), reverse=True))


class MatrixRankReference117GTests(unittest.TestCase):
    def _compare(self, matrix, relative_places=10):
        with localcontext() as context:
            context.prec = 80
            expected = _decimal_two_column_spectrum(matrix)
        actual = audit_matrix_rank(matrix)
        self.assertTrue(actual.converged)
        for got, want in zip(actual.singular_values, expected):
            want_float = float(want)
            scale = max(abs(want_float), 1.0)
            self.assertLessEqual(abs(got - want_float) / scale, 10 ** (-relative_places))

    def test_square_nontrivial_matrix(self):
        self._compare([[1.25, -2.5], [3.75, 0.125]])

    def test_tall_rectangular_matrix(self):
        self._compare([[1.0, 2.0], [-3.0, 0.5], [0.25, 4.0]])

    def test_wide_rectangular_matrix(self):
        self._compare([[1.0, 2.0, -1.0], [3.0, 0.5, 4.0]])

    def test_near_rank_deficient_diagonal(self):
        self._compare([[1.0, 0.0], [0.0, 1e-9]], relative_places=8)

    def test_near_dependent_columns(self):
        self._compare([[1.0, 1.0], [1.0, 1.000001], [2.0, 2.000001]], relative_places=7)


if __name__ == "__main__":
    unittest.main()
