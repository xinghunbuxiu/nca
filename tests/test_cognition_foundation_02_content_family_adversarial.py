import unittest

from experiments.run_cognition_foundation_02_content_family_adversarial import run_experiment


class CognitionFoundation02ContentFamilyAdversarialTests(unittest.TestCase):
    def test_false_merge_paraphrase_miss_and_transitive_chain_are_reproduced(self):
        result = run_experiment()
        self.assertTrue(result["execution_passed"])
        self.assertEqual(result["shared_template_false_merge"]["family_count"], 1)
        self.assertEqual(result["low_overlap_paraphrase_miss"]["family_count"], 2)
        self.assertEqual(result["transitive_chain"]["family_count"], 1)


if __name__ == "__main__":
    unittest.main()
