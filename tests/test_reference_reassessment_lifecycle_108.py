import unittest

from nca.cognitive_session import CognitiveInteractionSession
from nca.concept_formation import ConceptAssignment, PerceptualObservation
from nca.referential_interpretation import ReferenceAttempt
from nca.symbol_grounding import GroundingExposure


class ReferenceReassessmentLifecycle108Tests(unittest.TestCase):
    def make_session(self):
        session = CognitiveInteractionSession()
        for observation_id, concept_id, features, position in (
            ("p-cup", "concept-cup", ("round", "handle"), (0.0, 0.0)),
            ("p-bowl", "concept-bowl", ("round", "open"), (2.0, 0.0)),
        ):
            session.record_perception(
                PerceptualObservation(observation_id, 1, features, position),
                ConceptAssignment(observation_id, "CREATED", concept_id, ()),
            )
        return session

    def expose(self, session, prefix, concept_id, contexts):
        for index, context in enumerate(contexts, start=1):
            session.receive_symbol(GroundingExposure(
                f"{prefix}-{index}", "signal-vessel", (concept_id,), context
            ))

    def test_unresolved_then_resolved_is_append_only_and_keeps_original_snapshot(self):
        session = self.make_session()
        initial, original = session.interpret_reference(ReferenceAttempt(
            "attempt-108-a", "signal-vessel", ("concept-cup",), "scene-at-t0"
        ))
        self.assertEqual(initial.status, "UNRESOLVED")
        self.assertEqual(original.payload["status"], "UNRESOLVED")

        self.expose(session, "cup-learning", "concept-cup", ("home", "kitchen", "market"))
        revised, event = session.reassess_reference("attempt-108-a")

        self.assertEqual(revised.status, "RESOLVED")
        self.assertEqual(event.event_type.value, "REASSESSMENT")
        self.assertEqual(session.ledger.get(original.event_id), original)
        self.assertEqual(session.ledger.get(original.event_id).payload["status"], "UNRESOLVED")
        self.assertEqual(event.parent_event_ids[0], original.event_id)
        self.assertEqual(
            set(event.parent_event_ids[1:]),
            {f"communication:cup-learning-{i}" for i in range(1, 4)},
        )
        self.assertGreater(event.sequence, max(
            session.ledger.get(f"communication:cup-learning-{i}").sequence
            for i in range(1, 4)
        ))

    def test_reassessment_versions_are_preserved_without_rewriting_prior_result(self):
        session = self.make_session()
        first, original = session.interpret_reference(ReferenceAttempt(
            "attempt-108-b", "signal-vessel", ("concept-cup", "concept-bowl"), "scene"
        ))
        self.assertEqual(first.status, "UNRESOLVED")

        self.expose(session, "cup-learning", "concept-cup", ("home", "kitchen", "market"))
        resolved, revision_1 = session.reassess_reference("attempt-108-b")
        self.assertEqual(resolved.status, "RESOLVED")

        self.expose(session, "bowl-learning", "concept-bowl", ("office", "garden", "station"))
        ambiguous, revision_2 = session.reassess_reference("attempt-108-b")
        self.assertEqual(ambiguous.status, "AMBIGUOUS")

        self.assertEqual(session.ledger.get(original.event_id).payload["status"], "UNRESOLVED")
        self.assertEqual(session.ledger.get(revision_1.event_id).payload["status"], "RESOLVED")
        self.assertEqual(session.ledger.get(revision_2.event_id).payload["status"], "AMBIGUOUS")
        self.assertNotIn(revision_1.event_id, revision_2.parent_event_ids)
        self.assertIn(original.event_id, revision_1.parent_event_ids)
        self.assertIn(original.event_id, revision_2.parent_event_ids)

    def test_reassessment_does_not_turn_later_learning_into_original_observation(self):
        session = self.make_session()
        initial, original = session.interpret_reference(ReferenceAttempt(
            "attempt-108-c", "signal-vessel", ("concept-cup",), "scene-at-t0"
        ))
        self.assertEqual(initial.status, "UNRESOLVED")
        self.assertEqual(original.parent_event_ids, ("perception:p-cup",))

        self.expose(session, "cup-learning", "concept-cup", ("later-1", "later-2", "later-3"))
        _, revision = session.reassess_reference("attempt-108-c")

        self.assertEqual(original.parent_event_ids, ("perception:p-cup",))
        self.assertNotIn("communication:cup-learning-1", original.parent_event_ids)
        self.assertTrue(all(parent.startswith("communication:cup-learning-")
                            for parent in revision.parent_event_ids[1:]))
        self.assertEqual(original.payload["context_signature"], "scene-at-t0")

    def test_event_sequence_orders_records_but_reassessment_has_no_cognitive_time_snapshot(self):
        session = self.make_session()
        _, original = session.interpret_reference(ReferenceAttempt(
            "attempt-108-d", "signal-vessel", ("concept-cup",), "scene"
        ))
        self.expose(session, "cup-learning", "concept-cup", ("a", "b", "c"))
        _, revision = session.reassess_reference("attempt-108-d")

        self.assertLess(original.sequence, revision.sequence)
        self.assertNotIn("cognitive_time", original.payload)
        self.assertNotIn("cognitive_time", revision.payload)
        self.assertNotIn("reassessment_tick", revision.payload)

    def test_ledger_round_trip_preserves_reassessment_history(self):
        session = self.make_session()
        _, original = session.interpret_reference(ReferenceAttempt(
            "attempt-108-e", "signal-vessel", ("concept-cup",), "scene"
        ))
        self.expose(session, "cup-learning", "concept-cup", ("a", "b", "c"))
        _, revision = session.reassess_reference("attempt-108-e")

        restored = type(session.ledger).from_json(session.ledger.to_json())
        self.assertEqual(restored.get(original.event_id), original)
        self.assertEqual(restored.get(revision.event_id), revision)
        self.assertEqual(restored.to_json(), session.ledger.to_json())


if __name__ == "__main__":
    unittest.main()
