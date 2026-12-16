import unittest
from nca.cognitive_session import CognitiveInteractionSession
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.episode_memory import EpisodeEventType, EpisodeLedger, EvidenceSource
from nca.learning_understanding import LearningUnderstandingSystem
from nca.referential_interpretation import ReferenceAttempt
from nca.symbol_grounding import GroundingExposure

class ReferenceAnnotationEventBoundary107Tests(unittest.TestCase):
    def make_pipeline(self):
        ledger = EpisodeLedger(origin_namespace="prototype-107-test")
        interaction = CognitiveInteractionSession(ledger=ledger)
        perception = interaction.record_perception(
            PerceptualObservation("p-cup", 1, ("round", "handle"), (1.0, 2.0)),
            ConceptAssignment("p-cup", "CREATED", "temporary-cup", ()),
        )
        for index, context in enumerate(("kitchen", "table", "market"), start=1):
            interaction.receive_symbol(GroundingExposure(
                f"cup-{index}", "cup-signal", ("temporary-cup",), context
            ))
        resolution, reference_event = interaction.interpret_reference(
            ReferenceAttempt("ref-cup", "cup-signal", ("temporary-cup",), "scene-A")
        )
        learning = LearningUnderstandingSystem(ledger, individual_id="individual-1")
        receipt = learning.learning.learn("杯子位于厨房", source_id="text-source")
        parse_event = ledger.get(receipt.parse_event_id)
        annotation = ledger.append(
            event_id="annotation:ref-cup",
            event_type=EpisodeEventType.INTERPRETATION,
            source=EvidenceSource.INTERNAL_INFERENCE,
            payload={
                "interpretation_kind": "REFERENCE_ANNOTATION",
                "status": resolution.status,
                "raw_subject": parse_event.payload["parsed_fact"]["subject"],
                "reference_attempt_event_id": reference_event.event_id,
                "signal_signature": resolution.signal_signature,
                "context_signature": resolution.context_signature,
                "resolved_concept_id": resolution.concept_id,
                "candidate_concept_ids": list(resolution.candidate_concept_ids),
                "certainty": "PROVISIONAL" if resolution.concept_id else "UNRESOLVED",
                "proposition_truth_effect": "NONE",
            },
            parent_event_ids=(parse_event.event_id, reference_event.event_id),
        )
        return ledger, learning, receipt, perception.event, reference_event, parse_event, annotation

    def test_annotation_connects_parse_and_reference_without_mutating_fact(self):
        ledger, _, _, _, reference, parsed, annotation = self.make_pipeline()
        self.assertEqual(annotation.event_type, EpisodeEventType.INTERPRETATION)
        self.assertEqual(set(annotation.parent_event_ids), {parsed.event_id, reference.event_id})
        self.assertEqual(parsed.payload["parsed_fact"]["subject"], "杯子")
        self.assertNotIn("resolved_concept_id", parsed.payload["parsed_fact"])
        self.assertNotIn("concept_id", parsed.payload["parsed_fact"])

    def test_annotation_does_not_become_an_evidence_origin(self):
        ledger, _, receipt, perception, reference, _, annotation = self.make_pipeline()
        self.assertEqual(ledger.evidence_origin_ids(annotation.event_id), ())
        self.assertTrue(ledger.evidence_origin_ids(receipt.input_event_id))
        self.assertTrue(ledger.evidence_origin_ids(perception.event_id))
        self.assertEqual(ledger.evidence_origin_ids(reference.event_id), ())
        self.assertNotEqual(set(ledger.evidence_origin_ids(receipt.input_event_id)),
                            set(ledger.evidence_origin_ids(perception.event_id)))

    def test_annotation_is_provenance_link_not_truth_support(self):
        _, _, _, _, _, _, annotation = self.make_pipeline()
        payload = annotation.payload
        self.assertEqual(payload["interpretation_kind"], "REFERENCE_ANNOTATION")
        self.assertEqual(payload["proposition_truth_effect"], "NONE")
        self.assertEqual(payload["certainty"], "PROVISIONAL")
        self.assertEqual(payload["resolved_concept_id"], "temporary-cup")

    def test_annotation_round_trip_keeps_both_parent_chains(self):
        ledger, _, _, _, reference, parsed, annotation = self.make_pipeline()
        restored = EpisodeLedger.from_json(ledger.to_json())
        copy = restored.get(annotation.event_id)
        self.assertEqual(copy.parent_event_ids, annotation.parent_event_ids)
        self.assertEqual(restored.get(reference.event_id), reference)
        self.assertEqual(restored.get(parsed.event_id), parsed)
        self.assertEqual(restored.evidence_origin_ids(annotation.event_id), ())

    def test_annotation_event_does_not_invalidate_learning_integrity(self):
        _, learning, _, _, _, _, _ = self.make_pipeline()
        self.assertTrue(learning.validate_integrity()["valid"])

if __name__ == "__main__":
    unittest.main()
