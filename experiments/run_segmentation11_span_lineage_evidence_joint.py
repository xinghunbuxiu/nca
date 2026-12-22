"""Emit the controlled SEG-11 joint span/lineage/evidence audit."""
import json
from pathlib import Path
from experiments.segmentation11_span_lineage_evidence_joint import audit_span_lineage_evidence


def fixture():
    rows = []
    specs = [
        ("o1", "cand-A", "event-root-1", "source-1", 0, 3, None),
        ("o2", "cand-B", "event-root-1", "source-1", 1, 4, None),
        ("o3", "cand-C", "event-derived-1", "source-2", 1, 4, "event-root-1"),
        ("o4", "cand-D", "event-root-2", "source-1", 0, 3, None),
        ("o5", "cand-E", "event-unresolved", "source-3", 0, 3, "missing-parent"),
    ]
    for oid, cid, event, source, start, end, parent in specs:
        row = {
            "occurrence_id": oid, "candidate_id": cid, "observation_id": "obs-" + oid,
            "event_id": event, "source_node_id": source, "timestamp": "controlled-" + oid,
            "context": "project-authored fixture", "source_text_snapshot": "甲乙丙丁戊",
            "span": {"coordinate_system": "UNICODE_CODEPOINT", "start": start, "end": end},
        }
        if parent:
            row["derived_from_event_id"] = parent
        rows.append(row)
    return rows


def main():
    result = audit_span_lineage_evidence(
        fixture(),
        [{"transition_id": "candidate-revision-1", "kind": "REVISION",
          "from_candidate_ids": ["cand-A"], "to_candidate_ids": ["cand-A-v2"]}],
        [
            {"link_id": "fixture-link-1", "candidate_id": "cand-B",
             "occurrence_id": "o1", "relation_type": "HYPOTHESIS_SUPPORT",
             "context": "project-authored shared-occurrence fixture"},
            {"link_id": "fixture-link-2", "candidate_id": "cand-C",
             "occurrence_id": "o1", "relation_type": "HYPOTHESIS_SUPPORT",
             "context": "project-authored shared-occurrence fixture"},
        ],
    )
    if not all(result["invariants"].values()):
        raise SystemExit("joint audit invariant failure")
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_span_lineage_evidence_joint_01.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
    t = result["totals"]
    lines = [
        "# SEG-11 Joint Span / Lineage / Evidence Audit — Results 01", "",
        "**Evidence class:** project-authored controlled fixtures only.", "",
        f"- Occurrences preserved: {t['occurrence_count']}",
        f"- Candidate identities: {t['candidate_identity_count']}",
        f"- Span overlap pairs: {t['overlap_pair_count']}",
        f"- Unique event identities: {t['unique_event_count']}",
        f"- Independent root events: {t['independent_root_event_count']}",
        f"- Unresolved events: {t['unresolved_event_count']}", "",
        "## Interpretation", "",
        "- Candidate overlap pairs are structural relations, not evidence units.",
        "- Distinct root events remain distinct even when their source spans are equal.",
        "- Derived events retain observed source provenance but do not create root evidence.",
        "- Missing parent lineage remains unresolved and contributes no invented root.",
        "- One immutable occurrence may support multiple candidate hypotheses without cloning the occurrence or inflating the global root count.",
        "", "All checks are accounting/provenance controls only; no linguistic segmentation claim is made. P2 remains blocked.", ""
    ]
    (out / "seg11_span_lineage_evidence_joint_01.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"totals": t, "invariants": result["invariants"]}, sort_keys=True))


if __name__ == "__main__":
    main()
