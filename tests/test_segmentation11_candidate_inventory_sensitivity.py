import unittest
from experiments.segmentation11_candidate_inventory_sensitivity import run_inventory_sensitivity


class Segmentation11CandidateInventorySensitivityTests(unittest.TestCase):
    def test_cases_cover_single_matched_and_imbalanced_inventories(self):
        result=run_inventory_sensitivity()
        self.assertEqual(len(result["cases"]),5)
        self.assertFalse(result["expected_spans_passed_to_enumerator"])

    def test_matched_length_partial_candidates_remain_competing(self):
        result=run_inventory_sensitivity()
        row=next(x for x in result["cases"] if x["id"]=="partial-span-matched-length")
        self.assertEqual(set(row["expected_span_candidates"]),{"青石桥","青松桥","青云桥"})

    def test_length_imbalance_exposes_coverage_threshold(self):
        result=run_inventory_sensitivity()
        row=next(x for x in result["cases"] if x["id"]=="low-coverage-length-imbalanced")
        self.assertEqual(row["expected_span_candidates"],["青石桥"])
        self.assertEqual(row["candidate_lengths"],[3,4,4])

    def test_all_hypotheses_are_retained_without_selection(self):
        result=run_inventory_sensitivity()
        self.assertEqual(result["selection"],"NONE_ALL_HYPOTHESES_RETAINED")
        self.assertTrue(all(x["all_hypotheses_retained"] for x in result["cases"]))


if __name__=="__main__":
    unittest.main()
