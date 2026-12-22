import json
from pathlib import Path
from experiments.segmentation11_adjudication_lifecycle_bridge import audit_adjudication_lifecycle_bridge
from experiments.segmentation11_revision_chained_adjudication import _conflict_id
occ=[{"occurrence_id":"o1","candidate_id":"A","event_id":"E1","source_node_id":"S1","context":"controlled fixture"}]
links=[{"link_id":"hyp-B-o1","candidate_id":"B","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT"}]
subs=[
 {"submission_id":"review-A","link_id":"hyp-B-o1","expected_revision":0,"reviewer_id":"reviewer-A","submitted_at":"2026-12-22T10:00:00Z","proposed_state":"ACCEPTED","rationale":"position A","evidence_refs":["fixture:a"]},
 {"submission_id":"review-B","link_id":"hyp-B-o1","expected_revision":0,"reviewer_id":"reviewer-B","submitted_at":"2026-12-22T10:01:00Z","proposed_state":"REJECTED","rationale":"position B","evidence_refs":["fixture:b"]}]
res=[{"resolution_id":"bridge-res-1","conflict_id":_conflict_id("hyp-B-o1",0,["review-A","review-B"]),"adjudicator_id":"senior-reviewer-fixture","resolved_at":"2026-12-22T10:02:00Z","expected_revision":0,"selected_state":"ACCEPTED","rationale":"explicit controlled fixture decision","evidence_refs":["fixture:decision"],"submission_ids":["review-A","review-B"]}]
result=audit_adjudication_lifecycle_bridge(occ,links,subs,res)
p=Path("experiments/results"); p.mkdir(parents=True,exist_ok=True)
(p/"seg11_adjudication_lifecycle_bridge_01.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(p/"seg11_adjudication_lifecycle_bridge_01.md").write_text("# SEG-11 Adjudication Lifecycle Bridge 01\n\nControlled fixture only. A revision-chained explicit resolution is converted into a lifecycle event and replayed through the candidate-support link lifecycle. The adjudication and lifecycle effective state/revision must match. Unresolved conflicts create no lifecycle event. Not linguistic validation.\n",encoding="utf-8")
print(json.dumps({"lifecycle_events":len(result["lifecycle_events"]),"effective_links":result["lifecycle"]["links"],"invariants":result["invariants"]},indent=2))
