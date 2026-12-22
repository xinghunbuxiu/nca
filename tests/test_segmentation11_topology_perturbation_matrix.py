import unittest
from experiments.segmentation11_topology_perturbation_matrix import audit_topology_perturbation_matrix

class TopologyPerturbationMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=audit_topology_perturbation_matrix()
        cls.cases=cls.result["cases"]
        cls.contrasts=cls.result["one_factor_contrasts"]
    def test_full_factorial_has_sixteen_cases_and_thirty_two_contrasts(self):
        self.assertEqual(self.result["design"]["case_count"],16)
        self.assertEqual(self.result["design"]["contrast_count"],32)
        self.assertEqual(len({c["case_id"] for c in self.cases}),16)
    def test_each_contrast_changes_exactly_one_factor(self):
        by_id={c["case_id"]:c for c in self.cases}
        for item in self.contrasts:
            a=by_id[item["from_case_id"]]["factors"]; b=by_id[item["to_case_id"]]["factors"]
            self.assertEqual([k for k in a if a[k]!=b[k]],[item["factor"]])
    def test_lineage_changes_evidence_not_topology(self):
        xs=[x for x in self.contrasts if x["factor"]=="event_lineage"]
        self.assertEqual(len(xs),8)
        self.assertTrue(all(not x["relation_topology_changed"] and x["independent_root_count_changed"] for x in xs))
    def test_context_is_provenance_only(self):
        xs=[x for x in self.contrasts if x["factor"]=="context"]
        self.assertEqual(len(xs),8)
        self.assertTrue(all(not x["relation_topology_changed"] for x in xs))
        for c in self.cases:
            expected="scene-alpha" if c["factors"]["context"]=="UNCHANGED" else "scene-beta"
            self.assertEqual({r["context"] for r in c["provenance"]},{expected})
    def test_restricted_inventory_preserves_excluded_raw_occurrences(self):
        for c in self.cases:
            if c["factors"]["candidate_inventory"]=="RESTRICTED":
                self.assertIn("port-obs-1",c["raw_occurrence_ids"])
                self.assertIn("port-obs-1",c["excluded_occurrence_ids"])
                self.assertNotIn("port-obs-1",c["eligible_occurrence_ids"])
    def test_content_expansion_adds_occurrence_without_relabeling_existing(self):
        for c in self.cases:
            ids=set(c["raw_occurrence_ids"])
            self.assertEqual("bay-obs-1" in ids,c["factors"]["observation_content"]=="EXPANDED")
            self.assertTrue({"cloud-obs-1","cloud-obs-2"}.issubset(ids))
    def test_lineage_modes_have_expected_root_counts(self):
        for c in self.cases:
            expected=1 if c["factors"]["event_lineage"]=="SHARED_ROOT" else 2
            self.assertEqual(c["evidence"]["cloud_independent_root_event_count"],expected)
    def test_lineage_reports_root_source_diversity_separately(self):
        for case in self.cases:
            evidence=case["evidence"]
            expected=1 if case["factors"]["event_lineage"]=="SHARED_ROOT" else 2
            self.assertEqual(evidence["cloud_independent_source_node_count"],expected)
            self.assertEqual(len(evidence["cloud_independent_source_node_ids"]),expected)
            self.assertEqual(evidence["cloud_ambiguous_root_source_event_ids"],[])

    def test_content_expansion_changes_topology_when_inventory_full(self):
        xs=[x for x in self.contrasts if x["factor"]=="observation_content" and x["held_constant_factors"]["candidate_inventory"]=="FULL"]
        self.assertEqual(len(xs),4); self.assertTrue(all(x["relation_topology_changed"] for x in xs))
    def test_content_expansion_hidden_by_restricted_inventory(self):
        xs=[x for x in self.contrasts if x["factor"]=="observation_content" and x["held_constant_factors"]["candidate_inventory"]=="RESTRICTED"]
        self.assertEqual(len(xs),4); self.assertTrue(all(not x["relation_topology_changed"] for x in xs))
    def test_pairwise_interaction_matrix_has_twenty_four_strata(self):
        interactions=self.result["pairwise_interactions"]
        self.assertEqual(len(interactions),24)
        self.assertEqual(self.result["design"]["pairwise_interaction_count"],24)

    def test_content_inventory_interaction_is_detected_in_all_four_strata(self):
        xs=[x for x in self.result["pairwise_interactions"]
            if x["factor_a"]=="observation_content" and x["factor_b"]=="candidate_inventory"]
        self.assertEqual(len(xs),4)
        self.assertTrue(all(x["interaction_detected"] for x in xs))
        self.assertTrue(all(x["interaction_dimensions"]["relation_additions_or_removals_differ"] for x in xs))

    def test_other_factor_pairs_have_no_fixture_interaction(self):
        xs=[x for x in self.result["pairwise_interactions"]
            if (x["factor_a"],x["factor_b"])!=("observation_content","candidate_inventory")]
        self.assertEqual(len(xs),20)
        self.assertTrue(all(not x["interaction_detected"] for x in xs))

    def test_interaction_analysis_has_no_composite_score(self):
        for item in self.result["pairwise_interactions"]:
            self.assertIn("interaction_dimensions",item)
            self.assertNotIn("score",item)

    def test_no_winner_or_composite_score(self):
        self.assertEqual(self.result["interpretation_policy"]["selection"],"NO_WINNER_NO_MERGE_NO_SEGMENTATION_PATH")
        self.assertNotIn("score",self.result)

if __name__=="__main__": unittest.main()
