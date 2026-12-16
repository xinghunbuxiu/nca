import unittest

from experiments.retrieval_success_gate_96 import Condition, run_experiment, run_trial


class RetrievalSuccessGate96Tests(unittest.TestCase):
    def test_candidate_activation_is_distinct_from_successful_recall(self):
        weak = run_trial(Condition(0.0))
        strong = run_trial(Condition(0.5))
        self.assertTrue(weak["candidate_activated"])
        self.assertTrue(strong["candidate_activated"])
        self.assertFalse(weak["successful_recall"])
        self.assertTrue(strong["successful_recall"])

    def test_only_successful_recall_changes_retrieval_count_and_ledger(self):
        failed = run_trial(Condition(0.25))
        succeeded = run_trial(Condition(0.5))
        self.assertEqual(failed["retrieval_count_after"], 0)
        self.assertEqual(failed["retrieval_events"], 0)
        self.assertEqual(failed["ledger_event_count"], 1)
        self.assertEqual(succeeded["retrieval_count_after"], 1)
        self.assertEqual(succeeded["retrieval_events"], 1)
        self.assertEqual(succeeded["ledger_event_count"], 2)

    def test_successful_recall_increases_accessibility_without_rewriting_episode(self):
        failed = run_trial(Condition(0.0))
        succeeded = run_trial(Condition(1.0))
        self.assertEqual(failed["accessibility_after"], failed["accessibility_before"])
        self.assertGreater(succeeded["accessibility_after"], succeeded["accessibility_before"])
        self.assertTrue(failed["original_episode_unchanged"])
        self.assertTrue(succeeded["original_episode_unchanged"])

    def test_experiment_is_monotonic_in_cue_strength_under_fixed_threshold(self):
        result = run_experiment()
        rows = result["rows"]
        scores = [row["activation_score"] for row in rows]
        self.assertEqual(scores, sorted(scores))
        self.assertTrue(result["all_conditions_activate_candidate"])
        self.assertEqual(result["successful_recall_strengths"], [0.5, 0.75, 1.0])
        self.assertEqual(
            [row["retrieval_count_after"] for row in rows],
            [0, 0, 1, 1, 1],
        )

    def test_threshold_changes_success_not_candidate_search_or_encoding(self):
        low = run_trial(Condition(0.5, threshold=0.2))
        high = run_trial(Condition(0.5, threshold=0.4))
        self.assertTrue(low["candidate_activated"])
        self.assertTrue(high["candidate_activated"])
        self.assertTrue(low["successful_recall"])
        self.assertFalse(high["successful_recall"])
        self.assertEqual(low["cue_similarity"], high["cue_similarity"])
        self.assertEqual(low["accessibility_before"], high["accessibility_before"])


if __name__ == "__main__":
    unittest.main()
