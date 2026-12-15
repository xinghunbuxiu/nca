import unittest

from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from experiments.recall_rehearsal_effect_101 import run_experiment


class RecallRehearsalEffect101Tests(unittest.TestCase):
    def test_repeated_recall_increases_modeled_accessibility(self):
        result = run_experiment()
        values = result["accessibility"]
        self.assertLess(values[0], values[1])
        self.assertLess(values[1], values[2])
        self.assertEqual(result["retrieval_count"], 2)
        scores = result["retrieval_scores"]
        self.assertLess(scores[0], scores[1])
        self.assertLess(scores[1], scores[2])

    def test_recalled_content_and_candidate_identity_remain_stable(self):
        result = run_experiment()
        expected = ["episode-single-green-cup"]
        self.assertEqual(result["candidate_ids"], [expected, expected, expected])
        self.assertEqual(result["recalled_signals"][0], result["recalled_signals"][1])
        self.assertEqual(result["recalled_signals"][1], result["recalled_signals"][2])
        self.assertTrue(result["original_episode_payload_unchanged"])

    def test_each_recall_report_is_a_valid_independent_snapshot(self):
        result = run_experiment()
        self.assertEqual(result["snapshots_valid"], [True, True, True])
        self.assertTrue(result["first_snapshot_unchanged"])

    def test_recall_does_not_create_an_independent_evidence_origin(self):
        result = run_experiment()
        self.assertEqual(result["independent_source_count"], 1)

    def test_json_restore_replays_retrieval_count_without_rewriting_episode(self):
        from nca.memory_accessibility import MemoryAccessibility

        ledger = EpisodeLedger(origin_namespace="nca-prototype-101-restore")
        ledger.append(
            event_id="episode",
            event_type=EpisodeEventType.PERCEPTION,
            source=EvidenceSource.SELF_PERCEPTION,
            payload={"attended_signal_ids": ["object:cup"], "context_signal_ids": []},
        )
        memory = MemoryAccessibility(ledger, decay_rate=0.0)
        memory.encode("episode", cue_signature=("object:cup",), tick=0, encoding_strength=0.5)
        ledger.append(
            event_id="memory-encoding:episode",
            event_type=EpisodeEventType.MEMORY_ENCODING,
            source=EvidenceSource.SYSTEM_ACTION,
            payload={
                "memory_event_id": "episode",
                "cue_signature": ["object:cup"],
                "encoding_tick": 0,
                "encoding_strength": 0.5,
            },
            parent_event_ids=("episode",),
        )
        memory.recall("episode", tick=1, cue_signature=("object:cup",))
        memory.recall("episode", tick=1, cue_signature=("object:cup",))
        restored_ledger = EpisodeLedger.from_json(ledger.to_json())
        restored_memory = MemoryAccessibility(restored_ledger, decay_rate=0.0)
        for event in restored_ledger.events:
            if event.event_type in (EpisodeEventType.MEMORY_ENCODING, EpisodeEventType.MEMORY_RETRIEVAL):
                restored_memory.restore_event(event)
        self.assertEqual(restored_memory.traces[0].retrieval_count, 2)
        self.assertEqual(restored_ledger.get("episode").payload["attended_signal_ids"], ["object:cup"])


if __name__ == "__main__":
    unittest.main()
