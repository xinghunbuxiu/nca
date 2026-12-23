import unittest
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
class T(unittest.TestCase):
 def setUp(self):
  self.o=[{"occurrence_id":"o1","candidate_id":"A","event_id":"E1"}]
  self.l=[{"link_id":"owner","candidate_id":"A","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},{"link_id":"child","candidate_id":"B","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT","derived_from_link_id":"owner"}]
 def ev(self,n,fr,to,rev=0,when="2026-12-22T10:00:00Z"):
  return {"lifecycle_event_id":"evt-"+str(n),"decision_id":"dec-"+str(n),"link_id":"child","from_state":fr,"to_state":to,"expected_revision":rev,"reviewer_id":"reviewer-fixture","occurred_at":when,"rationale":"controlled adjudication fixture","evidence_refs":["fixture:case-1"]}
 def test_proposed_not_active(self):
  r=audit_candidate_support_link_lifecycle(self.o,self.l); self.assertEqual(r["active_accepted_support"],{})
 def test_accept_then_retract_preserves_occurrence(self):
  r=audit_candidate_support_link_lifecycle(self.o,self.l,[self.ev(1,"PROPOSED","ACCEPTED"),self.ev(2,"ACCEPTED","RETRACTED",1,"2026-12-22T10:01:00Z")])
  self.assertEqual(r["active_accepted_support"],{}); self.assertEqual(r["totals"]["retracted_link_count"],1); self.assertEqual(len(r["occurrences"]),1); self.assertTrue(all(r["invariants"].values()))
 def test_accept_activates_explicit_link(self):
  r=audit_candidate_support_link_lifecycle(self.o,self.l,[self.ev(1,"PROPOSED","ACCEPTED")]); self.assertEqual(r["active_accepted_support"],{"B":["o1"]})
 def test_stale_revision_rejected(self):
  with self.assertRaises(ValueError): audit_candidate_support_link_lifecycle(self.o,self.l,[self.ev(1,"PROPOSED","ACCEPTED"),self.ev(2,"ACCEPTED","RETRACTED",0,"2026-12-22T10:01:00Z")])
 def test_missing_auditor_or_time_rejected(self):
  e=self.ev(1,"PROPOSED","ACCEPTED"); del e["reviewer_id"]
  with self.assertRaises(ValueError): audit_candidate_support_link_lifecycle(self.o,self.l,[e])
 def test_non_monotonic_time_rejected(self):
  with self.assertRaises(ValueError): audit_candidate_support_link_lifecycle(self.o,self.l,[self.ev(1,"PROPOSED","ACCEPTED"),self.ev(2,"ACCEPTED","RETRACTED",1,"2026-12-21T10:01:00Z")])
 def test_offset_timestamps_are_compared_as_instants(self):
  events=[self.ev(1,"PROPOSED","ACCEPTED",0,"2026-12-22T10:00:00+02:00"),
          self.ev(2,"ACCEPTED","RETRACTED",1,"2026-12-22T09:30:00+01:00")]
  r=audit_candidate_support_link_lifecycle(self.o,self.l,events)
  self.assertEqual(r["totals"]["retracted_link_count"],1)
 def test_offset_timestamp_that_moves_back_in_utc_is_rejected(self):
  events=[self.ev(1,"PROPOSED","ACCEPTED",0,"2026-12-22T10:00:00+01:00"),
          self.ev(2,"ACCEPTED","RETRACTED",1,"2026-12-22T10:30:00+02:00")]
  with self.assertRaisesRegex(ValueError,"non-monotonic event time"):
   audit_candidate_support_link_lifecycle(self.o,self.l,events)
 def test_invalid_calendar_timestamp_rejected(self):
  with self.assertRaisesRegex(ValueError,"valid timezone-aware ISO-8601"):
   audit_candidate_support_link_lifecycle(self.o,self.l,[self.ev(1,"PROPOSED","ACCEPTED",0,"2026-99-99T10:00:00Z")])
 def test_boolean_revision_rejected(self):
  event=self.ev(1,"PROPOSED","ACCEPTED"); event["expected_revision"]=True
  with self.assertRaisesRegex(ValueError,"expected_revision"):
   audit_candidate_support_link_lifecycle(self.o,self.l,[event])
 def test_unknown_parent_rejected(self):
  with self.assertRaises(ValueError): audit_candidate_support_link_lifecycle(self.o,[self.l[0],{**self.l[1],"derived_from_link_id":"missing"}])
if __name__=="__main__": unittest.main()
