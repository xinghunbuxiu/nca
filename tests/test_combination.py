import unittest

from nca.combination import CombinationRuleLearner
from nca.learning import Example


class CombinationRuleTests(unittest.TestCase):
    def training_data(self):
        return [
            Example("cat", ("feature_a", "feature_b"), "animal"),
            Example("dog", ("feature_a", "feature_b"), "animal"),
            Example("eagle", ("feature_a", "feature_b"), "animal"),
            Example("oak", ("feature_a",), "plant"),
            Example("fern", ("feature_b",), "plant"),
            Example("moss", ("unrelated",), "plant"),
        ]

    def test_combination_disambiguates_individually_ambiguous_features(self):
        learner = CombinationRuleLearner(min_support=2, min_precision=0.8, max_features=2)
        rules = learner.fit(self.training_data())
        pairs = {(rule.features, rule.label) for rule in rules}
        self.assertIn((("feature_a", "feature_b"), "animal"), pairs)
        self.assertNotIn((("feature_a",), "animal"), pairs)
        self.assertNotIn((("feature_b",), "animal"), pairs)
        self.assertNotIn((("feature_a",), "plant"), pairs)
        self.assertNotIn((("feature_b",), "plant"), pairs)

    def test_missing_one_required_feature_returns_unknown(self):
        learner = CombinationRuleLearner(max_features=2)
        learner.fit(self.training_data())
        result = learner.predict("unknown_animal", ("feature_a",))
        self.assertEqual(result["status"], "UNKNOWN")

    def test_unseen_entity_with_complete_combination_is_predicted(self):
        learner = CombinationRuleLearner(max_features=2)
        learner.fit(self.training_data())
        result = learner.predict("whale", ("feature_a", "feature_b"))
        self.assertEqual(result["status"], "PREDICTED")
        self.assertEqual(result["label"], "animal")
        self.assertTrue(any(len(rule["features"]) == 2 for rule in result["rules"]))

    def test_conflicting_combinations_are_not_forced_into_one_label(self):
        learner = CombinationRuleLearner(max_features=2)
        learner.fit([
            Example("a1", ("f1", "f2"), "A"),
            Example("a2", ("f1", "f2"), "A"),
            Example("b1", ("f3", "f4"), "B"),
            Example("b2", ("f3", "f4"), "B"),
        ])
        result = learner.predict("ambiguous", ("f1", "f2", "f3", "f4"))
        self.assertEqual(result["status"], "CONFLICT")

    def test_feature_limit_is_enforced(self):
        learner = CombinationRuleLearner(max_features=1)
        learner.fit(self.training_data())
        self.assertFalse(any(len(rule.features) > 1 for rule in learner.rules))

    def test_invalid_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            CombinationRuleLearner(max_features=0)
        with self.assertRaises(ValueError):
            CombinationRuleLearner(min_precision=0)


if __name__ == "__main__":
    unittest.main()
