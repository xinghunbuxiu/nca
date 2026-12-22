import unittest
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_active_support_projection_audit import audit_active_support_projection

class ActiveSupportProjectionTests(unittest.TestCase):
    def setUp(self):
        self.occ=[{"occurrence_id":"o1","candidate_id":"A"},{"occurrence_id":"o2","candidate_id":"A"}]
        self.links=[
            {"link_id":"l1","candidate_id":"A","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},
            {"link_id":"l2","candidate_id":"B","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT"},
            {"link_id":"l3","candidate_id":"B","occurrence_id":"o2","relation_type":"HYPOTHESIS_SUPPORT"}]
        self.events=[{"lifecycle_event_id":"e1","decision_id":"d1","link_id":"l2","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"reviewer","occurred_at":"2026-12-22T10:00:00Z","rationale":"fixture","evidence_refs":["fixture:e1"]}]
    def test_recomputes_exact_active_projection(self):
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links,self.events)
        result=audit_active_support_projection(lifecycle)
        self.assertEqual(result["expected_active_accepted_support"],{"B":["o1"]})
        self.assertTrue(all(result["invariants"].values()))
    def test_detects_missing_accepted_support(self):
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links,self.events)
        lifecycle["active_accepted_support"]={}
        result=audit_active_support_projection(lifecycle)
        self.assertFalse(result["invariants"]["projection_matches_recomputed_accepted_links"])
        self.assertFalse(result["invariants"]["accepted_links_are_fully_projected"])
    def test_detects_injected_nonaccepted_support(self):
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links,self.events)
        lifecycle["active_accepted_support"]["B"].append("o2")
        result=audit_active_support_projection(lifecycle)
        self.assertFalse(result["invariants"]["projection_matches_recomputed_accepted_links"])
    def test_rejects_unknown_occurrence_reference(self):
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links,self.events)
        lifecycle["links"][0]["occurrence_id"]="missing"
        with self.assertRaises(ValueError): audit_active_support_projection(lifecycle)
    def test_rejects_duplicate_support_pair(self):
        lifecycle=audit_candidate_support_link_lifecycle(self.occ,self.links,self.events)
        lifecycle["links"].append(dict(lifecycle["links"][0],link_id="duplicate"))
        with self.assertRaises(ValueError): audit_active_support_projection(lifecycle)

if __name__=="__main__": unittest.main()
