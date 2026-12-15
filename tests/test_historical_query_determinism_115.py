"""Prototype 115: historical query meaning is stable across repeat and restore."""
import unittest

from experiments.historical_query_determinism_115 import semantic_signature
from nca.episode_memory import EpisodeLedger
from nca.learning_understanding import LearningUnderstandingSystem


class HistoricalQueryDeterminism115Tests(unittest.TestCase):
    def setUp(self):
        self.source = LearningUnderstandingSystem(individual_id="person-115")
        self.source.learning.learn("猫属于动物。", source_id="book-A")
        self.source.learning.learn("猫属于动物。", source_id="book-B")
        self.prefix_json = self.source.to_json()

    def restore(self):
        return LearningUnderstandingSystem.from_json(
            self.prefix_json, individual_id="person-115"
        )

    def test_repeated_queries_preserve_meaning_but_append_distinct_events(self):
        system = self.restore()
        first = system.understanding.answer_question("猫属于动物吗？")
        second = system.understanding.answer_question("猫属于动物吗？")

        self.assertEqual(semantic_signature(first), semantic_signature(second))
        self.assertNotEqual(first["query_event_id"], second["query_event_id"])
        self.assertNotEqual(first["result_event_id"], second["result_event_id"])
        self.assertNotEqual(first["retrieval_event_ids"], second["retrieval_event_ids"])
        self.assertTrue(system.validate_integrity()["valid"])

    def test_independent_json_restores_produce_the_same_semantic_answer(self):
        first_system = self.restore()
        second_system = self.restore()

        first = first_system.understanding.answer_question("猫属于动物吗？")
        second = second_system.understanding.answer_question("猫属于动物吗？")

        self.assertEqual(semantic_signature(first), semantic_signature(second))
        self.assertTrue(first_system.validate_integrity()["valid"])
        self.assertTrue(second_system.validate_integrity()["valid"])

    def test_querying_restored_history_does_not_change_the_source_prefix(self):
        before = self.source.to_json()
        restored = self.restore()
        restored.understanding.answer_question("猫属于动物吗？")

        self.assertEqual(self.source.to_json(), before)
        self.assertEqual(EpisodeLedger.from_json(before).to_json(), self.source.to_json())

    def test_semantic_signature_excludes_generated_event_identifiers(self):
        first_system = self.restore()
        second_system = self.restore()
        first = first_system.understanding.answer_question("猫属于动物吗？")
        second = second_system.understanding.answer_question("猫属于动物吗？")

        self.assertNotEqual(first["query_event_id"], second["query_event_id"])
        self.assertNotEqual(first["result_event_id"], second["result_event_id"])
        self.assertEqual(semantic_signature(first), semantic_signature(second))


if __name__ == "__main__":
    unittest.main()
