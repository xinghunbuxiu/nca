import unittest

from nca.attention import AttentionResult, AttendedSignal, AttentionSelector, AttentionSignal
from nca.context_memory_association import derive_context_from_perception_and_memory
from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility
from nca.multi_episode_recall import EpisodeExperience, run_multi_episode_recall
from nca.source_attribution import SourceAttributionStatus, infer_source_attribution


def sig(value):
    return AttentionSignal(value, "visual", 0.9, 0.9)


def frame(*ids):
    return AttentionResult(float(len(ids)), float(len(ids)),
        tuple(AttendedSignal(x, "visual", 0.9, 1.0) for x in ids), ())


class ContextMemoryAssociation89Tests(unittest.TestCase):
    def setUp(self):
        experiences = (
            EpisodeExperience("episode-a", 1,
                (sig("object:cup"), sig("detail:blue"), sig("place:kitchen")),
                ("place:kitchen",)),
            EpisodeExperience("episode-b", 2,
                (sig("object:cup"), sig("detail:red"), sig("place:office")),
                ("place:office",)),
        )
        result = run_multi_episode_recall(
            trial_id="context-memory-89", experiences=experiences,
            target_event_id="episode-a", recall_tick=10,
            attention_selector=AttentionSelector(), attention_capacity=3.0,
            encoding_strength=0.9, cue_signature=("object:cup",),
            memory_decay_rate=0.0, candidate_limit=2, cue_strength=0.0,
        )
        self.report = result.report
        # Rebuild an individual memory ledger with the same recalled episodes,
        # then add independent ambient episodes that were not recall candidates.
        self.ledger = __import__("nca.episode_memory", fromlist=["EpisodeLedger"]).EpisodeLedger()
        self.memory = MemoryAccessibility(self.ledger, decay_rate=0.0)
        rows = {
            "episode-a": ("object:cup", "detail:blue", "place:kitchen"),
            "episode-b": ("object:cup", "detail:red", "place:office"),
            "ambient-kitchen": ("percept:woodgrain", "place:kitchen", "ambient:windowlight"),
            "ambient-office": ("percept:metal", "place:office", "ambient:fluorescent"),
        }
        for index, (event_id, cues) in enumerate(rows.items()):
            self.ledger.append(event_id=event_id, event_type=EpisodeEventType.PERCEPTION,
                source=EvidenceSource.SELF_PERCEPTION, payload={"context_signal_ids": list(cues)})
            self.memory.encode(event_id, cue_signature=cues, tick=index, encoding_strength=0.9)

    def test_current_perception_activates_independent_memory_context(self):
        contexts = derive_context_from_perception_and_memory(
            self.report, {"detail:blue": frame("percept:woodgrain", "detail:blue")},
            self.memory, tick=10,
        )
        row = next(x for x in contexts if x.signal_id == "detail:blue")
        self.assertEqual(row.perceptual_cues, ("percept:woodgrain",))
        self.assertIn("place:kitchen", row.associative_memory_cues)
        self.assertIn("ambient-kitchen", row.associative_memory_event_ids)
        self.assertNotIn("episode-a", row.associative_memory_event_ids)

    def test_memory_context_can_support_source_attribution(self):
        contexts = derive_context_from_perception_and_memory(
            self.report, {"detail:blue": frame("percept:woodgrain", "detail:blue")},
            self.memory, tick=10,
        )
        cues = {x.signal_id: x.combined_cues for x in contexts}
        row = next(x for x in infer_source_attribution(self.report, cues)
                   if x.signal_id == "detail:blue")
        self.assertEqual(row.attributed_source_event_ids, ("episode-a",))

    def test_independent_memory_can_bias_attribution_without_changing_origin(self):
        contexts = derive_context_from_perception_and_memory(
            self.report, {"detail:red": frame("percept:woodgrain", "detail:red")},
            self.memory, tick=10,
        )
        cues = {x.signal_id: x.combined_cues for x in contexts}
        row = next(x for x in infer_source_attribution(self.report, cues)
                   if x.signal_id == "detail:red")
        self.assertEqual(row.actual_source_event_ids, ("episode-b",))
        self.assertEqual(row.attributed_source_event_ids, ("episode-a",))

    def test_two_current_memory_associations_preserve_ambiguity(self):
        contexts = derive_context_from_perception_and_memory(
            self.report, {"object:cup": frame(
                "percept:woodgrain", "percept:metal", "object:cup")},
            self.memory, tick=10,
        )
        cues = {x.signal_id: x.combined_cues for x in contexts}
        row = next(x for x in infer_source_attribution(
            self.report, cues, ambiguity_margin=0.01)
            if x.signal_id == "object:cup")
        self.assertEqual(row.status, SourceAttributionStatus.AMBIGUOUS)

    def test_recall_candidate_and_paths_through_it_are_excluded(self):
        contexts = derive_context_from_perception_and_memory(
            self.report, {"detail:red": frame("percept:woodgrain", "detail:red")},
            self.memory, tick=10,
        )
        row = next(x for x in contexts if x.signal_id == "detail:red")
        self.assertNotIn("episode-a", row.associative_memory_event_ids)
        self.assertNotIn("episode-b", row.associative_memory_event_ids)

    def test_recalled_item_cannot_become_its_own_memory_cue(self):
        contexts = derive_context_from_perception_and_memory(
            self.report, {"detail:red": frame("detail:red")}, self.memory, tick=10,
        )
        row = next(x for x in contexts if x.signal_id == "detail:red")
        self.assertEqual(row.perceptual_cues, ())
        self.assertEqual(row.associative_memory_cues, ())

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            derive_context_from_perception_and_memory(
                self.report, {"unknown": frame("x")}, self.memory, tick=10)
        with self.assertRaises(ValueError):
            derive_context_from_perception_and_memory(
                self.report, {}, self.memory, tick=-1)


if __name__ == "__main__":
    unittest.main()
