import unittest

from nca.active_exploration import MotorCommand, PerceptualHypothesis
from nca.embodied_experiment import EmbodiedExperiment
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject


class EmbodiedExperimentTests(unittest.TestCase):
    def make_experiment(self):
        world = EmbodiedWorld((
            PhysicalObject("private-a", (1.0, 0.0), 0.25, 0.2, 0.75),
            PhysicalObject("private-b", (2.0, 0.5), 0.2, 0.8, 0.25),
        ))
        return EmbodiedExperiment(world, Body(max_movement=0.25))

    def test_initial_frame_is_learned_without_exposing_world_ids(self):
        experiment = self.make_experiment()
        frame = experiment.start()
        self.assertEqual(len(frame.perceptions), 2)
        self.assertEqual(len(experiment.assignments), 2)
        self.assertEqual(len(experiment.concepts.concept_ids), 2)
        for perception in experiment.perceptions:
            self.assertFalse(hasattr(perception, "object_id"))

    def test_action_feedback_is_recorded_for_same_tracked_concept(self):
        experiment = self.make_experiment()
        initial = experiment.start()
        target = initial.perceptions[0]
        result = experiment.step(
            MotorCommand("small-move", (0.01, 0.0)),
            target_observation_id=target.observation_id,
        )
        self.assertEqual(result.target_status, "TRACKED")
        self.assertTrue(result.experience_recorded)
        self.assertEqual(len(experiment.explorer.experiences), 1)
        experience = experiment.explorer.experiences[0]
        self.assertEqual(experience.sequence, result.world_step.sequence)
        self.assertEqual(experience.before_features, frozenset(target.features))

    def test_multiple_objects_remain_separate_during_frame_conversion(self):
        experiment = self.make_experiment()
        frame = experiment.start()
        self.assertEqual(len(frame.perceptions), 2)
        self.assertEqual(len({item.concept_id for item in experiment.assignments}), 2)
        self.assertNotEqual(
            experiment.assignments[0].observation_id,
            experiment.assignments[1].observation_id,
        )

    def test_untracked_or_disappeared_target_does_not_create_experience(self):
        world = EmbodiedWorld((
            PhysicalObject("private", (0.8, 0.0), 0.2, 0.2, 0.5),
        ), vision_range=1.0)
        experiment = EmbodiedExperiment(world, Body())
        initial = experiment.start()
        target = initial.perceptions[0]
        result = experiment.step(
            MotorCommand("move-away", (-1.0, 0.0)),
            target_observation_id=target.observation_id,
        )
        self.assertEqual(result.target_status, "NO_PERCEPTION")
        self.assertFalse(result.experience_recorded)
        self.assertEqual(experiment.explorer.experiences, ())

    def test_step_requires_initial_observation_and_valid_target(self):
        experiment = self.make_experiment()
        with self.assertRaises(RuntimeError):
            experiment.step(
                MotorCommand("move", (0.1, 0.0)),
                target_observation_id="missing",
            )
        experiment.start()
        with self.assertRaises(KeyError):
            experiment.step(
                MotorCommand("move", (0.1, 0.0)),
                target_observation_id="missing",
            )

    def test_ambiguous_perception_derives_hypotheses_from_own_observations(self):
        from nca.concept_formation import ConceptLearner, PerceptualObservation

        learner = ConceptLearner(ambiguity_margin=0.2)
        first = learner.observe(
            PerceptualObservation("prior-red", 1, ("round", "red"), (0.0, 0.0))
        )
        second = learner.observe(
            PerceptualObservation("prior-blue", 2, ("round", "blue"), (0.1, 0.0))
        )
        ambiguous = learner.observe(
            PerceptualObservation("uncertain", 3, ("round",), (0.05, 0.0))
        )
        self.assertEqual(ambiguous.status, "AMBIGUOUS")
        experiment = EmbodiedExperiment(
            EmbodiedWorld(()), Body(), concepts=learner
        )
        experiment._assignments = (ambiguous,)
        hypotheses = experiment.hypotheses_for_observation("uncertain")
        self.assertEqual(
            {item.hypothesis_id for item in hypotheses},
            {first.concept_id, second.concept_id},
        )
        profiles = {item.hypothesis_id: item.features for item in hypotheses}
        self.assertIn("red", profiles[first.concept_id])
        self.assertIn("blue", profiles[second.concept_id])

    def test_ambiguous_target_can_be_resolved_against_any_candidate_track(self):
        experiment = self.make_experiment()
        initial = experiment.start()
        target = initial.perceptions[0]
        candidate_ids = frozenset(experiment.concepts.concept_ids)
        self.assertGreaterEqual(len(candidate_ids), 2)
        experiment._candidate_concepts_by_observation[target.observation_id] = (
            candidate_ids
        )
        result = experiment.step(
            MotorCommand("small-move", (0.01, 0.0)),
            target_observation_id=target.observation_id,
        )
        self.assertEqual(result.target_status, "TRACKED")
        self.assertTrue(result.experience_recorded)

    def test_observation_without_competing_candidates_does_not_invent_hypotheses(self):
        experiment = self.make_experiment()
        initial = experiment.start()
        result = experiment.choose_and_step_for_observation(
            (MotorCommand("unlearned", (0.1, 0.0)),),
            target_observation_id=initial.perceptions[0].observation_id,
        )
        self.assertEqual(
            result.choice.status, "NO_COMPETING_PERCEPTUAL_HYPOTHESES"
        )
        self.assertIsNone(result.step)

    def test_unknown_competing_hypotheses_do_not_trigger_action(self):
        experiment = self.make_experiment()
        initial = experiment.start()
        hypotheses = (
            PerceptualHypothesis("interpretation-a", frozenset({"a"})),
            PerceptualHypothesis("interpretation-b", frozenset({"b"})),
        )
        result = experiment.choose_and_step(
            hypotheses,
            (MotorCommand("unlearned", (0.0, 0.0)),),
            target_observation_id=initial.perceptions[0].observation_id,
        )
        self.assertEqual(result.choice.status, "NO_SUPPORTED_PREDICTION")
        self.assertIsNone(result.step)
        self.assertEqual(len(experiment.explorer.experiences), 0)


if __name__ == "__main__":
    unittest.main()
