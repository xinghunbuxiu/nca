import unittest

from nca.derivation_graph import DerivationGraph
from nca.derivation_query import DerivationQueryEngine
from nca.facts import Fact, FactMemory


class DerivationQueryEngineTests(unittest.TestCase):
    def make(self, facts=()):
        memory = FactMemory(facts)
        graph = DerivationGraph("query-session")
        return memory, graph, DerivationQueryEngine(memory, graph)

    def test_direct_path_does_not_create_graph_derivation(self):
        memory, graph, engine = self.make([
            Fact("猫", "REQUIRES", "水", True, "猫需要水。", "turn:1")
        ])
        result = engine.answer_question("猫需要水吗？")
        self.assertEqual(result["status"], "DIRECT")
        self.assertEqual(result["query_evidence"]["path"], "DIRECT")
        self.assertEqual(graph.nodes, [])

    def test_derived_path_is_admitted_with_exact_fact_parents(self):
        facts = [
            Fact("猫", "IS_A", "动物", True, "猫属于动物。", "turn:1"),
            Fact("动物", "REQUIRES", "水", True, "动物需要水。", "turn:2"),
        ]
        memory, graph, engine = self.make(facts)
        result = engine.answer_question("猫需要水吗？")
        self.assertEqual(result["status"], "DERIVED")
        evidence = result["query_evidence"]
        self.assertEqual(evidence["path"], "DERIVED")
        self.assertEqual(evidence["graph_admission"], "ADMITTED")
        self.assertEqual(len(evidence["derivations"]), 1)
        self.assertEqual(len(graph.nodes), 1)
        self.assertEqual(len(memory.facts), 2)
        self.assertFalse(any(f.subject == "猫" and f.relation == "REQUIRES"
                             for f in memory.all_facts))

    def test_repeated_derived_query_is_idempotent(self):
        _, graph, engine = self.make([
            Fact("猫", "IS_A", "动物", True, "猫属于动物。", "turn:1"),
            Fact("动物", "REQUIRES", "水", True, "动物需要水。", "turn:2"),
        ])
        first = engine.answer_question("猫需要水吗？")
        second = engine.answer_question("猫需要水吗？")
        self.assertEqual(len(graph.nodes), 1)
        self.assertEqual(first["query_evidence"], second["query_evidence"])

    def test_conflict_path_blocks_graph_admission(self):
        _, graph, engine = self.make([
            Fact("猫", "REQUIRES", "水", True, "猫需要水。", "turn:1"),
            Fact("猫", "REQUIRES", "水", False, "猫不需要水。", "turn:2"),
        ])
        result = engine.answer_question("猫需要水吗？")
        self.assertEqual(result["status"], "CONFLICT")
        self.assertEqual(result["query_evidence"]["graph_admission"], "BLOCKED")
        self.assertEqual(graph.nodes, [])

    def test_unknown_path_does_not_infer_or_create_nodes(self):
        _, graph, engine = self.make([])
        result = engine.answer_question("猫需要水吗？")
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["query_evidence"]["path"], "UNKNOWN")
        self.assertEqual(graph.nodes, [])

    def test_superseded_parent_removes_graph_admission_and_query_becomes_unknown(self):
        old = Fact("动物", "REQUIRES", "水", True, "动物需要水。", "turn:2")
        memory, graph, engine = self.make([
            Fact("猫", "IS_A", "动物", True, "猫属于动物。", "turn:1"), old
        ])
        self.assertEqual(engine.answer_question("猫需要水吗？")["status"], "DERIVED")
        replacement = Fact("动物", "REQUIRES", "食物", True,
                           "不对，动物需要食物。", "turn:3")
        memory.add(replacement)
        from nca.facts import FactRevision
        memory.add_revision(FactRevision(
            "revision:1", "动物", "REQUIRES", "turn:2", "turn:3",
            "水", "食物", True, True, "EXPLICIT_USER_CORRECTION", 1,
            "动物需要水。", "不对，动物需要食物。"))
        result = engine.answer_question("猫需要水吗？")
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["query_evidence"]["graph_admission"], "NONE")
        self.assertEqual(graph.reconcile(memory)[0]["status"], "STALE")

    def test_graph_admission_never_uses_forged_invalidated_node(self):
        memory, graph, engine = self.make([
            Fact("猫", "IS_A", "动物", True, "猫属于动物。", "turn:1"),
            Fact("动物", "REQUIRES", "水", True, "动物需要水。", "turn:2"),
        ])
        result = engine.answer_question("猫需要水吗？")
        node = graph.nodes[0]
        node.conclusion["object"] = "食物"
        follow_up = engine.answer_question("猫需要水吗？")
        self.assertEqual(follow_up["status"], "DERIVED")
        self.assertEqual(follow_up["query_evidence"]["graph_admission"], "ADMITTED")
        self.assertNotIn(node.derivation_id, {
            item["derivation_id"] for item in follow_up["query_evidence"]["derivations"]
        })
        self.assertEqual(graph.reconcile(memory)[0]["status"], "INVALIDATED")


if __name__ == "__main__":
    unittest.main()
