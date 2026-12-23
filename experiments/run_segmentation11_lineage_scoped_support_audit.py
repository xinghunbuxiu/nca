"""Run controlled multi-parent lineage-scoped support audit."""
import json
from pathlib import Path
from experiments.segmentation11_candidate_identity_lineage import audit_candidate_identity_lineage
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_lineage_scoped_support_audit import audit_lineage_scoped_support

def main():
    occurrences=[{"occurrence_id":"o1","candidate_id":"C0","observation_id":"obs1","event_id":"e1"}]
    transitions=[{"transition_id":"merge-1","kind":"MERGE","from_candidate_ids":["C1","C2"],"to_candidate_ids":["C3"]}]
    lineage=audit_candidate_identity_lineage(occurrences,transitions)
    links=[
        {"link_id":"parent-a","candidate_id":"C1","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},
        {"link_id":"parent-b","candidate_id":"C2","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT"},
        {"link_id":"merged-child","candidate_id":"C3","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT",
         "derived_from_link_ids":["parent-a","parent-b"]}]
    events=[{"lifecycle_event_id":"accept-a","decision_id":"decision-a","link_id":"parent-a","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"fixture-reviewer","occurred_at":"2026-12-23T10:00:00Z","rationale":"parent A accepted","evidence_refs":["fixture:a"]},
            {"lifecycle_event_id":"accept-b","decision_id":"decision-b","link_id":"parent-b","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"fixture-reviewer","occurred_at":"2026-12-23T10:01:00Z","rationale":"parent B accepted","evidence_refs":["fixture:b"]}]
    lifecycle=audit_candidate_support_link_lifecycle(occurrences,links,events)
    result=audit_lineage_scoped_support(lineage,lifecycle)
    result["evidence_class"]="PROJECT_AUTHORED_CONTROLLED_FIXTURE"
    base=Path("experiments/results"); base.mkdir(parents=True,exist_ok=True)
    (base/"seg11_lineage_scoped_support_audit_02.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report=["# SEG-11 Multi-Parent Lineage-Scoped Support Audit 03","","Controlled MERGE fixture: both parent links are independently accepted, while the merged child remains PROPOSED. No parent state is inherited.","",f"- Active links: {', '.join(result['active_link_ids'])}",f"- Derived parents: {result['derived_link_parent_map']['merged-child']}",f"- Exact multi-parent transition invariant: {result['invariants']['multi_parent_derivations_match_exactly_one_transition']}","","This verifies lineage and lifecycle isolation only; it is not linguistic validation."]
    (base/"seg11_lineage_scoped_support_audit_02.md").write_text("\n".join(report)+"\n",encoding="utf-8")
    print(json.dumps({"active_link_ids":result["active_link_ids"],"derived_link_parent_map":result["derived_link_parent_map"],"invariants":result["invariants"]},ensure_ascii=False))
if __name__=="__main__": main()
