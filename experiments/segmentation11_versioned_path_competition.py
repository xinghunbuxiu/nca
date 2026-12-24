"""Version-aware current path competition with explicit, non-inherited assignments."""
from __future__ import annotations
from copy import deepcopy
from experiments.segmentation11_hypothesis_lineage import audit_hypothesis_lineage
from experiments.segmentation11_hypothesis_version_binding import audit_hypothesis_version_bindings
from experiments.segmentation11_hypothesis_identity import audit_hypothesis_identity
from experiments.segmentation11_path_competition import audit_path_competition
from experiments.segmentation11_candidate_support_link_lifecycle import audit_candidate_support_link_lifecycle
from experiments.segmentation11_active_support_projection_audit import audit_active_support_projection

SCHEMA = "NCA-SEG11-VERSIONED-PATH-COMPETITION-01"
IDENTITY_SCHEMA = "NCA-SEG11-HYPOTHESIS-IDENTITY-01"


def audit_versioned_path_competition(path_lattice, identity_audit,
                                     hypothesis_versions, transitions, bindings,
                                     support_lifecycle_audit):
    """Revalidate raw lineage and explicit bindings before projecting current paths."""
    if not isinstance(identity_audit, dict) or identity_audit.get("schema") != IDENTITY_SCHEMA:
        raise ValueError("unsupported hypothesis identity audit")
    # Replay append-only association lifecycle against immutable occurrence snapshots.
    # Caller-supplied effective states and semantic projections are never authoritative.
    occurrences = []
    for lattice in path_lattice.get("lattices", []):
        for arc in lattice.get("candidate_arcs", []):
            occurrences.append({
                "occurrence_id": arc["occurrence_id"], "candidate_id": arc["candidate_id"],
                "observation_id": lattice["observation_id"],
                "source_text_snapshot": lattice["source_text_snapshot"],
                "start": arc["start"], "end": arc["end"], "surface": arc["surface"],
                "source_text_digest": arc.get("source_text_digest"),
                "event_id": arc.get("event_id"), "source_node_id": arc.get("source_node_id"),
                "timestamp": arc.get("timestamp"), "context": arc.get("context"),
            })
    raw_associations = identity_audit.get("associations")
    if not isinstance(raw_associations, list):
        raise ValueError("identity associations are missing")
    definitions, lifecycle_events = [], []
    for row in raw_associations:
        if not isinstance(row, dict):
            raise ValueError("identity association row is malformed")
        definitions.append({"association_id": row.get("association_id"),
                            "candidate_id": row.get("candidate_id"),
                            "hypothesis_id": row.get("hypothesis_id"),
                            "occurrence_ids": row.get("occurrence_ids")})
        history = row.get("lifecycle_history")
        if not isinstance(history, list):
            raise ValueError("association lifecycle history is required for independent replay")
        lifecycle_events.extend(dict(event) for event in history)
    replayed_identity = audit_hypothesis_identity(occurrences, definitions, lifecycle_events)
    if replayed_identity["semantic_hypothesis_projection"] != identity_audit.get("semantic_hypothesis_projection"):
        raise ValueError("identity semantic projection does not match replayed lifecycle history")
    expected_states = [(x["association_id"], x["lifecycle_state"], x["revision"])
                       for x in replayed_identity["associations"]]
    supplied_states = [(x.get("association_id"), x.get("lifecycle_state"), x.get("revision"))
                       for x in sorted(raw_associations, key=lambda x: x.get("association_id", ""))]
    if expected_states != supplied_states:
        raise ValueError("identity effective lifecycle state does not match append-only history")
    identity_audit = replayed_identity
    # Rebuild support-link lifecycle from original link definitions plus immutable event history.
    # The path lattice's cached lifecycle_states are display snapshots, never authority.
    if not isinstance(support_lifecycle_audit, dict):
        raise ValueError("authoritative support-link lifecycle audit is required")
    support_occurrences = support_lifecycle_audit.get("occurrences")
    support_rows = support_lifecycle_audit.get("links")
    if not isinstance(support_occurrences, list) or not isinstance(support_rows, list):
        raise ValueError("support lifecycle audit is missing occurrences or links")
    # Compare the complete immutable occurrence identity/provenance, not only IDs.
    # The lattice stores observation_id and source snapshot at lattice level; the
    # support audit stores them on each occurrence row.
    lattice_occurrence_snapshots = {}
    for lattice in path_lattice.get("lattices", []):
        for arc in lattice.get("candidate_arcs", []):
            oid = arc.get("occurrence_id")
            if not isinstance(oid, str) or not oid or oid in lattice_occurrence_snapshots:
                raise ValueError("path lattice occurrence identities must be unique")
            lattice_occurrence_snapshots[oid] = {
                "candidate_id": arc.get("candidate_id"),
                "observation_id": lattice.get("observation_id"),
                "source_text_snapshot": lattice.get("source_text_snapshot"),
                "start": arc.get("start"), "end": arc.get("end"),
                "surface": arc.get("surface"),
                "source_text_digest": arc.get("source_text_digest"),
                "event_id": arc.get("event_id"),
                "source_node_id": arc.get("source_node_id"),
                "timestamp": arc.get("timestamp"), "context": arc.get("context"),
            }
    support_occurrence_snapshots = {}
    snapshot_fields = ("candidate_id", "observation_id", "source_text_snapshot",
                       "start", "end", "surface", "source_text_digest",
                       "event_id", "source_node_id", "timestamp", "context")
    for occurrence in support_occurrences:
        if not isinstance(occurrence, dict):
            raise ValueError("support occurrence row is malformed")
        oid = occurrence.get("occurrence_id")
        if not isinstance(oid, str) or not oid or oid in support_occurrence_snapshots:
            raise ValueError("support occurrence identities must be unique")
        support_occurrence_snapshots[oid] = {
            field: occurrence.get(field) for field in snapshot_fields
        }
    if support_occurrence_snapshots != lattice_occurrence_snapshots:
        raise ValueError("support lifecycle full occurrence provenance snapshot does not match path lattice")
    raw_support_links, support_events = [], []
    for link in support_rows:
        if not isinstance(link, dict) or not isinstance(link.get("lifecycle_history"), list):
            raise ValueError("support link lifecycle history is required for independent replay")
        raw_support_links.append({k: deepcopy(v) for k, v in link.items()
                                  if k not in {"lifecycle_state", "revision", "lifecycle_history"}})
        support_events.extend(deepcopy(link["lifecycle_history"]))
    replayed_support = audit_candidate_support_link_lifecycle(
        support_occurrences, raw_support_links, support_events
    )
    support_projection = audit_active_support_projection(replayed_support)
    if not all(support_projection["invariants"].values()):
        raise ValueError("support lifecycle active projection failed independent audit")
    active_pairs = {
        (row["candidate_id"], row["occurrence_id"])
        for row in replayed_support["links"] if row["lifecycle_state"] == "ACCEPTED"
    }
    effective_lattice = deepcopy(path_lattice)
    if not isinstance(effective_lattice.get("lattices"), list):
        raise ValueError("path lattice is missing observation lattices")
    for lattice in effective_lattice["lattices"]:
        for arc in lattice.get("candidate_arcs", []):
            pair = (arc.get("candidate_id"), arc.get("occurrence_id"))
            arc["lifecycle_states"] = ["ACCEPTED"] if pair in active_pairs else []
    lineage = audit_hypothesis_lineage(hypothesis_versions, transitions)
    binding_audit = audit_hypothesis_version_bindings(identity_audit, lineage, bindings)
    versions = {
        row["hypothesis_version_id"]: {
            "hypothesis_id": row["hypothesis_id"], "active_leaf": row["active_leaf"]
        } for row in lineage["versions"]
    }
    by_association = {row["association_id"]: row for row in binding_audit["bindings"]}
    associations = identity_audit.get("associations")
    if not isinstance(associations, list):
        raise ValueError("identity associations are missing")

    current, historical, version_by_assignment = [], [], {}
    for raw in associations:
        row = deepcopy(raw)
        aid = row.get("association_id")
        binding = by_association.get(aid)
        if row.get("lifecycle_state") != "ACCEPTED":
            historical.append({
                "association_id": aid, "hypothesis_id": row.get("hypothesis_id"),
                "hypothesis_version_id": binding["hypothesis_version_id"] if binding else None,
                "occurrence_ids": sorted(row.get("occurrence_ids", [])),
                "lifecycle_state": row.get("lifecycle_state"),
                "revision": row.get("revision"), "lifecycle_history": deepcopy(row.get("lifecycle_history", [])),
                "current": False,
            })
            continue
        if binding is None:
            raise ValueError("accepted association has no explicit version binding")
        vid = binding["hypothesis_version_id"]
        version = versions.get(vid)
        if version is None or version["hypothesis_id"] != row.get("hypothesis_id"):
            raise ValueError("binding does not resolve to matching lineage version")
        record = {"association_id": aid, "hypothesis_id": row["hypothesis_id"],
                  "hypothesis_version_id": vid, "occurrence_ids": sorted(row["occurrence_ids"]),
                  "lifecycle_state": row.get("lifecycle_state"), "revision": row.get("revision"),
                  "lifecycle_history": deepcopy(row.get("lifecycle_history", [])),
                  "current": version["active_leaf"]}
        if version["active_leaf"]:
            current.append(row)
            for oid in row["occurrence_ids"]:
                version_by_assignment.setdefault((row["hypothesis_id"], oid), set()).add(vid)
        else:
            historical.append(record)

    projection = {}
    for row in current:
        bucket = projection.setdefault(row["hypothesis_id"], {"candidate_ids": set(), "occurrence_ids": set()})
        bucket["candidate_ids"].add(row["candidate_id"])
        bucket["occurrence_ids"].update(row["occurrence_ids"])
    projection = {hid: {"candidate_ids": sorted(v["candidate_ids"]),
                        "occurrence_ids": sorted(v["occurrence_ids"])}
                  for hid, v in sorted(projection.items())}
    current_identity = deepcopy(identity_audit)
    current_identity["associations"] = current
    current_identity["semantic_hypothesis_projection"] = projection
    competition = audit_path_competition(effective_lattice, current_identity)
    for observation in competition["observations"]:
        for edge in observation["competition_edges"]:
            edge["left_hypothesis_version_ids"] = sorted(version_by_assignment.get(
                (edge["left_hypothesis_id"], edge["left_occurrence_id"]), set()))
            edge["right_hypothesis_version_ids"] = sorted(version_by_assignment.get(
                (edge["right_hypothesis_id"], edge["right_occurrence_id"]), set()))

    return {
        "schema": SCHEMA, "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "lineage_audit": lineage, "version_binding_audit": binding_audit,
        "current_projection": competition,
        "historical_assignments": sorted(
            historical,
            key=lambda x: (x["hypothesis_version_id"] or "", x["association_id"]),
        ),
        "current_hypothesis_versions": sorted(vid for vid, row in versions.items() if row["active_leaf"]),
        "totals": {"current_accepted_association_count": len(current),
                   "historical_accepted_association_count": len(historical),
                   "current_competition_edge_count": competition["totals"]["competition_edge_count"],
                   "lineage_assignment_inheritance_count": 0,
                   "active_support_link_count": support_projection["totals"]["accepted_link_count"],
                   "independent_evidence_added": 0, "occurrences_created_or_duplicated": 0},
        "invariants": {"raw_lineage_is_revalidated_before_projection": True,
                       "association_lifecycle_is_replayed_from_append_only_history": True,
                       "support_link_lifecycle_is_replayed_from_append_only_history": True,
                       "only_current_accepted_support_links_enter_path_competition": True,
                       "retracted_associations_are_excluded_from_current_projection": True,
                       "only_explicit_bindings_enter_current_projection": True,
                       "non_leaf_version_assignments_are_history_only": True,
                       "revision_versions_do_not_compete_as_distinct_logical_hypotheses": True,
                       "split_merge_targets_receive_no_inherited_assignments": True,
                       "historical_bindings_are_preserved": True,
                       "lineage_adds_no_evidence_or_occurrences": True},
        "claim_boundary": "VERSION_SCOPED_PATH_COMPATIBILITY_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
