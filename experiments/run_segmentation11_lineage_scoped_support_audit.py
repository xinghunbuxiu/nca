"""Run controlled candidate-lineage scoped support audit."""
import json
from pathlib import Path
from experiments.segmentation11_candidate_identity_lineage import audit_candidate_identity_lineage
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_lineage_scoped_support_audit import audit_lineage_scoped_support

def main():
    occurrences=[{"occurrence_id":"o1","candidate_id":"C0","observation_id":"obs1","event_id":"e1"}]
    transitions=[{"transition_id":"split-1","kind":"SPLIT","from_candidate_ids":["C0"],"to_candidate_ids":["C1","C2"]}]
    lineage=audit_candidate_identity_lineage(occurrences,transitions)
    links=[
        {"link_id":"parent","candidate_id":"C0","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},
        {"link_id":"child","candidate_id":"C1","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT","derived_from_link_id":"parent"}]
    event={"lifecycle_event_id":"e-parent","decision_id":"d-parent","link_id":"parent","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"reviewer-fixture","occurred_at":"2026-12-22T10:00:00Z","rationale":"controlled parent acceptance","evidence_refs":["fixture:e-parent"]}
    lifecycle=audit_candidate_support_link_lifecycle(occurrences,links,[event])
    result=audit_lineage_scoped_support(lineage,lifecycle)
    result["evidence_class"]="PROJECT_AUTHORED_CONTROLLED_FIXTURE"
    base=Path("experiments/results"); base.mkdir(parents=True,exist_ok=True)
    (base/"seg11_lineage_scoped_support_audit_01.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report=["# SEG-11 Lineage-Scoped Support Audit 01","","Controlled fixture only. Parent support remains attached to its original candidate identity; a descendant candidate receives no inherited ACCEPTED state.","",f"- Active links: {len(result['active_link_ids'])}",f"- Independently accepted links: {len(result['independently_accepted_link_ids'])}",f"- No inherited acceptance: {result['invariants']['no_accepted_link_without_own_explicit_acceptance']}","","Not linguistic validation."]
    (base/"seg11_lineage_scoped_support_audit_01.md").write_text("\n".join(report)+"\n",encoding="utf-8")
    print(json.dumps({"active_link_ids":result["active_link_ids"],"invariants":result["invariants"]},ensure_ascii=False))
if __name__=="__main__": main()
