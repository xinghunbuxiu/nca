import unittest

from nca.referential_interpretation import (
    ReferenceAttempt,
    ReferentialInterpreter,
)
from nca.symbol_grounding import GroundingExposure, SymbolGroundingLearner


class ReferentialInterpretationTests(unittest.TestCase):
    def grounded_learner(self):
        learner = SymbolGroundingLearner()
        learner.observe(GroundingExposure("e1", "signal-A", ("concept-1",), "home"))
        learner.observe(GroundingExposure("e2", "signal-A", ("concept-1",), "garden"))
        learner.observe(GroundingExposure("e3", "signal-A", ("concept-1",), "market"))
        return learner

    def test_grounded_signal_resolves_in_a_held_out_context(self):
        learner = self.grounded_learner()
        interpreter = ReferentialInterpreter(learner)
        result = interpreter.interpret(
            ReferenceAttempt("a1", "signal-A", ("concept-2", "concept-1"), "new-scene")
        )
        self.assertEqual(result.status, "RESOLVED")
        self.assertEqual(result.concept_id, "concept-1")
        self.assertEqual(result.context_signature, "new-scene")

    def test_grounded_concept_absent_from_perception_is_not_called_false(self):
        interpreter = ReferentialInterpreter(self.grounded_learner())
        result = interpreter.interpret(
            ReferenceAttempt("a1", "signal-A", ("concept-2",), "new-scene")
        )
        self.assertEqual(result.status, "NOT_IN_CURRENT_PERCEPTION")
        self.assertIsNone(result.concept_id)

    def test_no_perceived_candidates_is_distinct_from_unknown_signal(self):
        interpreter = ReferentialInterpreter(self.grounded_learner())
        result = interpreter.interpret(
            ReferenceAttempt("a1", "signal-A", (), "occluded-scene")
        )
        self.assertEqual(result.status, "NO_PERCEIVED_CANDIDATES")
        unknown = interpreter.interpret(
            ReferenceAttempt("a2", "never-heard", ("concept-1",), "new-scene")
        )
        self.assertEqual(unknown.status, "UNRESOLVED")

    def test_ambiguous_symbol_is_not_forced_to_one_candidate(self):
        learner = self.grounded_learner()
        learner.observe(GroundingExposure("e4", "signal-A", ("concept-2",), "station"))
        interpreter = ReferentialInterpreter(learner)
        result = interpreter.interpret(
            ReferenceAttempt("a1", "signal-A", ("concept-1", "concept-2"), "station")
        )
        self.assertEqual(result.status, "AMBIGUOUS")
        self.assertIsNone(result.concept_id)

    def test_old_unresolved_attempt_can_be_reassessed_after_learning(self):
        learner = SymbolGroundingLearner()
        interpreter = ReferentialInterpreter(learner)
        first = interpreter.interpret(
            ReferenceAttempt("a1", "signal-A", ("concept-1",), "first-scene")
        )
        self.assertEqual(first.status, "UNRESOLVED")
        learner.observe(GroundingExposure("e1", "signal-A", ("concept-1",), "home"))
        learner.observe(GroundingExposure("e2", "signal-A", ("concept-1",), "garden"))
        learner.observe(GroundingExposure("e3", "signal-A", ("concept-1",), "market"))
        revised = interpreter.reassess("a1")
        self.assertEqual(revised.status, "RESOLVED")
        self.assertEqual(revised.concept_id, "concept-1")

    def test_duplicate_attempts_and_invalid_inputs_are_rejected(self):
        interpreter = ReferentialInterpreter(self.grounded_learner())
        attempt = ReferenceAttempt("a1", "signal-A", ("concept-1",), "scene")
        interpreter.interpret(attempt)
        with self.assertRaises(ValueError):
            interpreter.interpret(attempt)
        with self.assertRaises(ValueError):
            ReferenceAttempt("", "signal-A", (), "scene")
        with self.assertRaises(ValueError):
            ReferenceAttempt("a2", "signal-A", ("concept-1", "concept-1"), "scene")
        with self.assertRaises(KeyError):
            interpreter.reassess("missing")


if __name__ == "__main__":
    unittest.main()
