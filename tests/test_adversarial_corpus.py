import unittest
from experiments.evaluate_adversarial_context import evaluate, load_corpus
class AdversarialCorpusTests(unittest.TestCase):
    def test_corpus_integrity(self):
        rows=load_corpus(); self.assertEqual(len(rows),16)
        self.assertEqual(sum(r["split"]=="train" for r in rows),5)
        self.assertEqual(sum(r["split"]=="test" for r in rows),11)
    def test_policy_reduces_false_resolutions(self):
        r=evaluate(load_corpus())
        self.assertLess(r["candidate"]["false_resolutions"],r["baseline"]["false_resolutions"])
        self.assertEqual(r["candidate"]["false_resolutions"],0)
        self.assertEqual(r["by_split"]["test"]["candidate"]["false_resolutions"],0)
if __name__=="__main__": unittest.main()
