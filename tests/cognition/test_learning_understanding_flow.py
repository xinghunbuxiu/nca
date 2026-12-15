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


    def test_relearning_derived_conclusion_inherits_premise_origins(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("动物需要水。", source_id="book-B")

        answer = system.understanding.answer_question("猫需要水吗？")
        inference_id = answer["result_event_id"]

        # Internal-inference provenance cannot be caller-invented, and a
        # derived event cannot be reused to teach a different proposition.
        with self.assertRaises(ValueError):
            system.learning.learn(
                "猫需要水。",
                source=__import__("nca.episode_memory", fromlist=["EvidenceSource"]).EvidenceSource.INTERNAL_INFERENCE,
                source_id="forged-inference",
            )
        with self.assertRaises(ValueError):
            system.learning.learn_from_inference(
                inference_id, "猫不需要水。"
            )

        derived = system.learning.learn_from_inference(
            inference_id, "猫需要水。"
        )
        self.assertTrue(derived.added_to_knowledge)
        self.assertEqual(
            derived.evidence_assessment_status, "INSUFFICIENT"
        )

        inferred_input = system.ledger.get(derived.input_event_id)
        inferred_origin = system.ledger.get(
            inferred_input.payload["source_origin_event_id"]
        )
        self.assertEqual(
            inferred_origin.source.value, "INTERNAL_INFERENCE"
        )
        self.assertEqual(
            inferred_origin.parent_event_ids, (inference_id,)
        )
        self.assertEqual(
            set(system.ledger.evidence_origin_ids(derived.origin_input_event_id)),
            set(system.ledger.evidence_origin_ids(
                system.ledger.get(inference_id).event_id
            )),
        )

        # Repeating the same derived conclusion cannot create another
        # independent evidence group or promote its own conclusion.
        repeated = system.learning.learn_from_inference(
            inference_id, "猫需要水。"
        )
        self.assertFalse(repeated.added_to_knowledge)
        self.assertEqual(
            repeated.evidence_assessment_status, "INSUFFICIENT"
        )

        # A genuinely separate external source adds a new origin group.
        external = system.learning.learn(
            "猫需要水。", source_id="book-C"
        )
        self.assertEqual(
            external.evidence_assessment_status, "SUPPORTED"
        )
        self.assertEqual(external.knowledge_revision_status, "SUPPORTED")

        integrity = system.validate_integrity()
        self.assertTrue(integrity["valid"], integrity)
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), integrity)


if __name__ == "__main__":
    unittest.main()
