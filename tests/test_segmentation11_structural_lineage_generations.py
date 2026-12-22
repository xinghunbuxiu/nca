import unittest
from experiments.segmentation11_structural_lineage_generations import audit_structural_lineage_generations


def triad(obs, timestamp, ids=("A","B","C"), parents=None):
    surfaces={"A":"云舟海港","B":"海港山川","C":"山川湖泊",
              "D":"湖泊星河","E":"星河月湾","F":"月湾天际","G":"云天星海","H":"星海月桥","I":"月桥远山"}
    rows=[]
    for i,cid in enumerate(ids):
        row={"occurrence_id":f"{obs}-{cid}","candidate_id":cid,"surface":surfaces[cid],
             "start":(0,2,4)[i],"end":(4,6,8)[i],"observation_id":obs,
             "event_id":f"event-{obs}","source_node_id":f"source-{obs}",
             "timestamp":timestamp,"context":"fixture"}
        if parents is not None:
            row["derived_from_event_ids"]=parents
        rows.append(row)
    return rows


class StructuralLineageGenerationsTests(unittest.TestCase):
    def chain_fixture(self):
        rows=triad("g0","2026-12-01T00:00:00Z")
        rows+=triad("g1a","2026-12-02T00:00:00Z",("A","B","D"),["event-g0"])
        rows+=triad("g1b","2026-12-02T00:00:00Z",("A","C","E"),["event-g0"])
        rows+=triad("g2","2026-12-03T00:00:00Z",("A","E","F"),["event-g1a","event-g1b"])
        rows+=triad("g3","2026-12-04T00:00:00Z",("A","F","B"),["event-g2"])
        return rows

    def test_multi_generation_ancestry_reaches_first_snapshot(self):
        result=audit_structural_lineage_generations(self.chain_fixture())
        g3=next(x for x in result["motif_nodes"] if x["observation_id"]=="g3")
        self.assertTrue(any("g0-A" in ancestor for ancestor in g3["possible_ancestor_motif_instance_ids"]))
        self.assertGreaterEqual(g3["maximum_generation_depth_from_seed"],3)

    def test_split_retains_both_second_generation_nodes(self):
        result=audit_structural_lineage_generations(self.chain_fixture())
        g1=[x for x in result["motif_nodes"] if x["observation_id"] in {"g1a","g1b"}]
        self.assertEqual(len(g1),2)
        self.assertTrue(all(x["predecessor_motif_instance_ids"] for x in g1))

    def test_merge_retains_multiple_predecessors_and_path_count(self):
        result=audit_structural_lineage_generations(self.chain_fixture())
        g2=next(x for x in result["motif_nodes"] if x["observation_id"]=="g2")
        self.assertEqual(len(g2["predecessor_motif_instance_ids"]),2)
        self.assertEqual(g2["candidate_overlap_path_count"],2)
        self.assertEqual(g2["ancestry_status"],"MULTIPLE_POSSIBLE_ANCESTORS")

    def test_ancestor_union_contains_both_split_branches(self):
        result=audit_structural_lineage_generations(self.chain_fixture())
        g2=next(x for x in result["motif_nodes"] if x["observation_id"]=="g2")
        self.assertEqual(len(g2["possible_ancestor_motif_instance_ids"]),3)

    def test_root_evidence_not_multiplied_by_merge_paths(self):
        result=audit_structural_lineage_generations(self.chain_fixture())
        self.assertEqual(result["evidence_accounting"]["independent_root_event_count"],1)
        g2=next(x for x in result["motif_nodes"] if x["observation_id"]=="g2")
        self.assertEqual(g2["independent_root_event_ids"],["event-g0"])
        self.assertEqual(g2["candidate_overlap_path_count"],2)

    def test_new_independent_root_is_separate_from_topology(self):
        rows=self.chain_fixture()+triad("independent","2026-12-05T00:00:00Z",("G","H","I"))
        result=audit_structural_lineage_generations(rows)
        self.assertEqual(result["evidence_accounting"]["independent_root_event_count"],2)
        node=next(x for x in result["motif_nodes"] if x["observation_id"]=="independent")
        self.assertEqual(node["ancestry_status"],"NEW_OR_UNLINKED_LINEAGE_SEED")
        self.assertEqual(node["independent_root_event_ids"],["event-independent"])

    def test_unresolved_parent_is_not_relabelled_as_root(self):
        rows=triad("g0","2026-12-01T00:00:00Z")
        rows+=triad("g1","2026-12-02T00:00:00Z",("A","B","D"),["missing-parent"])
        result=audit_structural_lineage_generations(rows)
        node=next(x for x in result["motif_nodes"] if x["observation_id"]=="g1")
        self.assertEqual(node["independent_root_event_ids"],[])
        self.assertEqual(node["unresolved_event_ids"],["event-g1"])
        self.assertEqual(result["evidence_accounting"]["independent_root_event_count"],1)

    def test_order_invariance(self):
        rows=self.chain_fixture()
        self.assertEqual(audit_structural_lineage_generations(rows),
                         audit_structural_lineage_generations(rows[::-1]))

    def test_all_edges_and_nodes_retained(self):
        result=audit_structural_lineage_generations(self.chain_fixture())
        self.assertTrue(result["invariants"]["all_candidate_overlap_hypotheses_preserved"])
        self.assertTrue(result["invariants"]["all_motif_nodes_retained"])


    def test_single_snapshot_nodes_are_retained_without_transitions(self):
        result=audit_structural_lineage_generations(
            triad("only","2026-12-01T00:00:00Z"))
        self.assertEqual(result["motif_node_count"],1)
        self.assertEqual(result["candidate_overlap_edge_count"],0)
        self.assertEqual(result["motif_nodes"][0]["candidate_overlap_path_count"],1)

    def test_missing_timestamp_rejected(self):
        rows=self.chain_fixture()
        del rows[0]["timestamp"]
        with self.assertRaises(ValueError):
            audit_structural_lineage_generations(rows)


if __name__=="__main__": unittest.main()
