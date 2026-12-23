"""Separate root-event evidence accounting from candidate-path topology."""
from __future__ import annotations

from experiments.segmentation11_evidence_accounting import account_independent_evidence


def build_path_evidence_projection(path_lattice: dict, occurrences: list[dict]) -> dict:
    """Project lineage-aware evidence without changing graph/path metrics."""
    if path_lattice.get("schema") != "NCA-SEG11-CANDIDATE-PATH-LATTICE-01":
        raise ValueError("unsupported candidate path-lattice schema")
    arc_by_id = {}
    observation_by_id = {}
    for lattice in path_lattice.get("lattices", []):
        for arc in lattice.get("candidate_arcs", []):
            oid = arc["occurrence_id"]
            if oid in arc_by_id:
                raise ValueError("candidate occurrence appears in multiple source lattices")
            arc_by_id[oid] = arc
            observation_by_id[oid] = lattice["observation_id"]

    occurrence_by_id = {}
    for row in occurrences:
        oid = row.get("occurrence_id")
        if not isinstance(oid, str) or not oid or oid in occurrence_by_id:
            raise ValueError("evidence occurrence IDs must be unique and non-empty")
        occurrence_by_id[oid] = row
    if set(arc_by_id) != set(occurrence_by_id):
        raise ValueError("evidence occurrences must exactly match lattice candidate arcs")

    for oid, row in occurrence_by_id.items():
        arc = arc_by_id[oid]
        expected = {
            "candidate_id": arc["candidate_id"],
            "observation_id": observation_by_id[oid],
            "start": arc["start"], "end": arc["end"], "surface": arc["surface"],
            "source_text_snapshot": arc["source_text_snapshot"],
            "source_text_digest": arc.get("source_text_digest"),
            "event_id": arc.get("event_id"),
            "source_node_id": arc.get("source_node_id"),
            "timestamp": arc.get("timestamp"),
            "context": arc.get("context"),
        }
        if any(row.get(key) != value for key, value in expected.items()):
            raise ValueError("evidence occurrence provenance differs from lattice arc")

    evidence = account_independent_evidence(occurrences)
    path_counts = {}
    for item in path_lattice["lattices"]:
        observation_id = item.get("observation_id")
        counts = item.get("path_counts")
        if not isinstance(observation_id, str) or not observation_id or observation_id in path_counts:
            raise ValueError("path lattice observation IDs must be unique and non-empty")
        if not isinstance(counts, dict) or not counts:
            raise ValueError("path counts must be a non-empty mapping")
        if any(not isinstance(value, int) or isinstance(value, bool) or value < 0
               for value in counts.values()):
            raise ValueError("path counts must be non-negative integers")
        path_counts[observation_id] = dict(counts)
    # A source observation may legitimately contain no candidate arcs (e.g. an
    # abstention). Its lattice and unresolved-coverage paths must still be projected.
    if not set(observation_by_id.values()).issubset(path_counts):
        raise ValueError("candidate-arc observations must have path-count projections")
    all_observed_source_ids = {
        row["source_node_id"] for row in evidence["occurrences"]
        if row.get("source_node_id") is not None
    }
    invariants = {
        "all_archived_occurrences_match_exactly_one_lattice_arc":
            set(occurrence_by_id) == set(arc_by_id),
        "every_candidate_arc_matches_archived_occurrence_identity": all(
            occurrence_by_id[oid].get("candidate_id") == arc["candidate_id"]
            and occurrence_by_id[oid].get("start") == arc["start"]
            and occurrence_by_id[oid].get("end") == arc["end"]
            and occurrence_by_id[oid].get("surface") == arc["surface"]
            and occurrence_by_id[oid].get("source_text_snapshot") == arc["source_text_snapshot"]
            for oid, arc in arc_by_id.items()
        ),
        "path_counts_are_valid_nonnegative_integers_and_separate": all(
            isinstance(value, int) and not isinstance(value, bool) and value >= 0
            for counts in path_counts.values() for value in counts.values()
        ),
        "root_event_count_matches_unique_resolved_root_ids": all(
            item["independent_root_event_count"] == len(set(item["independent_root_event_ids"]))
            for item in evidence["candidate_support"].values()
        ),
        "independent_root_sources_exist_in_archived_provenance": all(
            set(item["independent_source_node_ids"]).issubset(all_observed_source_ids)
            for item in evidence["candidate_support"].values()
        ),
        "source_identity_uncertainty_is_explicit": all(
            "independent_source_identity_ambiguous_root_event_ids" in item
            and "independent_source_identity_unresolved_root_event_ids" in item
            for item in evidence["candidate_support"].values()
        ),
    }
    return {
        "schema": "NCA-SEG11-PATH-EVIDENCE-PROJECTION-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "metric_separation": {
            "path_count": "GEOMETRIC_CANDIDATE_COVERAGE_COMPATIBILITY",
            "root_event_count": "LINEAGE_DEDUPLICATED_INDEPENDENT_EVIDENCE",
            "source_count": "KNOWN_UNAMBIGUOUS_ROOT_SOURCE_IDENTITIES",
            "lifecycle_state": "ADJUDICATION_STATUS_NOT_EVIDENCE_QUANTITY",
            "prohibited_inference": "PATH_COUNT_MUST_NOT_BE_INTERPRETED_AS_EVIDENCE_STRENGTH_OR_SEGMENTATION_ACCURACY",
        },
        "candidate_support": evidence["candidate_support"],
        "event_lineage": evidence["event_lineage"],
        "occurrence_evidence": [{key: row.get(key) for key in ("occurrence_id", "candidate_id", "observation_id", "event_id")} for row in evidence["occurrences"]],
        "totals": evidence["totals"],
        "path_counts_by_observation": path_counts,
        "invariants": invariants,
        "claim_boundary": "PATH_TOPOLOGY_AND_ROOT_EVENT_ACCOUNTING_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
