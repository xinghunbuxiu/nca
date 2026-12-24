"""Version-exact binding for explicitly adjudicated hypothesis assignments."""
from __future__ import annotations

SCHEMA = "NCA-SEG11-HYPOTHESIS-VERSION-BINDING-01"


class HypothesisVersionBindingError(ValueError):
    pass


def historically_accepted_association_ids(identity_audit):
    """Return associations with an auditable accepted state in either review mode."""
    associations = {
        row.get("association_id"): row
        for row in identity_audit.get("associations", [])
        if isinstance(row, dict) and isinstance(row.get("association_id"), str)
    }
    historical = {
        aid for aid, row in associations.items()
        if any(isinstance(event, dict) and event.get("to_state") == "ACCEPTED"
               for event in row.get("lifecycle_history", []))
    }
    review_ledger = identity_audit.get("review_ledger")
    if review_ledger is not None:
        if not isinstance(review_ledger, dict):
            raise HypothesisVersionBindingError("identity review_ledger must be an object")
        resolutions = review_ledger.get("resolutions")
        conflicts = review_ledger.get("conflicts")
        if not isinstance(resolutions, list) or not isinstance(conflicts, list):
            raise HypothesisVersionBindingError("identity review_ledger resolutions and conflicts must be lists")
        resolved_link_by_id = {
            conflict.get("resolution_id"): conflict.get("link_id")
            for conflict in conflicts
            if isinstance(conflict, dict) and conflict.get("status") == "RESOLVED"
        }
        historical.update(
            resolved_link_by_id.get(resolution.get("resolution_id"))
            for resolution in resolutions
            if isinstance(resolution, dict)
            and resolution.get("selected_state") == "ACCEPTED"
            and resolved_link_by_id.get(resolution.get("resolution_id")) in associations
        )
    return historical


def audit_hypothesis_version_bindings(identity_audit, lineage_audit, bindings):
    """Project accepted occurrence assignments onto exact immutable versions."""
    if not isinstance(identity_audit, dict) or identity_audit.get("schema") != "NCA-SEG11-HYPOTHESIS-IDENTITY-01":
        raise HypothesisVersionBindingError("unsupported hypothesis identity audit")
    if not isinstance(lineage_audit, dict) or lineage_audit.get("schema") != "NCA-SEG11-HYPOTHESIS-LINEAGE-01":
        raise HypothesisVersionBindingError("unsupported hypothesis lineage audit")
    versions = {}
    for row in lineage_audit.get("versions", []):
        vid, hid = row.get("hypothesis_version_id"), row.get("hypothesis_id")
        if not isinstance(vid, str) or not vid or vid in versions:
            raise HypothesisVersionBindingError("lineage contains invalid or duplicate version ID")
        if not isinstance(hid, str) or not hid:
            raise HypothesisVersionBindingError("lineage contains invalid logical hypothesis ID")
        versions[vid] = hid
    associations = {}
    for row in identity_audit.get("associations", []):
        aid = row.get("association_id")
        if not isinstance(aid, str) or not aid or aid in associations:
            raise HypothesisVersionBindingError("identity audit contains invalid or duplicate association ID")
        associations[aid] = row
    accepted = {aid for aid, row in associations.items() if row.get("lifecycle_state") == "ACCEPTED"}
    historically_accepted = historically_accepted_association_ids(identity_audit) - accepted
    bindable = accepted | historically_accepted
    seen, bound, normalized, projection = set(), set(), [], {}
    for raw in bindings:
        row = dict(raw)
        bid, aid, vid = row.get("binding_id"), row.get("association_id"), row.get("hypothesis_version_id")
        if not isinstance(bid, str) or not bid or bid in seen:
            raise HypothesisVersionBindingError("binding_id must be unique and non-empty")
        if aid not in associations:
            raise HypothesisVersionBindingError("binding references unknown association")
        if aid not in bindable:
            raise HypothesisVersionBindingError("only currently or historically accepted associations can be version-bound")
        if aid in bound:
            raise HypothesisVersionBindingError("association cannot be bound to multiple versions")
        if vid not in versions:
            raise HypothesisVersionBindingError("binding references unknown hypothesis version")
        if versions[vid] != associations[aid].get("hypothesis_id"):
            raise HypothesisVersionBindingError("version logical identity does not match association hypothesis")
        occurrence_ids = associations[aid].get("occurrence_ids")
        if not isinstance(occurrence_ids, list) or not occurrence_ids:
            raise HypothesisVersionBindingError("accepted association has no explicit occurrence assignments")
        projection.setdefault(vid, set()).update(occurrence_ids)
        normalized.append({"binding_id": bid, "association_id": aid, "hypothesis_id": versions[vid],
                           "hypothesis_version_id": vid, "occurrence_ids": sorted(occurrence_ids)})
        seen.add(bid)
        bound.add(aid)
    missing = sorted(bindable - bound)
    if missing:
        raise HypothesisVersionBindingError("accepted associations require explicit version binding: " + ", ".join(missing))
    return {
        "schema": SCHEMA, "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "bindings": sorted(normalized, key=lambda row: row["binding_id"]),
        "version_occurrence_projection": {vid: sorted(ids) for vid, ids in sorted(projection.items())},
        "unbound_nonaccepted_association_ids": sorted((set(associations) - accepted) - bound),
        "totals": {"binding_count": len(normalized), "version_count_with_assignments": len(projection),
                   "accepted_association_count": len(accepted),
                   "historically_accepted_association_count": len(historically_accepted - accepted),
                   "unbound_nonaccepted_association_count": len((set(associations) - accepted) - bound),
                   "independent_evidence_added": 0, "occurrences_created_or_duplicated": 0},
        "invariants": {
            "every_current_or_historically_accepted_association_has_exactly_one_version_binding": bound == bindable,
            "each_binding_targets_exact_logical_hypothesis_version": True,
            "nonaccepted_associations_do_not_enter_current_projection": True,
            "historical_bindings_survive_explicit_retraction": True,
            "revision_or_split_merge_never_auto_inherits_assignments": True,
            "occurrences_and_provenance_are_not_mutated": True,
            "version_binding_adds_no_independent_evidence": True},
        "claim_boundary": "VERSION_EXACT_IDENTITY_BINDING_ONLY_NOT_LINGUISTIC_VALIDITY"}
