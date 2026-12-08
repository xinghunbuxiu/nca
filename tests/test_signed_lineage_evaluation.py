import unittest
from experiments.evaluate_signed_lineage import evaluate
class SignedLineageEvaluationTests(unittest.TestCase):
    def test_adversarial_summary(self):
        result = evaluate()
        self.assertTrue(all(result["summary"].values()))
        self.assertEqual(len(result["cases"]), 3)
if __name__ == "__main__": unittest.main()
