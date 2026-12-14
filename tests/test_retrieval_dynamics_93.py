import unittest

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.memory_accessibility import MemoryAccessibility


class RetrievalDynamics93Tests(unittest.TestCase):
    def setUp(self):
        self.ledger = EpisodeLedger(origin_namespace="prototype-93")
        self.ledger.append(
            event_id="episode-original",
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"features": ["rain", "roof-sound"], "context": ["indoors"]},
        )
        self.memory = MemoryAccessibility(
            self.ledger, decay_rate=0.05, rehearsal_gain=0.2
        )
        self.memory.encode(
            "episode-original",
            cue_signature=("rain", "roof-sound"),
            tick=0,
            encoding_strength=0.9,
        )

    def test_candidate_search_does_not_count_as_actual_recall(self):
        before = self.memory.traces[0]
        self.memory.retrieve(("rain",), tick=40)
        after = self.memory.traces[0]
        self.assertEqual(after, before)
        self.assertEqual(len(self.ledger.events), 1)

    def test_actual_recall_increases_accessibility_and_records_provenance(self):
        before = self.memory.accessibility("episode-original", tick=40)
        updated = self.memory.recall(
            "episode-original", tick=40, cue_signature=("rain",)
        )
        after = self.memory.accessibility("episode-original", tick=40)
        self.assertGreater(after, before)
        self.assertEqual(updated.retrieval_count, 1)
        event = self.ledger.events[-1]
        self.assertEqual(event.event_type, EpisodeEventType.MEMORY_RETRIEVAL)
        self.assertEqual(event.parent_event_ids, ("episode-original",))
        self.assertEqual(event.payload["retrieved_event_id"], "episode-original")

    def test_each_recall_increases_accessibility_at_the_same_tick_and_is_bounded(self):
        for tick in (10, 20, 30):
            before = self.memory.accessibility("episode-original", tick=tick)
            self.memory.recall(
                "episode-original", tick=tick, cue_signature=("rain",)
            )
            after = self.memory.accessibility("episode-original", tick=tick)
            self.assertGreater(after, before)
            self.assertLessEqual(after, 1.0)
        self.assertEqual(self.memory.traces[0].retrieval_count, 3)

    def test_retrieval_changes_accessibility_not_encoded_content_or_source(self):
        original = self.ledger.get("episode-original")
        original_payload = original.payload
        trace = self.memory.traces[0]
        for tick in (10, 20, 30):
            self.memory.recall(
                "episode-original", tick=tick, cue_signature=("roof-sound",)
            )
        updated = self.memory.traces[0]
        self.assertEqual(updated.cue_signature, trace.cue_signature)
        self.assertEqual(updated.encoding_tick, trace.encoding_tick)
        self.assertEqual(updated.encoding_strength, trace.encoding_strength)
        self.assertEqual(self.ledger.get("episode-original").payload, original_payload)
        self.assertEqual(len(self.memory.traces), 1)
        self.assertEqual(self.ledger.events[-1].parent_event_ids, ("episode-original",))

    def test_repeated_recall_is_stronger_than_single_and_no_recall_at_same_evaluation_tick(self):
        def build():
            ledger = EpisodeLedger(origin_namespace="comparison")
            ledger.append(event_id="episode", event_type=EpisodeEventType.PERCEPTION,
                source=EvidenceSource.SELF_PERCEPTION, payload={"features": ["cue", "detail"]})
            memory = MemoryAccessibility(ledger, decay_rate=.05, rehearsal_gain=.2)
            memory.encode("episode", cue_signature=("cue", "detail"), tick=0, encoding_strength=.9)
            return ledger, memory
        _, baseline = build()
        _, single = build()
        _, repeated = build()
        single.recall("episode", tick=40, cue_signature=("cue",))
        for tick in (20, 30, 40):
            repeated.recall("episode", tick=tick, cue_signature=("cue",))
        baseline_access = baseline.accessibility("episode", tick=50)
        single_access = single.accessibility("episode", tick=50)
        repeated_access = repeated.accessibility("episode", tick=50)
        self.assertLess(baseline_access, single_access)
        self.assertLess(single_access, repeated_access)

    def test_unmatched_cue_cannot_rehearse_memory(self):
        before = self.memory.to_json()
        with self.assertRaises(ValueError):
            self.memory.recall("episode-original", tick=10, cue_signature=("ocean",))
        self.assertEqual(self.memory.to_json(), before)
        self.assertEqual(len(self.ledger.events), 1)

    def test_serialization_preserves_retrieval_history_and_accessibility(self):
        self.memory.recall("episode-original", tick=10, cue_signature=("rain",))
        self.memory.recall("episode-original", tick=20, cue_signature=("roof-sound",))
        restored_ledger = EpisodeLedger.from_json(self.ledger.to_json())
        restored = MemoryAccessibility.from_json(self.memory.to_json(), restored_ledger)
        self.assertEqual(restored.to_json(), self.memory.to_json())
        self.assertEqual(
            restored.accessibility("episode-original", tick=30),
            self.memory.accessibility("episode-original", tick=30),
        )
        self.assertEqual(restored.traces[0].retrieval_count, 2)

    def test_recall_ticks_must_be_monotonic(self):
        self.memory.recall("episode-original", tick=20, cue_signature=("rain",))
        before = self.memory.to_json()
        with self.assertRaises(ValueError):
            self.memory.recall("episode-original", tick=19, cue_signature=("rain",))
        self.assertEqual(self.memory.to_json(), before)
        self.assertEqual(len(self.ledger.events), 2)


if __name__ == "__main__":
    unittest.main()
