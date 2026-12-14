import unittest

from nca.attention import AttentionResult, AttendedSignal, AttentionSelector, AttentionSignal
from nca.context_formation import derive_current_context_cues
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall
from nca.source_attribution import SourceAttributionStatus, infer_source_attribution


def sig(signal_id):
    return AttentionSignal(signal_id, "visual", 0.9, 0.9)


def frame(*ids):
    return AttentionResult(
        capacity=float(len(ids)), used_capacity=float(len(ids)),
        attended=tuple(AttendedSignal(value, "visual", 0.9, 1.0) for value in ids),
        unattended_signal_ids=(),
    )


class CurrentContextFormation88Tests(unittest.TestCase):
    def setUp(self):
        experiences = (
            EpisodeExperience("episode-a", 1,
                (sig("object:cup"), sig("detail:blue"), sig("place:kitchen")),
                ("place:kitchen",)),
            EpisodeExperience("episode-b", 2,
                (sig("object:cup"), sig("detail:red"), sig("place:office")),
                ("place:office",)),
        )
        self.report = run_multi_episode_recall(
            trial_id="context-formation-88", experiences=experiences,
            target_event_id="episode-a", recall_tick=10,
            attention_selector=AttentionSelector(), attention_capacity=3.0,
            encoding_strength=0.9, cue_signature=("object:cup",),
            memory_decay_rate=0.0, candidate_limit=2, cue_strength=0.0,
        ).report

    def test_current_perception_produces_correct_context_without_manual_cue_map(self):
        cues = derive_current_context_cues(
            self.report, {"detail:blue": frame("place:kitchen", "detail:blue")}
        )
        self.assertEqual(cues["detail:blue"], ("place:kitchen",))
        row = next(x for x in infer_source_attribution(self.report, cues)
                   if x.signal_id == "detail:blue")
        self.assertEqual(row.attributed_source_event_ids, ("episode-a",))

    def test_current_perception_can_create_misbinding(self):
        cues = derive_current_context_cues(
            self.report, {"detail:red": frame("place:kitchen", "detail:red")}
        )
        row = next(x for x in infer_source_attribution(self.report, cues)
                   if x.signal_id == "detail:red")
        self.assertEqual(row.actual_source_event_ids, ("episode-b",))
        self.assertEqual(row.attributed_source_event_ids, ("episode-a",))

    def test_competing_current_percepts_preserve_ambiguity(self):
        cues = derive_current_context_cues(
            self.report, {"object:cup": frame(
                "place:kitchen", "place:office", "object:cup")}
        )
        row = next(x for x in infer_source_attribution(
            self.report, cues, ambiguity_margin=0.01)
            if x.signal_id == "object:cup")
        self.assertEqual(row.status, SourceAttributionStatus.AMBIGUOUS)

    def test_recalled_item_cannot_supply_its_own_context_cue(self):
        cues = derive_current_context_cues(
            self.report, {"detail:red": frame("detail:red")}
        )
        self.assertEqual(cues["detail:red"], ())

    def test_unattended_perception_does_not_enter_context(self):
        selected = AttentionSelector().select(
            (sig("place:kitchen"), sig("place:office")), capacity=1.0)
        cues = derive_current_context_cues(
            self.report, {"detail:red": selected}
        )
        self.assertEqual(len(cues["detail:red"]), 1)
        self.assertIn(cues["detail:red"][0], ("place:kitchen", "place:office"))

    def test_invalid_frames_are_rejected(self):
        with self.assertRaises(ValueError):
            derive_current_context_cues(self.report, {"not-recalled": frame("x")})
        with self.assertRaises(TypeError):
            derive_current_context_cues(self.report, {"detail:red": ("place:kitchen",)})


if __name__ == "__main__":
    unittest.main()
