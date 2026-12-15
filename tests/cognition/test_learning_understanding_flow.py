"""End-to-end regression for the shared learning -> memory -> understanding flow.

This test verifies a constrained, deterministic Chinese proposition example.
It does not claim general natural-language understanding.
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
        self.assertEqual(answer["knowledge_revision"], None)
        self.assertEqual(answer["knowledge_revision_event_id"], None)
        self.assertEqual(answer["evidence_assessment"]["status"], "INSUFFICIENT")
        self.assertEqual(len(answer["retrieved_knowledge_event_ids"]), 2)
        self.assertEqual(len(answer["retrieval_event_ids"]), 2)

        # A derived conclusion is not silently promoted to an independently
        # learned/verified claim. Its proof must remain linked to its premises.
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
        self.assertEqual(
            inference.payload["epistemic_status"], "UNVERIFIED"
        )
        self.assertEqual(
            inference.payload["knowledge_revision"], None
        )
        self.assertIsNotNone(system.ledger.get(first.input_event_id))
        self.assertIsNotNone(system.ledger.get(second.input_event_id))

        integrity = system.validate_integrity()
        self.assertTrue(integrity["valid"], integrity)
        self.assertEqual(integrity["individual_id"], "person-A")
        self.assertEqual(integrity["input_count"], 2)
        self.assertEqual(integrity["memory_encoding_count"], 2)
        self.assertEqual(integrity["memory_retrieval_count"], 2)
        self.assertEqual(integrity["knowledge_revision_count"], 2)

        # Provenance and retrieval state must survive persistence and restore.
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        restored_integrity = restored.validate_integrity()
        self.assertEqual(restored_integrity, integrity)
        restored_inference = restored.ledger.get(answer["result_event_id"])
        self.assertEqual(
            restored_inference.payload["retrieved_knowledge_event_ids"],
            answer["retrieved_knowledge_event_ids"],
        )
        self.assertEqual(
            restored_inference.payload["retrieval_event_ids"],
            answer["retrieval_event_ids"],
        )


if __name__ == "__main__":
    unittest.main()
