import unittest

from experiments.evaluate_lineage import evaluate


class LineageEvaluationTests(unittest.TestCase):
    def test_authored_lineage_cases(self):
        result = evaluate()
        self.assertEqual(result["passed"], result["case_count"])
        self.assertEqual(result["independence_proven_cases"], 0)
        self.assertGreater(result["naive_publisher_overcount_cases"], 0)


if __name__ == "__main__":
    unittest.main()
