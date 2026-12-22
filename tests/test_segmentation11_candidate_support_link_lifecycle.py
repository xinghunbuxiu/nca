import unittest
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
class T(unittest.TestCase):
 def setUp(self):
  self.o=[{"occurrence_id":"o1","candidate_id":"A","event_id":"E1"}]
  self.l=[{"link_id":"owner","candidate_id":"A","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},{"link_id":"child","candidate_id":"B","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT","derived_from_link_id":"owner"}]
 def test_proposed(self):
  r=audit_candidate_support_link_lifecycle(self.o,self.l); self.assertEqual(r["active_accepted_support"],{})
 def test_accept_retract(self):
  e=[{"lifecycle_event_id":"1","link_id":"child","from_state":"PROPOSED","to_state":"ACCEPTED"},{"lifecycle_event_id":"2","link_id":"child","from_state":"ACCEPTED","to_state":"RETRACTED"}]
  r=audit_candidate_support_link_lifecycle(self.o,self.l,e); self.assertEqual(r["active_accepted_support"],{}); self.assertEqual(len(r["occurrences"]),1)
 def test_accept(self):
  e=[{"lifecycle_event_id":"1","link_id":"child","from_state":"PROPOSED","to_state":"ACCEPTED"}]
  self.assertEqual(audit_candidate_support_link_lifecycle(self.o,self.l,e)["active_accepted_support"],{"B":["o1"]})
 def test_stale_illegal(self):
  for a,b in [("ACCEPTED","RETRACTED"),("PROPOSED","SUPERSEDED")]:
   with self.assertRaises(ValueError): audit_candidate_support_link_lifecycle(self.o,self.l,[{"lifecycle_event_id":"1","link_id":"child","from_state":a,"to_state":b}])
 def test_unknown_parent(self):
  with self.assertRaises(ValueError): audit_candidate_support_link_lifecycle(self.o,[self.l[0],{**self.l[1],"derived_from_link_id":"missing"}])
if __name__=="__main__": unittest.main()
