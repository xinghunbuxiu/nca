import unittest
from experiments.segmentation11_revision_chained_adjudication import audit_revision_chained_adjudication,_conflict_id

class RevisionChainedTests(unittest.TestCase):
 def setUp(self):
  self.links=[{"link_id":"L","state":"PROPOSED","revision":0}]
  self.a={"submission_id":"a","link_id":"L","expected_revision":0,"reviewer_id":"r1","submitted_at":"2026-12-22T10:00:00Z","proposed_state":"ACCEPTED","rationale":"A","evidence_refs":["e:a"]}
  self.b={"submission_id":"b","link_id":"L","expected_revision":0,"reviewer_id":"r2","submitted_at":"2026-12-22T10:01:00Z","proposed_state":"REJECTED","rationale":"B","evidence_refs":["e:b"]}
 def resolution(self,ids=("a","b"),rev=0,when="2026-12-22T10:02:00Z",selected="ACCEPTED"):
  return {"resolution_id":f"res-{rev}","conflict_id":_conflict_id("L",rev,ids),"adjudicator_id":"arbiter","resolved_at":when,"expected_revision":rev,"selected_state":selected,"rationale":"explicit resolution","evidence_refs":["e:decision"],"submission_ids":list(ids)}
 def test_resolution_advances_and_next_revision_review(self):
  res=self.resolution(); c=dict(self.a,submission_id="c",expected_revision=1,reviewer_id="r3",submitted_at="2026-12-22T10:03:00Z")
  r=audit_revision_chained_adjudication(self.links,[self.a,self.b,c],[res])
  self.assertEqual(r["effective_links"]["L"],{"state":"ACCEPTED","revision":1})
  self.assertEqual(next(s for s in r["submissions"] if s["submission_id"]=="c")["status"],"NON_CONFLICTING_SUBMISSION")
 def test_late_old_revision_submission_retained_as_stale(self):
  late=dict(self.a,submission_id="late",reviewer_id="r3",submitted_at="2026-12-22T10:03:00Z",proposed_state="REJECTED")
  r=audit_revision_chained_adjudication(self.links,[self.a,self.b,late],[self.resolution()])
  self.assertEqual(next(s for s in r["submissions"] if s["submission_id"]=="late")["status"],"STALE_REVISION")
  self.assertEqual(r["effective_links"]["L"],{"state":"ACCEPTED","revision":1})
  self.assertTrue(all(r["invariants"].values()))
 def test_pre_resolution_extra_submission_invalidates_receipt(self):
  early=dict(self.a,submission_id="early",reviewer_id="r3",submitted_at="2026-12-22T10:01:30Z",proposed_state="REJECTED")
  with self.assertRaises(ValueError): audit_revision_chained_adjudication(self.links,[self.a,self.b,early],[self.resolution()])
 def test_second_revision_conflict_and_resolution(self):
  c=dict(self.a,submission_id="c",reviewer_id="r3",expected_revision=1,submitted_at="2026-12-22T10:03:00Z",proposed_state="RETRACTED")
  d=dict(self.b,submission_id="d",reviewer_id="r4",expected_revision=1,submitted_at="2026-12-22T10:04:00Z",proposed_state="SUPERSEDED")
  r=audit_revision_chained_adjudication(self.links,[self.a,self.b,c,d],[self.resolution(),self.resolution(("c","d"),1,"2026-12-22T10:05:00Z","RETRACTED")])
  self.assertEqual(r["effective_links"]["L"],{"state":"RETRACTED","revision":2})
  self.assertEqual(r["totals"]["resolved_conflict_count"],2)
 def test_future_revision_without_predecessor_rejected(self):
  with self.assertRaises(ValueError): audit_revision_chained_adjudication(self.links,[dict(self.a,expected_revision=1)],[])
 def test_input_order_is_deterministic(self):
  x=audit_revision_chained_adjudication(self.links,[self.a,self.b],[self.resolution()])
  y=audit_revision_chained_adjudication(self.links,[self.b,self.a],[self.resolution()])
  self.assertEqual(x,y)
 def test_unresolved_conflict_does_not_advance(self):
  r=audit_revision_chained_adjudication(self.links,[self.a,self.b],[])
  self.assertEqual(r["effective_links"]["L"],{"state":"PROPOSED","revision":0})
  self.assertEqual(r["totals"]["unresolved_conflict_count"],1)
 def test_timezone_required(self):
  with self.assertRaises(ValueError): audit_revision_chained_adjudication(self.links,[dict(self.a,submitted_at="2026-12-22T10:00:00")],[])
if __name__=="__main__": unittest.main()
