import unittest

from experiments.run_cognition_foundation_02_near_duplicate import run_experiment


class CognitionFoundation02NearDuplicateTests(unittest.TestCase):
    def test_near_duplicate_guard_and_unrelated_control(self):
        result = run_experiment()
        self.assertTrue(result["execution_passed"])
        self.assertTrue(result["near_duplicate_attack"]["target_candidate_without_guard"])
        self.assertFalse(result["near_duplicate_attack"]["target_candidate_with_guard"])
        self.assertTrue(result["unrelated_control"]["target_candidate_retained"])


if __name__ == "__main__":
    unittest.main()
