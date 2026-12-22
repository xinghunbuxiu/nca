import json
from pathlib import Path
from experiments.segmentation11_revision_chained_adjudication import audit_revision_chained_adjudication,_conflict_id
links=[{"link_id":"support-B-o1","state":"PROPOSED","revision":0}]
submissions=[
 {"submission_id":"round0-A","link_id":"support-B-o1","expected_revision":0,"reviewer_id":"reviewer-A","submitted_at":"2026-12-22T10:00:00Z","proposed_state":"ACCEPTED","rationale":"round zero A","evidence_refs":["fixture:a"]},
 {"submission_id":"round0-B","link_id":"support-B-o1","expected_revision":0,"reviewer_id":"reviewer-B","submitted_at":"2026-12-22T10:01:00Z","proposed_state":"REJECTED","rationale":"round zero B","evidence_refs":["fixture:b"]},
 {"submission_id":"late-old-rev","link_id":"support-B-o1","expected_revision":0,"reviewer_id":"reviewer-C","submitted_at":"2026-12-22T10:04:00Z","proposed_state":"REJECTED","rationale":"late stale submission","evidence_refs":["fixture:late"]},
 {"submission_id":"round1-A","link_id":"support-B-o1","expected_revision":1,"reviewer_id":"reviewer-D","submitted_at":"2026-12-22T10:05:00Z","proposed_state":"RETRACTED","rationale":"round one","evidence_refs":["fixture:round1"]}]
res=[{"resolution_id":"resolution-r0","conflict_id":_conflict_id("support-B-o1",0,["round0-A","round0-B"]),"adjudicator_id":"senior-reviewer","resolved_at":"2026-12-22T10:02:00Z","expected_revision":0,"selected_state":"ACCEPTED","rationale":"explicit resolution","evidence_refs":["fixture:resolution-r0"],"submission_ids":["round0-A","round0-B"]}]
result=audit_revision_chained_adjudication(links,submissions,res)
p=Path("experiments/results"); p.mkdir(parents=True,exist_ok=True)
(p/"seg11_revision_chained_adjudication_01.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(p/"seg11_revision_chained_adjudication_01.md").write_text("# SEG-11 Revision-chained adjudication 01\n\nControlled fixture only. Revision 0 is explicitly resolved to revision 1. A later revision-0 submission is retained as STALE_REVISION and cannot alter effective state. A revision-1 submission remains separately visible. No linguistic validity claim is made.\n",encoding="utf-8")
print(json.dumps({"totals":result["totals"],"effective_links":result["effective_links"],"submission_statuses":[{"id":s["submission_id"],"status":s["status"]} for s in result["submissions"]],"invariants":result["invariants"]},indent=2))
