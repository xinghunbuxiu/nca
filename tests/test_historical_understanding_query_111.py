"""Prototype 111: historical understanding queries use only the knowledge prefix."""
import unittest

from nca.episode_memory import EpisodeLedger, EpisodeEventType
from nca.learning_understanding import LearningUnderstandingSystem


class HistoricalUnderstandingQuery111Tests(unittest.TestCase):
    @staticmethod
    def replay_prefix(system, event_count):
        prefix = EpisodeLedger(origin_namespace=system.ledger.origin_namespace)
        for event in system.ledger.events[:event_count]:
            prefix.append(event_id=event.event_id, event_type=event.event_type,
                          source=event.source, payload=event.payload,
                          parent_event_ids=event.parent_event_ids)
        return LearningUnderstandingSystem(prefix, individual_id=system.individual_id)

    def test_historical_query_retrieves_only_knowledge_available_at_prefix(self):
        system = LearningUnderstandingSystem(individual_id="person-111")
        system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("猫属于动物。", source_id="book-B")
        system.cognitive_time.advance(4)
        historical_count = len(system.ledger.events)

        later = system.learning.learn("猫不属于动物。", source_id="book-C")
        historical = self.replay_prefix(system, historical_count)
        historical_answer = historical.understanding.answer_question("猫属于动物吗？")
        current_answer = system.understanding.answer_question("猫属于动物吗？")

        self.assertEqual(historical_answer["status"], "ANSWER")
        self.assertEqual(historical_answer["evidence_assessment"]["status"], "SUPPORTED")
        self.assertEqual(current_answer["status"], "CONFLICT")
        self.assertEqual(current_answer["evidence_assessment"]["status"], "CONFLICTED")
        self.assertNotIn(later.knowledge_event_id, historical_answer["retrieved_knowledge_event_ids"])
        self.assertTrue(set(historical_answer["retrieved_knowledge_event_ids"]).issubset(
            {event.event_id for event in historical.ledger.events}
        ))

    def test_historical_query_events_do_not_mutate_the_original_future_ledger(self):
        system = LearningUnderstandingSystem(individual_id="person-111")
        system.learning.learn("水属于物质。", source_id="book-A")
        system.learning.learn("水属于物质。", source_id="book-B")
        system.cognitive_time.advance(2)
        prefix_count = len(system.ledger.events)
        system.learning.learn("水不属于物质。", source_id="book-C")
        original_ids = tuple(event.event_id for event in system.ledger.events)

        historical = self.replay_prefix(system, prefix_count)
        answer = historical.understanding.answer_question("水属于物质吗？")
        query_id = answer["query_event_id"]
        result_id = answer["result_event_id"]

        self.assertEqual(system.ledger.events[-1].event_id, original_ids[-1])
        self.assertNotIn(query_id, {event.event_id for event in system.ledger.events})
        self.assertNotIn(result_id, {event.event_id for event in system.ledger.events})
        self.assertEqual(historical.ledger.get(query_id).event_type, EpisodeEventType.UNDERSTANDING_QUERY)
        self.assertTrue(historical.validate_integrity()["valid"])

    def test_current_retrieval_does_not_change_historical_answer_after_replay(self):
        system = LearningUnderstandingSystem(individual_id="person-111")
        system.learning.learn("鱼属于动物。", source_id="book-A")
        system.learning.learn("鱼属于动物。", source_id="book-B")
        prefix_count = len(system.ledger.events)
        historical = self.replay_prefix(system, prefix_count)

        first = historical.understanding.answer_question("鱼属于动物吗？")
        system.learning.learn("鱼不属于动物。", source_id="book-C")
        system.understanding.answer_question("鱼属于动物吗？")
        second = historical.understanding.answer_question("鱼属于动物吗？")

        self.assertEqual(first["evidence_assessment"]["status"], "SUPPORTED")
        self.assertEqual(second["evidence_assessment"]["status"], "SUPPORTED")
        self.assertEqual(first["retrieved_knowledge_event_ids"], second["retrieved_knowledge_event_ids"])
        self.assertTrue(all(
            event_id in {event.event_id for event in historical.ledger.events}
            for event_id in second["retrieved_knowledge_event_ids"]
        ))


if __name__ == "__main__":
    unittest.main()
