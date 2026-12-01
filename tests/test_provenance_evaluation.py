import unittest
from experiments.evaluate_provenance import evaluate
class ProvenanceEvaluationTests(unittest.TestCase):
    def test_all_adversarial_provenance_cases_pass(self):
        result=evaluate()
        self.assertEqual(result["cases"],12)
        self.assertEqual(result["failed"],0)
        self.assertTrue(result["all_passed"])
    def test_revocation_does_not_rewrite_historical_integrity(self):
        result=evaluate()
        rows={x["case"]:x for x in result["details"]}
        self.assertEqual(rows["revoked_historical"]["actual"],"VALID_PRE_REVOCATION")
        self.assertFalse(rows["revoked_historical"]["trusted_now"])
        self.assertEqual(rows["post_revocation"]["actual"],"KEY_REVOKED")
if __name__=="__main__": unittest.main()
