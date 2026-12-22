import json
from pathlib import Path
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
o=[{"occurrence_id":"o1","candidate_id":"A","event_id":"E1","source_node_id":"S1","context":"controlled fixture"}]
l=[{"link_id":"owner-o1","candidate_id":"A","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},{"link_id":"hyp-B","candidate_id":"B","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT","derived_from_link_id":"owner-o1"}]
e=[{"lifecycle_event_id":"life-1","decision_id":"decision-1","link_id":"hyp-B","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"reviewer-fixture","occurred_at":"2026-12-22T10:00:00Z","rationale":"controlled fixture adjudication","evidence_refs":["fixture:case-1"]}]
r=audit_candidate_support_link_lifecycle(o,l,e); p=Path("experiments/results"); p.mkdir(parents=True,exist_ok=True)
(p/"seg11_candidate_support_link_lifecycle_02.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(p/"seg11_candidate_support_link_lifecycle_02.md").write_text("# SEG-11 Candidate Support Link Lifecycle 02\n\nControlled fixture only. Decisions require reviewer, timezone-aware timestamp, rationale, evidence references and expected revision. Optimistic revision checks reject stale competing updates. No implicit split/merge inheritance; retraction never deletes occurrences. Not linguistic validation.\n",encoding="utf-8")
print(json.dumps({"totals":r["totals"],"invariants":r["invariants"],"active":r["active_accepted_support"]},indent=2))
