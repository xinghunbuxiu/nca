import unittest

from nca.clarification import (
    ClarificationProtocol,
    PerceivedCandidatePosition,
    PointingObservation,
)
from nca.referential_interpretation import ReferenceResolution


def resolution(status="AMBIGUOUS", candidates=("c1", "c2")):
    return ReferenceResolution(
        attempt_id="attempt-1",
        signal_signature="signal-x",
        context_signature="scene-a",
        status=status,
        concept_id=None,
        candidate_concept_ids=candidates,
        grounding_status="AMBIGUOUS",
    )


class ClarificationProtocolTests(unittest.TestCase):
    def test_resolved_reference_does_not_trigger_question(self):
        protocol = ClarificationProtocol()
        resolved = ReferenceResolution(
            "a1", "signal", "scene", "RESOLVED", "c1", ("c1",), "GROUNDED"
        )
        self.assertIsNone(protocol.request_for(resolved, "q1"))
        self.assertEqual(protocol.requests, ())

    def test_uncertain_reference_creates_explicit_request(self):
        protocol = ClarificationProtocol()
        request = protocol.request_for(resolution(), "q1")
        self.assertEqual(request.reason, "AMBIGUOUS")
        self.assertEqual(request.candidate_concept_ids, ("c1", "c2"))
        self.assertEqual(request.attempt_id, "attempt-1")

    def test_observed_pointing_resolves_one_candidate(self):
        protocol = ClarificationProtocol()
        protocol.request_for(resolution(), "q1")
        result = protocol.observe_pointing(PointingObservation(
            "gesture-1", "q1", "scene-b", (0.0, 0.0), (1.0, 0.0),
            (
                PerceivedCandidatePosition("c1", (3.0, 0.1)),
                PerceivedCandidatePosition("c2", (2.0, 2.0)),
            ),
        ))
        self.assertEqual(result.status, "CLARIFIED")
        self.assertEqual(result.concept_id, "c1")
        self.assertEqual(result.event_id, "gesture-1")
        self.assertEqual(result.context_signature, "scene-b")

    def test_nearly_collinear_candidates_remain_ambiguous(self):
        protocol = ClarificationProtocol(minimum_angular_margin_degrees=5)
        protocol.request_for(resolution(), "q1")
        result = protocol.observe_pointing(PointingObservation(
            "gesture-1", "q1", "scene-b", (0.0, 0.0), (1.0, 0.0),
            (
                PerceivedCandidatePosition("c1", (3.0, 0.10)),
                PerceivedCandidatePosition("c2", (2.0, 0.12)),
            ),
        ))
        self.assertEqual(result.status, "AMBIGUOUS_GESTURE")
        self.assertIsNone(result.concept_id)

    def test_candidates_outside_ray_or_behind_origin_do_not_match(self):
        protocol = ClarificationProtocol()
        protocol.request_for(resolution(), "q1")
        result = protocol.observe_pointing(PointingObservation(
            "gesture-1", "q1", "scene-b", (0.0, 0.0), (1.0, 0.0),
            (
                PerceivedCandidatePosition("behind", (-2.0, 0.0)),
                PerceivedCandidatePosition("side", (1.0, 2.0)),
            ),
        ))
        self.assertEqual(result.status, "INSUFFICIENT_GESTURE_EVIDENCE")
        self.assertIsNone(result.concept_id)

    def test_gesture_direction_is_scale_invariant(self):
        protocol = ClarificationProtocol()
        protocol.request_for(resolution(), "q1")
        result = protocol.observe_pointing(PointingObservation(
            "gesture-1", "q1", "scene-b", (0.0, 0.0), (10.0, 0.0),
            (PerceivedCandidatePosition("c1", (2.0, 0.0)),),
        ))
        self.assertEqual(result.status, "CLARIFIED")

    def test_no_private_target_or_world_entity_id_is_required(self):
        protocol = ClarificationProtocol()
        protocol.request_for(resolution(), "q1")
        observation = PointingObservation(
            "gesture-1", "q1", "scene-b", (0.0, 0.0), (1.0, 0.0),
            (PerceivedCandidatePosition("c1", (2.0, 0.0)),),
        )
        result = protocol.observe_pointing(observation)
        self.assertEqual(result.concept_id, "c1")
        self.assertFalse(hasattr(observation, "intended_target"))
        self.assertFalse(hasattr(observation, "world_entity_id"))

    def test_request_and_event_ids_are_deduplicated(self):
        protocol = ClarificationProtocol()
        protocol.request_for(resolution(), "q1")
        with self.assertRaises(ValueError):
            protocol.request_for(resolution(), "q1")
        event = PointingObservation(
            "gesture-1", "q1", "scene-b", (0.0, 0.0), (1.0, 0.0),
            (PerceivedCandidatePosition("c1", (2.0, 0.0)),),
        )
        protocol.observe_pointing(event)
        with self.assertRaises(ValueError):
            protocol.observe_pointing(event)

    def test_invalid_gesture_and_unknown_request_are_rejected(self):
        with self.assertRaises(ValueError):
            PointingObservation("g", "q", "scene", (0.0, 0.0), (0.0, 0.0), ())
        protocol = ClarificationProtocol()
        with self.assertRaises(KeyError):
            protocol.observe_pointing(PointingObservation(
                "g", "missing", "scene", (0.0, 0.0), (1.0, 0.0), ()
            ))


if __name__ == "__main__":
    unittest.main()
