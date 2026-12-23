"""Bounded dynamic-programming aggregation of evidence signatures over paths.

This module counts complete paths by distinct lineage-aware evidence signature.
It never enumerates paths or ranks/selects a preferred segmentation.
"""
from __future__ import annotations

from collections import defaultdict


SCHEMA = "NCA-SEG11-PATH-LEVEL-EVIDENCE-01"
MODES = (
    ("accepted_candidate_only", {"ACCEPTED"}, False),
    ("proposed_or_accepted_candidate_only", {"PROPOSED", "ACCEPTED"}, False),
    ("proposed_or_accepted_with_unresolved_coverage", {"PROPOSED", "ACCEPTED"}, True),
    ("accepted_with_unresolved_coverage", {"ACCEPTED"}, True),
)


def _signature_union(left, right):
    return tuple(tuple(sorted(set(a) | set(b))) for a, b in zip(left, right))


def _mode_summary(source, arcs, evidence_by_candidate, provenance_by_candidate, allowed_states, include_unknown, max_states):
    outgoing = defaultdict(list)
    for arc in arcs:
        if set(arc.get("lifecycle_states", ())) & allowed_states:
            support = evidence_by_candidate.get(arc["candidate_id"])
            if support is None:
                raise ValueError("candidate arc has no evidence-accounting projection")
            provenance = provenance_by_candidate.get(arc["candidate_id"], {})
            delta = (
                tuple(support["independent_root_event_ids"]),
                tuple(support["independent_source_node_ids"]),
                tuple(support["independent_source_identity_ambiguous_root_event_ids"]),
                tuple(support["independent_source_identity_unresolved_root_event_ids"]),
                tuple(provenance.get("occurrence_ids", ())),
                tuple(provenance.get("observation_ids", ())),
            )
            outgoing[arc["start"]].append((arc["end"], delta, "candidate"))
    if include_unknown:
        for offset in range(len(source)):
            outgoing[offset].append((offset + 1, ((), (), (), (), (), ()), "unresolved"))

    # Each vertex maps an evidence signature to the number of paths producing it.
    states = [defaultdict(int) for _ in range(len(source) + 1)]
    empty = ((), (), (), (), (), ())
    states[0][empty] = 1
    materialized_state_count = 1
    for offset in range(len(source)):
        for signature, path_count in list(states[offset].items()):
            for end, delta, _edge_type in outgoing[offset]:
                merged = _signature_union(signature, delta)
                if merged not in states[end]:
                    materialized_state_count += 1
                    if materialized_state_count > max_states:
                        return {
                            "status": "STATE_LIMIT_EXCEEDED",
                            "max_states_per_observation_mode": max_states,
                            "materialized_state_count_at_limit": materialized_state_count,
                            "complete_path_count": None,
                            "unique_evidence_signature_count": None,
                            "signatures": [],
                        }
                states[end][merged] += path_count

    final = states[len(source)]
    return {
        "status": "EXACT",
        "max_states_per_observation_mode": max_states,
        "materialized_state_count": materialized_state_count,
        "complete_path_count": sum(final.values()),
        "unique_evidence_signature_count": len(final),
        "signatures": [
            {
                "independent_root_event_ids": list(key[0]),
                "independent_source_node_ids": list(key[1]),
                "ambiguous_root_source_event_ids": list(key[2]),
                "unresolved_root_source_event_ids": list(key[3]),
                "supporting_occurrence_ids": list(key[4]),
                "supporting_observation_ids": list(key[5]),
                "path_count": count,
            }
            for key, count in sorted(final.items())
        ],
    }


def build_path_level_evidence(path_lattice: dict, path_evidence: dict,
                              max_states_per_observation_mode: int = 10000) -> dict:
    """Aggregate path evidence signatures exactly until an explicit state cap."""
    if path_lattice.get("schema") != "NCA-SEG11-CANDIDATE-PATH-LATTICE-01":
        raise ValueError("unsupported candidate path-lattice schema")
    if path_evidence.get("schema") != "NCA-SEG11-PATH-EVIDENCE-PROJECTION-01":
        raise ValueError("unsupported path evidence projection schema")
    if type(max_states_per_observation_mode) is not int or max_states_per_observation_mode < 1:
        raise ValueError("max_states_per_observation_mode must be a positive integer")
    evidence_by_candidate = path_evidence.get("candidate_support", {})
    provenance_by_candidate = defaultdict(lambda: {"occurrence_ids": set(), "observation_ids": set()})
    for event in path_evidence.get("event_lineage", {}).values():
        for candidate_id in event.get("candidate_ids", []):
            provenance_by_candidate[candidate_id]["occurrence_ids"].update(event.get("occurrence_ids", []))
            provenance_by_candidate[candidate_id]["observation_ids"].update(event.get("observation_ids", []))
    observations = {}
    for lattice in path_lattice.get("lattices", []):
        observation_id = lattice["observation_id"]
        if observation_id in observations:
            raise ValueError("duplicate observation ID in path lattice")
        source = lattice["source_text_snapshot"]
        arcs = lattice["candidate_arcs"]
        observations[observation_id] = {
            name: _mode_summary(source, arcs, evidence_by_candidate, provenance_by_candidate, states, unknown, max_states_per_observation_mode)
            for name, states, unknown in MODES
        }
    return {
        "schema": SCHEMA,
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "aggregation": "DYNAMIC_PROGRAMMING_BY_UNIQUE_EVIDENCE_SIGNATURE_NOT_PATH_ENUMERATION",
        "state_limit_policy": "EXPLICIT_STATE_LIMIT_EXCEEDED_WITH_NULL_COUNTS_NO_PARTIAL_RESULT_CLAIM",
        "observations": observations,
        "selection": "NONE_NO_WINNER_NO_PREFERRED_PATH",
        "claim_boundary": "PATH_LEVEL_LINEAGE_EVIDENCE_SUMMARIZATION_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
