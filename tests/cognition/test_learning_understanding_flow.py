"""End-to-end regression for the shared learning -> memory -> understanding flow.

This test verifies a constrained, deterministic Chinese proposition example.
It does not claim general natural-language understanding.
"""

import json
import unittest

from nca.episode_memory import EpisodeEventType, EvidenceSource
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
                source=EvidenceSource.INTERNAL_INFERENCE,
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


    def test_new_conflicting_premise_evidence_reassesses_prior_inference(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("动物需要水。", source_id="book-B")

        answer = system.understanding.answer_question("猫需要水吗？")
        inference_id = answer["result_event_id"]
        self.assertEqual(answer["epistemic_status"], "UNVERIFIED")

        # A new independent source disputes one of the premises. The original
        # inference remains immutable; a linked reassessment records the change.
        changed = system.learning.learn(
            "猫不属于动物。", source_id="book-C"
        )
        self.assertEqual(changed.evidence_assessment_status, "CONFLICTED")

        reassessments = [
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.REASSESSMENT
            and event.payload.get("inference_event_id") == inference_id
        ]
        self.assertEqual(len(reassessments), 1)
        reassessment = reassessments[0]
        self.assertEqual(reassessment.payload["previous_status"], "UNVERIFIED")
        self.assertEqual(reassessment.payload["current_status"], "CONFLICTED")
        self.assertIn(inference_id, reassessment.parent_event_ids)
        self.assertTrue(
            set(reassessment.payload["premise_candidate_event_ids"]).issubset(
                reassessment.parent_event_ids
            )
        )
        self.assertTrue(
            set(reassessment.payload["assessment_event_ids"]).issubset(
                reassessment.parent_event_ids
            )
        )

        # The original inference event is never overwritten.
        original = system.ledger.get(inference_id)
        self.assertEqual(original.payload["epistemic_status"], "UNVERIFIED")
        self.assertEqual(original.payload["result_status"], "DERIVED")

        integrity = system.validate_integrity()
        self.assertTrue(integrity["valid"], integrity)
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), integrity)


    def test_independent_support_can_upgrade_prior_inference_assessment(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("动物需要水。", source_id="book-B")

        answer = system.understanding.answer_question("猫需要水吗？")
        inference_id = answer["result_event_id"]
        self.assertEqual(answer["epistemic_status"], "UNVERIFIED")

        first_support = system.learning.learn(
            "猫属于动物。", source_id="book-C"
        )
        self.assertEqual(first_support.evidence_assessment_status, "SUPPORTED")
        self.assertFalse(any(
            event.event_type is EpisodeEventType.REASSESSMENT
            and event.payload.get("inference_event_id") == inference_id
            for event in system.ledger.events
        ))

        second_support = system.learning.learn(
            "动物需要水。", source_id="book-D"
        )
        self.assertEqual(second_support.evidence_assessment_status, "SUPPORTED")
        reassessments = [
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.REASSESSMENT
            and event.payload.get("inference_event_id") == inference_id
        ]
        self.assertEqual(len(reassessments), 1)
        self.assertEqual(reassessments[0].payload["previous_status"], "UNVERIFIED")
        self.assertEqual(reassessments[0].payload["current_status"], "SUPPORTED")

        integrity = system.validate_integrity()
        self.assertTrue(integrity["valid"], integrity)
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), integrity)



    def test_reassessment_propagates_through_a_derived_premise(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn("猫属于动物。", source_id="book-A")
        system.learning.learn("动物属于生物。", source_id="book-B")

        first_answer = system.understanding.answer_question("猫属于生物吗？")
        self.assertEqual(first_answer["status"], "DERIVED")
        first_inference_id = first_answer["result_event_id"]

        derived_receipt = system.learning.learn_from_inference(
            first_inference_id, "猫属于生物。"
        )
        self.assertTrue(derived_receipt.added_to_knowledge)
        system.learning.learn("生物需要水。", source_id="book-C")

        second_answer = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(second_answer["status"], "DERIVED")
        second_inference_id = second_answer["result_event_id"]

        # A new source conflicts with the first inference's required premise.
        changed = system.learning.learn(
            "猫不属于动物。", source_id="book-D"
        )
        self.assertEqual(changed.evidence_assessment_status, "CONFLICTED")

        first_reassessments = [
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.REASSESSMENT
            and event.payload.get("inference_event_id") == first_inference_id
        ]
        second_reassessments = [
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.REASSESSMENT
            and event.payload.get("inference_event_id") == second_inference_id
        ]
        self.assertEqual(len(first_reassessments), 1)
        self.assertEqual(len(second_reassessments), 1)

        first_reassessment = first_reassessments[0]
        second_reassessment = second_reassessments[0]
        self.assertEqual(first_reassessment.payload["current_status"], "CONFLICTED")
        self.assertEqual(second_reassessment.payload["current_status"], "CONFLICTED")
        self.assertIn(
            first_inference_id,
            second_reassessment.payload["dependency_inference_event_ids"],
        )
        self.assertTrue(
            any(
                event_id in second_reassessment.parent_event_ids
                for event_id in (
                    first_reassessment.event_id,
                )
            )
        )

        # Both inference events remain immutable; changes are appended separately.
        self.assertEqual(
            system.ledger.get(first_inference_id).payload["premise_evidence_status"],
            "UNVERIFIED",
        )
        self.assertEqual(
            system.ledger.get(second_inference_id).payload["premise_evidence_status"],
            "UNVERIFIED",
        )

        integrity = system.validate_integrity()
        self.assertTrue(integrity["valid"], integrity)
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), integrity)


    def test_integrity_rejects_mismatched_proof_path_assessment_polarity(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn("猫属于动物。", source_id="animal-A")
        system.learning.learn("猫属于动物。", source_id="animal-B")
        answer = system.understanding.answer_question("猫属于动物吗？")
        inference = system.ledger.get(answer["result_event_id"])

        document = json.loads(system.to_json())
        stored = next(row for row in document["events"] if row["event_id"] == inference.event_id)
        assessment = stored["payload"]["proof_path_assessments"][0]
        assessment["polarity"] = not assessment["polarity"]
        with self.assertRaisesRegex(ValueError, "proof path assessment mismatch"):
            LearningUnderstandingSystem.from_json(
                json.dumps(document, ensure_ascii=False), individual_id="person-A"
            )


    def test_integrity_rejects_alternative_path_status_tampering_when_aggregate_is_unchanged(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        for source_id, sentence in (
            ("mammal-a", "猫属于哺乳动物。"),
            ("mammal-b", "猫属于哺乳动物。"),
            ("mammal-needs-a", "哺乳动物需要水。"),
            ("mammal-needs-b", "哺乳动物需要水。"),
            ("animal-a", "猫属于动物。"),
            ("animal-b", "猫属于动物。"),
            ("animal-needs-a", "动物需要水。"),
            ("animal-needs-b", "动物需要水。"),
        ):
            system.learning.learn(sentence, source_id=source_id)

        answer = system.understanding.answer_question("猫需要水吗？")
        inference_id = answer["result_event_id"]
        system.learning.learn("猫不属于哺乳动物。", source_id="mammal-refutation")
        reassessment = system.learning._latest_reassessment(inference_id)
        self.assertIsNotNone(reassessment)
        original_rows = reassessment.payload["proof_path_assessments"]
        conflicted_row = next(row for row in original_rows if row["status"] == "CONFLICTED")
        supported_row = next(row for row in original_rows if row["status"] == "SUPPORTED")
        self.assertIs(conflicted_row["polarity"], supported_row["polarity"])
        self.assertEqual(reassessment.payload["current_status"], "SUPPORTED")

        document = json.loads(system.to_json())
        stored = next(row for row in document["events"] if row["event_id"] == reassessment.event_id)
        tampered = next(
            row for row in stored["payload"]["proof_path_assessments"]
            if row["proof_path_id"] == conflicted_row["proof_path_id"]
        )
        tampered["status"] = "SUPPORTED"
        # The aggregate remains SUPPORTED, so aggregate-only integrity checks miss this edit.
        with self.assertRaisesRegex(ValueError, "historical proof path replay mismatch"):
            LearningUnderstandingSystem.from_json(
                json.dumps(document, ensure_ascii=False), individual_id="person-A"
            )


    def test_alternative_proof_paths_are_assessed_independently(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        for source_id, sentence in (
            ("mammal-a", "猫属于哺乳动物。"),
            ("mammal-b", "猫属于哺乳动物。"),
            ("mammal-needs-a", "哺乳动物需要水。"),
            ("mammal-needs-b", "哺乳动物需要水。"),
            ("animal-a", "猫属于动物。"),
            ("animal-b", "猫属于动物。"),
            ("animal-needs-a", "动物需要水。"),
            ("animal-needs-b", "动物需要水。"),
        ):
            system.learning.learn(sentence, source_id=source_id)

        answer = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(answer["status"], "DERIVED")
        inference_id = answer["result_event_id"]
        inference = system.ledger.get(inference_id)
        paths = inference.payload["proof_paths"]
        self.assertGreaterEqual(len(paths), 2)

        def path_has_object(path, object_name):
            return any(
                system.ledger.get(candidate_id).payload["fact"]["object"] == object_name
                and system.ledger.get(candidate_id).payload["fact"]["subject"] == "猫"
                for candidate_id in path["premise_candidate_event_ids"]
            )

        mammal_paths = [path for path in paths if path_has_object(path, "哺乳动物")]
        animal_paths = [path for path in paths if path_has_object(path, "动物")]
        self.assertTrue(mammal_paths)
        self.assertTrue(animal_paths)
        initial_states = {
            row["proof_path_id"]: row["status"]
            for row in inference.payload["proof_path_assessments"]
        }
        self.assertTrue(all(initial_states[path["proof_path_id"]] == "SUPPORTED"
                            for path in mammal_paths + animal_paths))

        system.learning.learn("猫不属于哺乳动物。", source_id="mammal-refutation")
        reassessment = next(
            event for event in reversed(system.ledger.events)
            if event.event_type is EpisodeEventType.REASSESSMENT
            and event.payload.get("inference_event_id") == inference_id
        )
        states = {
            row["proof_path_id"]: row["status"]
            for row in reassessment.payload["proof_path_assessments"]
        }
        self.assertTrue(all(states[path["proof_path_id"]] == "CONFLICTED"
                            for path in mammal_paths))
        self.assertTrue(all(states[path["proof_path_id"]] == "SUPPORTED"
                            for path in animal_paths))
        # The surviving alternative path keeps the conclusion supported even
        # though the other proof path is now conflicted.
        self.assertEqual(reassessment.payload["current_status"], "SUPPORTED")
        self.assertEqual(
            system.ledger.get(inference_id).payload["premise_evidence_status"],
            "SUPPORTED",
        )
        self.assertEqual(
            system.ledger.get(inference_id).payload["proof_path_assessments"],
            inference.payload["proof_path_assessments"],
        )

        integrity = system.validate_integrity()
        self.assertTrue(integrity["valid"], integrity)
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), integrity)


    def test_opposing_supported_proof_paths_keep_conclusion_conflicted(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        for source_id, sentence in (
            ("direct-positive-a", "猫属于动物。"),
            ("direct-positive-b", "猫属于动物。"),
            ("direct-negative-a", "猫不属于动物。"),
            ("direct-negative-b", "猫不属于动物。"),
            ("mammal-a", "猫属于哺乳动物。"),
            ("mammal-b", "猫属于哺乳动物。"),
            ("transitive-a", "哺乳动物属于动物。"),
            ("transitive-b", "哺乳动物属于动物。"),
        ):
            system.learning.learn(sentence, source_id=source_id)

        answer = system.understanding.answer_question("猫属于动物吗？")
        self.assertEqual(answer["status"], "CONFLICT")
        inference = system.ledger.get(answer["result_event_id"])
        path_rows = inference.payload["proof_path_assessments"]
        self.assertTrue(any(row["polarity"] is True for row in path_rows))
        self.assertTrue(any(row["polarity"] is False for row in path_rows))
        self.assertTrue(any(row["status"] == "SUPPORTED" for row in path_rows))
        self.assertTrue(any(row["status"] == "CONFLICTED" for row in path_rows))
        self.assertEqual(inference.payload["premise_evidence_status"], "CONFLICTED")
        self.assertTrue(system.validate_integrity()["valid"])


    def test_alternative_path_state_propagates_only_when_last_support_is_lost(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        for source_id, sentence in (
            ("mammal-a", "猫属于哺乳动物。"),
            ("mammal-b", "猫属于哺乳动物。"),
            ("mammal-parent-a", "哺乳动物属于动物。"),
            ("mammal-parent-b", "哺乳动物属于动物。"),
            ("pet-a", "猫属于宠物。"),
            ("pet-b", "猫属于宠物。"),
            ("pet-parent-a", "宠物属于动物。"),
            ("pet-parent-b", "宠物属于动物。"),
            ("water-a", "动物需要水。"),
            ("water-b", "动物需要水。"),
        ):
            system.learning.learn(sentence, source_id=source_id)

        first = system.understanding.answer_question("猫属于动物吗？")
        self.assertEqual(first["status"], "DERIVED")
        first_id = first["result_event_id"]
        first_paths = system.ledger.get(first_id).payload["proof_paths"]
        self.assertGreaterEqual(len(first_paths), 2)
        system.learning.learn_from_inference(first_id, "猫属于动物。")

        second = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(second["status"], "DERIVED")
        second_id = second["result_event_id"]

        # Losing one route must not invalidate the derived premise used below.
        system.learning.learn("猫不属于哺乳动物。", source_id="mammal-refutation")
        first_latest = system.learning._latest_reassessment(first_id)
        self.assertEqual(first_latest.payload["current_status"], "SUPPORTED")
        second_first_reassessment = system.learning._latest_reassessment(second_id)
        self.assertIsNotNone(second_first_reassessment)
        self.assertEqual(
            second_first_reassessment.payload["current_status"], "SUPPORTED"
        )

        # Once the remaining route is also conflicted, the dependent inference changes.
        system.learning.learn("猫不属于宠物。", source_id="pet-refutation")
        first_latest = system.learning._latest_reassessment(first_id)
        second_latest = system.learning._latest_reassessment(second_id)
        self.assertEqual(first_latest.payload["current_status"], "CONFLICTED")
        self.assertIsNotNone(second_latest)
        self.assertEqual(second_latest.payload["current_status"], "CONFLICTED")
        self.assertIn(
            first_latest.event_id,
            second_latest.payload["dependency_reassessment_event_ids"],
        )

        # Withdraw both counter-sources: the two alternative proof routes recover.
        system.learning.withdraw_source(
            "mammal-refutation", source=EvidenceSource.USER_INPUT,
            reason="counter-source withdrawn",
        )
        system.learning.withdraw_source(
            "pet-refutation", source=EvidenceSource.USER_INPUT,
            reason="counter-source withdrawn",
        )
        first_latest = system.learning._latest_reassessment(first_id)
        second_latest = system.learning._latest_reassessment(second_id)
        self.assertEqual(first_latest.payload["current_status"], "SUPPORTED")
        self.assertEqual(second_latest.payload["current_status"], "SUPPORTED")

        # Reinstating one counter-source changes one path but preserves the alternative.
        system.learning.restore_source(
            "mammal-refutation", source=EvidenceSource.USER_INPUT,
            reason="counter-source revalidated",
        )
        first_latest = system.learning._latest_reassessment(first_id)
        second_latest = system.learning._latest_reassessment(second_id)
        self.assertEqual(first_latest.payload["current_status"], "SUPPORTED")
        self.assertEqual(second_latest.payload["current_status"], "SUPPORTED")

        # Reinstating the other counter-source removes the last supported route.
        system.learning.restore_source(
            "pet-refutation", source=EvidenceSource.USER_INPUT,
            reason="counter-source revalidated",
        )
        first_latest = system.learning._latest_reassessment(first_id)
        second_latest = system.learning._latest_reassessment(second_id)
        self.assertEqual(first_latest.payload["current_status"], "CONFLICTED")
        self.assertEqual(second_latest.payload["current_status"], "CONFLICTED")

        integrity = system.validate_integrity()
        self.assertTrue(integrity["valid"], integrity)
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), integrity)


    def test_partial_source_withdrawal_preserves_independent_alternative_proof_path(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        for source_id, sentence in (
            ("mammal-a", "猫属于哺乳动物。"),
            ("mammal-b", "猫属于哺乳动物。"),
            ("mammal-parent-a", "哺乳动物属于动物。"),
            ("mammal-parent-b", "哺乳动物属于动物。"),
            ("animal-a", "猫属于动物。"),
            ("animal-b", "猫属于动物。"),
            ("animal-needs-a", "动物需要水。"),
            ("animal-needs-b", "动物需要水。"),
            ("mammal-needs-a", "哺乳动物需要水。"),
            ("mammal-needs-b", "哺乳动物需要水。"),
        ):
            system.learning.learn(sentence, source_id=source_id)

        answer = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(answer["status"], "DERIVED")
        inference_id = answer["result_event_id"]
        paths = system.ledger.get(inference_id).payload["proof_paths"]
        self.assertGreaterEqual(len(paths), 2)

        def path_source_ids(path):
            source_ids = set()
            for candidate_id in path["premise_candidate_event_ids"]:
                candidate = system.ledger.get(candidate_id)
                input_event = system.ledger.get(candidate.payload["origin_input_event_id"])
                source_ids.add(input_event.payload["source_id"])
            return source_ids

        mammal_paths = [
            path for path in paths
            if path_source_ids(path).intersection({"mammal-a", "mammal-b"})
        ]
        animal_paths = [
            path for path in paths
            if path_source_ids(path).intersection({"animal-a", "animal-b"})
            and not path_source_ids(path).intersection({"mammal-a", "mammal-b"})
        ]
        self.assertTrue(mammal_paths)
        self.assertTrue(animal_paths)

        system.learning.learn_from_inference(inference_id, "猫需要水。")
        system.learning.withdraw_source(
            "mammal-a", source=EvidenceSource.USER_INPUT,
            reason="one supporting source withdrawn",
        )
        self.assertEqual(
            system.learning._latest_reassessment(inference_id).payload["current_status"],
            "SUPPORTED",
        )
        system.learning.withdraw_source(
            "mammal-b", source=EvidenceSource.USER_INPUT,
            reason="remaining support for this route withdrawn",
        )
        latest = system.learning._latest_reassessment(inference_id)
        self.assertEqual(latest.payload["current_status"], "SUPPORTED")
        path_states = {
            row["proof_path_id"]: row["status"]
            for row in latest.payload["proof_path_assessments"]
        }
        self.assertTrue(all(path_states[path["proof_path_id"]] == "UNVERIFIED"
                            for path in mammal_paths))
        self.assertTrue(all(path_states[path["proof_path_id"]] == "SUPPORTED"
                            for path in animal_paths))

        derived_candidates = [
            event.event_id for event in system.ledger.events
            if event.event_type is EpisodeEventType.KNOWLEDGE_CANDIDATE
            and event.payload.get("fact", {}).get("subject") == "猫"
            and event.payload.get("fact", {}).get("relation") == "REQUIRES"
            and event.payload.get("origin_input_event_id") is not None
            and system.learning._candidate_dependency(event.event_id) is not None
        ]
        self.assertTrue(derived_candidates)
        active_origins = system.learning._active_candidate_origin_ids(derived_candidates[0])
        self.assertTrue(active_origins)
        self.assertNotIn(
            f"{system.ledger.origin_namespace}:"
            + next(
                event.event_id for event in system.ledger.events
                if event.event_type is EpisodeEventType.SOURCE_ORIGIN
                and event.payload.get("source_id") == "mammal-a"
            ),
            active_origins,
        )
        self.assertNotIn(
            f"{system.ledger.origin_namespace}:"
            + next(
                event.event_id for event in system.ledger.events
                if event.event_type is EpisodeEventType.SOURCE_ORIGIN
                and event.payload.get("source_id") == "mammal-b"
            ),
            active_origins,
        )
        self.assertTrue(system.validate_integrity()["valid"])
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), system.validate_integrity())

    def test_source_withdrawal_reassesses_evidence_and_dependent_inference(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn(
            "猫属于动物。", source=EvidenceSource.EXTERNAL_MATERIAL, source_id="animal-A"
        )
        system.learning.learn(
            "猫属于动物。", source=EvidenceSource.EXTERNAL_MATERIAL, source_id="animal-B"
        )
        system.learning.learn(
            "动物需要水。", source=EvidenceSource.EXTERNAL_MATERIAL, source_id="water-A"
        )
        system.learning.learn(
            "动物需要水。", source=EvidenceSource.EXTERNAL_MATERIAL, source_id="water-B"
        )

        answer = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(answer["status"], "DERIVED")
        inference_id = answer["result_event_id"]
        receipt = system.learning.learn_from_inference(inference_id, "猫需要水。")
        self.assertIsNotNone(receipt.knowledge_event_id)

        original_candidates = [
            event.event_id for event in system.ledger.events
            if event.event_type is EpisodeEventType.KNOWLEDGE_CANDIDATE
            and event.payload["fact"]["subject"] == "猫"
            and event.payload["fact"]["relation"] == "IS_A"
            and event.payload["fact"]["object"] == "动物"
        ]
        result = system.learning.withdraw_source(
            "animal-A", source=EvidenceSource.EXTERNAL_MATERIAL,
            reason="source correction notice",
        )
        self.assertEqual(result["status"], "WITHDRAWN")
        with self.assertRaises(ValueError):
            system.learning.learn(
                "猫属于动物。",
                source=EvidenceSource.EXTERNAL_MATERIAL,
                source_id="animal-A",
            )
        self.assertEqual(len(result["changed_claims"]), 1)
        self.assertEqual(
            result["changed_claims"][0]["current_status"], "INSUFFICIENT"
        )
        self.assertTrue(all(
            candidate_id in {event.event_id for event in system.ledger.events}
            for candidate_id in original_candidates
        ))
        latest = system.learning._latest_reassessment(inference_id)
        self.assertIsNotNone(latest)
        self.assertEqual(latest.payload["current_status"], "UNVERIFIED")

        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), system.validate_integrity())
        animal_fact = next(
            fact for fact in restored.learning._knowledge_facts.values()
            if fact.subject == "猫" and fact.relation == "IS_A"
            and fact.object == "动物"
        )
        self.assertEqual(
            restored.learning.evidence_assessment_for(animal_fact).status.value,
            "INSUFFICIENT",
        )

        recovery = restored.learning.restore_source(
            "animal-A", source=EvidenceSource.EXTERNAL_MATERIAL,
            reason="source was revalidated",
        )
        self.assertEqual(recovery["status"], "ACTIVE")
        self.assertEqual(recovery["changed_claims"][0]["current_status"], "SUPPORTED")
        recovered_inference = restored.learning._latest_reassessment(inference_id)
        self.assertEqual(recovered_inference.payload["current_status"], "SUPPORTED")
        self.assertTrue(restored.validate_integrity()["valid"])

    def test_withdrawn_premise_origins_cannot_be_reintroduced_by_inference(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        for source_id, sentence in (
            ("animal-A", "猫属于动物。"),
            ("animal-B", "猫属于动物。"),
            ("water-A", "动物需要水。"),
            ("water-B", "动物需要水。"),
        ):
            system.learning.learn(
                sentence, source=EvidenceSource.EXTERNAL_MATERIAL, source_id=source_id
            )

        answer = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(answer["status"], "DERIVED")
        system.learning.learn_from_inference(
            answer["result_event_id"], "猫需要水。"
        )

        for source_id in ("animal-A", "animal-B", "water-A", "water-B"):
            system.learning.withdraw_source(
                source_id, source=EvidenceSource.EXTERNAL_MATERIAL,
                reason="upstream evidence withdrawn",
            )

        external = system.learning.learn(
            "猫需要水。",
            source=EvidenceSource.EXTERNAL_MATERIAL,
            source_id="conclusion-only",
        )
        self.assertEqual(external.evidence_assessment_status, "INSUFFICIENT")
        conclusion_fact = next(
            fact for fact in system.learning._knowledge_facts.values()
            if fact.subject == "猫" and fact.relation == "REQUIRES"
            and fact.object == "水" and fact.source != "query"
        )
        self.assertEqual(
            system.learning.evidence_assessment_for(conclusion_fact).status.value,
            "INSUFFICIENT",
        )
        self.assertTrue(system.validate_integrity()["valid"])

    def test_source_correction_keeps_old_history_and_adds_new_provenance(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        system.learning.learn(
            "猫属于动物。", source=EvidenceSource.EXTERNAL_MATERIAL, source_id="source-old"
        )
        receipt = system.learning.correct_source(
            "source-old",
            "猫属于哺乳动物。",
            replacement_source_id="source-corrected",
            source=EvidenceSource.EXTERNAL_MATERIAL,
            reason="the original statement was inaccurate",
        )
        self.assertIsNotNone(receipt.knowledge_event_id)
        source_events = [
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.SOURCE_STATUS_CHANGE
        ]
        self.assertEqual(len(source_events), 1)
        self.assertEqual(source_events[0].payload["status"], "WITHDRAWN")
        old_fact = next(
            fact for fact in system.learning._knowledge_facts.values()
            if fact.subject == "猫" and fact.relation == "IS_A"
            and fact.object == "动物"
        )
        self.assertEqual(
            system.learning.evidence_assessment_for(old_fact).status.value,
            "INSUFFICIENT",
        )
        self.assertTrue(system.validate_integrity()["valid"])


    def test_source_correction_reassesses_dependent_inference_and_separates_provenance(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        for source_id, sentence in (
            ("animal-A", "猫属于动物。"),
            ("animal-B", "猫属于动物。"),
            ("water-A", "动物需要水。"),
            ("water-B", "动物需要水。"),
        ):
            system.learning.learn(
                sentence, source=EvidenceSource.EXTERNAL_MATERIAL, source_id=source_id
            )

        answer = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(answer["status"], "DERIVED")
        inference_id = answer["result_event_id"]
        original_inference = system.ledger.get(inference_id)

        receipt = system.learning.correct_source(
            "animal-A",
            "猫不属于动物。",
            replacement_source_id="animal-A-corrected",
            source=EvidenceSource.EXTERNAL_MATERIAL,
            reason="the source issued a corrected statement",
        )
        self.assertIsNotNone(receipt.knowledge_event_id)

        # The old source remains in history but is no longer active. The
        # replacement is a separate source root and contradicts the remaining
        # independent support, so the dependent inference must be reassessed.
        self.assertEqual(
            system.learning._source_status_by_origin[
                system.learning._source_origin_events[
                    (EvidenceSource.EXTERNAL_MATERIAL.value, "animal-A")
                ]
            ],
            "WITHDRAWN",
        )
        replacement_candidate = system.ledger.get(receipt.knowledge_event_id)
        replacement_input = system.ledger.get(
            replacement_candidate.payload["origin_input_event_id"]
        )
        self.assertEqual(replacement_input.payload["source_id"], "animal-A-corrected")
        self.assertNotEqual(
            replacement_input.payload["source_origin_event_id"],
            system.learning._source_origin_events[
                (EvidenceSource.EXTERNAL_MATERIAL.value, "animal-A")
            ],
        )

        animal_fact = next(
            fact for fact in system.learning._knowledge_facts.values()
            if fact.subject == "猫" and fact.relation == "IS_A"
            and fact.object == "动物"
        )
        self.assertEqual(
            system.learning.evidence_assessment_for(animal_fact).status.value,
            "CONFLICTED",
        )
        latest = system.learning._latest_reassessment(inference_id)
        self.assertIsNotNone(latest)
        self.assertEqual(latest.payload["current_status"], "CONFLICTED")
        self.assertEqual(original_inference.payload["result_status"], "DERIVED")
        self.assertEqual(
            system.ledger.get(inference_id).payload["result_status"], "DERIVED"
        )

        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), system.validate_integrity())
        restored_latest = restored.learning._latest_reassessment(inference_id)
        self.assertEqual(restored_latest.payload["current_status"], "CONFLICTED")


    def test_shared_claim_diamond_reassesses_each_downstream_inference_once(self):
        system = LearningUnderstandingSystem(individual_id="person-A")
        for source_id, sentence in (
            ("animal-a", "猫属于动物。"),
            ("animal-b", "猫属于动物。"),
            ("water-a", "动物需要水。"),
            ("water-b", "动物需要水。"),
        ):
            system.learning.learn(sentence, source_id=source_id)

        # Two independently recorded inference events derive the same claim.
        first = system.understanding.answer_question("猫需要水吗？")
        second = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(first["status"], "DERIVED")
        self.assertEqual(second["status"], "DERIVED")
        first_id, second_id = first["result_event_id"], second["result_event_id"]
        first_receipt = system.learning.learn_from_inference(
            first_id, "猫需要水。"
        )
        second_receipt = system.learning.learn_from_inference(
            second_id, "猫需要水。"
        )
        self.assertTrue(first_receipt.added_to_knowledge)
        self.assertTrue(second_receipt.added_to_knowledge)

        # A later inference consumes the two independently derived candidates
        # as alternative premises for the same claim.
        downstream = system.understanding.answer_question("猫需要水吗？")
        self.assertEqual(downstream["status"], "DERIVED")
        downstream_id = downstream["result_event_id"]

        # A contradiction changes the shared upstream claim. The cascade
        # must update both upstream inferences, then visit the shared downstream
        # claim once rather than appending duplicate downstream assessments.
        system.learning.learn("猫不属于动物。", source_id="animal-refutation")

        for inference_id in (first_id, second_id):
            latest = system.learning._latest_reassessment(inference_id)
            self.assertIsNotNone(latest)
            self.assertEqual(latest.payload["current_status"], "CONFLICTED")

        downstream_rows = [
            event for event in system.ledger.events
            if event.event_type is EpisodeEventType.REASSESSMENT
            and event.payload.get("inference_event_id") == downstream_id
        ]
        self.assertEqual(len(downstream_rows), 1)
        self.assertEqual(downstream_rows[0].payload["current_status"], "CONFLICTED")
        self.assertEqual(
            set(downstream_rows[0].payload["dependency_inference_event_ids"]),
            {first_id, second_id},
        )

        integrity = system.validate_integrity()
        self.assertTrue(integrity["valid"], integrity)
        restored = LearningUnderstandingSystem.from_json(
            system.to_json(), individual_id="person-A"
        )
        self.assertEqual(restored.validate_integrity(), integrity)

if __name__ == "__main__":
    unittest.main()
