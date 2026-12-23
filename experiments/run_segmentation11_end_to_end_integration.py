"""End-to-end controlled SEG-11 provenance-to-support integration gate."""
import json
from pathlib import Path
from experiments.segmentation11_span_lineage_evidence_joint import audit_span_lineage_evidence
from experiments.segmentation11_candidate_span_lineage import audit_candidate_span_lineage
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_lineage_scoped_support_audit import audit_lineage_scoped_support
from experiments.segmentation11_active_support_projection_audit import audit_active_support_projection


def fixture():
    text = "甲乙丙丁戊"
    return [
        {"occurrence_id":"o1","candidate_id":"C1","observation_id":"obs-1",
         "event_id":"root-1","source_node_id":"source-A","timestamp":"2026-12-23T10:00:00Z",
         "context":"controlled integration fixture","source_text_snapshot":text,
         "span":{"coordinate_system":"UNICODE_CODEPOINT","start":0,"end":3}},
        {"occurrence_id":"o2","candidate_id":"C2","observation_id":"obs-2",
         "event_id":"root-2","source_node_id":"source-B","timestamp":"2026-12-23T10:01:00Z",
         "context":"controlled integration fixture","source_text_snapshot":text,
         "span":{"coordinate_system":"UNICODE_CODEPOINT","start":1,"end":4}},
        {"occurrence_id":"o3","candidate_id":"C3","observation_id":"obs-3",
         "event_id":"derived-1","source_node_id":"source-C","timestamp":"2026-12-23T10:02:00Z",
         "context":"controlled integration fixture","source_text_snapshot":text,
         "span":{"coordinate_system":"UNICODE_CODEPOINT","start":2,"end":5},
         "derived_from_event_id":"root-1"},
    ]


def run_integration():
    occurrences = fixture()
    transitions = [{"transition_id":"merge-C1-C2-C3","kind":"MERGE",
                    "from_candidate_ids":["C1","C2"],"to_candidate_ids":["C3"]}]
    span_mappings = [{"occurrence_id":"o1","target_candidate_id":"C3","start":1,"end":3}]
    joint = audit_span_lineage_evidence(occurrences, transitions, [
        {"link_id":"parent-b","candidate_id":"C2","occurrence_id":"o1",
         "relation_type":"HYPOTHESIS_SUPPORT","context":"controlled fixture"},
        {"link_id":"merged-child","candidate_id":"C3","occurrence_id":"o1",
         "relation_type":"HYPOTHESIS_SUPPORT","context":"controlled fixture",
         "derived_from_link_ids":["owner:o1","parent-b"]},
    ])
    span_lineage = audit_candidate_span_lineage(occurrences, transitions, span_mappings)
    links = joint["candidate_occurrence_links"]
    events = [
        {"lifecycle_event_id":"accept-parent-a","decision_id":"decision-a","link_id":"owner:o1",
         "from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,
         "reviewer_id":"fixture-reviewer-a","occurred_at":"2026-12-23T10:03:00Z",
         "rationale":"controlled parent A acceptance","evidence_refs":["fixture:root-1"]},
        {"lifecycle_event_id":"accept-parent-b","decision_id":"decision-b","link_id":"parent-b",
         "from_state":"PROPOSED","to_state":"ACCEPTED","expected_revision":0,
         "reviewer_id":"fixture-reviewer-b","occurred_at":"2026-12-23T10:04:00Z",
         "rationale":"controlled parent B acceptance","evidence_refs":["fixture:root-2"]},
    ]
    lifecycle = audit_candidate_support_link_lifecycle(occurrences, links, events)
    lineage_support = audit_lineage_scoped_support(
        joint["candidate_identity_lineage"], lifecycle)
    projection = audit_active_support_projection(lifecycle)

    layers = {
        "joint_span_lineage_evidence": joint,
        "candidate_span_lineage": span_lineage,
        "support_link_lifecycle": lifecycle,
        "lineage_scoped_support": lineage_support,
        "active_support_projection": projection,
    }
    occurrence_ids = {x["occurrence_id"] for x in occurrences}
    cross_layer_occurrence_identity = (
        occurrence_ids == {x["occurrence_id"] for x in joint["independent_evidence"]["occurrences"]}
        == {x["occurrence_id"] for x in span_lineage["occurrence_trace"]}
        == {x["occurrence_id"] for x in lifecycle["occurrences"]}
    )
    all_layer_invariants = all(
        all(result["invariants"].values())
        for result in (joint, span_lineage, lifecycle, lineage_support, projection)
    )
    child = next(x for x in lifecycle["links"] if x["link_id"] == "merged-child")
    parent_ids = lineage_support["derived_link_parent_map"]["merged-child"]
    result = {
        "schema":"NCA-SEG11-END-TO-END-INTEGRATION-GATE-01",
        "evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "layers":layers,
        "integration": {
            "occurrence_identity_preserved_across_all_layers":cross_layer_occurrence_identity,
            "all_component_invariants_hold":all_layer_invariants,
            "merged_child_parent_links_exactly_match":parent_ids == ["owner:o1","parent-b"],
            "parent_acceptance_does_not_activate_child":child["lifecycle_state"] == "PROPOSED",
            "child_has_no_own_acceptance_event":not any(
                e["to_state"] == "ACCEPTED" for e in child["lifecycle_history"]),
            "active_projection_recomputed_from_lifecycle":projection["invariants"]["projection_matches_recomputed_accepted_links"],
            "source_evidence_roots_not_candidate_transitions":joint["totals"]["independent_root_event_count"] == 2,
        },
        "claim_boundary":"CROSS_LAYER_PROVENANCE_AND_LIFECYCLE_INTEGRATION_ONLY_NOT_LINGUISTIC_VALIDITY"
    }
    if not all(result["integration"].values()):
        raise SystemExit("SEG-11 end-to-end integration invariant failure")
    return result


def main():
    result = run_integration()
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out/"seg11_end_to_end_integration_01.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2)+"\\n", encoding="utf-8")
    summary = result["integration"]
    lines = [
        "# SEG-11 End-to-End Integration Gate 01", "",
        "**Evidence class:** project-authored controlled fixture only.", "",
        f"- Occurrences preserved across layers: {summary['occurrence_identity_preserved_across_all_layers']}",
        f"- Component invariants hold: {summary['all_component_invariants_hold']}",
        f"- Merge child remains PROPOSED despite accepted parents: {summary['parent_acceptance_does_not_activate_child']}",
        f"- Independent root events: {result['layers']['joint_span_lineage_evidence']['totals']['independent_root_event_count']}",
        "", "This is a cross-layer engineering integration check, not a linguistic segmentation evaluation. P2 remains blocked.", ""
    ]
    (out/"seg11_end_to_end_integration_01.md").write_text("\\n".join(lines), encoding="utf-8")
    print(json.dumps({"integration":summary,"schema":result["schema"]}, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
