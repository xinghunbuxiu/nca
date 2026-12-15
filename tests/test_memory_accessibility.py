import unittest

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility


class MemoryAccessibilityTests(unittest.TestCase):
    def setUp(self):
        self.ledger = EpisodeLedger()
        self.ledger.append(
            event_id="important", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"features": ["rain", "sound"]},
        )
        self.ledger.append(
            event_id="ordinary", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"features": ["stone", "shape"]},
        )
        self.memory = MemoryAccessibility(self.ledger, decay_rate=0.05, rehearsal_gain=0.2)
        self.memory.encode("important", cue_signature=("rain", "sound"), tick=0, encoding_strength=0.95)
        self.memory.encode("ordinary", cue_signature=("stone", "shape"), tick=0, encoding_strength=0.45)

    def test_low_accessibility_does_not_delete_episode(self):
        access = self.memory.accessibility("important", tick=100)
        self.assertLess(access, 0.02)
        self.assertEqual(self.ledger.get("important").payload["features"], ["rain", "sound"])
        self.assertEqual(len(self.memory.traces), 2)

    def test_strong_matching_cue_can_retrieve_a_remote_memory(self):
        result = self.memory.retrieve(("rain", "sound"), tick=100, cue_strength=1.0)
        self.assertEqual(result[0].event_id, "important")
        self.assertEqual(result[0].cue_similarity, 1.0)
        self.assertGreater(result[0].retrieval_score, 0.99)

    def test_unrelated_cue_does_not_retrieve_memory(self):
        self.assertEqual(self.memory.retrieve(("ocean",), tick=100), ())

    def test_repeated_retrieval_reinforces_accessibility_and_is_recorded(self):
        before = self.memory.accessibility("ordinary", tick=20)
        self.memory.recall("ordinary", tick=20, cue_signature=("stone",), cue_strength=0.8)
        after = self.memory.accessibility("ordinary", tick=20)
        self.assertGreater(after, before)
        retrieval_events = [e for e in self.ledger.events if e.event_type is EpisodeEventType.MEMORY_RETRIEVAL]
        self.assertEqual(len(retrieval_events), 1)
        self.assertEqual(retrieval_events[0].parent_event_ids, ("ordinary",))

    def test_recall_requires_matching_cue_and_monotonic_tick(self):
        with self.assertRaises(ValueError):
            self.memory.recall("important", tick=10, cue_signature=("unrelated",))
        self.memory.recall("important", tick=10, cue_signature=("rain",))
        with self.assertRaises(ValueError):
            self.memory.recall("important", tick=9, cue_signature=("sound",))

    def test_serialization_preserves_traces_and_retrieval_strengthening(self):
        self.memory.recall("important", tick=10, cue_signature=("rain",))
        restored_ledger = EpisodeLedger.from_json(self.ledger.to_json())
        restored = MemoryAccessibility.from_json(self.memory.to_json(), restored_ledger)
        self.assertEqual(restored.to_json(), self.memory.to_json())
        self.assertEqual(restored.accessibility("important", tick=20),
                         self.memory.accessibility("important", tick=20))

    def test_single_cue_spreads_to_other_cues_in_same_episode(self):
        result = self.memory.retrieve_associative(("rain",), tick=10, max_hops=1)
        candidate = next(item for item in result if item.event_id == "important")
        self.assertEqual(candidate.cue_path, ("rain",))
        self.assertEqual(candidate.activation, 1.0)

    def test_association_spreads_across_related_episodes_with_traceable_path(self):
        self.ledger.append(
            event_id="episode-two", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={"features": ["sound", "smell"]},
        )
        self.ledger.append(
            event_id="episode-three", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={"features": ["smell", "body-change"]},
        )
        self.memory.encode("episode-two", cue_signature=("sound", "smell"), tick=1, encoding_strength=0.8)
        self.memory.encode("episode-three", cue_signature=("smell", "body-change"), tick=2, encoding_strength=0.7)
        result = self.memory.retrieve_associative(
            ("rain",), tick=20, max_hops=2, spread_factor=0.7, minimum_activation=0.1,
        )
        candidate = next(item for item in result if item.event_id == "episode-three")
        self.assertEqual(candidate.cue_path, ("rain", "sound", "smell"))
        self.assertEqual(set(candidate.association_event_ids), {"important", "episode-two"})
        self.assertAlmostEqual(candidate.activation, 0.49)

    def test_association_does_not_cross_unrelated_episodes(self):
        result = self.memory.retrieve_associative(("rain",), tick=10, max_hops=4)
        self.assertNotIn("ordinary", {item.event_id for item in result})

    def test_association_strength_decays_with_each_hop_and_can_be_bounded(self):
        self.ledger.append(
            event_id="episode-two", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={"features": ["sound", "smell"]},
        )
        self.ledger.append(
            event_id="episode-three", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={"features": ["smell", "body-change"]},
        )
        self.memory.encode("episode-two", cue_signature=("sound", "smell"), tick=1, encoding_strength=0.8)
        self.memory.encode("episode-three", cue_signature=("smell", "body-change"), tick=2, encoding_strength=0.7)
        one_hop = self.memory.retrieve_associative(("rain",), tick=10, max_hops=1)
        two_hops = self.memory.retrieve_associative(("rain",), tick=10, max_hops=2)
        self.assertNotIn("episode-three", {item.event_id for item in one_hop})
        distant = next(item for item in two_hops if item.event_id == "episode-three")
        self.assertLess(distant.activation, 1.0)

    def test_association_retrieval_is_derived_and_survives_serialization(self):
        self.ledger.append(
            event_id="episode-two", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={"features": ["sound", "smell"]},
        )
        self.memory.encode("episode-two", cue_signature=("sound", "smell"), tick=1, encoding_strength=0.8)
        restored_ledger = EpisodeLedger.from_json(self.ledger.to_json())
        restored = MemoryAccessibility.from_json(self.memory.to_json(), restored_ledger)
        self.assertEqual(
            restored.retrieve_associative(("rain",), tick=10),
            self.memory.retrieve_associative(("rain",), tick=10),
        )

    def test_unrelated_ledger_events_do_not_advance_explicit_memory_tick(self):
        tick = 12
        before = self.memory.accessibility("important", tick=tick)
        for index in range(20):
            self.ledger.append(
                event_id=f"unrelated-{index}",
                event_type=EpisodeEventType.PERCEPTION,
                source=EvidenceSource.SELF_PERCEPTION,
                payload={"features": ["unrelated", str(index)]},
            )
        after = self.memory.accessibility("important", tick=tick)
        self.assertEqual(after, before)

    def test_explicit_tick_step_reduces_accessibility_without_recall(self):
        values = [
            self.memory.accessibility("important", tick=tick)
            for tick in (0, 1, 5, 20, 100)
        ]
        self.assertEqual(values[0], 0.95)
        self.assertTrue(all(
            earlier > later for earlier, later in zip(values, values[1:])
        ))

    def test_invalid_trace_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            self.memory.encode("ordinary", cue_signature=("again",), tick=1, encoding_strength=0.5)
        with self.assertRaises(KeyError):
            self.memory.encode("missing", cue_signature=("x",), tick=1, encoding_strength=0.5)
        with self.assertRaises(ValueError):
            MemoryAccessibility(self.ledger, decay_rate=-1)


    def test_rehearsal_gain_saturates_with_repeated_successful_recall(self):
        baseline = self.memory.accessibility("ordinary", tick=20)
        self.memory.recall("ordinary", tick=20, cue_signature=("stone",), cue_strength=0.2)
        after_one = self.memory.accessibility("ordinary", tick=20)
        self.memory.recall("ordinary", tick=20, cue_signature=("shape",), cue_strength=0.2)
        after_two = self.memory.accessibility("ordinary", tick=20)
        self.memory.recall("ordinary", tick=20, cue_signature=("stone",), cue_strength=0.2)
        after_three = self.memory.accessibility("ordinary", tick=20)

        first_gain = after_one - baseline
        second_gain = after_two - after_one
        third_gain = after_three - after_two
        self.assertGreater(first_gain, 0)
        self.assertGreater(second_gain, 0)
        self.assertGreater(third_gain, 0)
        self.assertGreater(first_gain, second_gain)
        self.assertGreater(second_gain, third_gain)

    def test_direct_cue_strength_changes_retrieval_score_not_stored_accessibility(self):
        scores = [
            self.memory.retrieve(("stone", "shape"), tick=20, cue_strength=strength)[0]
            for strength in (0.0, 0.5, 1.0)
        ]
        self.assertLess(scores[0].retrieval_score, scores[1].retrieval_score)
        self.assertLess(scores[1].retrieval_score, scores[2].retrieval_score)
        self.assertEqual(scores[0].accessibility, scores[1].accessibility)
        self.assertEqual(scores[1].accessibility, scores[2].accessibility)
        self.assertEqual(self.memory.traces[1].retrieval_count, 0)

    def test_associative_cue_strength_scales_seed_activation(self):
        weak = self.memory.retrieve_associative(
            ("rain",), tick=10, cue_strength=0.25, max_hops=1,
        )
        strong = self.memory.retrieve_associative(
            ("rain",), tick=10, cue_strength=0.75, max_hops=1,
        )
        weak_candidate = next(item for item in weak if item.event_id == "important")
        strong_candidate = next(item for item in strong if item.event_id == "important")
        self.assertAlmostEqual(weak_candidate.activation, 0.25)
        self.assertAlmostEqual(strong_candidate.activation, 0.75)
        self.assertEqual(weak_candidate.accessibility, strong_candidate.accessibility)

    def test_competing_memories_are_ranked_and_limit_only_truncates_output(self):
        self.ledger.append(
            event_id="recent-strong", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={"features": ["rain", "sound"]},
        )
        self.ledger.append(
            event_id="old-weak", event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION, payload={"features": ["rain", "sound"]},
        )
        self.memory.encode(
            "recent-strong", cue_signature=("rain", "sound"), tick=9,
            encoding_strength=0.9,
        )
        self.memory.encode(
            "old-weak", cue_signature=("rain", "sound"), tick=0,
            encoding_strength=0.3,
        )

        all_candidates = self.memory.retrieve(
            ("rain", "sound"), tick=10, cue_strength=0.5, limit=10,
        )
        scores = [item.retrieval_score for item in all_candidates]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual({item.event_id for item in all_candidates},
                         {"important", "recent-strong", "old-weak"})
        limited = self.memory.retrieve(
            ("rain", "sound"), tick=10, cue_strength=0.5, limit=1,
        )
        self.assertEqual(limited, all_candidates[:1])
        self.assertEqual(limited[0].event_id, "recent-strong")


if __name__ == "__main__":
    unittest.main()
