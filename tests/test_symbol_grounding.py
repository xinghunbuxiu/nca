import unittest

from nca.concept_formation import ConceptLearner, PerceptualObservation
from nca.symbol_grounding import GroundingExposure, SymbolGroundingLearner


class SymbolGroundingTests(unittest.TestCase):
    def test_repeated_signal_to_same_concept_across_contexts_grounds(self):
        learner = SymbolGroundingLearner()
        learner.observe(GroundingExposure("e1", "signal-apple", ("concept-1",), "kitchen"))
        learner.observe(GroundingExposure("e2", "signal-apple", ("concept-1",), "garden"))
        result = learner.observe(
            GroundingExposure("e3", "signal-apple", ("concept-1",), "market")
        )
        self.assertEqual(result.status, "GROUNDED")
        self.assertEqual(result.concept_id, "concept-1")
        self.assertEqual(result.support[0].exposures, 3)
        self.assertEqual(result.support[0].distinct_contexts, 3)

    def test_one_exposure_or_one_context_is_insufficient(self):
        learner = SymbolGroundingLearner()
        one = learner.observe(
            GroundingExposure("e1", "signal-A", ("concept-1",), "room")
        )
        self.assertEqual(one.status, "INSUFFICIENT")
        learner.observe(GroundingExposure("e2", "signal-A", ("concept-1",), "room"))
        same_context = learner.assess("signal-A")
        self.assertEqual(same_context.status, "INSUFFICIENT")
        self.assertEqual(same_context.support[0].distinct_contexts, 1)

    def test_conflicting_referents_are_not_forced_into_one_meaning(self):
        learner = SymbolGroundingLearner()
        learner.observe(GroundingExposure("e1", "signal-A", ("concept-1",), "room"))
        result = learner.observe(
            GroundingExposure("e2", "signal-A", ("concept-2",), "garden")
        )
        self.assertEqual(result.status, "AMBIGUOUS")
        self.assertIsNone(result.concept_id)
        self.assertEqual({item.concept_id for item in result.support},
                         {"concept-1", "concept-2"})

    def test_ambiguous_and_ungrounded_exposures_are_retained_without_votes(self):
        learner = SymbolGroundingLearner()
        learner.observe(GroundingExposure("e1", "signal-A", (), "room"))
        result = learner.observe(
            GroundingExposure("e2", "signal-A", ("concept-1", "concept-2"), "room")
        )
        self.assertEqual(result.status, "AMBIGUOUS")
        self.assertEqual(result.ungrounded_exposures, 1)
        self.assertEqual(result.ambiguous_exposures, 1)
        self.assertEqual(result.support, ())

    def test_different_signals_can_ground_to_the_same_internal_concept(self):
        learner = SymbolGroundingLearner()
        for signal in ("sound-zh", "sound-en"):
            learner.observe(
                GroundingExposure(f"{signal}-1", signal, ("concept-fruit",), "home")
            )
            learner.observe(
                GroundingExposure(f"{signal}-2", signal, ("concept-fruit",), "shop")
            )
            result = learner.observe(
                GroundingExposure(f"{signal}-3", signal, ("concept-fruit",), "park")
            )
            self.assertEqual(result.status, "GROUNDED")
            self.assertEqual(result.concept_id, "concept-fruit")

    def test_same_context_repetition_does_not_fake_context_generalization(self):
        learner = SymbolGroundingLearner(minimum_support=3, minimum_contexts=2)
        for index in range(3):
            result = learner.observe(
                GroundingExposure(f"e{index}", "signal-A", ("concept-1",), "same-scene")
            )
        self.assertEqual(result.status, "INSUFFICIENT")

    def test_grounding_uses_concepts_formed_from_the_individuals_perceptions(self):
        perception = ConceptLearner()
        symbol = SymbolGroundingLearner()
        observations = (
            PerceptualObservation("p1", 1, ("round", "red"), (0.0, 0.0)),
            PerceptualObservation("p2", 2, ("round", "red"), (0.1, 0.0)),
            PerceptualObservation("p3", 3, ("round", "red"), (0.2, 0.0)),
        )
        concept_ids = []
        for observation in observations:
            assignment = perception.observe(observation)
            concept_ids.append(assignment.concept_id)
        self.assertEqual(len(set(concept_ids)), 1)
        for index, context in enumerate(("home", "garden", "market")):
            result = symbol.observe(
                GroundingExposure(
                    f"word-{index}", "heard-signal", (concept_ids[index],), context
                )
            )
        self.assertEqual(result.status, "GROUNDED")
        self.assertEqual(result.concept_id, concept_ids[0])

    def test_duplicate_exposure_and_invalid_inputs_are_rejected(self):
        learner = SymbolGroundingLearner()
        exposure = GroundingExposure("e1", "signal-A", ("concept-1",), "room")
        learner.observe(exposure)
        with self.assertRaises(ValueError):
            learner.observe(exposure)
        with self.assertRaises(ValueError):
            GroundingExposure("", "signal-A", ("concept-1",), "room")
        with self.assertRaises(ValueError):
            GroundingExposure("e2", "signal-A", ("concept-1", "concept-1"), "room")
        with self.assertRaises(ValueError):
            SymbolGroundingLearner(minimum_contexts=1)


if __name__ == "__main__":
    unittest.main()
