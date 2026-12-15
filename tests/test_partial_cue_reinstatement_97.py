import unittest

from experiments.partial_cue_reinstatement_97 import run_experiment


class PartialCueReinstatement97Tests(unittest.TestCase):
    def test_one_query_can_partially_reinstate_multiple_episodes(self):
        result = run_experiment()
        self.assertEqual(result["candidate_count"], 2)
        self.assertEqual(result["successful_recall_count"], 2)
        self.assertEqual(result["retrieval_event_count"], 2)
        self.assertEqual(
            {row["episode_id"] for row in result["candidates"]},
            {"episode-kitchen-rain", "episode-window-rain"},
        )

    def test_reinstated_cues_remain_bound_to_their_source_episode(self):
        result = run_experiment()
        rows = {row["episode_id"]: row for row in result["candidates"]}
        kitchen = rows["episode-kitchen-rain"]
        window = rows["episode-window-rain"]
        self.assertEqual(kitchen["reinstated_cues"], ["rain", "roof"])
        self.assertEqual(kitchen["episode_cues_not_reinstated"], ["kitchen"])
        self.assertEqual(kitchen["query_cues_without_match_in_episode"], ["window"])
        self.assertEqual(window["reinstated_cues"], ["rain", "window"])
        self.assertEqual(window["episode_cues_not_reinstated"], ["livingroom"])
        self.assertEqual(window["query_cues_without_match_in_episode"], ["roof"])
        self.assertFalse(result["cross_episode_cue_transfer"])

    def test_successful_partial_recall_records_each_original_episode_as_parent(self):
        result = run_experiment()
        for row in result["candidates"]:
            self.assertEqual(row["retrieval_event_parents"], [row["source_episode_id"]])
            self.assertIsNotNone(row["retrieval_event_id"])

    def test_failed_recall_does_not_strengthen_either_episode(self):
        result = run_experiment(success_threshold=0.9)
        self.assertEqual(result["successful_recall_count"], 0)
        self.assertEqual(result["retrieval_event_count"], 0)
        self.assertTrue(all(row["retrieval_event_id"] is None for row in result["candidates"]))
        self.assertTrue(all(row["retrieval_count"] == 0 for row in result["candidates"]))

    def test_lower_threshold_changes_success_without_changing_reinstated_fragments(self):
        failed = run_experiment(success_threshold=0.9)
        succeeded = run_experiment(success_threshold=0.4)
        failed_rows = {row["episode_id"]: row for row in failed["candidates"]}
        success_rows = {row["episode_id"]: row for row in succeeded["candidates"]}
        for event_id in failed_rows:
            self.assertEqual(
                failed_rows[event_id]["reinstated_cues"],
                success_rows[event_id]["reinstated_cues"],
            )
        self.assertEqual(failed["successful_recall_count"], 0)
        self.assertEqual(succeeded["successful_recall_count"], 2)

    def test_invalid_experiment_parameters_are_rejected(self):
        for kwargs in (
            {"cue_strength": -0.1},
            {"cue_strength": 1.1},
            {"success_threshold": -0.1},
            {"success_threshold": 1.1},
        ):
            with self.assertRaises(ValueError):
                run_experiment(**kwargs)


if __name__ == "__main__":
    unittest.main()
