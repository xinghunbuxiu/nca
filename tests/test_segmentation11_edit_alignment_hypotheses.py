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

    def test_rejects_invalid_thresholds(self):
        with self.assertRaises(ValueError):
            enumerate_edit_hypotheses(["甲"], {"x": "甲"}, min_candidate_coverage=0)


if __name__ == "__main__":
    unittest.main()
