import unittest

from nca.facts import Fact, FactMemory, FactRevision
from nca.derivation_graph import DerivationGraph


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


if __name__ == "__main__":
    unittest.main()
