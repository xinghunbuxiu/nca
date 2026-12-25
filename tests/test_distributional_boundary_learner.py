import unittest

from nca.distributional_boundary_learner import DistributionalBoundaryLearner


class DistributionalBoundaryLearnerTests(unittest.TestCase):
    def setUp(self):
        self.observations = {
            "a": "我今天经过青石桥",
            "b": "朋友喜欢青石桥风景",
            "c": "青石桥附近有商店",
            "d": "我们再次来到青石桥",
        }

    def test_learns_recurrent_variable_length_substrings_from_raw_text(self):
        learner = DistributionalBoundaryLearner(
            min_occurrences=3, min_distinct_observations=2
        )
        candidates = learner.fit(self.observations)
        by_surface = {candidate.surface: candidate for candidate in candidates}
        self.assertIn("青石桥", by_surface)
        candidate = by_surface["青石桥"]
        self.assertEqual(candidate.occurrence_count, 4)
        self.assertEqual(candidate.distinct_observation_count, 4)
        self.assertTrue(all(
            self.observations[oid][start:end] == "青石桥"
            for oid, start, end in candidate.occurrences
        ))

    def test_preserves_overlapping_competing_hypotheses(self):
        learner = DistributionalBoundaryLearner(
            min_occurrences=3, min_distinct_observations=2
        )
        candidates = learner.fit(self.observations)
        projected = learner.predict_occurrences("青石桥旁边", candidates)
        spans = {(start, end, surface) for start, end, surface in projected}
        self.assertIn((0, 3, "青石桥"), spans)
        self.assertIn((1, 3, "石桥"), spans)

    def test_single_character_fragments_are_not_emitted_as_word_candidates(self):
        learner = DistributionalBoundaryLearner(
            min_occurrences=2, min_distinct_observations=2
        )
        candidates = learner.fit(self.observations)
        self.assertTrue(all(len(item.surface) >= 2 for item in candidates))

    def test_output_is_independent_of_observation_mapping_order(self):
        learner = DistributionalBoundaryLearner(
            min_occurrences=2, min_distinct_observations=2
        )
        first = [item.to_dict() for item in learner.fit(self.observations)]
        second = [item.to_dict() for item in learner.fit(dict(reversed(list(self.observations.items()))))]
        self.assertEqual(first, second)

    def test_harmonic_context_penalizes_one_sided_entropy(self):
        observations = {
            "a": "甲乙丙丁",
            "b": "戊乙丙丁",
            "c": "己乙丙丁",
            "d": "庚乙丙丁",
        }
        sum_learner = DistributionalBoundaryLearner(
            min_length=2, max_length=2, min_occurrences=2,
            min_distinct_observations=2, context_entropy_mode="sum",
        )
        harmonic_learner = DistributionalBoundaryLearner(
            min_length=2, max_length=2, min_occurrences=2,
            min_distinct_observations=2, context_entropy_mode="harmonic",
        )
        sum_items = {x.surface: x for x in sum_learner.fit(observations)}
        harmonic_items = {x.surface: x for x in harmonic_learner.fit(observations)}
        self.assertIn("乙丙", sum_items)
        self.assertIn("乙丙", harmonic_items)
        self.assertGreater(sum_items["乙丙"].left_entropy, 0.0)
        self.assertEqual(sum_items["乙丙"].right_entropy, 0.0)
        self.assertLess(harmonic_items["乙丙"].score, sum_items["乙丙"].score)

    def test_rejects_invalid_observation_payloads(self):
        learner = DistributionalBoundaryLearner()
        with self.assertRaises(ValueError):
            learner.fit({})
        with self.assertRaises(ValueError):
            learner.fit({"": "文本"})
        with self.assertRaises(ValueError):
            learner.fit({"id": ""})

    def test_rejects_invalid_configuration(self):
        with self.assertRaises(ValueError):
            DistributionalBoundaryLearner(min_length=1)
        with self.assertRaises(ValueError):
            DistributionalBoundaryLearner(max_length=1)
        with self.assertRaises(ValueError):
            DistributionalBoundaryLearner(context_entropy_mode="average")


if __name__ == "__main__":
    unittest.main()
