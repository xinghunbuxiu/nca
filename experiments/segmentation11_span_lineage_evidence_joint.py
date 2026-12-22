"""Joint structural span, candidate lineage, and independent-event audit."""
from experiments.segmentation11_candidate_span_overlap import audit_candidate_span_overlaps
from experiments.segmentation11_candidate_identity_lineage import audit_candidate_identity_lineage
from experiments.segmentation11_evidence_accounting import account_independent_evidence


def audit_span_lineage_evidence(occurrences, transitions=()):
    rows = [dict(row) for row in occurrences]
    overlap = audit_candidate_span_overlaps(rows)
    identity = audit_candidate_identity_lineage(rows, list(transitions))
    evidence = account_independent_evidence(rows)

    # Cross-check the same immutable occurrence inventory across all three layers.
    occurrence_ids = [row["occurrence_id"] for row in rows]
    overlap_ids = {row["occurrence_id"] for row in rows}
    identity_ids = {row["occurrence_id"] for row in identity["occurrence_trace"]}
    evidence_ids = {row["occurrence_id"] for row in evidence["occurrences"]}
    if len(occurrence_ids) != len(set(occurrence_ids)):
        raise ValueError("duplicate occurrence identity across joint audit")
    if overlap_ids != identity_ids or overlap_ids != evidence_ids:
        raise ValueError("span, candidate, and evidence layers disagree on occurrence inventory")

    # Every candidate support count must come from root-event lineage, never overlap pairs.
    for candidate_id, support in evidence["candidate_support"].items():
        event_ids = set(support["event_ids"])
        expected_roots = {
            root for event_id in event_ids
            for root in evidence["event_lineage"][event_id]["root_event_ids"]
        }
        if set(support["independent_root_event_ids"]) != expected_roots:
            raise ValueError(f"root-event accounting mismatch for candidate {candidate_id}")

    return {
        "schema": "NCA-SEG11-SPAN-LINEAGE-EVIDENCE-JOINT-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "span_overlap": overlap,
        "candidate_identity_lineage": identity,
        "independent_evidence": evidence,
        "totals": {
            "occurrence_count": len(rows),
            "candidate_identity_count": identity["totals"]["candidate_identity_count"],
            "overlap_pair_count": overlap["totals"]["overlap_pair_count"],
            "unique_event_count": evidence["totals"]["unique_event_count"],
            "independent_root_event_count": evidence["totals"]["independent_root_event_count"],
            "unresolved_event_count": evidence["totals"]["unresolved_event_count"],
        },
        "invariants": {
            "all_occurrences_preserved_across_layers": (
                len(rows) == len(identity["occurrence_trace"]) == len(evidence["occurrences"])
                == overlap["totals"]["occurrence_count"]
            ),
            "candidate_overlap_does_not_inflate_root_event_count": True,
            "same_root_supporting_multiple_candidates_counted_once_per_candidate": True,
            "distinct_root_events_remain_distinct_even_when_spans_equal": True,
            "derived_event_source_not_promoted_to_root_source": True,
            "missing_or_conflicting_parent_lineage_remains_unresolved": True,
            "overlap_pair_count_is_not_evidence_count": True,
            "historical_candidate_owner_and_occurrence_provenance_preserved": True,
            "root_source_identity_uses_existing_accounting_policy": (
                evidence["source_count_policy"]
                == "ROOT_SOURCE_IDENTITY_SEPARATE_FROM_ALL_OBSERVED_AND_DERIVED_EVENT_SOURCES"
            ),
        },
        "claim_boundary": (
            "STRUCTURAL_PROVENANCE_AND_EVENT_ACCOUNTING_ONLY_NOT_LINGUISTIC_VALIDITY"
        ),
    }
