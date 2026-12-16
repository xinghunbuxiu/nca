import unittest

from nca.cognitive_session import CognitiveInteractionSession
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.episode_memory import EpisodeEventType, EpisodeLedger
from nca.learning_understanding import LearningUnderstandingSystem
from nca.referential_interpretation import ReferenceAttempt
from nca.symbol_grounding import GroundingExposure


class ReferencePropositionPipelineBoundary106Tests(unittest.TestCase):
    def make_pipeline(self):
        ledger = EpisodeLedger(origin_namespace="prototype-106-test")
        interaction = CognitiveInteractionSession(ledger=ledger)
        interaction.record_perception(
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
        system = LearningUnderstandingSystem(ledger, individual_id="individual-1")
        receipt = system.learning.learn(
            "杯子位于厨房", source_id="input-cup-kitchen"
        )
        return ledger, resolution, reference_event, receipt

    def test_reference_resolution_and_text_learning_remain_separate(self):
        ledger, resolution, reference_event, receipt = self.make_pipeline()
        self.assertEqual(resolution.status, "RESOLVED")
        input_event = ledger.get(receipt.input_event_id)
        self.assertEqual(input_event.event_type, EpisodeEventType.INPUT)
        self.assertNotIn(reference_event.event_id, input_event.parent_event_ids)

    def test_parsed_fact_keeps_lexical_subject_without_concept_reference(self):
        ledger, _, _, receipt = self.make_pipeline()
        parse_event = ledger.get(receipt.parse_event_id)
        self.assertEqual(parse_event.payload["parsed_fact"]["subject"], "杯子")
        self.assertNotIn("concept_id", parse_event.payload["parsed_fact"])
        self.assertNotIn("entity_id", parse_event.payload["parsed_fact"])
        self.assertNotIn("reference_attempt_id", parse_event.payload)

    def test_knowledge_candidate_does_not_inherit_reference_binding(self):
        ledger, _, reference_event, receipt = self.make_pipeline()
        candidate = ledger.get(receipt.knowledge_event_id)
        self.assertEqual(candidate.event_type, EpisodeEventType.KNOWLEDGE_CANDIDATE)
        self.assertNotIn(reference_event.event_id, candidate.parent_event_ids)
        self.assertEqual(candidate.payload["fact"]["subject"], "杯子")
        self.assertNotIn("resolved_concept_id", candidate.payload)
        self.assertNotIn("candidate_concept_ids", candidate.payload)

    def test_one_local_concept_can_be_grounded_to_two_distinct_signals(self):
        ledger = EpisodeLedger(origin_namespace="prototype-106-alias-test")
        interaction = CognitiveInteractionSession(ledger=ledger)
        interaction.record_perception(
            PerceptualObservation("p1", 1, ("round",), (0.0, 0.0)),
            ConceptAssignment("p1", "CREATED", "concept-one", ()),
        )
        for signal in ("cup-signal", "drinking-vessel-signal"):
            for index, context in enumerate(("kitchen", "table", "market"), start=1):
                interaction.receive_symbol(GroundingExposure(
                    f"{signal}-{index}", signal, ("concept-one",), context
                ))
        first, _ = interaction.interpret_reference(
            ReferenceAttempt("first-reference", "cup-signal", ("concept-one",), "scene")
        )
        second, _ = interaction.interpret_reference(
            ReferenceAttempt("second-reference", "drinking-vessel-signal", ("concept-one",), "scene")
        )
        self.assertEqual(first.status, "RESOLVED")
        self.assertEqual(second.status, "RESOLVED")
        self.assertEqual(first.concept_id, second.concept_id)

    def test_ledger_round_trip_preserves_both_unconnected_event_chains(self):
        ledger, _, reference_event, receipt = self.make_pipeline()
        restored = EpisodeLedger.from_json(ledger.to_json())
        self.assertEqual(restored.to_json(), ledger.to_json())
        self.assertEqual(restored.get(reference_event.event_id), reference_event)
        self.assertEqual(restored.get(receipt.input_event_id), ledger.get(receipt.input_event_id))


if __name__ == "__main__":
    unittest.main()
