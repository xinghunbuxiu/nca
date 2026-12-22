import unittest

from experiments.segmentation11_motif_incidence_network import build_motif_incidence_network


def row(oid, cid, surface, start, end, obs="obs", context="chat"):
    return {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": obs,
        "event_id": "evt-" + oid, "source_node_id": "node-" + oid,
        "timestamp": "2026-12-22T00:00:00Z", "context": context,
    }


class MotifIncidenceNetworkTests(unittest.TestCase):
    def fixture(self):
        return [
            row("a", "A", "云舟海港", 0, 4),
            row("b", "B", "海港山川", 2, 6),
            row("c", "C", "山川湖泊", 4, 8),
            row("d", "D", "山川河流", 4, 8),
        ]

    def test_shared_candidate_becomes_branch_node(self):
        result = build_motif_incidence_network(self.fixture())
        by_id = {item["candidate_id"]: item for item in result["candidate_nodes"]}
        self.assertGreaterEqual(by_id["A"]["motif_degree"], 2)
        self.assertEqual(by_id["A"]["participation"], "SHARED_BRANCH_NODE")
        self.assertGreaterEqual(result["shared_branch_candidate_count"], 2)

    def test_motif_instances_are_not_merged(self):
        result = build_motif_incidence_network(self.fixture())
        self.assertEqual(result["motif_instance_count"],
                         len({item["motif_id"] for item in result["motif_nodes"]}))
        self.assertTrue(result["invariants"]["no_motif_instance_merged_across_observations"])

    def test_all_incidence_edges_are_preserved(self):
        result = build_motif_incidence_network(self.fixture())
        self.assertEqual(result["incidence_edge_count"],
                         result["motif_instance_count"] * 3)
        self.assertTrue(result["invariants"]["all_candidate_motif_incidence_edges_retained"])

    def test_shared_candidate_motif_adjacency_is_explicit(self):
        result = build_motif_incidence_network(self.fixture())
        self.assertTrue(result["motif_adjacency"])
        self.assertTrue(all(edge["shared_candidate_count"] >= 1
                            for edge in result["motif_adjacency"]))

    def test_context_and_observation_remain_distinct(self):
        rows = self.fixture()
        rows += [
            row("a2", "A", "云舟海港", 0, 4, "doc", "document"),
            row("b2", "B", "海港山川", 2, 6, "doc", "document"),
            row("c2", "C", "山川湖泊", 4, 8, "doc", "document"),
        ]
        result = build_motif_incidence_network(rows)
        motif_ids = [node["motif_id"] for node in result["motif_nodes"]]
        self.assertEqual(len(motif_ids), len(set(motif_ids)))
        self.assertTrue(any(node["context"] == "document" for node in result["motif_nodes"]))
        self.assertTrue(result["invariants"]["all_occurrence_provenance_retained"])

    def test_input_order_invariant(self):
        rows = self.fixture()
        self.assertEqual(build_motif_incidence_network(rows),
                         build_motif_incidence_network(rows[::-1]))


if __name__ == "__main__":
    unittest.main()
