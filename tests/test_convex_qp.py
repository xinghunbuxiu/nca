import itertools
import math
import unittest

from nca.convex_qp import solve_strictly_convex_qp


def _gaussian_solve(matrix, rhs):
    augmented = [list(row) + [value] for row, value in zip(matrix, rhs)]
    n = len(rhs)
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(augmented[row][col]))
        if abs(augmented[pivot][col]) < 1e-12:
            raise ValueError("singular")
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        scale = augmented[col][col]
        augmented[col] = [value / scale for value in augmented[col]]
        for row in range(n):
            if row == col:
                continue
            factor = augmented[row][col]
            augmented[row] = [
                augmented[row][j] - factor * augmented[col][j]
                for j in range(n + 1)
            ]
    return [augmented[i][-1] for i in range(n)]


def _enumerated_active_set_reference(H, A, b):
    """Independent tiny-problem reference by enumerating active constraints."""
    n, m = len(H), len(A)
    candidates = []
    for count in range(min(n, m) + 1):
        for active in itertools.combinations(range(m), count):
            size = n + count
            kkt = [[0.0] * size for _ in range(size)]
            rhs = [0.0] * size
            for i in range(n):
                for j in range(n):
                    kkt[i][j] = H[i][j]
                for j, constraint_index in enumerate(active):
                    kkt[i][n + j] = -A[constraint_index][i]
            for j, constraint_index in enumerate(active):
                for i in range(n):
                    kkt[n + j][i] = A[constraint_index][i]
                rhs[n + j] = b[constraint_index]
            try:
                solved = _gaussian_solve(kkt, rhs)
            except ValueError:
                continue
            x, multipliers = solved[:n], solved[n:]
            if any(value < -1e-9 for value in multipliers):
                continue
            slacks = [
                sum(A[k][i] * x[i] for i in range(n)) - b[k]
                for k in range(m)
            ]
            if any(value < -1e-9 for value in slacks):
                continue
            energy = 0.5 * sum(
                x[i] * H[i][j] * x[j] for i in range(n) for j in range(n)
            )
            candidates.append((energy, x))
    if not candidates:
        raise AssertionError("reference found no feasible KKT active set")
    return min(candidates, key=lambda item: item[0])


class ConvexQPTests(unittest.TestCase):
    def test_unconstrained_minimum_is_zero(self):
        result = solve_strictly_convex_qp([[2.0, 0.0], [0.0, 3.0]], [], [])
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.solution, (0.0, 0.0))
        self.assertEqual(result.energy, 0.0)

    def test_one_dimensional_lower_bound(self):
        result = solve_strictly_convex_qp([[1.0]], [[1.0]], [1.0])
        self.assertEqual(result.status, "solved")
        self.assertAlmostEqual(result.solution[0], 1.0, places=9)
        self.assertAlmostEqual(result.multipliers[0], 1.0, places=9)
        self.assertAlmostEqual(result.energy, 0.5, places=9)

    def test_coupled_hessian_matches_analytic_solution(self):
        result = solve_strictly_convex_qp(
            [[2.0, -1.0], [-1.0, 2.0]], [[1.0, 0.0]], [1.0]
        )
        self.assertEqual(result.status, "solved")
        self.assertAlmostEqual(result.solution[0], 1.0, places=8)
        self.assertAlmostEqual(result.solution[1], 0.5, places=8)
        self.assertAlmostEqual(result.multipliers[0], 1.5, places=8)

    def test_small_problem_matches_independent_active_set_enumeration(self):
        H = [[3.0, 0.4], [0.4, 2.0]]
        A = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0], [-1.0, 0.0]]
        b = [0.8, 0.7, 1.9, -1.0]
        expected_energy, expected_x = _enumerated_active_set_reference(H, A, b)
        result = solve_strictly_convex_qp(H, A, b, tolerance=1e-11)
        self.assertEqual(result.status, "solved")
        self.assertAlmostEqual(result.energy, expected_energy, places=8)
        for actual, expected in zip(result.solution, expected_x):
            self.assertAlmostEqual(actual, expected, places=8)

    def test_contradictory_constraints_are_not_misreported_as_solved(self):
        result = solve_strictly_convex_qp(
            [[1.0]], [[1.0], [-1.0]], [1.0, 1.0], max_iterations=100
        )
        self.assertEqual(result.status, "not_converged")

    def test_impossible_zero_row_is_certified_infeasible(self):
        result = solve_strictly_convex_qp([[1.0]], [[0.0]], [0.1])
        self.assertEqual(result.status, "infeasible")

    def test_already_satisfied_zero_row_is_ignored(self):
        result = solve_strictly_convex_qp([[1.0]], [[0.0]], [-0.1])
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.solution, (0.0,))
        self.assertAlmostEqual(result.slacks[0], 0.1, places=12)

    def test_invalid_hessian_is_rejected(self):
        with self.assertRaises(ValueError):
            solve_strictly_convex_qp([[1.0, 2.0], [2.0, 1.0]], [], [])

    def test_invalid_dimensions_and_non_finite_values_are_rejected(self):
        with self.assertRaises(ValueError):
            solve_strictly_convex_qp([[1.0]], [[1.0, 2.0]], [1.0])
        with self.assertRaises(ValueError):
            solve_strictly_convex_qp([[1.0]], [[1.0]], [math.inf])


if __name__ == "__main__":
    unittest.main()
