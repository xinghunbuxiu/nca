"""Prototype 110: historical knowledge availability and later evidence revisions."""
import unittest

from nca.episode_memory import EpisodeLedger
from nca.learning_understanding import LearningUnderstandingSystem


class HistoricalKnowledgeAvailability110Tests(unittest.TestCase):
    @staticmethod
    def replay_prefix(system, event_count):
        prefix = EpisodeLedger(origin_namespace=system.ledger.origin_namespace)
        for event in system.ledger.events[:event_count]:
            prefix.append(event_id=event.event_id, event_type=event.event_type,
                          source=event.source, payload=event.payload,
                          parent_event_ids=event.parent_event_ids)
        return LearningUnderstandingSystem(prefix, individual_id=system.individual_id)

    def test_later_learned_proposition_is_absent_from_earlier_knowledge_view(self):
        system = LearningUnderstandingSystem(individual_id="person-110")
        system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("猫属于动物。", source_id="book-B")
        system.cognitive_time.advance(3)
        historical_event_count = len(system.ledger.events)
        later = system.learning.learn("猫需要尾巴。", source_id="book-C")
        system.cognitive_time.advance(2)

        historical = self.replay_prefix(system, historical_event_count)
        historical_objects = {fact.object for fact in historical.knowledge.facts}
        current_objects = {fact.object for fact in system.knowledge.facts}
        self.assertEqual(historical.cognitive_time.current_tick, 3)
        self.assertEqual(current_objects, {"动物", "尾巴"})
        self.assertEqual(historical_objects, {"动物"})
        self.assertNotIn(later.knowledge_event_id,
                         {event.event_id for event in historical.ledger.events})

    def test_later_contradiction_does_not_rewrite_prior_supported_revision(self):
        system = LearningUnderstandingSystem(individual_id="person-110")
        system.learning.learn("猫属于动物。", source_id="book-A")
        second = system.learning.learn("猫属于动物。", source_id="book-B")
        self.assertEqual(second.knowledge_revision_status, "SUPPORTED")
        supported_revision_id = second.knowledge_revision_event_id

        system.cognitive_time.advance(5)
        supported_prefix_count = len(system.ledger.events)
        contradiction = system.learning.learn("猫不属于动物。", source_id="book-C")
        self.assertEqual(contradiction.knowledge_revision_status, "CONFLICTED")

        historical = self.replay_prefix(system, supported_prefix_count)
        self.assertEqual(historical.learning.revision_for(historical.knowledge.facts[0])["state_status"], "SUPPORTED")
        self.assertEqual(historical.learning.revision_event_for(historical.knowledge.facts[0]), supported_revision_id)
        self.assertEqual(system.ledger.get(supported_revision_id).payload["state_status"], "SUPPORTED")
        self.assertEqual(system.learning.revision_for(system.knowledge.facts[0])["state_status"], "CONFLICTED")
        self.assertNotIn(contradiction.knowledge_revision_event_id,
                         {event.event_id for event in historical.ledger.events})
        self.assertTrue(historical.validate_integrity()["valid"])

    def test_historical_prefix_keeps_only_candidates_available_before_its_boundary(self):
        system = LearningUnderstandingSystem(individual_id="person-110")
        system.learning.learn("鸟属于动物。", source_id="book-A")
        system.learning.learn("鸟属于动物。", source_id="book-B")
        system.cognitive_time.advance(2)
        prefix_count = len(system.ledger.events)
        system.learning.learn("鸟需要水。", source_id="book-C")
        system.learning.learn("鸟不属于动物。", source_id="book-D")

        historical = self.replay_prefix(system, prefix_count)
        self.assertEqual(len(historical.knowledge.facts), 2)
        self.assertEqual(historical.learning.revision_for(historical.knowledge.facts[0])["state_status"], "SUPPORTED")
        self.assertEqual(len(system.knowledge.facts), 4)
        self.assertTrue(system.validate_integrity()["valid"])


if __name__ == "__main__":
    unittest.main()
