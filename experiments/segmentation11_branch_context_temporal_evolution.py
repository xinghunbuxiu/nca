"""Joint structural, context, temporal and lineage evolution audit.

The global lineage graph is resolved once over all supplied occurrences, so a
derived event can refer to a parent observed in another timestamp snapshot.
Structural signature recurrence, context-set changes, root-event additions,
and source additions are reported as separate dimensions.
"""
from collections import defaultdict
from experiments.segmentation11_branch_evidence_persistence import audit_branch_evidence_persistence


def audit_branch_context_temporal_evolution(occurrences, min_shared_subsequence=2):
    if not isinstance(occurrences, list) or not occurrences:
        raise ValueError("occurrences must be a non-empty list")
    for row in occurrences:
        if not isinstance(row.get("timestamp"), str) or not row["timestamp"]:
            raise ValueError("every occurrence requires a non-empty timestamp")

    audit = audit_branch_evidence_persistence(occurrences, min_shared_subsequence)
    histories = defaultdict(list)
    for profile in audit["profiles"]:
        for instance in profile["instances"]:
            signature = (
                tuple(profile["structural_signature"]["candidate_ids"]),
                tuple(tuple(span) for span in profile["structural_signature"]["normalized_spans"]),
                tuple((edge["source_index"], edge["target_index"],
                       edge["relation"], edge["directed"])
                      for edge in profile["structural_signature"]["edges"]),
            )
            histories[signature].append(instance)

    records = []
    for signature, instances in sorted(histories.items(), key=lambda item: repr(item[0])):
        snapshots = defaultdict(list)
        for instance in instances:
            snapshots[instance["timestamp"]].append(instance)
        cumulative_roots, cumulative_sources = set(), set()
        transitions, snapshot_rows = [], []
        previous_timestamp = None
        previous_contexts = set()
        previous_roots, previous_sources = set(), set()
        for timestamp in sorted(snapshots):
            items = snapshots[timestamp]
            contexts = {item["context"] for item in items}
            roots = {root for item in items for root in item["root_event_ids"]}
            sources = {source for item in items for source in item["source_node_ids"]}
            new_roots, new_sources = roots - cumulative_roots, sources - cumulative_sources
            if previous_timestamp is None:
                structural_status = "FIRST_OBSERVED"
                context_status = "INITIAL_CONTEXT_SET"
                evidence_status = "INITIAL_ROOT_SUPPORT"
            else:
                structural_status = (
                    "CONSECUTIVE_REOBSERVATION"
                    if timestamp > previous_timestamp else "REOBSERVED"
                )
                if contexts == previous_contexts:
                    context_status = "SAME_CONTEXT_SET"
                elif previous_contexts.issubset(contexts):
                    context_status = "CONTEXT_SET_EXPANDED"
                elif contexts.issubset(previous_contexts):
                    context_status = "CONTEXT_SET_CONTRACTED"
                else:
                    context_status = "CONTEXT_SET_CHANGED"
                if new_roots and new_sources:
                    evidence_status = "NEW_ROOTS_AND_NEW_SOURCES"
                elif new_roots:
                    evidence_status = "NEW_ROOTS_EXISTING_SOURCES"
                elif roots and roots.issubset(cumulative_roots):
                    evidence_status = "ROOT_SUPPORT_REPLAY_ONLY"
                elif not roots:
                    evidence_status = "NO_RESOLVED_ROOT_SUPPORT"
                else:
                    evidence_status = "NO_NEW_ROOT_SUPPORT"
            snapshot_rows.append({
                "timestamp": timestamp,
                "motif_instance_count": len(items),
                "observation_ids": sorted({item["observation_id"] for item in items}),
                "contexts": sorted(contexts),
                "event_ids": sorted({event for item in items for event in item["event_ids"]}),
                "root_event_ids": sorted(roots),
                "new_root_event_ids": sorted(new_roots),
                "source_node_ids": sorted(sources),
                "new_source_node_ids": sorted(new_sources),
                "structural_status": structural_status,
                "context_status": context_status,
                "evidence_status": evidence_status,
            })
            transitions.append({
                "timestamp": timestamp,
                "structural_status": structural_status,
                "context_status": context_status,
                "evidence_status": evidence_status,
                "new_root_event_ids": sorted(new_roots),
                "new_source_node_ids": sorted(new_sources),
                "gap_from_previous_observed_snapshot": (
                    None if previous_timestamp is None else
                    max(0, sorted(snapshots).index(timestamp)
                        - sorted(snapshots).index(previous_timestamp) - 1)
                ),
            })
            cumulative_roots.update(roots)
            cumulative_sources.update(sources)
            previous_timestamp = timestamp
            previous_contexts = contexts
            previous_roots, previous_sources = roots, sources

        records.append({
            "structural_signature": {
                "candidate_ids": list(signature[0]),
                "normalized_spans": [list(span) for span in signature[1]],
                "edges": [{
                    "source_index": edge[0], "target_index": edge[1],
                    "relation": edge[2], "directed": edge[3],
                } for edge in signature[2]],
            },
            "snapshot_count": len(snapshot_rows),
            "motif_instance_count": sum(row["motif_instance_count"] for row in snapshot_rows),
            "cumulative_independent_root_event_ids": sorted(cumulative_roots),
            "cumulative_independent_root_event_count": len(cumulative_roots),
            "cumulative_independent_source_node_ids": sorted(cumulative_sources),
            "cumulative_independent_source_node_count": len(cumulative_sources),
            "snapshots": snapshot_rows,
            "transitions": transitions,
            "absence_semantics": "NOT_OBSERVED_IS_NOT_STRUCTURAL_DELETION",
        })

    return {
        "schema": "NCA-SEG11-BRANCH-CONTEXT-TEMPORAL-EVOLUTION-01",
        "evidence_class": audit["evidence_class"],
        "input_occurrence_count": len(occurrences),
        "structural_profile_count": len(records),
        "total_motif_instance_count": sum(row["motif_instance_count"] for row in records),
        "profiles": records,
        "invariants": {
            "all_motif_instances_retained":
                sum(row["motif_instance_count"] for row in records)
                == audit["motif_instance_count"],
            "global_lineage_resolved_before_temporal_projection": True,
            "context_changes_do_not_create_independent_roots": True,
            "derived_replay_does_not_create_independent_roots": True,
            "structure_context_and_evidence_transitions_separated": True,
            "absence_not_treated_as_deletion": True,
            "no_winner_or_segmentation_path": True,
        },
        "claim_boundary": (
            "JOINT_STRUCTURAL_CONTEXT_TEMPORAL_LINEAGE_AUDIT_ONLY_"
            "NOT_WORDHOOD_SEMANTIC_VALIDITY_OR_SEGMENTATION"
        ),
    }
