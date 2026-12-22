"""Audit recurrence of exact three-candidate branch structures against event lineage.

Motif instances remain distinct. Stable structural signatures are used only to
group comparable topology; evidence support is deduplicated by root event IDs.
No winner, path, segmentation, or linguistic validity is inferred.
"""
from collections import defaultdict
from experiments.segmentation11_overlap_triads import audit_overlap_triads
from experiments.segmentation11_evidence_accounting import account_independent_evidence


def audit_branch_evidence_persistence(occurrences, min_shared_subsequence=2):
    triads = audit_overlap_triads(occurrences, min_shared_subsequence)
    evidence = account_independent_evidence(occurrences)
    rows_by_id = {row["occurrence_id"]: row for row in evidence["occurrences"]}

    grouped = defaultdict(list)
    for motif in triads["triads"]:
        signature = (
            tuple(motif["candidate_ids"]),
            tuple(tuple(span) for span in motif["normalized_spans"]),
            tuple((edge["source_index"], edge["target_index"],
                   edge["relation"], edge["directed"]) for edge in motif["edges"]),
        )
        grouped[signature].append(motif)

    profiles = []
    for signature, instances in sorted(grouped.items(), key=lambda item: repr(item[0])):
        root_ids, event_ids, sources, unresolved = set(), set(), set(), set()
        instance_rows = []
        for motif in instances:
            member_events = sorted({rows_by_id[oid]["event_id"]
                                    for oid in motif["occurrence_ids"]})
            member_roots, member_sources, member_unresolved = set(), set(), set()
            for event_id in member_events:
                lineage = evidence["event_lineage"][event_id]
                event_ids.add(event_id)
                member_roots.update(lineage["root_event_ids"])
                if lineage["status"] in ("UNRESOLVED_MISSING_PARENT",
                                         "PARTIALLY_UNRESOLVED_LINEAGE"):
                    member_unresolved.add(event_id)
            for root_id in member_roots:
                root_lineage = evidence["event_lineage"][root_id]
                if len(root_lineage["source_node_ids"]) == 1:
                    member_sources.add(root_lineage["source_node_ids"][0])
            root_ids.update(member_roots)
            sources.update(member_sources)
            unresolved.update(member_unresolved)
            instance_rows.append({
                "motif_instance_id": "|".join(motif["occurrence_ids"]),
                "observation_id": motif["observation_id"],
                "context": motif["context"],
                "timestamp": min(rows_by_id[oid]["timestamp"]
                                 for oid in motif["occurrence_ids"]),
                "occurrence_ids": motif["occurrence_ids"],
                "event_ids": member_events,
                "root_event_ids": sorted(member_roots),
                "source_node_ids": sorted(member_sources),
                "unresolved_event_ids": sorted(member_unresolved),
                "provenance": motif["provenance"],
            })

        ordered = sorted(instance_rows, key=lambda row: (
            row["timestamp"], row["context"], row["observation_id"],
            row["motif_instance_id"]))
        if unresolved:
            interpretation = "LINEAGE_PARTIALLY_OR_FULLY_UNRESOLVED"
        elif len(root_ids) == 0:
            interpretation = "NO_RESOLVED_ROOT_SUPPORT"
        elif len(root_ids) == 1 and len(instances) > 1:
            interpretation = "REOBSERVED_WITH_ONE_SHARED_ROOT"
        elif len(root_ids) > 1 and len(sources) == 1:
            interpretation = "INDEPENDENT_ROOTS_SAME_SOURCE"
        elif len(root_ids) > 1 and len(sources) > 1:
            interpretation = "INDEPENDENT_ROOTS_MULTIPLE_SOURCES"
        else:
            interpretation = "SINGLE_MOTIF_INSTANCE"

        profiles.append({
            "structural_signature": {
                "candidate_ids": list(signature[0]),
                "normalized_spans": [list(span) for span in signature[1]],
                "edges": [{
                    "source_index": edge[0], "target_index": edge[1],
                    "relation": edge[2], "directed": edge[3],
                } for edge in signature[2]],
            },
            "motif_instance_count": len(instances),
            "observation_ids": sorted({row["observation_id"] for row in instance_rows}),
            "contexts": sorted({row["context"] for row in instance_rows}),
            "event_ids": sorted(event_ids),
            "independent_root_event_ids": sorted(root_ids),
            "independent_root_event_count": len(root_ids),
            "independent_source_node_ids": sorted(sources),
            "independent_source_node_count": len(sources),
            "unresolved_event_ids": sorted(unresolved),
            "instances": ordered,
            "interpretation": interpretation,
        })

    return {
        "schema": "NCA-SEG11-BRANCH-EVIDENCE-PERSISTENCE-01",
        "evidence_class": triads["evidence_class"],
        "input_occurrence_count": len(occurrences),
        "motif_instance_count": len(triads["triads"]),
        "structural_profile_count": len(profiles),
        "profiles": profiles,
        "invariants": {
            "all_motif_instances_preserved":
                sum(profile["motif_instance_count"] for profile in profiles)
                == len(triads["triads"]),
            "all_occurrence_provenance_preserved": all(
                len(instance["provenance"]) == 3
                for profile in profiles for instance in profile["instances"]),
            "root_event_support_deduplicated": True,
            "derived_events_not_counted_as_independent_roots": True,
            "missing_lineage_remains_explicit": True,
            "no_winner_or_segmentation_path": True,
        },
        "claim_boundary": (
            "STRUCTURAL_RECURRENCE_AND_LINEAGE_AWARE_SUPPORT_ONLY_"
            "NOT_WORDHOOD_SEMANTIC_VALIDITY_OR_SEGMENTATION"
        ),
    }
