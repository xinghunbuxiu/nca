"""Emit the controlled hypothesis-identity audit artifact."""
from __future__ import annotations

import json
from pathlib import Path

from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity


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
    def event(eid, aid, when):
        return {"event_id": eid, "association_id": aid, "from_state": "PROPOSED",
                "to_state": "ACCEPTED", "expected_revision": 0,
                "reviewer_id": "controlled-reviewer",
                "occurred_at": when, "rationale": "explicit fixture adjudication",
                "evidence_refs": ["controlled-fixture"]}
    result = audit_hypothesis_identity(occurrences, associations, [
        event("review-1", "assoc-1", "2026-12-23T10:00:00Z"),
        event("review-2", "assoc-2", "2026-12-23T10:01:00Z"),
        event("review-3", "assoc-3", "2026-12-23T10:02:00Z"),
    ])
    result["evidence_class"] = "PROJECT_AUTHORED_CONTROLLED_FIXTURE"
    output = Path("artifacts/seg11_hypothesis_identity_01.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "totals": result["totals"],
                      "invariants": result["invariants"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
