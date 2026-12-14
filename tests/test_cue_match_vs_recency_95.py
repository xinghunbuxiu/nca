import unittest

from experiments.cue_match_vs_recency_95 import build_memory, run_experiment


class CueMatchVsRecency95Tests(unittest.TestCase):
    def test_recent_weak_match_can_beat_old_strong_match_when_accessibility_dominates(self):
        _, memory = build_memory()
        candidates = memory.retrieve(("rain", "roof", "indoor"), tick=50, cue_strength=0.0)
        self.assertEqual([item.event_id for item in candidates], ["new-weak", "old-strong"])
        self.assertAlmostEqual(candidates[0].cue_similarity, 0.25)
        self.assertAlmostEqual(candidates[1].cue_similarity, 0.75)

    def test_stronger_cue_match_can_overcome_recency_at_moderate_cue_strength(self):
        _, memory = build_memory()
        candidates = memory.retrieve(("rain", "roof", "indoor"), tick=50, cue_strength=0.2)
        self.assertEqual([item.event_id for item in candidates], ["old-strong", "new-weak"])
        self.assertGreater(candidates[0].retrieval_score, candidates[1].retrieval_score)

    def test_pure_similarity_orders_by_match_not_age(self):
        _, memory = build_memory()
        candidates = memory.retrieve(("rain", "roof", "indoor"), tick=50, cue_strength=1.0)
        self.assertEqual([item.event_id for item in candidates], ["old-strong", "new-weak"])
        self.assertAlmostEqual(candidates[0].retrieval_score, 0.75)
        self.assertAlmostEqual(candidates[1].retrieval_score, 0.25)

    def test_recent_strong_match_wins_when_both_factors_align(self):
        _, memory = build_memory(reverse_match=True)
        candidates = memory.retrieve(("rain", "roof", "indoor"), tick=50, cue_strength=0.0)
        self.assertEqual([item.event_id for item in candidates], ["new-strong", "old-weak"])

    def test_cue_strength_sweep_exposes_ranking_crossover(self):
        result = run_experiment()
        rankings = result["primary_condition"]["rankings_by_cue_strength"]
        self.assertEqual(rankings["0.0"], ["new-weak", "old-strong"])
        self.assertEqual(rankings["0.2"], ["old-strong", "new-weak"])
        self.assertEqual(rankings["1.0"], ["old-strong", "new-weak"])

    def test_retrieval_does_not_rewrite_either_episode_or_trace(self):
        ledger, memory = build_memory()
        before_payloads = {event.event_id: event.payload for event in ledger.events}
        before_traces = memory.traces
        memory.retrieve(("rain", "roof", "indoor"), tick=50, cue_strength=0.2)
        self.assertEqual({event.event_id: event.payload for event in ledger.events}, before_payloads)
        self.assertEqual(memory.traces, before_traces)

    def test_experiment_keeps_similarity_and_accessibility_separate(self):
        result = run_experiment()
        old = result["primary_condition"]["candidate_metrics"]["old-strong"]
        new = result["primary_condition"]["candidate_metrics"]["new-weak"]
        self.assertGreater(old["cue_similarity"], new["cue_similarity"])
        self.assertLess(old["accessibility"], new["accessibility"])


if __name__ == "__main__":
    unittest.main()
