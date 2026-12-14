import json
import unittest

from nca.attention import AttentionSelector, AttentionSignal
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall


def experience(event_id, tick, first_detail, second_detail, cue="place:park"):
    return EpisodeExperience(
        event_id=event_id,
        presentation_tick=tick,
        signals=(
            AttentionSignal(cue, "visual", 1.0, 1.0),
            AttentionSignal(first_detail, "visual", 0.8, 0.8),
            AttentionSignal(second_detail, "audio", 0.7, 0.7),
        ),
    )


class MultiEpisodeRecallTests(unittest.TestCase):
    def setUp(self):
        self.experiences = (
            experience("episode-a", 1, "detail-a1", "detail-a2"),
            experience("episode-b", 2, "detail-b1", "detail-b2"),
            experience("episode-c", 3, "detail-c1", "detail-c2", cue="place:station"),
        )
        self.selector = AttentionSelector()

    def run_trial(self, candidate_limit):
        return run_multi_episode_recall(
            trial_id="multi-episode-trial",
            experiences=self.experiences,
            target_event_id="episode-a",
            recall_tick=10,
            attention_selector=self.selector,
            attention_capacity=3.0,
            encoding_strength=0.8,
            cue_signature=("place:park",),
            memory_decay_rate=0.0,
            candidate_limit=candidate_limit,
            cue_strength=0.0,
        )

    def test_shared_cue_retrieves_competing_episodes_and_mixes_details(self):
        result = self.run_trial(2)
        self.assertEqual(result.report.candidate_event_ids, ("episode-a", "episode-b"))
        self.assertEqual(
            result.report.recalled_signal_ids,
            ("detail-a1", "detail-a2", "detail-b1", "detail-b2", "place:park"),
        )
        self.assertEqual(result.evaluation.correct_count, 3)
        self.assertEqual(result.evaluation.false_recall_count, 2)
        self.assertEqual(result.evaluation.omission_count, 0)

    def test_bounded_candidate_capacity_reduces_competing_details(self):
        result = self.run_trial(1)
        self.assertEqual(result.report.candidate_event_ids, ("episode-a",))
        self.assertEqual(result.evaluation.correct_count, 3)
        self.assertEqual(result.evaluation.false_recall_count, 0)

    def test_unrelated_episode_does_not_enter_candidate_set(self):
        result = self.run_trial(3)
        self.assertNotIn("episode-c", result.report.candidate_event_ids)
        self.assertNotIn("detail-c1", result.report.recalled_signal_ids)

    def test_target_identity_is_not_written_to_individual_state(self):
        result = self.run_trial(2)
        self.assertNotIn("target_event_id", result.individual_ledger_json)
        # Event provenance is visible; the experimenter-only target designation is not.
        self.assertIn("episode-a", result.individual_ledger_json)
        self.assertIn("episode-a", result.individual_memory_json)
        self.assertIn("episode-b", result.individual_ledger_json)

    def test_each_episode_has_independent_attention_and_encoding(self):
        result = self.run_trial(2)
        self.assertEqual(len(result.attention_by_event), 3)
        for _, attention in result.attention_by_event:
            self.assertEqual(len(attention.attended), 3)

    def test_rejects_missing_target_and_non_chronological_experiences(self):
        with self.assertRaises(ValueError):
            run_multi_episode_recall(
                trial_id="bad", experiences=self.experiences,
                target_event_id="missing", recall_tick=10,
                attention_selector=self.selector, attention_capacity=3.0,
                encoding_strength=0.8, cue_signature=("place:park",),
            )
        with self.assertRaises(ValueError):
            run_multi_episode_recall(
                trial_id="bad", experiences=tuple(reversed(self.experiences)),
                target_event_id="episode-a", recall_tick=10,
                attention_selector=self.selector, attention_capacity=3.0,
                encoding_strength=0.8, cue_signature=("place:park",),
            )


if __name__ == "__main__":
    unittest.main()
