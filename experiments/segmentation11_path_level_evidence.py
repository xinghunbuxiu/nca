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
                              hypothesis_identity: dict | None = None,
                              hypothesis_version_binding: dict | None = None,
                              hypothesis_lineage: dict | None = None) -> dict:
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
        base_associations = [{
            "association_id": row.get("association_id"),
            "candidate_id": row.get("candidate_id"),
            "hypothesis_id": row.get("hypothesis_id"),
            "occurrence_ids": row.get("occurrence_ids"),
        } for row in association_rows]
        if "review_ledger" in hypothesis_identity:
            from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity_with_revision_chain
            ledger = hypothesis_identity["review_ledger"]
            if not isinstance(ledger, dict):
                raise ValueError("hypothesis identity review_ledger must be an object")
            recomputed_identity = audit_hypothesis_identity_with_revision_chain(
                occurrence_rows, base_associations,
                ledger.get("submissions", []), ledger.get("resolutions", [])
            )
            if recomputed_identity.get("review_ledger") != ledger:
                raise ValueError("hypothesis identity review ledger differs from recomputed append-only adjudication history")
        else:
            from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity
            lifecycle_events = [
                event for row in association_rows
                for event in row.get("lifecycle_history", [])
            ]
            recomputed_identity = audit_hypothesis_identity(
                occurrence_rows, base_associations, lifecycle_events
            )
        if recomputed_identity.get("semantic_hypothesis_projection") != hypothesis_identity.get("semantic_hypothesis_projection"):
            raise ValueError("semantic hypothesis projection does not match accepted occurrence lifecycle assignments")
        expected_states = {
            row["association_id"]: (row["lifecycle_state"], row["revision"])
            for row in recomputed_identity.get("associations", [])
        }
        supplied_states = {
            row.get("association_id"): (row.get("lifecycle_state"), row.get("revision"))
            for row in association_rows
        }
        if supplied_states != expected_states:
            raise ValueError("hypothesis association states differ from recomputed occurrence lifecycle projection")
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
            # Keep semantic identity pooling explicit while retaining occurrence-
            # local evidence in each observation's path signatures. A hypothesis
            # may span observations; untraversed occurrences must not leak in.
            semantic_evidence = {}
            semantic_provenance = {}
            for row in occurrence_rows:
                oid = row["occurrence_id"]
                if oid in assigned_occurrences:
                    key = (row["observation_id"], oid)
                    semantic_evidence[key] = path_occurrence_evidence[key]
                    semantic_provenance[key] = path_occurrence_provenance[key]
            per_observation = {}
            for lattice in path_lattice.get("lattices", []):
                observation_id = lattice["observation_id"]
                semantic_arcs = [
                    arc for arc in lattice.get("candidate_arcs", [])
                    if arc["occurrence_id"] in assigned_occurrences
                ]
                source = lattice["source_text_snapshot"]
                per_observation[observation_id] = {
                    name: _mode_summary(source, semantic_arcs, semantic_evidence,
                                        semantic_provenance, observation_id, states, unknown,
                                        max_states_per_observation_mode)
                    for name, states, unknown in MODES
                }
            semantic_pooled[hypothesis_id] = per_observation
        semantic_pooling_status = "EXPLICIT_ACCEPTED_OCCURRENCE_ASSIGNMENTS_ONLY"

    version_semantic_pooled = {}
    version_pooling_status = "NOT_PROVIDED_NO_VERSION_EXACT_HYPOTHESIS_POOLING"
    if hypothesis_version_binding is not None:
        if hypothesis_identity is None:
            raise ValueError("version-exact binding requires the accepted hypothesis identity audit")
        if hypothesis_lineage is None:
            raise ValueError("version-exact binding requires the immutable hypothesis lineage audit")
        if hypothesis_version_binding.get("schema") != "NCA-SEG11-HYPOTHESIS-VERSION-BINDING-01":
            raise ValueError("unsupported hypothesis version-binding schema")
        from experiments.segmentation11_hypothesis_lineage import audit_hypothesis_lineage
        from experiments.segmentation11_hypothesis_version_binding import audit_hypothesis_version_bindings
        recomputed_lineage = audit_hypothesis_lineage(
            hypothesis_lineage.get("versions", []),
            hypothesis_lineage.get("transitions", []),
            identity_audit=hypothesis_identity,
        )
        if recomputed_lineage != hypothesis_lineage:
            raise ValueError("hypothesis lineage audit differs from recomputed immutable version graph")
        recomputed_binding = audit_hypothesis_version_bindings(
            hypothesis_identity, recomputed_lineage, hypothesis_version_binding.get("bindings", [])
        )
        if recomputed_binding != hypothesis_version_binding:
            raise ValueError("hypothesis version-binding audit differs from recomputed lineage-bound projection")
        association_by_id = {row["association_id"]: row for row in hypothesis_identity.get("associations", [])}
        version_associations, version_projection = [], {}
        seen_associations, seen_binding_ids = set(), set()
        for binding in hypothesis_version_binding.get("bindings", []):
            binding_id, association_id = binding.get("binding_id"), binding.get("association_id")
            version_id = binding.get("hypothesis_version_id")
            source = association_by_id.get(association_id)
            if not isinstance(binding_id, str) or not binding_id or binding_id in seen_binding_ids:
                raise ValueError("version binding IDs must be unique and non-empty")
            from experiments.segmentation11_hypothesis_version_binding import historically_accepted_association_ids
            historical_ids = historically_accepted_association_ids(hypothesis_identity)
            if source is None or not (
                source.get("lifecycle_state") == "ACCEPTED" or association_id in historical_ids
            ):
                raise ValueError("version binding must reference a currently or historically accepted identity association")
            if association_id in seen_associations:
                raise ValueError("accepted association cannot bind to multiple hypothesis versions")
            if not isinstance(version_id, str) or not version_id:
                raise ValueError("version binding has an invalid hypothesis_version_id")
            if binding.get("hypothesis_id") != source.get("hypothesis_id"):
                raise ValueError("version binding logical hypothesis does not match accepted association")
            if source.get("occurrence_ids") != binding.get("occurrence_ids"):
                raise ValueError("version binding occurrence assignments differ from accepted identity association")
            # Retain historical bindings for audit, but only current ACCEPTED
            # assignments may contribute to the active version evidence view.
            if source.get("lifecycle_state") == "ACCEPTED":
                version_associations.append({"association_id": binding_id, "candidate_id": source["candidate_id"],
                    "hypothesis_id": version_id, "occurrence_ids": list(binding["occurrence_ids"]),
                    "lifecycle_state": "ACCEPTED"})
                bucket = version_projection.setdefault(version_id, {"candidate_ids": set(), "occurrence_ids": set()})
                bucket["candidate_ids"].add(source["candidate_id"])
                bucket["occurrence_ids"].update(binding["occurrence_ids"])
            seen_associations.add(association_id)
            seen_binding_ids.add(binding_id)
        from experiments.segmentation11_hypothesis_version_binding import historically_accepted_association_ids
        bindable_ids = {
            row["association_id"] for row in association_by_id.values()
            if row.get("lifecycle_state") == "ACCEPTED"
        } | historically_accepted_association_ids(hypothesis_identity)
        if seen_associations != bindable_ids:
            raise ValueError("version binding must cover every currently or historically accepted identity association exactly once")
        synthetic_identity = {"schema": "NCA-SEG11-HYPOTHESIS-IDENTITY-01",
            "associations": version_associations,
            "semantic_hypothesis_projection": {hid: {"candidate_ids": sorted(v["candidate_ids"]),
                "occurrence_ids": sorted(v["occurrence_ids"])} for hid, v in sorted(version_projection.items())}}
        # The recursive version-only projection must itself satisfy the same
        # append-only identity audit contract. Materialize an explicit synthetic
        # acceptance event for each currently active version binding rather than
        # passing an unaudited ACCEPTED state that would be reset to PROPOSED.
        for index, association in enumerate(version_associations):
            association["revision"] = 1
            association["lifecycle_history"] = [{
                "event_id": f"VERSION-PROJECTION-ACCEPT-{index + 1}",
                "association_id": association["association_id"],
                "from_state": "PROPOSED",
                "to_state": "ACCEPTED",
                "expected_revision": 0,
                "reviewer_id": "version-projection",
                "occurred_at": "2026-12-24T00:00:00+00:00",
                "rationale": "Derived from a recomputed active immutable version binding",
                "evidence_refs": [f"version-binding:{association['association_id']}"],
            }]
        version_result = build_path_level_evidence(path_lattice, path_evidence,
            max_states_per_observation_mode, hypothesis_identity=synthetic_identity)
        version_semantic_pooled = version_result["cross_observation_semantic_hypothesis_pooled"]
        version_pooling_status = "EXPLICIT_ACCEPTED_OCCURRENCE_ASSIGNMENTS_BOUND_TO_IMMUTABLE_VERSIONS"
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
        "cross_observation_version_exact_hypothesis_pooled": version_semantic_pooled,
        "version_exact_hypothesis_pooling_status": version_pooling_status,
        "semantic_hypothesis_pooling_status": semantic_pooling_status,
        "selection": "NONE_NO_WINNER_NO_PREFERRED_PATH",
        "claim_boundary": "PATH_LEVEL_LINEAGE_EVIDENCE_SUMMARIZATION_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
