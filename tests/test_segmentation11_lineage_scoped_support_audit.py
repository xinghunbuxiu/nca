import unittest
from experiments.segmentation11_candidate_identity_lineage import audit_candidate_identity_lineage
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_lineage_scoped_support_audit import audit_lineage_scoped_support

class LineageScopedSupportTests(unittest.TestCase):
    def setUp(self):
        self.occ=[{"occurrence_id":"o1","candidate_id":"C0","observation_id":"obs1","event_id":"e1"}]
        self.transitions=[{"transition_id":"split-1","kind":"SPLIT","from_candidate_ids":["C0"],"to_candidate_ids":["C1","C2"]}]
        self.lineage=audit_candidate_identity_lineage(self.occ,self.transitions)
        self.links=[
            {"link_id":"parent","candidate_id":"C0","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},
            {"link_id":"child","candidate_id":"C1","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT","derived_from_link_id":"parent"}]
    def event(self,lid,eid,stamp):
        return {"lifecycle_event_id":eid,"decision_id":"d-"+eid,"link_id":lid,"from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"reviewer","occurred_at":stamp,"rationale":"independent child review","evidence_refs":["fixture:"+eid]}
    def test_parent_acceptance_does_not_transfer_to_child(self):
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links,[self.event("parent","e-parent","2026-12-22T10:00:00Z")])
        result=audit_lineage_scoped_support(self.lineage,lifecycle)
        self.assertEqual(result["active_link_ids"],["parent"])
        self.assertTrue(all(result["invariants"].values()))
    def test_child_requires_its_own_explicit_acceptance(self):
        events=[self.event("parent","e-parent","2026-12-22T10:00:00Z"),self.event("child","e-child","2026-12-22T10:01:00Z")]
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links,events)
        result=audit_lineage_scoped_support(self.lineage,lifecycle)
        self.assertEqual(set(result["independently_accepted_link_ids"]),{"parent","child"})
        self.assertTrue(all(result["invariants"].values()))
    def test_detects_accepted_child_without_own_review(self):
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links,[self.event("parent","e-parent","2026-12-22T10:00:00Z")])
        next(row for row in lifecycle["links"] if row["link_id"]=="child")["lifecycle_state"]="ACCEPTED"
        result=audit_lineage_scoped_support(self.lineage,lifecycle)
        self.assertFalse(result["invariants"]["no_accepted_link_without_own_explicit_acceptance"])
    def test_rejects_non_descendant_candidate(self):
        bad=[dict(self.links[0]),dict(self.links[1],candidate_id="C2-unrelated")]
        with self.assertRaises(ValueError):
            lifecycle=audit_candidate_support_link_lifecycle(self.occ,bad,[])
            audit_lineage_scoped_support(self.lineage,lifecycle)
    def test_rejects_missing_parent_link(self):
        bad=[dict(self.links[1],derived_from_link_id="absent")]
        with self.assertRaises(ValueError):
            lifecycle=audit_candidate_support_link_lifecycle(self.occ,bad,[])
            audit_lineage_scoped_support(self.lineage,lifecycle)

if __name__=="__main__": unittest.main()
