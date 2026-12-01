import unittest
from experiments.evaluate_chinese_corpus import evaluate, load_corpus

class ChineseCorpusEvaluationTests(unittest.TestCase):
    def test_corpus_integrity_and_splits(self):
        rows=load_corpus()
        self.assertEqual(len(rows),20)
        self.assertEqual(len({r["id"] for r in rows}),20)
        self.assertEqual({r["split"] for r in rows},{"train","test"})
    def test_gold_annotation_schema(self):
        for row in load_corpus():
            if row["gold_status"]=="PARSED":
                self.assertEqual(set(row["gold_fact"]),{"subject","relation","object","polarity"})
            else:
                self.assertIsNone(row["gold_fact"])
    def test_baseline_exposes_unsafe_and_ambiguous_acceptance(self):
        report=evaluate(load_corpus())
        self.assertEqual((report["supported_examples"],report["unsupported_examples"],report["ambiguous_examples"]),(12,4,4))
        self.assertGreater(report["outcomes"].get("UNSAFE_ACCEPT",0),0)
        self.assertGreater(report["outcomes"].get("AMBIGUOUS_ACCEPT",0),0)
        self.assertLess(report["extraction_precision"],1.0)

if __name__=="__main__":
    unittest.main()
