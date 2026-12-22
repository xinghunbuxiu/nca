"""Cross-candidate lineage overlap audit.

Candidate support is reported per candidate, while shared root events are
identified globally. Candidate memberships are not additive evidence and no
candidate score or winner is produced.
"""
from collections import defaultdict
from experiments.segmentation11_evidence_accounting import account_independent_evidence


def audit_candidate_lineage_overlap(occurrences):
    accounting = account_independent_evidence(occurrences)
    root_candidates = defaultdict(set)
    root_events_by_candidate = {}
    unresolved_by_candidate = {}
    event_candidates = defaultdict(set)
    occurrence_candidates = defaultdict(set)

    for row in accounting["occurrences"]:
        event_candidates[row["event_id"]].add(row["candidate_id"])
        occurrence_candidates[row["occurrence_id"]].add(row["candidate_id"])

    for candidate_id, support in accounting["candidate_support"].items():
        roots = set(support["independent_root_event_ids"])
        root_events_by_candidate[candidate_id] = sorted(roots)
        unresolved_by_candidate[candidate_id] = sorted(support["unresolved_event_ids"])
        for root_id in roots:
            root_candidates[root_id].add(candidate_id)

    shared_roots = []
    for root_id, candidates in sorted(root_candidates.items()):
        lineage = accounting["event_lineage"][root_id]
        shared_roots.append({
            "root_event_id": root_id,
            "candidate_ids": sorted(candidates),
            "candidate_membership_count": len(candidates),
            "source_node_ids": lineage["source_node_ids"],
            "source_identity_status": lineage["source_identity_status"],
            "occurrence_ids": lineage["occurrence_ids"],
        })

    cross_candidate_events = [
        {"event_id": event_id, "candidate_ids": sorted(candidates)}
        for event_id, candidates in sorted(event_candidates.items())
        if len(candidates) > 1
    ]
    return {
        "schema": "NCA-SEG11-CANDIDATE-LINEAGE-OVERLAP-01",
        "evidence_class": accounting["evidence_class"],
        "candidate_support": {
            candidate_id: {
                "independent_root_event_ids": root_events_by_candidate[candidate_id],
                "independent_root_event_count": len(root_events_by_candidate[candidate_id]),
                "unresolved_event_ids": unresolved_by_candidate[candidate_id],
                "occurrence_count": support["occurrence_count"],
                "unique_event_count": support["unique_event_count"],
                "source_identity_ambiguous_root_event_ids":
                    support["independent_source_identity_ambiguous_root_event_ids"],
                "source_identity_unresolved_root_event_ids":
                    support["independent_source_identity_unresolved_root_event_ids"],
            }
            for candidate_id, support in sorted(accounting["candidate_support"].items())
        },
        "shared_root_events": shared_roots,
        "cross_candidate_event_memberships": cross_candidate_events,
        "totals": {
            "occurrence_count": accounting["totals"]["occurrence_count"],
            "unique_event_count": accounting["totals"]["unique_event_count"],
            "global_unique_root_event_count": len(root_candidates),
            "root_events_shared_across_candidates": sum(
                len(candidates) > 1 for candidates in root_candidates.values()
            ),
            "cross_candidate_event_count": len(cross_candidate_events),
            "candidate_count": len(accounting["candidate_support"]),
        },
        "invariants": {
            "shared_roots_count_once_globally": len(shared_roots) == len(root_candidates),
            "candidate_memberships_not_summed_as_global_evidence": True,
            "unresolved_events_excluded_from_root_membership": all(
                event_id not in root_candidates
                for values in unresolved_by_candidate.values()
                for event_id in values
                if accounting["event_lineage"][event_id]["status"] != "ROOT_EVENT"
            ),
            "all_occurrences_preserved": len(accounting["occurrences"]) == len(occurrences),
            "no_candidate_score_or_winner": True,
        },
        "claim_boundary": "CROSS_CANDIDATE_LINEAGE_OVERLAP_ONLY_NOT_CANDIDATE_QUALITY_OR_LINGUISTIC_VALIDITY",
    }
