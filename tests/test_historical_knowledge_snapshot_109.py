import unittest

from nca.episode_memory import EpisodeLedger, EvidenceSource
from nca.learning_understanding import LearningUnderstandingSystem


class HistoricalKnowledgeSnapshot109Tests(unittest.TestCase):
    @staticmethod
    def replay_prefix(system, event_count):
        prefix = EpisodeLedger(origin_namespace=system.ledger.origin_namespace)
        for event in system.ledger.events[:event_count]:
            prefix.append(
                event_id=event.event_id,
                event_type=event.event_type,
                source=event.source,
                payload=event.payload,
                parent_event_ids=event.parent_event_ids,
            )
        return LearningUnderstandingSystem(prefix, individual_id=system.individual_id)

    def test_source_status_and_evidence_view_replay_at_three_historical_prefixes(self):
        system = LearningUnderstandingSystem(individual_id="person-109")
        first = system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("猫属于动物。", source_id="book-B")
        fact = system.knowledge.facts[0]

        self.assertEqual(system.learning.evidence_assessment_for(fact).status.value, "SUPPORTED")
        system.cognitive_time.advance(4)
        active_count = len(system.ledger.events)

        withdrawn = system.learning.withdraw_source("book-A", source=EvidenceSource.USER_INPUT)
        system.cognitive_time.advance(2)
        withdrawn_count = len(system.ledger.events)

        restored = system.learning.restore_source("book-A", source=EvidenceSource.USER_INPUT)
        system.cognitive_time.advance(1)
        restored_count = len(system.ledger.events)

        active_view = self.replay_prefix(system, active_count)
        withdrawn_view = self.replay_prefix(system, withdrawn_count)
        restored_view = self.replay_prefix(system, restored_count)

        self.assertEqual(active_view.cognitive_time.current_tick, 4)
        self.assertEqual(withdrawn_view.cognitive_time.current_tick, 6)
        self.assertEqual(restored_view.cognitive_time.current_tick, 7)

        for view, expected in (
            (active_view, "SUPPORTED"),
            (withdrawn_view, "INSUFFICIENT"),
            (restored_view, "SUPPORTED"),
        ):
            self.assertEqual(
                view.learning.evidence_assessment_for(view.knowledge.facts[0]).status.value,
                expected,
            )

        source_origin_id = first.origin_input_event_id
        source_origin_id = system.ledger.get(source_origin_id).payload["source_origin_event_id"]
        self.assertEqual(active_view.learning._source_status_by_origin[source_origin_id], "ACTIVE")
        self.assertEqual(withdrawn_view.learning._source_status_by_origin[source_origin_id], "WITHDRAWN")
        self.assertEqual(restored_view.learning._source_status_by_origin[source_origin_id], "ACTIVE")
        self.assertEqual(system.learning._source_status_by_origin[source_origin_id], "ACTIVE")
        self.assertNotEqual(withdrawn["source_status_event_id"], restored["source_status_event_id"])

    def test_historical_replay_does_not_mutate_original_ledger_or_future_status(self):
        system = LearningUnderstandingSystem(individual_id="person-109")
        system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("猫属于动物。", source_id="book-B")
        before = len(system.ledger.events)
        system.cognitive_time.advance(3)
        prefix_count = len(system.ledger.events)
        system.learning.withdraw_source("book-A", source=EvidenceSource.USER_INPUT)
        system.learning.restore_source("book-A", source=EvidenceSource.USER_INPUT)

        snapshot = self.replay_prefix(system, prefix_count)
        self.assertEqual(snapshot.cognitive_time.current_tick, 3)
        self.assertEqual(
            snapshot.learning.evidence_assessment_for(snapshot.knowledge.facts[0]).status.value,
            "SUPPORTED",
        )
        self.assertGreater(len(system.ledger.events), before)
        self.assertEqual(
            system.learning.evidence_assessment_for(system.knowledge.facts[0]).status.value,
            "SUPPORTED",
        )
        self.assertEqual(
            [event.event_id for event in snapshot.ledger.events],
            [event.event_id for event in system.ledger.events[:prefix_count]],
        )


if __name__ == "__main__":
    unittest.main()
