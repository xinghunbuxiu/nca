import unittest

from nca.clarification import PerceivedCandidatePosition, PointingObservation
from nca.cognitive_session import CognitiveInteractionSession
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.referential_interpretation import ReferenceAttempt
from nca.symbol_grounding import GroundingExposure


class CognitiveInteractionSessionTests(unittest.TestCase):
    def make_session_with_two_concepts(self):
        session = CognitiveInteractionSession()
        perceptions = (
            (PerceptualObservation("p1", 1, ("round", "red"), (0.0, 0.0)), "concept-1"),
            (PerceptualObservation("p2", 2, ("square", "blue"), (8.0, 0.0)), "concept-2"),
        )
        for observation, concept_id in perceptions:
            assignment = ConceptAssignment(
                observation.observation_id, "CREATED", concept_id, ()
            )
            session.record_perception(observation, assignment)
        return session

    def test_end_to_end_uncertainty_clarification_and_provenance(self):
        session = self.make_session_with_two_concepts()
        for signal, concept, prefix in (
            ("word-X", "concept-1", "a"),
            ("word-X", "concept-1", "b"),
            ("word-X", "concept-1", "c"),
            ("word-X", "concept-2", "d"),
        ):
            assessment, _ = session.receive_symbol(GroundingExposure(
                prefix, signal, (concept,), f"context-{prefix}"
            ))
        self.assertEqual(assessment.status, "AMBIGUOUS")

        resolution, attempt_event = session.interpret_reference(ReferenceAttempt(
            "attempt-1", "word-X", ("concept-1", "concept-2"), "new-scene"
        ))
        self.assertEqual(resolution.status, "AMBIGUOUS")
        request, request_event = session.request_clarification("attempt-1", "question-1")
        self.assertEqual(request.reason, "AMBIGUOUS")
        self.assertIsNotNone(request_event)

        result, gesture_event, interpretation_event = session.observe_pointing(
            PointingObservation(
                "gesture-1", "question-1", "new-scene",
                (0.0, 0.0), (1.0, 0.0),
                (
                    PerceivedCandidatePosition("concept-1", (3.0, 0.1)),
                    PerceivedCandidatePosition("concept-2", (2.0, 2.0)),
                ),
            )
        )
        self.assertEqual(result.status, "CLARIFIED")
        self.assertEqual(result.concept_id, "concept-1")
        self.assertEqual(gesture_event.parent_event_ids, (request_event.event_id,))
        self.assertEqual(
            interpretation_event.parent_event_ids,
            (attempt_event.event_id, gesture_event.event_id),
        )
        restored = type(session.ledger).from_json(session.ledger.to_json())
        self.assertEqual(restored.to_json(), session.ledger.to_json())

    def test_unresolved_attempt_is_reassessed_without_overwriting_original(self):
        session = self.make_session_with_two_concepts()
        initial, _ = session.interpret_reference(ReferenceAttempt(
            "attempt-2", "new-word", ("concept-1",), "scene"
        ))
        self.assertEqual(initial.status, "UNRESOLVED")
        original_event = session.ledger.get("reference:attempt-2")
        for index, context in enumerate(("home", "garden", "market"), start=1):
            session.receive_symbol(GroundingExposure(
                f"new-{index}", "new-word", ("concept-1",), context
            ))
        revised, revision_event = session.reassess_reference("attempt-2")
        self.assertEqual(revised.status, "RESOLVED")
        self.assertEqual(revision_event.event_type.value, "REASSESSMENT")
        self.assertEqual(session.ledger.get("reference:attempt-2"), original_event)
        self.assertIn("reference:attempt-2", revision_event.parent_event_ids)

    def test_perception_must_be_recorded_before_communication_uses_concept(self):
        session = CognitiveInteractionSession()
        with self.assertRaises(ValueError):
            session.receive_symbol(GroundingExposure(
                "e1", "word", ("unknown-concept",), "scene"
            ))

    def test_assignment_must_match_perceptual_observation(self):
        session = CognitiveInteractionSession()
        observation = PerceptualObservation("p1", 1, ("red",), (0.0, 0.0))
        assignment = ConceptAssignment("wrong-id", "CREATED", "concept-1", ())
        with self.assertRaises(ValueError):
            session.record_perception(observation, assignment)

    def test_already_resolved_reference_does_not_create_clarification_event(self):
        session = self.make_session_with_two_concepts()
        for index, context in enumerate(("home", "garden", "market"), start=1):
            session.receive_symbol(GroundingExposure(
                f"e{index}", "word", ("concept-1",), context
            ))
        resolution, _ = session.interpret_reference(ReferenceAttempt(
            "attempt-3", "word", ("concept-1",), "new-scene"
        ))
        self.assertEqual(resolution.status, "RESOLVED")
        request, event = session.request_clarification("attempt-3", "question-3")
        self.assertIsNone(request)
        self.assertIsNone(event)

    def test_duplicate_attempt_is_rejected(self):
        session = self.make_session_with_two_concepts()
        attempt = ReferenceAttempt("attempt-4", "unknown", ("concept-1",), "scene")
        session.interpret_reference(attempt)
        with self.assertRaises(ValueError):
            session.interpret_reference(attempt)


if __name__ == "__main__":
    unittest.main()
