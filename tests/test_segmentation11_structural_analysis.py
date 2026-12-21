import unittest

from experiments.segmentation11_generator_adapter import run_common_input_diagnostic
from experiments.segmentation11_structural_analysis import summarize_structural_strata


class Segmentation11StructuralStrataTests(unittest.TestCase):
    def setUp(self):
        training = {
            "tr-1": "我看山海风来到海边",
            "tr-2": "听说山海风吹过山谷",
            "tr-3": "远处山海风记录远方",
            "tr-4": "山海与海风形成山海风景",
        }
        targets = {
            "short-empty": "龘龘龘",
            "short-hit": "山海风",
            "medium": "山海风铃来到远方并记录海风",
            "long": "山海风来到远方并记录海风，听说山海风吹过山谷，也看见山海风景",
        }
        self.diagnostic = run_common_input_diagnostic(training, targets)

    def test_length_status_cross_tab_conserves_targets(self):
        result = summarize_structural_strata(self.diagnostic)
        status = result["target_length_by_inventory_status"]
        self.assertEqual(sum(sum(row.values()) for row in status.values()), 4)
        self.assertEqual(result["target_count"], 4)

    def test_method_geometry_conserves_target_counts(self):
        result = summarize_structural_strata(self.diagnostic)
        for method in result["method_geometry_by_target_length"].values():
            self.assertEqual(sum(row["target_count"] for row in method.values()), 4)
            for row in method.values():
                self.assertLessEqual(row["targets_with_proposals"], row["target_count"])
                self.assertEqual(row["overlapping_pairs"], row["nested_pairs"] + row["crossing_pairs"])

    def test_difference_shares_sum_to_one_when_differences_exist(self):
        result = summarize_structural_strata(self.diagnostic)
        rows = list(result["inventory_difference_by_target_length"].values())
        total = sum(row["symmetric_difference_span_count"] for row in rows)
        if total:
            self.assertAlmostEqual(sum(row["share_of_all_symmetric_difference_spans"] for row in rows), 1.0)

    def test_empty_difference_has_undefined_share_and_no_quality_claim(self):
        diagnostic = run_common_input_diagnostic(
            {"a": "完全不同", "b": "完全不同", "c": "完全不同"}, {"x": "龘龘"}
        )
        result = summarize_structural_strata(diagnostic)
        shares = [row["share_of_all_symmetric_difference_spans"] for row in result["inventory_difference_by_target_length"].values()]
        self.assertTrue(all(value is None for value in shares))
        self.assertFalse(result["linguistic_correctness_established"])
        self.assertFalse(result["method_superiority_established"])

    def test_rejects_incomplete_per_target_profiles(self):
        diagnostic = dict(self.diagnostic)
        diagnostic["comparison"] = dict(diagnostic["comparison"])
        diagnostic["comparison"]["per_target_span_diagnostics"] = {}
        with self.assertRaisesRegex(ValueError, "exactly cover"):
            summarize_structural_strata(diagnostic)


if __name__ == "__main__":
    unittest.main()
