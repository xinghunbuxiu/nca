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


def _mode_summary(source, arcs, evidence_by_candidate, provenance_by_candidate, observation_id, allowed_states, include_unknown, max_states):
    outgoing = defaultdict(list)
    for arc in arcs:
        if set(arc.get("lifecycle_states", ())) & allowed_states:
            evidence_key = arc["candidate_id"] if observation_id is None else arc["occurrence_id"]
            support = evidence_by_candidate.get((observation_id, evidence_key))
            if support is None:
                raise ValueError("candidate arc has no evidence-accounting projection")
            provenance = provenance_by_candidate.get((observation_id, evidence_key), {})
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
                              max_states_per_observation_mode: int = 10000,
                              hypothesis_identity: dict | None = None) -> dict:
    """Aggregate path evidence signatures exactly until an explicit state cap."""
    if path_lattice.get("schema") != "NCA-SEG11-CANDIDATE-PATH-LATTICE-01":
        raise ValueError("unsupported candidate path-lattice schema")
    if path_evidence.get("schema") != "NCA-SEG11-PATH-EVIDENCE-PROJECTION-01":
        raise ValueError("unsupported path evidence projection schema")
    if type(max_states_per_observation_mode) is not int or max_states_per_observation_mode < 1:
        raise ValueError("max_states_per_observation_mode must be a positive integer")
    event_lineage = path_evidence.get("event_lineage", {})
    occurrence_rows = path_evidence.get("occurrence_evidence", [])
    path_occurrence_evidence = {}
    path_occurrence_provenance = {}
    pooled_evidence = {}
    pooled_provenance = defaultdict(lambda: {"occurrence_ids": set(), "observation_ids": set()})
    for candidate_id, support in path_evidence.get("candidate_support", {}).items():
        pooled_evidence[(None, candidate_id)] = {
            key: tuple(support[key]) for key in (
                "independent_root_event_ids", "independent_source_node_ids",
                "independent_source_identity_ambiguous_root_event_ids",
                "independent_source_identity_unresolved_root_event_ids")
        }
    for row in occurrence_rows:
        observation_id, candidate_id = row["observation_id"], row["candidate_id"]
        pooled_provenance[(None, candidate_id)]["occurrence_ids"].add(row["occurrence_id"])
        pooled_provenance[(None, candidate_id)]["observation_ids"].add(observation_id)
        event = event_lineage[row["event_id"]]
        bucket = {
            "independent_root_event_ids": set(),
            "independent_source_node_ids": set(),
            "independent_source_identity_ambiguous_root_event_ids": set(),
            "independent_source_identity_unresolved_root_event_ids": set(),
        }
        for root_id in event.get("root_event_ids", []):
            bucket["independent_root_event_ids"].add(root_id)
            root = event_lineage.get(root_id, {})
            source_status = root.get("source_identity_status")
            if source_status == "KNOWN_SINGLE_SOURCE":
                bucket["independent_source_node_ids"].update(root.get("source_node_ids", []))
            elif source_status == "AMBIGUOUS_MULTIPLE_SOURCES":
                bucket["independent_source_identity_ambiguous_root_event_ids"].add(root_id)
            elif source_status in {"UNRESOLVED_MISSING_SOURCE", "PARTIALLY_UNRESOLVED_SOURCE"}:
                bucket["independent_source_identity_unresolved_root_event_ids"].add(root_id)
        path_occurrence_evidence[(observation_id, row["occurrence_id"])] = {
            field: tuple(sorted(values)) for field, values in bucket.items()
        }
        path_occurrence_provenance[(observation_id, row["occurrence_id"])] = {
            "occurrence_ids": (row["occurrence_id"],),
            "observation_ids": (observation_id,),
        }
    for lattice in path_lattice.get("lattices", []):
        obs_id = lattice["observation_id"]
        for arc in lattice.get("candidate_arcs", []):
            if (obs_id, arc["occurrence_id"]) not in path_occurrence_evidence:
                raise ValueError("observation-local candidate arc has no occurrence evidence")
    def summarize(evidence_map, provenance_map, pooled):
        result = {}
        for lattice in path_lattice.get("lattices", []):
            observation_id = lattice["observation_id"]
            if observation_id in result:
                raise ValueError("duplicate observation ID in path lattice")
            source, arcs = lattice["source_text_snapshot"], lattice["candidate_arcs"]
            scope_id = None if pooled else observation_id
            result[observation_id] = {
                name: _mode_summary(source, arcs, evidence_map, provenance_map, scope_id,
                                    states, unknown, max_states_per_observation_mode)
                for name, states, unknown in MODES
            }
        return result
    observations = summarize(path_occurrence_evidence, path_occurrence_provenance, False)
    pooled_observations = summarize(pooled_evidence, pooled_provenance, True)

    semantic_pooled = {}
    semantic_pooling_status = "NOT_PROVIDED_NO_SEMANTIC_HYPOTHESIS_POOLING"
    if hypothesis_identity is not None:
        if hypothesis_identity.get("schema") != "NCA-SEG11-HYPOTHESIS-IDENTITY-01":
            raise ValueError("unsupported hypothesis identity schema")
        projection = hypothesis_identity.get("semantic_hypothesis_projection")
        association_rows = hypothesis_identity.get("associations")
        if not isinstance(projection, dict) or not isinstance(association_rows, list):
            raise ValueError("hypothesis identity projection or association audit is missing")
        occurrence_to_candidate = {
            row["occurrence_id"]: row["candidate_id"] for row in occurrence_rows
        }
        expected = defaultdict(lambda: {"candidate_ids": set(), "occurrence_ids": set()})
        for association in association_rows:
            if association.get("lifecycle_state") != "ACCEPTED":
                continue
            hid, cid = association.get("hypothesis_id"), association.get("candidate_id")
            assigned = association.get("occurrence_ids")
            if not isinstance(hid, str) or not hid or not isinstance(cid, str) or not cid:
                raise ValueError("accepted hypothesis association has invalid identity")
            if not isinstance(assigned, list) or not assigned:
                raise ValueError("accepted hypothesis association has no occurrence assignments")
            for oid in assigned:
                if occurrence_to_candidate.get(oid) != cid:
                    raise ValueError("hypothesis assignment references an unknown or mismatched occurrence")
                expected[hid]["candidate_ids"].add(cid)
                expected[hid]["occurrence_ids"].add(oid)
        normalized_expected = {
            hid: {"candidate_ids": sorted(row["candidate_ids"]),
                  "occurrence_ids": sorted(row["occurrence_ids"])}
            for hid, row in sorted(expected.items())
        }
        if projection != normalized_expected:
            raise ValueError("semantic hypothesis projection does not match accepted association rows")

        for hypothesis_id, assignment in normalized_expected.items():
            assigned_occurrences = set(assignment["occurrence_ids"])
            semantic_evidence = {}
            semantic_provenance = {}
            aggregate = {
                "independent_root_event_ids": set(),
                "independent_source_node_ids": set(),
                "independent_source_identity_ambiguous_root_event_ids": set(),
                "independent_source_identity_unresolved_root_event_ids": set(),
            }
            occurrence_provenance = {"occurrence_ids": set(), "observation_ids": set()}
            for row in occurrence_rows:
                oid = row["occurrence_id"]
                if oid not in assigned_occurrences:
                    continue
                key = (row["observation_id"], oid)
                for field in aggregate:
                    aggregate[field].update(path_occurrence_evidence[key][field])
                occurrence_provenance["occurrence_ids"].add(oid)
                occurrence_provenance["observation_ids"].add(row["observation_id"])
            semantic_evidence[(None, hypothesis_id)] = {
                field: tuple(sorted(values)) for field, values in aggregate.items()
            }
            semantic_provenance[(None, hypothesis_id)] = {
                field: tuple(sorted(values)) for field, values in occurrence_provenance.items()
            }
            per_observation = {}
            assigned_observation_ids = occurrence_provenance["observation_ids"]
            for lattice in path_lattice.get("lattices", []):
                observation_id = lattice["observation_id"]
                # A semantic hypothesis is projected only into observations
                # represented by its explicitly accepted occurrence assignments.
                # Do not emit empty rows for unrelated observations.
                if observation_id not in assigned_observation_ids:
                    continue
                semantic_arcs = []
                for arc in lattice.get("candidate_arcs", []):
                    if arc["occurrence_id"] in assigned_occurrences:
                        semantic_arc = dict(arc)
                        semantic_arc["candidate_id"] = hypothesis_id
                        semantic_arcs.append(semantic_arc)
                source = lattice["source_text_snapshot"]
                per_observation[observation_id] = {
                    name: _mode_summary(source, semantic_arcs, semantic_evidence,
                                        semantic_provenance, None, states, unknown,
                                        max_states_per_observation_mode)
                    for name, states, unknown in MODES
                }
            semantic_pooled[hypothesis_id] = per_observation
        semantic_pooling_status = "EXPLICIT_ACCEPTED_OCCURRENCE_ASSIGNMENTS_ONLY"

    return {
        "schema": SCHEMA,
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "aggregation": "DYNAMIC_PROGRAMMING_BY_UNIQUE_EVIDENCE_SIGNATURE_NOT_PATH_ENUMERATION",
        "state_limit_policy": "EXPLICIT_STATE_LIMIT_EXCEEDED_WITH_NULL_COUNTS_NO_PARTIAL_RESULT_CLAIM",
        "evidence_scope": "PATH_OCCURRENCE_LOCAL_DEFAULT_WITH_EXPLICIT_SURFACE_FAMILY_POOLED_COMPARISON",
        "pooled_identity_semantics": "CANDIDATE_ID_IS_SHA256_OF_SURFACE_ONLY_NOT_A_SEMANTIC_HYPOTHESIS_ID; POOLED_VIEW_IS_SURFACE_FAMILY_AGGREGATION_NOT_CONFIRMED_HYPOTHESIS_IDENTITY",
        "observations": observations,
        "cross_observation_pooled": pooled_observations,
        "cross_observation_semantic_hypothesis_pooled": semantic_pooled,
        "semantic_hypothesis_pooling_status": semantic_pooling_status,
        "selection": "NONE_NO_WINNER_NO_PREFERRED_PATH",
        "claim_boundary": "PATH_LEVEL_LINEAGE_EVIDENCE_SUMMARIZATION_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
