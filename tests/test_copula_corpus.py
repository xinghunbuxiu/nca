import unittest
from experiments.evaluate_copula_boundaries import evaluate, load_corpus

class CopulaCorpusTests(unittest.TestCase):
    def test_corpus_integrity(self):
        rows = load_corpus()
        self.assertEqual(len(rows), 24)
        self.assertEqual(sum(r["split"] == "train" for r in rows), 12)
        self.assertEqual(sum(r["split"] == "test" for r in rows), 12)
        self.assertEqual(len({r["id"] for r in rows}), 24)
    def test_candidate_policy_exposes_baseline_boundary(self):
        report = evaluate(load_corpus())
        self.assertEqual(report["candidate_surface_policy"]["errors"], 0)
        self.assertGreater(report["baseline_current_parser"]["errors"], 0)
        self.assertEqual(report["by_split"]["test"]["candidate_correct"], 12)

if __name__ == "__main__":
    unittest.main()
