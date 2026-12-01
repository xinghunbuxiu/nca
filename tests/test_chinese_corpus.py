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

    def test_evaluator_reports_all_examples_without_assuming_old_parser_behavior(self):
        report=evaluate(load_corpus())
        self.assertEqual(report["corpus_size"],20)
        self.assertEqual(sum(report["outcomes"].values()),20)
        for metric in ("extraction_precision","extraction_recall","unsupported_rejection_rate","ambiguous_rejection_rate"):
            self.assertGreaterEqual(report[metric],0.0)
            self.assertLessEqual(report[metric],1.0)

if __name__=="__main__":
    unittest.main()
