import unittest
from experiments.segmentation11_topology_perturbation_matrix import audit_topology_perturbation_matrix

class TopologyPerturbationMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=audit_topology_perturbation_matrix()
        cls.cases=cls.result["cases"]
        cls.contrasts=cls.result["one_factor_contrasts"]
        cls.interactions=cls.result["pairwise_interactions"]

    def test_full_factorial_has_thirty_two_cases_eighty_contrasts_and_interactions(self):
        self.assertEqual(self.result["design"]["factor_count"],5)
        self.assertEqual(self.result["design"]["case_count"],32)
        self.assertEqual(self.result["design"]["contrast_count"],80)
        self.assertEqual(self.result["design"]["pairwise_interaction_count"],80)
        self.assertEqual(len({c["case_id"] for c in self.cases}),32)

    def test_each_contrast_changes_exactly_one_factor(self):
        by_id={c["case_id"]:c for c in self.cases}
        for item in self.contrasts:
            a=by_id[item["from_case_id"]]["factors"]; b=by_id[item["to_case_id"]]["factors"]
            self.assertEqual([k for k in a if a[k]!=b[k]],[item["factor"]])

    def test_lineage_changes_root_event_count_but_source_diversity_depends_on_source_factor(self):
        xs=[x for x in self.contrasts if x["factor"]=="event_lineage"]
        self.assertEqual(len(xs),16)
        self.assertTrue(all(x["independent_root_count_changed"] for x in xs))
        for x in xs:
            expected=x["held_constant_factors"]["root_source_diversity"]=="DISTINCT_SOURCES"
            self.assertEqual(x["independent_source_count_changed"],expected)

    def test_source_identity_factor_changes_source_count_only_for_independent_roots(self):
        xs=[x for x in self.contrasts if x["factor"]=="root_source_diversity"]
        self.assertEqual(len(xs),16)
        for x in xs:
            independent=x["held_constant_factors"]["event_lineage"]=="INDEPENDENT_ROOTS"
            self.assertEqual(x["independent_source_count_changed"],independent)
            self.assertFalse(x["independent_root_count_changed"])
            self.assertEqual(x["independent_source_count_changed"],independent)

    def test_context_is_provenance_only(self):
        xs=[x for x in self.contrasts if x["factor"]=="context"]
        self.assertEqual(len(xs),16)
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

    def test_root_event_and_source_counts_are_orthogonal(self):
        for c in self.cases:
            e=c["evidence"]
            factors=c["factors"]
            expected_roots=1 if factors["event_lineage"]=="SHARED_ROOT" else 2
            expected_sources=1 if (
                factors["event_lineage"]=="SHARED_ROOT"
                or factors["root_source_diversity"]=="SAME_SOURCE"
            ) else 2
            self.assertEqual(e["cloud_independent_root_event_count"],expected_roots)
            self.assertEqual(e["cloud_independent_source_node_count"],expected_sources)
            self.assertEqual(len(e["cloud_independent_source_node_ids"]),expected_sources)
            self.assertEqual(e["cloud_ambiguous_root_source_event_ids"],[])

    def test_content_expansion_changes_topology_when_inventory_full(self):
        xs=[x for x in self.contrasts if x["factor"]=="observation_content" and x["held_constant_factors"]["candidate_inventory"]=="FULL"]
        self.assertEqual(len(xs),16)
        self.assertTrue(all(x["relation_topology_changed"] for x in xs))

    def test_content_expansion_hidden_by_restricted_inventory(self):
        xs=[x for x in self.contrasts if x["factor"]=="observation_content" and x["held_constant_factors"]["candidate_inventory"]=="RESTRICTED"]
        self.assertEqual(len(xs),16)
        self.assertTrue(all(not x["relation_topology_changed"] for x in xs))

    def test_inventory_restriction_changes_topology_in_every_stratum(self):
        xs=[x for x in self.contrasts if x["factor"]=="candidate_inventory"]
        self.assertEqual(len(xs),16)
        self.assertTrue(all(x["relation_topology_changed"] for x in xs))

    def test_pairwise_interaction_matrix_detects_two_controlled_interactions(self):
        self.assertEqual(len(self.interactions),80)
        detected=[x for x in self.interactions if x["interaction_detected"]]
        self.assertEqual(len(detected),16)
        pairs={(x["factor_a"],x["factor_b"]) for x in detected}
        self.assertEqual(pairs,{
            ("observation_content","candidate_inventory"),
            ("event_lineage","root_source_diversity"),
        })

    def test_content_inventory_interaction_is_detected_in_all_eight_strata(self):
        xs=[x for x in self.interactions
            if x["factor_a"]=="observation_content" and x["factor_b"]=="candidate_inventory"]
        self.assertEqual(len(xs),8)
        self.assertTrue(all(x["interaction_detected"] for x in xs))
        self.assertTrue(all(x["interaction_dimensions"]["relation_additions_or_removals_differ"] for x in xs))

    def test_lineage_source_interaction_is_detected_in_all_eight_strata(self):
        xs=[x for x in self.interactions
            if x["factor_a"]=="event_lineage" and x["factor_b"]=="root_source_diversity"]
        self.assertEqual(len(xs),8)
        self.assertTrue(all(x["interaction_detected"] for x in xs))
        self.assertTrue(all(x["interaction_dimensions"]["independent_source_count_delta_differs"] for x in xs))

    def test_all_other_factor_pairs_are_negative_controls(self):
        xs=[x for x in self.interactions if (x["factor_a"],x["factor_b"]) not in {
            ("observation_content","candidate_inventory"),
            ("event_lineage","root_source_diversity"),
        }]
        self.assertEqual(len(xs),64)
        self.assertTrue(all(not x["interaction_detected"] for x in xs))

    def test_interaction_analysis_has_no_composite_score_or_winner(self):
        for item in self.interactions:
            self.assertIn("interaction_dimensions",item)
            self.assertNotIn("score",item)
        self.assertEqual(self.result["interpretation_policy"]["selection"],"NO_WINNER_NO_MERGE_NO_SEGMENTATION_PATH")
        self.assertNotIn("score",self.result)

if __name__=="__main__":
    unittest.main()
