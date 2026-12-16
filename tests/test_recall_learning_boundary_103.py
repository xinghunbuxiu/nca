import unittest

from nca.episode_memory import EpisodeEventType
from experiments.recall_learning_boundary_103 import run_experiment


class RecallLearningBoundary103Tests(unittest.TestCase):
    def test_rehearsal_is_recorded_without_rewriting_prior_inputs(self):
        result = run_experiment()
        self.assertEqual(result["rehearsed_candidate_retrieval_count"], 1)
        self.assertEqual(result["unrehearsed_candidate_retrieval_count"], 0)
        self.assertTrue(result["original_input_texts_unchanged"])

    def test_new_learning_uses_the_explicit_new_input_not_recalled_details(self):
        result = run_experiment()
        self.assertEqual(result["new_input_text"], "杯子位于书房。")
        self.assertEqual(result["new_candidate_fact"], ("杯子", "位于", "书房", True))
        self.assertTrue(result["new_claim_is_not_merged_with_rehearsed_claim"])

    def test_recall_event_does_not_become_parent_or_source_of_new_learning(self):
        result = run_experiment()
        self.assertTrue(result["recall_not_a_parent_of_new_input"])
        self.assertTrue(result["recall_not_a_parent_of_new_candidate"])
        self.assertTrue(result["new_source_is_external_input"])
        self.assertTrue(result["new_input_has_only_its_own_source_origin"])

    def test_recall_precedes_new_input_but_does_not_supply_its_content(self):
        result = run_experiment()
        self.assertTrue(result["recall_event_precedes_new_input"])
        self.assertEqual(result["new_candidate_fact"][2], "书房")

    def test_learning_understanding_integrity_remains_valid(self):
        result = run_experiment()
        self.assertTrue(result["integrity"]["valid"])
        self.assertEqual(result["integrity"]["source_origin_count"], 3)
        self.assertEqual(result["integrity"]["input_count"], 3)
        self.assertEqual(result["integrity"]["knowledge_candidate_count"], 3)


if __name__ == "__main__":
    unittest.main()
