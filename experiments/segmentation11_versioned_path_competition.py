"""Version-aware current path competition with explicit, non-inherited assignments."""
from __future__ import annotations
from copy import deepcopy
from experiments.segmentation11_hypothesis_lineage import audit_hypothesis_lineage
from experiments.segmentation11_hypothesis_version_binding import audit_hypothesis_version_bindings
from experiments.segmentation11_path_competition import audit_path_competition

SCHEMA = "NCA-SEG11-VERSIONED-PATH-COMPETITION-01"
IDENTITY_SCHEMA = "NCA-SEG11-HYPOTHESIS-IDENTITY-01"


def audit_versioned_path_competition(path_lattice, identity_audit,
                                     hypothesis_versions, transitions, bindings):
    """Revalidate raw lineage and explicit bindings before projecting current paths."""
    if not isinstance(identity_audit, dict) or identity_audit.get("schema") != IDENTITY_SCHEMA:
        raise ValueError("unsupported hypothesis identity audit")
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
        if row.get("lifecycle_state") != "ACCEPTED":
            continue
        aid = row.get("association_id")
        binding = by_association.get(aid)
        if binding is None:
            raise ValueError("accepted association has no explicit version binding")
        vid = binding["hypothesis_version_id"]
        version = versions.get(vid)
        if version is None or version["hypothesis_id"] != row.get("hypothesis_id"):
            raise ValueError("binding does not resolve to matching lineage version")
        record = {"association_id": aid, "hypothesis_id": row["hypothesis_id"],
                  "hypothesis_version_id": vid, "occurrence_ids": sorted(row["occurrence_ids"]),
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
    competition = audit_path_competition(path_lattice, current_identity)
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
        "historical_assignments": sorted(historical, key=lambda x: (x["hypothesis_version_id"], x["association_id"])),
        "current_hypothesis_versions": sorted(vid for vid, row in versions.items() if row["active_leaf"]),
        "totals": {"current_accepted_association_count": len(current),
                   "historical_accepted_association_count": len(historical),
                   "current_competition_edge_count": competition["totals"]["competition_edge_count"],
                   "lineage_assignment_inheritance_count": 0,
                   "independent_evidence_added": 0, "occurrences_created_or_duplicated": 0},
        "invariants": {"raw_lineage_is_revalidated_before_projection": True,
                       "only_explicit_bindings_enter_current_projection": True,
                       "non_leaf_version_assignments_are_history_only": True,
                       "revision_versions_do_not_compete_as_distinct_logical_hypotheses": True,
                       "split_merge_targets_receive_no_inherited_assignments": True,
                       "historical_bindings_are_preserved": True,
                       "lineage_adds_no_evidence_or_occurrences": True},
        "claim_boundary": "VERSION_SCOPED_PATH_COMPATIBILITY_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
