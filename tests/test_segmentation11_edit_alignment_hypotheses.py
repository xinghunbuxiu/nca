import unittest

from experiments.segmentation11_edit_alignment_hypotheses import enumerate_edit_hypotheses


class Segmentation11EditAlignmentTests(unittest.TestCase):
    def test_emits_insert_substitute_and_delete_hypotheses(self):
        result = enumerate_edit_hypotheses(
            ["青石桥"],
            {
                "insert": "青石新桥",
                "substitute": "青石梁",
                "delete": "青桥",
            },
        )
        targets = result["targets"]
        self.assertTrue(any(row["target_surface"] == "青石新桥" for row in targets["insert"]["hypotheses"]))
        self.assertTrue(any(row["target_surface"] == "青石梁" for row in targets["substitute"]["hypotheses"]))
        self.assertTrue(any(row["target_surface"] == "青桥" for row in targets["delete"]["hypotheses"]))

    def test_preserves_competing_candidates_and_alignments(self):
        result = enumerate_edit_hypotheses(
            ["青石桥", "云舟"],
            {"ambiguous": "青桥云舟"},
        )
        hypotheses = result["targets"]["ambiguous"]["hypotheses"]
        self.assertTrue(any(row["candidate"] == "青石桥" and row["target_surface"] == "青桥" for row in hypotheses))
        self.assertTrue(any(row["candidate"] == "云舟" and row["target_surface"] == "云舟" for row in hypotheses))
        self.assertTrue(all("optimal_alignments" in row for row in hypotheses))

    def test_reports_ambiguous_shared_subsequence_instead_of_resolving_it(self):
        result = enumerate_edit_hypotheses(
            ["青石桥", "青松桥"],
            {"ambiguous": "青桥"},
        )
        hypotheses = result["targets"]["ambiguous"]["hypotheses"]
        matching = {row["candidate"] for row in hypotheses if row["target_surface"] == "青桥"}
        self.assertEqual(matching, {"青石桥", "青松桥"})

    def test_exact_surface_is_also_a_hypothesis(self):
        result = enumerate_edit_hypotheses(["云舟"], {"exact": "新云舟旧"})
        rows = result["targets"]["exact"]["hypotheses"]
        self.assertTrue(any(row["target_surface"] == "云舟" and row["start"] == 1 for row in rows))

    def test_retains_tied_alignments_for_repeated_symbols(self):
        result = enumerate_edit_hypotheses(
            ["aa"],
            {"single": "a"},
            min_candidate_coverage=0.5,
            min_target_coverage=1.0,
            max_length_delta=1,
        )
        rows = [
            row for row in result["targets"]["single"]["hypotheses"]
            if row["target_surface"] == "a"
        ]
        self.assertTrue(rows)
        self.assertEqual(rows[0]["optimal_alignment_count"], 2)
        self.assertEqual(
            rows[0]["optimal_alignments"],
            [[[0, 0]], [[1, 0]]],
        )

    def test_similarity_order_is_non_destructive_and_ties_share_rank(self):
        result = enumerate_edit_hypotheses(
            ["aa"],
            {"target": "aaa"},
            min_candidate_coverage=1.0,
            min_target_coverage=1.0,
            max_length_delta=1,
        )
        rows = result["targets"]["target"]["hypotheses"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows), result["targets"]["target"]["hypothesis_count"])
        self.assertEqual(
            {(row["start"], row["end"]) for row in rows},
            {(0, 2), (1, 3)},
        )
        self.assertEqual({row["inspection_rank"] for row in rows}, {1})
        self.assertTrue(all(row["normalized_lcs_similarity"] == 1.0 for row in rows))

    def test_short_exact_subspan_can_outrank_full_substitution_span(self):
        result = enumerate_edit_hypotheses(
            ["青石桥"],
            {"substitute": "青石梁"},
        )
        rows = result["targets"]["substitute"]["hypotheses"]
        full_span = next(
            row for row in rows
            if row["start"] == 0 and row["end"] == 3
        )
        exact_shared_subspan = next(
            row for row in rows
            if row["start"] == 0 and row["end"] == 2
        )
        self.assertEqual(full_span["target_surface"], "青石梁")
        self.assertEqual(exact_shared_subspan["target_surface"], "青石")
        self.assertEqual(exact_shared_subspan["inspection_rank"], 1)
        self.assertEqual(full_span["inspection_rank"], 2)
        # This is a known ranking limitation, not a desired boundary decision.
        self.assertEqual(full_span["normalized_lcs_similarity"], 2 / 3)
        self.assertEqual(exact_shared_subspan["normalized_lcs_similarity"], 0.8)

    def test_endpoint_support_is_reported_as_four_independent_signals(self):
        result = enumerate_edit_hypotheses(
            ["青石桥"],
            {"substitute": "青石梁"},
        )
        rows = result["targets"]["substitute"]["hypotheses"]
        full_span = next(
            row for row in rows
            if row["start"] == 0 and row["end"] == 3
        )
        short_exact_span = next(
            row for row in rows
            if row["start"] == 0 and row["end"] == 2
        )
        self.assertEqual(full_span["candidate_left_boundary_match_rate"], 1.0)
        self.assertEqual(full_span["candidate_right_boundary_match_rate"], 0.0)
        self.assertEqual(full_span["target_left_boundary_match_rate"], 1.0)
        self.assertEqual(full_span["target_right_boundary_match_rate"], 0.0)
        self.assertEqual(short_exact_span["candidate_left_boundary_match_rate"], 1.0)
        self.assertEqual(short_exact_span["candidate_right_boundary_match_rate"], 0.0)
        self.assertEqual(short_exact_span["target_left_boundary_match_rate"], 1.0)
        self.assertEqual(short_exact_span["target_right_boundary_match_rate"], 1.0)
        self.assertNotIn("combined_boundary_score", full_span)

    def test_rejects_invalid_thresholds(self):
        with self.assertRaises(ValueError):
            enumerate_edit_hypotheses(["甲"], {"x": "甲"}, min_candidate_coverage=0)


if __name__ == "__main__":
    unittest.main()
