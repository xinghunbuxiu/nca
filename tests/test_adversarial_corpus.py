import unittest
from experiments.evaluate_adversarial_context import evaluate, load_corpus
class AdversarialCorpusTests(unittest.TestCase):
    def test_corpus_integrity(self):
        rows=load_corpus(); self.assertEqual(len(rows),16)
        self.assertEqual(sum(r["split"]=="train" for r in rows),4)
        self.assertEqual(sum(r["split"]=="test" for r in rows),12)
    def test_policy_reduces_false_resolutions(self):
        r=evaluate(load_corpus())
        self.assertLess(r["candidate"]["false_resolutions"],r["baseline"]["false_resolutions"])
        self.assertEqual(r["candidate"]["false_resolutions"],0)
        self.assertEqual(r["by_split"]["test"]["candidate"]["false_resolutions"],0)
        self.assertEqual(r["baseline"]["false_resolutions"],7)
        self.assertEqual(r["candidate"]["correct"],16)
        self.assertEqual(r["by_split"]["test"]["candidate"]["correct"],12)
if __name__=="__main__": unittest.main()
