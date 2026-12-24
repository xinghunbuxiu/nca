import unittest

from nca.facts import Fact, FactMemory, FactRevision
from nca.derivation_graph import DerivationGraph
from nca.typed_derivation_rules import TypedRule, TypedRuleRegistry, TYPED_RULE_REGISTRY


class DerivationGraphTests(unittest.TestCase):
    def setUp(self):
        self.cat_animal = Fact("猫", "IS_A", "动物", True, "猫属于动物。", "s1")
        self.animal_life = Fact("动物", "IS_A", "生物", True, "动物属于生物。", "s2")
        self.life_water = Fact("生物", "REQUIRES", "水", True, "生物需要水。", "s3")
        self.memory = FactMemory([self.cat_animal, self.animal_life, self.life_water])
        self.graph = DerivationGraph("g1")

    def build_chain(self, memory=None):
        memory = memory or self.memory
        first = self.graph.add_validated(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "IS_A_TRANSITIVITY", "1",
            [self.graph.fact_ref(self.cat_animal), self.graph.fact_ref(self.animal_life)],
            memory)
        second = self.graph.add_validated(
            {"subject": "猫", "relation": "REQUIRES", "object": "水", "polarity": True},
            "IS_A_INHERITS_REQUIRES", "1",
            [self.graph.derivation_ref("g1", first.derivation_id),
             self.graph.fact_ref(self.life_water)], memory)
        return first, second

    def test_typed_fact_to_derivation_to_derivation_chain(self):
        first, second = self.build_chain()
        self.assertEqual([x["status"] for x in self.graph.reconcile(self.memory)],
                         ["ACTIVE", "ACTIVE"])
        restored = DerivationGraph.restore(self.graph.snapshot(), self.memory)
        self.assertEqual(restored.snapshot(), self.graph.snapshot())

    def test_superseded_base_fact_stales_all_descendants(self):
        first, _ = self.build_chain()
        replacement = Fact("动物", "IS_A", "植物", True, "动物属于植物。", "s4")
        revised = FactMemory([self.cat_animal, self.animal_life, self.life_water, replacement], [
            FactRevision("r1", "动物", "IS_A", "s2", "s4", "生物", "植物",
                         True, True, "correction", 1, self.animal_life.evidence,
                         replacement.evidence)
        ])
        self.assertEqual([x["status"] for x in self.graph.reconcile(revised)],
                         ["STALE", "STALE"])

    def test_missing_fact_parent_is_unverifiable_through_descendants(self):
        self.build_chain()
        incomplete = FactMemory([self.cat_animal, self.animal_life])
        self.assertEqual([x["status"] for x in self.graph.reconcile(incomplete)],
                         ["ACTIVE", "UNVERIFIABLE"])

    def test_rejects_forward_self_and_cross_session_derivation_refs(self):
        ref = self.graph.derivation_ref("g1", "g1:graph-derivation:1")
        conclusion = {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True}
        for bad in (ref, self.graph.derivation_ref("other", "other:graph-derivation:1")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.graph.add(conclusion, "R", "1", [bad], self.memory)

    def test_rejects_duplicate_typed_parent_refs_and_malformed_refs(self):
        ref = self.graph.fact_ref(self.cat_animal)
        conclusion = {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True}
        with self.assertRaisesRegex(ValueError, "unique"):
            self.graph.add(conclusion, "R", "1", [ref, ref], self.memory)
        with self.assertRaises(ValueError):
            self.graph.add(conclusion, "R", "1", [dict(ref, extra=True)], self.memory)

    def test_rejects_forged_and_missing_refs_on_restore(self):
        self.build_chain()
        payload = self.graph.snapshot()
        payload["nodes"][0]["parent_refs"][0]["fact"]["source"] = "forged"
        with self.assertRaisesRegex(ValueError, "missing from archive"):
            DerivationGraph.restore(payload, self.memory)

    def test_restore_rejects_boolean_sequence_even_when_equal_to_integer(self):
        self.build_chain()
        payload = self.graph.snapshot()
        payload["nodes"][0]["sequence"] = True
        with self.assertRaisesRegex(ValueError, "identity or rule fields"):
            DerivationGraph.restore(payload, self.memory)

    def test_restore_rejects_non_string_node_identity_and_rule_fields(self):
        self.build_chain()
        for field, value in (("derivation_id", 1), ("session_id", 1),
                             ("rule_id", 1), ("rule_version", 1)):
            payload = self.graph.snapshot()
            payload["nodes"][0][field] = value
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, "identity or rule fields"):
                    DerivationGraph.restore(payload, self.memory)

    def test_restore_recomputes_semantics_and_excludes_forged_conclusion(self):
        self.build_chain()
        payload = self.graph.snapshot()
        payload["nodes"][0]["conclusion"]["object"] = "植物"
        restored = DerivationGraph.restore(payload, self.memory)
        statuses = restored.reconcile(self.memory)
        self.assertEqual([item["status"] for item in statuses],
                         ["INVALIDATED", "INVALIDATED"])
        self.assertEqual(restored.active_conclusions(self.memory), [])
        self.assertEqual(restored.find_active_conclusions(
            self.memory, "猫", "IS_A", "植物"), [])

    def test_exact_query_admission_returns_only_active_derived_claims(self):
        self.build_chain()
        admitted = self.graph.find_active_conclusions(
            self.memory, "猫", "REQUIRES", "水")
        self.assertEqual(len(admitted), 1)
        self.assertEqual(admitted[0]["conclusion"]["object"], "水")
        replacement = Fact("动物", "IS_A", "植物", True, "动物属于植物。", "s4")
        revised = FactMemory([self.cat_animal, self.animal_life, self.life_water, replacement], [
            FactRevision("r1", "动物", "IS_A", "s2", "s4", "生物", "植物",
                         True, True, "correction", 1, self.animal_life.evidence,
                         replacement.evidence)
        ])
        self.assertEqual(self.graph.find_active_conclusions(
            revised, "猫", "REQUIRES", "水"), [])

    def test_restore_keeps_unknown_historical_rule_auditable_but_not_admissible(self):
        self.build_chain()
        payload = self.graph.snapshot()
        payload["nodes"][0]["rule_version"] = "retired-version"
        restored = DerivationGraph.restore(payload, self.memory)
        statuses = restored.reconcile(self.memory)
        self.assertEqual([item["status"] for item in statuses],
                         ["INVALIDATED", "INVALIDATED"])
        self.assertEqual(restored.active_conclusions(self.memory), [])

    def test_derived_conclusions_never_enter_fact_memory(self):
        self.build_chain()
        self.assertFalse(any(f.subject == "猫" and f.relation == "REQUIRES"
                             for f in self.memory.all_facts))

    def test_retired_rule_invalidates_node_and_all_descendants(self):
        self.build_chain()
        retired = TypedRuleRegistry([
            TypedRule("IS_A_INHERITS_REQUIRES", "1", "inherit-v1",
                      TYPED_RULE_REGISTRY._rules[("IS_A_INHERITS_REQUIRES", "1")].validator)
        ])
        statuses = self.graph.reconcile(self.memory, registry=retired)
        self.assertEqual([x["status"] for x in statuses],
                         ["INVALIDATED", "INVALIDATED"])

    def test_historical_rule_validator_keeps_old_version_verifiable(self):
        self.graph.add_validated(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "IS_A_TRANSITIVITY", "1",
            [self.graph.fact_ref(self.cat_animal), self.graph.fact_ref(self.animal_life)],
            self.memory)
        historical = TypedRuleRegistry([
            TYPED_RULE_REGISTRY._rules[("IS_A_TRANSITIVITY", "1")],
            TypedRule("IS_A_TRANSITIVITY", "2", "future-v2", lambda c, p: False)
        ])
        self.assertEqual(self.graph.reconcile(self.memory, registry=historical)[0]["status"],
                         "ACTIVE")

    def test_rule_semantic_failure_invalidates_even_with_active_parents(self):
        self.graph.add_validated(
            {"subject": "猫", "relation": "IS_A", "object": "生物", "polarity": True},
            "IS_A_TRANSITIVITY", "1",
            [self.graph.fact_ref(self.cat_animal), self.graph.fact_ref(self.animal_life)],
            self.memory)
        rejecting = TypedRuleRegistry([
            TypedRule("IS_A_TRANSITIVITY", "1", "reject-all", lambda c, p: False)
        ])
        self.assertEqual(self.graph.reconcile(self.memory, registry=rejecting)[0]["status"],
                         "INVALIDATED")


if __name__ == "__main__":
    unittest.main()
