import unittest

from experiments.segmentation11_structural_lineage_generations import audit_structural_lineage_generations
from experiments.segmentation11_branch_merge_factorial import build_branch_merge_factorial_fixture


class StructuralBranchMergeFactorialTests(unittest.TestCase):
    def setUp(self):
        self.result = audit_structural_lineage_generations(build_branch_merge_factorial_fixture())
        self.nodes = {row["observation_id"]: row for row in self.result["motif_nodes"]}
        self.edges = {(row["source_motif_instance_id"].split("|")[0].rsplit("-", 1)[0],
                        row["target_motif_instance_id"].split("|")[0].rsplit("-", 1)[0])
                      for row in self.result["candidate_overlap_edges"]}

    def test_all_six_snapshots_and_ten_motif_instances_are_retained(self):
        self.assertEqual(self.result["global_timestamps"], [
            "2026-12-01T00:00:00Z", "2026-12-02T00:00:00Z",
            "2026-12-03T00:00:00Z", "2026-12-04T00:00:00Z",
            "2026-12-05T00:00:00Z", "2026-12-06T00:00:00Z"])
        self.assertEqual(self.result["motif_node_count"], 10)

    def test_split_cross_links_and_merge_edges_are_exact(self):
        expected = {
            ("A0", "A1"), ("A0", "A2"),
            ("A1", "B1"), ("A1", "B2"),
            ("A2", "B2"), ("A2", "B3"),
            ("B1", "C0"), ("B2", "C0"), ("B3", "C0"),
            ("C0", "D1"), ("C0", "D2"),
            ("D1", "E0"), ("D2", "E0"),
        }
        self.assertEqual(self.edges, expected)
        self.assertEqual(self.result["candidate_overlap_edge_count"], len(expected))

    def test_cross_branch_reconvergence_preserves_all_routes(self):
        self.assertEqual(self.nodes["B2"]["candidate_overlap_path_count"], 2)
        self.assertEqual(self.nodes["C0"]["candidate_overlap_path_count"], 4)
        self.assertEqual(self.nodes["D1"]["candidate_overlap_path_count"], 4)
        self.assertEqual(self.nodes["D2"]["candidate_overlap_path_count"], 4)
        self.assertEqual(self.nodes["E0"]["candidate_overlap_path_count"], 8)

    def test_merge_ancestor_union_contains_every_prior_motif(self):
        self.assertEqual(len(self.nodes["C0"]["possible_ancestor_motif_instance_ids"]), 6)
        self.assertEqual(len(self.nodes["E0"]["possible_ancestor_motif_instance_ids"]), 9)

    def test_structural_route_multiplicity_does_not_multiply_root_evidence(self):
        self.assertEqual(self.result["evidence_accounting"]["independent_root_event_count"], 1)
        self.assertEqual(self.nodes["E0"]["independent_root_event_ids"], ["event-A0"])
        self.assertEqual(self.nodes["E0"]["candidate_overlap_path_count"], 8)

    def test_input_order_does_not_change_topology_or_accounting(self):
        reverse = audit_structural_lineage_generations(build_branch_merge_factorial_fixture()[::-1])
        self.assertEqual(self.result, reverse)

    def test_all_module_invariants_remain_true(self):
        self.assertTrue(all(self.result["invariants"].values()))


if __name__ == "__main__":
    unittest.main()
