import unittest
from experiments.segmentation11_candidate_identity_lineage import audit_candidate_identity_lineage

def occ(oid,cid,event,parent=None):
 r={"occurrence_id":oid,"candidate_id":cid,"observation_id":"obs-"+oid,"event_id":event,"source_node_id":"src-"+event,"timestamp":"2026-12-01T00:00:00Z","context":"controlled"}
 if parent:r["derived_from_event_id"]=parent
 return r
class CandidateIdentityLineageTests(unittest.TestCase):
 def test_revision_preserves_original_owner(self):
  x=audit_candidate_identity_lineage([occ("o1","c1","e1")],[{"transition_id":"t","kind":"REVISION","from_candidate_ids":["c1"],"to_candidate_ids":["c2"]}])
  self.assertEqual(x["occurrence_trace"][0]["original_candidate_id"],"c1");self.assertEqual(x["occurrence_trace"][0]["reachable_later_candidate_ids"],["c2"])
 def test_split_links_multiple_descendants_without_copying(self):
  x=audit_candidate_identity_lineage([occ("o1","c1","e1")],[{"transition_id":"s","kind":"SPLIT","from_candidate_ids":["c1"],"to_candidate_ids":["c2","c3"]}])
  self.assertEqual(x["occurrence_trace"][0]["reachable_later_candidate_ids"],["c2","c3"]);self.assertEqual(x["totals"]["occurrence_count"],1);self.assertEqual(x["totals"]["independent_root_event_count"],1)
 def test_merge_retains_both_histories(self):
  x=audit_candidate_identity_lineage([occ("o1","c1","e1"),occ("o2","c2","e2")],[{"transition_id":"m","kind":"MERGE","from_candidate_ids":["c1","c2"],"to_candidate_ids":["c3"]}])
  self.assertEqual([r["reachable_later_candidate_ids"] for r in x["occurrence_trace"]],[["c3"],["c3"]]);self.assertEqual(x["totals"]["independent_root_event_count"],2)
 def test_split_then_merge_keeps_ancestry(self):
  x=audit_candidate_identity_lineage([occ("o1","c1","e1")],[{"transition_id":"s","kind":"SPLIT","from_candidate_ids":["c1"],"to_candidate_ids":["c2","c3"]},{"transition_id":"m","kind":"MERGE","from_candidate_ids":["c2","c3"],"to_candidate_ids":["c4"]}])
  self.assertEqual(x["occurrence_trace"][0]["reachable_later_candidate_ids"],["c2","c3","c4"]);self.assertEqual(x["totals"]["independent_root_event_count"],1)
 def test_candidate_transition_does_not_change_event_lineage(self):
  x=audit_candidate_identity_lineage([occ("o1","c1","root"),occ("o2","c2","derived","root")],[{"transition_id":"m","kind":"MERGE","from_candidate_ids":["c1","c2"],"to_candidate_ids":["c3"]}])
  self.assertEqual(x["totals"]["independent_root_event_count"],1);self.assertEqual(x["event_lineage"]["derived"]["root_event_ids"],["root"])
 def test_cycle_and_invalid_cardinality_rejected(self):
  with self.assertRaisesRegex(ValueError,"cycle"): audit_candidate_identity_lineage([occ("o","c1","e")],[{"transition_id":"a","kind":"REVISION","from_candidate_ids":["c1"],"to_candidate_ids":["c2"]},{"transition_id":"b","kind":"REVISION","from_candidate_ids":["c2"],"to_candidate_ids":["c1"]}])
  with self.assertRaisesRegex(ValueError,"SPLIT"): audit_candidate_identity_lineage([occ("o","c1","e")],[{"transition_id":"x","kind":"SPLIT","from_candidate_ids":["c1"],"to_candidate_ids":["c2"]}])
 def test_input_order_invariance(self):
  rows=[occ("o1","c1","e1"),occ("o2","c2","e2")]; ts=[{"transition_id":"m","kind":"MERGE","from_candidate_ids":["c1","c2"],"to_candidate_ids":["c3"]}]
  self.assertEqual(audit_candidate_identity_lineage(rows,ts),audit_candidate_identity_lineage(rows[::-1],ts[::-1]))
if __name__=="__main__":unittest.main()
