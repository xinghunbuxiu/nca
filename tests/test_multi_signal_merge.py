import unittest

from experiments.evaluate_multi_signal_merge import (
    POLICIES, SCENARIOS, evaluate_case, run_experiment,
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

    def test_full_experiment(self):
        result = run_experiment()
        self.assertTrue(result["passed"], result["assertions"])
        self.assertEqual(len(result["cases"]), 32)


if __name__ == "__main__":
    unittest.main()
