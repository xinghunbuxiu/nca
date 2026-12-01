import unittest

from nca.feature_discovery import FeatureDiscovery, evaluate
from nca.learning import Example


class FeatureDiscoveryTests(unittest.TestCase):
    def ambiguous_training_data(self):
        return [
            Example("cat", ("feature_a", "feature_b"), "animal"),
            Example("dog", ("feature_a", "feature_b"), "animal"),
            Example("eagle", ("feature_a", "feature_b"), "animal"),
            Example("oak", ("feature_a",), "plant"),
            Example("fern", ("feature_b",), "plant"),
            Example("moss", ("unrelated",), "plant"),
        ]

    def test_discovers_pair_when_single_features_are_not_reliable(self):
        learner = FeatureDiscovery(
            min_support=2, min_precision=0.8, max_features=2
        )
        rules = learner.fit(self.ambiguous_training_data())
        pairs = {(rule.features, rule.label) for rule in rules}
        self.assertIn((("feature_a", "feature_b"), "animal"), pairs)
        self.assertFalse(any(len(rule.features) == 1 for rule in rules))

    def test_predicts_with_discovered_pair_and_preserves_provenance(self):
        learner = FeatureDiscovery(max_features=2)
        learner.fit(self.ambiguous_training_data())
        result = learner.predict("whale", ("feature_a", "feature_b"))
        self.assertEqual(result["status"], "PREDICTED")
        self.assertEqual(result["label"], "animal")
        self.assertEqual(
            result["rules"][0]["evidence_entities"], ["cat", "dog", "eagle"]
        )

    def test_qualifying_simple_rule_subsumes_its_superset(self):
        learner = FeatureDiscovery(max_features=2)
        learner.fit([
            Example("a1", ("f1", "f2"), "A"),
            Example("a2", ("f1", "f2"), "A"),
            Example("a3", ("f1",), "A"),
            Example("b1", ("other",), "B"),
            Example("b2", ("other",), "B"),
        ])
        self.assertIn((("f1",), "A"), {
            (rule.features, rule.label) for rule in learner.rules
        })
        self.assertNotIn((("f1", "f2"), "A"), {
            (rule.features, rule.label) for rule in learner.rules
        })

    def test_disjoint_matching_rules_return_conflict(self):
        learner = FeatureDiscovery(max_features=2)
        learner.fit([
            Example("a1", ("a", "aa"), "A"),
            Example("a2", ("a", "aa"), "A"),
            Example("b1", ("b", "bb"), "B"),
            Example("b2", ("b", "bb"), "B"),
        ])
        result = learner.predict("mixed", ("a", "aa", "b", "bb"))
        self.assertEqual(result["status"], "CONFLICT")

    def test_unknown_when_no_discovered_rule_matches(self):
        learner = FeatureDiscovery()
        learner.fit(self.ambiguous_training_data())
        self.assertEqual(
            learner.predict("robot", ("metal",))["status"], "UNKNOWN"
        )

    def test_evaluation_reports_coverage_and_does_not_mutate_model(self):
        learner = FeatureDiscovery(max_features=2)
        learner.fit(self.ambiguous_training_data())
        before = learner.rules
        report = evaluate(learner, [
            Example("whale", ("feature_a", "feature_b"), "animal"),
            Example("cactus", ("feature_a",), "plant"),
            Example("robot", ("metal",), "machine"),
        ])
        self.assertEqual(learner.rules, before)
        self.assertEqual(report["total"], 3)
        self.assertEqual(report["covered"], 1)
        self.assertAlmostEqual(report["coverage"], 1 / 3)
        self.assertAlmostEqual(report["accuracy"], 1 / 3)
        self.assertEqual(report["selective_accuracy"], 1.0)
        self.assertEqual(report["max_rule_features"], 2)
        self.assertEqual(report["search_size"], 6)

    def test_search_limit_fails_explicitly_instead_of_truncating(self):
        learner = FeatureDiscovery(max_features=3, max_candidates=5)
        with self.assertRaisesRegex(ValueError, "max_candidates"):
            learner.fit(self.ambiguous_training_data())

    def test_complexity_penalty_changes_candidate_score(self):
        low_penalty = FeatureDiscovery(
            max_features=2, complexity_penalty=0.0
        )
        high_penalty = FeatureDiscovery(
            max_features=2, complexity_penalty=0.2
        )
        data = self.ambiguous_training_data()
        low_penalty.fit(data)
        high_penalty.fit(data)
        self.assertAlmostEqual(low_penalty.rules[0].score, 0.5)
        self.assertAlmostEqual(high_penalty.rules[0].score, 0.3)

    def test_invalid_configuration_is_rejected(self):
        for kwargs in (
            {"min_support": 0},
            {"min_precision": 0},
            {"max_features": 0},
            {"max_candidates": 0},
            {"complexity_penalty": -0.1},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                FeatureDiscovery(**kwargs)

    def test_duplicate_entities_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            FeatureDiscovery().fit([
                Example("same", ("a",), "A"),
                Example("same", ("b",), "B"),
            ])


if __name__ == "__main__":
    unittest.main()
