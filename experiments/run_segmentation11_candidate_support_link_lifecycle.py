import json
from pathlib import Path
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
o=[{"occurrence_id":"o1","candidate_id":"A","event_id":"E1","source_node_id":"S1","context":"controlled fixture"}]
l=[{"link_id":"owner-o1","candidate_id":"A","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},{"link_id":"hyp-B","candidate_id":"B","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT","derived_from_link_id":"owner-o1"}]
e=[{"lifecycle_event_id":"life-1","link_id":"hyp-B","from_state":"PROPOSED","to_state":"ACCEPTED"}]
r=audit_candidate_support_link_lifecycle(o,l,e); p=Path("experiments/results"); p.mkdir(parents=True,exist_ok=True)
(p/"seg11_candidate_support_link_lifecycle_01.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(p/"seg11_candidate_support_link_lifecycle_01.md").write_text("# SEG-11 Candidate Support Link Lifecycle\n\nControlled fixture only. Immutable occurrences; no implicit split/merge inheritance; only ACCEPTED links count; retraction never deletes evidence. Not linguistic validation.\n",encoding="utf-8")
print(json.dumps({"totals":r["totals"],"invariants":r["invariants"],"active":r["active_accepted_support"]},indent=2))
