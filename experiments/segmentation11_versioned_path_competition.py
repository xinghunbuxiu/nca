"""Version-aware current path competition with explicit, non-inherited assignments.

Historical bindings remain auditable, but only explicitly bound assignments on
active leaf versions enter the current competition projection. Lineage edges
never transfer occurrence support.
"""
from __future__ import annotations

from copy import deepcopy

from experiments.segmentation11_hypothesis_version_binding import (
    SCHEMA as BINDING_SCHEMA,
    audit_hypothesis_version_bindings,
)
from experiments.segmentation11_path_competition import (
    SCHEMA as PATH_COMPETITION_SCHEMA,
    audit_path_competition,
)

SCHEMA = "NCA-SEG11-VERSIONED-PATH-COMPETITION-01"
LINEAGE_SCHEMA = "NCA-SEG11-HYPOTHESIS-LINEAGE-01"
IDENTITY_SCHEMA = "NCA-SEG11-HYPOTHESIS-IDENTITY-01"


def audit_versioned_path_competition(path_lattice, identity_audit, lineage_audit,
                                     version_binding_audit):
    """Audit current competition without inheriting assignments across lineage.

    The binding audit is re-derived from its explicit binding rows; its supplied
    projection is not trusted. A version is current iff the validated lineage
    audit marks it as an active leaf. Non-leaf bindings are retained as history.
    """
    if not isinstance(identity_audit, dict) or identity_audit.get("schema") != IDENTITY_SCHEMA:
        raise ValueError("unsupported hypothesis identity audit")
    if not isinstance(lineage_audit, dict) or lineage_audit.get("schema") != LINEAGE_SCHEMA:
        raise ValueError("unsupported hypothesis lineage audit")
    if not isinstance(version_binding_audit, dict) or version_binding_audit.get("schema") != BINDING_SCHEMA:
        raise ValueError("unsupported hypothesis version-binding audit")

    verified_binding = audit_hypothesis_version_bindings(
        identity_audit, lineage_audit, version_binding_audit.get("bindings", [])
    )
    if verified_binding != version_binding_audit:
        raise ValueError("version-binding audit does not match its explicit rows")

    versions = {}
    for row in lineage_audit.get("versions", []):
        vid, hid = row.get("hypothesis_version_id"), row.get("hypothesis_id")
        if not isinstance(vid, str) or not vid or vid in versions:
            raise ValueError("lineage has invalid or duplicate version IDs")
        if not isinstance(hid, str) or not hid:
            raise ValueError("lineage has invalid logical hypothesis IDs")
        if type(row.get("active_leaf")) is not bool:
            raise ValueError("lineage version is missing validated active_leaf state")
        versions[vid] = {"hypothesis_id": hid, "active_leaf": row["active_leaf"]}

    bindings_by_association = {
        row["association_id"]: row for row in verified_binding["bindings"]
    }
    associations = identity_audit.get("associations")
    if not isinstance(associations, list):
        raise ValueError("identity associations are missing")

    current_associations = []
    historical_assignments = []
    current_version_by_hypothesis_occurrence = {}
    for raw in associations:
        row = deepcopy(raw)
        aid = row.get("association_id")
        binding = bindings_by_association.get(aid)
        if row.get("lifecycle_state") != "ACCEPTED":
            continue
        if binding is None:
            raise ValueError("accepted association has no explicit version binding")
        vid = binding["hypothesis_version_id"]
        version = versions.get(vid)
        if version is None or version["hypothesis_id"] != row.get("hypothesis_id"):
            raise ValueError("binding does not resolve to matching lineage version")
        record = {
            "association_id": aid,
            "hypothesis_id": row["hypothesis_id"],
            "hypothesis_version_id": vid,
            "occurrence_ids": sorted(row["occurrence_ids"]),
            "current": version["active_leaf"],
        }
        if version["active_leaf"]:
            current_associations.append(row)
            for oid in row["occurrence_ids"]:
                key = (row["hypothesis_id"], oid)
                current_version_by_hypothesis_occurrence.setdefault(key, set()).add(vid)
        else:
            historical_assignments.append(record)

    # Rebuild the identity projection from current explicit accepted associations.
    projection = {}
    for row in current_associations:
        bucket = projection.setdefault(row["hypothesis_id"], {
            "candidate_ids": set(), "occurrence_ids": set()
        })
        bucket["candidate_ids"].add(row["candidate_id"])
        bucket["occurrence_ids"].update(row["occurrence_ids"])
    normalized_projection = {
        hid: {"candidate_ids": sorted(value["candidate_ids"]),
              "occurrence_ids": sorted(value["occurrence_ids"])}
        for hid, value in sorted(projection.items())
    }
    current_identity = deepcopy(identity_audit)
    current_identity["associations"] = current_associations
    current_identity["semantic_hypothesis_projection"] = normalized_projection

    current_competition = audit_path_competition(path_lattice, current_identity)
    for observation in current_competition["observations"]:
        for edge in observation["competition_edges"]:
            left = current_version_by_hypothesis_occurrence.get(
                (edge["left_hypothesis_id"], edge["left_occurrence_id"]), set()
            )
            right = current_version_by_hypothesis_occurrence.get(
                (edge["right_hypothesis_id"], edge["right_occurrence_id"]), set()
            )
            edge["left_hypothesis_version_ids"] = sorted(left)
            edge["right_hypothesis_version_ids"] = sorted(right)

    return {
        "schema": SCHEMA,
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "current_projection": current_competition,
        "historical_assignments": sorted(
            historical_assignments,
            key=lambda row: (row["hypothesis_version_id"], row["association_id"]),
        ),
        "current_hypothesis_versions": sorted(
            vid for vid, row in versions.items() if row["active_leaf"]
        ),
        "totals": {
            "current_accepted_association_count": len(current_associations),
            "historical_accepted_association_count": len(historical_assignments),
            "current_competition_edge_count": current_competition["totals"]["competition_edge_count"],
            "lineage_assignment_inheritance_count": 0,
            "independent_evidence_added": 0,
            "occurrences_created_or_duplicated": 0,
        },
        "invariants": {
            "only_explicit_bindings_enter_current_projection": True,
            "non_leaf_version_assignments_are_history_only": True,
            "revision_versions_do_not_compete_as_distinct_logical_hypotheses": True,
            "split_merge_targets_receive_no_inherited_assignments": True,
            "historical_bindings_are_preserved": True,
            "lineage_adds_no_evidence_or_occurrences": True,
        },
        "claim_boundary": "VERSION_SCOPED_PATH_COMPATIBILITY_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
