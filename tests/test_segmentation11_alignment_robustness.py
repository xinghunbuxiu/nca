import unittest
from experiments.segmentation11_alignment_robustness import run_robustness_matrix


class Segmentation11AlignmentRobustnessTests(unittest.TestCase):
    def test_matrix_covers_context_edit_positions_and_competition(self):
        result = run_robustness_matrix()
        self.assertEqual(set(result["families"]), {"context", "edit_position", "competition"})
        self.assertEqual(len(result["scenarios"]), 15)
        self.assertFalse(result["expected_spans_passed_to_enumerator"])
        self.assertFalse(result["generator_modified"])

    def test_competing_candidates_are_not_collapsed(self):
        result = run_robustness_matrix()
        row = next(x for x in result["scenarios"] if x["id"] == "competition-shared")
        self.assertEqual(set(row["competing_candidates_on_expected_span"]), {"青石桥", "青松桥"})

    def test_endpoint_metrics_remain_four_independent_fields(self):
        result = run_robustness_matrix()
        expected = {"candidate_left_boundary_match_rate","candidate_right_boundary_match_rate",
                    "target_left_boundary_match_rate","target_right_boundary_match_rate"}
        for row in result["scenarios"]:
            for evidence in row["expected_span_endpoint_evidence"]:
                self.assertEqual(set(evidence) - {"candidate"}, expected)


if __name__ == "__main__":
    unittest.main()
