"""Emit the controlled hypothesis-identity audit artifact."""
from __future__ import annotations

import json
from pathlib import Path

from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity_with_revision_chain
from experiments.segmentation11_revision_chained_adjudication import _conflict_id


def main():
    occurrences = [
        {"occurrence_id": "occ-1", "candidate_id": "surface-A", "observation_id": "ctx-1"},
        {"occurrence_id": "occ-2", "candidate_id": "surface-A", "observation_id": "ctx-2"},
        {"occurrence_id": "occ-3", "candidate_id": "surface-B", "observation_id": "ctx-3"},
    ]
    associations = [
        {"association_id": "assoc-1", "candidate_id": "surface-A", "hypothesis_id": "hypothesis-X", "occurrence_ids": ["occ-1"]},
        {"association_id": "assoc-2", "candidate_id": "surface-A", "hypothesis_id": "hypothesis-Y", "occurrence_ids": ["occ-2"]},
        {"association_id": "assoc-3", "candidate_id": "surface-B", "hypothesis_id": "hypothesis-X", "occurrence_ids": ["occ-3"]},
    ]
    submissions = []
    resolutions = []
    for index, association in enumerate(associations, start=1):
        aid = association["association_id"]
        first = f"review-{index}-A"
        second = f"review-{index}-B"
        submissions.extend([
            {"submission_id": first, "link_id": aid, "expected_revision": 0,
             "reviewer_id": f"reviewer-{index}-A",
             "submitted_at": f"2026-12-23T10:{index:02d}:00Z",
             "proposed_state": "ACCEPTED", "rationale": "review position A",
             "evidence_refs": ["controlled-fixture:review-A"]},
            {"submission_id": second, "link_id": aid, "expected_revision": 0,
             "reviewer_id": f"reviewer-{index}-B",
             "submitted_at": f"2026-12-23T10:{index:02d}:30Z",
             "proposed_state": "REJECTED", "rationale": "review position B",
             "evidence_refs": ["controlled-fixture:review-B"]},
        ])
        selected = "REJECTED" if aid == "assoc-2" else "ACCEPTED"
        resolutions.append({
            "resolution_id": f"resolution-{index}",
            "conflict_id": _conflict_id(aid, 0, [first, second]),
            "adjudicator_id": "senior-reviewer-fixture",
            "resolved_at": f"2026-12-23T10:{index:02d}:45Z",
            "expected_revision": 0, "selected_state": selected,
            "rationale": "explicit controlled fixture resolution",
            "evidence_refs": ["controlled-fixture:adjudication"],
            "submission_ids": [first, second],
        })
    result = audit_hypothesis_identity_with_revision_chain(
        occurrences, associations, submissions, resolutions
    )
    result["evidence_class"] = "PROJECT_AUTHORED_CONTROLLED_FIXTURE"
    result["fixture_note"] = (
        "Three occurrence assignments use the existing append-only revision chain. "
        "Two explicit resolutions accept hypothesis-X assignments; one resolution "
        "rejects hypothesis-Y. No identity is inferred from surface equality."
    )
    result["evidence_class"] = "PROJECT_AUTHORED_CONTROLLED_FIXTURE"
    output = Path("artifacts/seg11_hypothesis_identity_01.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "totals": result["totals"],
                      "review_totals": result["review_ledger"]["totals"],
                      "semantic_hypothesis_projection": result["semantic_hypothesis_projection"],
                      "review_policy": result["review_policy"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
