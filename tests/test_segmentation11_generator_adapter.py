import unittest

from experiments.segmentation11_generator_adapter import (
    run_common_input_diagnostic,
)


class Segmentation11GeneratorAdapterTests(unittest.TestCase):
    def setUp(self):
        self.training = {
            "tr-1": "我看山海风来到海边",
            "tr-2": "听说山海风吹过山谷",
            "tr-3": "远处山海风记录远方",
            "tr-4": "山海与海风形成山海风景",
        }
        self.targets = {
            "te-1": "山海风铃来到远方",
            "te-2": "海风吹过山海风",
        }

    def test_methods_share_exact_input_manifest(self):
        result = run_common_input_diagnostic(self.training, self.targets)
        self.assertTrue(result["comparison"]["same_exact_input_manifest"])
        self.assertEqual(
            result["methods"][0]["input_manifest_sha256"],
            result["methods"][1]["input_manifest_sha256"],
        )

    def test_methods_are_distinct_and_outputs_are_reproducible(self):
        first = run_common_input_diagnostic(self.training, self.targets)
        second = run_common_input_diagnostic(self.training, self.targets)
        self.assertNotEqual(
            first["methods"][0]["method_name"],
            first["methods"][1]["method_name"],
        )
        self.assertEqual(
            [row["output_sha256"] for row in first["methods"]],
            [row["output_sha256"] for row in second["methods"]],
        )

    def test_every_candidate_is_an_exact_target_substring(self):
        result = run_common_input_diagnostic(self.training, self.targets)
        for method in result["methods"]:
            for oid, spans in method["outputs"].items():
                for row in spans:
                    self.assertEqual(
                        self.targets[oid][row["start"]:row["end"]],
                        row["surface"],
                    )

    def test_method_b_preserves_overlapping_hypotheses(self):
        result = run_common_input_diagnostic(
            self.training, {"te-overlap": "山海风铃"},
            b_min_occurrences=2,
            b_min_distinct_observations=2,
            b_min_left_context_diversity=1,
            b_min_right_context_diversity=1,
        )
        spans = {
            (row["start"], row["end"])
            for row in result["methods"][1]["outputs"]["te-overlap"]
        }
        self.assertTrue(
            any(
                a[0] <= b[0] < b[1] <= a[1] or
                b[0] <= a[0] < a[1] <= b[1]
                for a in spans for b in spans if a != b
            )
        )

    def test_candidate_spans_exclude_punctuation_and_whitespace(self):
        training = {
            "tr-1": "巴黎位于法国。",
            "tr-2": "柏林位于德国。",
            "tr-3": "爱因斯坦出生于德国。",
            "tr-4": "巴黎位于法国。",
        }
        targets = {"te-1": "巴黎不是德国。", "te-2": "有人说巴黎位于法国。"}
        result = run_common_input_diagnostic(training, targets)
        for method in result["methods"]:
            self.assertIn("candidate_character_policy", method["config"])
            for spans in method["outputs"].values():
                for span in spans:
                    self.assertTrue(span["surface"])
                    self.assertFalse(any(char.isspace() for char in span["surface"]))
                    self.assertFalse(any(char in "，。！？；：、,.!?;:" for char in span["surface"]))

    def test_training_and_target_ids_must_be_disjoint(self):
        with self.assertRaisesRegex(ValueError, "disjoint"):
            run_common_input_diagnostic(
                {"same": "山海风"}, {"same": "山海风铃"}
            )

    def test_gold_data_is_not_an_input(self):
        result = run_common_input_diagnostic(self.training, self.targets)
        self.assertFalse(result["gold_labels_used"])
        self.assertFalse(result["panel_ready"])


    def test_comparison_reports_span_overlap_and_abstentions(self):
        result = run_common_input_diagnostic(self.training, self.targets)
        diagnostics = result["comparison"]["per_target_span_diagnostics"]
        self.assertEqual(set(diagnostics), set(self.targets))
        for row in diagnostics.values():
            self.assertGreaterEqual(row["exact_shared_span_count"], 0)
            self.assertGreaterEqual(row["method_a_only_span_count"], 0)
            self.assertGreaterEqual(row["method_b_only_span_count"], 0)
            self.assertGreaterEqual(row["exact_span_jaccard"], 0.0)
            self.assertLessEqual(row["exact_span_jaccard"], 1.0)
            self.assertGreaterEqual(row["method_b_overlapping_span_pair_count"], 0)
            for method_key in ("method_a_span_relations", "method_b_span_relations"):
                relations = row[method_key]
                self.assertEqual(
                    relations["overlapping_pairs"],
                    relations["nested_pairs"] + relations["crossing_pairs"],
                )
                self.assertGreaterEqual(relations["nested_pairs"], 0)
                self.assertGreaterEqual(relations["crossing_pairs"], 0)
            self.assertEqual(
                row["method_b_overlapping_span_pair_count"],
                row["method_b_span_relations"]["overlapping_pairs"],
            )


    def test_span_stratification_conserves_targets_and_candidates(self):
        result = run_common_input_diagnostic(self.training, self.targets)
        stratification = result["comparison"]["span_stratification"]
        for method_key, method in (("method_a", result["methods"][0]), ("method_b", result["methods"][1])):
            summary = stratification[method_key]
            expected_spans = sum(len(rows) for rows in method["outputs"].values())
            self.assertEqual(summary["target_count"], len(self.targets))
            self.assertEqual(summary["span_count"], expected_spans)
            self.assertEqual(summary["no_proposal_target_count"], sum(not rows for rows in method["outputs"].values()))
            self.assertEqual(sum(row["target_count"] for row in summary["target_length"].values()), len(self.targets))
            for dimension in ("span_length", "relative_start_position", "relative_end_position"):
                self.assertEqual(
                    sum(row["span_count"] for row in summary[dimension].values()),
                    expected_spans,
                )
            self.assertEqual(
                sum(row["span_count"] for row in summary["target_length"].values()),
                expected_spans,
            )

    def test_relative_position_quartiles_are_bounded_and_deterministic(self):
        result = run_common_input_diagnostic(self.training, self.targets)
        first = result["comparison"]["span_stratification"]
        second = run_common_input_diagnostic(self.training, self.targets)["comparison"]["span_stratification"]
        self.assertEqual(first, second)
        for method in first.values():
            self.assertEqual(
                set(method["relative_start_position"]),
                {"Q1", "Q2", "Q3", "Q4"},
            )
            self.assertEqual(
                set(method["relative_end_position"]),
                {"Q1", "Q2", "Q3", "Q4"},
            )


    def test_per_target_profile_marks_empty_empty_as_undefined_jaccard(self):
        result = run_common_input_diagnostic(
            self.training, {"te-empty": "龘龘龘"}
        )
        row = result["comparison"]["per_target_span_diagnostics"]["te-empty"]
        self.assertEqual(row["inventory_comparison_status"], "BOTH_NO_PROPOSAL")
        self.assertIsNone(row["exact_span_jaccard"])
        self.assertEqual(row["symmetric_difference_span_count"], 0)
        self.assertEqual(row["method_a_spans_per_100_code_points"], 0.0)
        self.assertEqual(row["method_b_spans_per_100_code_points"], 0.0)

    def test_per_target_profiles_report_density_and_geometry_deltas(self):
        result = run_common_input_diagnostic(self.training, self.targets)
        diagnostics = result["comparison"]["per_target_span_diagnostics"]
        for target_id, row in diagnostics.items():
            length = len(self.targets[target_id])
            self.assertEqual(row["target_length_code_points"], length)
            self.assertAlmostEqual(
                row["method_a_spans_per_100_code_points"],
                row["method_a_span_count"] * 100 / length,
            )
            self.assertAlmostEqual(
                row["method_b_spans_per_100_code_points"],
                row["method_b_span_count"] * 100 / length,
            )
            self.assertEqual(
                row["overlapping_pair_delta_b_minus_a"],
                row["method_b_span_relations"]["overlapping_pairs"]
                - row["method_a_span_relations"]["overlapping_pairs"],
            )
            self.assertEqual(
                row["nested_pair_delta_b_minus_a"],
                row["method_b_span_relations"]["nested_pairs"]
                - row["method_a_span_relations"]["nested_pairs"],
            )
            self.assertEqual(
                row["crossing_pair_delta_b_minus_a"],
                row["method_b_span_relations"]["crossing_pairs"]
                - row["method_a_span_relations"]["crossing_pairs"],
            )

    def test_structural_difference_targets_are_deterministically_ordered(self):
        first = run_common_input_diagnostic(self.training, self.targets)
        second = run_common_input_diagnostic(self.training, self.targets)
        rows = first["comparison"]["structural_difference_targets"]
        self.assertEqual(rows, second["comparison"]["structural_difference_targets"])
        expected = sorted(
            rows,
            key=lambda row: (-row["symmetric_difference_span_count"], row["target_id"]),
        )
        self.assertEqual(rows, expected)
        self.assertEqual({row["target_id"] for row in rows}, set(self.targets))

    def test_no_proposal_is_an_explicit_empty_inventory(self):
        result = run_common_input_diagnostic(
            self.training, {"te-unmatched": "龘龘龘"}
        )
        for method in result["methods"]:
            self.assertIn("te-unmatched", method["outputs"])
            self.assertEqual(method["outputs"]["te-unmatched"], [])
        diagnostic = result["comparison"]["per_target_span_diagnostics"]["te-unmatched"]
        self.assertTrue(diagnostic["method_a_no_proposal"])
        self.assertTrue(diagnostic["method_b_no_proposal"])
        self.assertEqual(diagnostic["method_a_span_count"], 0)
        self.assertEqual(diagnostic["method_b_span_count"], 0)

if __name__ == "__main__":
    unittest.main()
