import tempfile, unittest
from nca.knowledge_archive import KnowledgeArchive, KnowledgeArchiveError, validate_record_set
from nca.verification_execution import VerificationExecutionError, execute_verification
from test_conflict_diagnosis import ConflictDiagnosisTests, plan

class VerificationExecutionTests(unittest.TestCase):
 def _plan_records(self,archive,planner_fn=plan):
  helper=ConflictDiagnosisTests(); rows,_,rel=helper._fixture(archive)
  from nca.conflict_diagnosis import diagnose_conflict
  result=diagnose_conflict(archive=archive,records=rows,contradiction_relation_id=rel["record_id"],planner=planner_fn,planner_id="fixture-planner",planner_version="1",created_at="2026-12-08T02:00:00Z")
  return rows+[archive.get_record(x) for x in result["record_blob_digests"]],result["uncertainty_id"]
 def test_records_raw_observation_and_separate_assessment(self):
  with tempfile.TemporaryDirectory() as root:
   archive=KnowledgeArchive(root); records,plan_id=self._plan_records(archive)
   def executor(_):
    return {"observations":[{"observation_id":"run-output-1","raw_output":b"measured=17\n","summary":"Measured output is 17","observed_at":"2026-12-08T02:01:00Z"}],
     "environment":{"runtime":"fixture-python","seed":17},"started_at":"2026-12-08T02:00:01Z","finished_at":"2026-12-08T02:00:02Z"}
   result=execute_verification(archive=archive,records=records,plan_record_id=plan_id,run_id="run-001",executor_id="fixture-compute",executor_version="1",executor=executor,
    evaluator=lambda p,o:{"outcome":"INCONCLUSIVE","rationale":"One output does not discriminate both hypotheses."})
   outs=[archive.get_record(x) for x in result["record_blob_digests"]]
   event=next(x for x in outs if x["record_type"]=="learning_event")
   self.assertEqual(result["outcome"],"INCONCLUSIVE"); self.assertEqual(len([x for x in outs if x["record_type"]=="evidence"]),1)
   self.assertEqual(event["payload"]["verification"]["plan_digest"],next(x for x in records if x["record_id"]==plan_id)["payload"]["verification_plan"]["plan_digest"])
   self.assertFalse(result["claims_promoted"]); validate_record_set(records+outs)
   source=next(x for x in outs if x["record_type"]=="source")
   self.assertEqual(archive.get_object(source["payload"]["object_digest"]),b"measured=17\n")
 def test_completed_execution_publishes_recorded_lifecycle_state(self):
  with tempfile.TemporaryDirectory() as root:
   archive=KnowledgeArchive(root); records,plan_id=self._plan_records(archive)
   def executor(_):
    return {"observations":[{"observation_id":"lifecycle-observation","raw_output":b"result=2","summary":"Observed result","observed_at":"2026-12-08T02:05:00Z"}],
     "environment":{},"started_at":"2026-12-08T02:05:00Z","finished_at":"2026-12-08T02:05:01Z"}
   execute_verification(archive=archive,records=records,plan_record_id=plan_id,run_id="recorded-run",executor_id="fixture",executor_version="1",
    executor=executor,evaluator=lambda p,o:{"outcome":"INCONCLUSIVE","rationale":"insufficient discrimination"})
   digest=next(x for x in records if x["record_id"]==plan_id)["payload"]["verification_plan"]["plan_digest"]
   status=archive.get_verification_run_status(digest,"recorded-run")
   self.assertEqual(status["state"],"RECORDED")
   self.assertEqual(status["events"][-1]["details"]["outcome"],"INCONCLUSIVE")
   self.assertTrue(status["events"][-1]["details"]["record_blob_digests"])

 def test_executor_cannot_mutate_preregistered_plan_seen_by_evaluator(self):
  with tempfile.TemporaryDirectory() as root:
   archive=KnowledgeArchive(root); records,plan_id=self._plan_records(archive)
   frozen=next(x for x in records if x['record_id']==plan_id)['payload']['verification_plan']
   original_prediction=frozen['hypotheses'][0]['expected_observation']
   def executor(received):
    received['hypotheses'][0]['expected_observation']='MUTATED AFTER PREREGISTRATION'
    received['protocol'].append('Injected step')
    return {'observations':[{'observation_id':'immutable-plan-check','raw_output':b'observed=1','summary':'Observed output','observed_at':'2026-12-08T02:03:00Z'}],
     'environment':{'runtime':'fixture'},'started_at':'2026-12-08T02:03:00Z','finished_at':'2026-12-08T02:03:01Z'}
   def evaluator(received, observations):
    self.assertEqual(received['hypotheses'][0]['expected_observation'],original_prediction)
    self.assertNotIn('Injected step',received['protocol'])
    return {'outcome':'INCONCLUSIVE','rationale':'Mutation attempt did not alter the registered plan.'}
   result=execute_verification(archive=archive,records=records,plan_record_id=plan_id,run_id='run-immutable-plan',executor_id='fixture',executor_version='1',executor=executor,evaluator=evaluator)
   self.assertEqual(result['outcome'],'INCONCLUSIVE')
   self.assertEqual(frozen['hypotheses'][0]['expected_observation'],original_prediction)
   validate_record_set(records+[archive.get_record(x) for x in result['record_blob_digests']])
 def test_rejects_interventional_plan_before_adapter_runs(self):
  with tempfile.TemporaryDirectory() as root:
   archive=KnowledgeArchive(root); records,plan_id=self._plan_records(archive)
   def interventional(*args):
    value=plan(*args); value["experiment_type"]="INTERVENTIONAL"; return value
   records,plan_id=self._plan_records(archive,interventional)
   called=[]
   with self.assertRaisesRegex(VerificationExecutionError,"only permits"):
    execute_verification(archive=archive,records=records,plan_record_id=plan_id,run_id="run-002",executor_id="fixture",executor_version="1",executor=lambda p:called.append(p),evaluator=lambda p,o:{"outcome":"INCONCLUSIVE","rationale":"x"})
   self.assertEqual(called,[])
 def test_discriminated_outcome_must_name_a_frozen_hypothesis(self):
  with tempfile.TemporaryDirectory() as root:
   archive=KnowledgeArchive(root); records,plan_id=self._plan_records(archive)
   def executor(_):
    return {"observations":[{"observation_id":"obs-2","raw_output":b"result=1","summary":"Observed result","observed_at":"2026-12-08T02:02:00Z"}],"environment":{},"started_at":"2026-12-08T02:02:00Z","finished_at":"2026-12-08T02:02:01Z"}
   result=execute_verification(archive=archive,records=records,plan_record_id=plan_id,run_id="run-support",executor_id="fixture",executor_version="1",executor=executor,
    evaluator=lambda p,o:{"outcome":"SUPPORTS_HYPOTHESIS","hypothesis_id":"H1","rationale":"Observed pattern matches H1 and not H2."})
   event=archive.get_record(result["record_blob_digests"][-1])
   self.assertEqual(event["payload"]["verification"]["hypothesis_id"],"H1"); validate_record_set(records+[archive.get_record(x) for x in result["record_blob_digests"]])

 def test_same_run_id_cannot_execute_twice_against_archive(self):
  with tempfile.TemporaryDirectory() as root:
   archive=KnowledgeArchive(root); records,plan_id=self._plan_records(archive)
   def executor(_):
    return {"observations":[{"observation_id":"once","raw_output":b"x","summary":"x","observed_at":"2026-12-08T02:04:00Z"}],
     "environment":{},"started_at":"2026-12-08T02:04:00Z","finished_at":"2026-12-08T02:04:01Z"}
   kwargs={"archive":archive,"records":records,"plan_record_id":plan_id,"run_id":"durable-run","executor_id":"fixture","executor_version":"1","executor":executor,"evaluator":lambda p,o:{"outcome":"INCONCLUSIVE","rationale":"not enough data"}}
   execute_verification(**kwargs)
   with self.assertRaisesRegex(VerificationExecutionError,"already reserved"): execute_verification(**kwargs)

 def test_execution_failure_is_not_a_refutation(self):
  with tempfile.TemporaryDirectory() as root:
   archive=KnowledgeArchive(root); records,plan_id=self._plan_records(archive)
   result=execute_verification(archive=archive,records=records,plan_record_id=plan_id,run_id="run-fail",executor_id="fixture",executor_version="1",
    executor=lambda p:(_ for _ in ()).throw(RuntimeError("adapter unavailable")),evaluator=lambda p,o:{"outcome":"REFUTES_HYPOTHESIS","rationale":"not reached"})
   self.assertEqual(result["outcome"],"EXECUTION_FAILED"); self.assertEqual(result["observation_count"],0)
   event=archive.get_record(result["record_blob_digests"][-1]); self.assertEqual(event["payload"]["verification"]["outcome"],"EXECUTION_FAILED")
if __name__=="__main__": unittest.main()
