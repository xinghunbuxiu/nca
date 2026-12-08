import unittest

from nca.learning import Example
from nca.revision import IncrementalRuleLearner


class IncrementalRevisionTests(unittest.TestCase):
    def initial_examples(self):
        return [
            Example("cat", ("backbone",), "animal"),
            Example("dog", ("backbone",), "animal"),
            Example("eagle", ("backbone",), "animal"),
        ]

    def test_counterexample_weakens_and_revoke_rule_then_support_restores(self):
        learner = IncrementalRuleLearner(min_support=2, min_precision=0.8)
        for row in self.initial_examples():
            learner.observe(row)
        self.assertEqual(learner.rules[0].precision, 1.0)

        events = learner.observe(Example("cactus", ("backbone",), "plant"))
        self.assertEqual([event["type"] for event in events], ["RULE_REVOKED"])
        self.assertEqual(learner.rules, ())

        events = learner.observe(Example("whale", ("backbone",), "animal"))
        self.assertEqual([event["type"] for event in events], ["RULE_CONFIRMED"])
        self.assertEqual(learner.rules[0].support, 4)
        self.assertEqual(learner.rules[0].counterexamples, 1)
        self.assertAlmostEqual(learner.rules[0].precision, 0.8)

    def test_experience_is_append_only_and_duplicate_entity_is_rejected(self):
        learner = IncrementalRuleLearner()
        learner.observe(Example("cat", ("backbone",), "animal"))
        with self.assertRaises(ValueError):
            learner.observe(Example("cat", ("fur",), "animal"))
        self.assertEqual(len(learner.examples), 1)

    def test_snapshot_restore_preserves_experience_rules_and_events(self):
        learner = IncrementalRuleLearner()
        for row in self.initial_examples():
            learner.observe(row)
        learner.observe(Example("cactus", ("backbone",), "plant"))
        restored = IncrementalRuleLearner.restore(learner.snapshot())
        self.assertEqual(restored.examples, learner.examples)
        self.assertEqual(restored.rules, learner.rules)
        self.assertEqual(restored.events, learner.events)
        self.assertEqual(restored.predict("whale", ("backbone",))["status"], "UNKNOWN")

    def test_restore_rejects_unknown_schema(self):
        with self.assertRaises(ValueError):
            IncrementalRuleLearner.restore({"schema_version": 999})

    def test_rule_weakens_while_still_active_then_is_revoked(self):
        learner = IncrementalRuleLearner(min_support=2, min_precision=0.6)
        learner.observe(Example("a", ("marker",), "x"))
        learner.observe(Example("b", ("marker",), "x"))
        events = learner.observe(Example("c", ("marker",), "y"))
        self.assertEqual([event["type"] for event in events], ["RULE_WEAKENED"])
        events = learner.observe(Example("d", ("marker",), "y"))
        self.assertEqual([event["type"] for event in events], ["RULE_REVOKED"])


if __name__ == "__main__":
    unittest.main()
