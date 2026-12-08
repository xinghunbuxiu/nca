import unittest

from nca.learning import Example, RuleLearner, evaluate


class RuleInductionTests(unittest.TestCase):
    def training_data(self):
        return [
            Example("cat", ("backbone", "warm_blooded", "lives_on_land"), "animal"),
            Example("dog", ("backbone", "warm_blooded", "lives_on_land"), "animal"),
            Example("eagle", ("backbone", "warm_blooded", "lives_on_land"), "animal"),
            Example("oak", ("chlorophyll", "cell_wall", "lives_on_land"), "plant"),
            Example("fern", ("chlorophyll", "cell_wall", "lives_on_land"), "plant"),
            Example("moss", ("chlorophyll", "cell_wall", "lives_on_land"), "plant"),
        ]

    def test_induces_rules_from_repeated_examples(self):
        learner = RuleLearner(min_support=2, min_precision=0.8)
        rules = learner.fit(self.training_data())
        pairs = {(rule.feature, rule.label) for rule in rules}
        self.assertIn(("backbone", "animal"), pairs)
        self.assertIn(("chlorophyll", "plant"), pairs)

    def test_shared_feature_is_rejected_due_to_counterexamples(self):
        learner = RuleLearner(min_support=2, min_precision=0.8)
        rules = learner.fit(self.training_data())
        self.assertFalse(any(rule.feature == "lives_on_land" for rule in rules))

    def test_rule_exposes_support_counterexamples_and_provenance(self):
        learner = RuleLearner(min_support=2, min_precision=0.8)
        learner.fit(self.training_data())
        rule = next(r for r in learner.rules if r.feature == "backbone")
        self.assertEqual(rule.support, 3)
        self.assertEqual(rule.counterexamples, 0)
        self.assertEqual(rule.evidence_entities, ("cat", "dog", "eagle"))

    def test_unseen_entity_generalizes_from_feature_rule(self):
        learner = RuleLearner(min_support=2, min_precision=0.8)
        learner.fit(self.training_data())
        result = learner.predict("whale", ("backbone", "warm_blooded"))
        self.assertEqual(result["status"], "PREDICTED")
        self.assertEqual(result["label"], "animal")

    def test_unknown_when_no_learned_rule_matches(self):
        learner = RuleLearner(min_support=2, min_precision=0.8)
        learner.fit(self.training_data())
        result = learner.predict("robot", ("metal_shell", "battery"))
        self.assertEqual(result["status"], "UNKNOWN")

    def test_conflict_when_rules_support_multiple_labels(self):
        learner = RuleLearner(min_support=2, min_precision=0.8)
        learner.fit([
            Example("a1", ("shared_a",), "class_a"),
            Example("a2", ("shared_a",), "class_a"),
            Example("b1", ("shared_b",), "class_b"),
            Example("b2", ("shared_b",), "class_b"),
        ])
        result = learner.predict("ambiguous", ("shared_a", "shared_b"))
        self.assertEqual(result["status"], "CONFLICT")

    def test_held_out_evaluation_reports_coverage_and_accuracy(self):
        learner = RuleLearner(min_support=2, min_precision=0.8)
        learner.fit(self.training_data())
        report = evaluate(learner, [
            Example("whale", ("backbone", "warm_blooded"), "animal"),
            Example("cactus", ("chlorophyll", "cell_wall"), "plant"),
            Example("robot", ("metal_shell",), "machine"),
        ])
        self.assertEqual(report["total"], 3)
        self.assertEqual(report["covered"], 2)
        self.assertEqual(report["correct"], 2)
        self.assertAlmostEqual(report["coverage"], 2 / 3)
        self.assertAlmostEqual(report["accuracy"], 2 / 3)
        self.assertEqual(report["selective_accuracy"], 1.0)

    def test_fit_rejects_duplicate_entity_ids(self):
        learner = RuleLearner()
        with self.assertRaises(ValueError):
            learner.fit([
                Example("same", ("f1",), "a"),
                Example("same", ("f2",), "b"),
            ])

    def test_fit_rejects_invalid_thresholds(self):
        with self.assertRaises(ValueError):
            RuleLearner(min_support=0)
        with self.assertRaises(ValueError):
            RuleLearner(min_precision=0)


if __name__ == "__main__":
    unittest.main()
