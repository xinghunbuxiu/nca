import unittest

from nca.embodied_learning import BodilyFeedback, Individual


class EmbodiedLearningTests(unittest.TestCase):
    def test_unexperienced_cue_has_no_learned_prediction(self):
        individual = Individual(hunger=0.5)
        expectation = individual.expectation_for("sensory-pattern-A")
        self.assertEqual(expectation.exposures, 0)
        self.assertEqual(expectation.confidence, 0.0)
        self.assertEqual(expectation.anticipated_discomfort, 0.0)
        self.assertEqual(expectation.expected_hunger_relief, 0.0)

    def test_positive_bodily_outcome_is_learned_from_direct_experience(self):
        individual = Individual(hunger=0.8)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.5, discomfort=0.0),
        )
        expectation = individual.expectation_for("sensory-pattern-A")
        self.assertEqual(expectation.exposures, 1)
        self.assertGreater(expectation.expected_hunger_relief, 0.0)
        self.assertEqual(expectation.anticipated_discomfort, 0.0)

    def test_aversive_outcome_creates_anticipatory_discomfort(self):
        individual = Individual(hunger=0.3)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.0, discomfort=1.0),
        )
        expectation = individual.expectation_for("sensory-pattern-A")
        self.assertGreater(expectation.anticipated_discomfort, 0.0)
        self.assertGreater(expectation.confidence, 0.0)

    def test_severe_hunger_can_overcome_learned_avoidance_tendency(self):
        individual = Individual(hunger=0.2)
        for _ in range(8):
            individual.experience_eating(
                "sensory-pattern-A",
                BodilyFeedback(hunger_relief=0.0, discomfort=1.0),
            )
        low_need_probability = individual.decision_trace(
            "sensory-pattern-A"
        ).eat_probability
        individual.hunger = 1.0
        severe_need_probability = individual.decision_trace(
            "sensory-pattern-A"
        ).eat_probability
        self.assertLess(low_need_probability, severe_need_probability)
        self.assertGreater(severe_need_probability, 0.5)

    def test_cue_specific_learning_does_not_spread_to_unseen_cue(self):
        individual = Individual(hunger=0.4)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.0, discomfort=1.0),
        )
        known = individual.expectation_for("sensory-pattern-A")
        unknown = individual.expectation_for("sensory-pattern-B")
        self.assertGreater(known.anticipated_discomfort, 0.0)
        self.assertEqual(unknown.exposures, 0)
        self.assertEqual(unknown.anticipated_discomfort, 0.0)

    def test_conflicting_outcomes_remain_in_memory_and_change_estimate(self):
        individual = Individual(hunger=0.5)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.0, discomfort=1.0),
        )
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.5, discomfort=0.0),
        )
        expectation = individual.expectation_for("sensory-pattern-A")
        self.assertEqual(expectation.exposures, 2)
        self.assertEqual(len(individual.episodes), 2)
        self.assertAlmostEqual(expectation.anticipated_discomfort, 0.25)
        self.assertAlmostEqual(expectation.expected_hunger_relief, 0.125)

    def test_decision_prediction_does_not_change_body_or_memory(self):
        individual = Individual(hunger=0.7)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.2, discomfort=0.4),
        )
        hunger_before = individual.hunger
        episodes_before = individual.episodes
        individual.choose_action("sensory-pattern-A")
        self.assertEqual(individual.hunger, hunger_before)
        self.assertEqual(individual.episodes, episodes_before)

    def test_actual_feedback_not_expectation_changes_hunger(self):
        individual = Individual(hunger=0.9)
        individual.decision_trace("sensory-pattern-A")
        self.assertEqual(individual.hunger, 0.9)
        individual.experience_eating(
            "sensory-pattern-A",
            BodilyFeedback(hunger_relief=0.3, discomfort=0.8),
        )
        self.assertAlmostEqual(individual.hunger, 0.6)

    def test_invalid_feedback_is_rejected(self):
        with self.assertRaises(ValueError):
            BodilyFeedback(hunger_relief=1.1, discomfort=0.0)

    def test_dead_individual_cannot_act_or_learn(self):
        individual = Individual()
        individual.alive = False
        with self.assertRaises(RuntimeError):
            individual.experience_eating(
                "sensory-pattern-A",
                BodilyFeedback(hunger_relief=0.1, discomfort=0.0),
            )


    def test_observed_memory_is_separate_from_direct_experience_and_has_no_private_fields(self):
        from dataclasses import fields
        from nca.embodied_learning import ObservedEvent

        observer = Individual()
        event = ObservedEvent("evt-1", "person-B", "cue-X", "eating-motion", "staggered")
        observer.observe(event)
        self.assertEqual(observer.observations, (event,))
        self.assertEqual(observer.episodes, ())
        with self.assertRaises(TypeError):
            ObservedEvent("evt-2", "person-B", "cue-X", "eat", "result", "DIRECT")
        self.assertEqual(
            {field.name for field in fields(ObservedEvent)},
            {"event_id", "actor_id", "cue_signature",
             "observed_action_signature", "visible_result_signature", "source"},
        )

    def test_unobserved_death_does_not_create_other_individuals_memory(self):
        observer = Individual()
        actor = Individual()
        actor.alive = False
        self.assertEqual(observer.observations, ())
        self.assertEqual(observer.observed_pattern_for("cue-X").exposures, 0)

    def test_conflicting_observed_results_are_retained_without_causal_conclusion(self):
        from nca.embodied_learning import ObservedEvent

        observer = Individual()
        observer.observe(ObservedEvent("evt-1", "B", "cue-X", "eat", "no-visible-change"))
        observer.observe(ObservedEvent("evt-2", "C", "cue-X", "eat", "fell-to-ground"))
        pattern = observer.observed_pattern_for("cue-X")
        self.assertEqual(pattern.exposures, 2)
        self.assertEqual(pattern.outcome_counts,
                         (("fell-to-ground", 1), ("no-visible-change", 1)))

    def test_observation_does_not_copy_actors_private_bodily_feedback(self):
        from nca.embodied_learning import ObservedEvent

        observer = Individual()
        observer.observe(ObservedEvent("evt-1", "B", "cue-X", "eat", "staggered"))
        self.assertFalse(hasattr(observer.observations[0], "discomfort"))
        self.assertFalse(hasattr(observer.observations[0], "hunger_relief"))
        self.assertEqual(observer.episodes, ())

    def test_duplicate_invalid_and_post_death_observations_are_rejected(self):
        from nca.embodied_learning import ObservedEvent

        observer = Individual()
        event = ObservedEvent("evt-1", "B", "cue-X", "eat", "result")
        observer.observe(event)
        with self.assertRaises(ValueError):
            observer.observe(event)
        with self.assertRaises(TypeError):
            observer.observe({"event_id": "evt-2"})
        observer.alive = False
        with self.assertRaises(RuntimeError):
            observer.observe(ObservedEvent("evt-2", "B", "cue-X", "eat", "result"))


    def test_observers_own_reaction_creates_separate_anticipatory_memory(self):
        from nca.embodied_learning import ObservedEvent, ObserverReaction

        observer = Individual(hunger=0.25)
        observer.observe(ObservedEvent("evt-1", "person-B", "cue-X", "eating", "fell"))
        observer.respond_to_observation(
            "evt-1", ObserverReaction(self_distress=0.9, arousal=0.8)
        )
        expectation = observer.observed_expectation_for("cue-X")
        self.assertEqual(expectation.exposures, 1)
        self.assertGreater(expectation.anticipated_self_distress, 0.0)
        self.assertEqual(observer.episodes, ())
        self.assertEqual(len(observer.observations), 1)

    def test_observed_reaction_can_change_action_tendency_without_claiming_cause(self):
        from nca.embodied_learning import ObservedEvent, ObserverReaction

        observer = Individual(hunger=0.25)
        before = observer.decision_trace("cue-X")
        observer.observe(ObservedEvent("evt-1", "person-B", "cue-X", "eating", "fell"))
        observer.respond_to_observation(
            "evt-1", ObserverReaction(self_distress=1.0, arousal=0.7)
        )
        after = observer.decision_trace("cue-X")
        self.assertGreater(after.observed_anticipated_distress, 0.0)
        self.assertLess(after.eat_probability, before.eat_probability)

    def test_observed_reaction_requires_a_prior_observation_and_is_not_copied(self):
        from nca.embodied_learning import ObservedEvent, ObserverReaction

        observer = Individual()
        with self.assertRaises(ValueError):
            observer.respond_to_observation(
                "missing", ObserverReaction(self_distress=0.5, arousal=0.5)
            )
        observer.observe(ObservedEvent("evt-1", "actor", "cue-X", "action", "visible-result"))
        reaction = ObserverReaction(self_distress=0.2, arousal=0.3)
        episode = observer.respond_to_observation("evt-1", reaction)
        self.assertEqual(episode.self_distress, 0.2)
        self.assertEqual(episode.arousal, 0.3)
        self.assertFalse(hasattr(episode, "actor_discomfort"))
        with self.assertRaises(ValueError):
            observer.respond_to_observation("evt-1", reaction)

    def test_unobserved_cue_has_no_observed_affect_expectation(self):
        observer = Individual()
        expectation = observer.observed_expectation_for("never-seen")
        self.assertEqual(expectation.exposures, 0)
        self.assertEqual(expectation.anticipated_self_distress, 0.0)
        self.assertEqual(expectation.anticipated_arousal, 0.0)


    def test_communication_is_received_only_by_the_listener(self):
        from nca.embodied_learning import CommunicationEvent

        speaker = Individual()
        listener = Individual()
        event = CommunicationEvent("msg-1", "speaker-A", "sound-pattern-1", "visual-cue-X")
        listener.receive_communication(event)
        self.assertEqual(listener.communications, (event,))
        self.assertEqual(speaker.communications, ())
        self.assertEqual(listener.episodes, ())
        self.assertEqual(listener.observations, ())

    def test_repeated_signal_reference_cooccurrence_builds_private_association(self):
        from nca.embodied_learning import CommunicationEvent

        child = Individual()
        child.receive_communication(CommunicationEvent("m1", "parent", "sound-A", "visual-cue-X"))
        child.receive_communication(CommunicationEvent("m2", "parent", "sound-A", "visual-cue-X"))
        association = child.communication_associations_for("sound-A")
        self.assertEqual(association.exposures, 2)
        self.assertEqual(association.reference_counts, (("visual-cue-X", 2),))
        self.assertEqual(association.ungrounded_exposures, 0)

    def test_different_signals_can_be_associated_with_same_reference(self):
        from nca.embodied_learning import CommunicationEvent

        child = Individual()
        child.receive_communication(CommunicationEvent("m1", "speaker-A", "sound-A", "visual-cue-X"))
        child.receive_communication(CommunicationEvent("m2", "speaker-B", "sound-B", "visual-cue-X"))
        self.assertEqual(
            child.communication_associations_for("sound-A").reference_counts,
            (("visual-cue-X", 1),),
        )
        self.assertEqual(
            child.communication_associations_for("sound-B").reference_counts,
            (("visual-cue-X", 1),),
        )

    def test_unreferenced_and_conflicting_communication_are_not_resolved(self):
        from nca.embodied_learning import CommunicationEvent

        listener = Individual()
        listener.receive_communication(CommunicationEvent("m1", "A", "sound-A"))
        listener.receive_communication(CommunicationEvent("m2", "B", "sound-A", "visual-cue-X"))
        listener.receive_communication(CommunicationEvent("m3", "C", "sound-A", "visual-cue-Y"))
        association = listener.communication_associations_for("sound-A")
        self.assertEqual(association.exposures, 3)
        self.assertEqual(association.ungrounded_exposures, 1)
        self.assertEqual(
            association.reference_counts,
            (("visual-cue-X", 1), ("visual-cue-Y", 1)),
        )

    def test_communication_does_not_import_speaker_truth_or_hidden_state(self):
        from nca.embodied_learning import CommunicationEvent

        listener = Individual()
        listener.receive_communication(
            CommunicationEvent("m1", "speaker-A", "signal-A", "cue-X")
        )
        received = listener.communications[0]
        self.assertEqual(received.source, "COMMUNICATED")
        self.assertFalse(hasattr(received, "speaker_belief"))
        self.assertFalse(hasattr(received, "speaker_evidence"))
        self.assertFalse(hasattr(received, "truth_value"))
        with self.assertRaises(ValueError):
            listener.receive_communication(
                CommunicationEvent("m1", "speaker-A", "signal-A", "cue-X")
            )


if __name__ == "__main__":
    unittest.main()
