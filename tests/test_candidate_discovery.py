import unittest
from experiments.evaluate_candidate_discovery import (
    LEARNER_THRESHOLDS, NOISE_LEVELS, SEPARATIONS, evaluate_fit, make_dataset,
)

class CandidateDiscoveryTests(unittest.TestCase):
    def test_factorial_dimensions_are_explicit(self):
        self.assertEqual((len(SEPARATIONS),len(NOISE_LEVELS),len(LEARNER_THRESHOLDS)),(7,4,8))
    def test_dataset_ids_and_labels_are_aligned(self):
        rows,labels=make_dataset(41,0.1,0.02)
        self.assertEqual(len(rows),48)
        self.assertEqual({r.observation_id for r in rows},set(labels))
        self.assertEqual(len(set(labels.values())),2)
    def test_fit_reports_candidate_and_partition_diagnostics(self):
        result=evaluate_fit(41,0.1,0.02,0.12)
        self.assertIn("candidate_count",result)
        self.assertIn("mixed_concept_count",result["concepts"])
        self.assertIn("same_label_candidate_count",result)
        self.assertIn("cross_label_candidate_count",result)
    def test_evaluation_is_deterministic(self):
        self.assertEqual(evaluate_fit(42,0.2,0.08,0.25),evaluate_fit(42,0.2,0.08,0.25))
    def test_candidate_type_counts_partition_candidate_count(self):
        result=evaluate_fit(43,0.4,0.02,0.5)
        self.assertEqual(result["candidate_count"],result["same_label_candidate_count"]+result["cross_label_candidate_count"])

if __name__=="__main__": unittest.main()
