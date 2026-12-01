import unittest

from experiments.evaluate_signatures import evaluate


class SignatureEvaluationTests(unittest.TestCase):
    def test_all_mechanism_cases_pass(self):
        result = evaluate()
        self.assertTrue(result["all_passed"], result["details"])
        self.assertEqual(result["mechanism_cases"], 12)
        self.assertEqual(result["passed"], 12)
        self.assertEqual(result["failed"], 0)


if __name__ == "__main__":
    unittest.main()
