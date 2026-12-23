import unittest
from experiments.segmentation11_candidate_identity_lineage import audit_candidate_identity_lineage
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_lineage_scoped_support_audit import audit_lineage_scoped_support

class LineageScopedSupportTests(unittest.TestCase):
    def setUp(self):
        self.occ=[{"occurrence_id":"o1","candidate_id":"C0","observation_id":"obs1","event_id":"e1"}]
    def lineage(self, kind="MERGE", parents=("C1","C2"), children=("C3",)):
        transition={"transition_id":"t1","kind":kind,"from_candidate_ids":list(parents),"to_candidate_ids":list(children)}
        return audit_candidate_identity_lineage(self.occ,[transition])
    def links(self, child_parents=("p1","p2"), child="C3"):
        rows=[{"link_id":"p1","candidate_id":"C1","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},
              {"link_id":"p2","candidate_id":"C2","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT"},
              {"link_id":"child","candidate_id":child,"occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT",
               "derived_from_link_ids":list(child_parents)}]
        return rows
    def event(self,lid,eid,stamp):
        return {"lifecycle_event_id":eid,"decision_id":"d-"+eid,"link_id":lid,"from_state":"PROPOSED",
                "to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"reviewer",
                "occurred_at":stamp,"rationale":"independent review","evidence_refs":["fixture:"+eid]}
    def audit(self, lineage, links, events=()):
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,links,events)
        return audit_lineage_scoped_support(lineage,lifecycle)
    def test_merge_parent_acceptance_never_transfers_to_child(self):
        result=self.audit(self.lineage(),self.links(),[
            self.event("p1","e-p1","2026-12-23T10:00:00Z"),
            self.event("p2","e-p2","2026-12-23T10:01:00Z")])
        self.assertEqual(result["active_link_ids"],["p1","p2"])
        self.assertEqual(result["derived_link_parent_map"],{"child":["p1","p2"]})
        self.assertTrue(all(result["invariants"].values()))
    def test_child_only_active_after_own_explicit_acceptance(self):
        result=self.audit(self.lineage(),self.links(),[self.event("child","e-child","2026-12-23T10:00:00Z")])
        self.assertEqual(result["active_link_ids"],["child"])
        self.assertTrue(all(result["invariants"].values()))
    def test_missing_parent_link_rejected(self):
        with self.assertRaises(ValueError):
            self.audit(self.lineage(),self.links(("p1","missing")))
    def test_parents_must_share_same_merge_transition(self):
        lineage=audit_candidate_identity_lineage(self.occ,[
            {"transition_id":"m1","kind":"MERGE","from_candidate_ids":["C1","C4"],"to_candidate_ids":["C3"]},
            {"transition_id":"m2","kind":"MERGE","from_candidate_ids":["C2","C5"],"to_candidate_ids":["C6"]}])
        with self.assertRaises(ValueError):
            self.audit(lineage,self.links(("p1","p2")))
    def test_restructure_multi_parent_supported(self):
        lineage=self.lineage("RESTRUCTURE",("C1","C2"),("C3","C4"))
        result=self.audit(lineage,self.links())
        self.assertTrue(result["invariants"]["multi_parent_derivations_match_exactly_one_transition"])
    def test_alias_and_plural_field_conflict_rejected(self):
        rows=self.links()
        rows[2]["derived_from_link_id"]="p1"
        with self.assertRaises(ValueError):
            self.audit(self.lineage(),rows)
    def test_single_parent_legacy_field_remains_supported(self):
        lineage=self.lineage("SPLIT",("C1",),("C3","C4"))
        rows=[{"link_id":"p1","candidate_id":"C1","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},
              {"link_id":"child","candidate_id":"C3","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT","derived_from_link_id":"p1"}]
        result=self.audit(lineage,rows)
        self.assertEqual(result["derived_link_parent_map"],{"child":["p1"]})
    def test_duplicate_transition_ids_rejected(self):
        lineage=self.lineage()
        lineage["transitions"].append(dict(lineage["transitions"][0]))
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links(),[])
        with self.assertRaises(ValueError):
            audit_lineage_scoped_support(lineage,lifecycle)
    def test_candidate_lineage_cycle_rejected(self):
        lineage=self.lineage()
        lineage["transitions"].append({"transition_id":"back-edge","kind":"REVISION",
            "from_candidate_ids":["C3"],"to_candidate_ids":["C1"]})
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links(),[])
        with self.assertRaises(ValueError):
            audit_lineage_scoped_support(lineage,lifecycle)
    def test_ambiguous_duplicate_merge_transition_rejected(self):
        lineage=self.lineage()
        duplicate=dict(lineage["transitions"][0]); duplicate["transition_id"]="t2"
        lineage["transitions"].append(duplicate)
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links(),[])
        with self.assertRaises(ValueError):
            audit_lineage_scoped_support(lineage,lifecycle)
    def test_detects_accepted_child_without_own_review(self):
        rows=self.links()
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,rows,[self.event("p1","e-p1","2026-12-23T10:00:00Z")])
        next(x for x in lifecycle["links"] if x["link_id"]=="child")["lifecycle_state"]="ACCEPTED"
        result=audit_lineage_scoped_support(self.lineage(),lifecycle)
        self.assertFalse(result["invariants"]["no_accepted_link_without_own_explicit_acceptance"])

if __name__=="__main__": unittest.main()
