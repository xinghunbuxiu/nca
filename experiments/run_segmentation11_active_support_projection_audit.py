"""Run the controlled SEG-11 active-support projection audit fixture."""
import json
from pathlib import Path
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_active_support_projection_audit import audit_active_support_projection

def main():
    occurrences=[{"occurrence_id":"o1","candidate_id":"A"},{"occurrence_id":"o2","candidate_id":"A"}]
    links=[
        {"link_id":"l1","candidate_id":"A","occurrence_id":"o1","relation_type":"ORIGINAL_OWNER"},
        {"link_id":"l2","candidate_id":"B","occurrence_id":"o1","relation_type":"HYPOTHESIS_SUPPORT"},
        {"link_id":"l3","candidate_id":"B","occurrence_id":"o2","relation_type":"HYPOTHESIS_SUPPORT"}]
    events=[{"lifecycle_event_id":"e1","decision_id":"d1","link_id":"l2","from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,"reviewer_id":"reviewer-fixture","occurred_at":"2026-12-22T10:00:00Z","rationale":"explicit controlled fixture","evidence_refs":["fixture:e1"]}]
    lifecycle=audit_candidate_support_link_lifecycle(occurrences,links,events)
    result=audit_active_support_projection(lifecycle)
    result["evidence_class"]="PROJECT_AUTHORED_CONTROLLED_FIXTURE"
    base=Path("experiments/results"); base.mkdir(parents=True,exist_ok=True)
    (base/"seg11_active_support_projection_audit_01.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report=["# SEG-11 Active Support Projection Audit 01","","Controlled fixture only. The active-support view is independently recomputed from final link states and compared with the published projection.","",f"- Occurrences: {result['totals']['occurrence_count']}",f"- Links: {result['totals']['link_count']}",f"- Accepted links: {result['totals']['accepted_link_count']}",f"- Projection exact: {result['invariants']['projection_matches_recomputed_accepted_links']}","", "Not linguistic validation."]
    (base/"seg11_active_support_projection_audit_01.md").write_text("\n".join(report)+"\n",encoding="utf-8")
    print(json.dumps({"totals":result["totals"],"invariants":result["invariants"]},ensure_ascii=False))
if __name__=="__main__": main()
