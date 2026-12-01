import unittest

from nca.facts import Fact, FactMemory
from nca.inference import InferenceEngine


def fact(subject, relation, obj, polarity=True, source="test"):
    return Fact(subject, relation, obj, polarity, f"{subject} {relation} {obj}", source)


class CompositionalInferenceTests(unittest.TestCase):
    def test_inherits_requirement_through_one_class_link(self):
        memory = FactMemory([
            fact("猫", "IS_A", "动物"),
            fact("动物", "REQUIRES", "水"),
        ])
        result = InferenceEngine(memory).query("猫", "REQUIRES", "水")
        self.assertEqual(result["status"], "DERIVED")
        self.assertTrue(result["polarity"])
        self.assertEqual(result["proofs"][0]["rule"], "IS_A_INHERITS_REQUIRES")
        self.assertEqual(len(result["proofs"][0]["facts"]), 2)

    def test_inherits_requirement_through_multiple_class_links(self):
        memory = FactMemory([
            fact("家猫", "IS_A", "猫"),
            fact("猫", "IS_A", "动物"),
            fact("动物", "REQUIRES", "水"),
        ])
        result = InferenceEngine(memory).query("家猫", "REQUIRES", "水")
        self.assertEqual(result["status"], "DERIVED")
        self.assertEqual(len(result["proofs"][0]["facts"]), 3)

    def test_direct_fact_is_not_mislabeled_as_derived(self):
        memory = FactMemory([fact("猫", "REQUIRES", "水")])
        result = InferenceEngine(memory).query("猫", "REQUIRES", "水")
        self.assertEqual(result["status"], "DIRECT")
        self.assertEqual(result["proofs"][0]["kind"], "DIRECT")

    def test_unknown_when_no_rule_connects_the_concepts(self):
        memory = FactMemory([
            fact("猫", "IS_A", "动物"),
            fact("植物", "REQUIRES", "水"),
        ])
        result = InferenceEngine(memory).query("猫", "REQUIRES", "水")
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["proofs"], [])

    def test_does_not_inherit_across_negative_class_membership(self):
        memory = FactMemory([
            fact("猫", "IS_A", "动物", polarity=False),
            fact("动物", "REQUIRES", "水"),
        ])
        result = InferenceEngine(memory).query("猫", "REQUIRES", "水")
        self.assertEqual(result["status"], "UNKNOWN")

    def test_direct_positive_and_negative_evidence_conflict(self):
        memory = FactMemory([
            fact("猫", "REQUIRES", "水", True, "source-a"),
            fact("猫", "REQUIRES", "水", False, "source-b"),
        ])
        result = InferenceEngine(memory).query("猫", "REQUIRES", "水")
        self.assertEqual(result["status"], "CONFLICT")
        self.assertIsNone(result["polarity"])
        self.assertEqual(len(result["proofs"]), 2)

    def test_derived_positive_conflicts_with_direct_negative(self):
        memory = FactMemory([
            fact("猫", "IS_A", "动物"),
            fact("动物", "REQUIRES", "水"),
            fact("猫", "REQUIRES", "水", False, "counter-evidence"),
        ])
        result = InferenceEngine(memory).query("猫", "REQUIRES", "水")
        self.assertEqual(result["status"], "CONFLICT")
        self.assertEqual({p["polarity"] for p in result["proofs"]}, {True, False})

    def test_transitive_is_a_query(self):
        memory = FactMemory([
            fact("家猫", "IS_A", "猫"),
            fact("猫", "IS_A", "动物"),
        ])
        result = InferenceEngine(memory).query("家猫", "IS_A", "动物")
        self.assertEqual(result["status"], "DERIVED")
        self.assertEqual(result["proofs"][0]["rule"], "IS_A_TRANSITIVITY")

    def test_cycles_do_not_cause_infinite_search(self):
        memory = FactMemory([
            fact("猫", "IS_A", "动物"),
            fact("动物", "IS_A", "猫"),
        ])
        result = InferenceEngine(memory).query("猫", "IS_A", "植物")
        self.assertEqual(result["status"], "UNKNOWN")

    def test_rejects_empty_query_terms(self):
        with self.assertRaises(ValueError):
            InferenceEngine(FactMemory()).query("", "IS_A", "动物")


if __name__ == "__main__":
    unittest.main()
