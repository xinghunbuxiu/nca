"""Prototype 112: canonical serialization must preserve historical ledger prefixes."""
import json
import unittest

from nca.episode_memory import EpisodeLedger, EvidenceSource
from nca.learning_understanding import LearningUnderstandingSystem


class HistoricalLedgerReplayFidelity112Tests(unittest.TestCase):
    @staticmethod
    def replay_prefix(system, event_count):
        document = json.loads(system.ledger.to_json())
        if not isinstance(event_count, int) or not 0 <= event_count <= len(document["events"]):
            raise ValueError("event_count must identify a valid ledger prefix")
        document["events"] = document["events"][:event_count]
        return EpisodeLedger.from_json(json.dumps(
            document, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ))

    @staticmethod
    def fingerprint(event):
        return (
            event.event_id, event.sequence, event.event_type, event.source,
            event.parent_event_ids, event.payload_json,
        )

    def make_source_lifecycle(self):
        system = LearningUnderstandingSystem(individual_id="person-112")
        first = system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("猫属于动物。", source_id="book-B")
        active = len(system.ledger.events)
        system.cognitive_time.advance(3)
        system.learning.withdraw_source("book-A", source=EvidenceSource.USER_INPUT)
        withdrawn = len(system.ledger.events)
        system.cognitive_time.advance(2)
        system.learning.restore_source("book-A", source=EvidenceSource.USER_INPUT)
        restored = len(system.ledger.events)
        return system, first, active, withdrawn, restored

    def test_canonical_prefix_replay_preserves_every_event_field_and_origin_closure(self):
        system, _first, active, withdrawn, restored = self.make_source_lifecycle()
        for count in (active, withdrawn, restored):
            replayed = self.replay_prefix(system, count)
            original = system.ledger.events[:count]
            self.assertEqual(
                [self.fingerprint(event) for event in replayed.events],
                [self.fingerprint(event) for event in original],
            )
            for event in original:
                self.assertEqual(
                    replayed.evidence_origin_ids(event.event_id),
                    system.ledger.evidence_origin_ids(event.event_id),
                )
            self.assertEqual(replayed.origin_namespace, system.ledger.origin_namespace)

    def test_historical_source_projection_survives_canonical_replay(self):
        system, _first, active, withdrawn, restored = self.make_source_lifecycle()
        expected = ((active, "SUPPORTED", 0), (withdrawn, "INSUFFICIENT", 3),
                    (restored, "SUPPORTED", 5))
        for count, status, tick in expected:
            ledger = self.replay_prefix(system, count)
            view = LearningUnderstandingSystem(ledger, individual_id=system.individual_id)
            self.assertEqual(view.cognitive_time.current_tick, tick)
            self.assertEqual(
                view.learning.evidence_assessment_for(view.knowledge.facts[0]).status.value,
                status,
            )
            self.assertTrue(view.validate_integrity()["valid"])

    def test_round_trip_is_canonical_and_prefix_bounds_are_rejected(self):
        system, _first, active, _withdrawn, _restored = self.make_source_lifecycle()
        restored = EpisodeLedger.from_json(system.ledger.to_json())
        self.assertEqual(restored.to_json(), system.ledger.to_json())
        self.assertEqual(restored.origin_namespace, system.ledger.origin_namespace)
        with self.assertRaises(ValueError):
            self.replay_prefix(system, len(system.ledger.events) + 1)
        with self.assertRaises(ValueError):
            self.replay_prefix(system, -1)
        self.assertGreater(active, 0)


if __name__ == "__main__":
    unittest.main()
