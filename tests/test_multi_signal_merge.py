import unittest

from experiments.evaluate_multi_signal_merge import (
    POLICIES, SCENARIOS, evaluate_case,
)


class MultiSignalMergeTests(unittest.TestCase):
    def test_protocol_has_explicit_controls(self):
        self.assertEqual(len(SCENARIOS), 4)
        self.assertEqual(len(POLICIES), 6)

    def test_case_reports_independent_signal_diagnostics(self):
        result = evaluate_case(21, "elongated_single_concept")
        self.assertIn("candidate_diagnostics", result)
        for candidate in result["candidate_diagnostics"]:
            self.assertEqual(set(candidate["signals"]), {"bridge", "stability", "feature_robustness"})

    def test_all_policies_are_scored(self):
        result = evaluate_case(21, "nearby_distinct_concepts")
        self.assertEqual(set(result["policies"]), set(POLICIES))
        self.assertIn("false_positive_pairs", result["policies"]["all_signals_conservative"]["metrics"])

    def test_case_evaluation_is_deterministic(self):
        first = evaluate_case(22, "overlapping_distinct_concepts")
        second = evaluate_case(22, "overlapping_distinct_concepts")
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
