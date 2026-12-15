"""End-to-end regression for the shared learning -> memory -> understanding flow.

This test intentionally uses the same small Chinese example as the manual check.
It verifies observable behavior and provenance, not general natural-language
understanding.
"""

import unittest

from nca.episode_memory import EpisodeEventType
from nca.learning_understanding import LearningUnderstandingSystem


class LearningUnderstandingFlowTests(unittest.TestCase):
    def test_two_learned_premises_are_recalled_and_used_for_derivation(self):
        system = LearningUnderstandingSystem(individual_id="person-A")

        first = system.learning.learn("猫属于动物。", source_id="book-A")
        second = system.learning.learn("动物需要水。", source_id="book-B")

        answer = system.understanding.answer_question("猫需要水吗？")

        self.assertEqual(answer["status"], "DERIVED")
        self.assertEqual(answer["epistemic_status"], "UNVERIFIED")
        self.assertEqual(len(answer["retrieved_knowledge_event_ids"]), 2)
        self.assertEqual(len(answer["retrieval_event_ids"]), 2)

        # The inference must point back to the query, learned premises and
        # retrieval records rather than becoming an untraceable assertion.
        inference = system.ledger.get(answer["result_event_id"])
        self.assertEqual(inference.event_type, EpisodeEventType.INFERENCE)
        self.assertIn(answer["query_event_id"], inference.parent_event_ids)
        self.assertTrue(
            set(answer["retrieved_knowledge_event_ids"]).issubset(
                inference.parent_event_ids
            )
        )
        self.assertTrue(
            set(answer["retrieval_event_ids"]).issubset(
                inference.parent_event_ids
            )
        )
        self.assertIn(first.input_event_id, system.ledger._by_id)
        self.assertIn(second.input_event_id, system.ledger._by_id)

        integrity = system.validate_integrity()
        self.assertTrue(integrity["valid"], integrity)
        self.assertEqual(integrity["individual_id"], "person-A")
        self.assertEqual(integrity["input_count"], 2)
        self.assertEqual(integrity["memory_encoding_count"], 2)
        self.assertEqual(integrity["memory_retrieval_count"], 2)
        self.assertEqual(integrity["knowledge_revision_count"], 2)


if __name__ == "__main__":
    unittest.main()
