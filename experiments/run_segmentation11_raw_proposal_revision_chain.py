"""End-to-end controlled fixture: raw proposal -> revision chain -> lifecycle projection."""
import json
from pathlib import Path

from experiments.run_segmentation11_raw_candidate_proposal import TRAINING, TARGETS, TRAINING_CONTEXTS
from experiments.segmentation11_raw_candidate_proposal import propose_raw_candidates
from experiments.segmentation11_raw_proposal_adjudication_bridge import materialize_proposals
from experiments.segmentation11_revision_chained_adjudication import _conflict_id
from experiments.segmentation11_adjudication_lifecycle_bridge import audit_adjudication_lifecycle_bridge


def build_result():
    proposal = propose_raw_candidates(
        TRAINING, TARGETS, method="FREQUENCY_OVERLAP",
        min_length=1, max_length=3, min_occurrences=3,
        min_distinct_observations=2, training_contexts=TRAINING_CONTEXTS,
        code_revision="SEG11-RAW-PROPOSAL-REVISION-CHAIN-FIXTURE-01",
    )
    materialized = materialize_proposals(
        proposal_result=proposal, training=TRAINING, targets=TARGETS,
        training_contexts=TRAINING_CONTEXTS,
        source_node_ids={key: "source-" + key for key in TARGETS},
        event_ids={key: "event-" + key for key in TARGETS},
    )
    links = materialized["support_links"]
    if not links:
        raise AssertionError("controlled fixture must produce at least one proposal link")

    # Two independent reviewers disagree on the first proposal. The explicit
    # resolution selects ACCEPTED; no automatic winner or majority rule exists.
    first = links[0]["link_id"]
    submissions = [
        {"submission_id": "e2e-review-accept", "link_id": first, "expected_revision": 0,
         "reviewer_id": "reviewer-alpha", "submitted_at": "2026-12-23T10:00:00Z",
         "proposed_state": "ACCEPTED", "rationale": "explicit fixture review A",
         "evidence_refs": ["fixture:review-A"]},
        {"submission_id": "e2e-review-reject", "link_id": first, "expected_revision": 0,
         "reviewer_id": "reviewer-beta", "submitted_at": "2026-12-23T10:01:00Z",
         "proposed_state": "REJECTED", "rationale": "explicit fixture review B",
         "evidence_refs": ["fixture:review-B"]},
    ]
    resolutions = [{
        "resolution_id": "e2e-resolution-001",
        "conflict_id": _conflict_id(first, 0, [x["submission_id"] for x in submissions]),
        "adjudicator_id": "fixture-adjudicator",
        "resolved_at": "2026-12-23T10:02:00Z",
        "expected_revision": 0, "selected_state": "ACCEPTED",
        "rationale": "explicit controlled fixture adjudication",
        "evidence_refs": ["fixture:explicit-resolution"],
        "submission_ids": [x["submission_id"] for x in submissions],
    }]
    # A second review round on the same link remains unresolved. It must
    # preserve the prior explicit ACCEPTED state without creating a new event.
    submissions.extend([
        {"submission_id": "e2e-unresolved-a", "link_id": first, "expected_revision": 1,
         "reviewer_id": "reviewer-gamma", "submitted_at": "2026-12-23T10:03:00Z",
         "proposed_state": "REJECTED", "rationale": "unresolved fixture A",
         "evidence_refs": ["fixture:unresolved-A"]},
        {"submission_id": "e2e-unresolved-b", "link_id": first, "expected_revision": 1,
         "reviewer_id": "reviewer-delta", "submitted_at": "2026-12-23T10:04:00Z",
         "proposed_state": "RETRACTED", "rationale": "unresolved fixture B",
         "evidence_refs": ["fixture:unresolved-B"]},
    ])
    adjudicated = audit_adjudication_lifecycle_bridge(
        materialized["occurrences"], links, submissions, resolutions
    )
    active = adjudicated["lifecycle"]["active_accepted_support"]
    accepted_ids = {x["link_id"] for x in adjudicated["lifecycle"]["links"]
                    if x["lifecycle_state"] == "ACCEPTED"}
    unresolved = [x for x in adjudicated["adjudication"]["conflicts"]
                  if x["status"] == "UNRESOLVED"]
    event_revisions = {(x["link_id"], x["expected_revision"])
                       for x in adjudicated["lifecycle_events"]}
    invariants = {
        "proposal_links_materialized_before_review": len(links) == len(materialized["support_links"]),
        "only_explicitly_resolved_link_accepted": accepted_ids == {first},
        "unresolved_conflict_has_no_lifecycle_event": all(
            (x["link_id"], x["expected_revision"]) not in event_revisions
            for x in unresolved),
        "active_projection_recomputed": adjudicated["invariants"]["active_support_projection_matches_recomputed_links"],
        "revision_and_lifecycle_views_match": adjudicated["invariants"]["effective_state_views_match"],
        "training_provenance_never_becomes_support": all(
            x["role"] == "PROPOSAL_TRAINING_PROVENANCE_ONLY_NOT_ACCEPTED_SUPPORT"
            for x in materialized["proposal_training_evidence"]),
        "occurrence_offsets_preserve_exact_source": all(
            x["source_text_snapshot"][x["start"]:x["end"]] == x["surface"]
            for x in materialized["occurrences"]),
        "proposal_abstentions_preserved": bool(materialized["invariants"]["abstentions_are_preserved"]),
    }
    if not all(invariants.values()):
        raise AssertionError("raw proposal revision-chain integration invariant failed")
    return {
        "schema": "NCA-SEG11-RAW-PROPOSAL-REVISION-CHAIN-E2E-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "proposal_materialization": materialized,
        "adjudication_lifecycle": adjudicated,
        "invariants": invariants,
        "claim_boundary": "CONTROLLED_END_TO_END_MECHANISM_ONLY_NOT_NATURAL_LANGUAGE_VALIDITY",
    }


def main():
    result = build_result()
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_raw_proposal_revision_chain_01.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEG-11 Raw Proposal Revision Chain E2E 01", "",
        "Status: CONTROLLED FIXTURE PASS; NOT A NATURAL-LANGUAGE RESULT.", "",
        "- Raw target occurrences: " + str(len(result["proposal_materialization"]["occurrences"])),
        "- Proposal support links: " + str(len(result["proposal_materialization"]["support_links"])),
        "- Explicit lifecycle events: " + str(len(result["adjudication_lifecycle"]["lifecycle_events"])),
        "- Active accepted support links: " + str(len(result["adjudication_lifecycle"]["lifecycle"]["active_accepted_support"])),
        "- Unresolved conflicts: " + str(result["adjudication_lifecycle"]["adjudication"]["totals"]["unresolved_conflict_count"]),
        "", "All invariants:", "",
    ]
    lines.extend("- " + key + ": " + ("PASS" if value else "FAIL")
                 for key, value in result["invariants"].items())
    lines.extend(["", "This fixture validates dataflow and audit-state controls only. It does not establish linguistic segmentation quality."])
    (out / "seg11_raw_proposal_revision_chain_01.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"invariants": result["invariants"],
                      "totals": result["adjudication_lifecycle"]["adjudication"]["totals"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
