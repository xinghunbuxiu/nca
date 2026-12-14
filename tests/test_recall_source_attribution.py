import json
import unittest

from nca.attention import AttentionSelector, AttentionSignal
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall


def signal(signal_id, magnitude=0.9):
    return AttentionSignal(signal_id, "visual", magnitude, magnitude)


class RecallSourceAttributionTests(unittest.TestCase):
    def run_trial(self, experiences, capacity=5.0):
        return run_multi_episode_recall(
            trial_id="source-attribution-86",
            experiences=experiences,
            target_event_id="episode-a",
            recall_tick=10,
            attention_selector=AttentionSelector(),
            attention_capacity=capacity,
            encoding_strength=0.9,
            cue_signature=("object:cup",),
            memory_decay_rate=0.0,
            candidate_limit=2,
            cue_strength=0.0,
        )

    def test_distinct_details_keep_their_own_episode_context(self):
        experiences = (
            EpisodeExperience(
                "episode-a", 1,
                (signal("object:cup"), signal("detail:blue"), signal("place:kitchen"),
                 signal("time:morning")),
                ("place:kitchen", "time:morning"),
            ),
            EpisodeExperience(
                "episode-b", 2,
                (signal("object:cup"), signal("detail:red"), signal("place:office"),
                 signal("time:evening")),
                ("place:office", "time:evening"),
            ),
        )
        report = self.run_trial(experiences).report
        blue = next(item for item in report.evidence if item.signal_id == "detail:blue")
        red = next(item for item in report.evidence if item.signal_id == "detail:red")
        self.assertEqual(blue.attribution_status, "UNIQUE")
        self.assertEqual(
            tuple((item.event_id, item.context_signal_ids) for item in blue.source_bindings),
            (("episode-a", ("place:kitchen", "time:morning")),),
        )
        self.assertEqual(red.attribution_status, "UNIQUE")
        self.assertEqual(
            tuple((item.event_id, item.context_signal_ids) for item in red.source_bindings),
            (("episode-b", ("place:office", "time:evening")),),
        )

    def test_shared_detail_remains_ambiguous_with_both_contexts(self):
        experiences = (
            EpisodeExperience(
                "episode-a", 1,
                (signal("object:cup"), signal("detail:scratch"), signal("place:kitchen")),
                ("place:kitchen",),
            ),
            EpisodeExperience(
                "episode-b", 2,
                (signal("object:cup"), signal("detail:scratch"), signal("place:office")),
                ("place:office",),
            ),
        )
        report = self.run_trial(experiences).report
        item = next(row for row in report.evidence if row.signal_id == "detail:scratch")
        self.assertEqual(item.source_event_ids, ("episode-a", "episode-b"))
        self.assertEqual(item.attribution_status, "AMBIGUOUS")
        self.assertEqual(
            tuple((row.event_id, row.context_signal_ids) for row in item.source_bindings),
            (("episode-a", ("place:kitchen",)), ("episode-b", ("place:office",))),
        )

    def test_unattended_context_is_not_invented_or_bound(self):
        experiences = (
            EpisodeExperience(
                "episode-a", 1,
                (signal("object:cup", 1.0), signal("detail:blue", 0.9),
                 signal("place:kitchen", 0.1), signal("extra:noise", 0.8)),
                ("place:kitchen",),
            ),
            EpisodeExperience(
                "episode-b", 2,
                (signal("object:cup", 1.0), signal("detail:red", 0.9),
                 signal("place:office", 0.1), signal("extra:noise-b", 0.8)),
                ("place:office",),
            ),
        )
        result = self.run_trial(experiences, capacity=3.0)
        blue = next(item for item in result.report.evidence if item.signal_id == "detail:blue")
        self.assertEqual(blue.attribution_status, "UNIQUE")
        self.assertEqual(blue.source_bindings[0].context_signal_ids, ())

    def test_context_must_belong_to_its_episode(self):
        invalid = EpisodeExperience(
            "episode-a", 1, (signal("object:cup"), signal("detail:blue")),
            ("place:missing",),
        )
        with self.assertRaises(ValueError):
            self.run_trial((invalid,))

    def test_context_binding_is_persisted_in_individual_ledger(self):
        experiences = (
            EpisodeExperience(
                "episode-a", 1,
                (signal("object:cup"), signal("detail:blue"), signal("place:kitchen")),
                ("place:kitchen",),
            ),
            EpisodeExperience(
                "episode-b", 2,
                (signal("object:cup"), signal("detail:red"), signal("place:office")),
                ("place:office",),
            ),
        )
        result = self.run_trial(experiences)
        ledger = json.loads(result.individual_ledger_json)
        payloads = {row["event_id"]: row["payload"] for row in ledger["events"]}
        self.assertEqual(payloads["episode-a"]["context_signal_ids"], ["place:kitchen"])
        self.assertEqual(payloads["episode-b"]["context_signal_ids"], ["place:office"])
        self.assertNotIn("target_event_id", result.individual_ledger_json)


if __name__ == "__main__":
    unittest.main()
