"""Temporal audit of three-candidate overlap motifs; absence is not deletion."""
from collections import defaultdict

from experiments.segmentation11_overlap_triads import audit_overlap_triads


def _signature(triad):
    return (
        tuple(triad["candidate_ids"]),
        tuple(tuple(span) for span in triad["normalized_spans"]),
        tuple(sorted((edge["source_index"], edge["target_index"],
                      edge["relation"], edge["directed"])
                     for edge in triad["edges"])),
        triad["motif_type"],
    )


def audit_overlap_triad_evolution(occurrences, min_shared_subsequence=2):
    if not isinstance(occurrences, list) or not occurrences:
        raise ValueError("occurrences must be a non-empty list")
    by_timestamp = defaultdict(list)
    for row in occurrences:
        timestamp = row.get("timestamp")
        if not isinstance(timestamp, str) or not timestamp:
            raise ValueError("every occurrence requires a non-empty timestamp")
        by_timestamp[timestamp].append(row)

    snapshots = []
    for timestamp in sorted(by_timestamp):
        audit = audit_overlap_triads(
            sorted(by_timestamp[timestamp], key=lambda row: row["occurrence_id"]),
            min_shared_subsequence,
        )
        motifs = defaultdict(list)
        for triad in audit["triads"]:
            motifs[_signature(triad)].append(triad)
        snapshots.append({
            "timestamp": timestamp,
            "context_ids": sorted({row["context"] for row in by_timestamp[timestamp]}),
            "occurrence_count": audit["input_occurrence_count"],
            "triad_count": audit["connected_triad_count"],
            "motifs": motifs,
        })

    history = defaultdict(list)
    for index, snapshot in enumerate(snapshots):
        for signature, triads in snapshot["motifs"].items():
            history[signature].append({
                "snapshot_index": index,
                "timestamp": snapshot["timestamp"],
                "context_ids": snapshot["context_ids"],
                "triad_count": len(triads),
                "triads": triads,
            })

    motif_records = []
    for signature, observations in sorted(history.items(), key=lambda pair: repr(pair[0])):
        indices = [item["snapshot_index"] for item in observations]
        transitions = []
        for position, item in enumerate(observations):
            if position == 0:
                status = "FIRST_OBSERVED"
            elif indices[position] == indices[position - 1] + 1:
                status = "CONSECUTIVE_REOBSERVATION"
            else:
                status = "REOBSERVED_AFTER_GAP"
            transitions.append({
                "timestamp": item["timestamp"],
                "status": status,
                "gap_snapshot_count": (
                    0 if position == 0 else
                    max(0, indices[position] - indices[position - 1] - 1)
                ),
                "context_ids": item["context_ids"],
                "triad_count": item["triad_count"],
            })
        motif_records.append({
            "motif_signature": {
                "candidate_ids": list(signature[0]),
                "normalized_spans": [list(span) for span in signature[1]],
                "edges": [list(edge) for edge in signature[2]],
                "motif_type": signature[3],
            },
            "first_observed_at": observations[0]["timestamp"],
            "last_observed_at": observations[-1]["timestamp"],
            "observed_snapshot_count": len(observations),
            "transition_count": len(transitions),
            "transitions": transitions,
            "occurrence_provenance": [
                triad for observation in observations for triad in observation["triads"]
            ],
        })

    timeline = [{
        "timestamp": snapshot["timestamp"],
        "context_ids": snapshot["context_ids"],
        "occurrence_count": snapshot["occurrence_count"],
        "triad_count": snapshot["triad_count"],
        "motif_signature_count": len(snapshot["motifs"]),
    } for snapshot in snapshots]
    return {
        "schema": "NCA-SEG11-OVERLAP-TRIAD-EVOLUTION-01",
        "evidence_class": "PROJECT_AUTHORED_TEMPORAL_FIXTURE_OR_SUPPLIED_OCCURRENCES",
        "snapshot_count": len(snapshots),
        "motif_signature_count": len(motif_records),
        "timeline": timeline,
        "motifs": motif_records,
        "invariants": {
            "all_input_occurrences_assigned_to_timestamp_snapshot":
                sum(item["occurrence_count"] for item in timeline) == len(occurrences),
            "all_observed_motif_instances_retained":
                sum(item["triad_count"] for item in timeline) ==
                sum(len(item["occurrence_provenance"]) for item in motif_records),
            "absence_not_interpreted_as_deletion": True,
            "no_winner_or_segmentation_path": True,
        },
        "absence_semantics": (
            "NOT_OBSERVED_IN_SNAPSHOT_IS_NOT_EVIDENCE_OF_STRUCTURAL_DISAPPEARANCE"
        ),
        "claim_boundary": (
            "TEMPORAL_RECURRENCE_OF_THREE_CANDIDATE_OCCURRENCE_TOPOLOGY_ONLY_"
            "NOT_WORDHOOD_OR_SEMANTIC_VALIDITY"
        ),
    }
