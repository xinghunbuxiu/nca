import unittest

from nca.clarification import PerceivedCandidatePosition, PointingObservation
from nca.cognitive_session import CognitiveInteractionSession
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.referential_interpretation import ReferenceAttempt
from nca.evidence_assessment import EvidenceKind, EvidencePolarity, EvidenceStatus
from nca.symbol_grounding import GroundingExposure
from nca.proposition_grounding import MeasurementOperator, ObservableProposition, PerceptualMeasurement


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

    def test_gesture_is_provisional_and_direct_perception_can_refute_it(self):
        session = self.make_session_with_two_concepts()
        initial, attempt_event = session.interpret_reference(ReferenceAttempt(
            "attempt-evidence", "unknown-word", ("concept-1", "concept-2"), "scene"
        ))
        self.assertEqual(initial.status, "UNRESOLVED")
        session.request_clarification("attempt-evidence", "question-evidence")
        result, gesture_event, interpretation_event = session.observe_pointing(
            PointingObservation(
                "gesture-evidence", "question-evidence", "scene",
                (0.0, 0.0), (1.0, 0.0),
                (
                    PerceivedCandidatePosition("concept-1", (3.0, 0.0)),
                    PerceivedCandidatePosition("concept-2", (3.0, 2.0)),
                ),
            )
        )
        self.assertEqual(result.concept_id, "concept-1")
        self.assertEqual(interpretation_event.payload["certainty"], "PROVISIONAL")
        claim_id = "reference-target:attempt-evidence:concept-1"
        self.assertEqual(session.evidence.assess(claim_id).status, EvidenceStatus.INSUFFICIENT)
        session.record_perception(
            PerceptualObservation("p-later", 3, ("rough", "heavy"), (3.0, 0.0), (PerceptualMeasurement("surface_temperature", 20.0, "degC", 0.95),)),
            ConceptAssignment("p-later", "ASSIGNED", "concept-2", ()),
        )
        assessment, reassessment = session.record_direct_evidence(
            attempt_id="attempt-evidence", concept_id="concept-1",
            observation_id="p-later", evidence_id="direct-refutation",
            proposition=ObservableProposition("surface_temperature", MeasurementOperator.GREATER_THAN, 35.0, "degC"),
        )
        self.assertEqual(assessment.status, EvidenceStatus.CONFLICTED)
        self.assertIn(gesture_event.event_id, session.ledger.get(
            "evidence:gesture:gesture-evidence"
        ).parent_event_ids)
        self.assertIn(attempt_event.event_id, reassessment.parent_event_ids)
        self.assertEqual(session.ledger.get("reference:attempt-evidence"), attempt_event)
        restored = type(session.ledger).from_json(session.ledger.to_json())
        self.assertEqual(restored.to_json(), session.ledger.to_json())

    def test_repeated_relay_of_gesture_uses_one_dependence_group(self):
        from nca.evidence_assessment import ClaimEvidence, EvidenceKind
        session = self.make_session_with_two_concepts()
        for evidence_id, source_id in (("relay-1", "person-B"), ("relay-2", "person-C")):
            session.evidence.observe(ClaimEvidence(
                evidence_id=evidence_id, claim_id="claim-relayed-gesture",
                source_id=source_id, origin_event_ids=("gesture:original-event",),
                kind=EvidenceKind.COMMUNICATION,
                polarity=EvidencePolarity.SUPPORTS,
            ))
        assessment = session.evidence.assess("claim-relayed-gesture")
        self.assertEqual(assessment.supporting_groups, 1)
        self.assertEqual(assessment.status, EvidenceStatus.INSUFFICIENT)

    def test_communication_relay_preserves_origin_across_three_individuals(self):
        person_a = CognitiveInteractionSession()
        person_b = CognitiveInteractionSession()
        person_c = CognitiveInteractionSession()
        person_a.record_perception(
            PerceptualObservation("a-observation", 1, ("red", "round"), (0.0, 0.0)),
            ConceptAssignment("a-observation", "CREATED", "a-concept", ()),
        )
        proposition = ObservableProposition("temperature", MeasurementOperator.GREATER_THAN, 15.0, "degC")
        outgoing_a = person_a.prepare_communication(
            message_id="a-to-b", content_signature="claim-red",
            source_event_ids=("perception:a-observation",), claim_proposition=proposition,
        )
        received_b = person_b.record_received_communication(
            message_id="b-from-a", sender_id="person-A",
            content_signature="claim-red",
            origin_event_ids=person_a.ledger.evidence_origin_ids(outgoing_a.event_id),
            claim_proposition=proposition,
        )
        outgoing_b = person_b.prepare_communication(
            message_id="b-to-c", content_signature="claim-red",
            source_event_ids=(received_b.event_id,), claim_proposition=proposition,
        )
        received_c = person_c.record_received_communication(
            message_id="c-from-b", sender_id="person-B",
            content_signature="claim-red",
            origin_event_ids=person_b.ledger.evidence_origin_ids(outgoing_b.event_id),
            claim_proposition=proposition,
        )
        self.assertEqual(
            person_c.ledger.evidence_origin_ids(received_c.event_id),
            (f"{person_a.ledger.origin_namespace}:perception:a-observation",),
        )
        person_c.record_perception(
            PerceptualObservation("c-local-observation", 1, ("warm",), (0.0, 0.0)),
            ConceptAssignment("c-local-observation", "CREATED", "c-concept", ()),
        )
        assessment, evidence_event = person_c.record_communicated_evidence(
            communication_event_id=received_c.event_id,
            claim_id="claim-red", evidence_id="c-evidence",
            observation_id="c-local-observation",
        )
        self.assertEqual(assessment.status, EvidenceStatus.INSUFFICIENT)
        self.assertEqual(evidence_event.payload["judgment"], "UNDETERMINED")
        self.assertIn(received_c.event_id, evidence_event.parent_event_ids)

    def test_two_routes_from_same_origin_do_not_become_independent(self):
        person_a = CognitiveInteractionSession()
        person_b = CognitiveInteractionSession()
        person_c = CognitiveInteractionSession()
        person_a.record_perception(
            PerceptualObservation("origin-observation", 1, ("warm",), (0.0, 0.0)),
            ConceptAssignment("origin-observation", "CREATED", "concept-A", ()),
        )
        proposition = ObservableProposition("temperature", MeasurementOperator.GREATER_THAN, 15.0, "degC")
        first_message = person_a.prepare_communication(
            message_id="route-one", content_signature="same-claim",
            source_event_ids=("perception:origin-observation",), claim_proposition=proposition,
        )
        second_message = person_a.prepare_communication(
            message_id="route-two", content_signature="same-claim",
            source_event_ids=("perception:origin-observation",), claim_proposition=proposition,
        )
        first_received = person_c.record_received_communication(
            message_id="receive-one", sender_id="person-A",
            content_signature="same-claim",
            origin_event_ids=person_a.ledger.evidence_origin_ids(first_message.event_id),
            claim_proposition=proposition,
        )
        second_received = person_c.record_received_communication(
            message_id="receive-two", sender_id="person-A-via-B",
            content_signature="same-claim",
            origin_event_ids=person_a.ledger.evidence_origin_ids(second_message.event_id),
            claim_proposition=proposition,
        )
        person_c.record_perception(
            PerceptualObservation("c-local", 1, ("warm",), (0.0, 0.0),
                (PerceptualMeasurement("temperature", 22.0, "degC", 0.95),)),
            ConceptAssignment("c-local", "CREATED", "c-concept", ()),
        )
        person_c.record_communicated_evidence(
            communication_event_id=first_received.event_id, claim_id="same-claim",
            evidence_id="route-evidence-1", observation_id="c-local",
        )
        assessment, _ = person_c.record_communicated_evidence(
            communication_event_id=second_received.event_id, claim_id="same-claim",
            evidence_id="route-evidence-2", observation_id="c-local",
        )
        self.assertEqual(assessment.supporting_groups, 1)
        self.assertEqual(assessment.status, EvidenceStatus.INSUFFICIENT)

    def test_relay_can_add_local_observation_without_losing_upstream_origin(self):
        person_a = CognitiveInteractionSession()
        person_b = CognitiveInteractionSession()
        person_c = CognitiveInteractionSession()
        person_a.record_perception(
            PerceptualObservation("a-source", 1, ("bright",), (0.0, 0.0)),
            ConceptAssignment("a-source", "CREATED", "concept-A", ()),
        )
        outgoing_a = person_a.prepare_communication(
            message_id="a-to-b-with-source", content_signature="shared-claim",
            source_event_ids=("perception:a-source",),
        )
        received_b = person_b.record_received_communication(
            message_id="b-receive-a", sender_id="person-A",
            content_signature="shared-claim",
            origin_event_ids=person_a.ledger.evidence_origin_ids(outgoing_a.event_id),
        )
        person_b.record_perception(
            PerceptualObservation("b-source", 1, ("bright",), (1.0, 0.0)),
            ConceptAssignment("b-source", "CREATED", "concept-B", ()),
        )
        outgoing_b = person_b.prepare_communication(
            message_id="b-to-c-combined", content_signature="shared-claim",
            source_event_ids=(received_b.event_id, "perception:b-source"),
        )
        received_c = person_c.record_received_communication(
            message_id="c-receive-combined", sender_id="person-B",
            content_signature="shared-claim",
            origin_event_ids=person_b.ledger.evidence_origin_ids(outgoing_b.event_id),
        )
        self.assertEqual(
            person_c.ledger.evidence_origin_ids(received_c.event_id),
            tuple(sorted((f"{person_a.ledger.origin_namespace}:perception:a-source", f"{person_b.ledger.origin_namespace}:perception:b-source"))),
        )

    def test_outgoing_communication_requires_local_source_events(self):
        session = CognitiveInteractionSession()
        with self.assertRaises(KeyError):
            session.prepare_communication(
                message_id="forged", content_signature="claim",
                source_event_ids=("invented-origin",),
            )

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

    def test_communicated_proposition_is_carried_and_checked_only_against_local_perception(self):
        sender = CognitiveInteractionSession()
        receiver = CognitiveInteractionSession()
        proposition = ObservableProposition(
            "surface_temperature", MeasurementOperator.GREATER_THAN, 35.0, "degC"
        )
        sender.record_perception(
            PerceptualObservation("sender-observation", 1, ("warm",), (0.0, 0.0)),
            ConceptAssignment("sender-observation", "CREATED", "sender-concept", ()),
        )
        outgoing = sender.prepare_communication(
            message_id="temperature-claim", content_signature="claim-35c",
            source_event_ids=("perception:sender-observation",),
            claim_proposition=proposition,
        )
        received = receiver.record_received_communication(
            message_id="received-temperature-claim", sender_id="sender",
            content_signature="claim-35c",
            origin_event_ids=sender.ledger.evidence_origin_ids(outgoing.event_id),
            claim_proposition=proposition,
        )
        self.assertEqual(received.payload["claim_proposition"], proposition.to_dict())
        receiver.record_perception(
            PerceptualObservation(
                "receiver-observation", 1, ("warm",), (1.0, 0.0),
                (PerceptualMeasurement("surface_temperature", 38.0, "degC", 0.95, "visual"),
                 PerceptualMeasurement("surface_temperature", 37.0, "degC", 0.92, "tactile")),
            ),
            ConceptAssignment("receiver-observation", "CREATED", "receiver-concept", ()),
        )
        assessment, event = receiver.record_communicated_evidence(
            communication_event_id=received.event_id, claim_id="claim-35c",
            evidence_id="receiver-check", observation_id="receiver-observation",
        )
        self.assertEqual(event.payload["judgment"], EvidencePolarity.SUPPORTS.value)
        self.assertEqual(event.payload["cross_modal_status"], "CONVERGENT_SUPPORT")
        self.assertEqual(len(event.payload["modality_judgments"]), 2)
        self.assertEqual(assessment.supporting_groups, 1)
        self.assertEqual(
            event.payload["origin_event_ids"],
            [f"{receiver.ledger.origin_namespace}:perception:receiver-observation"],
        )
        self.assertNotIn(
            f"{sender.ledger.origin_namespace}:perception:sender-observation",
            event.payload["origin_event_ids"],
        )


    def test_claim_id_cannot_merge_different_communicated_propositions(self):
        receiver = CognitiveInteractionSession()
        first = ObservableProposition(
            "surface_temperature", MeasurementOperator.GREATER_THAN, 35.0, "degC"
        )
        contradictory = ObservableProposition(
            "surface_temperature", MeasurementOperator.LESS_THAN, 10.0, "degC"
        )
        for message_id, proposition in (("claim-one", first), ("claim-two", contradictory)):
            receiver.record_received_communication(
                message_id=message_id, sender_id=f"sender-{message_id}",
                content_signature=message_id, origin_event_ids=(),
                claim_proposition=proposition,
            )
        receiver.record_perception(
            PerceptualObservation(
                "local-measurement", 1, ("warm",), (0.0, 0.0),
                (PerceptualMeasurement("surface_temperature", 38.0, "degC", 0.95),),
            ),
            ConceptAssignment("local-measurement", "CREATED", "local-concept", ()),
        )
        receiver.record_communicated_evidence(
            communication_event_id="communication-in:claim-one",
            claim_id="same-claim-id", evidence_id="evidence-one",
            observation_id="local-measurement",
        )
        with self.assertRaisesRegex(ValueError, "different communicated proposition"):
            receiver.record_communicated_evidence(
                communication_event_id="communication-in:claim-two",
                claim_id="same-claim-id", evidence_id="evidence-two",
                observation_id="local-measurement",
            )
        self.assertEqual(
            receiver.evidence.assess("same-claim-id").supporting_groups, 1
        )

    def test_cross_modal_conflict_is_unknown_and_not_added_as_evidence(self):
        session = CognitiveInteractionSession()
        proposition = ObservableProposition("surface_temperature", MeasurementOperator.GREATER_THAN, 35.0, "degC")
        session.record_perception(
            PerceptualObservation("cross-conflict", 1, ("surface",), (0.0, 0.0), (
                PerceptualMeasurement("surface_temperature", 38.0, "degC", 0.95, "visual"),
                PerceptualMeasurement("surface_temperature", 20.0, "degC", 0.95, "tactile"),
            )),
            ConceptAssignment("cross-conflict", "CREATED", "surface", ()),
        )
        assessment, event = session._assess_local_perception(
            claim_id="hot-surface", evidence_id="conflict", observation_id="cross-conflict",
            proposition=proposition, kind=EvidenceKind.DIRECT_PERCEPTION,
        )
        self.assertEqual(event.payload["cross_modal_status"], "CROSS_MODAL_CONFLICT")
        self.assertEqual(event.payload["judgment"], "UNDETERMINED")
        self.assertEqual(assessment.supporting_groups, 0)
        self.assertEqual(assessment.refuting_groups, 0)

    def test_cross_modal_agreement_creates_only_one_origin_group(self):
        session = CognitiveInteractionSession()
        proposition = ObservableProposition("surface_temperature", MeasurementOperator.GREATER_THAN, 35.0, "degC")
        session.record_perception(
            PerceptualObservation("cross-agree", 1, ("surface",), (0.0, 0.0), (
                PerceptualMeasurement("surface_temperature", 38.0, "degC", 0.95, "visual"),
                PerceptualMeasurement("surface_temperature", 37.0, "degC", 0.95, "tactile"),
            )),
            ConceptAssignment("cross-agree", "CREATED", "surface", ()),
        )
        assessment, event = session._assess_local_perception(
            claim_id="hot-surface", evidence_id="agreement", observation_id="cross-agree",
            proposition=proposition, kind=EvidenceKind.DIRECT_PERCEPTION,
        )
        self.assertEqual(event.payload["cross_modal_status"], "CONVERGENT_SUPPORT")
        self.assertEqual(assessment.supporting_groups, 1)
        self.assertEqual(len(event.payload["modality_judgments"]), 2)

if __name__ == "__main__":
    unittest.main()
