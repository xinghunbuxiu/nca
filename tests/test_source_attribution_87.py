import unittest

from nca.attention import AttentionSelector, AttentionSignal
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall
from nca.source_attribution import (
    SourceAttributionStatus, evaluate_source_attribution, infer_source_attribution,
)


def sig(signal_id):
    return AttentionSignal(signal_id, "visual", 0.9, 0.9)


class SourceAttribution87Tests(unittest.TestCase):
    def setUp(self):
        experiences = (
            EpisodeExperience(
                "episode-a", 1,
                (sig("object:cup"), sig("detail:blue"), sig("place:kitchen"),
                 sig("time:morning")),
                ("place:kitchen", "time:morning"),
            ),
            EpisodeExperience(
                "episode-b", 2,
                (sig("object:cup"), sig("detail:red"), sig("place:office"),
                 sig("time:evening")),
                ("place:office", "time:evening"),
            ),
        )
        self.report = run_multi_episode_recall(
            trial_id="source-misbinding-87",
            experiences=experiences,
            target_event_id="episode-a",
            recall_tick=10,
            attention_selector=AttentionSelector(),
            attention_capacity=4.0,
            encoding_strength=0.9,
            cue_signature=("object:cup",),
            memory_decay_rate=0.0,
            candidate_limit=2,
            cue_strength=0.0,
        ).report

    def test_context_cue_can_correctly_attribute_matching_detail(self):
        results = infer_source_attribution(
            self.report, {"detail:blue": ("place:kitchen",)}
        )
        row = next(item for item in results if item.signal_id == "detail:blue")
        self.assertEqual(row.actual_source_event_ids, ("episode-a",))
        self.assertEqual(row.attributed_source_event_ids, ("episode-a",))
        self.assertEqual(row.status, SourceAttributionStatus.ATTRIBUTED)

    def test_misleading_context_cue_causes_source_misbinding_not_content_fabrication(self):
        results = infer_source_attribution(
            self.report, {"detail:red": ("place:kitchen",)}
        )
        row = next(item for item in results if item.signal_id == "detail:red")
        self.assertEqual(row.actual_source_event_ids, ("episode-b",))
        self.assertEqual(row.attributed_source_event_ids, ("episode-a",))
        self.assertEqual(row.status, SourceAttributionStatus.ATTRIBUTED)
        metrics = evaluate_source_attribution((row,))
        self.assertEqual(metrics["misattributed_count"], 1)
        self.assertEqual(metrics["unresolved_count"], 0)

    def test_competing_equal_context_matches_remain_ambiguous(self):
        results = infer_source_attribution(
            self.report,
            {"object:cup": ("place:kitchen", "place:office")},
            ambiguity_margin=0.01,
        )
        row = next(item for item in results if item.signal_id == "object:cup")
        self.assertEqual(row.actual_source_event_ids, ("episode-a", "episode-b"))
        self.assertTrue(row.origin_is_ambiguous)
        self.assertEqual(row.attributed_source_event_ids, ())
        self.assertEqual(row.status, SourceAttributionStatus.AMBIGUOUS)

    def test_missing_context_does_not_force_source(self):
        results = infer_source_attribution(self.report, {})
        row = next(item for item in results if item.signal_id == "detail:red")
        self.assertEqual(row.status, SourceAttributionStatus.UNRESOLVED)
        self.assertEqual(row.attributed_source_event_ids, ())

    def test_attribution_never_changes_recalled_content_or_actual_origins(self):
        before = self.report.recalled_signal_ids
        results = infer_source_attribution(
            self.report, {"detail:red": ("place:kitchen",)}
        )
        self.assertEqual(self.report.recalled_signal_ids, before)
        row = next(item for item in results if item.signal_id == "detail:red")
        self.assertEqual(row.actual_source_event_ids, ("episode-b",))

    def test_unknown_item_and_invalid_cues_are_rejected(self):
        with self.assertRaises(ValueError):
            infer_source_attribution(self.report, {"not-recalled": ("place:kitchen",)})
        with self.assertRaises(ValueError):
            infer_source_attribution(self.report, {"detail:red": ("",)})


if __name__ == "__main__":
    unittest.main()
