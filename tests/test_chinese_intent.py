import unittest
from experiments.evaluate_chinese_intent import evaluate,load_corpus
class ChineseIntentEvaluationTests(unittest.TestCase):
    def test_corpus_integrity(self):
        rows=load_corpus()
        self.assertEqual(len(rows),16)
        self.assertEqual({x["split"] for x in rows},{"train","test"})
        self.assertEqual(len({x["id"] for x in rows}),16)
    def test_gate_results(self):
        report=evaluate(load_corpus())
        self.assertEqual(report["unsupported_rejection_rate"],1.0)
        self.assertEqual(report["ambiguous_rejection_rate"],1.0)
        self.assertEqual(report["extraction_recall"],1.0)
        self.assertEqual(report["extraction_precision"],1.0)
if __name__=="__main__": unittest.main()
