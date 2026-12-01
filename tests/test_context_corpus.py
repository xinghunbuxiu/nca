import unittest
from experiments.evaluate_context_resolution import evaluate, load_corpus

class ContextCorpusTests(unittest.TestCase):
    def test_corpus_integrity(self):
        rows = load_corpus()
        self.assertEqual(len(rows), 14)
        self.assertEqual(sum(r["split"] == "train" for r in rows), 6)
        self.assertEqual(sum(r["split"] == "test" for r in rows), 8)
        self.assertEqual(len({r["id"] for r in rows}), 14)

    def test_context_resolution_beats_no_context_abstention(self):
        report = evaluate(load_corpus())
        self.assertEqual(report["context_candidate"]["errors"], 0)
        self.assertEqual(report["by_split"]["test"]["context_candidate_correct"], 8)
        self.assertLess(report["baseline_no_context"]["accuracy"],
                        report["context_candidate"]["accuracy"])

if __name__ == "__main__":
    unittest.main()
