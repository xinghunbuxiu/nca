import unittest

from nca.facts import Fact, FactMemory, FactRevision
from nca.derivation_graph import DerivationGraph
from nca.typed_derivation_rules import TypedRule, TypedRuleRegistry, TYPED_RULE_REGISTRY


class DerivationGraphTests(unittest.TestCase):
    def setUp(self):
        self.a = Fact("猫", "IS_A", "动物", True, "猫属于动物。", "s1")
        self.b = Fact("动物", "REQUIRES", "水", True, "动物需要水。", "s2")
        self.memory = FactMemory([self.a, self.b])
        self.graph = DerivationGraph("g1")

    def test_typed_fact_to_derivation_to_derivation_chain(self):
        first = self.graph.add(
            {"subject": "猫", "relation": "REQUIRES", "object": "水", "polarity": True},
            "INHERIT", "1",
            [self.graph.fact_ref(self.a), self.graph.fact_ref(self.b)], self.memory)
        second = self.graph.add(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "ABSTRACT", "1",
            [self.graph.derivation_ref("g1", first.derivation_id)], self.memory)
        self.assertEqual(
            [item["status"] for item in self.graph.reconcile(self.memory)],
            ["ACTIVE", "ACTIVE"])
        restored = DerivationGraph.restore(self.graph.snapshot(), self.memory)
        self.assertEqual(restored.snapshot(), self.graph.snapshot())

    def test_superseded_base_fact_stales_all_descendants(self):
        first = self.graph.add(
            {"subject": "猫", "relation": "REQUIRES", "object": "水", "polarity": True},
            "INHERIT", "1",
            [self.graph.fact_ref(self.a), self.graph.fact_ref(self.b)], self.memory)
        self.graph.add(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "ABSTRACT", "1",
            [self.graph.derivation_ref("g1", first.derivation_id)], self.memory)
        replacement = Fact("动物", "REQUIRES", "食物", True, "动物需要食物。", "s3")
        revised = FactMemory([self.a, self.b, replacement], [
            FactRevision("r1", "动物", "REQUIRES", "s2", "s3", "水", "食物",
                         True, True, "correction", 1, self.b.evidence, replacement.evidence)
        ])
        self.assertEqual(
            [item["status"] for item in self.graph.reconcile(revised)],
            ["STALE", "STALE"])

    def test_missing_fact_parent_is_unverifiable_through_descendants(self):
        first = self.graph.add(
            {"subject": "猫", "relation": "REQUIRES", "object": "水", "polarity": True},
            "INHERIT", "1",
            [self.graph.fact_ref(self.a), self.graph.fact_ref(self.b)], self.memory)
        self.graph.add(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "ABSTRACT", "1",
            [self.graph.derivation_ref("g1", first.derivation_id)], self.memory)
        incomplete = FactMemory([self.a])
        self.assertEqual(
            [item["status"] for item in self.graph.reconcile(incomplete)],
            ["UNVERIFIABLE", "UNVERIFIABLE"])

    def test_rejects_forward_self_and_cross_session_derivation_refs(self):
        ref = self.graph.derivation_ref("g1", "g1:graph-derivation:1")
        conclusion = {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True}
        for bad in (ref, self.graph.derivation_ref("other", "other:graph-derivation:1")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.graph.add(conclusion, "R", "1", [bad], self.memory)

    def test_rejects_duplicate_typed_parent_refs_and_malformed_refs(self):
        ref = self.graph.fact_ref(self.a)
        conclusion = {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True}
        with self.assertRaisesRegex(ValueError, "unique"):
            self.graph.add(conclusion, "R", "1", [ref, ref], self.memory)
        malformed = dict(ref, extra=True)
        with self.assertRaises(ValueError):
            self.graph.add(conclusion, "R", "1", [malformed], self.memory)

    def test_rejects_forged_and_missing_refs_on_restore(self):
        self.graph.add(
            {"subject": "猫", "relation": "REQUIRES", "object": "水", "polarity": True},
            "INHERIT", "1",
            [self.graph.fact_ref(self.a), self.graph.fact_ref(self.b)], self.memory)
        payload = self.graph.snapshot()
        payload["nodes"][0]["parent_refs"][0]["fact"]["source"] = "forged"
        with self.assertRaisesRegex(ValueError, "missing from archive"):
            DerivationGraph.restore(payload, self.memory)

    def test_derived_conclusions_never_enter_fact_memory(self):
        self.graph.add(
            {"subject": "猫", "relation": "REQUIRES", "object": "水", "polarity": True},
            "INHERIT", "1",
            [self.graph.fact_ref(self.a), self.graph.fact_ref(self.b)], self.memory)
        self.assertFalse(any(f.subject == "猫" and f.relation == "REQUIRES"
                             for f in self.memory.all_facts))


    def test_retired_rule_invalidates_node_and_all_descendants(self):
        first = self.graph.add_validated(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "IS_A_TRANSITIVITY", "1",
            [self.graph.fact_ref(Fact("猫", "IS_A", "动物", True, "猫属于动物。", "x")),
             self.graph.fact_ref(Fact("动物", "IS_A", "生物", True, "动物属于生物。", "y"))],
            FactMemory([
                Fact("猫", "IS_A", "动物", True, "猫属于动物。", "x"),
                Fact("动物", "IS_A", "生物", True, "动物属于生物。", "y")]))
        life_water = Fact("生物", "REQUIRES", "水", True, "生物需要水。", "z")
        full_memory = FactMemory([
            self.a, self.b, life_water,
            Fact("猫", "IS_A", "动物", True, "猫属于动物。", "x"),
            Fact("动物", "IS_A", "生物", True, "动物属于生物。", "y")])
        second = self.graph.add_validated(
            {"subject": "猫", "relation": "REQUIRES", "object": "水", "polarity": True},
            "IS_A_INHERITS_REQUIRES", "1",
            [self.graph.derivation_ref("g1", first.derivation_id),
             self.graph.fact_ref(life_water)], full_memory)
        retired = TypedRuleRegistry([
            TypedRule("IS_A_INHERITS_REQUIRES", "1", "inherit-v1",
                      TYPED_RULE_REGISTRY._rules[("IS_A_INHERITS_REQUIRES", "1")].validator)
        ])
        statuses = self.graph.reconcile(self.memory, registry=retired)
        self.assertEqual([x["status"] for x in statuses],
                         ["INVALIDATED", "INVALIDATED"])

    def test_historical_rule_validator_keeps_old_version_verifiable(self):
        first = self.graph.add_validated(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "IS_A_TRANSITIVITY", "1",
            [self.graph.fact_ref(self.a),
             self.graph.fact_ref(Fact("动物", "IS_A", "生物", True, "动物属于生物。", "s3"))],
            FactMemory([self.a, Fact("动物", "IS_A", "生物", True, "动物属于生物。", "s3")]))
        historical = TypedRuleRegistry([
            TYPED_RULE_REGISTRY._rules[("IS_A_TRANSITIVITY", "1")],
            TypedRule("IS_A_TRANSITIVITY", "2", "future-v2", lambda c, p: False)
        ])
        self.assertEqual(self.graph.reconcile(
            FactMemory([self.a, Fact("动物", "IS_A", "生物", True, "动物属于生物。", "s3")]),
            registry=historical)[0]["status"], "ACTIVE")

    def test_rule_semantic_failure_invalidates_even_with_active_parents(self):
        node = self.graph.add_validated(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "IS_A_TRANSITIVITY", "1",
            [self.graph.fact_ref(self.a),
             self.graph.fact_ref(Fact("动物", "IS_A", "生物", True, "动物属于生物。", "s3"))],
            FactMemory([self.a, Fact("动物", "IS_A", "生物", True, "动物属于生物。", "s3")]))
        rejecting = TypedRuleRegistry([
            TypedRule("IS_A_TRANSITIVITY", "1", "reject-all", lambda c, p: False)
        ])
        statuses = self.graph.reconcile(
            FactMemory([self.a, Fact("动物", "IS_A", "生物", True, "动物属于生物。", "s3")]),
            registry=rejecting)
        self.assertEqual(statuses[0]["status"], "INVALIDATED")


if __name__ == "__main__":
    unittest.main()
