import unittest

from nca.active_exploration import MotorCommand
from nca.controlled_action_trials import run_randomized_matched_trials
from nca.embodied_experiment import EmbodiedExperiment
from nca.concept_formation import ConceptLearner
from nca.embodied_world import Body, EmbodiedWorld, PhysicalObject


class ControlledActionTrialTests(unittest.TestCase):
    def setUp(self):
        self.toward = MotorCommand("toward", (0.1, 0.0))
        self.away = MotorCommand("away", (-0.1, 0.0))

    def factory(self):
        return EmbodiedExperiment(
            EmbodiedWorld((
                PhysicalObject("hidden-only-id", (1.0, 0.0), 0.2, 0.5, 0.5),
            )),
            Body(max_movement=0.2),
            concepts=ConceptLearner(match_threshold=0.5),
        )

    def test_runs_each_command_once_per_pair_in_fresh_worlds(self):
        study = run_randomized_matched_trials(
            self.factory, self.toward, self.away, pair_count=4, seed=17
        )
        self.assertEqual(len(study.trials), 8)
        for pair_index in range(4):
            pair = [item for item in study.trials if item.pair_index == pair_index]
            self.assertEqual({item.command_id for item in pair}, {"toward", "away"})
            self.assertEqual(len({item.order_position for item in pair}), 2)

    def test_order_is_balanced_and_reproducible(self):
        first = run_randomized_matched_trials(
            self.factory, self.toward, self.away, pair_count=7, seed=21
        )
        second = run_randomized_matched_trials(
            self.factory, self.toward, self.away, pair_count=7, seed=21
        )
        self.assertEqual(first, second)
        counts = dict(first.first_command_counts)
        self.assertLessEqual(abs(counts["toward"] - counts["away"]), 1)

    def test_records_only_individual_visible_start_and_outcome(self):
        study = run_randomized_matched_trials(
            self.factory, self.toward, self.away, pair_count=2, seed=3
        )
        for trial in study.trials:
            self.assertTrue(trial.start_features)
            self.assertTrue(trial.outcome_features)
            self.assertNotIn("hidden-only-id", trial.start_features)
            self.assertNotIn("hidden-only-id", trial.outcome_features)

    def test_rejects_reused_experiment_instance(self):
        shared = self.factory()

        def reused():
            return shared

        with self.assertRaises(ValueError):
            run_randomized_matched_trials(
                reused, self.toward, self.away, pair_count=1, seed=1
            )

    def test_rejects_invalid_arguments(self):
        with self.assertRaises(ValueError):
            run_randomized_matched_trials(
                self.factory, self.toward, self.away, pair_count=0, seed=1
            )
        with self.assertRaises(ValueError):
            run_randomized_matched_trials(
                self.factory, self.toward, self.away, pair_count=1, seed=1,
                target_index=10,
            )
        with self.assertRaises(TypeError):
            run_randomized_matched_trials(
                None, self.toward, self.away, pair_count=1, seed=1
            )


if __name__ == "__main__":
    unittest.main()
