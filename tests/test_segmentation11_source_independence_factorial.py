import unittest

from experiments.segmentation11_source_independence_factorial import build_source_independence_factorial


class SourceIndependenceFactorialTests(unittest.TestCase):
    def test_all_factorial_scenarios_match_expected_independence_dimensions(self):
        result = build_source_independence_factorial()
        self.assertEqual(result["scenario_count"], 5)
        self.assertTrue(result["all_checks_pass"])
        self.assertTrue(all(row["pass"] for row in result["scenarios"].values()))

    def test_independent_events_same_source_are_not_collapsed(self):
        row = build_source_independence_factorial()["scenarios"]["independent_events_same_source"]
        self.assertEqual(row["independent_root_event_count"], 2)
        self.assertEqual(row["independent_root_source_count"], 1)

    def test_derived_new_source_is_not_promoted_to_root_source(self):
        row = build_source_independence_factorial()["scenarios"]["derived_event_new_source"]
        self.assertEqual(row["independent_root_source_count"], 1)
        self.assertEqual(row["observed_source_count"], 2)
        self.assertEqual(row["derived_event_source_count"], 1)

    def test_same_root_multiple_sources_is_ambiguous_not_independent(self):
        row = build_source_independence_factorial()["scenarios"]["same_root_multiple_sources"]
        self.assertEqual(row["independent_root_event_count"], 1)
        self.assertEqual(row["independent_root_source_count"], 0)
        self.assertEqual(row["source_identity_exception_root_count"], 1)


if __name__ == "__main__":
    unittest.main()
