import unittest

from experiments.recent_memory_competition_94 import build_memory, run_experiment


class RecentMemoryCompetition94Tests(unittest.TestCase):
    def test_recent_episode_ranks_first_when_accessibility_contributes(self):
        _, memory = build_memory(decay_rate=0.04)
        candidates = memory.retrieve(("rain", "roof-sound"), tick=50, cue_strength=0.0)
        self.assertEqual([item.event_id for item in candidates], ["z-new", "a-old"])
        self.assertGreater(candidates[0].retrieval_score, candidates[1].retrieval_score)

    def test_old_episode_remains_a_candidate_when_capacity_allows(self):
        _, memory = build_memory(decay_rate=0.04)
        candidates = memory.retrieve(("rain", "roof-sound"), tick=50, cue_strength=0.0, limit=2)
        self.assertEqual({item.event_id for item in candidates}, {"a-old", "z-new"})

    def test_candidate_capacity_can_temporarily_omit_old_episode(self):
        _, memory = build_memory(decay_rate=0.04)
        candidates = memory.retrieve(("rain", "roof-sound"), tick=50, cue_strength=0.0, limit=1)
        self.assertEqual([item.event_id for item in candidates], ["z-new"])
        self.assertEqual(len(memory.traces), 2)

    def test_cue_strength_one_masks_accessibility_in_score_but_tie_break_still_uses_it(self):
        _, memory = build_memory(decay_rate=0.04)
        candidates = memory.retrieve(("rain", "roof-sound"), tick=50, cue_strength=1.0)
        self.assertAlmostEqual(candidates[0].retrieval_score, candidates[1].retrieval_score)
        self.assertEqual([item.event_id for item in candidates], ["z-new", "a-old"])

    def test_zero_decay_removes_age_difference(self):
        _, memory = build_memory(decay_rate=0.0)
        candidates = memory.retrieve(("rain", "roof-sound"), tick=50, cue_strength=0.0)
        self.assertAlmostEqual(candidates[0].accessibility, candidates[1].accessibility)
        self.assertAlmostEqual(candidates[0].retrieval_score, candidates[1].retrieval_score)
        self.assertEqual([item.event_id for item in candidates], ["a-old", "z-new"])

    def test_adding_recent_episode_does_not_mutate_old_episode_or_trace(self):
        ledger, memory = build_memory(decay_rate=0.04)
        old_event = ledger.get("a-old")
        old_payload = old_event.payload
        old_trace = next(item for item in memory.traces if item.event_id == "a-old")
        self.assertEqual(ledger.get("a-old").payload, old_payload)
        self.assertEqual(next(item for item in memory.traces if item.event_id == "a-old"), old_trace)
        self.assertEqual(old_event.parent_event_ids, ())

    def test_experiment_reports_score_accessibility_and_source_preservation(self):
        result = run_experiment()
        self.assertTrue(result["old_episode_preserved"])
        self.assertEqual(result["candidate_counts"]["capacity_1"], 1)
        self.assertEqual(result["candidate_counts"]["capacity_2"], 2)
        self.assertGreater(
            result["conditions"]["decay_enabled"]["new_score"],
            result["conditions"]["decay_enabled"]["old_score"],
        )
        self.assertEqual(
            result["conditions"]["no_decay"]["new_accessibility"],
            result["conditions"]["no_decay"]["old_accessibility"],
        )


if __name__ == "__main__":
    unittest.main()
