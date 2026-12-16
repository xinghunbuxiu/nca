import unittest

from experiments.rehearsal_competition_bias_102 import run_experiment


class RehearsalCompetitionBias102Tests(unittest.TestCase):
    def test_rehearsing_one_episode_changes_shared_cue_ranking(self):
        result = run_experiment()
        initial, after_one, after_two = result["candidate_order"]
        green = "episode-green-cup-kitchen"
        red = "episode-red-cup-office"
        self.assertEqual(initial, [red, green])
        self.assertEqual(after_one, [green, red])
        self.assertEqual(after_two, [green, red])

    def test_rehearsal_does_not_strengthen_competing_episode(self):
        result = run_experiment()
        self.assertEqual(result["green_retrieval_count"], 2)
        self.assertEqual(result["red_retrieval_count"], 0)
        self.assertGreater(
            result["accessibility"]["green_episode"],
            result["accessibility"]["red_episode"],
        )

    def test_competitor_specific_signals_keep_their_actual_sources(self):
        result = run_experiment()
        for phase in ("initial", "after_one", "after_two"):
            sources = result["signal_sources"][phase]
            self.assertEqual(sources["detail:green"], ["episode-green-cup-kitchen"])
            self.assertEqual(sources["place:kitchen"], ["episode-green-cup-kitchen"])
            self.assertEqual(sources["detail:red"], ["episode-red-cup-office"])
            self.assertEqual(sources["place:office"], ["episode-red-cup-office"])
            self.assertEqual(
                set(sources["object:cup"]),
                {"episode-green-cup-kitchen", "episode-red-cup-office"},
            )

    def test_original_episodes_and_first_recall_snapshot_are_immutable(self):
        result = run_experiment()
        self.assertTrue(result["green_episode_payload_unchanged"])
        self.assertTrue(result["red_episode_payload_unchanged"])
        self.assertTrue(result["initial_snapshot_unchanged"])
        self.assertEqual(result["snapshots_valid"], [True, True, True])

    def test_recall_does_not_create_new_independent_origins(self):
        result = run_experiment()
        self.assertEqual(result["independent_origin_counts"], {"green": 1, "red": 1})


if __name__ == "__main__":
    unittest.main()
