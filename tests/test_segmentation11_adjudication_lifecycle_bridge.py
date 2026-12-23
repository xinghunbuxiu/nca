import unittest
from experiments.segmentation11_adjudication_lifecycle_bridge import audit_adjudication_lifecycle_bridge
from experiments.segmentation11_revision_chained_adjudication import _conflict_id

class BridgeTests(unittest.TestCase):
 def setUp(self):
  self.occ=[{"occurrence_id":"o1","candidate_id":"A","event_id":"E1","source_node_id":"S1","context":"fixture"}]
  self.links=[{"link_id":"L","candidate_id":"B","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT"}]
  self.subs=[
   {"submission_id":"a","link_id":"L","expected_revision":0,"reviewer_id":"r1","submitted_at":"2026-12-22T10:00:00Z","proposed_state":"ACCEPTED","rationale":"A","evidence_refs":["e:a"]},
   {"submission_id":"b","link_id":"L","expected_revision":0,"reviewer_id":"r2","submitted_at":"2026-12-22T10:01:00Z","proposed_state":"REJECTED","rationale":"B","evidence_refs":["e:b"]}]
  self.res=[{"resolution_id":"res0","conflict_id":_conflict_id("L",0,["a","b"]),"adjudicator_id":"arbiter","resolved_at":"2026-12-22T10:02:00Z","expected_revision":0,"selected_state":"ACCEPTED","rationale":"explicit resolution","evidence_refs":["e:decision"],"submission_ids":["a","b"]}]
 def test_explicit_resolution_updates_lifecycle_view(self):
  r=audit_adjudication_lifecycle_bridge(self.occ,self.links,self.subs,self.res)
  self.assertEqual(r["lifecycle"]["links"][0]["lifecycle_state"],"ACCEPTED")
  self.assertEqual(r["lifecycle"]["links"][0]["revision"],1)
  self.assertTrue(all(r["invariants"].values()))
 def test_unresolved_conflict_does_not_mutate_lifecycle(self):
  r=audit_adjudication_lifecycle_bridge(self.occ,self.links,self.subs,[])
  self.assertEqual(r["lifecycle"]["links"][0]["lifecycle_state"],"PROPOSED")
  self.assertEqual(r["lifecycle"]["links"][0]["revision"],0)
  self.assertEqual(r["lifecycle_events"],[])
  self.assertTrue(all(r["invariants"].values()))
 def test_unresolved_later_revision_preserves_prior_resolution(self):
  later=[
   {"submission_id":"c","link_id":"L","expected_revision":1,"reviewer_id":"r3","submitted_at":"2026-12-22T10:03:00Z","proposed_state":"REJECTED","rationale":"later review A","evidence_refs":["e:c"]},
   {"submission_id":"d","link_id":"L","expected_revision":1,"reviewer_id":"r4","submitted_at":"2026-12-22T10:04:00Z","proposed_state":"RETRACTED","rationale":"later review B","evidence_refs":["e:d"]}]
  r=audit_adjudication_lifecycle_bridge(self.occ,self.links,self.subs+later,self.res)
  self.assertEqual(r["lifecycle"]["links"][0]["lifecycle_state"],"ACCEPTED")
  self.assertEqual(r["lifecycle"]["links"][0]["revision"],1)
  self.assertEqual(len(r["lifecycle_events"]),1)
  self.assertTrue(r["invariants"]["unresolved_conflicts_do_not_mutate_lifecycle"])
 def test_illegal_lifecycle_transition_fails_closed(self):
  links=[dict(self.links[0],lifecycle_state="ACCEPTED")]
  subs=[dict(x,expected_revision=0) for x in self.subs]
  with self.assertRaises(ValueError): audit_adjudication_lifecycle_bridge(self.occ,links,subs,self.res)
 def test_later_revision_submission_must_follow_prior_resolution(self):
  c={"submission_id":"c","link_id":"L","expected_revision":1,"reviewer_id":"r3","submitted_at":"2026-12-22T10:01:30Z","proposed_state":"RETRACTED","rationale":"round 1","evidence_refs":["e:c"]}
  with self.assertRaises(ValueError): audit_adjudication_lifecycle_bridge(self.occ,self.links,self.subs+[c],self.res)
 def test_occurrence_record_survives_retraction(self):
  subs=[dict(self.subs[0],proposed_state="RETRACTED"),self.subs[1]]
  res=[dict(self.res[0],selected_state="RETRACTED")]
  r=audit_adjudication_lifecycle_bridge(self.occ,self.links,subs,res)
  self.assertEqual(len(r["lifecycle"]["occurrences"]),1)
  self.assertEqual(r["lifecycle"]["active_accepted_support"],{})
if __name__=="__main__": unittest.main()
