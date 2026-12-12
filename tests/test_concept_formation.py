import unittest

from nca.concept_formation import ConceptLearner, PerceptualObservation


def seen(identifier, sequence, features, position):
    return PerceptualObservation(identifier, sequence, tuple(features), tuple(position))


class ConceptFormationTests(unittest.TestCase):
    def test_nearby_observation_with_shared_features_updates_provisional_concept(self):
        learner = ConceptLearner()
        first = learner.observe(seen("p1", 1, ["round", "red", "small"], (0, 0)))
        second = learner.observe(seen("p2", 2, ["round", "red", "shiny"], (0.2, 0)))
        self.assertEqual(first.status, "CREATED")
        self.assertEqual(second.status, "ASSIGNED")
        self.assertEqual(first.concept_id, second.concept_id)
        self.assertEqual(len(learner.observations_for(first.concept_id)), 2)

    def test_feature_profile_is_derived_from_only_that_concepts_observations(self):
        learner = ConceptLearner()
        first = learner.observe(seen("p1", 1, ["round", "red"], (0, 0)))
        learner.observe(seen("p2", 2, ["round", "red", "shiny"], (0.1, 0)))
        profile = learner.feature_profile_for(first.concept_id)
        self.assertIn("round", profile)
        self.assertIn("red", profile)
        self.assertNotIn("blue", profile)

    def test_similar_appearance_far_away_does_not_merge(self):
        learner = ConceptLearner()
        first = learner.observe(seen("p1", 1, ["round", "red"], (0, 0)))
        second = learner.observe(seen("p2", 2, ["round", "red"], (10, 10)))
        self.assertEqual(first.concept_id, "concept-1")
        self.assertEqual(second.status, "CREATED")
        self.assertNotEqual(first.concept_id, second.concept_id)

    def test_ambiguous_nearby_candidates_are_not_forced_together(self):
        learner = ConceptLearner(ambiguity_margin=0.2)
        first = learner.observe(seen("p1", 1, ["round", "red"], (0, 0)))
        second = learner.observe(seen("p2", 2, ["round", "blue"], (0.1, 0)))
        third = learner.observe(seen("p3", 3, ["round"], (0.05, 0)))
        self.assertEqual(first.status, "CREATED")
        self.assertEqual(second.status, "CREATED")
        self.assertEqual(third.status, "AMBIGUOUS")
        self.assertIsNone(third.concept_id)
        self.assertEqual(len(learner.unassigned_observations), 1)

    def test_unseen_view_with_insufficient_evidence_is_not_claimed_same(self):
        learner = ConceptLearner()
        first = learner.observe(seen("p1", 1, ["red", "round"], (0, 0)))
        second = learner.observe(seen("p2", 2, ["striped", "elongated"], (0.1, 0)))
        self.assertEqual(second.status, "CREATED")
        self.assertNotEqual(first.concept_id, second.concept_id)

    def test_sequence_gap_limits_spatial_continuity(self):
        learner = ConceptLearner(max_sequence_gap=1)
        first = learner.observe(seen("p1", 1, ["round", "red"], (0, 0)))
        second = learner.observe(seen("p2", 3, ["round", "red"], (0.1, 0)))
        self.assertEqual(second.status, "CREATED")
        self.assertNotEqual(first.concept_id, second.concept_id)

    def test_duplicate_and_out_of_order_observations_are_rejected(self):
        learner = ConceptLearner()
        learner.observe(seen("p1", 1, ["round"], (0, 0)))
        with self.assertRaises(ValueError):
            learner.observe(seen("p1", 2, ["round"], (0, 0)))
        with self.assertRaises(ValueError):
            learner.observe(seen("p2", 1, ["round"], (0, 0)))

    def test_world_identity_and_semantic_labels_are_not_accepted(self):
        observation = seen("p1", 1, ["red", "round"], (0, 0))
        self.assertFalse(hasattr(observation, "world_object_id"))
        self.assertFalse(hasattr(observation, "label"))
        self.assertFalse(hasattr(observation, "meaning"))

    def test_frame_can_track_two_objects_without_double_assigning_one_track(self):
        learner = ConceptLearner()
        initial = learner.observe_frame(1, (
            seen("a1", 1, ["round", "red"], (0, 0)),
            seen("b1", 1, ["square", "blue"], (5, 0)),
        ))
        next_frame = learner.observe_frame(2, (
            seen("a2", 2, ["round", "red"], (0.2, 0)),
            seen("b2", 2, ["square", "blue"], (5.2, 0)),
        ))
        self.assertEqual([item.status for item in initial], ["CREATED", "CREATED"])
        self.assertEqual([item.status for item in next_frame], ["ASSIGNED", "ASSIGNED"])
        self.assertEqual(next_frame[0].concept_id, initial[0].concept_id)
        self.assertEqual(next_frame[1].concept_id, initial[1].concept_id)
        self.assertNotEqual(next_frame[0].concept_id, next_frame[1].concept_id)

    def test_motion_prediction_supports_continuous_movement(self):
        learner = ConceptLearner()
        first = learner.observe(seen("p1", 1, ["round", "red"], (0, 0)))
        learner.observe(seen("p2", 2, ["round", "red"], (1, 0)))
        moved = learner.observe(seen("p3", 3, ["round", "red"], (2, 0)))
        self.assertEqual(moved.status, "ASSIGNED")
        self.assertEqual(moved.concept_id, first.concept_id)

    def test_short_occlusion_gap_can_be_bridged_by_motion_prediction(self):
        learner = ConceptLearner(max_sequence_gap=2)
        first = learner.observe(seen("p1", 1, ["round", "red"], (0, 0)))
        learner.observe(seen("p2", 2, ["round", "red"], (1, 0)))
        reappeared = learner.observe(seen("p4", 4, ["round", "red"], (3, 0)))
        self.assertEqual(reappeared.status, "ASSIGNED")
        self.assertEqual(reappeared.concept_id, first.concept_id)

    def test_one_track_cannot_absorb_two_detections_in_one_frame(self):
        learner = ConceptLearner()
        first = learner.observe(seen("p1", 1, ["round", "red"], (0, 0)))
        results = learner.observe_frame(2, (
            seen("p2", 2, ["round", "red"], (0.1, 0)),
            seen("p3", 2, ["round", "red"], (0.2, 0)),
        ))
        self.assertEqual([item.status for item in results], ["AMBIGUOUS", "AMBIGUOUS"])
        self.assertEqual(len(learner.observations_for(first.concept_id)), 1)

    def test_frame_validation_is_atomic_for_bad_input(self):
        learner = ConceptLearner()
        with self.assertRaises(ValueError):
            learner.observe_frame(1, (
                seen("p1", 1, ["round"], (0, 0)),
                seen("p2", 2, ["round"], (0, 0)),
            ))
        self.assertEqual(learner.concept_ids, ())
        accepted = learner.observe(seen("p3", 1, ["round"], (0, 0)))
        self.assertEqual(accepted.status, "CREATED")


if __name__ == "__main__":
    unittest.main()
