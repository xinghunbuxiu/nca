import unittest

from experiments.segmentation11_multilayer_structure_network import build_multilayer_structure_network


def row(oid, cid, surface, start, end, obs="obs", context="chat", event=None, parent=None):
    item = {
        "occurrence_id": oid, "candidate_id": cid, "surface": surface,
        "start": start, "end": end, "observation_id": obs,
        "event_id": event or "evt-" + oid, "source_node_id": "node-" + (event or oid),
        "timestamp": "2026-12-22T00:00:00Z", "context": context,
    }
    if parent:
        item["derived_from_event_id"] = parent
    return item


class MultilayerStructureNetworkTests(unittest.TestCase):
    def fixture(self):
        return [
            row("a", "A", "云舟海港", 0, 4, event="root-a"),
            row("b", "B", "海港山川", 2, 6, event="root-b"),
            row("c", "C", "山川湖泊", 4, 8, event="derived-c", parent="root-a"),
            row("d", "D", "山川河流", 4, 8, event="root-d"),
        ]

    def test_all_five_node_layers_exist(self):
        result = build_multilayer_structure_network(self.fixture())
        self.assertEqual(set(result["nodes"]), {
            "candidate", "occurrence", "relation", "motif", "event"
        })
        self.assertTrue(all(result["invariants"].values()))

    def test_occurrence_and_relation_provenance_is_lossless(self):
        result = build_multilayer_structure_network(self.fixture())
        self.assertEqual(len(result["nodes"]["occurrence"]), 4)
        self.assertTrue(result["invariants"]["all_pairwise_relations_preserved"])
        self.assertTrue(result["invariants"]["each_relation_has_two_endpoint_links"])

    def test_motif_layer_links_all_occurrences(self):
        result = build_multilayer_structure_network(self.fixture())
        self.assertGreater(len(result["nodes"]["motif"]), 0)
        self.assertTrue(result["invariants"]["each_motif_has_three_occurrence_links"])

    def test_derived_event_is_not_counted_as_new_root(self):
        result = build_multilayer_structure_network(self.fixture())
        self.assertEqual(result["counts"]["independent_root_events"], 3)
        self.assertEqual(result["counts"]["event_nodes"], 4)
        self.assertTrue(result["invariants"]["lineage_parent_links_include_missing_parent_refs"])

    def test_missing_parent_is_preserved_as_dangling_lineage_reference(self):
        rows = self.fixture()
        rows.append(row("e", "E", "远山", 0, 2, obs="other", event="partial", parent="missing-root"))
        result = build_multilayer_structure_network(rows)
        self.assertEqual(result["counts"]["unresolved_events"], 1)
        edge = next(edge for edge in result["edges"]
                    if edge["layer"] == "event_lineage" and edge["source"] == "event:missing-root")
        self.assertEqual(edge["parent_status"], "MISSING_PARENT")

    def test_input_order_invariant(self):
        rows = self.fixture()
        self.assertEqual(build_multilayer_structure_network(rows),
                         build_multilayer_structure_network(rows[::-1]))


if __name__ == "__main__":
    unittest.main()
