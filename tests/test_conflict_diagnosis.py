import tempfile, unittest
from nca.knowledge_archive import KnowledgeArchive, validate_record_set
from nca.knowledge_records import KnowledgeRecordError, calculate_content_digest, seal_record, validate_record
from nca.knowledge_comparison import compare_claims_and_propose_revision
from nca.conflict_diagnosis import ConflictDiagnosisError, diagnose_conflict
from test_knowledge_comparison import make_claim_pair

def plan(*_):
 return {"experiment_type":"COMPUTATIONAL",
 "hypotheses":[{"hypothesis_id":"H1","proposition":"Effect depends on C","expected_observation":"Effect appears only when C is enabled."},
 {"hypothesis_id":"H2","proposition":"Effect is measurement bias","expected_observation":"Effect disappears under blinded measurement."}],
 "independent_variables":["condition C","measurement blinding"],"dependent_variables":["measured outcome B"],
 "controlled_variables":["sample definition","instrument"],"protocol":["Freeze sample and analysis before running.","Run matched cases with C enabled and disabled.","Repeat using blinded outcome assessment."],
 "decision_rule":"Support a hypothesis only if its predicted pattern appears and the competing prediction does not; otherwise retain uncertainty.",
 "safety_constraints":["Human approval is required before real-world intervention."]}

class ConflictDiagnosisTests(unittest.TestCase):
 def _fixture(self,a):
  rows,claims,eids=make_claim_pair(a)
  res=compare_claims_and_propose_revision(archive=a,records=rows,older_claim_id=claims[0]["record_id"],newer_claim_id=claims[1]["record_id"],
   comparator=lambda *_:{"relation":"CONTRADICTS","rationale":"Claims conflict under stated scope.","evidence_refs":eids,"missing_information":[]},
   comparator_id="fixture-comparator",comparator_version="1",created_at="2026-12-08T00:00:00Z")
  outs=[a.get_record(d) for d in res["record_blob_digests"]]
  return rows+outs,claims,next(x for x in outs if x["record_type"]=="relation")
 def test_persists_plan_without_execution_or_promotion(self):
  with tempfile.TemporaryDirectory() as root:
   a=KnowledgeArchive(root); records,claims,rel=self._fixture(a)
   res=diagnose_conflict(archive=a,records=records,contradiction_relation_id=rel["record_id"],planner=plan,planner_id="fixture-planner",planner_version="1",created_at="2026-12-08T01:00:00Z")
   outs=[a.get_record(d) for d in res["record_blob_digests"]]; u=next(x for x in outs if x["record_type"]=="uncertainty")
   self.assertFalse(res["experiment_executed"]); self.assertFalse(res["claims_promoted"])
   self.assertEqual(u["lifecycle"]["state"],"UNDER_REVIEW"); self.assertEqual(claims[0]["lifecycle"]["state"],"UNDER_REVIEW")
   validate_record_set(records+outs)
 def test_plan_commitment_detects_tampering_even_if_record_is_resealed(self):
  with tempfile.TemporaryDirectory() as root:
   a=KnowledgeArchive(root); records,_,rel=self._fixture(a)
   res=diagnose_conflict(archive=a,records=records,contradiction_relation_id=rel["record_id"],planner=plan,planner_id="fixture-planner",planner_version="1",created_at="2026-12-08T01:00:00Z")
   u=a.get_record(res["record_blob_digests"][0])
   u["payload"]["verification_plan"]["protocol"][0]="Changed after preregistration"
   u["content_digest"]=calculate_content_digest(u)  # simulate an attacker re-sealing only the outer envelope
   with self.assertRaisesRegex(KnowledgeRecordError,"commitment mismatch"):
    validate_record(u)
 def test_rejects_non_discriminating_predictions(self):
  with tempfile.TemporaryDirectory() as root:
   a=KnowledgeArchive(root); records,_,rel=self._fixture(a); bad=plan(); bad["hypotheses"][1]["expected_observation"]=bad["hypotheses"][0]["expected_observation"]
   with self.assertRaisesRegex(ConflictDiagnosisError,"distinguishable"):
    diagnose_conflict(archive=a,records=records,contradiction_relation_id=rel["record_id"],planner=lambda *_:bad,planner_id="fixture",planner_version="1")
 def test_requires_source_evidence(self):
  with tempfile.TemporaryDirectory() as root:
   a=KnowledgeArchive(root); records,_,rel=self._fixture(a)
   from nca.knowledge_records import seal_record
   old_id=rel["record_id"]; rel["payload"]["evidence_refs"]=[]; rel=seal_record(rel)
   records=[x for x in records if x["record_id"]!=old_id]+[rel]
   event=next(x for x in records if x["record_type"]=="learning_event" and x["payload"]["event_type"]=="REVIEW")
   event["payload"]["output_refs"]=[{**ref,"digest":rel["content_digest"]} if ref["record_id"]==old_id else ref for ref in event["payload"]["output_refs"]]
   event=seal_record(event); records=[x for x in records if x["record_id"]!=event["record_id"]]+[event]
   with self.assertRaisesRegex(ConflictDiagnosisError,"source evidence"):
    diagnose_conflict(archive=a,records=records,contradiction_relation_id=rel["record_id"],planner=plan,planner_id="fixture",planner_version="1")
if __name__=="__main__": unittest.main()
