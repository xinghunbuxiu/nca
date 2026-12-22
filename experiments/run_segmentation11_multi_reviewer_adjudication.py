import json
from pathlib import Path
from experiments.segmentation11_multi_reviewer_adjudication import audit_multi_reviewer_adjudication

links=[{"link_id":"support-B-o1","state":"PROPOSED","revision":0}]
submissions=[
 {"submission_id":"review-001","link_id":"support-B-o1","expected_revision":0,"reviewer_id":"reviewer-A","submitted_at":"2026-12-22T10:00:00Z","proposed_state":"ACCEPTED","rationale":"fixture position A","evidence_refs":["fixture:evidence-A"]},
 {"submission_id":"review-002","link_id":"support-B-o1","expected_revision":0,"reviewer_id":"reviewer-B","submitted_at":"2026-12-22T10:02:00Z","proposed_state":"REJECTED","rationale":"fixture position B","evidence_refs":["fixture:evidence-B"]},
]
pending=audit_multi_reviewer_adjudication(links,submissions)
conflict=pending["conflicts"][0]
resolution={"resolution_id":"resolution-001","conflict_id":conflict["conflict_id"],"adjudicator_id":"senior-reviewer-fixture","resolved_at":"2026-12-22T11:00:00Z","expected_revision":0,"selected_state":"ACCEPTED","rationale":"explicit controlled-fixture resolution","evidence_refs":["fixture:resolution-evidence"],"submission_ids":conflict["submission_ids"]}
resolved=audit_multi_reviewer_adjudication(links,submissions,[resolution])
out={"pending":pending,"resolved":resolved}
p=Path("experiments/results"); p.mkdir(parents=True,exist_ok=True)
(p/"seg11_multi_reviewer_adjudication_01.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(p/"seg11_multi_reviewer_adjudication_01.md").write_text("# SEG-11 Multi-reviewer Adjudication 01\n\nControlled fixture only. Conflicting proposals at the same revision are retained as an unresolved conflict; no submission wins by arrival order. An explicit resolution references every conflicting submission, identifies an adjudicator, supplies rationale/evidence, and advances the effective revision. Same-position submissions do not create a false conflict. This is audit-mechanism validation, not linguistic validation.\n",encoding="utf-8")
print(json.dumps({"pending_totals":pending["totals"],"pending_effective":pending["effective_links"],"resolved_totals":resolved["totals"],"resolved_effective":resolved["effective_links"],"invariants":resolved["invariants"]},indent=2))
