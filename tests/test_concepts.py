import random
import unittest
from dataclasses import fields

from nca.concepts import ConceptLearner, Observation


def make_training(seed=42):
    rng = random.Random(seed)
    centers = (
        (0.0, 0.0, 0.0, 0.0),
        (6.0, 0.0, 6.0, 0.0),
        (0.0, 6.0, 6.0, 0.0),
    )
    observations = []
    hidden = {}
    for group, center in enumerate(centers):
        for index in range(20):
            observation_id = f"g{group}-{index:02d}"
            values = tuple(value + rng.gauss(0.0, 0.4) for value in center)
            observations.append(Observation(observation_id, values))
            hidden[observation_id] = group
    outliers = (
        (20.0, 20.0, 20.0, 20.0),
        (-20.0, 15.0, 0.0, 15.0),
        (15.0, -20.0, 15.0, 0.0),
        (0.0, 0.0, 20.0, -20.0),
    )
    for index, values in enumerate(outliers):
        observation_id = f"outlier-{index}"
        observations.append(Observation(observation_id, values))
        hidden[observation_id] = None
    return observations, hidden


class UnsupervisedConceptTests(unittest.TestCase):
    def test_forms_three_concepts_without_labels_or_cluster_count(self):
        observations, _ = make_training()
        learner = ConceptLearner(distance_threshold=2.5, min_support=3)
        concepts = learner.fit(observations)
        self.assertEqual(len(concepts), 3)
        self.assertEqual(sorted(concept.support for concept in concepts), [20, 20, 20])
        self.assertEqual(len(learner.unassigned_observation_ids), 4)
        self.assertFalse(hasattr(observations[0], "label"))
        self.assertEqual({field.name for field in fields(Observation)},
                         {"observation_id", "values"})

    def test_hidden_groups_are_recovered_by_pairwise_metrics(self):
        observations, hidden = make_training()
        learner = ConceptLearner(distance_threshold=2.5, min_support=3)
        learner.fit(observations)
        assigned = {}
        for concept in learner.concepts:
            for observation_id in concept.member_ids:
                assigned[observation_id] = concept.concept_id
        tp = fp = fn = 0
        ids = [item.observation_id for item in observations if hidden[item.observation_id] is not None]
        for i, left in enumerate(ids):
            for right in ids[i + 1:]:
                predicted_same = assigned[left] == assigned[right]
                actual_same = hidden[left] == hidden[right]
                if predicted_same and actual_same:
                    tp += 1
                elif predicted_same and not actual_same:
                    fp += 1
                elif not predicted_same and actual_same:
                    fn += 1
        self.assertEqual(tp, 570)
        self.assertEqual(fp, 0)
        self.assertEqual(fn, 0)

    def test_unseen_observations_map_to_concepts_without_training_labels(self):
        train, hidden = make_training()
        learner = ConceptLearner(distance_threshold=2.5, min_support=3)
        learner.fit(train)
        concept_label = {}
        for concept in learner.concepts:
            labels = [hidden[item] for item in concept.member_ids]
            concept_label[concept.concept_id] = max(set(labels), key=labels.count)

        rng = random.Random(99)
        centers = (
            (0.0, 0.0, 0.0, 0.0),
            (6.0, 0.0, 6.0, 0.0),
            (0.0, 6.0, 6.0, 0.0),
        )
        correct = covered = total = 0
        for group, center in enumerate(centers):
            for index in range(10):
                values = tuple(value + rng.gauss(0.0, 0.4) for value in center)
                result = learner.predict(Observation(f"test-{group}-{index}", values))
                total += 1
                covered += int(result["status"] == "PREDICTED")
                correct += int(result["status"] == "PREDICTED"
                               and concept_label[result["concept_id"]] == group)
        self.assertEqual(total, 30)
        self.assertEqual(covered, 30)
        self.assertEqual(correct, 30)

    def test_order_and_input_permutation_do_not_change_membership(self):
        observations, _ = make_training()
        expected = {concept.member_ids for concept in ConceptLearner().fit(observations)}
        for seed in range(5):
            shuffled = list(observations)
            random.Random(seed).shuffle(shuffled)
            actual = {concept.member_ids for concept in ConceptLearner().fit(shuffled)}
            self.assertEqual(actual, expected)

    def test_singletons_remain_unconfirmed_and_predict_unknown(self):
        learner = ConceptLearner(min_support=3)
        learner.fit([
            Observation("a", (0.0, 0.0)),
            Observation("b", (10.0, 10.0)),
        ])
        self.assertEqual(learner.concepts, ())
        self.assertEqual(learner.unassigned_observation_ids, ("a", "b"))
        self.assertEqual(learner.predict(Observation("new", (0.0, 0.0)))["status"],
                         "UNKNOWN")

    def test_far_novel_observation_returns_unknown(self):
        observations, _ = make_training()
        learner = ConceptLearner()
        learner.fit(observations)
        result = learner.predict(Observation("novel", (100.0, -100.0, 100.0, -100.0)))
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertIsNone(result["concept_id"])

    def test_equal_distance_to_two_concepts_returns_ambiguous(self):
        learner = ConceptLearner(distance_threshold=2.5, min_support=3)
        learner.fit([
            Observation("a1", (-2.1, 0.0)), Observation("a2", (-2.0, 0.1)),
            Observation("a3", (-1.9, 0.0)),
            Observation("b1", (1.9, 0.0)), Observation("b2", (2.0, -0.1)),
            Observation("b3", (2.1, 0.0)),
        ])
        result = learner.predict(Observation("midpoint", (0.0, 0.0)))
        self.assertEqual(result["status"], "AMBIGUOUS")
        self.assertEqual(len(result["candidate_concepts"]), 2)

    def test_predict_requires_fit(self):
        with self.assertRaisesRegex(ValueError, "fit"):
            ConceptLearner().predict(Observation("x", (1.0,)))

    def test_dimension_mismatch_is_rejected(self):
        learner = ConceptLearner()
        learner.fit([Observation("a", (0.0, 0.0)), Observation("b", (0.1, 0.1))])
        with self.assertRaisesRegex(ValueError, "dimension"):
            learner.predict(Observation("wrong", (0.0,)))

    def test_fit_rejects_duplicate_ids_and_empty_input(self):
        learner = ConceptLearner()
        with self.assertRaisesRegex(ValueError, "empty"):
            learner.fit([])
        with self.assertRaisesRegex(ValueError, "unique"):
            learner.fit([Observation("same", (1.0,)), Observation("same", (2.0,))])

    def test_fit_rejects_inconsistent_dimensions(self):
        with self.assertRaisesRegex(ValueError, "same dimension"):
            ConceptLearner().fit([
                Observation("a", (1.0,)),
                Observation("b", (1.0, 2.0)),
            ])

    def test_observations_reject_nan_infinity_and_boolean_values(self):
        for values in ((float("nan"),), (float("inf"),), (True,)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                Observation("bad", values)

    def test_observation_limit_is_enforced(self):
        learner = ConceptLearner(max_observations=3, min_support=2)
        with self.assertRaisesRegex(ValueError, "max_observations"):
            learner.fit([
                Observation("a", (0.0,)),
                Observation("b", (1.0,)),
                Observation("c", (2.0,)),
                Observation("d", (3.0,)),
            ])

    def test_invalid_configuration_is_rejected(self):
        for kwargs in (
            {"distance_threshold": 0},
            {"distance_threshold": float("nan")},
            {"min_support": 1},
            {"max_observations": 1},
            {"tie_tolerance": -1},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                ConceptLearner(**kwargs)


if __name__ == "__main__":
    unittest.main()
