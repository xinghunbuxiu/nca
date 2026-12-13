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

    def test_invalid_trace_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            self.memory.encode("ordinary", cue_signature=("again",), tick=1, encoding_strength=0.5)
        with self.assertRaises(ValueError):
            self.memory.encode("missing", cue_signature=("x",), tick=1, encoding_strength=0.5)
        with self.assertRaises(ValueError):
            MemoryAccessibility(self.ledger, decay_rate=-1)


if __name__ == "__main__":
    unittest.main()
