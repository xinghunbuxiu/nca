import unittest
from experiments.evaluate_label_free_merge import (
    MERGE_THRESHOLDS, PRIMARY_THRESHOLD, SCENARIOS, evaluate_case, make_dataset, propose_merges, run_experiment,
)

class LabelFreeMergeTests(unittest.TestCase):
    def test_scenarios_are_explicit(self):
        self.assertEqual(set(SCENARIOS), {"elongated_single_concept","nearby_distinct_concepts","overlapping_distinct_concepts","well_separated_distinct_concepts"})

    def test_proposal_is_deterministic_and_receives_no_labels(self):
        rows,_labels=make_dataset(11,"elongated_single_concept")
        from nca.concepts import ConceptLearner
        learner=ConceptLearner(distance_threshold=2.5,min_support=3,max_observations=128)
        concepts=learner.fit(rows)
        self.assertEqual(propose_merges(concepts,rows,PRIMARY_THRESHOLD),propose_merges(concepts,rows,PRIMARY_THRESHOLD))

    def test_threshold_sweep_and_pair_metrics(self):
        result=evaluate_case(11,"nearby_distinct_concepts")
        self.assertEqual(len(result["threshold_sweep"]),len(MERGE_THRESHOLDS))
        self.assertIn("false_positive_pairs",result["primary_merged"])

    def test_full_experiment(self):
        result=run_experiment()
        self.assertTrue(result["passed"],result["assertions"])
        self.assertEqual(len(result["cases"]),len(SCENARIOS)*8)

if __name__=="__main__": unittest.main()
