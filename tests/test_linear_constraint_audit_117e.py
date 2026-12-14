import unittest

from nca.linear_constraint_audit import audit_linear_constraints


class LinearConstraintAuditTests(unittest.TestCase):
    def test_positive_rescaling_is_detected_as_duplicate(self):
        report = audit_linear_constraints([[1.0, 2.0], [3.0, 6.0]], [5.0, 15.0])
        self.assertEqual([(p.first_index, p.second_index) for p in report.exact_duplicate_pairs], [(0, 1)])

    def test_weaker_same_direction_row_is_dominated(self):
        report = audit_linear_constraints([[1.0, 0.0], [2.0, 0.0]], [2.0, 2.0])
        self.assertEqual(len(report.dominated_pairs), 1)
        self.assertEqual((report.dominated_pairs[0].first_index,
                          report.dominated_pairs[0].second_index), (0, 1))

    def test_near_parallel_different_bounds_are_not_merged(self):
        report = audit_linear_constraints(
            [[1.0, 0.0], [1.0, 1e-3]], [1.0, 2.0],
            angular_tolerance=1e-8,
        )
        self.assertEqual(report.exact_duplicate_pairs, ())
        self.assertEqual(report.dominated_pairs, ())
        self.assertEqual(len(report.near_parallel_pairs), 1)

    def test_opposite_parallel_rows_are_reported_not_classified(self):
        report = audit_linear_constraints([[1.0, 0.0], [-2.0, 0.0]], [1.0, -1.0])
        self.assertEqual(len(report.opposite_parallel_pairs), 1)

    def test_zero_rows_are_exposed_for_separate_feasibility_handling(self):
        report = audit_linear_constraints([[0.0, 0.0], [1.0, 0.0]], [1.0, 0.0])
        self.assertEqual(report.zero_row_indices, (0,))

    def test_independent_rows_are_not_reported_as_redundant(self):
        report = audit_linear_constraints([[1.0, 0.0], [0.0, 1.0]], [1.0, 1.0])
        self.assertEqual(report.exact_duplicate_pairs, ())
        self.assertEqual(report.dominated_pairs, ())
        self.assertEqual(report.near_parallel_pairs, ())
        self.assertEqual(report.opposite_parallel_pairs, ())

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            audit_linear_constraints([[1.0]], [])
        with self.assertRaises(ValueError):
            audit_linear_constraints([[1.0], [1.0, 2.0]], [1.0, 1.0])
        with self.assertRaises(ValueError):
            audit_linear_constraints([[float("nan")]], [1.0])
        with self.assertRaises(ValueError):
            audit_linear_constraints([[1.0]], [1.0], angular_tolerance=1.0)


if __name__ == "__main__":
    unittest.main()
