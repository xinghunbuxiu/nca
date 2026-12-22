import unittest
from experiments.segmentation11_structural_branch_lineage import audit_structural_branch_lineage


def triad(obs, timestamp, ids=("A","B","C"), spans=((0,4),(2,6),(4,8))):
    surfaces={"A":"云舟海港","B":"海港山川","C":"山川湖泊",
              "D":"湖泊星河","E":"星河月湾","F":"月湾天际"}
    return [{"occurrence_id":f"{obs}-{cid}","candidate_id":cid,"surface":surfaces[cid],
             "start":spans[i][0],"end":spans[i][1],"observation_id":obs,
             "event_id":f"event-{obs}","source_node_id":f"source-{obs}",
             "timestamp":timestamp,"context":"fixture"} for i,cid in enumerate(ids)]


class StructuralBranchLineageTests(unittest.TestCase):
    def test_exact_structural_recurrence(self):
        rows=triad("o1","2026-12-01T00:00:00Z")+triad("o2","2026-12-02T00:00:00Z")
        h=audit_structural_branch_lineage(rows)["transitions"][0]["hypotheses"]
        self.assertEqual(len(h),1); self.assertEqual(h[0]["classification"],"EXACT_STRUCTURAL_RECURRENCE")

    def test_geometry_change(self):
        rows=triad("o1","2026-12-01T00:00:00Z")+triad("o2","2026-12-02T00:00:00Z",
                                                       spans=((0,4),(1,5),(4,8)))
        h=audit_structural_branch_lineage(rows)["transitions"][0]["hypotheses"][0]
        self.assertIn(h["classification"],{"GEOMETRY_ONLY_CHANGE","GEOMETRY_AND_EDGE_TOPOLOGY_CHANGE"})
        self.assertFalse(h["geometry_unchanged"])

    def test_single_candidate_overlap_not_exact(self):
        rows=triad("o1","2026-12-01T00:00:00Z")+triad("o2","2026-12-02T00:00:00Z",("C","D","E"))
        h=audit_structural_branch_lineage(rows)["transitions"][0]["hypotheses"][0]
        self.assertEqual(h["classification"],"PARTIAL_CANDIDATE_OVERLAP")
        self.assertEqual(h["candidate_intersection"],["C"])

    def test_candidate_replacement(self):
        rows=triad("o1","2026-12-01T00:00:00Z")+triad("o2","2026-12-02T00:00:00Z",("D","E","F"))
        h=audit_structural_branch_lineage(rows)["transitions"][0]["hypotheses"][0]
        self.assertEqual(h["classification"],"CANDIDATE_REPLACEMENT")

    def test_split_is_multi_hypothesis(self):
        rows=triad("old","2026-12-01T00:00:00Z")
        rows+=triad("new1","2026-12-02T00:00:00Z",("A","B","D"))
        rows+=triad("new2","2026-12-02T00:00:00Z",("A","C","E"))
        t=audit_structural_branch_lineage(rows)["transitions"][0]
        self.assertEqual(t["pairwise_hypothesis_count"],2)
        self.assertEqual(len(t["split_source_motif_instance_ids"]),1)
        self.assertTrue(all("SOURCE_PARTICIPATES_IN_SPLIT" in h["topology_hypotheses"]
                            for h in t["hypotheses"]))


    def test_merge_is_multi_parent_hypothesis(self):
        rows=triad("old1","2026-12-01T00:00:00Z",("A","B","D"))
        rows+=triad("old2","2026-12-01T00:00:00Z",("A","C","E"))
        rows+=triad("new","2026-12-02T00:00:00Z",("A","B","C"))
        t=audit_structural_branch_lineage(rows)["transitions"][0]
        self.assertEqual(t["pairwise_hypothesis_count"],2)
        self.assertEqual(len(t["merge_target_motif_instance_ids"]),1)
        self.assertTrue(all("TARGET_PARTICIPATES_IN_MERGE" in h["topology_hypotheses"]
                            for h in t["hypotheses"]))

    def test_edge_and_geometry_dimensions_separate(self):
        rows=triad("o1","2026-12-01T00:00:00Z")+triad("o2","2026-12-02T00:00:00Z",
                                                       spans=((0,4),(2,6),(5,9)))
        h=audit_structural_branch_lineage(rows)["transitions"][0]["hypotheses"][0]
        self.assertFalse(h["geometry_unchanged"])
        self.assertIn("edge_topology_unchanged",h)

    def test_all_pairwise_competitors_retained(self):
        rows=triad("o1","2026-12-01T00:00:00Z")
        rows+=triad("o2a","2026-12-02T00:00:00Z")
        rows+=triad("o2b","2026-12-02T00:00:00Z",("A","B","D"))
        t=audit_structural_branch_lineage(rows)["transitions"][0]
        self.assertEqual(t["pairwise_hypothesis_count"],2)

    def test_order_invariance_and_provenance(self):
        rows=triad("o1","2026-12-01T00:00:00Z")+triad("o2","2026-12-02T00:00:00Z")
        a=audit_structural_branch_lineage(rows); b=audit_structural_branch_lineage(rows[::-1])
        self.assertEqual(a,b)
        h=a["transitions"][0]["hypotheses"][0]
        self.assertEqual(len(h["source_provenance"]),3); self.assertEqual(len(h["target_provenance"]),3)

    def test_adjacent_global_snapshots(self):
        rows=triad("o1","2026-12-01T00:00:00Z")+triad("mid","2026-12-02T00:00:00Z",("D","E","F"))
        rows+=triad("o2","2026-12-03T00:00:00Z")
        result=audit_structural_branch_lineage(rows)
        self.assertEqual(result["transition_count"],2)
        self.assertTrue(all(t["global_snapshots_are_adjacent"] for t in result["transitions"]))

    def test_missing_timestamp_rejected(self):
        rows=triad("o1","2026-12-01T00:00:00Z"); del rows[0]["timestamp"]
        with self.assertRaises(ValueError): audit_structural_branch_lineage(rows)


if __name__=="__main__": unittest.main()
